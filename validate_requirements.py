# -*- coding: utf-8 -*-
"""
按原始需求逐条验收：
  1. 7 个作品详情页存在
  2. 详情页 = 800px 单列图片流
  3. 深色吸顶导航（每页都有 nav，CSS 里有 sticky + 深色）
  4. 图片灯箱（每页都引入脚本，JS 里实现灯箱）
  5. 移动端侧边菜单（每页都有 drawer + 汉堡按钮）
  6. 页脚（每页都有）
  7. 工作室信息三要素出现在站内
  8. 图片全部指向本地 assets（不外链）
  9. 无框架依赖（无 CDN / 无 node_modules / 无构建产物）
"""
import os
import re
import sys

from lxml import html as LH

ROOT = os.path.dirname(os.path.abspath(__file__))
CATS = ["wedding", "engagement", "registration", "hanfu", "street", "birthday", "events"]

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


# ---------- 1. 详情页 ----------
missing = [c for c in CATS if not os.path.exists(os.path.join(ROOT, c + ".html"))]
check("7 个作品详情页齐备", not missing, "缺失: %s" % missing if missing else "wedding/engagement/registration/hanfu/street/birthday/events")

pages = ["index.html", "works.html"] + [c + ".html" for c in CATS]
docs = {}
for p in pages:
    docs[p] = LH.fromstring(open(os.path.join(ROOT, p), "rb").read())

# ---------- 2. 800px 单列图片流 ----------
css = open(os.path.join(ROOT, "assets", "css", "style.css"), encoding="utf-8").read()
has_800 = "--stream-w: 800px" in css
check("图片流宽度为 800px", has_800)

detail_ok = []
for c in CATS:
    doc = docs[c + ".html"]
    stream = doc.xpath('//div[contains(@class,"stream")]')
    items = doc.xpath('//div[contains(@class,"stream-item")]')
    detail_ok.append(bool(stream) and bool(items))
check("详情页含 .stream 与 .stream-item 结构", all(detail_ok),
      "各页图片数: %s" % ", ".join(
          "%s=%d" % (c, len(docs[c + ".html"].xpath('//div[contains(@class,"stream-item")]')))
          for c in CATS))

# ---------- 3. 深色吸顶导航 ----------
nav_all = all(docs[p].xpath('//nav[contains(@class,"site-nav")]') for p in pages)
check("每页均有顶部导航", nav_all)
check("导航为 sticky 吸顶", "position: sticky" in css)
check("导航为深色底", "--nav-bg: #212121" in css)

# ---------- 4. 灯箱 ----------
script_all = all("assets/js/main.js" in open(os.path.join(ROOT, p), encoding="utf-8").read() for p in pages)
check("每页均引入交互脚本", script_all)
js = open(os.path.join(ROOT, "assets", "js", "main.js"), encoding="utf-8").read()
check("JS 实现灯箱", "initLightbox" in js and "lightbox" in js)
check("灯箱支持键盘与滑动", "ArrowLeft" in js and "touchstart" in js)
lb_imgs = sum(len(docs[c + ".html"].xpath('//img[@data-lightbox]')) for c in CATS)
check("详情页图片挂了灯箱标记", lb_imgs >= len(CATS), "共 %d 张" % lb_imgs)

# ---------- 5. 移动端侧边菜单 ----------
drawer_all = all(docs[p].xpath('//aside[contains(@class,"nav-drawer")]') for p in pages)
toggle_all = all(docs[p].xpath('//button[contains(@class,"nav-toggle")]') for p in pages)
check("每页均有侧边抽屉", drawer_all)
check("每页均有汉堡按钮", toggle_all)
check("JS 实现抽屉开关", "initMenu" in js and "menu-open" in js)

# ---------- 6. 页脚 ----------
footer_all = all(docs[p].xpath('//footer[contains(@class,"site-footer")]') for p in pages)
check("每页均有页脚", footer_all)

# ---------- 7. 品牌信息 ----------
raw_all = "".join(open(os.path.join(ROOT, p), encoding="utf-8").read() for p in pages)
check("工作室名「紫易摄影工作室」出现", raw_all.count("紫易摄影工作室") > 0,
      "%d 处" % raw_all.count("紫易摄影工作室"))
check("微信 15771680811 出现", "15771680811" in raw_all,
      "%d 处" % raw_all.count("15771680811"))
check("标语「一个人就是一个团队！」出现", "一个人就是一个团队！" in raw_all,
      "%d 处" % raw_all.count("一个人就是一个团队！"))

# ---------- 8. 图片本地化 ----------
ext = []
for p in pages:
    for img in docs[p].iter("img"):
        src = img.get("src") or ""
        if src.startswith(("http://", "https://")):
            ext.append((p, src))
check("无外链图片（全部本地）", not ext, "外链: %s" % ext if ext else "共 %d 个引用" % sum(len(docs[p].xpath('//img')) for p in pages))

# ---------- 9. 无框架依赖 ----------
head_all = "".join(open(os.path.join(ROOT, p), encoding="utf-8").read().split("</head>")[0] for p in pages)
cdn = re.findall(r'(?:src|href)="(https?://[^"]+)"', head_all)
check("无 CDN 依赖", not cdn, "发现: %s" % cdn if cdn else "无")
check("无 node_modules / 构建配置", not any(
    os.path.exists(os.path.join(ROOT, f))
    for f in ("package.json", "node_modules", "vite.config.js", "webpack.config.js")
))

# ---------- 输出 ----------
print("=" * 74)
print("原始需求逐条验收")
print("=" * 74)
width = max(len(n) for n, _, _ in results)
for name, ok, detail in results:
    print("  %s  %-*s  %s" % ("PASS" if ok else "FAIL", width, name, detail))
print("-" * 74)
failed = [n for n, ok, _ in results if not ok]
print("通过 %d/%d 项" % (len(results) - len(failed), len(results)))
print("结论:", "全部满足 ✓" if not failed else "未满足: %s" % failed)
sys.exit(1 if failed else 0)
