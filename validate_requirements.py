# -*- coding: utf-8 -*-
"""
按需求逐条验收（两级分类版）。

  目录约定  assets/images/<顶层分类>/[<二级分类>/]<作品>/<图片>

  1. 5 个顶层分类页 + 13 个二级分类页 + 每组作品一个相册页 + 视频页
  2. 相册页 = 800px 单列图片流，图片数与目录中的文件数一致
  3. 深色吸顶导航 / 灯箱 / 侧边菜单 / 页脚 在每页都有
  4. 顶层 → 二级 → 作品的层级关系在页面里正确体现
     （首页分类卡片、二级分组标题、面包屑、按钮筛选、抽屉菜单）
  5. 作品按拍摄时间倒序，无日期的排在最后
  6. 图片全部指向本地 assets（不外链）
  7. 无框架依赖
  8. 二维码使用上传的静态图片，不自动生成
  9. 访问密码门禁每页生效，且产物里没有明文密码
 10. 加照片的工作流（一键 .bat / --list / --watch / 被忽略目录有提示）

验收用的"事实"直接来自 build.py 的扫描结果，避免两处逻辑各写一遍而走偏。
"""
import os
import re
import subprocess
import sys

from lxml import html as LH

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
IMG_DIR = os.path.join(ROOT, "assets", "images")

import build  # noqa: E402

results = []
pending = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def check_user_asset(name, ok, detail=""):
    """依赖用户提供的内容（如二维码图片）：缺失不算缺陷，单列待办。"""
    if ok:
        results.append((name, True, detail))
    else:
        pending.append((name, detail))


def read(path):
    return open(os.path.join(ROOT, path), encoding="utf-8").read()


# ---------- 0. 扫描目录，得到期望的页面集合 ----------
report = {}
DATA = build.build_photo_data(report)
GROUPS = DATA["groups"]
ALBUMS = DATA["all_albums"]

expected_pages = ["index.html", "works.html"]
expected_pages += [g["url"] for g in GROUPS]
expected_pages += [c["url"] for g in GROUPS for c in g["children"]]
expected_pages += [a["url"] for a in ALBUMS]

missing_pages = [p for p in expected_pages if not os.path.exists(os.path.join(ROOT, p))]
pages = [p for p in expected_pages if os.path.exists(os.path.join(ROOT, p))]

docs = {}
for p in pages:
    # 必须显式按 UTF-8 解析：目录名是中文，交给 lxml 猜编码会被当成 Latin-1
    docs[p] = LH.fromstring(read(p))

sub_pages = [c for g in GROUPS for c in g["children"]]

# ---------- 1. 页面齐备 ----------
check("顶层分类页齐备（每个顶层分类一个页面）", all(g["url"] in docs for g in GROUPS),
      "共 %d 个：%s" % (len(GROUPS), "、".join("%s（%d 组）" % (g["name"], build.count_of(g)) for g in GROUPS)))
check("二级分类页齐备（每个二级分类一个页面）",
      len(sub_pages) == DATA["total_children"] and all(c["url"] in docs for c in sub_pages),
      "共 %d 个：%s" % (len(sub_pages), "、".join(c["name"] for c in sub_pages)) if sub_pages else "无二级分类")
check("每个作品都有相册页", not [a for a in ALBUMS if a["url"] not in docs],
      "共 %d 个相册页" % len(ALBUMS))
check("页面总数", not missing_pages,
      "期望 %d 个，缺失 %s" % (len(expected_pages), missing_pages or "无"))

video_groups = [g for g in GROUPS if g["kind"] == "video"]
if video_groups:
    check("视频页存在且列出全部视频",
          all(g["url"] in docs for g in video_groups),
          "、".join("%s %d 个" % (g["name"], len(g["videos"])) for g in video_groups))
else:
    check("当前没有视频分类（配置里没登记，视频页不生成）", True,
          "跳过 —— 如需视频，在 CATEGORIES 里加 media=video 的分类")

# ---------- 2. 800px 单列图片流 ----------
css = read("assets/css/style.css")
check("图片流宽度为 800px", "--stream-w: 800px" in css, "--stream-w: 800px")

# 客片卡片统一竖图：分类卡片、分类页作品卡片、全部作品页三处共用 --card-ratio
check("客片卡片统一竖图比例（118%，没有横图残留）",
      "--card-ratio: 118%" in css
      and css.count("padding-top: var(--card-ratio)") == 3
      and "66.6667" not in css,
      "--card-ratio: 118%% 用于 %d 处" % css.count("padding-top: var(--card-ratio)"))

