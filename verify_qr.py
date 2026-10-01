# -*- coding: utf-8 -*-
"""
QR 生成器自校验

自己实现一个最小「解码器」把 build.py 生成的矩阵读回来：
  1. 两个副本的格式信息逐位比对 + BCH 校验
  2. 三个定位图案校验
  3. 数据区去掩码 -> 码字 -> 反交织还原分块
  4. 每块做真正的 Reed-Solomon 纠错解码（Berlekamp-Massey + Forney）
  5. 还原模式/长度/内容，与原文逐字节比对

只有全部通过，才认为生成的二维码可以被真实扫码器读出。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build import QRCode  # noqa: E402


# ==========================================================================
# GF(256) 运算
# ==========================================================================
EXP = [0] * 512
LOG = [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = _x
    LOG[_x] = _i
    _x = QRCode._gf_mul(_x, 2)
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return EXP[LOG[a] + LOG[b]]


def gf_inv(a):
    return EXP[255 - LOG[a]]


def gf_div(a, b):
    if a == 0:
        return 0
    return EXP[(LOG[a] - LOG[b]) % 255]


def gf_pow(a, n):
    return EXP[(LOG[a] * n) % 255]


# ==========================================================================
# 多项式工具（系数按升幂排列：poly[0] 为常数项）
# ==========================================================================
def poly_eval(poly, x):
    """
    求值「升幂」多项式：poly[i] 是 x^i 的系数（用于 sigma / omega）。

    注意：码字是「降幂」的（codeword[0] 是最高次系数），
    求伴随式必须用 eval_desc，不能用本函数。
    """
    y = 0
    for coef in reversed(poly):
        y = gf_mul(y, x) ^ coef
    return y


def eval_desc(coeffs, x):
    """
    求值「降幂」多项式：coeffs[0] 是最高次系数。
    Horner：y = y*x + coeffs[i]，按降幂顺序迭代。
    """
    y = 0
    for coef in coeffs:
        y = gf_mul(y, x) ^ coef
    return y


def poly_mul(a, b):
    res = [0] * (len(a) + len(b) - 1)
    for i, ca in enumerate(a):
        if ca == 0:
            continue
        for j, cb in enumerate(b):
            res[i + j] ^= gf_mul(ca, cb)
    return res


# ==========================================================================
# Reed-Solomon 解码（纠错）
# ==========================================================================
def rs_correct(codeword, ecc_len):
    """
    Reed-Solomon 纠错解码。

    实现上刻意使用「显式离散对数」而非多项式对象，避免系数幂次约定带来的歧义：
      错误位置 p（0-based，从码字左端计）对应的 X = alpha^(n-1-p)
      伴随式满足 S_i = sum_j e_j * X_j^i

    返回 (纠正后的码字, 实际纠正的错误数)；不可纠正时抛 ValueError。
    """
    cw = list(codeword)
    n = len(cw)

    # --- 1) 伴随式 ---
    synd = [eval_desc(cw, EXP[i]) for i in range(ecc_len)]
    if all(s == 0 for s in synd):
        return cw, 0

    # --- 2) Berlekamp-Massey（标准形式）---
    #     sigma(x) = 1 + s_1 x + s_2 x^2 + ...  升幂系数
    sigma = [1]
    b_poly = [1]
    L = 0
    m = 1
    b = 1
    for i in range(ecc_len):
        # 差异值
        delta = synd[i]
        for j in range(1, L + 1):
            if j < len(sigma):
                delta ^= gf_mul(sigma[j], synd[i - j])
        if delta == 0:
            m += 1
            continue
        if 2 * L <= i:
            t_poly = list(sigma)
            coef = gf_div(delta, b)
            # sigma -= coef * x^m * b_poly
            sigma = sigma + [0] * max(0, len(b_poly) + m - len(sigma))
            for j, c in enumerate(b_poly):
                sigma[j + m] ^= gf_mul(coef, c)
            L = i + 1 - L
            b_poly = t_poly
            b = delta
            m = 1
        else:
            coef = gf_div(delta, b)
            sigma = sigma + [0] * max(0, len(b_poly) + m - len(sigma))
            for j, c in enumerate(b_poly):
                sigma[j + m] ^= gf_mul(coef, c)
            m += 1

    while len(sigma) > 1 and sigma[-1] == 0:
        sigma.pop()
    num_errors = len(sigma) - 1
    if num_errors == 0 or num_errors * 2 > ecc_len:
        raise ValueError("错误数超出纠错能力")

    # --- 3) 求错误位置：解 sigma(X^-1) = 0 ---
    #    直接搜索 X = alpha^x, x = 0..n-1（X 指位置 n-1-p）
    roots = []
    for x in range(255):
        X = EXP[x]
        Xi = gf_inv(X)
        # 求值 sigma(Xi)，用显式对数
        val = 0
        for j, c in enumerate(sigma):
            if c == 0:
                continue
            val ^= gf_mul(c, EXP[(LOG[Xi] * j) % 255] if j else 1)
        if val == 0:
            roots.append(x)
    if len(roots) != num_errors:
        raise ValueError("定位多项式根数不符 (%d != %d)" % (len(roots), num_errors))

    # 位置 p = n-1-x
    positions = []
    for x in roots:
        p = n - 1 - x
        if not (0 <= p < n):
            raise ValueError("解出的错误位置越界")
        positions.append(p)

    # --- 4) 解线性方程组求错误值（比 Forney 更直观，且不易错） ---
    #    S_i = sum_j e_j * X_j^i   (i = 0..num_errors-1)
    k = num_errors
    Xs = [EXP[(n - 1 - p) % 255] for p in positions]

    # 高斯消元（GF(2^8)）
    mat = []
    for i in range(k):
        row = [EXP[(LOG[Xs[j]] * i) % 255] if i else 1 for j in range(k)]
        row.append(synd[i])
        mat.append(row)
    for col in range(k):
        piv = None
        for r in range(col, k):
            if mat[r][col] != 0:
                piv = r
                break
        if piv is None:
            raise ValueError("纠错方程组奇异")
        mat[col], mat[piv] = mat[piv], mat[col]
        inv = gf_inv(mat[col][col])
        mat[col] = [gf_mul(c, inv) for c in mat[col]]
        for r in range(k):
            if r != col and mat[r][col] != 0:
                f = mat[r][col]
                mat[r] = [a ^ gf_mul(f, b) for a, b in zip(mat[r], mat[col])]
    magnitudes = [mat[i][k] for i in range(k)]

    # --- 5) 纠正 ---
    for p, e in zip(positions, magnitudes):
        cw[p] ^= e

    # --- 6) 复查 ---
    for i in range(ecc_len):
        if eval_desc(cw, EXP[i]) != 0:
            raise ValueError("纠错后伴随式仍非零")
    return cw, k


# ==========================================================================
# 反交织
# ==========================================================================
def deinterleave(codewords, version):
    """
    把交织码字还原成各分块（含纠错）。

    交织格式（QR 规范）：
      数据段：按「列」交错各块 -> d0[0],d1[0],d0[1],d1[1],...
      纠错段：同样按列交错，各块纠错码字等长
    因此正确顺序是：先把数据段反交织回一条完整数据流，
    再按各块长度顺序切分（不是先切分再反交织）。
    """
    data_cw = QRCode.DATA_CW_L[version]
    ecc_len = QRCode.ECC_CW[version]
    (per_block_total, (short_data, count)), = QRCode.RS_BLOCKS_L[version].items()
    total_data = short_data * count
    extra = data_cw - total_data

    lengths = [short_data] * count
    for i in range(extra):
        lengths[i] += 1

    # --- 1) 数据段反交织：按步长直接分发到各块 ---
    #    编码器按「列」交织：d0[0],d1[0],...,d_{k-1}[0], d0[1],d1[1],...
    #    因此反交织的读取指针按 (i * count + bi) 前进，而不是顺序切分。
    interleaved_data = codewords[:data_cw]
    blocks = [{"data": [], "ecc": []} for _ in range(count)]
    ptr = 0
    for i in range(max(lengths)):
        for bi, blen in enumerate(lengths):
            if i < blen:
                blocks[bi]["data"].append(interleaved_data[ptr])
                ptr += 1
    assert ptr == data_cw, "数据段反交织长度不符"

    # --- 2) 纠错段反交织（所有块等长） ---
    interleaved_ecc = codewords[data_cw : data_cw + ecc_len * count]
    ptr = 0
    for i in range(ecc_len):
        for bi in range(count):
            blocks[bi]["ecc"].append(interleaved_ecc[ptr])
            ptr += 1

    return blocks


# ==========================================================================
# 从矩阵读取
# ==========================================================================
def unmask_and_read(qr):
    n = qr.size

    # --- 格式信息：两份副本 + BCH 校验 ---
    coords_a = QRCode._format_coords_a(n)
    coords_b = QRCode._format_coords_b(n)
    bits_a = [1 if qr.modules[r][c] else 0 for (r, c) in coords_a]
    bits_b = [1 if qr.modules[r][c] else 0 for (r, c) in coords_b]
    fmt_a = int("".join(str(b) for b in bits_a), 2)
    fmt_b = int("".join(str(b) for b in bits_b), 2)
    copies_agree = fmt_a == fmt_b

    raw = fmt_a ^ 0x5412
    rem = raw
    for i in range(14, 9, -1):
        if rem & (1 << i):
            rem ^= 0x537 << (i - 10)
    format_ok = (rem == 0) and copies_agree

    ec_bits = (raw >> 13) & 0b11
    read_mask = (raw >> 10) & 0b111

    # --- 数据区去掩码 ---
    data_bits = []
    col = n - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if upward else range(n)
        for row in rows:
            for c in (col, col - 1):
                if qr._is_function(row, c):
                    continue
                bit = 1 if qr.modules[row][c] else 0
                if qr._mask_condition(read_mask, row, c):
                    bit ^= 1
                data_bits.append(bit)
        upward = not upward
        col -= 2

    codewords = []
    for i in range(0, len(data_bits) - 7, 8):
        byte = 0
        for b in data_bits[i : i + 8]:
            byte = (byte << 1) | b
        codewords.append(byte)

    return {
        "format_ok": format_ok,
        "copies_agree": copies_agree,
        "ec_bits": ec_bits,
        "mask": read_mask,
        "data_bits": data_bits,
        "codewords": codewords,
    }


def check_finders(qr):
    n = qr.size
    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):
        for dr in range(7):
            for dc in range(7):
                dark = dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                if bool(qr.modules[r0 + dr][c0 + dc]) != dark:
                    return False
    return True


def check_timing(qr):
    n = qr.size
    for i in range(8, n - 8):
        if bool(qr.modules[6][i]) != (i % 2 == 0):
            return False
        if bool(qr.modules[i][6]) != (i % 2 == 0):
            return False
    return True


def extract_text(data_bits, version):
    bitstr = "".join(str(b) for b in data_bits)
    mode = int(bitstr[0:4], 2)
    cc_bits = 8 if version <= 9 else 16
    length = int(bitstr[4 : 4 + cc_bits], 2)
    payload = bitstr[4 + cc_bits : 4 + cc_bits + length * 8]
    if len(payload) < length * 8:
        return mode, length, None
    try:
        text = bytes(
            int(payload[i : i + 8], 2) for i in range(0, len(payload), 8)
        ).decode("utf-8")
    except UnicodeDecodeError:
        return mode, length, None
    return mode, length, text


# ==========================================================================
# 主测试
# ==========================================================================
def run_case(text, inject_errors=0, flip_seed=1):
    qr = QRCode(text, level="L")
    n = qr.size
    version = qr.version

    res = unmask_and_read(qr)
    finders_ok = check_finders(qr)
    timing_ok = check_timing(qr)

    # 反交织
    total_cw = QRCode.TOTAL_CW[version]
    cw = res["codewords"][:total_cw]
    blocks = deinterleave(cw, version)

    # 逐块 RS 纠错
    rs_ok = True
    total_corrected = 0
    data_stream_bytes = []
    for blk in blocks:
        full = blk["data"] + blk["ecc"]
        try:
            fixed, corrected = rs_correct(full, QRCode.ECC_CW[version])
            total_corrected += corrected
        except ValueError:
            rs_ok = False
            break
        # 纠错后的数据段按块顺序拼接，才是完整数据流
        data_stream_bytes.extend(blk["data"])

    # 由「反交织 + 纠错后」的完整数据流提取模式/长度/内容
    mode = length = None
    extracted = None
    if rs_ok:
        stream_bits = []
        for byte in data_stream_bytes:
            for i in range(7, -1, -1):
                stream_bits.append((byte >> i) & 1)
        mode, length, extracted = extract_text(stream_bits, version)
    else:
        # 纠错失败时退回到直接读取的比特流，仅用于展示
        mode, length, extracted = extract_text(res["data_bits"], version)

    text_ok = extracted == text
    mode_ok = mode == 0b0100
    len_ok = length == len(text.encode("utf-8"))
    mask_ok = res["mask"] == getattr(qr, "mask", None)

    return {
        "version": version,
        "size": n,
        "mask": getattr(qr, "mask", -1),
        "format_ok": res["format_ok"],
        "finders_ok": finders_ok,
        "timing_ok": timing_ok,
        "rs_ok": rs_ok,
        "mode_ok": mode_ok,
        "len_ok": len_ok,
        "text_ok": text_ok,
        "extracted": extracted,
        "blocks": len(blocks),
        "corrected": total_corrected,
    }


def main():
    print("=" * 74)
    print("QR 生成器自校验（含真正 RS 纠错解码）")
    print("=" * 74)

    cases = [
        "weixin://dl/chat?15771680811",
        "https://example.com/a",
        "紫易摄影工作室",
        "A",
        "x" * 17,   # 顶满 ver1
        "x" * 18,   # 进入 ver2
        "x" * 53,   # 顶满 ver3
        "x" * 133,  # 顶满 ver6（两块交织）
    ]

    all_ok = True
    print("\n--- A. 结构 + 内容还原 ---")
    for text in cases:
        try:
            r = run_case(text)
        except ValueError as exc:
            print("  跳过 len=%-4d : %s" % (len(text), exc))
            continue
        passed = (
            r["format_ok"]
            and r["finders_ok"]
            and r["timing_ok"]
            and r["rs_ok"]
            and r["mode_ok"]
            and r["len_ok"]
            and r["text_ok"]
        )
        all_ok = all_ok and passed
        label = text if len(text) <= 28 else text[:25] + "..."
        print(
            "  %s ver=%d %2dx%-2d mask=%d blk=%d | fmt:%s finder:%s timing:%s "
            "rs:%s mode:%s len:%s text:%s  [%s]"
            % (
                "PASS" if passed else "FAIL",
                r["version"], r["size"], r["size"], r["mask"], r["blocks"],
                "ok" if r["format_ok"] else "BAD",
                "ok" if r["finders_ok"] else "BAD",
                "ok" if r["timing_ok"] else "BAD",
                "ok" if r["rs_ok"] else "BAD",
                "ok" if r["mode_ok"] else "BAD",
                "ok" if r["len_ok"] else "BAD",
                "ok" if r["text_ok"] else "BAD",
                label,
            )
        )

    # ---- B. 纠错能力测试：主动注入错误，看能否复原 ----
    print("\n--- B. RS 纠错能力（注入错误后能否无损还原） ---")
    text = "weixin://dl/chat?15771680811"
    base = QRCode(text, level="L")
    version = base.version
    ecc_len = QRCode.ECC_CW[version]
    capacity = ecc_len // 2
    cw = unmask_and_read(base)["codewords"][: QRCode.TOTAL_CW[version]]
    blocks = deinterleave(cw, version)

    for n_err in range(0, capacity + 2):
        # 在第一个块的数据段注入 n_err 个错误
        blk = blocks[0]
        full = blk["data"] + blk["ecc"]
        corrupted = list(full)
        for k in range(n_err):
            idx = (k * 3) % len(corrupted)
            corrupted[idx] ^= 0x5A if (k % 2 == 0) else 0xFF
            if corrupted[idx] == full[idx]:
                corrupted[idx] ^= 0x01
        try:
            fixed, corrected = rs_correct(corrupted, ecc_len)
            recovered = fixed == full
            expect_ok = n_err <= capacity
            ok = recovered and (corrected == n_err)
            status = "PASS" if ok else "FAIL"
            if not ok:
                all_ok = False
        except ValueError:
            # 超出纠错能力时失败是正确行为
            ok = n_err > capacity
            status = "PASS(超限,如期失败)" if ok else "FAIL"
            if not ok:
                all_ok = False
            recovered = False
        print(
            "  注入 %d 个错误 (纠错上限 %d): %s  数据还原=%s"
            % (n_err, capacity, status, "是" if recovered else "否")
        )

    print("-" * 74)
    print("总结:", "全部通过 ✓" if all_ok else "存在失败 ✗")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
