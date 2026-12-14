# -*- coding: utf-8 -*-
"""
生成页头品牌锁形图 assets/images/首页/logo.png

合成素材（都在 assets/images/首页/）：
    原版锁形图-备份.png   取英文行 "ZIYI STUDIO · PHOTOGRAPHY" 的字形与位置
    logo_标识.jpg         左侧方形标识（书法「紫易」）
    紫易摄影工作室.jpg    中文名（宋体/书法风）

为什么这么做：
    build.py 只认 logo.png 这一个文件（页头用一张图，不是 mark+文字）。
    把三样素材合成到同一张图里，页头高度、响应式断点、文字位置全都不用改。

想调整时改下面这几个常量，然后重新运行本脚本 + python build.py。
"""
import os
from PIL import Image, ImageDraw

HOME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "images", "首页")

W, H = 771, 122            # 锁形图尺寸（与原始设计一致，页头 41px 高 = 3x）
BOX = 120                  # 左侧标识方块边长
BOX_Y = 1                  # 方块纵向位置
TEXT_X = 163               # 中文起点 x
ZH_Y = 10                  # 中文基线位置 y
ZH_W, ZH_H = 455, 58       # 中文目标尺寸（与旧设计一致，宽高比 7.85）
EN_X, EN_Y = 162, 100      # 英文起点
EN_ALPHA_SCALE = 1.95      # 英文字母透明度倍数（原来只有 40%，调亮到约 78%）
BORDER_ALPHA = 110         # 方块描边透明度
BORDER_WIDTH = 3           # 描边宽度（3px ≈ 显示时 1px @3x）


def to_white_ink(gray_img):
    """把「白字 + 黑底」的灰度图转成「白字 + 透明底」的 RGBA（亮度当不透明度）。"""
    white = Image.new("L", gray_img.size, 255)
    return Image.merge("RGBA", (white, white, white, gray_img))


def main():
    base = Image.open(os.path.join(HOME, "原版锁形图-备份.png")).convert("RGBA")

    # ---------- 中文名 ----------
    name = Image.open(os.path.join(HOME, "紫易摄影工作室.jpg")).convert("L")
    ink_box = name.point(lambda v: 255 if v > 40 else 0).getbbox()
    ink = name.crop(ink_box).resize((ZH_W, ZH_H), Image.LANCZOS)
    zh = to_white_ink(ink)

    # ---------- 左侧标识 ----------
    badge = Image.open(os.path.join(HOME, "logo_标识.jpg")).convert("RGB")
    badge = badge.resize((BOX, BOX), Image.LANCZOS).convert("RGBA")

    # ---------- 英文行（从原图裁下来，提高透明度）----------
    en = base.crop((EN_X, EN_Y, W, H))
    r, g, b, a = en.split()
    a = a.point(lambda v: min(255, int(v * EN_ALPHA_SCALE)))
    en = Image.merge("RGBA", (r, g, b, a))

    # ---------- 合成 ----------
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(badge, (0, BOX_Y), badge)
    dr = ImageDraw.Draw(canvas)
    dr.rectangle(
        [0, BOX_Y, BOX - 1, BOX_Y + BOX - 1],
        outline=(255, 255, 255, BORDER_ALPHA),
        width=BORDER_WIDTH,
    )
    canvas.paste(zh, (TEXT_X, ZH_Y), zh)
    canvas.paste(en, (EN_X, EN_Y), en)

    out = os.path.join(HOME, "logo.png")
    canvas.save(out)
    print("已生成 %s  (%dx%d, %.1f KB)" % (out, W, H, os.path.getsize(out) / 1024))
    print("  中文墨迹源尺寸: %dx%d → 缩放至 %dx%d" % (ink_box[2] - ink_box[0], ink_box[3] - ink_box[1], ZH_W, ZH_H))
    print("  英文字母透明度: 40%% → %d%%" % round(min(1.0, (102 * EN_ALPHA_SCALE) / 255) * 100))


if __name__ == "__main__":
    main()
