/*eslint-disable*/
/**
 * 访问密码门禁测试（node 环境）
 *
 * 用最小 DOM 桩加载真实的 assets/js/gate.js，验证：
 *   1. 初始为锁定状态
 *   2. 输入不足 6 位不触发校验
 *   3. 错误密码被拒绝，不显示内容
 *   4. 正确密码解锁，内容显示，并写入 sessionStorage
 *   5. 已解锁会话刷新后保持解锁
 *   6. 连续错误触发限流，且限流期间输入框确实被禁用
 *
 * 运行：
 *   node test_gate.js                 # 用默认密码 123456
 *   node test_gate.js 你的密码         # 指定密码
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { webcrypto } = require("crypto");

const DIR = __dirname;
const RIGHT = process.argv[2] || process.env.ZIYI_TEST_PWD || "123456";
const WRONG = RIGHT === "000000" ? "111111" : "000000";
const NEAR = RIGHT === "123455" ? "123454" : "123455";
const results = [];
function check(name, ok, detail) {
  results.push({ name, ok: !!ok, detail: detail || "" });
}

/* ---------------- 最小 DOM 桩 ---------------- */
function makeEl(cls) {
  const el = {
    _cls: new Set(cls ? cls.split(" ") : []),
    textContent: "",
    value: "",
    disabled: false,
    offsetWidth: 100,
    listeners: {},
    classList: {
      add: (c) => el._cls.add(c),
      remove: (c) => el._cls.delete(c),
      contains: (c) => el._cls.has(c),
      toggle: (c, on) => (on ? el._cls.add(c) : el._cls.delete(c))
    },
    setAttribute(k, v) {
      this["_attr_" + k] = v;
    },
    removeAttribute(k) {
      delete this["_attr_" + k];
    },
    getAttribute(k) {
      return this["_attr_" + k];
    },
    addEventListener(type, fn) {
      (this.listeners[type] = this.listeners[type] || []).push(fn);
    },
    focus() {}
  };
  return el;
}

const overlay = makeEl("gate-overlay");
const input = makeEl("gate-input");
const errEl = makeEl("gate-error");
const boxEl = makeEl("gate-digits");
const dig1 = makeEl("gate-digit");
const dig2 = makeEl("gate-digit");
const boxes = [dig1, dig2];
overlay.querySelector = function (sel) {
  if (sel === ".gate-input") return input;
  if (sel === ".gate-error") return errEl;
  if (sel === ".gate-digits") return boxEl;
  return null;
};
overlay.querySelectorAll = function (sel) {
  if (sel === ".gate-digit") return boxes;
  return [];
};

const node1 = makeEl("");
const node2 = makeEl("");
const contentNodes = [node1, node2];

const rootEl = makeEl("");
// body 上带着 has-gate：CSS 靠它给门禁页铺深色底，解锁后必须被移除
const bodyEl = makeEl("has-gate");
const store = {};
const sessionStorage = {
  getItem: (k) => (k in store ? store[k] : null),
  setItem: (k, v) => {
    store[k] = String(v);
  },
  removeItem: (k) => {
    delete store[k];
  }
};

const document = {
  readyState: "complete",
  documentElement: rootEl,
  body: bodyEl,
  querySelector: (sel) => (sel === ".gate-overlay" ? overlay : null),
  querySelectorAll: (sel) => (sel === "[data-gate-content]" ? contentNodes : []),
  addEventListener: () => {},
  createElement: () => makeEl("")
};

const window = { document, sessionStorage, crypto: webcrypto };

/* ---------------- 加载真实配置与门禁脚本 ---------------- */
const sandbox = {
  window,
  document,
  sessionStorage,
  crypto: webcrypto,
  TextEncoder,
  Promise,
  console,
  setTimeout,
  clearTimeout,
  setInterval,
  clearInterval,
  Uint8Array
};
sandbox.globalThis = sandbox;
vm.createContext(sandbox);

const cfgSrc = fs.readFileSync(path.join(DIR, "assets", "js", "gate-config.js"), "utf8");
const gateSrc = fs.readFileSync(path.join(DIR, "assets", "js", "gate.js"), "utf8");
vm.runInContext(cfgSrc, sandbox, { filename: "gate-config.js" });
const CFG = sandbox.window.ZIYI_GATE;
check("读取到门禁配置", !!CFG && !!CFG.hashHex && !!CFG.salt, CFG ? "salt=" + CFG.salt.slice(0, 8) + "…" : "缺失");
check("配置里没有明文密码", !!CFG && !JSON.stringify(CFG).includes(RIGHT),
  "只含盐值与哈希（用 " + RIGHT + " 验证）");

/* ---------------- 锁定逻辑 ---------------- */
function locked() {
  return contentNodes.some((n) => n._cls.has("is-locked"));
}
function overlayGone() {
  return overlay._cls.has("is-gone");
}

