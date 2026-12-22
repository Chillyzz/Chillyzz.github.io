# -*- coding: utf-8 -*-
"""
紫易摄影工作室 · 静态站点生成器

目录约定（相对 assets/images，两级分类）：
    assets/images/<顶层分类>/[<二级分类>/]<作品文件夹>/<该次拍摄的图片>

    易与爱情/婚礼/2026-10-3-上海崇明/1.jpg
    易与日常/汉服/汉服精修/1.jpg
    易与胶片/2026-10-5-云栖/胶片-1.jpg
    易与活动/陇州社火/1.jpg
    易与视频/xxx.mp4

脚本会自动扫描上述目录，生成：
    首页 index.html
    全部作品 works.html（按顶层 / 二级分类筛选）
    顶层分类页 <顶层>.html
    二级分类页 <顶层>-<二级>.html
    每个作品的相册页 <顶层>[-<二级>]-<作品>.html
    视频页 shipin.html

布局参数仿照 feiyunshan.com 的 template7 / workDetails 模板。
"""
import os
import re
import sys
import time

# --------------------------------------------------------------------------
# 路径
# --------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(ROOT, "assets", "images")
QR_PATH = os.path.join(IMG_DIR, "qrcode.png")

# 每个生成的页面都会带上这个标记。
# 重新生成时据此清理上一轮的页面，所以分类改名/删除后不会留下孤儿页。
GENERATED_MARK = "<!-- ziyi-generated"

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
# 作品分类（两级）
#
#   顶层分类   = assets/images 下的一级文件夹
#                易与爱情 / 易与日常 / 易与胶片 / 易与活动 / 易与视频
#   二级分类   = 顶层文件夹下的子文件夹（只有易与爱情、易与日常有）
#                易与爱情 → 婚礼 / 订婚 / 领证 / 求婚
#   作品(相册) = 二级分类下的三级文件夹，例如
#                易与爱情/婚礼/2026-10-3-上海崇明/
#                没有二级分类的顶层分类，其子文件夹直接就是作品
#                易与胶片/2026-10-5-云栖/、易与活动/陇州社火/
#
#   dir   = 磁盘上的真实文件夹名（本项目的照片库用中文命名）
#   slug  = 生成的 HTML 文件名所用的英文标识
#   media = photo（默认）或 video
# --------------------------------------------------------------------------
CATEGORIES = [
    {
        "slug": "aiqing", "name": "易与爱情", "en": "LOVE STORY", "dir": "易与爱情",
        "children": [
            {"slug": "hunli",     "name": "婚礼", "en": "WEDDING",      "dir": "婚礼"},
            {"slug": "dinghun",   "name": "订婚", "en": "ENGAGEMENT",   "dir": "订婚"},
            {"slug": "lingzheng", "name": "领证", "en": "REGISTRATION", "dir": "领证"},
            {"slug": "qiuhun",    "name": "求婚", "en": "PROPOSAL",     "dir": "求婚"},
        ],
    },
    {
        "slug": "richang", "name": "易与日常", "en": "DAILY LIFE", "dir": "易与日常",
        "children": [
            {"slug": "hanfu",       "name": "汉服",     "en": "HANFU",       "dir": "汉服"},
            {"slug": "xinzhongshi", "name": "新中式",   "en": "NEW CHINESE", "dir": "新中式"},
            {"slug": "qinzi",       "name": "亲子",     "en": "FAMILY",      "dir": "亲子"},
            {"slug": "xiaobaobao",  "name": "小宝宝",   "en": "BABY",        "dir": "小宝宝"},
            {"slug": "waitan",      "name": "上海外滩", "en": "THE BUND",    "dir": "上海外滩"},
        ],
    },
    {"slug": "jiepai",   "name": "易与街拍", "en": "STREET", "dir": "易与街拍", "children": []},
    {"slug": "jiaopian", "name": "易与胶片", "en": "FILM",   "dir": "易与胶片", "children": []},
    {"slug": "huodong",  "name": "易与活动", "en": "EVENTS", "dir": "易与活动", "children": []},
]


# 服务范围说明（用于「联系我们」区块）
SERVICE_AREA = "本地及周边城市，异地可预约差旅"

# 自主上传的微信二维码。本脚本不再自动生成二维码，
# 直接读取这个文件；把你自己导出的二维码图片覆盖到该路径即可。
QR_IMAGE = "qrcode.png"

# --------------------------------------------------------------------------
# 访问密码门禁
#   需要输入指定的 6 位数字密码才能查看页面内容。
#   密码本身不写在代码里：运行  python set_password.py 123456
#   会生成 assets/js/gate-config.js（只含盐值与派生哈希）。
#   设为 False 即整个站点不再需要密码。
# --------------------------------------------------------------------------
GATE_ENABLED = True

# 支持的媒体扩展名
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm")

# --------------------------------------------------------------------------
# 首页专用素材（单独一个文件夹，不跟作品库一起被扫描/分页）
#
#   assets/images/首页/封面.jpg   首页大图（Hero 背景）
#   assets/images/首页/头像.jpg   「工作室介绍」里的圆形头像
#   assets/images/首页/logo.png   导航左上角的站标（整块：徽标 + 站名 + 英文）
#   assets/images/首页/标识.png   只替换方形徽标，右侧站名仍用文字
#
# 扩展名随意（jpg / png / webp / svg 都行）；
# 没有对应文件时自动退回：封面/头像用作品库里的照片，站标用页面文字排版。
# --------------------------------------------------------------------------
HOME_DIR_NAME = "首页"
HOME_DIR = os.path.join(IMG_DIR, HOME_DIR_NAME)
HOME_COVER_NAMES = ("封面", "cover", "hero", "首页封面")
HOME_AVATAR_NAMES = ("头像", "avatar", "摄影师头像")
HOME_LOGO_NAMES = ("logo", "站标", "标志", "品牌标")
HOME_MARK_NAMES = ("标识", "mark", "徽标", "方标")

# --------------------------------------------------------------------------
# 首页/首屏轮播 内的图片按文件名自然排序，单张时静态展示。
HOME_SLIDE_DIR_NAMES = ("首屏轮播",)
HERO_INTERVAL_MS = 7500

# 仅为可识别的原有作品保留题名和相册链接，不决定播放内容。
HERO_TITLES = [
    ('易与爱情/婚礼/2026-10-8-杭州/10-3 底片-129.jpg', 'Vows', '聚光之下'),
    ('易与日常/新中式/旗袍-2026-6-29/20bf8966e5829ea68a61b41792094e40.jpg', 'Stillness', '庭院深处'),
    ('易与胶片/2026-10-5-云栖/胶片-82.jpg', 'On Film', '云栖影记'),
    ('易与街拍/上海豪车/mmexport1791599453434.jpg', 'Street', '上海街头'),
    ('易与爱情/求婚/2026-9-15-游艇/mmexport1791600977538.jpg', 'After Dark', '夜航'),
    ('易与爱情/婚礼/2026-5-24/DSC01509.jpg', 'Portrait', '出发之前'),
]

# --------------------------------------------------------------------------
# 视频封面：放在视频分类目录下的「封面」子文件夹里
#
#   assets/images/易与视频/封面/创鹏视频.jpg   ← 文件名与视频一致 = 该视频的封面
#   assets/images/易与视频/封面/分类封面.jpg   ← 可选：易与视频这张卡片的封面
#
# 扩展名随意（jpg / png / webp 都行）。没有封面也不影响使用，
# 播放器会显示视频首帧或黑底。
# --------------------------------------------------------------------------
VIDEO_COVER_DIR = "封面"
# 「整个视频分类」的封面，放在 封面/ 里，用其中任意一个名字都行
VIDEO_COVER_NAMES = ("封面", "分类封面", "视频封面", "cover", "category")

# 作品（相册）文件夹名的写法，照片库里实际出现过这几种：
#   2026-10-3-上海崇明   日期 + 地点
#   2026-9-12            只有日期
#   2026-5-上海金山      只有年月 + 地点
#   汉服精修 / 灵溪 / 1   纯名称（没有日期）
# 日期允许不补零，地点可省略。
ALBUM_RE = re.compile(r"^(\d{4})-(\d{1,2})(?:-(\d{1,2}))?(?:\s*[-—－]\s*(.+))?$")


def parse_album_name(name):
    """
    把作品文件夹名解析成 {title, sort}。

    sort 是 (年, 月, 日) 元组，用于倒序排列；
    解析不出日期时 sort 为 None，这些作品会排在带日期的作品之后（按名称）。
    """
    m = ALBUM_RE.match(name.strip())
    if not m:
        return {"title": name, "sort": None}

    year, month = int(m.group(1)), int(m.group(2))
    day = m.group(3)
    place = (m.group(4) or "").strip()

    if day is None:
        title = "%d年%d月" % (year, month)
        sort = (year, month, 0)
    else:
        title = "%d年%d月%d日" % (year, month, int(day))
        sort = (year, month, int(day))

    if place:
        title = "%s · %s" % (title, place)
    return {"title": title, "sort": sort}


def _safe_filename(name):
    """把作品文件夹名转成可以用作 HTML 文件名的形式（保留中文）。"""
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", name)
    s = s.replace(" ", "-").replace("\u3000", "-")
    s = re.sub(r"-{2,}", "-", s)
    return s.strip("-. ") or "album"


# ==========================================================================
# 目录扫描：把 assets/images 下的文件夹读成数据结构
# ==========================================================================
def _rel(path):
    """转成相对 assets/images、用 / 分隔的路径（HTML 里直接可用）。"""
    return os.path.relpath(path, IMG_DIR).replace(os.sep, "/")


def _file_sort_key(name):
    """
    图片文件名的自然排序：

      1.jpg / 2.jpg / 10.jpg                 → 按数字
      胶片-1.jpg … 胶片-145.jpg               → 取文件名里的数字
      DSC01281.jpg / mmexport1791599200398   → 同上（微信导出的时间戳即拍摄顺序）
    """
    stem = os.path.splitext(name)[0]
    if stem.isdigit():
        return (0, int(stem), stem.lower())
    m = re.match(r"^(.*?)(\d+)(?:-\d+)?$", stem)
    if m:
        return (1, int(m.group(2)), stem.lower())
    return (2, 0, stem.lower())


