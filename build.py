# -*- coding: utf-8 -*-
"""
紫易摄影工作室 · 静态站点生成器

生成：index.html / works.html / 7 个作品详情页 / assets/css / assets/js
另生成一个真实的微信二维码 PNG（自实现 QR 编码，无第三方依赖）。

布局参数仿照 feiyunshan.com 的 template7 / workDetails 模板。
"""
import os
import sys

# --------------------------------------------------------------------------
# 路径
# --------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(ROOT, "assets", "images")
QR_PATH = os.path.join(IMG_DIR, "qrcode.png")

# --------------------------------------------------------------------------
# 品牌信息
# --------------------------------------------------------------------------
BRAND = {
    "name": "紫易摄影工作室",
    "short": "紫易",
    "mark": "紫易",
    "en": "ZIYI STUDIO",
    "wechat": "15771680811",
    "phone": "",
    "address": "",
    "slogan": "一个人就是一个团队！",
    "intro": (
        "从晨光里的第一缕妆发，到宴席散场时最后一张合影，我们全程跟拍、"
        "独立成片。没有层层转包，没有流水线拍摄——从前期沟通、现场记录到后期调色，"
        "由同一位摄影师贯穿始终。一个人就是一个团队，也因此更懂你想要的画面。"
    ),
    "copyright": "COPYRIGHT (©) 紫易摄影工作室",
}

# --------------------------------------------------------------------------
# 作品分类
# --------------------------------------------------------------------------
CATEGORIES = [
    {
        "slug": "wedding",
        "name": "婚纱照",
        "en": "WEDDING",
        "cover": "wedding-wedding1.jpg",
        "title": "城市里的白纱",
        "date": "2025-04-18",
        "desc": "光落在白纱上的那一刻，所有的准备都有了答案。",
        "note": "拍摄于午后至黄昏，外景自然光为主。",
    },
    {
        "slug": "engagement",
        "name": "订婚",
        "en": "ENGAGEMENT",
        "cover": "engagement-engagement1.jpg",
        "title": "订婚仪式记录",
        "date": "2025-03-22",
        "desc": "两家人坐在一起，把一句承诺说成了往后余生。",
        "note": "室内暖光环境，抓拍为主。",
    },
    {
        "slug": "registration",
        "name": "领证",
        "en": "REGISTRATION",
        "cover": "registration-registration1.jpg",
        "title": "领证那天",
        "date": "2025-05-09",
        "desc": "红本子拿到手的那一刻，笑是藏不住的。",
        "note": "民政局跟拍 + 外景补拍。",
    },
    {
        "slug": "hanfu",
        "name": "汉服",
        "en": "HANFU",
        "cover": "hanfu-hanfu1.jpg",
        "title": "园林里的汉服",
        "date": "2025-04-02",
        "desc": "衣袂扫过青石阶，园林忽然就有了旧时光的样子。",
        "note": "园林实景拍摄，建议清晨入园避开人流。",
    },
    {
        "slug": "street",
        "name": "街拍",
        "en": "STREET",
        "cover": "street-street1.jpg",
        "title": "一个人的街道",
        "date": "2025-06-04",
        "desc": "我喜欢春天的花，夏天的树，秋天的黄昏，冬天的阳光，每天的你。",
        "note": "城市街拍，随走随拍。",
    },
    {
        "slug": "birthday",
        "name": "满岁宴",
        "en": "BIRTHDAY",
        "cover": "birthday-birthday1.jpg",
        "title": "宝宝满岁宴",
        "date": "2025-02-16",
        "desc": "一年前的今天你刚学会哭，现在你已经会追着气球跑了。",
        "note": "宴会全程记录，含抓周环节。",
    },
    {
        "slug": "events",
        "name": "活动",
        "en": "EVENTS",
        "cover": "events-events1.jpg",
        "title": "年度活动现场",
        "date": "2025-01-11",
        "desc": "把一整晚的热闹，收进几百张照片里。",
        "note": "商业活动现场跟拍。",
    },
]

# 每个分类里可用的图片文件（本示例各分类 1 张）
CATEGORY_FILES = {
    "wedding": ["wedding-wedding1.jpg"],
    "engagement": ["engagement-engagement1.jpg"],
    "registration": ["registration-registration1.jpg"],
    "hanfu": ["hanfu-hanfu1.jpg"],
    "street": ["street-street1.jpg"],
    "birthday": ["birthday-birthday1.jpg"],
    "events": ["events-events1.jpg"],
}

HOME_FEATURED = ["wedding", "hanfu", "street", "events"]

HERO_IMAGE = "wedding-wedding1.jpg"