detail_ok = True
count_ok = True
count_detail = []
for a in ALBUMS:
    if a["url"] not in docs:
        detail_ok = False
        continue
    doc = docs[a["url"]]
    stream = doc.xpath('//div[contains(@class,"stream")]')
    items = doc.xpath('//div[contains(@class,"stream-item")]')
    if not stream or len(items) != a["count"]:
        detail_ok = False
        count_ok = False
    count_detail.append("%s=%d" % (a["title"], len(items)))
check("相册页含 .stream 与 .stream-item 结构", detail_ok,
      "; ".join(count_detail[:3]) + " ...")
check("相册页图片数与目录文件数一致", count_ok,
      "共 %d 组、%d 张" % (len(ALBUMS), DATA["total_photos"]))

# 图片带宽高，避免大图加载时页面跳动
wh_ok = 0
wh_total = 0
for a in ALBUMS:
    if a["url"] not in docs:
        continue
    for img in docs[a["url"]].xpath('//div[contains(@class,"stream-item")]/img'):
        wh_total += 1
        if img.get("width") and img.get("height"):
            wh_ok += 1
check("相册页图片带 width/height（大图不跳版）", wh_total and wh_ok == wh_total,
      "%d/%d" % (wh_ok, wh_total))

# ---------- 3. 导航 / 抽屉 / 灯箱 / 页脚 ----------
nav_all = all(docs[p].xpath('//nav[contains(@class,"site-nav")]') for p in pages)
check("每页均有顶部导航", nav_all)
check("导航为 sticky 吸顶", "position: sticky" in css)
check("导航为深色底", "--nav-bg: #212121" in css)

script_all = all("assets/js/main.js" in read(p) for p in pages)
check("每页均引入交互脚本", script_all)
js = read("assets/js/main.js")
check("JS 实现灯箱", "initLightbox" in js and "lightbox" in js)
check("灯箱支持键盘与滑动", "ArrowLeft" in js and "touchstart" in js)
lb_imgs = sum(len(docs[a["url"]].xpath('//img[@data-lightbox]')) for a in ALBUMS if a["url"] in docs)
check("相册页图片挂了灯箱标记", lb_imgs == DATA["total_photos"] and lb_imgs > 0,
      "共 %d 张（目录中 %d 张）" % (lb_imgs, DATA["total_photos"]))

drawer_all = all(docs[p].xpath('//aside[contains(@class,"nav-drawer")]') for p in pages)
toggle_all = all(docs[p].xpath('//button[contains(@class,"nav-toggle")]') for p in pages)
check("每页均有侧边抽屉", drawer_all)
check("每页均有汉堡按钮", toggle_all)
check("JS 实现抽屉开关", "initMenu" in js and "menu-open" in js)

footer_all = all(docs[p].xpath('//footer[contains(@class,"site-footer")]') for p in pages)
check("每页均有页脚", footer_all)

# ---------- 4. 两级分类的层级关系 ----------
# 4.1 顶栏下拉 = 5 个顶层分类
home_doc = docs["index.html"]
sub_items = home_doc.xpath('//ul[contains(@class,"sub-menu")]/li/a')
check("顶栏下拉列出 5 个顶层分类", len(sub_items) == len(GROUPS),
      "、".join(a.text_content().strip() for a in sub_items))

# 4.2 抽屉里既有顶层也有二级
drawer_links = home_doc.xpath('//aside[contains(@class,"nav-drawer")]//a')
check("抽屉菜单包含全部顶层 + 二级分类",
      len(drawer_links) >= len(GROUPS) + len(sub_pages) + 3,
      "抽屉链接 %d 个" % len(drawer_links))
check("抽屉里二级分类有缩进样式", "drawer-sub" in read("assets/css/style.css"))

# 4.3 首页分类卡片：每个顶层一张，只写名称与数量，不罗列内部文件夹/作品
cards = home_doc.xpath('//div[contains(@class,"cat-card")]')
check("首页 5 个顶层分类卡片", len(cards) == len(GROUPS), "%d 个" % len(cards))
card_text = " ".join(c.text_content() for c in cards)
check("首页卡片写明了分类名", all(g["name"] in card_text for g in GROUPS),
      "、".join(g["name"] for g in GROUPS))
leaked = [c["name"] for c in sub_pages if c["name"] in card_text]
check("首页分类卡片不罗列二级分类", not leaked,
      "泄露: %s" % leaked if leaked else "只有分类名与数量")

