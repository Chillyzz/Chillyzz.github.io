# -*- coding: utf-8 -*-
"""
设置站点访问密码（6 位数字），生成 assets/js/gate-config.js

用法：
    python set_password.py 123456          # 设置密码
    python set_password.py                 # 交互式输入（不回显）

原理：
    浏览器端用 WebCrypto 的 PBKDF2-SHA256 校验密码，
    本脚本用 Python hashlib.pbkdf2_hmac 生成同一个派生密钥。
    两边参数必须完全一致（见下方 ITERATIONS / KEYLEN / HASH），
    否则密码永远对不上。

安全性说明：
    这是纯前端门禁。它挡得住随手打开链接的人，
    但挡不住会看网页源码、或直接按路径访问图片的人。
    详见 README「访问密码」一节。
"""
import hashlib
import hmac
import os
import re
import secrets
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(ROOT, "assets", "js", "gate-config.js")

# 与 assets/js/gate.js 中的常量保持一致
ITERATIONS = 150000
KEYLEN = 32
HASH = "sha256"
DIGITS = 6
STORE_KEY = "ziyi_gate"


def derive(password, salt_hex, iterations=ITERATIONS, keylen=KEYLEN):
    """PBKDF2-SHA256，返回十六进制字符串。与浏览器端实现同参数。"""
    dk = hashlib.pbkdf2_hmac(
        HASH, password.encode("utf-8"), bytes.fromhex(salt_hex), iterations, keylen
    )
    return dk.hex()


def write_config(password, hint=""):
    if not re.fullmatch(r"\d{%d}" % DIGITS, password):
        raise SystemExit("密码必须是 %d 位数字，例如 123456" % DIGITS)

    salt = secrets.token_hex(16)
    hashed = derive(password, salt)
    js = """/* 由 set_password.py 自动生成，请勿手改。
 * 密码不会以明文出现在这里，只保存派生后的哈希。
 * 想换密码：python set_password.py 新的6位数字
 */
window.ZIYI_GATE = {
  digits: %d,
  iterations: %d,
  keylen: %d,
  hash: "%s",
  salt: "%s",
  hashHex: "%s",
  hint: "%s",
  storeKey: "%s"
};
""" % (
        DIGITS,
        ITERATIONS,
        KEYLEN,
        HASH,
        salt,
        hashed,
        hint.replace('"', '\\"'),
        STORE_KEY,
    )
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(js)
    return salt, hashed


def main():
    args = sys.argv[1:]
    hint = ""
    if args and args[0] == "--hint":
        hint = args[1] if len(args) > 1 else ""
        args = args[2:]

    if args:
        pwd = args[0]
    else:
        import getpass

        pwd = getpass.getpass("请输入 %d 位数字密码: " % DIGITS)
        again = getpass.getpass("再输入一次确认: ")
        if pwd != again:
            raise SystemExit("两次输入不一致，已取消。")

    salt, hashed = write_config(pwd, hint)

    # 自校验：用生成的参数重新推导一次，确认可复现
    check = derive(pwd, salt)
    ok = hmac.compare_digest(check, hashed)
    if not ok:
        raise SystemExit("自校验失败：推导结果与写入值不一致！")

    print("=" * 60)
    print("访问密码已设置")
    print("=" * 60)
    print("  密码长度 : %d 位数字" % DIGITS)
    print("  迭代次数 : %d 次 PBKDF2-SHA256" % ITERATIONS)
    print("  盐值     : %s" % salt)
    print("  哈希     : %s…" % hashed[:24])
    print("  配置文件 : assets/js/gate-config.js")
    print()
    print("  自校验   : 通过 ✓（重新推导结果一致）")
    print()
    print("接下来运行 python build.py 重新生成页面即可生效。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
