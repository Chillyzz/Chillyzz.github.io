# -*- coding: utf-8 -*-
"""
HTML ↔ CSS 交叉校验：
  找出 HTML 中使用、但 CSS 里没有任何规则的 class（通常是拼写不一致导致的“样式失效”）。
"""
import os
import re
import sys

from lxml import html as LH

ROOT = os.path.dirname(os.path.abspath(__file__))
CSS = os.path.join(ROOT, "assets", "css", "style.css")

css = open(CSS, encoding="utf-8").read()
# 先剥离注释：注释里会出现参考站的类名（如 .template7_nav_wrap），不应算作本站规则
css_nocomment = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
# 提取 CSS 中出现的所有 class 名
css_classes = set(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", css_nocomment))

pages = sorted(f for f in os.listdir(ROOT) if f.endswith(".html"))

html_classes = {}
for p in pages:
    # 显式按 UTF-8 读入（照片库目录名是中文，不能让 lxml 猜编码）
    text = open(os.path.join(ROOT, p), encoding="utf-8").read()
    # 同样剥离 HTML 注释
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    doc = LH.fromstring(text)
    for el in doc.iter():
        if not isinstance(el.tag, str):
            continue
        for c in (el.get("class") or "").split():
            html_classes.setdefault(c, set()).add(p)

unused = sorted(c for c in html_classes if c not in css_classes)
used = sorted(html_classes)

print("=" * 70)
print("HTML ↔ CSS class 交叉校验")
print("=" * 70)
print("HTML 使用的 class 数: %d" % len(html_classes))
print("CSS 定义的 class 数 : %d" % len(css_classes))
print()

if unused:
    print("以下 class 在 HTML 中使用但 CSS 里查不到规则：")
    for c in unused:
        print("  ? %-24s 出现于: %s" % (c, ", ".join(sorted(html_classes[c]))))
else:
    print("✓ HTML 中每个 class 都能在 CSS 里找到规则")

print()
# 反向：CSS 里定义但 HTML 未使用（仅提示，可能是状态类）
never = sorted(
    c for c in css_classes
    if c not in html_classes
)
# 过滤掉明显是 JS 动态添加的状态类
dynamic = {
    "is-open", "is-in", "is-show", "is-active", "menu-open", "lb-locked",
    "reveal", "slick-active", "no-js",
}
unused_css = [c for c in never if c not in dynamic]
if unused_css:
    print("CSS 中定义但当前静态 HTML 未直接出现的 class（%d 个，多为状态/组合类）：" % len(unused_css))
    print("  " + ", ".join(unused_css))

print()
print("结论:", "通过 ✓" if not unused else "需检查 ✗")
sys.exit(1 if unused else 0)