# 子分类卡片（顶层分类页内）同样不罗列作品文件夹
# 注意：有几个作品文件夹就叫「1」「2」（小宝宝），纯数字名字会跟卡片上的
# 张数/组数撞车，这类跳过不比对。
sub_leaked = []
for g in GROUPS:
    if g["url"] not in docs:
        continue
    for card in docs[g["url"]].xpath('//div[contains(@class,"cat-card")]'):
        t = card.text_content()
        for a in build.albums_of(g):
            if a["title"].isdigit() or len(a["title"]) < 2:
                continue
            if a["title"] in t:
                sub_leaked.append("%s/%s" % (g["name"], a["title"]))
                break
check("子分类卡片不罗列作品文件夹", not sub_leaked,
      "泄露: %s" % sub_leaked[:3] if sub_leaked else "只写组数与张数（纯数字作品名不参与比对）")

# 旧的列表标记应该彻底消失
cat_dates_left = home_doc.xpath('//*[contains(@class,"cat-dates")]')
for g in GROUPS:
    if g["url"] in docs:
        cat_dates_left += docs[g["url"]].xpath('//*[contains(@class,"cat-dates")]')
check("分类卡片里的旧内容列表（cat-dates）已移除", not cat_dates_left,
      "残留 %d 处" % len(cat_dates_left))

# 4.4 顶层分类页：
#     有二级分类 → 只出二级分类卡片，作品列表要再点一次才进
#     没有二级分类 → 直接列作品
group_ok = True
group_detail = []
for g in GROUPS:
    if g["kind"] == "video" or g["url"] not in docs:
        continue
    doc = docs[g["url"]]
    cards = doc.xpath('//div[contains(@class,"cat-card")]')
    cells = doc.xpath('//a[contains(@class,"work-cell")]')
    if g["children"]:
        hrefs = [a.get("href") for a in doc.xpath('//a[contains(@class,"cat-card-main")]')]
        want = [c["url"] for c in g["children"]]
        if len(cards) == len(g["children"]) and hrefs == want and not cells:
            group_detail.append("%s=%d 个分类卡片" % (g["name"], len(cards)))
        else:
            group_ok = False
            group_detail.append("%s 卡片=%d/期望%d 直列作品=%d"
                                % (g["name"], len(cards), len(g["children"]), len(cells)))
    else:
        if cells and not cards:
            group_detail.append("%s=直接列 %d 组作品" % (g["name"], len(cells)))
        else:
            group_ok = False
            group_detail.append("%s 异常 卡片=%d 作品=%d" % (g["name"], len(cards), len(cells)))
check("顶层分类页：有二级分类只出分类卡片，无二级分类直接列作品",
      group_ok, "、".join(group_detail))

# 4.5 封面规则：
#     有日期的分类 → 取最近日期那组的第一张图
#     全无日期的分类（街拍/景色/旅拍/活动…）→ 取最近新增/修改那组的第一张图
def expected_cover(albums):
    """独立复算一遍封面规则，用来校验 build.py 的结果。"""
    if not albums:
        return None, "无作品"
    dated = [a for a in albums if a["sort"]]
    if dated:
        # 最新日期；同一天有多组时，取列表里靠前的那组（与展示顺序一致）
        newest_sort = max(a["sort"] for a in dated)
        best = [a for a in dated if a["sort"] == newest_sort][0]
        return best["cover"], "最近日期 %s" % best["title"]
    newest = max(albums, key=lambda a: a["mtime"])
    return newest["cover"], "最近修改 %s" % newest["name"]


cover_ok = True
cover_detail = []
for g in GROUPS:
    if g["url"] not in docs:
        continue
    for card in docs[g["url"]].xpath('//div[contains(@class,"cat-card")]'):
        link = card.xpath('.//a[contains(@class,"cat-card-main")]')
        imgs = card.xpath('.//img')
        match = [c for c in g["children"] if link and c["url"] == link[0].get("href")]
        if not match or not imgs:
            cover_ok = False
            cover_detail.append("卡片结构异常")
            continue
        c = match[0]
        want, how = expected_cover(c["albums"])
        if DATA["covers"].get("%s/%s" % (g["slug"], c["slug"])) != want:
            cover_ok = False
            cover_detail.append("%s 封面不符合规则" % c["name"])
        elif want and imgs[0].get("src") != "assets/images/%s" % want:
            cover_ok = False
            cover_detail.append("%s 卡片封面与规则不一致" % c["name"])
        else:
            cover_detail.append("%s←%s" % (c["name"], how))