def _list_media(path, exts, recursive=True):
    """列出目录下的媒体文件（默认含子目录），返回绝对路径列表。"""
    if not os.path.isdir(path):
        return []
    items = []
    if recursive:
        for root, dirs, files in os.walk(path):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for n in files:
                if n.startswith(".") or not n.lower().endswith(exts):
                    continue
                if os.path.isfile(os.path.join(root, n)):
                    items.append((root, n))
    else:
        for n in os.listdir(path):
            if n.startswith(".") or not n.lower().endswith(exts):
                continue
            if os.path.isfile(os.path.join(path, n)):
                items.append((path, n))
    items.sort(key=lambda rn: (rn[0].lower(), _file_sort_key(rn[1])))
    return [os.path.join(root, n) for root, n in items]


def _unique_url(base, used):
    """保证生成的页面文件名不重复（同名作品自动加序号）。"""
    url = base
    i = 2
    while url in used:
        url = "%s-%d.html" % (base[:-5], i)
        i += 1
    used.add(url)
    return url


def _stem_index(folder):
    """{不含扩展名的文件名（小写）: 磁盘上的实际文件名}，用于按名字找图。"""
    index = {}
    if not os.path.isdir(folder):
        return index
    for n in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(n)
        if ext.lower() not in IMAGE_EXT:
            continue
        if os.path.isfile(os.path.join(folder, n)):
            index.setdefault(stem.strip().lower(), n)
    return index


def _find_named_image(folder, names):
    """
    在 folder 里按候选名字找一个图片，返回相对 assets/images 的路径。

    只按文件名（不含扩展名）匹配，不区分大小写；找不到返回 None。
    用于首页那几张专用素材（封面 / 头像 / 站标）。
    """
    index = _stem_index(folder)
    for want in names:
        hit = index.get(want.lower())
        if hit:
            return _rel(os.path.join(folder, hit))
    return None


def _hero_slides():
    """
    首页轮播图：assets/images/首页/<轮播文件夹>/ 下的所有图片（按文件名自然排序）。

    放 1.jpg / 2.jpg / 10.jpg 都行，会按数字顺序播。
    没有轮播文件夹（或里面没图）时返回空列表，由调用方退回静态封面。
    """
    for name in HOME_SLIDE_DIR_NAMES:
        folder = os.path.join(HOME_DIR, name)
        if not os.path.isdir(folder):
            continue
        images = [_rel(p) for p in _list_media(folder, IMAGE_EXT)]
        if images:
            return images
    return []


def _video_posters(video_dir, videos):
    """
    逐个视频找封面图，返回与 videos 等长的列表（没有封面的是 None）。

    封面放在 <视频目录>/封面/ 下，文件名与视频一致（扩展名随意）：
        易与视频/封面/创鹏视频.jpg  对应  易与视频/创鹏视频.mp4
    """
    cover_dir = os.path.join(video_dir, VIDEO_COVER_DIR)
    index = _stem_index(cover_dir)
    posters = []
    for v in videos:
        stem = os.path.splitext(os.path.basename(v))[0].strip().lower()
        hit = index.get(stem)
        posters.append(_rel(os.path.join(cover_dir, hit)) if hit else None)
    return posters


def _image_size_stdlib(path):
    """
    不依赖任何第三方库的图片尺寸解析（JPEG / PNG / GIF）。

    照片库里的原图很多是 20~90 MB，页面必须提前知道宽高才能预留位置，
    否则一边加载一边跳动，长图流根本没法看。
    """
    with open(path, "rb") as f:
        head = f.read(32)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            # IHDR 紧跟在 8 字节签名 + 4 字节长度 + 4 字节类型之后
            return (
                int.from_bytes(head[16:20], "big"),
                int.from_bytes(head[20:24], "big"),
            )
        if head[:3] == b"GIF":
            return (
                int.from_bytes(head[6:8], "little"),
                int.from_bytes(head[8:10], "little"),
            )
        if head[:2] != b"\xff\xd8":
            return None

        # JPEG：顺序扫 marker，找到 SOFn 就有宽高
        f.seek(2)
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            if not b:
                return None
            marker = f.read(1)
            while marker == b"\xff":
                marker = f.read(1)
            if not marker:
                return None
            m = marker[0]
            if m == 0x01 or 0xD0 <= m <= 0xD8:
                continue
            size = int.from_bytes(f.read(2), "big")
            if size < 2:
                return None
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                data = f.read(5)
                if len(data) < 5:
                    return None
                # 结构：精度(1) 高(2) 宽(2)
                return (
                    int.from_bytes(data[3:5], "big"),
                    int.from_bytes(data[1:3], "big"),
                )
            f.seek(size - 2, 1)


def _image_size(path):
    """读取图片宽高；失败返回 None（页面会退化成不预留位置）。"""
    try:
        from PIL import Image

        with Image.open(path) as im:
            return im.size
    except Exception:  # noqa: BLE001  没有 Pillow / 文件损坏都走这里
        pass
    try:
        return _image_size_stdlib(path)
    except Exception:  # noqa: BLE001
        return None


def _album_mtime(folder, files):
    """
    作品的「最近新增 / 最近修改」时间。

    取「文件夹本身」与「里面最新的那张图」中较大的一个：
      · 往里加图/删图/改名 → 文件夹的 mtime 会更新
      · 覆盖或重新导出一张图 → 那张图的 mtime 会更新
    """
    newest = 0.0
    try:
        newest = os.path.getmtime(folder)
    except OSError:
        pass
    for f in files:
        try:
            m = os.path.getmtime(f)
        except OSError:
            continue
        if m > newest:
            newest = m
    return newest


def _make_album(name, folder, files, group, sub, used):
    """组装一个作品（= 一个相册页）。"""
    info = parse_album_name(name)
    prefix = "%s-" % group["slug"]
    if sub is not None:
        prefix += "%s-" % sub["slug"]

    album = {
        "name": name,
        "title": info["title"],
        "sort": info["sort"],
        "mtime": _album_mtime(folder, files),
        "dir": _rel(folder),
        "images": [_rel(f) for f in files],
        "sizes": [_image_size(f) for f in files],  # 与 images 一一对应
        "count": len(files),
        "group": group["slug"],
        "group_name": group["name"],
        "sub": sub["slug"] if sub else "",
        "sub_name": sub["name"] if sub else "",
        "sub_url": sub["url"] if sub else group["url"],
    }
    album["cover"] = album["images"][0]
    album["url"] = _unique_url(prefix + _safe_filename(name) + ".html", used)
    return album


def _sort_albums(albums):
    """带日期的按日期倒序排前面，纯名称的按名称排后面。"""
    dated = [a for a in albums if a["sort"]]
    undated = [a for a in albums if not a["sort"]]
    dated.sort(key=lambda a: a["sort"], reverse=True)
    undated.sort(key=lambda a: a["name"])
    return dated + undated


def _albums_in(folder, group, sub, used, report):
    """把 folder 下的每个子文件夹当成一个作品。"""
    albums = []
    if not os.path.isdir(folder):
        return albums
    for name in sorted(os.listdir(folder)):
        if name.startswith("."):
            continue
        album_dir = os.path.join(folder, name)
        if not os.path.isdir(album_dir):
            continue
        files = _list_media(album_dir, IMAGE_EXT)
        if not files:
            if report is not None:
                report["empty_dirs"].append(_rel(album_dir))
            continue
        albums.append(_make_album(name, album_dir, files, group, sub, used))
    return _sort_albums(albums)


def scan_tree(report=None):
    """
    扫描 assets/images，返回顶层分类列表。

    group = {
        slug / name / en / dir / kind(photo|video) / url,
        children: [{slug, name, en, dir, url, albums: [...]}],
        albums:   [...]          没有二级分类时，作品直接挂在顶层
        videos:   [相对路径, ...] kind == "video" 时
    }

    album = {name, title, sort, dir, images, cover, count, url,
             group, group_name, sub, sub_name, sub_url}

    report 若传入 dict，会记录诊断信息（必须有，否则用户不知道什么被忽略了）：
        report["empty_dirs"]    空文件夹（会被跳过）
        report["unknown_cats"]  assets/images 下不属于任何已知分类的文件夹
        report["loose_files"]   散落在分类目录里、没有放进作品文件夹的图片
    """
    if report is not None:
        report.setdefault("empty_dirs", [])
        report.setdefault("unknown_cats", [])
        report.setdefault("loose_files", [])

    used = set()
    known = {(c.get("dir") or c["name"]) for c in CATEGORIES}
    known.add(HOME_DIR_NAME)  # 首页专用素材文件夹，不是作品分类
    groups = []

    for cfg in CATEGORIES:
        folder = os.path.join(IMG_DIR, cfg.get("dir") or cfg["name"])
        g = {
            "slug": cfg["slug"],
            "name": cfg["name"],
            "en": cfg["en"],
            "dir": cfg.get("dir") or cfg["name"],
            "kind": cfg.get("media", "photo"),
            "url": "%s.html" % cfg["slug"],
            "children": [],
            "albums": [],
            "videos": [],
            "posters": [],
        }
        used.add(g["url"])

        if g["kind"] == "video":
            g["videos"] = [_rel(p) for p in _list_media(folder, VIDEO_EXT)]
            g["posters"] = _video_posters(folder, g["videos"])
        elif cfg.get("children"):
            for cc in cfg["children"]:
                child_dir = os.path.join(folder, cc.get("dir") or cc["name"])
                sub = {
                    "slug": cc["slug"],
                    "name": cc["name"],
                    "en": cc["en"],
                    "dir": cc.get("dir") or cc["name"],
                    "parent": cfg["slug"],
                    "parent_name": cfg["name"],
                    "url": "%s-%s.html" % (cfg["slug"], cc["slug"]),
                    "albums": [],
                }
                used.add(sub["url"])
                sub["albums"] = _albums_in(child_dir, g, sub, used, report)
                for a in sub["albums"]:
                    a["sub_name"] = sub["name"]
                g["children"].append(sub)
        else:
            g["albums"] = _albums_in(folder, g, None, used, report)
            loose = _list_media(folder, IMAGE_EXT, recursive=False)
            if loose and report is not None:
                report["loose_files"].extend(_rel(p) for p in loose)

        groups.append(g)

    # assets/images 下不属于任何已知分类的文件夹
    if report is not None and os.path.isdir(IMG_DIR):
        for name in sorted(os.listdir(IMG_DIR)):
            p = os.path.join(IMG_DIR, name)
            if os.path.isdir(p) and name not in known:
                report["unknown_cats"].append(name)

    return groups


