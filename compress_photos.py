# -*- coding: utf-8 -*-
"""
把站点里过大的照片压缩到合适尺寸，原图移到归档目录（不删除）。

用法（在站点根目录执行）：
    python compress_photos.py --dry-run          # 只抽样估算，不动文件
    python compress_photos.py                     # 真正压缩（默认 2400px / q86）
    python compress_photos.py --max-edge 2000 --quality 85
    python compress_photos.py --min-size-mb 1.2   # 只处理大于这个体积的（默认 1.2）

原图去向：
    D:\\桌面\\ziyi-studio-原图-<日期>\\<原相对路径>
    想恢复某张，把文件拷回 assets/images 对应位置即可。

为什么只压大文件：
    微信导出的客片本来就只有 0.2 MB，再压一次只会损失画质、几乎不省空间。
"""
import argparse
import os
import random
import shutil
import sys
import time

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(ROOT, "assets", "images")
ARCHIVE_ROOT = os.path.join(os.path.dirname(os.path.abspath(ROOT)), "ziyi-studio-原图-")
SKIP_EXT = (".png", ".gif", ".webp")   # 这几种不转 JPEG（二维码/logo 必须保持 PNG）
PROCESS_EXT = (".jpg", ".jpeg")


def human(n):
    return "%.2f GB" % (n / 1024.0 ** 3) if n > 1024 ** 3 else "%.1f MB" % (n / 1024.0 ** 2)


WM_MARKER = "ZIYI-WM-v1"


def _is_watermarked(path):
    """
    是否已经过「加水印」这一步。

    为什么压缩要避开这类文件：压缩是重新编码且会丢掉 EXIF，
    标记一旦被冲掉，下一次 add_watermark.py 就会认为是新图、再叠一层水印。
    正常流程下加过水印的图已经很小（≤ 1.2 MB）本来就会被体积条件跳过，
    这里再加一道保险，防止极端情况（加过水印但仍大于阈值）重复处理。
    """
    try:
        from PIL import Image

        return Image.open(path).getexif().get(0x010E) == WM_MARKER
    except Exception:  # noqa: BLE001
        return False


def collect(min_mb):
    """列出需要压缩的图片（按体积从大到小）。"""
    out = []
    skipped_marked = 0
    for dirpath, dirnames, filenames in os.walk(IMG_DIR):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for n in filenames:
            p = os.path.join(dirpath, n)
            ext = os.path.splitext(n)[1].lower()
            if ext not in PROCESS_EXT:
                continue
            try:
                sz = os.path.getsize(p)
            except OSError:
                continue
            if sz < min_mb * 1024 * 1024:
                continue
            if _is_watermarked(p):
                skipped_marked += 1
                continue
            out.append((p, sz))
    if skipped_marked:
        print("  另有 %d 张已加水印，跳过不压（避免冲掉水印标记）" % skipped_marked)
    out.sort(key=lambda x: -x[1])
    return out


def compress_one(src, dst, max_edge, quality):
    """把 src 压到 dst，返回 (新尺寸, 新字节数)。保持比例、处理 EXIF 方向。"""
    im = Image.open(src)
    try:
        # 让 JPEG 以 1/2、1/4、1/8 快速解码（大图快很多）
        im.draft("RGB", (max_edge * 2, max_edge * 2))
    except Exception:  # noqa: BLE001
        pass
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    if max(im.size) > max_edge:
        im.thumbnail((max_edge, max_edge), Image.LANCZOS)
    im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
    return im.size, os.path.getsize(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只抽样估算，不改动文件")
    ap.add_argument("--max-edge", type=int, default=2400, help="长边像素上限（默认 2400）")
    ap.add_argument("--quality", type=int, default=86, help="JPEG 质量（默认 86）")
    ap.add_argument("--min-size-mb", type=float, default=1.2, help="只处理大于这个体积的（默认 1.2）")
    ap.add_argument("--sample", type=int, default=40, help="dry-run 抽样数量")
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 个（调试用）")
    args = ap.parse_args()

    files = collect(args.min_size_mb)
    total_before = sum(s for _, s in files)
    if not files:
        print("没有需要压缩的图片（都小于 %.1f MB）" % args.min_size_mb)
        return 0

    print("=" * 74)
    print("待处理：%d 个文件，合计 %s（长边 ≤ %d，质量 %d）"
          % (len(files), human(total_before), args.max_edge, args.quality))
    print("=" * 74)

    # ---------- 抽样估算 ----------
    if args.dry_run:
        random.seed(42)
        sample = random.sample(files, min(args.sample, len(files)))
        tmp = os.path.join(ROOT, "__compress_probe.jpg")
        before = after = 0
        n = 0
        t0 = time.time()
        for p, sz in sample:
            try:
                compress_one(p, tmp, args.max_edge, args.quality)
            except Exception as e:  # noqa: BLE001
                print("  ! 失败 %s: %s" % (os.path.basename(p), e))
                continue
            before += sz
            after += os.path.getsize(tmp)
            n += 1
        if os.path.exists(tmp):
            os.remove(tmp)
        ratio = after / float(before) if before else 0
        print("  抽样 %d 个：%s → %s（压缩到 %.1f%%）  耗时 %.1f 秒"
              % (n, human(before), human(after), ratio * 100, time.time() - t0))
        print("  按此比例推算全部：%s → 约 %s" % (human(total_before), human(total_before * ratio)))
        rest = sum(s for _, s in collect(0)) - total_before
        print("  加上不处理的小图（约 %s），站点照片总量预计：约 %s"
              % (human(rest), human(total_before * ratio + rest)))
        return 0

    # ---------- 正式压缩 ----------
    stamp = time.strftime("%Y%m%d-%H%M")
    archive = ARCHIVE_ROOT + stamp
    print("原图归档到：%s\n" % archive)

    done = fail = 0
    after_total = 0
    tmp = os.path.join(ROOT, "__compress_tmp.jpg")
    t0 = time.time()
    for i, (p, sz) in enumerate(files, 1):
        rel = os.path.relpath(p, IMG_DIR)
        dst_archive = os.path.join(archive, rel)
        try:
            size, new_sz = compress_one(p, tmp, args.max_edge, args.quality)
            # 压缩后反而更大（极少见）就放弃
            if new_sz >= sz * 0.95:
                os.remove(tmp)
                after_total += sz
                continue
            os.makedirs(os.path.dirname(dst_archive), exist_ok=True)
            shutil.move(p, dst_archive)          # 原图入归档
            shutil.move(tmp, p)                  # 压缩版补位（路径不变）
            after_total += new_sz
            done += 1
            if i % 25 == 0 or i == len(files):
                print("  进度 %d/%d  已省 %s  已用 %.0f 秒"
                      % (i, len(files), human(total_before - after_total), time.time() - t0),
                      flush=True)
        except Exception as e:  # noqa: BLE001
            fail += 1
            print("  ! 跳过 %s：%s" % (rel, e))
            if os.path.exists(tmp):
                os.remove(tmp)
            after_total += sz
        if args.limit and i >= args.limit:
            break

    rest = sum(s for _, s in collect(0)) - after_total
    print("\n" + "=" * 74)
    print("完成：压缩 %d 个，失败/跳过 %d 个，用时 %.0f 秒" % (done, fail, time.time() - t0))
    print("  这 %d 个文件：%s → %s" % (len(files), human(total_before), human(after_total)))
    print("  原图已归档到：%s" % archive)
    print("  站点照片目录现在约：%s" % human(sum(s for _, s in collect(0))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