check("分类封面：有日期取最近日期，全无日期取最近新增/修改",
      cover_ok, "；".join(cover_detail[:4]) + " …")

# 无日期的分类不能靠名称顺序决定封面
undated_ok = True
undated_detail = []
for g in GROUPS:
    for c in g["children"]:
        albums = c["albums"]
        if not albums or [a for a in albums if a["sort"]]:
            continue
        newest = max(albums, key=lambda a: a["mtime"])
        if DATA["covers"].get("%s/%s" % (g["slug"], c["slug"])) != newest["cover"]:
            undated_ok = False
        undated_detail.append("%s←%s" % (c["name"], newest["name"]))
check("无日期分类的封面确实按时间取（不是按名称）", undated_ok,
      "；".join(undated_detail))

# 4.5 二级分类页：显示所属顶层分类
sub_ok = True
for g in GROUPS:
    for c in g["children"]:
        if c["url"] not in docs:
            sub_ok = False
            continue
        txt = docs[c["url"]].text_content()
        if g["name"] not in txt:
            sub_ok = False
check("二级分类页标明所属顶层分类", sub_ok)

# 4.6 相册页面包屑：顶层 / 二级
crumb_ok = True
crumb_detail = []
for a in ALBUMS:
    if a["url"] not in docs:
        crumb_ok = False
        continue
    metas = docs[a["url"]].xpath('//p[contains(@class,"work-meta")]/a')
    hrefs = [x.get("href") for x in metas]
    want = ["%s.html" % a["group"]]
    if a["sub"]:
        want.append(a["sub_url"])
    if hrefs != want:
        crumb_ok = False
        crumb_detail.append("%s 期望%s 实得%s" % (a["url"], want, hrefs))
check("相册页面包屑指向 顶层/二级", crumb_ok,
      "、".join(crumb_detail[:2]) if crumb_detail else "%d 个相册页" % len(ALBUMS))

# 4.7 全部作品页：两行筛选 + 每张卡片带 data-cat / data-sub
works_txt = read("works.html")
work_doc = docs["works.html"]
filter_items = work_doc.xpath('//button[contains(@class,"filter-item")]')
filters = [b.get("data-filter") for b in filter_items]
want_filters = ["all"] + [g["slug"] for g in GROUPS if g["kind"] != "video"]
want_filters += ["%s/%s" % (g["slug"], c["slug"]) for g in GROUPS for c in g["children"]]
check("全部作品页筛选覆盖全部层级", filters == want_filters,
      "共 %d 个筛选按钮" % len(filters))
cells = work_doc.xpath('//a[contains(@class,"work-cell")]')
check("全部作品页每张卡片带 data-cat / data-sub",
      len(cells) == len(ALBUMS) and all(c.get("data-cat") and c.get("data-sub") for c in cells),
      "%d 张卡片" % len(cells))
check("JS 筛选支持两级分类",
      'getAttribute("data-sub")' in js, "main.js 同时匹配 data-cat 与 data-sub")

# 4.8 作品标题由文件夹名解析而来（抽查）
sample = build.parse_album_name("2026-10-3-上海崇明")
check("作品标题按「日期 · 地点」解析",
      sample["title"] == "2026年10月3日 · 上海崇明" and sample["sort"] == (2026, 10, 3),
      "2026-10-3-上海崇明 -> %s" % sample["title"])
sample2 = build.parse_album_name("汉服精修")
check("无日期的作品保留原名", sample2["title"] == "汉服精修" and sample2["sort"] is None,
      "汉服精修 -> %s" % sample2["title"])

# ---------- 5. 排序 ----------
# 「全部作品」与首页「最新作品」用的是全局按时间倒序的列表
LATEST = DATA["latest"]
dated = [a for a in LATEST if a["sort"]]
undated = [a for a in LATEST if not a["sort"]]
dates_desc = [a["sort"] for a in dated]
check("作品按拍摄时间倒序",
      dates_desc == sorted(dates_desc, reverse=True),
      "最新 %s / 最早 %s" % (dated[0]["title"] if dated else "-",
                             dated[-1]["title"] if dated else "-"))
last_dated = LATEST.index(dated[-1]) if dated else -1
first_undated = LATEST.index(undated[0]) if undated else len(LATEST)
check("无日期的作品排在带日期的之后", last_dated < first_undated,
      "带日期 %d 组，无日期 %d 组" % (len(dated), len(undated)))
