# -*- coding: utf-8 -*-
"""
给站点照片加水印（烤进像素），并把加水印前的版本备份到站外目录。

用法：
    python add_watermark.py --preview 4      # 只生成 4 张预览到 _预览/，不动原图
    python add_watermark.py --dry-run        # 统计会处理多少张、备份到哪，不动文件
    python add_watermark.py                  # 正式处理全部
    python add_watermark.py --limit 20       # 只先处理 20 张（试跑）

设计（按用户选定的方案）：
    居中大淡标：宽度 45%，不透明度 14%（几乎只作为"这是我的图"的底色）
    右下角标  ：宽度 18%，不透明度 52% + 深色投影（亮照片上也看得见）
    白色墨迹 + 深色投影，所以在亮/暗照片上都可读
    长边缩到 2000px，JPEG q85（体积和画质折中）
    去掉 EXIF（顺带去掉 GPS），并写入标记 ZIYI-WM-v1 防止重复加水印
"""
import argparse
import os
import shutil
import sys
import time

from PIL import Image, ImageFilter, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(ROOT, "assets", "images")
WM_PATH = os.path.join(IMG_DIR, "首页", "logo_水印.png")
PREVIEW_DIR = os.path.join(ROOT, "_预览")

SKIP_TOP = {"首页"}              # 首页素材（logo/水印/二维码/轮播/头像）不加水印
PROCESS_EXT = (".jpg", ".jpeg")
MARKER = "ZIYI-WM-v1"

MAX_EDGE = 2000
QUALITY = 85

CENTER_RATIO = 0.45
CENTER_OPACITY = 0.14
CORNER_RATIO = 0.18
CORNER_OPACITY = 0.52

_wm_ink = None


def wm_ink():
    """水印墨迹（裁掉透明边），只加载一次。"""
    global _wm_ink
    if _wm_ink is None:
        im = Image.open(WM_PATH).convert("RGBA")
        _wm_ink = im.crop(im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox())
    return _wm_ink


def scaled_mark(width):
    ink = wm_ink()
    r = width / float(ink.width)
    return ink.resize((max(1, int(ink.width * r)), max(1, int(ink.height * r))), Image.LANCZOS)


def shadowed(mark, opacity, blur=3, off=3, shadow_alpha=0.55):
    """白墨 + 深色投影。

    注意：必须用 alpha_composite（source-over），不能用 paste(..., mask)。
    paste 会把 mask 同时当作混合因子和目标 alpha，导致透明度被乘两次
    （52% 会变成 27%），水印看起来偏淡。
    """
    pad = off + blur * 2
    w, h = mark.size
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))

    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh.putalpha(mark.split()[3].point(lambda v: int(v * shadow_alpha * opacity)))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(sh, (pad + off, pad + off))

    body = mark.copy()
    body.putalpha(body.split()[3].point(lambda v: int(v * opacity)))
    canvas.alpha_composite(body, (pad, pad))
    return canvas