# ==========================================================================
# 内联 SVG 图标
# ==========================================================================
def icon(name):
    icons = {
        "wechat": (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.7 3C4.9 3 1.8 5.6 1.8 8.8c0 1.8 1 3.4 2.6 4.5l-.7 2.1 2.4-1.2c.8.2 1.6.4 2.5.4h.6c-.2-.5-.3-1.1-.3-1.7 0-3.1 3-5.6 6.7-5.6h.6C15.6 4.8 12.4 3 8.7 3Zm-2.4 3.3c.5 0 .9.4.9.9s-.4.9-.9.9-.9-.4-.9-.9.4-.9.9-.9Zm4.9 0c.5 0 .9.4.9.9s-.4.9-.9.9-.9-.4-.9-.9.4-.9.9-.9Z"/><path d="M22.2 12.9c0-2.7-2.7-4.9-5.9-4.9s-5.9 2.2-5.9 4.9 2.7 4.9 5.9 4.9c.7 0 1.4-.1 2-.3l1.9 1-.5-1.7c1.5-.9 2.5-2.3 2.5-3.9Zm-7.9-1.4c.4 0 .7.3.7.7s-.3.7-.7.7-.7-.3-.7-.7.3-.7.7-.7Zm4 0c.4 0 .7.3.7.7s-.3.7-.7.7-.7-.3-.7-.7.3-.7.7-.7Z"/></svg>'
        ),
        "weibo": (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 20.5c-4 0-7.3-1.9-7.3-4.3 0-1.3.8-2.7 2.2-4C7 10.8 9.5 9.6 11.3 10c.8.2 1.4-.5 1.9-1.5.5-1.1.9-2.3 2-2.6 1.5-.4 3.1.3 4 1.6l-1.6 1.1c-.5-.7-1.3-1-2-.8-.4.1-.7.7-1 1.5-.7 1.7-1.7 3-3.4 2.5-1.1-.3-3 .6-4.4 1.7-1 .8-1.5 1.7-1.5 2.3 0 1.3 2.3 2.6 5.2 2.6 3.8 0 6.4-2.2 6.4-3.4 0-.6-.5-.9-1.3-1l.3-1.9c1.9.2 3.2 1.3 3.2 2.9 0 2.4-3.5 4.9-8.6 4.9Z"/><circle cx="9.4" cy="15.2" r="1.5"/><path d="M18.9 3.1c1.9.5 3 2.4 2.5 4.3l-1.9-.5c.2-.9-.3-1.8-1.1-2l.5-1.8Z"/></svg>'
        ),
        "douyin": (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M16.2 2h-2.6v12.5a2.6 2.6 0 1 1-2.2-2.6V9.3a5 5 0 1 0 4.2 4.9V8.4a6 6 0 0 0 3.4 1.1V7a3.6 3.6 0 0 1-2.8-5Z"/></svg>'
        ),
        "xiaohongshu": (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5.5h2.3v6.1c0 1.5-.6 2.4-1.9 2.4-.6 0-1.1-.1-1.7-.4l.4-1.9c.3.1.6.2.8.2.2 0 .4-.1.4-.5V5.5Zm4.9 0h2.3v4.2l3.2-4.2h2.8l-3.4 4.3 3.6 5.1h-2.8l-2.4-3.5-1 1.2v2.3H7.9V5.5Zm9.5 0H22v2.1h-2.9v2h2.6v2.1h-2.6v4.1h-2.7V5.5Z"/></svg>'
        ),
        "share": (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 15.6c-.8 0-1.5.3-2 .8l-6.2-3.5c.1-.3.1-.6.1-.9s0-.6-.1-.9L16 7.6c.5.5 1.2.8 2 .8a2.9 2.9 0 1 0-2.9-2.9c0 .3 0 .6.1.9L9 9.9A2.9 2.9 0 1 0 9 14l6.2 3.6c-.1.3-.1.5-.1.8A2.9 2.9 0 1 0 18 15.6Z"/></svg>'
        ),
        "arrow-up": (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg>'
        ),
        "zoom": (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M16.5 16.5 21 21M11 8v6M8 11h6"/></svg>'
        ),
    }
    return icons.get(name, "")


# ==========================================================================
# 极简 QR 编码器（字节模式）——用于生成微信二维码
# 参照 ISO/IEC 18004，仅实现版本 1-6、纠错等级 L，足够容纳短文本。
# ==========================================================================

# GF(256) 的 alpha 幂表：EXP_TABLE[i] = alpha^i（扩展到 512 以便下标相加不越界）
EXP_TABLE = [0] * 512
_log = [0] * 256
_v = 1
for _i in range(255):
    EXP_TABLE[_i] = _v
    _log[_v] = _i
    # 乘以 alpha(x=2)，模本原多项式 0x11D
    _hi = _v & 0x80
    _v = (_v << 1) & 0xFF
    if _hi:
        _v ^= 0x1D
for _i in range(255, 512):
    EXP_TABLE[_i] = EXP_TABLE[_i - 255]