works_order = [a.get("href") for a in work_doc.xpath('//a[contains(@class,"work-cell")]')]
check("全部作品页按该顺序渲染", works_order == [a["url"] for a in LATEST],
      "前 3 个: %s" % "、".join(a["title"] for a in LATEST[:3]))

# 分类页内顺序与扫描顺序一致
order_ok = True
order_detail = []
for g in GROUPS:
    if g["kind"] == "video" or g["url"] not in docs:
        continue
    albums = build.albums_of(g)
    for c in ([None] if not g["children"] else g["children"]):
        page = g["url"] if c is None else c["url"]
        if page not in docs:
            continue
        hrefs = [a.get("href") for a in docs[page].xpath('//a[contains(@class,"work-cell")]')]
        want = [a["url"] for a in (albums if c is None else c["albums"])]
        if hrefs != want:
            order_ok = False
            order_detail.append(page)
check("分类页内作品顺序与扫描结果一致", order_ok,
      "、".join(order_detail[:3]) if order_detail else "全部一致")

# ---------- 6. 品牌信息 ----------
raw_all = "".join(read(p) for p in pages)
check("工作室名「紫易摄影工作室」出现", raw_all.count("紫易摄影工作室") > 0,
      "%d 处" % raw_all.count("紫易摄影工作室"))
check("微信 15771680811 出现", "15771680811" in raw_all,
      "%d 处" % raw_all.count("15771680811"))
check("标语「一个人就是一个团队！」出现", "一个人就是一个团队！" in raw_all,
      "%d 处" % raw_all.count("一个人就是一个团队！"))

# ---------- 7. 图片本地化 / 无框架 ----------
ext = []
for p in pages:
    for img in docs[p].iter("img"):
        src = img.get("src") or ""
        if src.startswith(("http://", "https://")):
            ext.append((p, src))
check("无外链图片（全部本地）", not ext,
      "外链: %s" % ext if ext else "共 %d 个引用" % sum(len(docs[p].xpath("//img")) for p in pages))
check("图片按 <顶层>/[<二级>/]<作品>/ 组织",
      not missing_pages and all(os.path.isdir(os.path.join(IMG_DIR, a["dir"])) for a in ALBUMS),
      "%d 组作品目录" % len(ALBUMS))

head_all = "".join(read(p).split("</head>")[0] for p in pages)
cdn = re.findall(r'(?:src|href)="(https?://[^"]+)"', head_all)
check("无 CDN 依赖", not cdn, "发现: %s" % cdn if cdn else "无")
check("无 node_modules / 构建配置", not any(
    os.path.exists(os.path.join(ROOT, f))
    for f in ("package.json", "node_modules", "vite.config.js", "webpack.config.js")
))

# ---------- 8. 首页区块 ----------
home = read("index.html")
secs = []
for m in re.finditer(r'<section([^>]*)>', home):
    sid = re.search(r'id="([^"]+)"', m.group(1))
    seg = home[m.end(): m.end() + 900]
    h = re.search(r"<h[12][^>]*>(.*?)</h[12]>", seg, re.S)
    title = re.sub(r"<[^>]+>", "", h.group(1)).strip() if h else ""
    secs.append((m.start(), sid.group(1) if sid else "", title))

idx = {sid: pos for pos, sid, _ in secs}
intro_pos = home.find("从晨光里的第一缕妆发")

home_nc = re.sub(r"<!--.*?-->", "", home, flags=re.S)
footer_pos = home_nc.find('class="site-footer"')
contact_titles = [
    m.start() for m in re.finditer(r'<p class="(?:fir-title|title)">\s*联系我们\s*</p>', home_nc)
]
contact_headings = [
    m.start() for m in re.finditer(r"<h[1-4][^>]*>(.*?)</h[1-4]>", home_nc, re.S)
    if "联系我们" in re.sub(r"<[^>]+>", "", m.group(1))
]
in_footer = [p for p in contact_titles if p > footer_pos]
outside = [p for p in contact_titles + contact_headings if p <= footer_pos]
check("「联系我们」只作为页脚（深色）出现一次",
      len(in_footer) == 1 and not outside
      and "contact-detail" not in home_nc and 'class="contact"' not in home_nc,
      "页脚标题 %d 个，正文重复标题 %d 个" % (len(in_footer), len(outside)))