def albums_of(group):
    """把一个顶层分类下的所有作品摊平成一个列表。"""
    if group["children"]:
        out = []
        for c in group["children"]:
            out.extend(c["albums"])
        return out
    return list(group["albums"])


def count_of(group):
    """顶层分类的条目数：照片是作品数，视频是视频数。"""
    if group["kind"] == "video":
        return len(group["videos"])
    return len(albums_of(group))


def photos_of(group):
    """顶层分类下的照片总数。"""
    return sum(a["count"] for a in albums_of(group))


def _cover_of(albums):
    """
    一个分类的封面图：

      · 有带日期的作品 → 取**最近日期**那组的第一张图
      · 这个分类的作品全都没有日期（如 街拍 / 景色 / 活动）→
        取**最近新增 / 最近修改**的那组的第一张图
    """
    if not albums:
        return None
    dated = [a for a in albums if a["sort"]]
    if dated:
        # albums 已按日期倒序排好，第一条就是最新日期
        return dated[0]["cover"]
    return max(albums, key=lambda a: a["mtime"])["cover"]


def build_photo_data(report=None):
    """汇总分类、作品与计数，供各页面使用。"""
    groups = scan_tree(report)

    all_albums = []
    for g in groups:
        all_albums.extend(albums_of(g))

    # 首页「最新作品」与作品总览都用这个顺序：日期倒序，无日期的按名称排后面
    latest = _sort_albums(all_albums)

    # 封面：每个顶层分类、每个二级分类各取一张
    covers = {}
    for g in groups:
        if g["kind"] == "video":
            # 视频分类：优先「封面/分类封面.*」，其次第一个视频的封面
            cover_dir = os.path.join(IMG_DIR, g["dir"], VIDEO_COVER_DIR)
            covers[g["slug"]] = _find_named_image(cover_dir, VIDEO_COVER_NAMES) or next(
                (p for p in g["posters"] if p), None
            )
        else:
            covers[g["slug"]] = _cover_of(albums_of(g))
        for c in g["children"]:
            covers["%s/%s" % (g["slug"], c["slug"])] = _cover_of(c["albums"])
    # 视频没有封面图时不要借用别的分类的照片（会让人以为点进去是婚礼），
    # 只在自己没有封面时才用一张照片兜底。
    fallback = next((v for v in covers.values() if v), None)
    for g in groups:
        if g["kind"] == "video":
            continue
        if not covers.get(g["slug"]):
            covers[g["slug"]] = fallback

    # 首页封面 / 头像的兜底：优先婚礼最新一组、汉服，其次任意一张
    auto_hero = covers.get("aiqing/hunli") or fallback
    auto_avatar = covers.get("richang/hanfu") or auto_hero

    # 首页专用素材（assets/images/首页/）优先于兜底
    home_cover = _find_named_image(HOME_DIR, HOME_COVER_NAMES)
    home_avatar = _find_named_image(HOME_DIR, HOME_AVATAR_NAMES)
    home_logo = _find_named_image(HOME_DIR, HOME_LOGO_NAMES)
    home_mark = _find_named_image(HOME_DIR, HOME_MARK_NAMES)

    # 首页大图：轮播文件夹 > 静态封面 封面.* > 作品库兜底
    slides = _hero_slides()
    if not slides:
        slides = [home_cover or auto_hero] if (home_cover or auto_hero) else []

    return {
        "groups": groups,
        "all_albums": all_albums,
        "latest": latest,
        "covers": covers,
        "hero": slides[0] if slides else None,
        "hero_slides": slides,
        "avatar": home_avatar or auto_avatar,
        "logo": home_logo,
        "logo_mark": home_mark,
        "home_cover": home_cover,
        "home_avatar": home_avatar,
        "home_logo": home_logo,
        "home_mark": home_mark,
        "total_albums": len(all_albums),
        "total_photos": sum(a["count"] for a in all_albums),
        "total_videos": sum(len(g["videos"]) for g in groups),
        "total_children": sum(len(g["children"]) for g in groups),
    }


