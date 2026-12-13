# -*- coding: utf-8 -*-
"""
站点完整性校验：
  1. 所有 <a href> 指向的本地文件/锚点是否存在
  2. 所有 <img src> 指向的文件是否存在
  3. 每个 HTML 是否结构完整（doctype / html / body / script 引入）
  4. CSS 里引用的资源是否存在
"""
import os
import re
import sys

from lxml import html as LH

ROOT = os.path.dirname(os.path.abspath(__file__))

# 收集所有 html
pages = sorted(
    f for f in os.listdir(ROOT) if f.endswith(".html")
)

# 各页面内的锚点集合
page_anchors = {}
docs = {}
for p in pages:
    path = os.path.join(ROOT, p)
    raw = open(path, "rb").read()
    # 必须显式按 UTF-8 解析：照片库的目录名是中文，
    # 交给 lxml 猜编码会当成 Latin-1，中文路径就全部对不上了。
    doc = LH.fromstring(raw.decode("utf-8"))
    docs[p] = (doc, raw)
    ids = set()
    for el in doc.iter():
        if isinstance(el.tag, str) and el.get("id"):
            ids.add(el.get("id"))
        if isinstance(el.tag, str) and el.tag == "a" and el.get("name"):
            ids.add(el.get("name"))
    page_anchors[p] = ids


def exists(rel):
    """把 URL 相对路径解析为磁盘路径"""
    rel = rel.split("?")[0].split("#")[0]
    if not rel:
        return True
    return os.path.exists(os.path.join(ROOT, rel.replace("/", os.sep)))


errors = []
warnings = []

print("=" * 70)
print("站点完整性校验")
print("=" * 70)
print("发现页面 %d 个: %s" % (len(pages), ", ".join(pages)))
print()

# ---------- 1. 链接 ----------
print("[1] 检查 <a href>")
total_links = 0
for p in pages:
    doc, _ = docs[p]
    for a in doc.iter("a"):
        href = a.get("href")
        if href is None:
            continue
        total_links += 1
        href = href.strip()
        if href.startswith(("http://", "https://", "mailto:", "tel:", "weixin:")):
            continue
        if href == "#":
            errors.append(
                '%s: 存在 href="#" 空链接（点击会跳回页首并污染历史记录）' % p
            )
            continue
        if href.startswith("#"):
            if href[1:] not in page_anchors[p]:
                errors.append("%s: 锚点 #%s 在本页不存在" % (p, href[1:]))
            continue
        # 形如 works.html?cat=xxx 或 index.html#about
        target = href.split("#")[0].split("?")[0]
        if target and not exists(target):
            errors.append("%s: 链接目标不存在 -> %s" % (p, href))
            continue
        # 跨页锚点
        if "#" in href:
            frag = href.split("#", 1)[1]
            base = href.split("#")[0] or p
            if frag and base in page_anchors and frag not in page_anchors[base]:
                errors.append("%s: 跨页锚点 %s#%s 不存在" % (p, base, frag))
print("    共 %d 个站内链接" % total_links)

# ---------- 2. 图片 ----------
print("[2] 检查 <img src>")
total_imgs = 0
for p in pages:
    doc, _ = docs[p]
    for img in doc.iter("img"):
        src = img.get("src")
        if not src:
            errors.append("%s: <img> 缺少 src" % p)
            continue
        total_imgs += 1
        if src.startswith(("http://", "https://", "data:")):
            continue
        if not exists(src):
            errors.append("%s: 图片不存在 -> %s" % (p, src))
        if not img.get("alt"):
            warnings.append("%s: <img src=%s> 缺少 alt" % (p, src))
print("    共 %d 个图片引用" % total_imgs)

# ---------- 3. 结构 ----------
print("[3] 检查页面结构")
for p in pages:
    doc, raw = docs[p]
    text = raw.decode("utf-8", "replace")
    checks = [
        ("<!DOCTYPE html>", "<!DOCTYPE html>" in text),
        ("lang=zh-CN", 'lang="zh-CN"' in text),
        ("charset", 'charset="UTF-8"' in text),
        ("viewport", 'name="viewport"' in text),
        ("<title>", "<title>" in text),
        ("样式表", 'assets/css/style.css' in text),
        ("脚本", 'assets/js/main.js' in text),
        ("页脚", 'class="site-footer"' in text),
        ("导航", 'class="site-nav"' in text),
        ("返回顶部", 'class="to-top"' in text),
    ]
    bad = [name for name, ok in checks if not ok]
    if bad:
        errors.append("%s: 缺少 %s" % (p, ", ".join(bad)))

# ---------- 4. CSS 资源 ----------
print("[4] 检查 CSS 内引用")
css_path = os.path.join(ROOT, "assets", "css", "style.css")
css = open(css_path, encoding="utf-8").read()
for m in re.finditer(r"url\((['\"]?)([^)'\"]+)\1\)", css):
    u = m.group(2)
    if u.startswith(("http://", "https://", "data:")):
        continue
    if not exists(u):
        errors.append("style.css: 引用的资源不存在 -> %s" % u)
print("    CSS 体积 %.1f KB" % (len(css.encode()) / 1024))

# ---------- 5. 详情页锚点一致性 ----------
print("[5] 检查导航高亮一致性")
for p in pages:
    doc, _ = docs[p]
    active = [a.get("href") for a in doc.iter("a") if "is-active" in (a.get("class") or "")]
    nav_active = [h for h in active if h and h.endswith(".html")]
    print("    %-20s 高亮项: %s" % (p, ", ".join(nav_active) if nav_active else "(无)"))

print()
print("-" * 70)
if errors:
    print("发现 %d 个错误:" % len(errors))
    for e in errors:
        print("  ✗", e)
else:
    print("✓ 未发现错误")

if warnings:
    print()
    print("发现 %d 个提示:" % len(warnings))
    for w in warnings:
        print("  ·", w)

print()
print("结论:", "全部通过 ✓" if not errors else "需要修复 ✗")
sys.exit(1 if errors else 0)