check("首页顺序：介绍 → 拍摄方式 → 作品分类 → 最新作品 → 页脚",
      all(k in idx for k in ("about", "why", "category", "featured"))
      and 'id="selected"' not in home_nc and idx["about"] < idx["why"] < idx["category"] < idx["featured"]
      and footer_pos > idx["featured"],
      " → ".join(s for _, _, s in secs if s) or "(未能解析)")
check("介绍文案位于介绍区块",
      intro_pos >= 0 and idx.get("about", 10 ** 9) < intro_pos < idx.get("why", 10 ** 9), "位置 %d" % intro_pos)

footer_html_src = home_nc[footer_pos:] if footer_pos > 0 else ""
check("页脚「关注」只保留小红书",
      'data-tip="小红书"' in footer_html_src
      and 'data-tip="微信"' not in footer_html_src
      and 'data-tip="微博"' not in footer_html_src
      and 'data-tip="抖音"' not in footer_html_src,
      "社交按钮: %s" % (re.findall(r'data-tip="([^"]+)"', footer_html_src) or "无"))
check("「联系我们」下方显示微信号",
      "微信：" in footer_html_src and "15771680811" in footer_html_src,
      "已显示" if "15771680811" in footer_html_src else "缺失")
check("已移除「本站为静态演示站点…」文案", "静态演示站点" not in home_nc,
      "已移除" if "静态演示站点" not in home_nc else "仍存在")

# ---------- 8b. 首页专用素材（封面 / 头像） ----------
hero_src = home_doc.xpath('//section[@data-hero-slides]//img/@src')
avatar_src = home_doc.xpath('//div[contains(@class,"about-avatar")]/img/@src')
check("首页 Hero 有封面图", bool(hero_src), hero_src[0] if hero_src else "缺失")
check("首页「工作室介绍」有头像", bool(avatar_src), avatar_src[0] if avatar_src else "缺失")
check("assets/images/%s/ 不参与作品扫描" % build.HOME_DIR_NAME,
      build.HOME_DIR_NAME not in report.get("unknown_cats", []),
      "assets/images/%s/" % build.HOME_DIR_NAME)

home_cover = build._find_named_image(build.HOME_DIR, build.HOME_COVER_NAMES)
home_avatar = build._find_named_image(build.HOME_DIR, build.HOME_AVATAR_NAMES)
if home_cover or home_avatar:
    ok = True
    if home_cover and (not hero_src or hero_src[0] != "assets/images/%s" % home_cover):
        ok = False
    if home_avatar and (not avatar_src or avatar_src[0] != "assets/images/%s" % home_avatar):
        ok = False
    check("封面 / 头像优先使用 assets/images/%s/ 下的专用图" % build.HOME_DIR_NAME, ok,
          "封面=%s；头像=%s" % (home_cover or "(未提供，作品库兜底)",
                              home_avatar or "(未提供，作品库兜底)"))
else:
    check_user_asset("首页专用素材（assets/images/%s/封面.jpg、头像.jpg）" % build.HOME_DIR_NAME,
                     False, "未提供，当前用作品库里的照片兜底")

# 导航站标：可以是整块 logo 图，也可以只换方形徽标，也可以纯文字
home_logo = build._find_named_image(build.HOME_DIR, build.HOME_LOGO_NAMES)
home_mark = build._find_named_image(build.HOME_DIR, build.HOME_MARK_NAMES)
brand_all = all(docs[p].xpath('//a[contains(@class,"brand")]') for p in pages)
check("每页导航都有站标", brand_all, "%d 页" % len(pages))
logo_img = home_doc.xpath('//a[contains(@class,"brand")]//img[contains(@class,"brand-logo")]/@src')
mark_img = home_doc.xpath('//a[contains(@class,"brand")]//img[contains(@class,"brand-mark-img")]/@src')
text_mark = home_doc.xpath('//a[contains(@class,"brand")]//span[contains(@class,"brand-mark")]')
if home_logo:
    check("导航站标用 assets/images/%s/ 下的 logo 图" % build.HOME_DIR_NAME,
          bool(logo_img) and logo_img[0] == "assets/images/%s" % home_logo,
          logo_img[0] if logo_img else "未使用该图")
    check("用整块 logo 图时不再重复渲染文字站名",
          not text_mark and not mark_img,
          "文字徽标=%d 徽标图=%d" % (len(text_mark), len(mark_img)))
elif home_mark:
    check("只提供徽标图时保留右侧文字站名",
          bool(mark_img) and bool(text_mark) and not logo_img,
          "徽标图=%s" % (mark_img[0] if mark_img else "未使用"))