# ==========================================================================
# 内联 SVG 图标
# ==========================================================================
def icon(name):
    """内联 SVG 图标（只保留页面实际用到的）"""
    icons = {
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
        "lock": (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a5 5 0 0 0-5 5v3H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2h-1V7a5 5 0 0 0-5-5Zm-3 8V7a3 3 0 1 1 6 0v3H9Zm3 4a1.6 1.6 0 0 1 1 2.9V18a1 1 0 0 1-2 0v-1.1A1.6 1.6 0 0 1 12 14Z"/></svg>'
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
def nav_html(data, active_group="", page=""):
    """
    顶部导航 + 移动端抽屉。

    active_group 高亮某个顶层分类；page 取 "home" / "works" / ""。
    二级分类放在抽屉菜单和分类页里，顶栏下拉只列 5 个顶层分类。
    """
    groups = data["groups"]

    sub_items = "\n".join(
        '            <li><a href="%s"%s>%s<span class="n">%d</span></a></li>'
        % (
            g["url"],
            ' class="is-active"' if active_group == g["slug"] else "",
            g["name"],
            count_of(g),
        )
        for g in groups
    )

    drawer_parts = []
    for g in groups:
        n = len(g["videos"]) if g["kind"] == "video" else len(albums_of(g))
        unit = "个" if g["kind"] == "video" else "组"
        drawer_parts.append(
            '    <a href="%s"%s>%s<span class="n">%d %s</span></a>'
            % (
                g["url"],
                ' class="is-active"' if active_group == g["slug"] else "",
                g["name"],
                n,
                unit,
            )
        )
        for c in g["children"]:
            drawer_parts.append(
                '    <a class="drawer-sub" href="%s">%s<span class="n">%d 组</span></a>'
                % (c["url"], c["name"], len(c["albums"]))
            )
    drawer_items = "\n".join(drawer_parts)

    works_active = page == "works" or bool(active_group)

    # 导航左侧站标：优先用 assets/images/首页/ 下的 logo 图；
    # 没有 logo 但给了「标识」图，就只换方形徽标、站名仍用文字；
    # 两张都没有就完全用文字排版（这是在换 logo 之前的样子）。
    if data.get("logo"):
        brand_inner = '<img class="brand-logo" src="assets/images/%s" alt="%s">' % (
            data["logo"], BRAND["name"])
    else:
        if data.get("logo_mark"):
            mark_html = '<img class="brand-mark-img" src="assets/images/%s" alt="">' % (
                data["logo_mark"])
        else:
            mark_html = '<span class="brand-mark">%s</span>' % BRAND["mark"]
        brand_inner = """%s
        <span>
          <span class="brand-name">%s</span>
          <span class="brand-sub">%s · PHOTOGRAPHY</span>
        </span>""" % (mark_html, BRAND["name"], BRAND["en"])

    return """  <!-- 顶部导航 -->
  <nav class="site-nav">
    <div class="nav-inner">
      <a class="brand" href="index.html" aria-label="{brand}首页">
        {brand_inner}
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
    <a href="works.html">全部客片</a>
    <p class="drawer-group-title">作品分类</p>
{drawer_items}
    <p class="drawer-group-title">更多</p>
    <a href="index.html#about">关于我们</a>
    <a href="index.html#contact">联系方式</a>
  </aside>
""".format(
        brand=BRAND["name"],
        brand_inner=brand_inner,
        mark=BRAND["mark"],
        en=BRAND["en"],
        home_active=" is-active" if page == "home" else "",
        works_active=" is-active" if works_active else "",
        about_active=" is-active" if page == "about" else "",
        sub_items=sub_items,
        drawer_items=drawer_items,
    )


def footer_html():
    # 页脚结构：联系我们（含微信号） / 关注 / 微信二维码 / 地址行 / 版权行
    address_html = (
        """      <b>地址：</b>%s
"""
        % BRAND["address"]
        if BRAND["address"]
        else """      <b>拍摄范围：</b>%s
"""
        % SERVICE_AREA
    )
    qr_col = (
        """        <div class="footer-col qr-box">
          <img src="assets/images/%s" alt="%s微信二维码" width="100" height="100">
          <p>微信扫码添加</p>
        </div>
"""
        % (QR_IMAGE, BRAND["name"])
        if os.path.exists(os.path.join(IMG_DIR, QR_IMAGE))
        else """        <div class="footer-col qr-box">
          <div class="qr-missing" style="width:100px;height:100px;font-size:11px">二维码<br>待上传</div>
          <p>微信扫码添加</p>
        </div>
"""
    )

    return """  <!-- 页脚 -->
  <footer class="site-footer" id="contact">
    <div class="footer-top">
      <p class="signoff">Get in touch <span>联系摄影师</span></p>
      <div class="footer-cols">
        <div class="footer-col">
          <p class="fir-title">联系我们</p>
          <p class="fir-sub">Contact Us</p>
          <span class="line"><b>微信：</b>{wechat}</span>
        </div>

        <div class="footer-col">
          <h4>关注</h4>
          <div class="social">
            <button type="button" class="social-btn" data-tip="小红书" data-soon="1" aria-label="小红书">{icon_xhs}</button>
          </div>
        </div>

{qr_col}      </div>
    </div>

    <div class="footer-address">
{address_html}    </div>

    <div class="footer-bar">
      <p>{copyright}</p>
    </div>
  </footer>

  <!-- 返回顶部 -->
  <button class="to-top" type="button" aria-label="返回顶部">{icon_up}</button>

  <!-- 轻提示 -->
  <div class="toast" role="status" aria-live="polite"></div>

  <script src="assets/js/main.js{js_v}"></script>
{gate_script}</body>
</html>
""".format(
        wechat=BRAND["wechat"],
        icon_xhs=icon("xiaohongshu"),
        qr_col=qr_col,
        address_html=address_html,
        copyright=BRAND["copyright"],
        icon_up=icon("arrow-up"),
        js_v=_asset_v("assets/js/main.js"),
        gate_script=(
            '  <script src="assets/js/gate.js%s"></script>\n' % _asset_v("assets/js/gate.js")
            if gate_enabled()
            else ""
        ),
    )


def gate_enabled():
    """门禁是否真正生效：开关打开 + 配置文件已生成。"""
    return GATE_ENABLED and os.path.exists(os.path.join(ROOT, "assets", "js", "gate-config.js"))


def _asset_v(rel):
    """
    给 css / js 加 ?v=<文件修改时间>。

    改完样式或脚本、刷新却看不到变化，基本都是浏览器还在用缓存；
    带上版本号后，文件一变 URL 就变，浏览器必然重新下载。
    """
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    try:
        return "?v=%d" % int(os.path.getmtime(p))
    except OSError:
        return ""


def head_html(title, desc, extra_css=""):
    gate_head = ""
    if gate_enabled():
        # 尽早读取配置并在已解锁时移除锁定标记，避免刷新时闪现遮罩
        gate_head = (
            '  <script src="assets/js/gate-config.js%s"></script>\n'
            % _asset_v("assets/js/gate-config.js")
            + "  <script>\n"
            "  (function () {\n"
            "    try {\n"
            "      var c = window.ZIYI_GATE;\n"
            "      if (c && sessionStorage.getItem(c.storeKey) === c.hashHex) {\n"
            "        document.documentElement.className += ' gate-passed';\n"
            "      }\n"
            "    } catch (e) {}\n"
            "  })();\n"
            "  </script>\n"
        )
    return """{mark} 本文件由 build.py 自动生成，请勿手改 -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="renderer" content="webkit">
  <meta name="robots" content="noindex, nofollow, noarchive, noimageindex">
  <meta name="description" content="{desc}">
  <title>{title}</title>
  <link rel="stylesheet" href="assets/css/style.css{css_v}">
{gate_head}{extra_css}</head>
<body class="{body_class}">
""".format(
        mark=GENERATED_MARK,
        title=title,
        desc=desc,
        gate_head=gate_head,
        css_v=_asset_v("assets/css/style.css"),
        extra_css=extra_css,
        body_class="has-gate" if gate_enabled() else "",
    )


def gate_overlay_html():
    """密码门禁的遮罩层（白卡片 + 6 个数字格）。"""
    return """  <!-- 访问密码 -->
  <div class="gate-overlay" role="dialog" aria-modal="true" aria-labelledby="gateTitle">
    <div class="gate-card">
      <div class="gate-brand">ZIYI<small>PRIVATE COLLECTION</small></div>
      <div class="gate-icon">{lock_icon}</div>
      <h2 class="gate-title" id="gateTitle">紫易摄影工作室</h2>
      <p class="gate-sub">本站为私人作品集，请输入 6 位数字密码</p>

      <div class="gate-digits" id="gateDigits">
        <span class="gate-digit"></span><span class="gate-digit"></span><span class="gate-digit"></span><span class="gate-digit"></span><span class="gate-digit"></span><span class="gate-digit"></span>
        <input class="gate-input" id="gateInput" type="text" inputmode="numeric" pattern="[0-9]*"
               maxlength="6" autocomplete="off" autocapitalize="off" autocorrect="off"
               spellcheck="false" aria-label="访问密码（6 位数字）">
      </div>

      <p class="gate-error" id="gateError" role="alert"></p>

      <p class="gate-wx">忘记密码？联系 {brand}
        <button type="button" class="copy-inline" data-copy="{wechat}">复制微信</button>
      </p>
    </div>
  </div>
""".format(
        lock_icon=icon("lock"),
        brand=BRAND["name"],
        wechat=BRAND["wechat"],
    )


def gate_wrap(page):
    """
    统一处理门禁：
      1. 在 <body ...> 之后插入遮罩层
      2. 把正文包进 <div data-gate-content>（默认锁定，解锁后由 JS 移除 is-locked）
    未启用门禁时原样返回。
    """
    if not gate_enabled():
        return page
    marker = "<body class=\"has-gate\">\n"
    if marker not in page:
        return page
    head, rest = page.split(marker, 1)
    # 结尾固定是“  <script src="assets/js/main.js"></script>\n</body>\n</html>\n”
    tail_marker = '\n</body>\n</html>\n'
    if not rest.endswith(tail_marker):
        return page
    body_inner = rest[: -len(tail_marker)]
    return (
        head
        + marker
        + gate_overlay_html()
        + '  <div data-gate-content class="is-locked">\n'
        + body_inner
        + "\n  </div>\n"
        + "</body>\n</html>\n"
    )


def write(path, content):
    """写文件；.html 自动套用访问密码门禁，避免每个 build_* 里重复处理。"""
    if path.endswith(".html"):
        content = gate_wrap(content)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("  写入 %s (%d bytes)" % (os.path.relpath(path, ROOT), len(content.encode("utf-8"))))


# ==========================================================================
# 通用片段
# ==========================================================================
def cover_img(data, key, alt, empty_text="暂无作品"):
    """取某个分类的封面图；没有封面时返回占位块而不是破图。"""
    cover = data["covers"].get(key)
    if not cover:
        return '<span class="thumb-empty">%s</span>' % empty_text
    return '<img src="assets/images/%s" alt="%s" loading="lazy">' % (cover, alt)


def group_cards_html(data):
    """
    首页的顶层分类卡片。

    只出「封面 + 分类名 + 数量」，**不罗列里面的文件夹/作品** ——
    要看内容就点进分类页，层级更干净。
    """
    cards = []
    for g in data["groups"]:
        if g["kind"] == "video":
            count_text = "%d 个视频" % len(g["videos"])
        elif g["children"]:
            count_text = "%d 个分类 · %d 组作品" % (len(g["children"]), len(albums_of(g)))
        else:
            count_text = "%d 组作品" % len(g["albums"])

        cards.append(
            """        <div class="cat-card reveal">
          <a class="cat-card-main" href="{url}">
            <div class="thumb">
              {img}
              <span class="veil"></span>
            </div>
            <div class="cap">
              <h3>{name}</h3>
              <span class="en">{en}</span>
              <span class="cnt">{count_text}</span>
            </div>
          </a>
        </div>""".format(
                url=g["url"],
                img=cover_img(
                    data,
                    g["slug"],
                    "%s作品" % g["name"],
                    empty_text="封面待上传" if g["kind"] == "video" else "暂无作品",
                ),
                name=g["name"],
                en=g["en"],
                count_text=count_text,
            )
        )
    return "\n\n".join(cards)


def album_grid_html(albums, show_group=True):
    """
    作品网格：每个作品（= 一个相册页）一张卡片。

    卡片上带两个筛选标记：
      data-cat = 顶层分类 slug（aiqing / richang / jiaopian / huodong）
      data-sub = 顶层/二级（如 aiqing/hunli），没有二级分类时等于顶层 slug

    show_group=True 时标题带上层级前缀（作品总览页用），
    分类页内部因为已有分组标题，用 False 更干净。
    """
    if not albums:
        return '        <p class="empty-tip">该分类下暂时没有作品</p>'
    items = []
    for a in albums:
        if show_group:
            label = "%s · %s" % (a["sub_name"] or a["group_name"], a["title"])
            tag = '<span class="tag">%s</span>' % a["group_name"]
        else:
            label = a["title"]
            tag = ""
        sub = "%s/%s" % (a["group"], a["sub"]) if a["sub"] else a["group"]
        items.append(
            """        <a class="work-item work-cell reveal" href="{url}" data-cat="{cat}" data-sub="{sub}">
          <div class="frame">
            <img src="assets/images/{cover}" alt="{alt}" loading="lazy">
            {tag}
            <span class="mask"></span>
          </div>
          <div class="info">
            <p class="t">{title}</p>
            <p class="d">{count} 张照片</p>
          </div>
        </a>""".format(
                url=a["url"],
                cat=a["group"],
                sub=sub,
                cover=a["cover"],
                alt=label,
                tag=tag,
                title=label,
                count=a["count"],
            )
        )
    return "\n\n".join(items)


# ==========================================================================
# 首页
# ==========================================================================
def _cat_summary(data):
    """首页「作品分类」下方那行说明，按实际分类数量自动生成（别写死数字）。"""
    n_top = len(data["groups"])
    n_sub = data["total_children"]
    if n_sub:
        return "%d 个顶层分类，下分 %d 个拍摄类型；每个类型下按拍摄时间归档" % (n_top, n_sub)
    return "%d 个顶层分类；每个分类下按拍摄时间归档" % n_top


def build_index(data):
    head = head_html(
        "%s · %s" % (BRAND["name"], BRAND["slogan"]),
        "%s｜%s 婚礼、订婚、领证、求婚、日常、胶片、活动跟拍作品，"
        "共 %d 组作品、%d 张照片。"
        % (BRAND["name"], BRAND["slogan"], data["total_albums"], data["total_photos"]),
    )

    cat_cards = group_cards_html(data)

    latest = album_grid_html(data["latest"][:6])
    latest_stats = "共 %d 组作品 · %d 张照片 · %d 个视频" % (
        data["total_albums"], data["total_photos"], data["total_videos"])

    stories = [
        ("独立摄影师，不是流水线", "自己沟通、自己拍摄、自己修图，风格不会走样。"),
        ("一对新人的完整跟拍流程", "从妆发到敬酒，全程只由一位摄影师记录。"),
        ("底片全给，不过度修图", "保留真实的肤色与光影，只做必要的调整。"),
    ]
    story_html = "\n".join(
        """        <article class="story reveal">
          <h3>{t}</h3>
          <p>{d}</p>
        </article>""".format(t=t, d=d)
        for t, d in stories
    )

    frames = []
    import filecmp
    from html import escape
    labels = {path: (en, cn) for path, en, cn in HERO_TITLES}
    candidates = {}
    for album in data["all_albums"]:
        for path in album["images"]:
            if path in labels:
                candidates[path] = album
    slides = data["hero_slides"]
    for i, img in enumerate(slides):
        url, category, en, cn = "works.html", BRAND["name"], "Ziyi", "摄影作品"
        for original, album in candidates.items():
            if filecmp.cmp(os.path.join(IMG_DIR, img), os.path.join(IMG_DIR, original), shallow=False):
                url, category = album["url"], album["group_name"]
                en, cn = labels[original]
                break
        action = "浏览作品" if url == "works.html" else "进入影集"
        img = escape(img.replace("%", "%25").replace("#", "%23"))
        active = "is-active" if not i else ""
        loading = 'fetchpriority="high"' if not i else 'loading="lazy"'
        frames.append(f"""
        <a href="{url}" class="scene {active}" aria-hidden="{str(bool(i)).lower()}" tabindex="{-1 if i else 0}">
          <picture>
            <img class="hero-slide" src="assets/images/{img}" alt="{category} · {cn}" {loading}>
          </picture>
          <span class="caption"><small>{category}　 /　 {cn}</small>
            <strong>{en}</strong><span>{action}　⟶</span>
          </span>
        </a>""")
    hero_block = "".join(frames)
    portraits = [data["avatar"] or data["hero"], HOME_DIR_NAME + "/轮播/3.jpg"]
    about_images = "".join(
        '<img src="assets/images/%s" alt="%s" loading="lazy">' % (photo, alt)
        for photo, alt in zip(portraits, ["紫易摄影师头像", "摄影师在山间"])
        if photo and os.path.isfile(os.path.join(IMG_DIR, photo))
    )

    body = """{head}
{nav}
  <main>
    <section class="hero" data-hero-slides data-interval="{interval}" aria-label="代表作品">
      <h1 class="sr-only">{brand}</h1>
      {hero_block}
      <div class="film-controls">
        <button aria-label="上一张" data-step="-1">←</button>
        <span class="position">01</span><i></i><span>{total:02}</span>
        <button aria-label="下一张" data-step="1">→</button>
        <button class="play" aria-label="暂停轮播">Ⅱ</button>
      </div>
    </section>
    <!-- ① 顶部：工作室介绍 -->
    <section class="about" id="about">
      <div class="section">
        <div class="about-grid">
          <div class="about-avatar reveal">
            {about_img_tag}
          </div>
          <div class="about-body reveal">
            <h3>{brand}</h3>
            <p class="sub">Independent Photographer</p>
            <p class="slogan">{slogan}</p>
            <p class="txt">{intro}</p>
            <div class="about-contact">
              <span><b>微信：</b>{wechat}</span>
              <span><b>拍摄：</b>{cat_names}</span>
            </div>
          </div>
        </div>
      </div>
    </section>


    <!-- ② 拍摄方式 -->
    <section class="section" id="why">
      <div class="section-head reveal">
        <p class="en">How We Shoot</p>
        <h2>拍摄方式</h2>
        <span class="bar"></span>
      </div>
      <div class="story-grid">
{story_html}
      </div>
    </section>

\n    <!-- ③ 作品展示：分类 -->
    <section class="section" id="category">
      <div style="max-width:1320px;margin:0 auto">
        <div class="section-head reveal">
          <p class="en">Collections</p>
          <h2>作品分类</h2>
          <span class="bar"></span>

        </div>
        <div class="cat-grid">
{cat_cards}
        </div>
      </div>
    </section>

    <!-- ③ 作品展示：最新作品 -->
    <section class="section" id="featured">
      <div class="section-head reveal">
        <p class="en">Latest</p>
        <h2>最新作品</h2>
        <span class="bar"></span>
        <p>{latest_stats}</p>
      </div>
      <div class="work-grid">
{latest}
      </div>
      <div class="more-btn-row reveal">
        <a class="more-btn" href="works.html">查看全部作品</a>
      </div>
    </section>

    <!-- 联系信息统一放在页脚（深色区块），此处不再重复 -->
  </main>

{footer}""".format(
        head=head,
        nav=nav_html(data, page="home"),
        hero_block=hero_block,
        total=len(frames), interval=HERO_INTERVAL_MS,
        en=BRAND["en"],
        brand=BRAND["name"],
        slogan=BRAND["slogan"],
        cat_cards=cat_cards,
        cat_summary=_cat_summary(data),
        latest=latest,
        latest_stats=latest_stats,
        story_html=story_html,
        about_img_tag=about_images,
        intro=BRAND["intro"],
        wechat=BRAND["wechat"],
        cat_names=" / ".join(g["name"] for g in data["groups"]),
        footer=footer_html(),
    )

    write(os.path.join(ROOT, "index.html"), body)


# ==========================================================================
# 全部作品页（两级分类筛选）
# ==========================================================================
def build_works(data):
    head = head_html(
        "全部作品 - %s" % BRAND["name"],
        "%s 作品总览：共 %d 组作品、%d 张照片，可按分类筛选。"
        % (BRAND["name"], data["total_albums"], data["total_photos"]),
    )

    # 第一行：全部 + 顶层分类；第二行：二级分类
    top_row = [
        '          <button type="button" class="filter-item is-active" data-filter="all">全部'
        '<span class="filter-count">%d</span></button>' % data["total_albums"]
    ]
    sub_row = []
    for g in data["groups"]:
        if g["kind"] == "video":
            continue  # 视频不在这个网格里，单独一页
        top_row.append(
            '          <button type="button" class="filter-item" data-filter="{slug}">{name}'
            '<span class="filter-count">{n}</span></button>'.format(
                slug=g["slug"], name=g["name"], n=len(albums_of(g))
            )
        )
        if g["children"]:
            sub_row.append('          <span class="filter-label">%s</span>' % g["name"])
            for c in g["children"]:
                sub_row.append(
                    '          <button type="button" class="filter-item" data-filter="{f}">'
                    '{name}<span class="filter-count">{n}</span></button>'.format(
                        f="%s/%s" % (g["slug"], c["slug"]),
                        name=c["name"],
                        n=len(c["albums"]),
                    )
                )

    # 按拍摄时间倒序（与页面标题里写的顺序一致）
    cell_html = album_grid_html(data["latest"])

    body = """{head}
{nav}
  <main>
    <section class="page-hero">
      <p class="en">Portfolio</p>
      <h1>全部作品</h1>
      <p>共 {albums} 组作品 · {photos} 张照片 · 另有 {videos} 个视频 · 按拍摄时间倒序</p>
    </section>

    <section class="section" style="padding-top:56px">
      <div class="filter-bar">
        <div class="filter-row">
{top_row}
        </div>
        <div class="filter-row filter-row-sub">
{sub_row}
        </div>
      </div>

      <div class="work-grid">
{cell_html}

        <p class="empty-tip" style="display:none">该分类下暂时没有作品</p>
      </div>
    </section>
  </main>

{footer}""".format(
        head=head,
        nav=nav_html(data, page="works"),
        albums=data["total_albums"],
        photos=data["total_photos"],
        videos=data["total_videos"],
        top_row="\n".join(top_row),
        sub_row="\n".join(sub_row),
        cell_html=cell_html,
        footer=footer_html(),
    )

    write(os.path.join(ROOT, "works.html"), body)


# ==========================================================================
# 顶层分类页 / 二级分类页 / 视频页
# ==========================================================================
def group_chips_html(data, current_slug):
    """「其他分类」快捷入口。"""
    chips = []
    for g in data["groups"]:
        if g["slug"] == current_slug:
            continue
        n = len(g["videos"]) if g["kind"] == "video" else len(albums_of(g))
        unit = "个" if g["kind"] == "video" else "组"
        chips.append(
            '<a class="chip%s" href="%s">%s<i>%d %s</i></a>'
            % (" is-empty" if not n else "", g["url"], g["name"], n, unit)
        )
    return "\n          ".join(chips)


def sibling_chips_html(group, current_slug):
    """同一个顶层分类下的其他二级分类。"""
    chips = []
    for c in group["children"]:
        chips.append(
            '<a class="chip%s" href="%s">%s<i>%d</i></a>'
            % (
                " is-active" if c["slug"] == current_slug else "",
                c["url"],
                c["name"],
                len(c["albums"]),
            )
        )
    return "\n            ".join(chips)


def sub_cards_html(g, data):
    """
    顶层分类页的二级分类卡片。

    每个二级分类只出一张卡片：封面取该分类下**最近日期**那组作品的第一张图
    （相册已按日期倒序排好，第一组就是最新的）。

    卡片上**不罗列**里面的作品文件夹，只写「N 组作品 · M 张」，
    要看作品列表就点这张卡片 —— 多一层点击，层级才清楚。
    """
    cards = []
    for c in g["children"]:
        albums = c["albums"]
        photos = sum(a["count"] for a in albums)
        cover = data["covers"].get("%s/%s" % (g["slug"], c["slug"]))

        img = (
            '<img src="assets/images/%s" alt="%s作品" loading="lazy">' % (cover, c["name"])
            if cover
            else '<span class="thumb-empty">暂无作品</span>'
        )

        cards.append(
            """        <div class="cat-card reveal">
          <a class="cat-card-main" href="{url}">
            <div class="thumb">
              {img}
              <span class="veil"></span>
            </div>
            <div class="cap">
              <h3>{name}</h3>
              <span class="en">{en}</span>
              <span class="cnt">{n} 组作品 · {p} 张</span>
            </div>
          </a>
        </div>""".format(
                url=c["url"],
                img=img,
                name=c["name"],
                en=c["en"],
                n=len(albums),
                p=photos,
            )
        )
    return "\n\n".join(cards)


def build_group(g, data):
    """顶层分类页：有二级分类就只列分类卡片，没有就直接列作品。"""
    if g["kind"] == "video":
        return build_video(g, data)

    albums = albums_of(g)
    photos = photos_of(g)

    head = head_html(
        "%s作品 - %s" % (g["name"], BRAND["name"]),
        "%s｜%s 共 %d 组作品、%d 张照片。"
        % (g["name"], BRAND["name"], len(albums), photos),
    )

    if g["children"]:
        blocks_html = """      <div class="group-head reveal">
        <h2>分类<span class="en">{n} CATEGORIES</span></h2>
        <span class="group-more">{albums} 组作品 · {photos} 张照片，点封面进入</span>
      </div>
      <div class="cat-grid">
{cards}
      </div>""".format(
            n=len(g["children"]),
            albums=len(albums),
            photos=photos,
            cards=sub_cards_html(g, data),
        )
    else:
        blocks_html = """      <div class="work-grid">
%s
      </div>""" % album_grid_html(g["albums"], show_group=False)

    body = """{head}
{nav}
  <main>
    <section class="page-hero">
      <p class="en">{en}</p>
      <h1>{name}</h1>
      <p>{albums} 组作品 · {photos} 张照片</p>
    </section>

    <section class="section" style="padding-top:56px">
      <div class="other-cats">
          <span class="chip-label">其他分类</span>
          {chips}
      </div>

{blocks}
    </section>
  </main>

{footer}""".format(
        head=head,
        nav=nav_html(data, active_group=g["slug"]),
        en=g["en"],
        name=g["name"],
        albums=len(albums),
        photos=photos,
        chips=group_chips_html(data, g["slug"]),
        blocks=blocks_html,
        footer=footer_html(),
    )

    write(os.path.join(ROOT, g["url"]), body)


def build_sub(g, c, data):
    """二级分类页：该分类下的全部作品。"""
    photos = sum(a["count"] for a in c["albums"])

    head = head_html(
        "%s%s作品 - %s" % (g["name"], c["name"], BRAND["name"]),
        "%s · %s｜共 %d 组作品、%d 张照片。"
        % (g["name"], c["name"], len(c["albums"]), photos),
    )

    body = """{head}
{nav}
  <main>
    <section class="page-hero">
      <p class="en">{en}</p>
      <h1>{sub}</h1>
      <p>{parent} · {albums} 组作品 · {photos} 张照片</p>
    </section>

    <section class="section" style="padding-top:56px">
      <div class="other-cats">
          <span class="chip-label">{parent} 其他分类</span>
          {chips}
      </div>
      <div class="work-grid">
{grid}
      </div>
    </section>
  </main>

{footer}""".format(
        head=head,
        nav=nav_html(data, active_group=g["slug"]),
        en=c["en"],
        sub=c["name"],
        parent=g["name"],
        albums=len(c["albums"]),
        photos=photos,
        chips=sibling_chips_html(g, c["slug"]),
        grid=album_grid_html(c["albums"], show_group=False),
        footer=footer_html(),
    )

    write(os.path.join(ROOT, c["url"]), body)


def build_video(g, data):
    """视频页：每个视频一块播放器。"""
    head = head_html(
        "%s - %s" % (g["name"], BRAND["name"]),
        "%s｜共 %d 个视频。" % (g["name"], len(g["videos"])),
    )

    cards = []
    for i, v in enumerate(g["videos"]):
        poster = g["posters"][i] if i < len(g["posters"]) else None
        poster_attr = ' poster="assets/images/%s"' % poster if poster else ""
        cards.append(
            """        <figure class="video-card reveal">
          <video src="assets/images/{src}"{poster} controls preload="metadata" playsinline></video>
          <figcaption>{name}</figcaption>
        </figure>""".format(
                src=v, poster=poster_attr, name=os.path.splitext(os.path.basename(v))[0]
            )
        )
    grid = "\n\n".join(cards) if cards else '        <p class="empty-tip">还没有视频</p>'

    body = """{head}
{nav}
  <main>
    <section class="page-hero">
      <p class="en">{en}</p>
      <h1>{name}</h1>
      <p>共 {n} 个视频</p>
    </section>

    <section class="section" style="padding-top:56px">
      <div class="other-cats">
          <span class="chip-label">其他分类</span>
          {chips}
      </div>
      <div class="video-grid">
{grid}
      </div>
    </section>
  </main>

{footer}""".format(
        head=head,
        nav=nav_html(data, active_group=g["slug"]),
        en=g["en"],
        name=g["name"],
        n=len(g["videos"]),
        chips=group_chips_html(data, g["slug"]),
        grid=grid,
        footer=footer_html(),
    )

    write(os.path.join(ROOT, g["url"]), body)


# ==========================================================================
# 相册页：某一次拍摄的照片（800px 单列图片流，仿 feiyunshan.com/work/...）
# ==========================================================================
def build_album(album, data):
    """相册页：某一次拍摄的全部照片。标题来自文件夹名（日期 / 日期-地点 / 名称）。"""
    cat_label = album["sub_name"] or album["group_name"]
    label = "%s · %s" % (cat_label, album["title"])
    group_url = "%s.html" % album["group"]

    head = head_html(
        "%s - %s" % (label, BRAND["name"]),
        "%s｜%s 共 %d 张照片。" % (label, BRAND["name"], album["count"]),
    )

    # 面包屑：顶层分类 / 二级分类
    crumbs = '<a class="cat" href="%s">%s</a>' % (group_url, album["group_name"])
    if album["sub"]:
        crumbs += ' <span>/</span> <a class="cat" href="%s">%s</a>' % (
            album["sub_url"],
            album["sub_name"],
        )

    # 图片流（第一张立即加载，其余懒加载）
    # 带上 width/height：大图（平均 10 MB）加载时页面不会跳动
    stream_items = []
    for i, img in enumerate(album["images"], 1):
        size = album["sizes"][i - 1] if i <= len(album["sizes"]) else None
        wh = ' width="%d" height="%d"' % size if size else ""
        stream_items.append(
            """        <div class="stream-item">
          <img src="assets/images/{img}" alt="{alt} 第{i}张"{wh} loading="{lazy}" decoding="async" data-lightbox="1">
          <button class="zoom" type="button" aria-label="查看大图" data-lightbox="1">{zoom}</button>
        </div>""".format(
                img=img,
                alt=label,
                i=i,
                wh=wh,
                zoom=icon("zoom"),
                lazy="eager" if i == 1 else "lazy",
            )
        )
    # 连续竖幅成对展示，落单的照片保留完整构图。
    pending = None
    for idx, size in enumerate(album["sizes"][:len(stream_items)]):
        if not size or size[0] >= size[1]:
            pending = None
        elif pending is None:
            pending = idx
            stream_items[idx] = stream_items[idx].replace('class="stream-item"', 'class="stream-item portrait"')
        else:
            stream_items[pending] = stream_items[pending].replace('stream-item portrait', 'stream-item pair')
            stream_items[idx] = stream_items[idx].replace('class="stream-item"', 'class="stream-item pair"')
            pending = None
    stream_html = "\n".join(stream_items)

    # 更多作品：同二级分类的优先，其次同顶层分类，最后从全站补，最多 5 个
    pool = []
    seen = {album["url"]}
    for g in data["groups"]:
        if g["slug"] != album["group"]:
            continue
        siblings = albums_of(g)
        siblings.sort(key=lambda a: a["sub"] == album["sub"], reverse=True)
        for a in siblings:
            if a["url"] in seen:
                continue
            seen.add(a["url"])
            pool.append(a)
    for a in data["latest"]:
        if len(pool) >= 5:
            break
        if a["url"] in seen:
            continue
        seen.add(a["url"])
        pool.append(a)
    pool = pool[:5]

    more_html = "\n".join(
        """          <a href="{url}" title="{t}">
            <img src="assets/images/{fn}" alt="{t}" loading="lazy">
          </a>""".format(
            url=a["url"],
            t="%s · %s" % (a["sub_name"] or a["group_name"], a["title"]),
            fn=a["cover"],
        )
        for a in pool
    )

    body = """{head}
{nav}
  <main>
    <div class="stream">
      <!-- 作品信息 -->
      <div class="stream-head">
        <h1 class="work-title" title="{folder}">{title}</h1>
        <p class="work-meta">
          {crumbs}
        </p>
      </div>

      <div class="stream-body">
{stream_html}
      </div>

      <!-- 操作条 -->
      <div class="work-operate">
        <span class="work-count">共 {count} 张 · {cat_label}</span>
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
        nav=nav_html(data, active_group=album["group"]),
        folder=album["dir"],
        title=album["title"],
        crumbs=crumbs,
        stream_html=stream_html,
        count=album["count"],
        cat_label=cat_label,
        share_icon=icon("share"),
        more_html=more_html,
        footer=footer_html(),
    )

    write(os.path.join(ROOT, album["url"]), body)


# ==========================================================================
# PDF 作品集导出：给客户发微信/邮件用，不需要托管、不需要联网
#   python build.py --pdf "易与爱情/婚礼/2026-10-3-上海崇明"
#   python build.py --pdf 上海崇明
#   python build.py --pdf 易与日常/汉服          （整个二级分类，逐本导出）
# ==========================================================================
PDF_DIR_NAME = "导出"
PDF_DPI = 150
A4_MM = (210.0, 297.0)


def _pdf_font(size):
    """中文字体：优先微软雅黑，其次黑体/宋体。"""
    from PIL import ImageFont

    for p in (
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ):
        try:
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def _a4_px(dpi=PDF_DPI):
    """A4 在指定 dpi 下的像素尺寸（1240×1754 @150dpi）。"""
    return (
        int(round(A4_MM[0] / 25.4 * dpi)),
        int(round(A4_MM[1] / 25.4 * dpi)),
    )


def _open_jpeg_fast(path, target_edge):
    """
    读图并快速缩到目标尺寸。

    6600 万像素那种大图，先让 Pillow 用 draft() 以 1/2、1/4、1/8 解码，
    快好几倍、内存也省；再用 LANCZOS 缩到最终尺寸。
    """
    from PIL import Image, ImageOps

    im = Image.open(path)
    try:
        im.draft("RGB", (target_edge * 2, target_edge * 2))
    except Exception:  # noqa: BLE001
        pass
    im = ImageOps.exif_transpose(im).convert("RGB")
    if max(im.size) > target_edge:
        r = target_edge / float(max(im.size))
        im = im.resize(
            (max(1, int(round(im.width * r))), max(1, int(round(im.height * r)))),
            Image.LANCZOS,
        )
    return im


def _fit_on_page(im, w, h, margin, bg=(255, 255, 255)):
    """等比缩放居中放到白底页面上（不裁切）。"""
    from PIL import Image

    canvas = Image.new("RGB", (w, h), bg)
    avail_w = max(1, w - margin * 2)
    avail_h = max(1, h - margin * 2)
    r = min(avail_w / float(im.width), avail_h / float(im.height))
    nw = max(1, int(round(im.width * r)))
    nh = max(1, int(round(im.height * r)))
    t = im.resize((nw, nh), Image.LANCZOS) if (nw, nh) != im.size else im
    canvas.paste(t, ((w - nw) // 2, (h - nh) // 2))
    return canvas


def _pdf_cover(album, w, h, margin):
    """封面页：工作室名 + 分类 + 标题 + 张数 + 封面图 + 页脚。"""
    from PIL import Image, ImageDraw

    canvas = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(canvas)

    f_brand = _pdf_font(int(w * 0.026))
    f_title = _pdf_font(int(w * 0.058))
    f_meta = _pdf_font(int(w * 0.024))
    f_small = _pdf_font(int(w * 0.019))

    d.text((margin, margin), BRAND["name"], font=f_brand, fill=(140, 140, 140))

    cat = album["sub_name"] or album["group_name"]
    d.text((margin, int(h * 0.15)), cat, font=f_meta, fill=(176, 141, 87))
    d.text((margin, int(h * 0.19)), album["title"], font=f_title, fill=(17, 17, 17))
    d.text(
        (margin, int(h * 0.19) + int(w * 0.085)),
        "共 %d 张照片" % album["count"],
        font=f_meta,
        fill=(125, 125, 125),
    )

    foot_y = h - margin - int(w * 0.05)
    d.text((margin, foot_y), "微信 %s" % BRAND["wechat"], font=f_small, fill=(120, 120, 120))
    d.text((margin, foot_y + int(w * 0.032)), BRAND["slogan"], font=f_small, fill=(170, 170, 170))

    top = int(h * 0.19) + int(w * 0.13)
    bottom = foot_y - int(w * 0.03)
    box_h = max(1, bottom - top)
    cover_path = os.path.join(IMG_DIR, album["cover"].replace("/", os.sep))
    try:
        cover = _open_jpeg_fast(cover_path, max(w, h))
        r = min((w - margin * 2) / float(cover.width), box_h / float(cover.height))
        nw, nh = max(1, int(cover.width * r)), max(1, int(cover.height * r))
        canvas.paste(
            cover.resize((nw, nh), Image.LANCZOS),
            (margin + ((w - margin * 2) - nw) // 2, top + (box_h - nh) // 2),
        )
    except Exception as exc:  # noqa: BLE001
        print("\n    ! 封面图读取失败: %s" % exc)

    return canvas


def _resolve_albums(data, spec):
    """把命令行里的字符串解析成作品列表（完整目录 / 目录片段 / 标题片段）。"""
    spec = (spec or "").strip().replace("\\", "/").strip("/")
    if not spec:
        return []
    albums = data["all_albums"]
    exact = [a for a in albums if a["dir"] == spec]
    if exact:
        return exact
    tail = [a for a in albums if a["dir"].endswith("/" + spec)]
    if tail:
        return tail
    key = spec.lower()
    return [a for a in albums if key in a["dir"].lower() or key in a["title"].lower()]


def export_pdf(spec, quality=85):
    """导出 PDF 作品集，返回成功生成的数量。"""
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("  ! 需要 Pillow：pip install Pillow")
        return 0

    data = build_photo_data()
    albums = _resolve_albums(data, spec)
    if not albums:
        print("  ! 没找到匹配的作品：%s" % spec)
        print("    三种写法都行：")
        print("      易与爱情/婚礼/2026-10-3-上海崇明   （完整目录）")
        print("      上海崇明                          （目录片段）")
        print("      易与日常/汉服                     （整个二级分类，逐本导出）")
        print("    当前的作品（前 8 个）：")
        for a in data["all_albums"][:8]:
            print("      %s   （%d 张）" % (a["dir"], a["count"]))
        return 0

    out_dir = os.path.join(ROOT, PDF_DIR_NAME)
    os.makedirs(out_dir, exist_ok=True)
    w, h = _a4_px()
    margin = int(w * 0.07)

    print("  匹配到 %d 组作品，输出到 %s/" % (len(albums), PDF_DIR_NAME))
    done = 0
    for album in albums:
        fname = _safe_filename("%s-%s" % (album["sub_name"] or album["group_name"], album["name"]))
        out = os.path.join(out_dir, fname + ".pdf")
        print("    %-46s" % (fname + ".pdf"), end="", flush=True)
        pages = [_pdf_cover(album, w, h, margin)]
        fail = 0
        for img in album["images"]:
            p = os.path.join(IMG_DIR, img.replace("/", os.sep))
            try:
                photo = _open_jpeg_fast(p, max(w, h) * 2)
            except Exception:  # noqa: BLE001
                fail += 1
                continue
            pages.append(_fit_on_page(photo, w, h, margin))
        try:
            pages[0].save(
                out,
                "PDF",
                save_all=True,
                append_images=pages[1:],
                resolution=PDF_DPI,
                quality=quality,
            )
        except TypeError:
            pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=PDF_DPI)
        extra = ("（%d 张读取失败）" % fail) if fail else ""
        print(" %3d 页  %6.1f MB %s" % (len(pages), os.path.getsize(out) / 1024 / 1024, extra))
        done += 1
    return done


# ==========================================================================
# 主流程
# ==========================================================================
def print_listing():
    """--list：只列出发现的作品，不生成页面。"""
    report = {}
    data = build_photo_data(report)
    print("=" * 64)
    print("作品清点（仅列出，不生成页面）")
    print("=" * 64)
    for g in data["groups"]:
        if g["kind"] == "video":
            print("\n%s（%s/）—— %d 个视频" % (g["name"], g["dir"], len(g["videos"])))
            for v in g["videos"]:
                print("    %s" % v)
            continue
        print("\n%s（%s/）" % (g["name"], g["dir"]))
        if g["children"]:
            for c in g["children"]:
                n = sum(a["count"] for a in c["albums"])
                print("  -- %s（%s/）—— %d 组 / %d 张" % (c["name"], c["dir"], len(c["albums"]), n))
                for a in c["albums"]:
                    print("       %-28s %3d 张  ->  %s" % (a["title"], a["count"], a["url"]))
        else:
            for a in g["albums"]:
                print("    %-28s %3d 张  ->  %s" % (a["title"], a["count"], a["url"]))
    print("\n合计: %d 组作品 / %d 张照片 / %d 个视频"
          % (data["total_albums"], data["total_photos"], data["total_videos"]))
    _print_dir_report(report)
    return data


def _print_dir_report(report):
    """把扫描时发现的『会被忽略的东西』明确告诉用户，避免静默失败。"""
    lines = []
    if report.get("empty_dirs"):
        lines.append("  · 以下作品文件夹里没有图片，已跳过：")
        for d in report["empty_dirs"]:
            lines.append("      %s" % d)
    if report.get("loose_files"):
        lines.append("  · 以下图片直接放在分类目录里、没有进作品文件夹，已忽略：")
        for d in report["loose_files"][:10]:
            lines.append("      %s" % d)
        if len(report["loose_files"]) > 10:
            lines.append("      …… 另有 %d 个" % (len(report["loose_files"]) - 10))
    if report.get("unknown_cats"):
        lines.append("  · assets/images 下有以下文件夹不属于任何已知分类，已忽略：")
        for d in report["unknown_cats"]:
            lines.append("      %s/    （如需启用，在 build.py 的 CATEGORIES 里登记）" % d)
    if lines:
        print("")
        for ln in lines:
            print(ln)


# ==========================================================================
# 监听模式：目录有变化就自动重新生成
# ==========================================================================
def _snapshot_images():
    """给 assets/images 下所有文件拍一个『路径 -> (mtime, size)』快照。"""
    snap = {}
    for root, dirs, files in os.walk(IMG_DIR):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            if f.startswith("."):
                continue
            p = os.path.join(root, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            snap[p] = (int(st.st_mtime), st.st_size)
    return snap


def _pick_summary(text):
    """从辅助脚本的输出里挑一行有信息量的摘要。"""
    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    for key in ("完成", "没有需要", "共 "):
        for l in lines:
            if key in l:
                return l
    return lines[-1] if lines else ""


def _run_helper(name, timeout=3600):
    """跑同目录下的辅助脚本（compress_photos.py / add_watermark.py）。"""
    import subprocess

    path = os.path.join(ROOT, name)
    if not os.path.exists(path):
        return True, "(没有 %s，跳过)" % name
    try:
        r = subprocess.run(
            [sys.executable, path],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except Exception as exc:  # noqa: BLE001
        return False, "运行出错：%s" % exc
    return r.returncode == 0, _pick_summary((r.stdout or "") + (r.stderr or ""))


def preprocess_photos(quiet=False):
    """
    生成页面前，先把新照片处理一遍：加水印 + 长边缩到 2000px。

    用 add_watermark.py 一步完成（它自带原图备份），**不再调用 compress_photos.py**：
    水印脚本本来就会把长边缩到 2000，先压到 2400 再缩到 2000 等于白做一次重编码，
    画质还多损失一轮。compress_photos.py 保留为独立工具，需要单独压图时手动跑。

    add_watermark.py 是幂等的（按 EXIF 标记 ZIYI-WM-v1 判断），
    没有新照片时几乎不耗时，重复运行也不会加第二层水印。
    仅由 `--watch` 和「重新生成站点.bat」调用；单独跑 `python build.py` 不会触发。
    """
    ok, summary = _run_helper("add_watermark.py")
    if not quiet:
        print("  加水印：%s %s" % ("✓" if ok else "✗", summary), flush=True)
    elif not ok:
        print("  ! 加水印失败：%s" % summary, flush=True)


def watch(interval=2.0, open_browser=False):
    """
    每隔 interval 秒检查一次 assets/images，有变化就重新生成。
    Ctrl+C 退出。仅使用标准库，无额外依赖。

    监听模式下，新增/修改照片时会先自动压缩 + 加水印，再生成页面。
    """
    print("=" * 64)
    print("监听模式：assets/images 有变化就自动重新生成")
    print("（新照片会自动压缩 + 加水印）")
    print("按 Ctrl+C 退出")
    print("=" * 64)

    def rebuild(reason, media_changed=True):
        msg = "\n%s 检测到变化：%s" % (time.strftime("%H:%M:%S"), reason)
        print(msg, flush=True)
        if media_changed:
            preprocess_photos(quiet=True)
        try:
            main()
        except SystemExit as e:
            if e.code:
                print("  生成失败，等待目录变化…", flush=True)
        sys.stdout.flush()

    rebuild("首次生成", media_changed=True)
    snap = _snapshot_images()
    print("\n%s 已就绪，正在监听…" % time.strftime("%H:%M:%S"), flush=True)

    try:
        while True:
            time.sleep(interval)
            new_snap = _snapshot_images()
            if new_snap == snap:
                continue
            added = sorted(set(new_snap) - set(snap))
            removed = sorted(set(snap) - set(new_snap))
            changed = sorted(
                k for k in set(snap) & set(new_snap) if snap[k] != new_snap[k]
            )
            bits = []
            if added:
                bits.append("新增 %d 个文件" % len(added))
            if removed:
                bits.append("删除 %d 个文件" % len(removed))
            if changed:
                bits.append("修改 %d 个文件" % len(changed))
            snap = new_snap
            # 只有新增/修改才需要重新压缩和加水印；纯删除不用
            rebuild("、".join(bits), media_changed=bool(added or changed))
            snap = _snapshot_images()
            print("%s 继续监听…" % time.strftime("%H:%M:%S"), flush=True)
    except KeyboardInterrupt:
        print("\n已退出监听模式。")


def _clean_pages():
    """
    清理上一轮生成的页面。

    只删两类，绝不会误删别的东西：
      1) 带 GENERATED_MARK 标记的 —— 本脚本自己生成的页面
      2) 旧版本（8 个英文分类）遗留下来的页面

    有了第 1 条，分类改名、删除作品文件夹之后都不会留下孤儿页。
    """
    legacy = {"hunli", "dinghun", "lingzheng", "huodong", "xinzhongshi",
              "qinglv", "hanfu", "other"}
    legacy_album = re.compile(r"^(%s)-\d{4}-\d{2}-\d{2}$" % "|".join(sorted(legacy)))
    stale = {"wedding", "engagement", "registration", "street", "birthday", "events"}

    removed = []
    for name in sorted(os.listdir(ROOT)):
        if not name.endswith(".html"):
            continue
        stem = name[:-5]
        path = os.path.join(ROOT, name)
        drop = stem in legacy or stem in stale or bool(legacy_album.match(stem))
        if not drop:
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    drop = GENERATED_MARK in f.read(4096)
            except OSError:
                drop = False
        if drop:
            os.remove(path)
            removed.append(name)
    return removed


def main():
    print("=" * 64)
    print("紫易摄影工作室 · 静态站点生成")
    print("=" * 64)

    print("[1/4] 扫描作品目录 assets/images/<分类>/[<二级分类>/]<作品>/ ...")
    report = {}
    data = build_photo_data(report)
    for g in data["groups"]:
        if g["kind"] == "video":
            print("  %-8s %-8s %d 个视频" % (g["slug"], g["name"], len(g["videos"])))
            continue
        print("  %-8s %-8s %d 组作品, %d 张照片"
              % (g["slug"], g["name"], len(albums_of(g)), photos_of(g)))
        for c in g["children"]:
            print("      %-8s %d 组, %d 张"
                  % (c["name"], len(c["albums"]), sum(a["count"] for a in c["albums"])))

    if data["total_albums"] == 0 and data["total_videos"] == 0:
        print("\n  ! 没有扫描到任何作品，无法生成站点。")
        print("    正确的目录结构（顶层分类 / 二级分类 / 作品文件夹）：")
        print("      assets/images/易与爱情/婚礼/2026-10-3-上海崇明/1.jpg")
        print("      assets/images/易与日常/汉服/汉服精修/1.jpg")
        print("      assets/images/易与胶片/2026-10-5-云栖/胶片-1.jpg")
        print("      assets/images/易与活动/陇州社火/1.jpg")
        print("      assets/images/易与视频/xxx.mp4")
        print("    顶层文件夹名必须是：%s" % "、".join(g["dir"] for g in data["groups"]))
        _print_dir_report(report)
        sys.exit(1)

    print("  合计: %d 组作品 / %d 张照片 / %d 个视频"
          % (data["total_albums"], data["total_photos"], data["total_videos"]))
    _print_dir_report(report)

    print("\n[2/4] 检查站内素材（二维码 / 首页封面 / 头像 / 导航站标）")
    qr_file = os.path.join(IMG_DIR, QR_IMAGE)
    if os.path.exists(qr_file):
        print("  已找到: assets/images/%s (%.1f KB)" % (QR_IMAGE, os.path.getsize(qr_file) / 1024))
    else:
        print("  ! 未找到 assets/images/%s" % QR_IMAGE)
        print("    页面会显示「二维码待上传」占位，把图片放到该路径后重新运行即可。")

    # ---- 首页素材现状 ----
    n_slides = len(data["hero_slides"])
    if n_slides > 1:
        print("  首页大图: %d 张轮播，每 %g 秒换一张" % (n_slides, HERO_INTERVAL_MS / 1000))
        for s in data["hero_slides"]:
            print("    - %s" % s)
    elif n_slides == 1:
        print("  首页大图: %s（只有 1 张，静态显示）" % data["hero_slides"][0])
        print("    想做成轮播：往 assets/images/%s/%s/ 里再放几张，每 %d 秒切一张。"
              % (HOME_DIR_NAME, HOME_SLIDE_DIR_NAMES[0], HERO_INTERVAL_MS / 1000))
    else:
        print("  ! 首页大图没有可用图片，首屏会没有底图")
        print("    放一张 assets/images/%s/封面.jpg，或多张放进 %s/ 做成轮播"
              % (HOME_DIR_NAME, HOME_SLIDE_DIR_NAMES[0]))

    if data["home_avatar"]:
        print("  首页头像: %s" % data["home_avatar"])
    else:
        print("  ! 首页头像: 未提供，暂用作品库里的照片代替")
        print("    放一张方形的 assets/images/%s/头像.jpg 即可" % HOME_DIR_NAME)

    if data["home_logo"]:
        print("  导航站标: %s" % data["home_logo"])
    elif data["home_mark"]:
        print("  导航徽标: %s（站名仍用文字）" % data["home_mark"])
    else:
        print("  导航站标: 未提供，用页面文字排版")
        print("    想用自己的 logo，放一张图即可（扩展名随意）：")
        print("      assets/images/%s/logo.png   整块站标（徽标 + 站名 + 英文）" % HOME_DIR_NAME)
        print("      assets/images/%s/标识.png   只换方形徽标，站名保留文字" % HOME_DIR_NAME)

    for g in data["groups"]:
        if g["kind"] != "video" or not g["videos"]:
            continue
        have = sum(1 for p in g["posters"] if p)
        cover_dir = os.path.join(IMG_DIR, g["dir"], VIDEO_COVER_DIR)
        group_cover = _find_named_image(cover_dir, VIDEO_COVER_NAMES)
        print("  %s 封面：分类卡片 %s；单个视频 %d/%d 有封面"
              % (g["name"], group_cover or "（未设置，显示占位）", have, len(g["videos"])))
        if have < len(g["videos"]) or not group_cover:
            print("    把图放进 assets/images/%s/%s/ ，两种用法：" % (g["dir"], VIDEO_COVER_DIR))
            print("      封面.jpg          → 「%s」这张卡片的封面" % g["name"])
            print("      创鹏视频.jpg      → 创鹏视频.mp4 播放器上的封面（文件名要与视频一致）")

    print("\n[3/4] 清理上一次生成的页面")
    removed = _clean_pages()
    if removed:
        print("  清理 %d 个旧页面: %s" % (len(removed), ", ".join(removed)))
    else:
        print("  无需清理")

    print("\n[4/4] 生成页面")
    build_index(data)
    build_works(data)
    for g in data["groups"]:
        build_group(g, data)
        for c in g["children"]:
            build_sub(g, c, data)
    for a in data["all_albums"]:
        build_album(a, data)

    print("\n完成")
    print("  首页:     index.html")
    print("  全部作品: works.html")
    print("  顶层分类: %d 个" % len(data["groups"]))
    print("  二级分类: %d 个" % data["total_children"])
    print("  相册页:   %d 个" % data["total_albums"])
    print("  站点目录: %s" % ROOT)


def serve(port=8000, open_browser=True):
    """--serve：生成后用内置 HTTP 服务预览（等价于 python -m http.server）。"""
    import http.server
    import socketserver
    import threading
    import webbrowser

    main()
    url = "http://127.0.0.1:%d/index.html" % port
    print("\n本地预览: %s" % url)
    print("按 Ctrl+C 停止\n")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=ROOT, **kw)

        def log_message(self, fmt, *a):
            pass

    try:
        with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止预览服务。")
    except OSError as e:
        print("! 无法监听端口 %d：%s" % (port, e))
        print("  可以换一个端口：python build.py --serve --port 8080")
        print("  或者直接双击 index.html 打开。")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(
            """用法：
  python build.py                扫描目录并生成全部页面
  python build.py --list         只列出发现的作品，不生成页面
  python build.py --watch        监听 assets/images，有变化就自动重新生成（Ctrl+C 退出）
  python build.py --serve        生成后启动本地预览（默认 8000 端口，可加 --port 8080）
  python build.py --set-password 123456    修改访问密码（6 位数字）并重新生成
  python build.py --pdf "易与日常/汉服/汉服精修"   导出一本 PDF 作品集（发客户用）
  python build.py --pdf 易与日常/汉服             整个二级分类，逐本导出

