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
  // 位置以照片为单位，跨越首尾时保持连续。只挂载可见的几张照片。
  function createFilmRail(rail, images, choose, expand, pause, reduced) {
    const count = images.length;
    const wrap = n => ((n % count) + count) % count;
    const cards = new Map();
    const ratios = images.map(img =>
      +img.getAttribute("width") / +img.getAttribute("height") || 0);
    const glow = $(".rail-glow", rail);
    let position = 0, target = 0, animation = 0, drag, suppressClick = false;
    let width = 0, height = 0, wheelTimer;
    const stride = () => Math.max(110, Math.min(width * .49, height * .68, 390));

    function cardAt(slot) {
      if (cards.has(slot)) return cards.get(slot);
      const i = wrap(slot);
      const card = document.createElement("button");
      card.type = "button";
      card.className = "film-card";
      // 前后按钮和胶片条提供键盘访问，避免焦点落在屏幕外的照片。
      card.tabIndex = -1;
      const image = new Image();
      image.alt = "";
      image.draggable = false;
      if (!ratios[i]) image.onload = () => {
        ratios[i] = image.naturalWidth / image.naturalHeight;
        paint();
      };
      image.src = images[i].src;
      card.append(image);
      card.onclick = () => slot === target ? expand() : choose(i);
      rail.append(card);
      cards.set(slot, card);
      return card;
    }

    function paint() {
      if (!width || !height) return;
      const center = Math.round(position);
      const radius = count === 1 ? 0 : count <= 4 ? 1 : 2;
      const maxWidth = width * (count === 1 ? .96 : width < 700 ? .74 : .64);
      const cardWidth = slot => Math.min(maxWidth, height * .87 * (ratios[wrap(slot)] || .75));
      const left = Math.floor(position);
      const middleWidth = cardWidth(left) + (cardWidth(left+1)-cardWidth(left)) * (position-left);
      for (const [slot, card] of cards) {
        if (Math.abs(slot-center) > radius) {
          card.remove();
          cards.delete(slot);
        }
      }
      for (let slot = center-radius; slot <= center+radius; slot++) {
        const card = cardAt(slot);
        const delta = slot-position, d = Math.abs(delta), sign = Math.sign(delta);
        const side = Math.min(d, 1), outer = Math.max(0, d-1);
        const w = cardWidth(slot);
        const shift = middleWidth * .5 + w * .27 + Math.min(width*.027, 34);
        const x = sign * (side * shift + outer * Math.min(width * .165, height * .46));
        const angle = reduced.matches ? 0 : -sign * (side * 34 + outer * 8);
        const scale = 1 - side * .21 - outer * .14;
        const selected = slot === target;
        card.style.width = w+"px";
        card.style.height = w/(ratios[wrap(slot)] || .75)+"px";
        card.style.zIndex = Math.round(100-d*30);
        card.style.transform = "translate(-50%,-50%) translateX("+x+"px) perspective(1150px) rotateY("+angle+"deg) scale("+scale+")";
        card.style.opacity = Math.max(0,Math.min(1,(radius+.5-d)*2));
        card.style.setProperty("--shade", Math.min(.8,side*.42 + outer*.24));
        if (card.classList.contains("current") !== selected || !card.hasAttribute("aria-label")) {
          card.classList.toggle("current",selected);
          card.tabIndex = selected ? 0 : -1;
          card.setAttribute("aria-label",(selected ? "沉浸看图，" : "选中") + "第"+(wrap(slot)+1)+"张");
        }
      }
    }

    function resize() {
      width = rail.clientWidth;
      height = rail.clientHeight;
      paint();
    }
    if ("ResizeObserver" in window) new ResizeObserver(resize).observe(rail);
    else window.addEventListener("resize",resize);

    function focus(index, instant = false) {
      clearTimeout(wheelTimer);
      cancelAnimationFrame(animation);
      drag = null;
      rail.classList.remove("pulling");
      // 选最短方向，包括从最后一张向前滑至第一张。
      target = index + Math.round((position-index)/count)*count;
      if (glow.src !== images[index].src) glow.src = images[index].src;
      if (!width) resize();
      const from = position;
      if (instant || reduced.matches || Math.abs(target-from) > 3 || from === target) {
        position = target;
        paint();
        return;
      }
      const start = performance.now();
      function settle(now) {
        const t = Math.min(1,Math.max(0,(now-start)/440));
        position = from + (target-from) * (1-Math.pow(1-t,4));
        paint();
        if (t < 1) animation = requestAnimationFrame(settle);
      }
      animation = requestAnimationFrame(settle);
    }
    rail.addEventListener("pointerdown", e => {
      if (!e.isPrimary || e.button !== 0 || count < 2) return;
      suppressClick = false;
      drag = {id:e.pointerId, x:e.clientX, y:e.clientY, time:e.timeStamp, start:position};
    });
    rail.addEventListener("pointermove", e => {
      if (!drag || e.pointerId !== drag.id) return;
      const dx = e.clientX-drag.x;
      if (!drag.active) {
        if (Math.abs(dx)<6) return;
        if (Math.abs(dx)<Math.abs(e.clientY-drag.y)) { drag=null; return; }
        pause();
        clearTimeout(wheelTimer);
        cancelAnimationFrame(animation);
        drag.active = suppressClick = true;
        rail.setPointerCapture(e.pointerId);
        rail.classList.add("pulling");
      }
      position = drag.start - dx/stride();
      paint();
    });
    function finish(e) {
      // 手机触摸从照片移交给轨道时，子元素也会冒泡一次 lostpointercapture。
      if (e.type === "lostpointercapture" && e.target !== rail) return;
      if (!drag || drag.id !== e.pointerId) return;
      const gesture = drag;
      drag = null;
      if (!gesture.active) return;
      rail.classList.remove("pulling");
      if (e.type !== "pointerup") return focus(wrap(target));
      const dx = gesture.x-e.clientX;
      const velocity = dx / Math.max(55,e.timeStamp-gesture.time);
      const coast = Math.max(-.4,Math.min(.4,velocity*.62));
      let dest = Math.round(position + coast);
      if (dest === target && Math.abs(dx)>Math.min(50,stride()*.24)) dest += Math.sign(dx);
      choose(wrap(dest));
    }
    ["pointerup","pointercancel","lostpointercapture"].forEach(type => rail.addEventListener(type,finish));
    rail.addEventListener("click", e => {
      if (!suppressClick || !e.detail) return;
      e.preventDefault();
      e.stopPropagation();
      suppressClick = false;
    },true);
    // 只接管横向触控板滚动，纵向滚动和浏览器缩放保持原样。
    rail.addEventListener("wheel",e => {
      if (e.ctrlKey || count < 2 || drag || Math.abs(e.deltaX)<=Math.abs(e.deltaY)) return;
      e.preventDefault();
      pause();
      cancelAnimationFrame(animation);
      position += e.deltaX * (e.deltaMode === 1 ? 16 : 1) / stride();
      paint();
      clearTimeout(wheelTimer);
      wheelTimer = setTimeout(() => choose(wrap(Math.round(position))),110);
    },{passive:false});
    return focus;
  }

  function initLightbox() {
    const items = $$("img[data-lightbox]");
    const list = $(".stream-body");
    if (!items.length || !list) return;
    const stream = list.parentElement;
    const modes = document.createElement("div");
    modes.className = "view-modes";
    modes.setAttribute("role","group");
    modes.setAttribute("aria-label","浏览模式");
    modes.innerHTML = '<button>放映</button><button>故事</button>';
    list.before(modes);
    const dialog = document.createElement("dialog");
    dialog.className = "screen-dialog";
    dialog.setAttribute("aria-label", "沉浸看图");
    document.body.append(dialog);
    const reel = document.createElement("section");
    reel.setAttribute("aria-label", "影集放映");
    reel.className = "reel";
    reel.innerHTML = `
      <div class="projection">
        <div class="film-rail" role="group" aria-label="左右拖动选片，点击中间照片放大">
          <img class="rail-glow" alt="" draggable="false">
        </div>
        <button class="wing back" aria-label="上一张"><span>←</span></button>
        <button class="screen" aria-label="沉浸看图"></button>
        <button class="wing forward" aria-label="下一张"><span>→</span></button>
      </div>
      <div class="deck">
        <div class="reading"><output aria-live="polite"></output><div><i></i></div></div>
        <div class="frames" aria-label="照片缩略图"></div>
        <div class="tools">
          <button class="auto"></button>
          <button class="expand" aria-label="沉浸看图" title="沉浸看图">
            <svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M2 8V2H8M12 2H18V8M18 12V18H12M8 18H2V12"/></svg>
          </button>
          <button class="exit" aria-label="关闭" title="关闭">×</button>
        </div>
      </div>`;
    list.before(reel);
    const screen = $(".screen", reel), strip = $(".frames", reel);
    const auto = $(".auto", reel), exit = $(".exit", reel);
    const count = items.length;
    let index = 0, mode = 0, timer, playing = false, origin, touch;
    const pad = n => String(n).padStart(2,"0");
    const wrap = n => (n + count) % count;
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    if (count === 1) reel.classList.add("single");
    const focusRail = createFilmRail($(".film-rail",reel), items, jump,
      () => open(index), () => play(false), reduced);
    function play(on) {
      clearTimeout(timer);
      playing = on && count > 1 && !document.hidden;
      auto.textContent = playing ? "Ⅱ  暂停" : "▷  播放";
      auto.setAttribute("aria-pressed", String(playing));
      if (playing) timer = setTimeout(() => { show(index+1); play(true); }, 5000);
    }
    function show(n) {
      const direction = n < index ? -1 : 1;
      index = wrap(n);
      if (dialog.open) {
        const photo = new Image();
        photo.alt = items[index].alt;
        photo.src = items[index].src;
        screen.classList.remove("magnified");
        screen.setAttribute("aria-label", dialog.open ? "放大照片" : "沉浸看图");
        screen.replaceChildren(photo);
        if (!reduced.matches) photo.animate([
          {opacity:.35, transform:"translateX("+direction*24+"px) scale(.98)"},
          {opacity:1, transform:"none"}
        ], {duration:420,easing:"cubic-bezier(.2,.7,.2,1)"});
      } else {
        focusRail(index);
      }
      $("output", reel).textContent = pad(index+1)+" / "+pad(count);
      $(".reading i", reel).style.width = (index+1)*100/count+"%";
      const focused = strip.contains(document.activeElement);
      const width = Math.min(count, 7);
      const first = Math.min(Math.max(index-3,0), count-width);
      strip.replaceChildren();
      for (let k=first; k<first+width; k++) {
        const btn = document.createElement("button");
        const thumb = new Image();
        thumb.src = items[k].src;
        thumb.alt = "";
        btn.append(thumb);
        btn.setAttribute("aria-label", "第"+(k+1)+"张");
        btn.setAttribute("aria-current", String(k===index));
        btn.onclick = () => jump(k);
        strip.append(btn);
      }
      if (focused) strip.children[index-first].focus({preventScroll:true});
    }
    function jump(n) { play(false); show(n); }
    function open(n) {
      origin = document.activeElement;
      focusRail(n, true);
      dialog.append(reel);
      dialog.showModal();
      document.body.classList.add("lb-locked");
      jump(n);
      exit.focus();
    }
    dialog.onclose = () => {
      play(false);
      document.body.classList.remove("lb-locked");
      list.before(reel);
      screen.replaceChildren();
      screen.classList.remove("magnified");
      if (mode) reel.hidden = true;
      else { focusRail(index, true); show(index); }
      if (origin && origin.matches(".film-card")) origin = $(".film-card.current", reel);
      if (origin) origin.focus({preventScroll:true});
    };
    function select(next) {
      mode = next;
      play(false);
      stream.classList.toggle("projecting", !mode);
      reel.hidden = !!mode;
      $$("button", modes).forEach((b,k) => b.setAttribute("aria-pressed",String(mode===k)));
      if (mode) focusRail(index, true);
      else show(index);
    }
    $$("button",modes).forEach((b,k) => b.onclick = () => select(k));
    items.forEach((img,i) => {
      img.onclick = () => { reel.hidden = false; open(i); };
      $(".zoom",img.parentElement).onclick = img.onclick;
    });
    $(".back",reel).onclick = () => jump(index-1);
    $(".forward",reel).onclick = () => jump(index+1);
    $(".expand",reel).onclick = () => open(index);
    exit.onclick = () => dialog.close();
    auto.onclick = () => { screen.classList.remove("magnified"); play(!playing); };
    screen.onclick = e => {
      if (!dialog.open) return open(index);
      play(false);
      const r = $("img",screen).getBoundingClientRect();
      const x = e.detail ? (e.clientX-r.left)/r.width : .5;
      const y = e.detail ? (e.clientY-r.top)/r.height : .5;
      const zoom = screen.classList.toggle("magnified");
      screen.setAttribute("aria-label",zoom ? "还原照片" : "放大照片");
      if (zoom) {
        screen.scrollLeft = x*screen.scrollWidth-screen.clientWidth/2;
        screen.scrollTop = y*screen.scrollHeight-screen.clientHeight/2;
      }
    };
    const stage = $(".projection",reel);
    stage.addEventListener("touchstart",e => {
      touch = dialog.open && e.touches.length===1 && !screen.classList.contains("magnified") ? e.touches[0] : null;
    },{passive:true});
    stage.addEventListener("touchend",e => {
      if (!touch) return;
      const dx = e.changedTouches[0].clientX-touch.clientX;
      if (Math.abs(dx)>45 && Math.abs(dx)>Math.abs(e.changedTouches[0].clientY-touch.clientY)) {
        if (e.cancelable) e.preventDefault();
        jump(index+(dx<0 ? 1 : -1));
      }
      touch = null;
    },{passive:false});
    document.addEventListener("keydown",e => {
      if (e.altKey || e.ctrlKey || e.metaKey || document.body.matches(".has-gate,.menu-open")) return;
      if (!dialog.open && (mode || reel.getBoundingClientRect().bottom<100)) return;
      if (e.key==="ArrowLeft" || e.key==="ArrowRight") {
        e.preventDefault();
        jump(index+(e.key==="ArrowLeft" ? -1 : 1));
      }
    });
    document.addEventListener("visibilitychange", () => { if (document.hidden) play(false); });
    if ("IntersectionObserver" in window) new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting && !dialog.open) play(false);
    }).observe(reel);
    select(0);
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
    const wrap = $("[data-hero-slides]");
    if (!wrap) return;
    const nav = $(".site-nav");
    const updateNav = () => nav.classList.toggle("floating", window.scrollY < 40);
    updateNav();
    window.addEventListener("scroll", updateNav, {passive:true});
    const slides = $$(".scene", wrap);
    if (slides.length < 2) {
      $(".film-controls").hidden = true;
      return;
    }
    let index = 0, timer, touch, visible = true;
    let paused = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const play = $(".play", wrap);
    function schedule() {
      clearTimeout(timer);
      play.textContent = paused ? "▷" : "Ⅱ";
      play.setAttribute("aria-label", paused ? "播放轮播" : "暂停轮播");
      if (!paused && visible && !document.hidden && !document.body.classList.contains("has-gate"))
        timer = setTimeout(() => move(1), Number(wrap.dataset.interval));
    }
    function move(step) {
      index = (index + step + slides.length) % slides.length;
      slides.forEach((slide, n) => {
        slide.classList.toggle("is-active", n === index);
        slide.setAttribute("aria-hidden", String(n !== index));
        slide.tabIndex = n === index ? 0 : -1;
      });
      $(".position", wrap).textContent = String(index + 1).padStart(2,"0");
      schedule();
    }
    $$(".film-controls [data-step]").forEach(btn => btn.onclick = () => move(+btn.dataset.step));
    play.onclick = () => { paused = !paused; schedule(); };
    wrap.addEventListener("focusin", e => {
      if (e.target.matches(".scene:focus-visible")) { paused = true; schedule(); }
    });
    wrap.addEventListener("touchstart", e => {
      touch = e.touches.length === 1 ? e.touches[0] : null;
    }, {passive:true});
    wrap.addEventListener("touchend", e => {
      if (!touch) return;
      const dx = e.changedTouches[0].clientX - touch.clientX;
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(e.changedTouches[0].clientY - touch.clientY))
        move(dx < 0 ? 1 : -1);
      touch = null;
    });
    document.addEventListener("visibilitychange", schedule);
    new MutationObserver(schedule).observe(document.body, {attributes:true, attributeFilter:["class"]});
    if ("IntersectionObserver" in window) new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      schedule();
    }).observe(wrap);
    schedule();
  }

  function initImageFade() {
    $$("img").forEach(function (img) {
      // 轮播图的显隐由 .hero-slide 的 CSS 控制，
      // 这里再写 inline opacity 会把淡入淡出打架（所有图都变成不透明）。
      if (img.classList.contains("hero-slide") || img.closest(".reel")) return;

      function show() {
        img.style.opacity = "1";
      }

      // 已经加载完（含浏览器缓存命中）就不做动画，直接显示
      if (img.complete && img.naturalWidth > 0) {
        img.style.opacity = "";
        return;
      }

      img.style.opacity = "0";
      img.style.transition = "opacity .5s ease, transform .9s var(--ease)";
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