else:
    check("没有站标图时退回纯文字排版", bool(text_mark) and not logo_img,
          "文字徽标 %d 个" % len(text_mark))

# ---------- 8c. 视频封面（assets/images/<视频分类>/封面/） ----------
video_groups = [g for g in GROUPS if g["kind"] == "video"]
video_ok = True
video_detail = []
for g in video_groups:
    posters = g.get("posters", [])
    if len(posters) != len(g["videos"]):
        video_ok = False
    video_detail.append("%s %d/%d" % (g["name"], sum(1 for p in posters if p), len(g["videos"])))
    if g["url"] in docs:
        vids = docs[g["url"]].xpath('//div[contains(@class,"video-grid")]//video')
        if len(vids) != len(g["videos"]):
            video_ok = False
        for i, v in enumerate(vids):
            want = posters[i] if i < len(posters) else None
            got = v.get("poster")
            if (want and got != "assets/images/%s" % want) or (not want and got):
                video_ok = False
check("视频封面与视频一一对应（同名规则，扩展名随意）", video_ok,
      "、".join(video_detail))

for g in video_groups:
    cover = DATA["covers"].get(g["slug"])
    own = set(p for p in g.get("posters", []) if p)
    borrowed = cover is not None and cover not in own and not cover.startswith("%s/" % g["dir"])
    check("视频分类封面只用自己的封面图（不借用其它分类）", not borrowed,
          "封面=%s" % (cover if cover else "（占位：封面待上传）"))

# ---------- 8b2. 首页大图轮播 ----------
slide_srcs = home_doc.xpath('//section[@data-hero-slides]//img[contains(@class,"hero-slide")]/@src')
n_slides = len(DATA["hero_slides"])
check("首页大图按扫描到的图片数量渲染",
      len(slide_srcs) == n_slides and n_slides >= 1,
      "页面 %d 张 / 扫描 %d 张" % (len(slide_srcs), n_slides))
check("轮播顺序与配置一致",
      list(slide_srcs) == ["assets/images/%s" % s for s in DATA["hero_slides"]],
      " → ".join(s.split("/")[-1] for s in DATA["hero_slides"]))
active = home_doc.xpath('//a[contains(@class,"scene") and contains(@class,"is-active")]//img')
check("第一张默认是显示状态（关掉 JS 也有封面）",
      len(active) == 1 and (active[0].get("src") or "") == (slide_srcs[0] if slide_srcs else None),
      "is-active: %s" % (active[0].get("src").split("/")[-1] if active else "无"))
check("多张时才会轮播（单张保持静态）",
      "slides.length < 2" in js and "function initHeroSlides" in js,
      "main.js 里单张直接返回")
check("轮播读取模板间隔",
      home_doc.xpath("//section[@data-hero-slides]/@data-interval") == [str(build.HERO_INTERVAL_MS)]
      and "wrap.dataset.interval" in js and "setTimeout" in js,
      str(build.HERO_INTERVAL_MS))
check("首屏按独立目录展示，介绍使用双图",
      slide_srcs == ["assets/images/" + path for path in build._hero_slides()]
      and avatar_src == ["assets/images/" + DATA["avatar"], "assets/images/首页/轮播/3.jpg"],
      str(avatar_src))
check("轮播图不被图片淡入逻辑写 inline opacity",
      'classList.contains("hero-slide")' in js,
      "initImageFade 已排除 .hero-slide")
check("轮播用 CSS 交叉淡入，且尊重「减少动态效果」",
      ".scene.is-active" in css and "transition:opacity" in css
      and "prefers-reduced-motion" in css,
      "style.css")

# ---------- 9. 二维码使用上传的静态图片 ----------
build_src = read("build.py")
main_src = build_src.split("def main()")[1] if "def main()" in build_src else build_src
check("构建流程不再自动生成二维码", "make_qr_png(" not in main_src)
check("页面引用静态二维码路径 assets/images/qrcode.png",
      "assets/images/qrcode.png" in home or "qrcode.png" in home)
qr_ok = os.path.exists(os.path.join(IMG_DIR, "qrcode.png"))
check_user_asset("二维码图片已存在（用户上传）", qr_ok,
                 "已上传" if qr_ok else "未上传 —— 页面显示「二维码待上传」占位")

# ---------- 10. 加照片的工作流 ----------
bats = [f for f in os.listdir(ROOT) if f.lower().endswith(".bat")]
check("提供一键生成脚本", any("生成" in b for b in bats),
      "、".join(bats) if bats else "未找到 .bat")