目录约定（按现在的照片库组织，两级分类）：
  assets/images/易与爱情/<婚礼|订婚|领证|求婚>/<作品文件夹>/照片
  assets/images/易与日常/<毕业照|亲子|汉服|街拍|景色|旅拍|小宝宝|新中式|生日宴>/<作品文件夹>/照片
  assets/images/易与胶片/<作品文件夹>/照片
  assets/images/易与活动/<作品文件夹>/照片
  assets/images/易与视频/xxx.mp4

作品文件夹名可以是「2026-10-3-上海崇明」「2026-9-12」这种日期（可带地点），
也可以是「汉服精修」「灵溪」这样的名称；带日期的按日期倒序排在最前面。

日常最常用：把照片放进上面的作品文件夹，然后运行 python build.py

顶层分类：%s

访问密码：需要 6 位数字，密码哈希保存在 assets/js/gate-config.js。
         想把整站密码关掉，把 build.py 里的 GATE_ENABLED 改成 False 后重新生成。"""
            % "、".join("%s（%s）" % (c["name"], c.get("dir") or c["name"]) for c in CATEGORIES)
        )
    elif args and args[0] == "--set-password":
        import set_password

        if len(args) < 2:
            print("用法: python build.py --set-password 123456")
            sys.exit(1)
        set_password.write_config(args[1])
        print("密码已更新，正在重新生成…\n")
        main()
    elif args and args[0] == "--list":
        print_listing()
    elif args and args[0] == "--watch":
        watch()
    elif args and args[0] == "--serve":
        p = 8000
        if "--port" in args:
            try:
                p = int(args[args.index("--port") + 1])
            except (IndexError, ValueError):
                pass
        serve(port=p)
    elif args and args[0] == "--pdf":
        if len(args) < 2:
            print('用法: python build.py --pdf "易与日常/汉服/汉服精修"')
            print('      python build.py --pdf 汉服精修        （名字片段也行）')
            print('      python build.py --pdf 易与日常/汉服   （整个二级分类，逐本导出）')
            sys.exit(1)
        n = export_pdf(args[1])
        if n:
            print("\n完成：%d 个 PDF 已放到 %s\\" % (n, PDF_DIR_NAME))
            sys.exit(0)
        sys.exit(1)
    else:
        main()