class QRCode:
    """
    字节模式 QR 编码器，纠错等级 L。
    RS 分块表取自 ISO/IEC 18004 表 13-22（等级 L）。
    block 结构 = (每块数据码字数, 该规格块数)；短块比长块少 1 个数据码字，
    长块的最后一个数据码字不参与交织。
    """
    # 版本 -> {每块总码字: (每块数据码字, 块数)}
    # 例：ver5 = 1 块 108 数据 + 26 纠错 = 134
    RS_BLOCKS_L = {
        1: {26: (19, 1)},
        2: {44: (34, 1)},
        3: {70: (55, 1)},
        4: {100: (80, 1)},
        5: {134: (108, 1)},
        6: {86: (68, 2)},
    }
    # 各版本「每块总码字」与「纠错码字数」
    TOTAL_CW = {1: 26, 2: 44, 3: 70, 4: 100, 5: 134, 6: 172}
    ECC_CW = {1: 7, 2: 10, 3: 15, 4: 20, 5: 26, 6: 18}
    # 等级 L 的数据码字总容量
    DATA_CW_L = {1: 19, 2: 34, 3: 55, 4: 80, 5: 108, 6: 136}
    # 字节模式可容纳的字节数
    # = floor((数据码字*8 - 4(模式) - 8(计数, ver<=9)) / 8)
    # ver6: (136*8 - 4 - 8)/8 = 133（注意不是 134，表头占了 12 位）
    DATA_BYTES_L = {1: 17, 2: 32, 3: 53, 4: 78, 5: 106, 6: 133}
    # 对齐图案中心坐标
    ALIGN = {
        1: [],
        2: [6, 18],
        3: [6, 22],
        4: [6, 26],
        5: [6, 30],
        6: [6, 34],
    }

    def __init__(self, text, level="L"):
        if level != "L":
            raise ValueError("本编码器仅实现纠错等级 L")
        self.text = text.encode("utf-8")
        self.level = level
        self.version = None
        for v in range(1, 7):
            if len(self.text) <= self.DATA_BYTES_L[v]:
                self.version = v
                break
        if self.version is None:
            raise ValueError("文本过长，超出本编码器支持的版本范围")

        self.size = self.version * 4 + 17
        self.modules = [[None] * self.size for _ in range(self.size)]
        self.blocks = self._rs_blocks()
        self._build()

    def _rs_blocks(self):
        """返回每个块的数据码字长度列表。"""
        v = self.version
        data_cw = self.DATA_CW_L[v]
        # spec: {每块总码字: (每块数据码字, 块数)}
        (per_block_total, (short_data, count)), = self.RS_BLOCKS_L[v].items()
        total_data = short_data * count
        extra = data_cw - total_data  # 需要加长的块数
        lengths = [short_data] * count
        for i in range(extra):
            lengths[i] += 1
        return [{"data_len": L} for L in lengths]

    # ---------------- GF(256) 运算 ----------------
    @staticmethod
    def _gf_mul(a, b):
        p = 0
        for _ in range(8):
            if b & 1:
                p ^= a
            hi = a & 0x80
            a = (a << 1) & 0xFF
            if hi:
                a ^= 0x1D
            b >>= 1
        return p

    @classmethod
    def _rs_generator(cls, degree):
        """
        生成多项式 g(x) = (x-a^0)(x-a^1)...(x-a^(degree-1))
        返回「降幂」系数列表，g[0] == 1，长度 degree+1。
        """
        g = [1]
        for i in range(degree):
            # 乘以 (x + a^i)
            new = [0] * (len(g) + 1)
            for j in range(len(g)):
                new[j] ^= g[j]  # x 项
                new[j + 1] ^= cls._gf_mul(g[j], EXP_TABLE[i])  # a^i 项
            g = new
        return g

    @classmethod
    def _rs_encode(cls, data, ecc_len):
        """标准 RS 编码：返回 ecc_len 个纠错码字。"""
        gen = cls._rs_generator(ecc_len)
        rem = [0] * ecc_len
        for byte in data:
            factor = byte ^ rem[0]
            rem = rem[1:] + [0]
            for i in range(ecc_len):
                rem[i] ^= cls._gf_mul(gen[i + 1], factor)
        return rem

    # ---------------- 数据编码 ----------------
    def _codewords(self):
        v = self.version
        data_cw = self.DATA_CW_L[v]
        ecc_len = self.ECC_CW[v]

        bits = []

        def put(value, length):
            for i in range(length - 1, -1, -1):
                bits.append((value >> i) & 1)

        # 模式指示符：字节模式 = 0100
        put(0b0100, 4)
        # 字符计数指示符
        cc_bits = 8 if v <= 9 else 16
        put(len(self.text), cc_bits)
        for b in self.text:
            put(b, 8)

        # 结束符
        total_bits = data_cw * 8
        for _ in range(min(4, total_bits - len(bits))):
            bits.append(0)
        # 补齐到字节
        while len(bits) % 8:
            bits.append(0)
        # 填充码字
        pad = [0xEC, 0x11]
        i = 0
        while len(bits) < total_bits:
            put(pad[i % 2], 8)
            i += 1

        data = []
        for i in range(0, len(bits), 8):
            byte = 0
            for b in bits[i : i + 8]:
                byte = (byte << 1) | b
            data.append(byte)

        # --- 分块 + 每块算纠错 ---
        blocks = []
        pos = 0
        for blk in self.blocks:
            blen = blk["data_len"]
            chunk = data[pos : pos + blen]
            pos += blen
            blocks.append({"data": chunk, "ecc": self._rs_encode(chunk, ecc_len)})

        # --- 交织：数据码字按列取，短块缺失的跳过 ---
        out = []
        max_data = max(len(b["data"]) for b in blocks)
        for i in range(max_data):
            for b in blocks:
                if i < len(b["data"]):
                    out.append(b["data"][i])
        # 纠错码字全部同长，直接按列交织
        for i in range(ecc_len):
            for b in blocks:
                out.append(b["ecc"][i])
        return out

    # ---------------- 矩阵构建 ----------------
    def _set(self, r, c, val):
        self.modules[r][c] = bool(val)

    def _finder(self, r, c):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = r + dr, c + dc
                if not (0 <= rr < self.size and 0 <= cc < self.size):
                    continue
                inside = 0 <= dr <= 6 and 0 <= dc <= 6
                if not inside:
                    self._set(rr, cc, 0)
                    continue
                dark = (
                    dr in (0, 6)
                    or dc in (0, 6)
                    or (2 <= dr <= 4 and 2 <= dc <= 4)
                )
                self._set(rr, cc, dark)

    def _align(self, r, c):
        for dr in range(-2, 3):
            for dc in range(-2, 3):
                dark = max(abs(dr), abs(dc)) != 1
                self._set(r + dr, c + dc, dark)

    def _build(self):
        n = self.size
        # 定位图案
        self._finder(0, 0)
        self._finder(0, n - 7)
        self._finder(n - 7, 0)
        # 校正图案
        centers = self.ALIGN[self.version]
        for r in centers:
            for c in centers:
                if (r < 8 and c < 8) or (r < 8 and c > n - 9) or (r > n - 9 and c < 8):
                    continue
                self._align(r, c)
        # 时序图案
        for i in range(8, n - 8):
            self._set(6, i, i % 2 == 0)
            self._set(i, 6, i % 2 == 0)
        # 固定的暗模块
        self._set(n - 8, 8, 1)

        # 预留格式信息区域（用独立的函数模块表标记，避免与数据区混淆）
        self.func_map = [[False] * n for _ in range(n)]
        for i in range(9):
            self.func_map[8][i] = True
            self.func_map[i][8] = True
        for i in range(8):
            self.func_map[8][n - 1 - i] = True
            self.func_map[n - 1 - i][8] = True
        # 暗模块
        self.func_map[n - 8][8] = True

        # 放置数据（按 _is_function 与读取端保持完全一致）
        cw = self._codewords()
        bits = []
        for byte in cw:
            for i in range(7, -1, -1):
                bits.append((byte >> i) & 1)

        idx = 0
        col = n - 1
        upward = True
        while col > 0:
            if col == 6:  # 跳过垂直时序线
                col -= 1
            rows = range(n - 1, -1, -1) if upward else range(n)
            for row in rows:
                for c in (col, col - 1):
                    if self._is_function(row, c):
                        continue
                    bit = bits[idx] if idx < len(bits) else 0
                    idx += 1
                    self.modules[row][c] = bool(bit)
            upward = not upward
            col -= 2

        # 兜底：仍未赋值的模块（应为 0）补 False，保证矩阵完整
        for r in range(n):
            for c in range(n):
                if self.modules[r][c] is None:
                    self.modules[r][c] = False

        self._apply_mask()

    def _mask_condition(self, mask, r, c):
        if mask == 0:
            return (r + c) % 2 == 0
        if mask == 1:
            return r % 2 == 0
        if mask == 2:
            return c % 3 == 0
        if mask == 3:
            return (r + c) % 3 == 0
        if mask == 4:
            return (r // 2 + c // 3) % 2 == 0
        if mask == 5:
            return (r * c) % 2 + (r * c) % 3 == 0
        if mask == 6:
            return ((r * c) % 2 + (r * c) % 3) % 2 == 0
        return ((r + c) % 2 + (r * c) % 3) % 2 == 0

    def _format_bits(self, mask):
        # 纠错等级 L=01, M=00
        ec_bits = {"L": 0b01, "M": 0b00}[self.level]
        data = (ec_bits << 3) | mask
        rem = data << 10
        # BCH(15,5) 生成多项式 0x537
        for i in range(14, 9, -1):
            if rem & (1 << i):
                rem ^= 0x537 << (i - 10)
        return ((data << 10) | rem) ^ 0x5412

    def _apply_mask(self):
        """
        在 8 个候选掩码中择优选惩罚分最低者。

        关键：候选网格必须与它对应的掩码「成对」保存。
        若只记录掩码而网格取自最后一次迭代，就会写入与格式信息不符的掩码，
        导致数据区被错误的掩码翻转（读出来全是反的）。
        """
        n = self.size
        pristine = [row[:] for row in self.modules]
        best = None
        best_score = None
        best_mask = 0
        for mask in range(8):
            # 从原始状态出发：先写该掩码的格式信息，再按该掩码翻转数据区
            self.modules = [row[:] for row in pristine]
            self._write_format(mask)
            for r in range(n):
                for c in range(n):
                    if self._is_function(r, c):
                        continue
                    if self._mask_condition(mask, r, c):
                        self.modules[r][c] = not self.modules[r][c]
            score = self._penalty()
            if best_score is None or score < best_score:
                best_score = score
                best_mask = mask
                best = [row[:] for row in self.modules]
        # 成对应用最优结果
        self.modules = best if best is not None else pristine
        self.mask = best_mask

    # 格式信息坐标表（按 ISO/IEC 18004 图 25 的位序，bit0 = 最高位）
    # 返回 (bit 序号 0..14) -> 坐标列表，bit0 是该 15 位串的最高位
    @staticmethod
    def _format_coords_a(n):
        """第 1 份格式信息：左上角"""
        return [
            (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
            (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
        ]

    @staticmethod
    def _format_coords_b(n):
        """第 2 份格式信息：左下角竖排 + 右上角横排"""
        return [
            (n - 1, 8), (n - 2, 8), (n - 3, 8), (n - 4, 8),
            (n - 5, 8), (n - 6, 8), (n - 7, 8),
            (8, n - 8), (8, n - 7), (8, n - 6), (8, n - 5),
            (8, n - 4), (8, n - 3), (8, n - 2), (8, n - 1),
        ]

    def _write_format(self, mask):
        """写入两份格式信息。bit0 为最高位，与规范一致。"""
        n = self.size
        fmt = self._format_bits(mask)
        # bit0 是最高位 -> 逐位取 MSB
        seq = [(fmt >> (14 - i)) & 1 for i in range(15)]
        for (r, c), bit in zip(self._format_coords_a(n), seq):
            self.modules[r][c] = bool(bit)
        for (r, c), bit in zip(self._format_coords_b(n), seq):
            self.modules[r][c] = bool(bit)
        # 固定的暗模块
        self.modules[n - 8][8] = True

    def _is_function(self, r, c):
        """
        判断某模块是否属于「功能图形」（不承载数据）。
        必须与规范精确一致：多标一个模块就会少放一位数据，导致整个码字错位。
        """
        n = self.size

        # 三个定位图案 + 分隔符（各占 8x8 包围盒）
        if r < 8 and c < 8:
            return True
        if r < 8 and c >= n - 8:
            return True
        if r >= n - 8 and c < 8:
            return True

        # 时序图案：第 6 行 / 第 6 列，范围 8 .. n-9
        if r == 6 and 8 <= c <= n - 9:
            return True
        if c == 6 and 8 <= r <= n - 9:
            return True

        # 校正图案（版本 >= 2）
        centers = self.ALIGN[self.version]
        for ar in centers:
            for ac in centers:
                # 跳过与定位图案重叠的三处
                if (ar < 8 and ac < 8) or (ar < 8 and ac > n - 9) or (ar > n - 9 and ac < 8):
                    continue
                if abs(r - ar) <= 2 and abs(c - ac) <= 2:
                    return True

        # 格式信息区域（两份副本）+ 固定暗模块
        if (r, c) in self._format_coords_a(n) or (r, c) in self._format_coords_b(n):
            return True
        if r == n - 8 and c == 8:
            return True

        return False

    def _penalty(self):
        n = self.size
        score = 0
        # 规则 1：同色连续
        for r in range(n):
            run = 1
            for c in range(1, n):
                if self.modules[r][c] == self.modules[r][c - 1]:
                    run += 1
                else:
                    if run >= 5:
                        score += 3 + (run - 5)
                    run = 1
            if run >= 5:
                score += 3 + (run - 5)
        for c in range(n):
            run = 1
            for r in range(1, n):
                if self.modules[r][c] == self.modules[r - 1][c]:
                    run += 1
                else:
                    if run >= 5:
                        score += 3 + (run - 5)
                    run = 1
            if run >= 5:
                score += 3 + (run - 5)
        # 规则 2：2x2 同色块
        for r in range(n - 1):
            for c in range(n - 1):
                v = self.modules[r][c]
                if (
                    v == self.modules[r][c + 1]
                    and v == self.modules[r + 1][c]
                    and v == self.modules[r + 1][c + 1]
                ):
                    score += 3
        return score

    def matrix(self):
        return self.modules


def make_qr_png(text, path, scale=8, border=4):
    """把 QR 矩阵渲染成 PNG；失败则返回 False，由调用方兜底。"""
    try:
        qr = QRCode(text, level="L")
    except Exception as exc:  # noqa: BLE001
        print("  ! QR 编码失败:", exc)
        return False

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("  ! 未安装 Pillow，跳过二维码生成")
        return False

    m = qr.matrix()
    n = len(m)
    side = (n + border * 2) * scale
    img = Image.new("RGB", (side, side), "white")
    draw = ImageDraw.Draw(img)
    for r in range(n):
        for c in range(n):
            if m[r][c]:
                x0 = (c + border) * scale
                y0 = (r + border) * scale
                draw.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill="black")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG", optimize=True)
    print("  二维码已生成: %s (%d bytes, version=%d)" % (path, os.path.getsize(path), qr.version))
    return True


# ==========================================================================
# HTML 片段
# ==========================================================================
def nav_html(active):
    """顶部导航 + 移动端抽屉。active 取值：home / works / about 或作品 slug。"""
    sub_items = "\n".join(
        '            <li><a href="%s.html"%s>%s</a></li>'
        % (
            c["slug"],
            ' class="is-active"' if active == c["slug"] else "",
            c["name"],
        )
        for c in CATEGORIES
    )
    drawer_items = "\n".join(
        '      <a href="%s.html"%s>%s<span style="float:right;opacity:.45">%s</span></a>'
        % (
            c["slug"],
            ' class="is-active"' if active == c["slug"] else "",
            c["name"],
            c["en"],
        )
        for c in CATEGORIES
    )

    return """  <!-- 顶部导航 -->
  <nav class="site-nav">
    <div class="nav-inner">
      <a class="brand" href="index.html" aria-label="{brand}首页">
        <span class="brand-mark">{mark}</span>
        <span>
          <span class="brand-name">{brand}</span>
          <span class="brand-sub">{en} · PHOTOGRAPHY</span>
        </span>
      </a>

      <ul class="nav-menu">
        <li><a class="nav-link{home_active}" href="index.html"><span>首页</span></a></li>
        <li>
          <a class="nav-link{works_active}" href="works.html"><span>作品</span><i class="caret">+</i></a>
          <ul class="sub-menu">
{sub_items}
          </ul>
        </li>
        <li><a class="nav-link{about_active}" href="index.html#about"><span>关于</span></a></li>
        <li><a class="nav-link" href="index.html#contact"><span>联系</span></a></li>
      </ul>

      <button class="nav-toggle" type="button" aria-label="打开菜单" aria-expanded="false" aria-controls="navDrawer">
        <i></i>
      </button>
    </div>
  </nav>

  <!-- 移动端抽屉 -->
  <aside class="nav-drawer" id="navDrawer" aria-hidden="true">
    <button class="drawer-close" type="button" aria-label="关闭菜单">×</button>
    <a href="index.html">首页</a>
    <a href="works.html">全部作品</a>
    <p class="drawer-group-title">作品分类</p>
{drawer_items}
    <p class="drawer-group-title">更多</p>
    <a href="index.html#about">关于我们</a>
    <a href="index.html#contact">联系方式</a>
  </aside>
""".format(
        brand=BRAND["name"],
        mark=BRAND["mark"],
        en=BRAND["en"],
        home_active=" is-active" if active == "home" else "",
        works_active=" is-active" if active == "works" else "",
        about_active=" is-active" if active == "about" else "",
        sub_items=sub_items,
        drawer_items=drawer_items,
    )


def footer_html():
    phone_line = (
        '          <span class="line"><b>电话：</b>%s</span>\n' % BRAND["phone"]
        if BRAND["phone"]
        else ""
    )
    address_html = (
        """      <b>地址：</b>%s
"""
        % BRAND["address"]
        if BRAND["address"]
        else """      <b>拍摄范围：</b>本地及周边城市，异地可预约差旅
"""
    )

    return """  <!-- 页脚 -->
  <footer class="site-footer" id="contact">
    <div class="footer-top">
      <div class="footer-cols">
        <div class="footer-col">
          <p class="fir-title">联系我们</p>
          <p class="fir-sub">Contact Us</p>
        </div>

        <div class="footer-col">
          <h4>关注</h4>
          <div class="social">
            <button type="button" class="social-btn" data-tip="微信" data-copy="{wechat}" aria-label="微信">{icon_wechat}</button>
            <button type="button" class="social-btn" data-tip="微博" data-soon="1" aria-label="微博">{icon_weibo}</button>
            <button type="button" class="social-btn" data-tip="抖音" data-soon="1" aria-label="抖音">{icon_douyin}</button>
            <button type="button" class="social-btn" data-tip="小红书" data-soon="1" aria-label="小红书">{icon_xhs}</button>
          </div>
        </div>

        <div class="footer-col">
          <h4>{brand}</h4>
          <span class="line"><b>微信：</b>{wechat}</span>
{phone_line}          <span class="line"><b>标语：</b>{slogan}</span>
        </div>

        <div class="footer-col qr-box">
          <img src="assets/images/qrcode.png" alt="{brand}微信二维码" width="100" height="100">
          <p>微信扫码添加</p>
        </div>
      </div>
    </div>

    <div class="footer-address">
{address_html}    </div>

    <div class="footer-bar">
      <p>{copyright}</p>
      <p>本站为静态演示站点 · 纯 HTML / CSS / 原生 JS 构建</p>
    </div>
  </footer>

  <!-- 返回顶部 -->
  <button class="to-top" type="button" aria-label="返回顶部">{icon_up}</button>

  <!-- 轻提示 -->
  <div class="toast" role="status" aria-live="polite"></div>

  <script src="assets/js/main.js"></script>
</body>
</html>
""".format(
        icon_wechat=icon("wechat"),
        icon_weibo=icon("weibo"),
        icon_douyin=icon("douyin"),
        icon_xhs=icon("xiaohongshu"),
        brand=BRAND["name"],
        wechat=BRAND["wechat"],
        slogan=BRAND["slogan"],
        phone_line=phone_line,
        address_html=address_html,
        copyright=BRAND["copyright"],
        icon_up=icon("arrow-up"),
    )


def head_html(title, desc, extra_css=""):
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="renderer" content="webkit">
  <meta name="description" content="{desc}">
  <title>{title}</title>
  <link rel="stylesheet" href="assets/css/style.css">
{extra_css}</head>
<body>
""".format(title=title, desc=desc, extra_css=extra_css)


def write(path, content):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("  写入 %s (%d bytes)" % (os.path.relpath(path, ROOT), len(content.encode("utf-8"))))


# ==========================================================================
# 首页
# ==========================================================================
def build_index(cat_map):
    head = head_html(
        "%s · %s" % (BRAND["name"], BRAND["slogan"]),
        "%s｜%s 提供婚纱照、订婚、领证、汉服、街拍、满岁宴与活动跟拍。" % (BRAND["name"], BRAND["slogan"]),
    )

    cards = []
    for c in CATEGORIES:
        cards.append(
            """        <a class="cat-card reveal" href="{slug}.html">
          <div class="thumb">
            <img src="assets/images/{cover}" alt="{name}作品" loading="lazy">
            <span class="veil"></span>
          </div>
          <div class="cap">
            <h3>{name}</h3>
            <span>{en}</span>
          </div>
        </a>""".format(**c)
        )
    cat_cards = "\n\n".join(cards)

    featured = []
    for slug in HOME_FEATURED:
        c = cat_map[slug]
        featured.append(
            """        <a class="work-item reveal" href="{slug}.html">
          <div class="frame">
            <img src="assets/images/{cover}" alt="{title}" loading="lazy">
            <span class="tag">{name}</span>
            <span class="mask"></span>
          </div>
          <span class="meta">
            <span class="t">{title}</span>
            <span class="d">{date}</span>
          </span>
        </a>""".format(**c)
        )
    featured_html = "\n\n".join(featured)

    stories = [
        ("一对新人的完整跟拍流程", "从妆发到敬酒，全程只由一位摄影师记录。"),
        ("独立摄影师，不是流水线", "自己沟通、自己拍摄、自己修图，风格不会走样。"),
        ("底片全给，不过度修图", "保留真实的肤色与光影，只做必要的调整。"),
    ]
    story_html = "\n".join(
        """        <article class="story reveal">
          <h3>{t}</h3>
          <p>{d}</p>
        </article>""".format(t=t, d=d)
        for t, d in stories
    )

    body = """{head}
{nav}
  <main>
    <!-- Hero -->
    <section class="hero">
      <div class="hero-media">
        <img src="assets/images/{hero}" alt="紫易摄影工作室作品" fetchpriority="high">
      </div>
      <div class="hero-inner">
        <p class="hero-eyebrow">{en} · PHOTOGRAPHY</p>
        <h1 class="hero-title">{brand}</h1>
        <span class="hero-divider"></span>
        <p class="hero-slogan">{slogan}</p>
        <div class="hero-actions">
          <a class="btn btn-solid" href="works.html">浏览全部作品</a>
          <a class="btn" href="#contact">联系我们</a>
        </div>
      </div>
      <span class="scroll-hint" aria-hidden="true"></span>
    </section>

    <!-- 作品分类 -->
    <section class="section" id="category">
      <div class="section-head reveal">
        <p class="en">Categories</p>
        <h2>作品分类</h2>
        <span class="bar"></span>
        <p>点击分类，进入对应的作品记录</p>
      </div>
      <div class="cat-grid">
{cat_cards}
      </div>
    </section>

    <!-- 精选作品 -->
    <section class="section" id="featured" style="padding-top:0">
      <div class="section-head reveal">
        <p class="en">Selected</p>
        <h2>近期精选</h2>
        <span class="bar"></span>
      </div>
      <div class="work-grid">
{featured_html}
      </div>
      <div class="more-btn-row reveal">
        <a class="more-btn" href="works.html">查看全部作品</a>
      </div>
    </section>

    <!-- 为什么选择 -->
    <section class="section" id="why" style="background:#fafafa;max-width:none">
      <div style="max-width:1320px;margin:0 auto">
        <div class="section-head reveal">
          <p class="en">Why Us</p>
          <h2>拍摄方式</h2>
          <span class="bar"></span>
        </div>
        <div class="story-grid">
{story_html}
        </div>
      </div>
    </section>

    <!-- 关于 -->
    <section class="about" id="about">
      <div class="section">
        <div class="about-grid">
          <div class="about-avatar reveal">
            <img src="assets/images/{about_img}" alt="{brand}摄影师" loading="lazy">
          </div>
          <div class="about-body reveal">
            <h3>{brand}</h3>
            <p class="sub">Independent Photographer</p>
            <p class="slogan">{slogan}</p>
            <p class="txt">{intro}</p>
            <div class="about-contact">
              <span><b>微信：</b>{wechat}</span>
              <span><b>拍摄：</b>婚纱 / 订婚 / 领证 / 汉服 / 街拍 / 满岁宴 / 活动</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

{footer}""".format(
        head=head,
        nav=nav_html("home"),
        hero=HERO_IMAGE,
        en=BRAND["en"],
        brand=BRAND["name"],
        slogan=BRAND["slogan"],
        cat_cards=cat_cards,
        featured_html=featured_html,
        story_html=story_html,
        about_img=cat_map["hanfu"]["cover"],
        intro=BRAND["intro"],
        wechat=BRAND["wechat"],
        footer=footer_html(),
    )

    write(os.path.join(ROOT, "index.html"), body)


# ==========================================================================
# 作品列表页
# ==========================================================================
def build_works(cat_map):
    head = head_html(
        "全部作品 - %s" % BRAND["name"],
        "%s 作品列表：婚纱照、订婚、领证、汉服、街拍、满岁宴、活动跟拍。" % BRAND["name"],
    )

    filters = [
        '        <button type="button" class="filter-item is-active" data-filter="all">全部'
        '<span class="filter-count">%d</span></button>' % len(CATEGORIES)
    ]
    for c in CATEGORIES:
        filters.append(
            '        <button type="button" class="filter-item" data-filter="{slug}">{name}'
            '<span class="filter-count">1</span></button>'.format(**c)
        )
    filter_html = "\n".join(filters)

    cells = []
    for c in CATEGORIES:
        cells.append(
            """        <a class="work-item work-cell reveal" href="{slug}.html" data-cat="{slug}">
          <div class="frame">
            <img src="assets/images/{cover}" alt="{title}" loading="lazy">
          </div>
          <div class="info">
            <p class="t">{title}</p>
            <p class="d">{date} · {name}</p>
          </div>
        </a>""".format(**c)
        )
    cell_html = "\n\n".join(cells)

    body = """{head}
{nav}
  <main>
    <section class="page-hero">
      <p class="en">Portfolio</p>
      <h1>全部作品</h1>
      <p>每一次快门，都是一段被认真对待的时光</p>
    </section>

    <section class="section" style="padding-top:56px">
      <div class="filter-bar">
{filter_html}
      </div>

      <div class="work-grid">
{cell_html}

        <p class="empty-tip" style="display:none">该分类下暂时没有作品</p>
      </div>
    </section>
  </main>

{footer}""".format(
        head=head,
        nav=nav_html("works"),
        filter_html=filter_html,
        cell_html=cell_html,
        footer=footer_html(),
    )

    write(os.path.join(ROOT, "works.html"), body)


# ==========================================================================
# 作品详情页（800px 单列图片流，仿 feiyunshan.com/work/...）
# ==========================================================================
def build_detail(cat, cat_map):
    head = head_html(
        "%s - %s" % (cat["title"], BRAND["name"]),
        "%s｜%s" % (cat["desc"], BRAND["name"]),
    )

    files = CATEGORY_FILES[cat["slug"]]

    # 图片流：每张图一个 .stream-item，带右上角放大镜按钮
    stream_items = []
    for i, fn in enumerate(files, 1):
        cap = ""
        if i == 1 and cat.get("note"):
            cap = '\n          <p class="caption">%s</p>' % cat["note"]
        stream_items.append(
            """        <div class="stream-item">
          <img src="assets/images/{fn}" alt="{title} 第{i}张" loading="{lazy}" data-lightbox="1">
          <button class="zoom" type="button" aria-label="查看大图" data-lightbox="1">{zoom}</button>{cap}
        </div>""".format(
                fn=fn,
                title=cat["title"],
                i=i,
                zoom=icon("zoom"),
                lazy="eager" if i == 1 else "lazy",
                cap=cap,
            )
        )
    stream_html = "\n".join(stream_items)

    # 更多作品：同分类其它图 + 其它分类封面，最多 5 张
    pool = []
    # 先把同分类的其它图片放进来
    for fn in files[1:]:
        pool.append((cat["slug"], cat["title"], fn))
    for c in CATEGORIES:
        if c["slug"] == cat["slug"]:
            continue
        pool.append((c["slug"], c["title"], c["cover"]))
        if len(pool) >= 8:
            break
    pool = pool[:5]

    more_html = "\n".join(
        """          <a href="{slug}.html" title="{title}">
            <img src="assets/images/{fn}" alt="{title}" loading="lazy">
          </a>""".format(slug=s, title=t, fn=f)
        for s, t, f in pool
    )

    body = """{head}
{nav}
  <main>
    <div class="stream">
      <!-- 作品信息 -->
      <div class="stream-head">
        <h1 class="work-title">{title}</h1>
        <p class="work-meta">
          <a class="cat" href="works.html?cat={slug}">#{name}</a>
          <span> · {date}</span>
        </p>
        <p class="work-desc">{desc}</p>
      </div>

      <!-- 单列图片流 -->
      <div class="stream-body">
{stream_html}
      </div>

      <!-- 操作条 -->
      <div class="work-operate">
        <span class="work-count">共 {count} 张 · {name}</span>
        <button class="share-btn" type="button" data-share="1">
          {share_icon}<span>分享</span>
        </button>
      </div>
    </div>

    <!-- 更多作品 -->
    <section class="more-works">
      <div class="inner">
        <div class="title-row">
          <span class="l">更多作品</span>
          <a class="r" href="works.html">查看全部 &gt;</a>
        </div>
        <div class="more-grid">
{more_html}
        </div>
      </div>
    </section>
  </main>

{footer}""".format(
        head=head,
        nav=nav_html(cat["slug"]),
        title=cat["title"],
        slug=cat["slug"],
        name=cat["name"],
        date=cat["date"],
        desc=cat["desc"],
        stream_html=stream_html,
        count=len(files),
        share_icon=icon("share"),
        more_html=more_html,
        footer=footer_html(),
    )

    write(os.path.join(ROOT, cat["slug"] + ".html"), body)


# ==========================================================================
# 主流程
# ==========================================================================
def main():
    print("=" * 62)
    print("紫易摄影工作室 · 静态站点生成")
    print("=" * 62)

    print("\n[1/4] 生成微信二维码")
    make_qr_png("weixin://dl/chat?%s" % BRAND["wechat"], QR_PATH)

    print("\n[2/4] 校验图片资源")
    missing = []
    for slug, files in CATEGORY_FILES.items():
        for fn in files:
            p = os.path.join(IMG_DIR, fn)
            if not os.path.exists(p):
                missing.append(fn)
    if missing:
        print("  ! 缺少图片:", ", ".join(missing))
        sys.exit(1)
    print("  全部图片就位 (%d 张)" % sum(len(v) for v in CATEGORY_FILES.values()))

    cat_map = {c["slug"]: c for c in CATEGORIES}

    print("\n[3/4] 生成页面")
    build_index(cat_map)
    build_works(cat_map)
    for c in CATEGORIES:
        build_detail(c, cat_map)

    print("\n[4/4] 完成")
    print("  站点目录: %s" % ROOT)
    print("  入口文件: index.html")


if __name__ == "__main__":
    main()