/* 1. 全新会话：应处于锁定 */
vm.runInContext(gateSrc, sandbox, { filename: "gate.js" });
check("初始状态为锁定", locked() && !overlayGone(),
  "is-locked=" + locked() + " 遮罩显示=" + !overlayGone());

/* 2. 错误密码：不应解锁 */
function typeAndSubmit(pwd) {
  input.value = pwd;
  (input.listeners.input || []).forEach((fn) => fn({ target: input }));
}

/* PBKDF2 是异步的：轮询等待结果，而不是固定 sleep */
function waitFor(predicate, timeoutMs) {
  const limit = Date.now() + (timeoutMs || 8000);
  return new Promise((resolve) => {
    (function poll() {
      let ok = false;
      try {
        ok = predicate();
      } catch (e) {
        ok = false;
      }
      if (ok || Date.now() > limit) return resolve(ok);
      setTimeout(poll, 25);
    })();
  });
}

/* 提交一个密码并等待校验结束（解锁 或 出现错误提示） */
function submitAndSettle(pwd) {
  typeAndSubmit(pwd);
  return waitFor(() => !locked() || /错误|秒后可再试/.test(errEl.textContent));
}

async function run() {
  // 输入不足 6 位：按设计不触发校验，只更新数字格
  typeAndSubmit("123");
  await waitFor(() => dig1.textContent === "1" || true, 200);
  check("输入不足 6 位不触发校验（无报错、内容仍隐藏）",
    locked() && !overlayGone() && errEl.textContent === "",
    "数字格首格=" + JSON.stringify(dig1.textContent) + " 提示=" + JSON.stringify(errEl.textContent));

  // 错误密码
  await submitAndSettle(WRONG);
  check("错误密码被拒绝且内容仍隐藏",
    locked() && !overlayGone() && errEl.textContent.includes("错误"),
    "尝试 " + WRONG + "，提示：" + errEl.textContent);

  await submitAndSettle(NEAR);
  check("近似密码（" + NEAR + "）同样被拒绝",
    locked() && !overlayGone(), "提示：" + errEl.textContent);

  check("会话未记录解锁", !sessionStorage.getItem(CFG.storeKey), "sessionStorage 为空");

  // 正确密码
  await submitAndSettle(RIGHT);
  check("正确密码 " + RIGHT + " 解锁成功",
    !locked() && overlayGone(), "is-locked=" + locked());
  check("解锁后写入 sessionStorage",
    sessionStorage.getItem(CFG.storeKey) === CFG.hashHex, "已记录");
  check("解锁后移除 body.has-gate（否则正文停在深色底 + 深色字）",
    !bodyEl._cls.has("has-gate"),
    "body class: " + (Array.from(bodyEl._cls).join(" ") || "(空)"));

  // 3. 模拟刷新：重置 DOM 状态后重新加载 gate.js
  overlay._cls.delete("is-gone");
  contentNodes.forEach((n) => n._cls.add("is-locked"));
  bodyEl._cls.add("has-gate"); // 刷新后 body 上又带上 has-gate
  vm.runInContext(gateSrc, sandbox, { filename: "gate.js(2)" });
  check("已解锁会话刷新后保持解锁且恢复白底",
    !locked() && overlayGone() && !bodyEl._cls.has("has-gate"),
    "is-locked=" + locked() + " 遮罩隐藏=" + overlayGone() +
    " has-gate=" + bodyEl._cls.has("has-gate"));

  /* 4. 限流：清掉会话，连续错误 5 次 */
  sessionStorage.removeItem(CFG.storeKey);
  vm.runInContext(gateSrc, sandbox, { filename: "gate.js(3)" });
  for (let i = 0; i < 5; i++) {
    await submitAndSettle(WRONG);
  }
  await waitFor(() => /秒后可再试/.test(errEl.textContent), 3000);
  check("连续错误触发限流",
    /秒后可再试/.test(errEl.textContent) && input.disabled === true,
    "提示：" + errEl.textContent + "  输入框禁用=" + input.disabled);

  /* ---------------- 汇总 ---------------- */
  console.log("=".repeat(66));
  console.log("访问密码门禁测试");
  console.log("=".repeat(66));
  const w = Math.max(...results.map((r) => r.name.length));
  for (const r of results) {
    console.log("  " + (r.ok ? "PASS" : "FAIL") + "  " + r.name.padEnd(w) + "  " + r.detail);
  }
  const failed = results.filter((r) => !r.ok);
  console.log("-".repeat(66));
  console.log("通过 " + (results.length - failed.length) + "/" + results.length +
    " 项  结论: " + (failed.length ? "存在失败 ✗" : "全部通过 ✓"));
  process.exit(failed.length ? 1 : 0);
}

run();