def watermark(im):
    """在图上叠加居中淡标 + 右下角标，返回新图（RGB）。"""
    base = im.convert("RGBA")

    big = scaled_mark(int(im.width * CENTER_RATIO))
    big_l = shadowed(big, CENTER_OPACITY, blur=5, off=2, shadow_alpha=0.35)
    base.alpha_composite(big_l, ((base.width - big_l.width) // 2, (base.height - big_l.height) // 2))

    small = scaled_mark(int(im.width * CORNER_RATIO))
    small_l = shadowed(small, CORNER_OPACITY, blur=3, off=3)
    m = max(8, int(im.width * 0.025))
    base.alpha_composite(small_l, (base.width - small_l.width - m, base.height - small_l.height - m))

    return base.convert("RGB")


def already_done(path):
    try:
        ex = Image.open(path).getexif()
        return ex.get(0x010E) == MARKER
    except Exception:  # noqa: BLE001
        return False


def collect():
    out = []
    for top in sorted(os.listdir(IMG_DIR)):
        if top in SKIP_TOP or not os.path.isdir(os.path.join(IMG_DIR, top)):
            continue
        for dirpath, dirnames, files in os.walk(os.path.join(IMG_DIR, top)):
            dirnames[:] = [d for d in dirnames if not d.startswith((".", "_"))]
            for f in files:
                if f.lower().endswith(PROCESS_EXT):
                    out.append(os.path.join(dirpath, f))
    out.sort()
    return out


def load_and_fit(path):
    im = Image.open(path)
    try:
        im.draft("RGB", (MAX_EDGE * 2, MAX_EDGE * 2))
    except Exception:  # noqa: BLE001
        pass
    im = ImageOps.exif_transpose(im).convert("RGB")
    if max(im.size) > MAX_EDGE:
        r = MAX_EDGE / float(max(im.size))
        im = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    return im


def save_with_marker(im, path):
    exif = Image.Exif()
    exif[0x010E] = MARKER          # ImageDescription
    im.save(path, "JPEG", quality=QUALITY, optimize=True, progressive=True, exif=exif.tobytes())


def pick_preview(files, n):
    """挑有代表性的：最亮、最暗、最竖、最扁各一张。"""
    scored = []
    for p in files:
        try:
            g = Image.open(p).convert("L").resize((32, 32))
            lum = sum(g.getdata()) / 1024.0
            im = Image.open(p)
            ar = im.width / float(im.height)
            scored.append((p, lum, ar))
        except Exception:  # noqa: BLE001
            continue
    picks = []
    if scored:
        picks.append(min(scored, key=lambda x: x[1])[0])
        picks.append(max(scored, key=lambda x: x[1])[0])
        picks.append(min(scored, key=lambda x: x[2])[0])
        picks.append(max(scored, key=lambda x: x[2])[0])
    seen, out = set(), []
    for p in picks:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=int, default=0, help="只生成 N 张预览，不动原图")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    files = collect()
    todo = [p for p in files if not already_done(p)]
    print("共 %d 张照片，其中 %d 张还没加水印" % (len(files), len(todo)))

    if args.preview:
        os.makedirs(PREVIEW_DIR, exist_ok=True)
        for p in pick_preview(todo or files, args.preview):
            im = load_and_fit(p)
            out = watermark(im)
            dst = os.path.join(PREVIEW_DIR, os.path.basename(p))
            out.save(dst, "JPEG", quality=QUALITY, optimize=True, progressive=True)
            print("  预览: %s  (%dx%d, %.0f KB)" % (dst, out.width, out.height, os.path.getsize(dst) / 1024))
        return 0

    stamp = time.strftime("%Y%m%d-%H%M")
    backup = os.path.join(os.path.dirname(ROOT), "ziyi-studio-加水印前-" + stamp)
    total_before = sum(os.path.getsize(p) for p in todo)
    print("备份目录: %s" % backup)
    print("待处理 %d 张，当前合计 %.1f MB" % (len(todo), total_before / 1024 / 1024))
    if args.dry_run:
        return 0
    if not todo:
        print("没有需要处理的图片。")
        return 0

    done = fail = 0
    after_total = 0
    t0 = time.time()
    for i, p in enumerate(todo, 1):
        rel = os.path.relpath(p, IMG_DIR)
        try:
            before = os.path.getsize(p)
            im = load_and_fit(p)
            out = watermark(im)
            dst_backup = os.path.join(backup, rel)
            os.makedirs(os.path.dirname(dst_backup), exist_ok=True)
            shutil.copy2(p, dst_backup)      # 先备份
            save_with_marker(out, p)         # 再覆盖
            after_total += os.path.getsize(p)
            done += 1
            if i % 25 == 0 or i == len(todo):
                el = time.time() - t0
                print("  进度 %d/%d   已用 %.0f 秒   预计还需 %.0f 分钟"
                      % (i, len(todo), el, (len(todo) - i) * el / i / 60), flush=True)
        except Exception as e:  # noqa: BLE001
            fail += 1
            print("  ! 跳过 %s: %s" % (rel, e))
        if args.limit and i >= args.limit:
            break

    print("\n完成：处理 %d 张，失败 %d 张，用时 %.1f 分钟" % (done, fail, (time.time() - t0) / 60))
    print("  体积: %.1f MB → %.1f MB" % (total_before / 1024 / 1024, after_total / 1024 / 1024))
    print("  加水印前的原图备份在: %s" % backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
