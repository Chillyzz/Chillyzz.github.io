/* ==========================================================================
   访问密码门禁 —— 纯前端实现
   需要 assets/js/gate-config.js 提供 window.ZIYI_GATE

   工作原理：
     1. 页面 HTML 里的 [data-gate-content] 默认被 CSS 隐藏
     2. 弹出全屏遮罩，要求输入 6 位数字
     3. 用 WebCrypto 的 PBKDF2-SHA256 派生密钥，与配置里的哈希比对
     4. 通过 -> 本次会话记在 sessionStorage，显示内容；否则一直遮住

   注意：这是前端门禁，能挡住随手打开链接的人，
        但挡不住会看源码或直接按路径访问图片的人。详见 README。
   ========================================================================== */
(function () {
  "use strict";

  var CFG = window.ZIYI_GATE;
  if (!CFG) {
    // 没有配置就不锁，避免把站点锁死
    reveal();
    return;
  }

  var MAX_TRIES = 5; // 连续错误次数达到后，短暂锁定
  var LOCK_MS = 30000;

  var overlay, input, boxes, errEl, boxEl, lockTimer = null;
  var tries = 0;

  /* ---------- 内容显隐 ---------- */
  function contentNodes() {
    return document.querySelectorAll("[data-gate-content]");
  }

  function reveal() {
    var nodes = contentNodes();
    for (var i = 0; i < nodes.length; i++) {
      nodes[i].classList.remove("is-locked");
      nodes[i].removeAttribute("aria-hidden");
    }
    if (overlay) {
      overlay.classList.add("is-gone");
      overlay.setAttribute("aria-hidden", "true");
    }
    // 解锁后必须去掉 has-gate，否则 body 会一直停在门禁用的深色底，
    // 而正文文字是按白底设计的 —— 结果就是深色底 + 深色字，看不清。
    if (document.body) {
      document.body.classList.remove("has-gate");
    }
    document.documentElement.classList.remove("gate-locked");
  }

  function isUnlocked() {
    try {
      return sessionStorage.getItem(CFG.storeKey) === CFG.hashHex;
    } catch (e) {
      return false;
    }
  }

  function remember() {
    try {
      sessionStorage.setItem(CFG.storeKey, CFG.hashHex);
    } catch (e) {
      /* 隐私模式下可能写入失败：不影响本次解锁 */
    }
  }

  /* ---------- PBKDF2-SHA256（与 set_password.py 同参数） ---------- */
  function hexToBytes(hex) {
    var out = new Uint8Array(hex.length / 2);
    for (var i = 0; i < out.length; i++) {
      out[i] = parseInt(hex.substr(i * 2, 2), 16);
    }
    return out;
  }

  function toHex(buf) {
    var b = new Uint8Array(buf);
    var s = "";
    for (var i = 0; i < b.length; i++) {
      s += (b[i] < 16 ? "0" : "") + b[i].toString(16);
    }
    return s;
  }

  // WebCrypto 的算法名写法：sha256 -> "SHA-256"（注意不能简单拼 "SHA-" + "SHA256"）
  function webcryptoHashName(name) {
    var map = {
      sha1: "SHA-1",
      sha256: "SHA-256",
      sha384: "SHA-384",
      sha512: "SHA-512"
    };
    var key = String(name || "sha256").toLowerCase().replace(/[-_]/g, "");
    return map[key] || "SHA-256";
  }

  function derive(password) {
    var subtle = window.crypto && (window.crypto.subtle || window.crypto.webkitSubtle);
    if (!subtle) {
      return Promise.reject(new Error("当前浏览器不支持 WebCrypto，无法校验密码"));
    }
    var enc = new TextEncoder();
    return subtle
      .importKey("raw", enc.encode(password), { name: "PBKDF2" }, false, ["deriveBits"])
      .then(function (key) {
        return subtle.deriveBits(
          {
            name: "PBKDF2",
            salt: hexToBytes(CFG.salt),
            iterations: CFG.iterations,
            hash: webcryptoHashName(CFG.hash)
          },
          key,
          CFG.keylen * 8
        );
      })
      .then(toHex);
  }

  function equals(a, b) {
    if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) {
      return false;
    }
    var diff = 0;
    for (var i = 0; i < a.length; i++) {
      diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
    }
    return diff === 0;
  }

  /* ---------- 数字格显示 ---------- */
  function paint(value) {
    for (var i = 0; i < boxes.length; i++) {
      var ch = value.charAt(i);
      boxes[i].textContent = ch;
      boxes[i].classList.toggle("is-filled", !!ch);
    }
  }

  function setError(msg) {
    errEl.textContent = msg || "";
    if (msg) {
      boxEl.classList.remove("is-shake");
      // 强制重排以便重复触发动画
      void boxEl.offsetWidth;
      boxEl.classList.add("is-shake");
    }
  }

  function setBusy(busy) {
    boxEl.classList.toggle("is-busy", busy);
    // 限流期间保持禁用，不要被 busy=false 提前解除
    input.disabled = busy || !!lockTimer;
  }

  /* ---------- 提交 ---------- */
  function submit() {
    var value = (input.value || "").replace(/\D/g, "");
    if (value.length !== CFG.digits) {
      setError("请输入 " + CFG.digits + " 位数字");
      return;
    }
    if (lockTimer) {
      setError("尝试过于频繁，请稍候再试");
      return;
    }
    setBusy(true);
    setError("");
    derive(value)
      .then(function (hex) {
        if (equals(hex, CFG.hashHex)) {
          remember();
          reveal();
        } else {
          tries++;
          input.value = "";
          paint("");
          if (tries >= MAX_TRIES) {
            startLock();
          } else {
            setError("密码错误，还可以试 " + (MAX_TRIES - tries) + " 次");
          }
        }
      })
      .catch(function (e) {
        setError(e && e.message ? e.message : "校验失败，请刷新重试");
      })
      .then(function () {
        setBusy(false);
        if (!overlay.classList.contains("is-gone") && !lockTimer) input.focus();
      });
  }

  function startLock() {
    var left = Math.round(LOCK_MS / 1000);
    input.disabled = true;
    setError("错误次数过多，" + left + " 秒后可再试");
    lockTimer = setInterval(function () {
      left--;
      if (left <= 0) {
        clearInterval(lockTimer);
        lockTimer = null;
        tries = 0;
        input.disabled = false;
        setError("");
        input.focus();
      } else {
        setError("错误次数过多，" + left + " 秒后可再试");
      }
    }, 1000);
  }

  /* ---------- 初始化 ---------- */
  function init() {
    overlay = document.querySelector(".gate-overlay");
    if (!overlay) {
      reveal();
      return;
    }
    input = overlay.querySelector(".gate-input");
    errEl = overlay.querySelector(".gate-error");
    boxEl = overlay.querySelector(".gate-digits");
    boxes = overlay.querySelectorAll(".gate-digit");

    if (isUnlocked()) {
      reveal();
      return;
    }

    // 保持锁定：明确设置初始态，避免任何闪现
    var nodes = contentNodes();
    for (var i = 0; i < nodes.length; i++) {
      nodes[i].classList.add("is-locked");
      nodes[i].setAttribute("aria-hidden", "true");
    }
    document.documentElement.classList.add("gate-locked");

    input.addEventListener("input", function () {
      var v = (input.value || "").replace(/\D/g, "").slice(0, CFG.digits);
      if (v !== input.value) input.value = v;
      paint(v);
      if (errEl.textContent) setError("");
      if (v.length === CFG.digits) submit();
    });

    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        e.preventDefault();
        submit();
      }
    });

    // 点数字格也能唤起输入
    boxEl.addEventListener("click", function () {
      input.focus();
    });

    input.focus();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