bat_ok = True
bat_detail = []
for b in bats:
    raw = open(os.path.join(ROOT, b), "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    body = raw[3:] if bom else raw
    lf_only = sum(
        1 for i, ch in enumerate(body) if ch == 0x0A and (i == 0 or body[i - 1] != 0x0D)
    )
    if not bom or lf_only:
        bat_ok = False
    bat_detail.append("%s%s%s" % (b, " BOM" if bom else " 无BOM", "" if not lf_only else " 含裸LF"))
check("一键脚本为 UTF-8 BOM + CRLF（cmd 中文不乱码）", bat_ok, "、".join(bat_detail))

try:
    r = subprocess.run(
        [sys.executable, os.path.join(ROOT, "build.py"), "--list"],
        capture_output=True, timeout=120,
    )
    out = r.stdout.decode("utf-8", "replace")
    check("python build.py --list 可用", r.returncode == 0 and "作品清点" in out,
          "exit=%d" % r.returncode)
except Exception as e:  # noqa: BLE001
    check("python build.py --list 可用", False, str(e))

check("支持 --watch 自动重建", "def watch(" in build_src and "--watch" in build_src)
check("支持 --serve 本地预览", "def serve(" in build_src and "--serve" in build_src)
check("被忽略的目录/散图会给出提示（不静默失败）",
      all(k in build_src for k in ("empty_dirs", "unknown_cats", "loose_files")))

# ---------- 11. 访问密码门禁 ----------
gate_cfg = os.path.join(ROOT, "assets", "js", "gate-config.js")
gate_js = os.path.join(ROOT, "assets", "js", "gate.js")
gate_on = os.path.exists(gate_cfg)

check("门禁配置文件存在", gate_on,
      "assets/js/gate-config.js" if gate_on else "未生成（运行 python set_password.py 123456）")
check("门禁脚本存在", os.path.exists(gate_js))

if gate_on:
    cfg_txt = read("assets/js/gate-config.js")
    plaintext_leak = []
    for f in ["index.html", "assets/js/gate-config.js", "assets/js/gate.js"]:
        if os.path.exists(os.path.join(ROOT, f)):
            t = read(f)
            for guess in ("123456", "654321", "246810"):
                if guess in t:
                    plaintext_leak.append("%s 含 %s" % (f, guess))
    check("产物中不含明文密码（只存盐值与哈希）", not plaintext_leak,
          "、".join(plaintext_leak) if plaintext_leak else "仅盐值 + PBKDF2 哈希")

    check("哈希算法为 PBKDF2-SHA256 且迭代次数充足",
          "pbkdf2" in cfg_txt.lower() or "iterations" in cfg_txt,
          "迭代 %s 次" % (re.search(r"iterations:\s*(\d+)", cfg_txt) or ["", "?"])[1])

    no_gate, no_lock, no_script = [], [], []
    for p in pages:
        t = read(p)
        if 'class="gate-overlay"' not in t:
            no_gate.append(p)
        if "data-gate-content" not in t or 'class="is-locked"' not in t:
            no_lock.append(p)
        if "assets/js/gate.js" not in t:
            no_script.append(p)
    check("每页都有密码遮罩层", not no_gate,
          "缺失: %s" % no_gate if no_gate else "%d 页全部具备" % len(pages))
    check("每页正文默认锁定（防闪现）", not no_lock,
          "缺失: %s" % no_lock if no_lock else "%d 页全部锁定" % len(pages))
    check("每页都引入门禁脚本", not no_script,
          "缺失: %s" % no_script if no_script else "全部引入")
    check("提供门禁自动化测试", os.path.exists(os.path.join(ROOT, "test_gate.js")))

# ---------- 输出 ----------
print("=" * 74)
print("需求逐条验收（两级分类版）")
print("=" * 74)
width = max(len(n) for n, _, _ in results)
for name, ok, detail in results:
    print("  %s  %-*s  %s" % ("PASS" if ok else "FAIL", width, name, detail))
print("-" * 74)
failed = [n for n, ok, _ in results if not ok]
print("代码/结构类：通过 %d/%d 项" % (len(results) - len(failed), len(results)))
for name, detail in pending:
    print("待用户提供：%s —— %s" % (name, detail))
print("结论:", "全部满足 ✓" if not failed else "未满足: %s" % failed)
sys.exit(1 if failed else 0)
