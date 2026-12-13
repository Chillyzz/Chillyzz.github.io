/* ==========================================================================
   紫易摄影工作室 — 全站交互脚本（原生 JS，无依赖）
   功能：移动端抽屉菜单、图片灯箱、滚动淡入、返回顶部、分享
   ========================================================================== */
(function () {
  "use strict";

  var $ = function (sel, ctx) {
    return (ctx || document).querySelector(sel);
  };
  var $$ = function (sel, ctx) {
    return Array.prototype.slice.call((ctx || document).querySelectorAll(sel));
  };

  /* ---------- 1. 移动端抽屉菜单 ---------- */
  function initMenu() {
    var toggle = $(".nav-toggle");
    var drawer = $(".nav-drawer");
    if (!toggle || !drawer) return;

    var mask = document.createElement("div");
    mask.className = "drawer-mask";
    document.body.appendChild(mask);

    function open() {
      document.body.classList.add("menu-open");
      toggle.setAttribute("aria-expanded", "true");
    }
    function close() {
      document.body.classList.remove("menu-open");
      toggle.setAttribute("aria-expanded", "false");
    }
    function toggleMenu() {
      if (document.body.classList.contains("menu-open")) {
        close();
      } else {
        open();
      }
    }

    toggle.addEventListener("click", toggleMenu);
    mask.addEventListener("click", close);

    var closeBtn = $(".drawer-close", drawer);
    if (closeBtn) closeBtn.addEventListener("click", close);

    // 点击抽屉内链接后关闭
    $$("a", drawer).forEach(function (a) {
      a.addEventListener("click", close);
    });

    // Esc 关闭
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") close();
    });

    // 视口变宽时复位
    var mq = window.matchMedia("(min-width: 861px)");
    var onChange = function (e) {
      if (e.matches) close();
    };
    if (mq.addEventListener) mq.addEventListener("change", onChange);
    else if (mq.addListener) mq.addListener(onChange);
  }

  /* ---------- 2. 图片灯箱 ---------- */
  function initLightbox() {
    // 只把 <img data-lightbox> 当作可浏览的图，避免把放大镜按钮重复计入
    var items = $$("img[data-lightbox]");
    if (!items.length) return;

    var box = document.createElement("div");
    box.className = "lightbox";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", "图片浏览");
    box.innerHTML =
      '<button class="lb-close" type="button" aria-label="关闭">×</button>' +
      '<button class="lb-prev" type="button" aria-label="上一张">‹</button>' +
      '<button class="lb-next" type="button" aria-label="下一张">›</button>' +
      '<img alt="">' +
      '<div class="lb-counter"></div>';
    document.body.appendChild(box);

    var imgEl = $("img", box);
    var counter = $(".lb-counter", box);
    var index = 0;
    var lastFocus = null;

    // 收集可浏览的图片地址与说明
    var shots = items.map(function (img) {
      return {
        src: img.getAttribute("src") || "",
        alt: img.getAttribute("alt") || ""
      };
    });

    function render() {
      var shot = shots[index];
      if (!shot) return;
      imgEl.setAttribute("src", shot.src);
      imgEl.setAttribute("alt", shot.alt);
      counter.textContent = index + 1 + " / " + shots.length;
      var multi = shots.length > 1;
      $(".lb-prev", box).style.display = multi ? "" : "none";
      $(".lb-next", box).style.display = multi ? "" : "none";
      counter.style.display = multi ? "" : "none";
    }

    function open(i) {
      index = i;
      lastFocus = document.activeElement;
      render();
      box.classList.add("is-open");
      document.body.classList.add("lb-locked");
      $(".lb-close", box).focus();
    }

    function close() {
      box.classList.remove("is-open");
      document.body.classList.remove("lb-locked");
      if (lastFocus && lastFocus.focus) lastFocus.focus();
    }

    function step(delta) {
      if (shots.length < 2) return;
      index = (index + delta + shots.length) % shots.length;
      render();
    }

    items.forEach(function (img, i) {
      img.style.cursor = "zoom-in";
      img.addEventListener("click", function () {
        open(i);
      });
      // 同一张图右上角的放大镜按钮，绑定到同一个索引
      var wrap = img.closest(".stream-item");
      var btn = wrap ? wrap.querySelector(".zoom") : null;
      if (btn) {
        btn.addEventListener("click", function (e) {
          e.preventDefault();
          e.stopPropagation();
          open(i);
        });
      }
    });

    $(".lb-close", box).addEventListener("click", close);
    $(".lb-prev", box).addEventListener("click", function () {
      step(-1);
    });
    $(".lb-next", box).addEventListener("click", function () {
      step(1);
    });

    // 点击背景关闭（点图片本身不关）
    box.addEventListener("click", function (e) {
      if (e.target === box) close();
    });

    document.addEventListener("keydown", function (e) {
      if (!box.classList.contains("is-open")) return;
      if (e.key === "Escape") close();
      else if (e.key === "ArrowLeft") step(-1);
      else if (e.key === "ArrowRight") step(1);
    });

    // 触摸滑动
    var startX = null;
    box.addEventListener(
      "touchstart",
      function (e) {
        startX = e.changedTouches[0].clientX;
      },
      { passive: true }
    );
    box.addEventListener(
      "touchend",
      function (e) {
        if (startX === null) return;
        var dx = e.changedTouches[0].clientX - startX;
        if (Math.abs(dx) > 46) step(dx > 0 ? -1 : 1);
        startX = null;
      },
      { passive: true }
    );
  }

  /* ---------- 3. 滚动淡入 ---------- */
  function initReveal() {
    var els = $$(".reveal");
    if (!els.length) return;

    var reduce =
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduce || !("IntersectionObserver" in window)) {
      els.forEach(function (el) {
        el.classList.add("is-in");
      });
      return;
    }

    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-in");
          io.unobserve(entry.target);
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.06 }
    );

    els.forEach(function (el, i) {
      // 轻微错开，形成逐项浮现
      el.style.transitionDelay = (i % 6) * 55 + "ms";
      io.observe(el);
    });
  }

  /* ---------- 4. 返回顶部 ---------- */
  function initToTop() {
    var btn = $(".to-top");
    if (!btn) return;

    var ticking = false;
    function update() {
      var y =
        window.pageYOffset ||
        document.documentElement.scrollTop ||
        document.body.scrollTop ||
        0;
      btn.classList.toggle("is-show", y > 420);
      ticking = false;
    }

    window.addEventListener(
      "scroll",
      function () {
        if (ticking) return;
        ticking = true;
        window.requestAnimationFrame(update);
      },
      { passive: true }
    );
    update();

    btn.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  /* ---------- 5. 作品列表页分类筛选 ---------- */
  function initFilter() {
    var bar = $(".filter-bar");
    if (!bar) return;

    var cells = $$("[data-cat]");
    var items = $$(".filter-item", bar);
    var emptyTip = $(".empty-tip");

    function apply(cat) {
      var shown = 0;
      cells.forEach(function (cell) {
        // cat 可能是顶层分类（aiqing），也可能是二级分类（aiqing/hunli）
        var match =
          cat === "all" ||
          cell.getAttribute("data-cat") === cat ||
          cell.getAttribute("data-sub") === cat;
        cell.style.display = match ? "" : "none";
        if (match) shown++;
      });
      if (emptyTip) emptyTip.style.display = shown ? "none" : "";
    }

    items.forEach(function (item) {
      item.addEventListener("click", function (e) {
        e.preventDefault();
        items.forEach(function (o) {
          o.classList.remove("is-active");
        });
        item.classList.add("is-active");
        apply(item.getAttribute("data-filter"));
        if (history.replaceState) {
          var cat = item.getAttribute("data-filter");
          var url = cat === "all" ? location.pathname : "?cat=" + cat;
          history.replaceState(null, "", url);
        }
      });
    });
    // 支持 ?cat=xxx 直接进入某分类
    var params = new URLSearchParams(location.search);
    var initial = params.get("cat");
    if (initial) {
      var target = items.filter(function (o) {
        return o.getAttribute("data-filter") === initial;
      })[0];
      if (target) target.click();
    }
  }

  /* ---------- 6. 分享 ---------- */
  function initShare() {
    $$("[data-share]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var url = location.href;
        var title = document.title;

        function done(ok) {
          var old = btn.getAttribute("data-label") || btn.textContent.trim();
          btn.setAttribute("data-label", old);
          var tip = btn.querySelector("span") || btn;
          tip.textContent = ok ? "链接已复制" : "复制失败，请手动复制";
          setTimeout(function () {
            tip.textContent = old;
          }, 1800);
        }

        if (navigator.share) {
          navigator.share({ title: title, url: url }).catch(function () {});
          return;
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(
            function () {
              done(true);
            },
            function () {
              done(false);
            }
          );
          return;
        }
        // 兜底
        var ta = document.createElement("textarea");
        ta.value = url;
        ta.style.position = "fixed";
        ta.style.left = "-9999px";
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try {
          ok = document.execCommand("copy");
        } catch (err) {
          ok = false;
        }
        document.body.removeChild(ta);
        done(ok);
      });
    });
  }

  /* ---------- 7. 轻提示 ---------- */
  var toastTimer = null;
  function toast(msg) {
    var el = document.querySelector(".toast");
    if (!el) {
      // 页面未提供 .toast 容器时兜底创建一个
      el = document.createElement("div");
      el.className = "toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add("is-show");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      el.classList.remove("is-show");
    }, 2200);
  }

  /* ---------- 8. 社交按钮：有 data-copy 就复制，否则提示未开通 ---------- */
  function initSocial() {
    $$(".social-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var wx = btn.getAttribute("data-copy");
        if (wx) {
          copyText(wx, "微信号 " + wx + " 已复制");
          return;
        }
        var tip = btn.getAttribute("data-tip") || "该渠道";
        toast(tip + "暂未开通，可先添加微信联系");
      });
    });
  }

  /* 页面里任何带 data-copy 的元素，点击即复制其值并提示 */
  function initCopyButtons() {
    $$("[data-copy]").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.preventDefault();
        var val = btn.getAttribute("data-copy");
        if (!val) return;
        var old = btn.textContent;
        copyText(val, "已复制：" + val);
        btn.textContent = "已复制";
        setTimeout(function () {
          btn.textContent = old;
        }, 1600);
      });
    });
  }

  /* 复制文本到剪贴板并提示（分享按钮与社交按钮共用） */
  function copyText(text, okMsg) {
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try {
        ok = document.execCommand("copy");
      } catch (err) {
        ok = false;
      }
      document.body.removeChild(ta);
      toast(ok ? okMsg : "复制失败，请手动添加：" + text);
    }

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        function () {
          toast(okMsg);
        },
        fallback
      );
      return;
    }
    fallback();
  }

  /* ---------- 9. 首页大图轮播（每 5 秒换一张） ---------- */
  function initHeroSlides() {
    var wrap = $("[data-hero-slides]");
    if (!wrap) return;

    var slides = $$(".hero-slide", wrap);
    if (slides.length < 2) return; // 只有一张就不用轮播

    // 系统开了「减少动态效果」就不轮播，停在第一张（CSS 里也关掉了过渡）
    var reduce =
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) return;

    var INTERVAL = 5000;
    var index = 0;
    var timer = null;

    function show(next) {
      slides[index].classList.remove("is-active");
      index = (next + slides.length) % slides.length;
      slides[index].classList.add("is-active");
    }

    function start() {
      if (timer) return;
      timer = setInterval(function () {
        show(index + 1);
      }, INTERVAL);
    }

    function stop() {
      if (!timer) return;
      clearInterval(timer);
      timer = null;
    }

    start();

    // 切到后台就暂停：省流量，也避免回来时连跳好几张
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) {
        stop();
      } else {
        start();
      }
    });
  }

  /* ---------- 10. 图片加载完成后淡入 ---------- */
  function initImageFade() {
    $$("img").forEach(function (img) {
      // 轮播图的显隐由 .hero-slide 的 CSS 控制，
      // 这里再写 inline opacity 会把淡入淡出打架（所有图都变成不透明）。
      if (img.classList.contains("hero-slide")) return;

      function show() {
        img.style.opacity = "1";
      }

      // 已经加载完（含浏览器缓存命中）就不做动画，直接显示
      if (img.complete && img.naturalWidth > 0) {
        img.style.opacity = "";
        return;
      }

      img.style.opacity = "0";
      img.style.transition = "opacity .5s ease";
      img.addEventListener("load", show);
      img.addEventListener("error", show);

      // 挂好监听后再查一次：图片可能在"判断 complete"和"挂监听"之间就加载完了，
      // 那样 load 事件永远不会来，图片会一直隐形。这里补一次，消除竞态。
      if (img.complete && img.naturalWidth > 0) show();
    });
  }

  /* ---------- 启动 ---------- */
  function boot() {
    initMenu();
    initLightbox();
    initReveal();
    initToTop();
    initFilter();
    initShare();
    initSocial();
    initCopyButtons();
    initHeroSlides();
    initImageFade();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
