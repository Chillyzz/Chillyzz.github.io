# -*- coding: utf-8 -*-
"""
RS 编解码一致性专项测试（单进程，不依赖 verify_qr 的 poly_eval 约定）

结论用于确认：QR 里用的 (26,19) RS 码，纠错能力是否真实可用。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import QRCode, EXP_TABLE  # noqa: E402

LOG = [0] * 256
for _i in range(255):
    LOG[EXP_TABLE[_i]] = _i


def mul(a, b):
    if a == 0 or b == 0:
        return 0
    return EXP_TABLE[LOG[a] + LOG[b]]


def syndrome(cw, ecc_len):
    """S_i = cw(alpha^i)，cw 为降幂系数"""
    out = []
    for i in range(ecc_len):
        y = 0
        for c in cw:
            y = mul(y, EXP_TABLE[i]) ^ c
        out.append(y)
    return out


def main():
    ecc_len = 7
    data = [64, 20, 16, 236, 17, 236, 17, 236, 17, 236, 17, 236, 17, 236, 17, 236, 17, 236, 17]
    gen = QRCode._rs_encode(data, ecc_len)
    cw = data + gen
    N = len(cw)
    print("=" * 68)
    print("RS(26,19) 一致性测试")
    print("=" * 68)
    print("数据:", data)
    print("纠错:", gen)
    print("码字:", cw)
    print()

    print("[1] 干净码字伴随式（应全 0）")
    s_clean = syndrome(cw, ecc_len)
    clean_ok = all(v == 0 for v in s_clean)
    print("    ", s_clean, "->", "PASS" if clean_ok else "FAIL")
    print()

    print("[2] 注入错误后伴随式应符合 S_i = e * alpha^(i*(N-1-p))")
    ok_all = True
    for p in (0, 1, 5, 18, 25):
        for e in (0x5A, 0x01, 0xFF):
            bad = list(cw)
            bad[p] ^= e
            s = syndrome(bad, ecc_len)
            expect = []
            for i in range(ecc_len):
                exp = (i * (N - 1 - p)) % 255
                expect.append(mul(e, EXP_TABLE[exp]))
            ok = s == expect
            ok_all = ok_all and ok
            if not ok:
                print("     pos=%-2d e=0x%02X  got=%s" % (p, e, s))
                print("                    want=%s" % expect)
    print("     所有 (位置, 错误值) 组合:", "PASS" if ok_all else "FAIL")
    print()

    print("[3] 由伴随式反推错误位置与错误值")
    ok_decode = True
    for p in (0, 3, 12, 25):
        for e in (0x5A, 0x11):
            bad = list(cw)
            bad[p] ^= e
            s = syndrome(bad, ecc_len)
            # 两个伴随式即可解出：S_0 = e,  S_1/S_0 = alpha^(N-1-p)
            e_hat = s[0]
            ratio = mul(s[1], 1) if e_hat == 0 else mul(s[1], EXP_TABLE[(255 - LOG[e_hat]) % 255])
            # 由 ratio 求指数
            pos_exp = LOG[ratio] if ratio != 0 else None
            p_hat = (N - 1 - pos_exp) % 255 if pos_exp is not None else None
            fixed = list(bad)
            if p_hat is not None and 0 <= p_hat < N:
                fixed[p_hat] ^= e_hat
            ok = fixed == cw and p_hat == p
            ok_decode = ok_decode and ok
            print(
                "     pos=%-2d e=0x%02X -> 解得 e=0x%02X pos=%s  还原:%s  %s"
                % (p, e, e_hat, p_hat, "是" if fixed == cw else "否", "PASS" if ok else "FAIL")
            )
    print()
    all_pass = clean_ok and ok_all and ok_decode
    print("总结:", "全部通过 ✓" if all_pass else "存在失败 ✗")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
