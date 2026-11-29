/* Cutkit Looks – bộ dụng cụ chung cho mọi phong cách (looks/<id>/). Tất định: mọi thứ nhìn thấy là hàm của thời gian timeline.
   Một cảnh (scene) = một sub-composition PHỦ KÍN khung dọc 1080x1920, tự bố cục cả khung (ảnh + chữ + trang trí),
   không phải «ảnh nền + thẻ chữ đặt lên». Phong cách chỉ cung cấp token + cảnh; chuyển động dùng các hàm dưới đây.

   Viết một cảnh:
     <div id="root" data-composition-id="{{ID}}"> <div class="ck-stage"> … </div>
       <script> … CK.scene(root, biến, tl, function (s) { s.tl… ; s.at(0.2) = giây tính từ lúc cảnh «vào xong» }) … </script></div>
   s: { root, v (biến), tl, d (thời lượng nội dung), D (cả host), pre (giây chuyển cảnh), at(x), $(q), $$(q) }
*/
(function () {
  const W = 1080, H = 1920;
  const CK = { W, H, enters: {} };

  /* ---------- chữ ---------- */
  const esc = (s) => String(s == null ? "" : s);
  /* "A *B* C | D" → nút DOM; *…* = nhấn (.ck-em), | = xuống dòng */
  CK.rich = function (el, text) {
    el.textContent = "";
    esc(text).split("|").forEach((line, li) => {
      if (li) el.appendChild(document.createElement("br"));
      line.split("*").forEach((part, i) => {
        if (!part) return;
        if (i % 2) { const s = document.createElement("span"); s.className = "ck-em"; s.textContent = part; el.appendChild(s); }
        else el.appendChild(document.createTextNode(part));
      });
    });
    return el;
  };
  /* Tách chữ thành đơn vị có mặt nạ: by = "line" (theo |) · "word" · "char". Trả về mảng .ck-u để diễn hoạt.
     Mỗi đơn vị: <span class="ck-m"><span class="ck-u">…</span></span>; từ không bao giờ gãy giữa chừng. */
  CK.text = function (el, text, by) {
    by = by || "line"; el.textContent = ""; const units = [];
    el.setAttribute("data-ck-text", esc(text));                       /* chữ gốc – CK.applyTextFx tách lại theo hiệu ứng khác */
    if (CK._cur && CK._cur.indexOf(el) < 0) CK._cur.push(el);
    const unit = (txt, em, host) => {
      const m = document.createElement("span"); m.className = "ck-m" + (by === "line" ? " ck-m-line" : "");
      const u = document.createElement("span"); u.className = "ck-u" + (em ? " ck-em" : ""); u.textContent = txt;
      m.appendChild(u); host.appendChild(m); units.push(u); return u;
    };
    esc(text).split("|").forEach((line, li) => {
      if (by === "line") {
        const m = document.createElement("span"); m.className = "ck-m ck-m-line";
        const u = document.createElement("span"); u.className = "ck-u"; CK.rich(u, line.trim());
        m.appendChild(u); el.appendChild(m); units.push(u); return;
      }
      if (li) el.appendChild(document.createElement("br"));
      let em = false;
      line.split("*").forEach((part, pi) => {
        em = pi % 2 === 1;
        part.split(/(\s+)/).forEach((tok) => {
          if (!tok) return;
          if (/^\s+$/.test(tok)) { el.appendChild(document.createTextNode(" ")); return; }
          if (by === "word") unit(tok, em, el);
          else { const w = document.createElement("span"); w.className = "ck-w"; el.appendChild(w); Array.from(tok).forEach((c) => unit(c, em, w)); }
        });
      });
    });
    return units;
  };
  /* Thu cỡ chữ tới khi vừa (không bao giờ dưới minPx – thiếu chỗ thì cắt lời, không thu nhỏ hơn) */
  CK.fit = function (el, maxW, minPx, maxH) {
    let fs = parseFloat(getComputedStyle(el).fontSize), guard = 80;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u"));
    const wide = () => (units.length ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && el.offsetHeight > maxH + 1))) { fs = Math.max(minPx, fs * 0.95); el.style.fontSize = fs + "px"; }
    return fs;
  };
  CK.num = function (x, dec, group, dm) {
    const s = Number(x).toFixed(Math.max(0, dec | 0)); const p = s.split(".");
    const a = group ? p[0].replace(/\B(?=(\d{3})+(?!\d))/g, group) : p[0];
    return p[1] ? a + (dm || ",") + p[1] : a;
  };

  /* ---------- diễn hoạt (tl, đích, giây, tuỳ chọn) ---------- */
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  /* trồi lên từ sau mặt nạ – không mờ */
  CK.rise = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    tl.fromTo(els, { yPercent: o.from == null ? 130 : o.from }   /* 130: dấu chồng (Ễ, Ộ) không ló ra dưới mép che */, { yPercent: 0, duration: o.dur || 0.9, ease: o.ease || "expo.out", stagger: o.stagger == null ? 0.09 : o.stagger }, t);
    return t + (o.dur || 0.9) + (els.length - 1) * (o.stagger == null ? 0.09 : o.stagger);
  };
  /* hiện dần tại chỗ. Mặc định KHÔNG trồi lên (VIS-02: không «mờ rồi trồi lên») – chữ chính dùng rise / wipe / type / slam */
  CK.fade = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    tl.fromTo(els, { opacity: 0, y: o.y || 0 }, { opacity: o.to == null ? 1 : o.to, y: 0, duration: o.dur || 0.6, ease: o.ease || "power2.out", stagger: o.stagger || 0 }, t);
    return t + (o.dur || 0.6);
  };
  CK.pop = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    tl.fromTo(els, { scale: o.from == null ? 0.4 : o.from, opacity: 0, rotation: o.rot || 0 }, { scale: 1, opacity: 1, rotation: o.rotTo || 0, duration: o.dur || 0.5, ease: o.ease || "back.out(1.9)", stagger: o.stagger || 0.06 }, t);
    return t + (o.dur || 0.5);
  };
  /* đập xuống: to → đúng cỡ, có rung nhẹ */
  CK.slam = function (tl, el, t, o) {
    o = o || {};
    tl.fromTo(el, { scale: o.from || 2.4, opacity: 0 }, { scale: 1, opacity: 1, duration: o.dur || 0.34, ease: "expo.in" }, t);
    const t1 = t + (o.dur || 0.34);
    if (o.shake !== false) tl.fromTo(el, { x: -10 }, { x: 0, duration: 0.3, ease: "elastic.out(1.2, 0.3)" }, t1);
    return t1;
  };
  /* lộ bằng clip-path: dir = up|down|left|right|center-x|center-y */
  const INS = { up: ["inset(100% 0 0 0)", "inset(0% 0 0 0)"], down: ["inset(0 0 100% 0)", "inset(0 0 0% 0)"], left: ["inset(0 0 0 100%)", "inset(0 0 0 0%)"],
    right: ["inset(0 100% 0 0)", "inset(0 0% 0 0)"], "center-x": ["inset(0 50% 0 50%)", "inset(0 0% 0 0%)"], "center-y": ["inset(50% 0 50% 0)", "inset(0% 0 0% 0)"] };
  CK.wipe = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t; const p = INS[o.dir || "right"];
    tl.fromTo(els, { clipPath: p[0] }, { clipPath: p[1], duration: o.dur || 0.8, ease: o.ease || "power3.inOut", stagger: o.stagger || 0 }, t);
    return t + (o.dur || 0.8);
  };
  CK.grow = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t; const ax = o.axis === "y" ? "scaleY" : "scaleX";
    const from = { transformOrigin: o.origin || (o.axis === "y" ? "50% 100%" : "0% 50%") }; from[ax] = 0; const to = { duration: o.dur || 0.8, ease: o.ease || "power3.out", stagger: o.stagger || 0 }; to[ax] = 1;
    tl.fromTo(els, from, to, t); return t + (o.dur || 0.8);
  };
  /* nét SVG tự vẽ (path / line / circle…): cần pathLength="1" trên phần tử */
  CK.draw = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    /* Nét SVG: diễn hoạt THUỘC TÍNH stroke-dashoffset (GSAP làm tròn giá trị px của style → nét bật ra thay vì vẽ dần);
       pathLength = 1 để mọi nét dài «1»; dasharray «1 2» tránh chấm thừa ở đầu nét. */
    const svg = els.filter((e) => e.ownerSVGElement), other = els.filter((e) => !e.ownerSVGElement);
    svg.forEach((e) => { e.setAttribute("pathLength", "1"); e.setAttribute("stroke-dasharray", "1 2"); e.style.strokeDasharray = ""; e.style.strokeDashoffset = ""; });
    const tw = { duration: o.dur || 0.9, ease: o.ease || "power2.inOut", stagger: o.stagger || 0.08 };
    if (svg.length) tl.fromTo(svg, { attr: { "stroke-dashoffset": 1 } }, Object.assign({ attr: { "stroke-dashoffset": 0 } }, tw), t);
    if (other.length) { other.forEach((e) => { e.style.strokeDasharray = "1"; }); tl.fromTo(other, { strokeDashoffset: 1 }, Object.assign({ strokeDashoffset: 0 }, tw), t); }
    return t + (o.dur || 0.9);
  };
  /* gõ chữ: els = mảng .ck-u (CK.text … "char") */
  CK.type = function (tl, units, t, o) {
    o = o || {}; units = arr(units); const step = 1 / (o.cps || 22);
    units.forEach((u, i) => { tl.set(u, { opacity: 0 }, 0); tl.set(u, { opacity: 1 }, t + i * step); });
    return t + units.length * step;
  };
  CK.count = function (tl, el, from, to, t, dur, fmt) {
    const pr = { x: from }; fmt = fmt || ((x) => CK.num(Math.round(x), 0, "."));
    el.textContent = fmt(from);
    tl.to(pr, { x: to, duration: dur || 1.2, ease: "power2.out", onUpdate: () => { el.textContent = fmt(pr.x); } }, t);
  };
  CK.out = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return;
    tl.to(els, { opacity: 0, y: o.y || 0, duration: o.dur || 0.3, ease: "power2.in", stagger: o.stagger || 0 }, t);
  };
  /* trôi rất chậm suốt cảnh – để không có gì «đứng im» */
  CK.drift = function (tl, els, d, o) {
    o = o || {}; els = arr(els); if (!els.length) return;
    tl.fromTo(els, { x: o.x0 || 0, y: o.y0 || 0, scale: o.s0 || 1 }, { x: o.x || 0, y: o.y || 0, scale: o.s || 1, duration: d, ease: "sine.inOut" }, 0);
  };

  /* ---------- HIỆU ỨNG CHỮ CÓ TÊN (thư viện: looks/_kit/fx.json) ----------
     Mỗi cảnh tự có cách vào chữ của nó. Khi người dùng muốn đổi («cho chữ cảnh này gõ từng chữ»), ghi vào film.json
     `"fx": {"text": "go"}` – bộ dựng đưa thành biến fxText, và CK.scene thay cách vào của mọi chữ mà cảnh đã dựng bằng CK.text
     (giữ nguyên chữ, cỡ chữ, vị trí, thời điểm bắt đầu). Hiệu ứng tự «mặc» màu và phông của phong cách. */
  CK.fx = {
    troi: (tl, el, raw, t) => CK.rise(tl, CK.text(el, raw, "line"), t, { dur: 0.95, stagger: 0.14 }),
    "troi-tu": (tl, el, raw, t) => CK.rise(tl, CK.text(el, raw, "word"), t, { dur: 0.7, stagger: 0.07 }),
    quet: (tl, el, raw, t) => CK.wipe(tl, CK.text(el, raw, "line").map((u) => u.parentNode), t, { dir: "right", dur: 0.7, stagger: 0.16 }),
    hien: (tl, el, raw, t) => CK.fade(tl, CK.text(el, raw, "line"), t, { dur: 0.6, stagger: 0.14 }),
    gian: (tl, el, raw, t) => { const u = CK.text(el, raw, "line");
      tl.fromTo(u, { scaleX: 1.3, opacity: 0, transformOrigin: "50% 50%" }, { scaleX: 1, opacity: 1, duration: 0.9, ease: "expo.out", stagger: 0.14 }, t); },
    go: (tl, el, raw, t) => CK.type(tl, CK.text(el, raw, "char"), t, { cps: 26 }),
    roi: (tl, el, raw, t) => { const u = CK.text(el, raw, "line");
      tl.fromTo(u, { yPercent: -120, opacity: 0 }, { yPercent: 0, opacity: 1, duration: 0.3, ease: "steps(4)", stagger: 0.18 }, t); },
    bat: (tl, el, raw, t) => CK.pop(tl, CK.text(el, raw, "word"), t, { dur: 0.42, stagger: 0.07 }),
    dap: (tl, el, raw, t) => { CK.text(el, raw, "line").forEach((u, i) => CK.slam(tl, u, t + i * 0.2, { from: 2.2 })); },
    /* khối màu nhấn quét qua dòng, chữ lộ ra phía sau khối */
    khoi: (tl, el, raw, t) => { CK.text(el, raw, "line").forEach((u, i) => {
      const m = u.parentNode, blk = document.createElement("span"), at = t + i * 0.18;
      m.style.position = "relative"; blk.setAttribute("data-layout-ignore", "");
      blk.style.cssText = "position:absolute;left:0;right:0;top:0.3em;bottom:0.16em;background:var(--ck-accent-light, var(--ck-accent, #888));pointer-events:none";
      m.appendChild(blk);
      tl.set(u, { opacity: 0 }, 0);
      tl.fromTo(blk, { scaleX: 0, transformOrigin: "0% 50%" }, { scaleX: 1, duration: 0.3, ease: "power3.in" }, at);
      tl.set(u, { opacity: 1 }, at + 0.3);
      tl.fromTo(blk, { scaleX: 1, transformOrigin: "100% 50%" }, { scaleX: 0, duration: 0.34, ease: "power3.out", immediateRender: false }, at + 0.32);
    }); },
    /* từng dòng lật lên như bảng lật */
    lat: (tl, el, raw, t) => { const u = CK.text(el, raw, "line");
      tl.fromTo(u, { rotationX: -92, opacity: 0, transformPerspective: 700, transformOrigin: "50% 100%" }, { rotationX: 0, opacity: 1, duration: 0.55, ease: "power3.out", stagger: 0.16 }, t); },
    /* từng chữ cái nhô lên nối nhau thành sóng */
    song: (tl, el, raw, t) => { const u = CK.text(el, raw, "char");
      tl.fromTo(u, { yPercent: 70, opacity: 0 }, { yPercent: 0, opacity: 1, duration: 0.42, ease: "back.out(1.7)", stagger: 0.028 }, t); },
    /* chữ cái nhảy loạn rồi «giải mã» về đúng chữ (tất định: ký tự tạm tính từ vị trí và tiến độ) */
    "giai-ma": (tl, el, raw, t) => { const u = CK.text(el, raw, "char"), POOL = "ABCDEGHIKLMNOPQRSTUVXY", n = u.length || 1;
      const real = u.map((x) => x.textContent), pr = { p: 0 }, dur = Math.min(1.1, 0.45 + n * 0.02);
      const paint = () => { u.forEach((x, i) => { const edge = pr.p * (n + 6) - 6;
        if (i <= edge) x.textContent = real[i];
        else { const c = POOL[(i * 7 + Math.floor(pr.p * 31)) % POOL.length]; x.textContent = real[i] === real[i].toLowerCase() ? c.toLowerCase() : c; } }); };
      tl.set(u, { opacity: 0 }, 0); tl.set(u, { opacity: 1 }, t);
      tl.fromTo(pr, { p: 0 }, { p: 1, duration: dur, ease: "none", onUpdate: paint }, t); },
  };
  CK.applyTextFx = function (s, name) {
    const fx = CK.fx[name]; if (!fx) return;
    (s._texts || []).forEach((el) => {
      const raw = el.getAttribute("data-ck-text"); if (raw == null) return;
      const mine = s.tl.getChildren(true, true, false).filter((tw) => (tw.targets ? tw.targets() : []).some((x) => x === el || (x && x.nodeType === 1 && el.contains(x))));
      if (!mine.length) return;
      const t0 = Math.min.apply(null, mine.map((tw) => tw.startTime()));
      mine.forEach((tw) => tw.kill());
      gsap.set(el, { clearProps: "transform,opacity,clipPath" });
      fx(s.tl, el, raw, t0);
    });
  };

  /* ---------- ảnh / clip: tâm khung + chuyển động máy ---------- */
  /* .ck-photo[data-fx][data-fy][data-move][data-amt] > .ck-cam > img.ck-img | video.ck-vid
     move: in | out | panL | panR | rise | fall | still. Chạy suốt host (kể cả lúc chuyển cảnh). */
  CK.media = function (s) {
    s.$$(".ck-photo").forEach((ph) => {
      const cam = ph.querySelector(".ck-cam"), m = ph.querySelector(".ck-img, .ck-vid"); if (!cam || !m) return;
      const fx = ph.dataset.fx == null ? 50 : Number(ph.dataset.fx), fy = ph.dataset.fy == null ? 50 : Number(ph.dataset.fy);
      const k = Number(ph.dataset.amt) || 1, mv = ph.dataset.move || "in", d = s.D;
      m.style.objectPosition = fx + "% " + fy + "%"; cam.style.transformOrigin = fx + "% " + fy + "%";
      const tl = s.tl;
      if (mv === "in") tl.fromTo(cam, { scale: 1.0 }, { scale: 1 + 0.09 * k, duration: d, ease: "sine.inOut" }, 0);
      else if (mv === "out") tl.fromTo(cam, { scale: 1 + 0.1 * k }, { scale: 1.0, duration: d, ease: "sine.inOut" }, 0);
      else if (mv === "panL" || mv === "panR") { const p = 4.5 * k; tl.fromTo(cam, { scale: 1.12, xPercent: mv === "panL" ? p : -p }, { scale: 1.12, xPercent: mv === "panL" ? -p : p, duration: d, ease: "sine.inOut" }, 0); }
      else if (mv === "rise" || mv === "fall") { const p = 3.5 * k; tl.fromTo(cam, { scale: 1.12, yPercent: mv === "rise" ? p : -p }, { scale: 1.12, yPercent: mv === "rise" ? -p : p, duration: d, ease: "sine.inOut" }, 0); }
      else tl.set(cam, { scale: 1 }, 0);
    });
  };

  /* ---------- vào cảnh (chuyển cảnh do cảnh MỚI tự vẽ trong [0, pre]) ---------- */
  CK.enters.cut = function () {};
  CK.enters.dissolve = function (s, st) { s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: s.pre, ease: "sine.inOut" }, 0); };
  ["up", "down", "left", "right", "center-x", "center-y"].forEach((dir) => {
    CK.enters["wipe-" + dir] = function (s, st) { s.tl.fromTo(st, { clipPath: INS[dir][0] }, { clipPath: INS[dir][1], duration: s.pre, ease: "power3.inOut" }, 0); };
  });
  CK.enters.iris = function (s, st) { s.tl.fromTo(st, { clipPath: "circle(0% at 50% 46%)" }, { clipPath: "circle(120% at 50% 46%)", duration: s.pre, ease: "power2.inOut" }, 0); };
  CK.enters["slide-up"] = function (s, st) { s.tl.fromTo(st, { yPercent: 100 }, { yPercent: 0, duration: s.pre, ease: "expo.out" }, 0); };
  CK.enters["slide-left"] = function (s, st) { s.tl.fromTo(st, { xPercent: 100 }, { xPercent: 0, duration: s.pre, ease: "expo.out" }, 0); };
  CK.enters.zoom = function (s, st) { s.tl.fromTo(st, { scale: 1.35, opacity: 0 }, { scale: 1, opacity: 1, duration: s.pre, ease: "expo.out" }, 0); };
  CK.enters.flash = function (s, st) {
    const f = document.createElement("div"); f.className = "ck-flash"; f.setAttribute("data-layout-ignore", ""); s.root.appendChild(f);
    s.tl.fromTo(f, { opacity: 1 }, { opacity: 0, duration: Math.max(0.25, s.pre * 2), ease: "power2.out" }, 0);
    s.tl.fromTo(st, { scale: 1.08 }, { scale: 1, duration: 0.5, ease: "power3.out" }, 0);
  };
  CK.enter = function (s) {
    const st = s.$(".ck-stage") || s.root; const kind = s.v.in || "cut";
    if (s.pre <= 0 && kind !== "flash") return;
    (CK.enters[kind] || CK.enters.dissolve)(s, st);
  };

  /* ---------- khung cảnh ---------- */
  /* Gọi từ script NỘI TUYẾN của cảnh – cảnh tự tạo timeline và tự đăng ký (HyperFrames bọc script của từng cảnh trong
     `window` / `document` / `gsap` riêng: biến, root và sổ timeline theo từng cảnh – mã trong kit.js không tự thấy chúng):
       (function () {
         const tl = gsap.timeline({ paused: true });
         CK.scene(document.getElementById("root"), window.__hyperframes.getVariables(), tl, function (s) { … });
         window.__timelines["{{ID}}"] = tl;
       })();                                                                                                              */
  CK.scene = function (root, vars, tl, fn) {
    const v = vars || {};
    const D = Number(v.dur) || 3, pre = Math.max(0, Number(v.pre) || 0);
    const s = { root, v, tl, D, pre, d: D - pre, at: (x) => Math.max(0, pre + (Number(x) || 0)),
      $: (q) => root.querySelector(q), $$: (q) => Array.from(root.querySelectorAll(q)) };
    /* chữ có data-t="tên biến" được điền sẵn (CK.rich) – cảnh nào muốn tách đơn vị thì tự gọi CK.text */
    s.$$("[data-t]").forEach((el) => { const val = v[el.dataset.t]; if (val == null || val === "") el.classList.add("ck-empty"); else CK.rich(el, val); });
    try {
      CK.media(s);
      CK.enter(s);
      s._texts = []; CK._cur = s._texts; CK._fxNow = v.fxText ? String(v.fxText) : "";
      fn(s);
      CK._cur = null; CK._fxNow = "";
      if (v.fxText) CK.applyTextFx(s, String(v.fxText));
      /* ảnh vào / đặt xuống theo tên (looks/_kit/fx/photo.js, landing.js) – chỉ khi film.json yêu cầu; tuỳ chọn là JSON trong fxPhotoOpts / fxLandOpts */
      const opts = (x) => { try { return x ? JSON.parse(String(x)) : {}; } catch (e) { return {}; } };
      if (v.fxPhoto && CK.applyPhotoFx) CK.applyPhotoFx(s, String(v.fxPhoto), opts(v.fxPhotoOpts));
      if (v.fxLand && CK.applyLanding) CK.applyLanding(s, String(v.fxLand), opts(v.fxLandOpts));
      if (v.fxAccent && CK.applyAccent) CK.applyAccent(s, String(v.fxAccent), v.fxWords, v.fxEnergy);   /* dấu nhấn trên từ *nhấn* – chỉ khi film.json yêu cầu */
    } catch (err) {                     /* lỗi trong cảnh phải NHÌN THẤY được trên khung, không im lặng thành khung đen */
      const box = document.createElement("div");
      box.style.cssText = "position:absolute;left:40px;top:200px;width:1000px;z-index:99;background:#b00020;color:#fff;font:600 30px/1.3 monospace;padding:24px;white-space:pre-wrap";
      box.textContent = "LỖI CẢNH " + root.getAttribute("data-composition-id") + ":\n" + (err && err.stack || err);
      root.appendChild(box);
    }
    tl.to({}, { duration: D }, 0);
    return tl;
  };

  /* ---------- ĐỒ NGHỀ dùng chung (fx-library-plan bước 1) ----------
     Một bản cho mọi phong cách MỚI – đừng chép bản riêng vào look.js. Chỉ thêm: không hàm CK.* cũ nào đổi hành vi
     (CK.fit, CK.count, CK.num giữ nguyên). Phong cách đã xong giữ bản riêng của chúng. */
  const docOf = (n) => (n && n.ownerDocument) || (typeof document !== "undefined" ? document : null);
  const cssOf = (el) => ((el.ownerDocument && el.ownerDocument.defaultView) || window).getComputedStyle(el);

  /* CK.el(host, css, cls, tag) – phần tử trang trí (mặc định div, data-layout-ignore) gắn vào host, tạo bằng host.ownerDocument.
     CK.svg(host, tag, attrs) – nút SVG có thuộc tính; host = null thì chỉ tạo. Gốc: nhat-ky/look.js div / svgEl (thứ tự (host, css, cls) của đa số). */
  CK.el = function (host, css, cls, tag) {
    const e = docOf(host).createElement(tag || "div"); e.setAttribute("data-layout-ignore", "");
    if (cls) e.className = cls; if (css) e.style.cssText = css; if (host) host.appendChild(e); return e;
  };
  CK.svg = function (host, tag, attrs) {
    const e = docOf(host).createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attrs || {}).forEach((k) => e.setAttribute(k, attrs[k])); if (host) host.appendChild(e); return e;
  };

  /* CK.ready(s, fn, {fonts, probe, after}) – chạy bố cục fn ngay; nếu phông còn đang nạp thì chạy lại MỘT lần khi nạp xong (chỉ khi
     cảnh đang được bày ra). fonts = danh sách «800 80px "X Sans"» để nạp sớm + kiểm; after = móc chạy sau mỗi lần bố cục. Gốc: vung-chai VC.ready + móc của thiep-mung TM.ready. */
  CK.ready = function (s, fn, o) {
    o = o || {}; const doc = docOf(s && s.root), fs = doc && doc.fonts, probe = o.probe || "ẪỘỮ ế 0123", list = o.fonts || null;
    const run = function () { fn(); if (o.after) o.after(); };
    if (fs && list) { try { list.forEach((f) => fs.load(f, probe)); } catch (e) { /* bỏ qua */ } }
    run();
    try {
      if (!fs) return;
      const ok = list ? list.every((f) => fs.check(f, probe)) : fs.status !== "loading";
      if (!ok) fs.ready.then(function () { if (s.root && s.root.getClientRects().length) run(); });
    } catch (e) { /* không có FontFaceSet – bỏ qua */ }
  };

  /* --- vừa khung --- */
  const lineUnits = (el) => Array.from(el.querySelectorAll(".ck-m-line > .ck-u"));
  const widest = (el) => { const u = lineUnits(el); return u.length ? Math.max.apply(null, u.map((x) => x.offsetWidth)) : el.scrollWidth; };
  const rawLines = (el) => String(el.getAttribute("data-ck-text") || el.textContent || "").split("|").length;
  /* thu cỡ (gọi lại được): rộng = dòng rộng nhất; cao = số dòng × line-height (không tính đệm mặt nạ) – số dòng đếm từ chữ gốc khi
     một hiệu ứng chữ đã tách lại theo từ / chữ cái (phim-nhua PN.fit) */
  const shrinkBox = function (el, w, min, h, start) {
    if (!el.getClientRects().length) return 0;
    el.style.fontSize = start ? start + "px" : ""; const cs = cssOf(el); let fs = parseFloat(cs.fontSize), g = 90;
    const ratio = (parseFloat(cs.lineHeight) || fs * 1.1) / fs, n = lineUnits(el).length || rawLines(el);
    while (g-- > 0 && fs > min && (widest(el) > w + 1 || (h && fs * n * ratio > h + 1))) { fs = Math.max(min, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  /* ngắt đôi dòng rộng nhất (đo thật; không đo được thì theo số ký tự) ở khoảng trắng cân nhất, giữ cặp *nhấn* (ho-so splitWorst) */
  CK._splitWorst = function (raw, widths, w) {
    const parts = raw.split("|"); let worst = -1, best = -1, bd = 1e9, top = w + 1;
    const plain = (x) => x.replace(/\*/g, "").length;
    if (widths && widths.length === parts.length) widths.forEach((x, i) => { if (x > top) { top = x; worst = i; } });
    else { top = -1; parts.forEach((p, i) => { if (plain(p) > top) { top = plain(p); worst = i; } }); }
    if (worst < 0) return null;
    const line = parts[worst].trim();
    for (let i = 1; i < line.length - 1; i++) if (line[i] === " ") { const d = Math.abs(plain(line.slice(0, i)) - plain(line.slice(i + 1))); if (d < bd) { bd = d; best = i; } }
    if (best < 0) return null;
    let a = line.slice(0, best), b = line.slice(best + 1);
    if ((a.split("*").length - 1) % 2) { a += "*"; b = "*" + b; }               /* ngắt giữa một cụm nhấn: đóng rồi mở lại */
    parts[worst] = a + "|" + b; return parts.join("|");
  };
  /* CK.fitBox(el, {w, h, min, start, pref, wrap, by, splits}) – chữ dựng bằng CK.text vừa hộp w × h: thu cỡ; dòng nào ở cỡ sàn vẫn quá rộng
     thì ngắt đôi và dựng lại. pref = «ngắt dòng trước khi nhỏ hơn pref px» (giữ chữ to). Trả về mảng đơn vị MỚI (.fs = cỡ cuối) – gọi TRƯỚC khi thêm tween.
     Gốc: đo của phim-nhua PN.fit, ngắt của vung-chai VC.wrap / ho-so, pref của trung-thu TT.wrap / thu-cung, giữ sổ CK._cur như sale-lon. CK.fit cũ không đổi. */
  CK.fitBox = function (el, o) {
    o = o || {}; const w = o.w || W, min = o.min || 28, h = o.h || 0, start = o.start || 0, by = o.by || "line";
    let raw = o.text != null ? String(o.text) : (el.getAttribute("data-ck-text") || "");
    const units = () => (by === "line" ? lineUnits(el) : Array.from(el.querySelectorAll(".ck-u")));
    const build = function (r) {          /* dựng lại nhưng không ghi thêm el vào sổ hiệu ứng chữ nếu trước đó nó không có trong sổ */
      const keep = CK._cur, had = keep && keep.indexOf(el) >= 0; if (!had) CK._cur = null;
      CK.text(el, r, by); CK._cur = keep;
    };
    if (o.text != null) build(raw);
    let fs = 0;
    const phase = function (floor, hh) {
      fs = shrinkBox(el, w, floor, hh, start); let g = o.splits || 3;
      while (o.wrap !== false && fs && g-- > 0 && widest(el) > w + 1) {
        const lu = lineUnits(el), nr = CK._splitWorst(raw, lu.length ? lu.map((u) => u.offsetWidth) : null, w); if (!nr) break;
        raw = nr; build(raw); fs = shrinkBox(el, w, floor, hh, start);
      }
    };
    if (o.pref && o.pref > min) phase(o.pref, 0);
    phase(min, h);
    const out = units(); out.fs = fs; return out;
  };
  /* CK.fitLine(el, maxW, minPx, startPx) – MỘT dòng chữ thường (không tách đơn vị): đo bề rộng chữ (nowrap + max-content), thu cỡ tới khi vừa;
     tới minPx vẫn dài hơn thì cho xuống dòng trong đúng bề rộng maxW. Không bao giờ tràn, không nhỏ hơn minPx. Gốc: nhat-ky NK.fit1 + thiep-mung TM.shrink (trả lại width). */
  CK.fitLine = function (el, maxW, minPx, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    const prev = el.style.width; minPx = minPx || 28;
    el.style.fontSize = startPx ? startPx + "px" : ""; el.style.whiteSpace = "nowrap"; el.style.width = "max-content"; el.style.maxWidth = "none";
    let fs = parseFloat(cssOf(el).fontSize), g = 90;
    while (g-- > 0 && fs > minPx && el.offsetWidth > maxW + 1) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    if (el.offsetWidth > maxW + 1) { el.style.whiteSpace = "normal"; el.style.width = maxW + "px"; } else el.style.width = prev;
    return fs;
  };

  /* --- con số --- */
  const END = "(?=$|[\\s.,;:!?/)%])";             /* \b không dùng được sau chữ có dấu («tỷ») */
  const UNITS = [[new RegExp("^(tỷ|tỉ|ty)" + END, "i"), 1e9], [new RegExp("^(triệu|tr)" + END, "i"), 1e6], [new RegExp("^(nghìn|ngàn|k)" + END, "i"), 1e3]];
  /* CK.parseNum(v, {dec}) – đọc số người dùng viết, GIỮ cách viết: «1.250» · «4,8» · «12.500,5» · «2.5» · «1,250,000» · «+12%» · «−3,5 %» · «$40» · «2,1 triệu» · số JSON.
     → {ok, to (có dấu), abs, dec, grp, dm, pre, sign, num, suf, unit, mult, amount, final}; final = nguyên văn. Gốc: so-lieu SL.val (+ số JSON của VC.num, đơn vị của chung-tay CT.amount, dec ép của net-so). */
  CK.parseNum = function (v, o) {
    o = o || {}; const raw = String(v == null ? "" : v).trim(); let p;
    const bad = { ok: false, final: raw, pre: "", sign: "", num: raw, suf: "", unit: "", mult: 1, neg: false, to: 0, abs: 0, amount: 0, dec: 0, grp: "", dm: "," };
    if (typeof v === "number") {
      if (!isFinite(v)) return bad;
      const dec = (String(Math.abs(v)).split(".")[1] || "").length, s = CK.num(Math.abs(v), dec, ".", ",");
      p = { pre: "", sign: v < 0 ? "-" : "", n: s, suf: "", to: Math.abs(v), dec, grp: ".", dm: "," };
    } else {
      const m = raw.match(/^([^\d+\-−]*?\s*)([+\-−]?)\s*(\d[\d.,]*)(.*)$/); if (!m) return bad;
      const n = m[3]; let to, dec = 0, grp = "", dm = ",", k;
      if ((k = n.match(/^(\d{1,3}(?:\.\d{3})+)(?:,(\d+))?$/))) { to = parseFloat(k[1].replace(/\./g, "") + (k[2] ? "." + k[2] : "")); dec = (k[2] || "").length; grp = "."; }
      else if ((k = n.match(/^(\d{1,3}(?:,\d{3})+)(?:\.(\d+))?$/)) && n.split(",").length > 2) { to = parseFloat(k[1].replace(/,/g, "") + (k[2] ? "." + k[2] : "")); dec = (k[2] || "").length; grp = ","; dm = "."; }
      else if ((k = n.match(/^(\d+),(\d+)$/))) { to = parseFloat(k[1] + "." + k[2]); dec = k[2].length; }
      else if ((k = n.match(/^(\d+)\.(\d{1,2})$/))) { to = parseFloat(n); dec = k[2].length; dm = "."; }
      else if (/^\d+$/.test(n)) to = parseFloat(n);
      else return bad;
      if (/^\s*[/:x×\-–]\s*\d/.test(m[4])) return bad;            /* «24/7», «8:30», «2-3», «3x4»: không phải MỘT số – hiện nguyên văn */
      p = { pre: m[1], sign: m[2], n, suf: m[4], to, dec, grp, dm };
    }
    if (o.dec != null && o.dec !== "" && !isNaN(Number(o.dec))) p.dec = Math.max(0, Number(o.dec) | 0);
    const neg = p.sign === "-" || p.sign === "−", u = UNITS.find((x) => x[0].test(p.suf.trim())), mult = u ? u[1] : 1;
    const signed = neg ? -p.to : p.to;
    return { ok: true, to: signed, abs: p.to, dec: p.dec, grp: p.grp, dm: p.dm, pre: p.pre, sign: p.sign, num: p.sign + p.n, suf: p.suf,
      unit: u ? p.suf.trim().match(u[0])[0] : "", mult, amount: signed * mult, neg, final: typeof v === "number" ? p.sign + p.n : raw };
  };
  /* CK.fmtNum(p, x) – phần SỐ của x viết theo kiểu của p (ngăn nghìn, số lẻ, dấu +/−/− của người viết). CK.fmtVal(p, x) = tiền tố + số + hậu tố.
     Gốc: so-lieu SL.fmtNum / SL.fmt. */
  CK.fmtNum = function (p, x) {
    const s = CK.num(Math.abs(x), p.dec, p.grp, p.dm);
    return (x < 0 ? (p.sign === "−" ? "−" : "-") : (p.sign === "+" ? "+" : "")) + s;
  };
  CK.fmtVal = function (p, x) { return (p.pre || "") + CK.fmtNum(p, x) + (p.suf || ""); };
  /* CK.countTo(tl, el, giá trị, t, {dur, ease, from, part}) – số đếm từ «from» (0) tới giá trị, viết đúng kiểu người dùng; xong thì hiện ĐÚNG chuỗi gốc.
     part = "num" → el chỉ nhận phần số (tiền tố / hậu tố đặt ở phần tử riêng). Trả về kết quả CK.parseNum. Gốc: so-lieu SL.count; CK.count cũ giữ nguyên. */
  CK.countTo = function (tl, el, v, t, o) {
    o = o || {}; const p = v && typeof v === "object" && "ok" in v ? v : CK.parseNum(v);
    const only = o.part === "num", done = p.ok ? (only ? p.num : p.final) : p.final;
    el.textContent = done; if (!p.ok) return p;
    const f = Number(o.from) || 0; if (f === p.to) return p;
    const show = (x) => (only ? CK.fmtNum(p, x) : CK.fmtVal(p, x));
    el.textContent = show(f);
    const pr = { x: f };
    tl.fromTo(pr, { x: f }, { x: p.to, duration: o.dur || 1.2, ease: o.ease || "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? done : show(pr.x); } }, t);
    return p;
  };

  /* --- danh sách / mốc thời gian --- */
  /* CK.list(chuỗi) – MỘT luật: có «;» thì tách theo «;», không thì theo «|»; bỏ khoảng trắng và mục rỗng; mảng thì giữ (chỉ cắt khoảng trắng).
     Dấu «,» KHÔNG bao giờ tách (để «4,8» hay «Hà Nội, Huế» nguyên vẹn). Gốc: vung-chai VC.list (luật của đa số phong cách). */
  CK.list = function (v) {
    if (Array.isArray(v)) return v.map((x) => String(x == null ? "" : x).trim()).filter(Boolean);
    const s = String(v == null ? "" : v);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  /* CK.times(chuỗi, n, t0, gap) – n mốc giây: mốc thứ i lấy từ chuỗi nếu có, thiếu thì t0 + i·gap (luật của 19 phong cách – KHÔNG nối tiếp mốc trước).
     Tách theo «;» / «|» (khi đó «1,4» = 1.4 kiểu Việt); chuỗi không có «;» «|» thì tách theo «,» như bản cũ. Gốc: vung-chai VC.times. */
  CK.times = function (v, n, t0, gap) {
    t0 = Number(t0) || 0; gap = gap == null ? 0.5 : Number(gap);
    const s = Array.isArray(v) ? v.join(";") : String(v == null ? "" : v);
    const parts = /[;|]/.test(s) ? s.split(/[;|]/).map((x) => x.trim().replace(",", ".")) : s.split(",");
    const given = parts.map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };

  /* --- ngẫu nhiên có hạt giống --- */
  /* CK.rng(seed) → hàm trả số [0, 1) – cùng hạt giống thì cùng dãy (tất định; không bao giờ dùng Math.random).
     mulberry32, gốc: giang-sinh GS.rng (giống thiep-mung TM.rng, dap-hop DH.rng). */
  CK.rng = function (seed) {
    let a = (seed >>> 0) || 1;
    return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  };

  /* --- sắc độ từ màu nhấn (VIS-07) --- */
  const hex3 = function (v) {
    let h = String(v == null ? "" : v).trim().replace(/^#/, "");
    if (/^[0-9a-f]{3,4}$/i.test(h)) h = h.split("").map((c) => c + c).join("");
    return /^[0-9a-f]{6}([0-9a-f]{2})?$/i.test(h) ? [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)) : null;
  };
  const lum = (c) => { const f = (x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  CK.contrast = function (a, b) { a = Array.isArray(a) ? a : hex3(a); b = Array.isArray(b) ? b : hex3(b); if (!a || !b) return 0; const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const mixC = (a, b, k) => a.map((x, i) => Math.round(x + (b[i] - x) * k));
  const toHex = (c) => "#" + c.map((x) => ("0" + x.toString(16)).slice(-2)).join("");
  const toward = (acc, to, on, min) => { let k = 0, c = acc; while (k < 1 && CK.contrast(c, on) < min) { k += 0.03; c = mixC(acc, to, k); } return c; };
  /* CK.tones(accent, {paper, ink, set}) → {accent, on (chữ trên nền nhấn: #ffffff/#000000), onPaper (nhấn đạt 4,5:1 trên giấy), onInk (đạt 4,6:1 trên mực)};
     accent bỏ trống thì đọc --ck-accent (và --ck-paper / --ck-ink); set = phần tử nhận --ck-on-accent / --ck-accent-paper / --ck-accent-ink. Gốc: gon GN.tones. */
  CK.tones = function (accent, o) {
    o = o || {}; let host = o.set || null, cs = null;
    try { if (accent == null || o.paper == null || o.ink == null) cs = cssOf(host || docOf(null).documentElement); } catch (e) { cs = null; }
    const read = (name) => (cs ? cs.getPropertyValue(name) : "");
    const acc = hex3(accent != null ? accent : read("--ck-accent")); if (!acc) return null;
    const paper = hex3(o.paper != null ? o.paper : read("--ck-paper")) || [244, 243, 238], ink = hex3(o.ink != null ? o.ink : read("--ck-ink")) || [17, 17, 17];
    const r = { accent: toHex(acc), on: CK.contrast(acc, [255, 255, 255]) >= CK.contrast(acc, [0, 0, 0]) ? "#ffffff" : "#000000",
      onPaper: toHex(toward(acc, [0, 0, 0], paper, 4.5)), onInk: toHex(toward(acc, [255, 255, 255], ink, 4.6)) };
    if (host) { host.style.setProperty("--ck-on-accent", r.on); host.style.setProperty("--ck-accent-paper", r.onPaper); host.style.setProperty("--ck-accent-ink", r.onInk); }
    return r;
  };

  /* ---------- DẤU NHẤN CÓ TÊN trên từ *nhấn* (fx-library-plan bước 2.1; looks/_kit/fx.json › accent) ----------
     film.json `"fx": {"accent": "<id>"}` → bộ dựng đưa thành biến fxAccent (+ fxWords = mốc lời đọc trong cảnh, fxEnergy = năng
     lượng phong cách) → CK.scene gọi CK.applyAccent SAU khi cảnh dựng chữ và sau hiệu ứng chữ. Đích: mọi .ck-em của chữ dựng bằng
     CK.text (s._texts). Màu chỉ từ --ck-* (nhấn / chữ / nền), tương phản đo bằng CK.contrast; cỡ theo HÌNH CHỮ THẬT của từ (đo bằng
     canvas: chân chữ, đỉnh dấu, đuôi chữ) và khoảng trống tới chữ bên cạnh – nét không cắt qua chữ khác. Dựng lại khi phông nạp xong.
     Hình dáng nét: nguoi-ke NK.ring / NK.under / NK.strike / NK.arrow; đo và dựng lại: lop-hoc LH.marks, trang-sach TS.under.
     Mỗi từ được đánh dấu đúng lúc được đọc (fxWords) – không có mốc lời thì ngay sau khi dòng chữ đã vào xong. */
  const rgbOf = function (c) {
    const h = hex3(c); if (h) return h;
    const m = String(c || "").match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+%?))?/);
    if (!m) return null; if (m[4] != null && parseFloat(m[4]) / (m[4].indexOf("%") > 0 ? 100 : 1) < 0.95) return null;   /* trong suốt / mờ: không phải nền đặc */
    return [Number(m[1]), Number(m[2]), Number(m[3])].map((x) => Math.round(x));
  };
  const accNorm = (t) => String(t || "").normalize("NFC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
  const accHash = (t) => { let h = 2166136261; for (const ch of String(t)) { h ^= ch.codePointAt(0); h = Math.imul(h, 16777619); } return h >>> 0; };
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const ptsD = (pts) => pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ");
  /* đo hình chữ thật bằng canvas: fa/fd = khung phông (vị trí chân chữ trong hộp), asc/desc = mực thật của chuỗi (gồm dấu chồng) */
  let accCv = null;
  const inkOf = function (e, text) {
    const cs = cssOf(e), fs = parseFloat(cs.fontSize) || 80;
    try {
      if (!accCv) accCv = docOf(e).createElement("canvas").getContext("2d");
      accCv.font = [cs.fontStyle, cs.fontWeight, cs.fontSize, cs.fontFamily].join(" ");
      if ("letterSpacing" in accCv) accCv.letterSpacing = cs.letterSpacing === "normal" ? "0px" : cs.letterSpacing;
      const m = accCv.measureText(text), sp = accCv.measureText(" ");
      if (m.fontBoundingBoxAscent > 0) return { fs: fs, fa: m.fontBoundingBoxAscent, fd: m.fontBoundingBoxDescent, asc: m.actualBoundingBoxAscent, desc: m.actualBoundingBoxDescent,
        l: m.actualBoundingBoxLeft, r: m.actualBoundingBoxRight, w: m.width, sp: sp.width };
    } catch (err) { /* không có canvas – ước lượng */ }
    return { fs: fs, fa: fs * 0.9, fd: fs * 0.22, asc: fs * 0.92, desc: fs * 0.22, l: 0, r: 0, w: 0, sp: fs * 0.25 };
  };
  /* vị trí trong host KHÔNG tính transform (chữ đang trồi lên vẫn đo đúng chỗ cuối) – NK.box / LH.rect / TS.offIn */
  const boxIn = function (e, host) {
    let x = 0, y = 0, n = e, g = 24;
    while (n && n !== host && g-- > 0) { x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; }
    if (n !== host) {
      const a = e.getBoundingClientRect(), b = host.getBoundingClientRect(), k = host.offsetWidth ? b.width / host.offsetWidth : 1;
      return { x: (a.left - b.left) / k, y: (a.top - b.top) / k, w: e.offsetWidth, h: e.offsetHeight };
    }
    return { x: x, y: y, w: e.offsetWidth, h: e.offsetHeight };
  };
  /* hộp + mực của một phần tử chữ: base = đường chân chữ; top / bot = đỉnh dấu / đáy đuôi chữ; l / r = mép mực (chữ nghiêng tràn hộp) */
  const glyphBox = function (e, host, text) {
    const b = boxIn(e, host), m = inkOf(e, text == null ? e.textContent : text), base = b.y + (b.h - (m.fa + m.fd)) / 2 + m.fa;
    return { x: b.x, y: b.y, w: b.w, h: b.h, fs: m.fs, base: base, top: base - m.asc, bot: base + m.desc, l: b.x - Math.max(0, m.l), r: b.x + Math.max(b.w, m.r), sp: m.sp };
  };
  /* các cụm nhấn của một khối chữ: mỗi cụm = các .ck-em liền nhau (theo đơn vị .ck-u), tách theo dòng */
  const accRuns = function (el, host) {
    const units = Array.from(el.querySelectorAll(".ck-u, .ck-em")), runs = []; let cur = null, prev = null;
    units.forEach(function (u) {
      const em = u.classList.contains("ck-em"), unit = u.classList.contains("ck-u");
      if (!em) { if (!u.querySelector(".ck-em")) cur = null; return; }
      if (!u.getClientRects().length) return;
      const g = glyphBox(u, host), fs = g.fs;
      /* chế độ "line": mỗi .ck-em (span trong dòng) là một cụm; chế độ "word" / "char": các đơn vị nhấn liền nhau là một cụm */
      if (!unit || !cur) { cur = { els: [u], text: u.textContent, fs: fs, parts: [Object.assign({ els: [u] }, g)] }; runs.push(cur); prev = u; return; }
      const last = cur.parts[cur.parts.length - 1], sameWord = prev && prev.parentNode === u.parentNode && u.parentNode.classList.contains("ck-w");
      if (Math.abs(g.base - last.base) < fs * 0.5) {
        last.w = Math.max(last.w, g.x + g.w - last.x); last.r = Math.max(last.r, g.r); last.top = Math.min(last.top, g.top); last.bot = Math.max(last.bot, g.bot); last.els.push(u);
      } else cur.parts.push(Object.assign({ els: [u] }, g));
      cur.els.push(u); cur.text += (sameWord ? "" : " ") + u.textContent; prev = u;
    });
    return runs;
  };
  /* khoảng trống quanh mực của một đoạn nhấn: gl / gr = tới chữ cùng dòng, gu / gd = tới mực của dòng trên / dưới (Infinity = không có chữ) */
  const gapsOf = function (host, run, p) {
    const doc = docOf(host), out = { gl: Infinity, gr: Infinity, gu: Infinity, gd: Infinity }, fs = p.fs;
    Array.from(host.querySelectorAll(".ck-u")).forEach(function (o) {
      if (run.els.indexOf(o) >= 0 || !o.getClientRects().length) return;
      const inside = run.els.some((e) => o.contains(e));
      const g = glyphBox(o, host);
      if (inside) {                                   /* dòng chứa từ nhấn: chữ trước / sau từ trong cùng dòng */
        const e0 = p.els[0], e1 = p.els[p.els.length - 1];
        try {
          const r1 = doc.createRange(); r1.setStart(o, 0); r1.setEndBefore(e0); const before = r1.toString();
          const r2 = doc.createRange(); r2.setStartAfter(e1); r2.setEnd(o, o.childNodes.length); const after = r2.toString();
          if (/\S/.test(before)) out.gl = Math.min(out.gl, (before.length - before.replace(/\s+$/, "").length) * p.sp);
          if (/\S/.test(after)) out.gr = Math.min(out.gr, (after.length - after.replace(/^\s+/, "").length) * p.sp);
        } catch (err) { out.gl = Math.min(out.gl, p.sp); out.gr = Math.min(out.gr, p.sp); }
        return;
      }
      if (Math.abs(g.base - p.base) < fs * 0.5) {     /* cùng dòng (chế độ từ / chữ cái) */
        if (g.r <= p.l + 1) out.gl = Math.min(out.gl, p.l - g.r);
        else if (g.l >= p.r - 1) out.gr = Math.min(out.gr, g.l - p.r);
      } else if (g.r > p.l - fs * 0.8 && g.l < p.r + fs * 0.8) {
        if (g.base < p.base) out.gu = Math.min(out.gu, p.top - g.bot); else out.gd = Math.min(out.gd, g.top - p.bot);
      }
    });
    return out;
  };
  /* nét bút tay: đi từ (x0,y0) tới (x1,y1), rung nhẹ có hạt giống, cuối nét hất lên (móc) – trang-sach TS.penLine + nguoi-ke NK.under */
  const penPath = function (x0, y0, x1, y1, fs, r, o) {
    o = o || {}; const n = 28, pts = [], amp = fs * (o.amp == null ? 0.02 : o.amp), ph = r() * 6.28;
    for (let i = 0; i <= n; i++) {
      const k = i / n, x = x0 + (x1 - x0) * k, y = y0 + (y1 - y0) * k;
      pts.push([x, y + amp * Math.sin(k * Math.PI * 1.3 + ph) + amp * 0.5 * Math.sin(k * 9.1 + ph * 2)]);
    }
    if (o.hook) { const L = pts[n], hk = fs * o.hook; pts.push([L[0] + hk * 0.45, L[1] - hk * 0.35], [L[0] + hk * 0.6, L[1] - hk * 0.9]); }
    return ptsD(pts);
  };
  /* vòng khoanh tay quanh hộp (cx, cy, rx, ry): siêu-elip bậc n (2 = elip; lớn hơn = dẹt / vuông dần khi thiếu chỗ), hơn một vòng, hơi nghiêng */
  const ringPath = function (cx, cy, rx, ry, n, r) {
    const N = 96, turns = 1.06 + r() * 0.04, a0 = -2.5 + r() * 0.4, tilt = (-0.6 - r() * 0.8) * Math.PI / 180, s1 = r() * 6.28, pts = [], e = 2 / n;
    for (let i = 0; i <= N; i++) {
      const k = i / N, a = a0 + k * turns * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), wob = 1 + 0.01 * Math.sin(a * 3 + s1), g = 1 + 0.012 * k;
      const x = rx * wob * g * Math.sign(c) * Math.pow(Math.abs(c), e), y = ry * wob * g * Math.sign(s) * Math.pow(Math.abs(s), e);
      pts.push([cx + x * Math.cos(tilt) - y * Math.sin(tilt), cy + x * Math.sin(tilt) + y * Math.cos(tilt)]);
    }
    return ptsD(pts);
  };
  /* mũi tên: thân cong bậc hai + hai nét đầu (NK.arrow) */
  const arrowPaths = function (a, b, c, d, bend, head) {
    const mx = (a + c) / 2, my = (b + d) / 2, dx = c - a, dy = d - b, L = Math.sqrt(dx * dx + dy * dy) || 1;
    const qx = mx - dy / L * bend, qy = my + dx / L * bend, pts = [];
    for (let i = 0; i <= 30; i++) { const k = i / 30, u = 1 - k; pts.push([u * u * a + 2 * u * k * qx + k * k * c, u * u * b + 2 * u * k * qy + k * k * d]); }
    const ang = Math.atan2(d - qy, c - qx);
    const l = [c - head * Math.cos(ang - 0.55), d - head * Math.sin(ang - 0.55)], rr = [c - head * Math.cos(ang + 0.55), d - head * Math.sin(ang + 0.55)];
    return [ptsD(pts), ptsD([l, [c, d], rr])];
  };

  CK.accents = {
    /* bút dạ quang: dải màu nhấn quét trái → phải SAU chữ; phần chữ nằm trên dải đổi sang mực tương phản ≥ 4,5:1 (một lớp chữ
       bản sao cắt đúng theo dải – không bao giờ có lúc chữ cùng màu với dải) */
    "but-da": { dur: (w) => clamp(w / 1400, 0.32, 0.7), make: function (A, run) {
      const tot = run.parts.reduce((a, p) => a + (p.r - p.l), 0) || 1, doc = docOf(A.host);
      const parts = run.parts.map(function (p) {
        const fs = p.fs, x = p.l - fs * 0.1, y = p.top - fs * 0.1, w = p.r - p.l + fs * 0.2, h = p.bot - p.top + fs * 0.16;
        const box = "position:absolute;pointer-events:none;left:" + x.toFixed(1) + "px;top:" + y.toFixed(1) + "px;width:" + w.toFixed(1) + "px;height:" + h.toFixed(1) + "px;";
        const band = CK.el(null, box + "background:" + A.band + ";border-radius:" + (fs * 0.05).toFixed(1) + "px " + (fs * 0.12).toFixed(1) + "px", "ck-acc ck-acc-hl");
        A.host.insertBefore(band, A.host.firstChild);                  /* đầu host: vẽ DƯỚI chữ */
        let on = null;
        if (A.onBand) {
          on = CK.el(A.host, box + "overflow:visible", "ck-acc ck-acc-on");
          p.els.forEach(function (e) {
            const b = boxIn(e, A.host), cs = cssOf(e), c = doc.createElement("span");
            c.textContent = e.textContent;
            c.style.cssText = "position:absolute;white-space:pre;margin:0;padding:0;left:" + (b.x - x).toFixed(1) + "px;top:" + (b.y - y).toFixed(1) + "px;line-height:" + b.h + "px;" +
              "font-family:" + cs.fontFamily + ";font-size:" + cs.fontSize + ";font-weight:" + cs.fontWeight + ";font-style:" + cs.fontStyle + ";letter-spacing:" + cs.letterSpacing +
              ";word-spacing:" + cs.wordSpacing + ";text-transform:" + cs.textTransform + ";font-feature-settings:" + cs.fontFeatureSettings + ";font-variation-settings:" + cs.fontVariationSettings +
              ";color:" + A.onBand + ";text-shadow:none";
            on.appendChild(c);
          });
        }
        return { band: band, on: on, w: p.r - p.l };
      });
      return { nodes: parts, play: function (tl, t, dur) {
        let acc = 0;
        parts.forEach(function (q) {
          const d0 = t + dur * acc / tot, dj = Math.max(0.12, dur * q.w / tot); acc += q.w;
          tl.fromTo(q.band, { scaleX: 0, transformOrigin: "0% 50%" }, { scaleX: 1, duration: dj, ease: "power2.inOut" }, d0);
          if (q.on) tl.fromTo(q.on, { clipPath: "inset(-60% 100% -10% 0%)" }, { clipPath: "inset(-60% 0% -10% 0%)", duration: dj, ease: "power2.inOut" }, d0);
        });
      } };
    } },
    /* gạch chân bút: một nét tay dưới chân chữ, cuối nét hất lên; không chạm mực của dòng dưới */
    "gach-chan": { dur: (w) => clamp(w / 620, 0.4, 1.1), make: function (A, run, i) {
      const paths = run.parts.map(function (p, j) {
        const g = gapsOf(A.host, run, p), sw = A.sw(p);
        const y = Math.min(p.base + p.fs * 0.15, p.bot + (isFinite(g.gd) ? Math.max(0, g.gd * 0.5 - sw * 0.5) : p.fs * 0.1));
        const x0 = p.l - p.fs * 0.05, x1 = p.r + p.fs * 0.03;
        return A.path(penPath(x0, y + p.fs * 0.01, x1, y - Math.min(p.fs * 0.05, (x1 - x0) * 0.015), p.fs, A.rng(i * 7 + j), { hook: 0.13, amp: 0.014 }), sw);
      });
      return { nodes: paths, play: (tl, t, dur) => CK.draw(tl, paths, t, { dur: dur / paths.length, ease: "power1.inOut", stagger: dur / paths.length }) };
    } },
    /* khoanh tròn: vòng tay ôm mực của từ, chừa khoảng trống tới chữ bên cạnh; thiếu chỗ thì vòng dẹt lại (siêu-elip), không cắt chữ khác */
    khoanh: { dur: (w) => clamp(0.4 + w / 1600, 0.5, 0.95), make: function (A, run, i) {
      const paths = run.parts.map(function (p, j) {
        const g = gapsOf(A.host, run, p), sw = A.sw(p) * 0.9, fs = p.fs, half = sw * 0.6 + 2;
        const roomX = (x) => clamp(x - half, fs * 0.03, fs * 0.42), roomY = (y) => clamp(y - half, fs * 0.02, fs * 0.28);
        const gl = isFinite(g.gl) ? g.gl : Math.min(fs * 0.6, A.frame(p).left), gr = isFinite(g.gr) ? g.gr : Math.min(fs * 0.6, A.frame(p).right);
        const gu = isFinite(g.gu) ? g.gu : Math.min(fs * 0.4, A.frame(p).above), gd = isFinite(g.gd) ? g.gd : Math.min(fs * 0.4, A.frame(p).below);
        const xl = p.l - roomX(gl), xr = p.r + roomX(gr), yt = p.top - roomY(gu), yb = p.bot + roomY(gd);
        const cx = (xl + xr) / 2, cy = (yt + yb) / 2, rx = (xr - xl) / 2, ry = (yb - yt) / 2;
        const ix = Math.max(cx - p.l, p.r - cx) * 0.93, iy = Math.max(cy - p.top, p.bot - cy) * 0.93;   /* góc hộp mực hầu như không có nét chữ */
        let n = 2; while (n < 7 && Math.pow(ix / rx, n) + Math.pow(iy / ry, n) > 1) n += 0.5;    /* bậc nhỏ nhất mà vòng vẫn ôm trọn mực */
        return A.path(ringPath(cx, cy, rx, ry, n, A.rng(i * 11 + j + 3)), sw);
      });
      return { nodes: paths, play: (tl, t, dur) => CK.draw(tl, paths, t, { dur: dur / paths.length, ease: "power1.inOut", stagger: dur / paths.length }) };
    } },
    /* gạch bỏ: nét gạch ngang qua thân chữ, vượt hai đầu; từ chỉ nhạt đi khi nền đặc cho phép giữ ≥ 4,5:1 (trên ảnh: chỉ gạch) */
    "gach-sua": { dur: (w) => clamp(w / 1300, 0.3, 0.7), make: function (A, run, i) {
      const paths = run.parts.map(function (p, j) {
        const y = p.base - p.fs * 0.3, x0 = p.l - p.fs * 0.1, x1 = p.r + p.fs * 0.1, rise = Math.min(p.fs * 0.12, (x1 - x0) * 0.05);
        return A.path(penPath(x0, y + rise / 2, x1, y - rise / 2, p.fs, A.rng(i * 5 + j + 1), { amp: 0.01 }), A.sw(p), A.strike);
      });
      return { nodes: paths, play: function (tl, t, dur) {
        CK.draw(tl, paths, t, { dur: dur / paths.length, ease: "power2.in", stagger: dur / paths.length });
        if (A.dim < 1) tl.fromTo(run.els, { opacity: 1 }, { opacity: A.dim, duration: 0.3, ease: "power1.out", immediateRender: false }, t + dur * 0.8);
      } };
    } },
    /* mũi tên tự vẽ chỉ vào từ: cỡ theo chữ (thân ≈ 1,2 × chiều cao từ, nét 6–8 % cỡ chữ), đến từ phía còn trống: dưới → phải → trên → trái */
    "mui-ten": { dur: () => 0.75, make: function (A, run, i) {
      const p = run.parts[run.parts.length - 1], fs = p.fs, g = gapsOf(A.host, run, p), F = A.frame(p), sw = A.sw(p);
      const hgt = p.bot - p.top, len = clamp(hgt * 1.25, fs * 0.9, 460), gap = fs * 0.14, need = len * 0.8 + gap;
      const free = { below: isFinite(g.gd) ? g.gd : F.below, right: isFinite(g.gr) ? g.gr : F.right, above: isFinite(g.gu) ? g.gu : F.above, left: isFinite(g.gl) ? g.gl : F.left };
      const side = ["below", "right", "above", "left"].find((k) => free[k] >= need) || ["below", "right", "above", "left"].sort((a, b) => free[b] - free[a])[0];
      const cx = (p.l + p.r) / 2, cy = (p.top + p.bot) / 2, lean = F.right >= F.left ? 1 : -1;   /* đuôi nghiêng về phía khung còn rộng */
      let c, d, a, b;
      const L = Math.min(len, Math.max(fs * 0.6, free[side] - gap));
      if (side === "below") { c = cx + lean * Math.min((p.r - p.l) * 0.2, fs * 0.5); d = p.bot + gap; a = c + lean * L * 0.5; b = d + L * 0.87; }
      else if (side === "above") { c = cx + lean * Math.min((p.r - p.l) * 0.2, fs * 0.5); d = p.top - gap; a = c + lean * L * 0.5; b = d - L * 0.87; }
      else if (side === "right") { c = p.r + gap; d = cy; a = c + L * 0.93; b = d + L * 0.36; }
      else { c = p.l - gap; d = cy; a = c - L * 0.93; b = d + L * 0.36; }
      const bend = (side === "left" || (side !== "right" && lean < 0) ? 1 : -1) * L * 0.2;
      const pp = arrowPaths(a, b, c, d, bend, clamp(L * 0.34, fs * 0.28, fs * 0.6));
      const paths = [A.path(pp[0], sw), A.path(pp[1], sw)];
      return { nodes: paths, play: function (tl, t, dur) {
        CK.draw(tl, paths[0], t, { dur: dur * 0.68, ease: "power2.inOut" });
        CK.draw(tl, paths[1], t + dur * 0.66, { dur: dur * 0.34, ease: "power1.out" });
      } };
    } },
  };

  /* CK.applyAccent(s, id, words, energy) – words = "chữ@giây;…" (giây tính từ đầu host); energy = năng lượng phong cách
     (1 vẽ chậm hơn, 3 dứt khoát hơn). Trả về số cụm đã đánh dấu. */
  CK.applyAccent = function (s, name, words, energy) {
    const fx = CK.accents[name]; if (!fx) return 0;
    const en = clamp(Math.round(Number(energy) || 2), 1, 3), pace = [0, 1.35, 1, 0.72][en], wait = [0, 0.45, 0.35, 0.2][en];
    let hosts = (s._texts || []).filter((el) => el.querySelector(".ck-em"));
    if (!hosts.length) {                              /* phong cách tự dựng chữ (look.json "fx": {"accent": "all"}): mọi .ck-em trong cảnh */
      const seen = []; s.$$(".ck-em").forEach((em) => { const h = (em.parentElement && em.parentElement.closest("[data-ck-text]")) || em.parentElement; if (h && seen.indexOf(h) < 0) seen.push(h); });
      hosts = seen;
    }
    if (!hosts.length) return 0;
    const said = String(words || "").split(";").map((x) => { const k = x.lastIndexOf("@"); return k < 0 ? null : { w: accNorm(x.slice(0, k)), t: Number(x.slice(k + 1)) }; })
      .filter((x) => x && x.w && isFinite(x.t));
    const all = () => s.tl.getChildren(true, true, false);
    let count = 0, ours = [];
    /* nền đặc sau khối chữ (null = ảnh / clip / chuyển màu phía sau → không biết chắc) */
    const solidBg = function (el) {
      const eb = el.getBoundingClientRect();
      const photo = s.$$(".ck-photo, img, video").some(function (m) {
        if (m.contains(el)) return false; const r = m.getBoundingClientRect();
        return r.width > 2 && r.right > eb.left && r.left < eb.right && r.bottom > eb.top && r.top < eb.bottom;
      });
      if (photo) return null;
      for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
        const c = cssOf(n), bg = rgbOf(c.backgroundColor); if (bg) return bg;
        if (c.backgroundImage && c.backgroundImage !== "none") return null;
      }
      return null;
    };
    const build = function () {
      ours.forEach((tw) => tw.kill()); ours = []; count = 0;
      const before = new Set(all()), sub = s.tl;
      s.$$(".ck-acc").forEach((n) => n.remove());
      let cursor = 0, chain = 0;
      hosts.forEach(function (el, hi) {
        if (!el.isConnected || !el.getClientRects().length) return;
        const cs = cssOf(el); if (cs.position === "static") el.style.position = "relative";
        const host = el, runs = accRuns(el, host); if (!runs.length) return;
        const svg = CK.svg(null, "svg", { class: "ck-acc ck-acc-svg", "data-layout-ignore": "" });
        svg.style.cssText = "position:absolute;left:0;top:0;width:1px;height:1px;overflow:visible;pointer-events:none"; host.appendChild(svg);
        /* màu: nhấn (--ck-accent; trên nền tối --ck-accent-light nếu có), chỉnh tới khi nét đạt ≥ 3:1 trên nền; chữ trên dải ≥ 4,5:1 */
        const ink = rgbOf(cs.color) || [17, 17, 17], read = (n) => cs.getPropertyValue(n).trim(), bg = solidBg(el);
        const dark = bg ? lum(bg) < 0.4 : lum(ink) > 0.45, bgC = bg || (dark ? [12, 12, 12] : [246, 244, 238]);
        const acc0 = rgbOf((dark && read("--ck-accent-light")) || read("--ck-accent")) || rgbOf(read("--ck-accent")) || ink;
        const accC = toward(acc0, dark ? [255, 255, 255] : [0, 0, 0], bgC, 3);
        const emCs = cssOf(runs[0].els[0]), emRgb = rgbOf(emCs.color) || ink;
        const band = acc0;
        const cand = [read("--ck-on-accent"), read("--ck-bg"), read("--ck-ink"), read("--ck-paper"), toHex(ink), "#000000", "#ffffff"].map(rgbOf).filter(Boolean);
        const okOn = cand.find((c) => CK.contrast(c, band) >= 4.5) || cand.slice().sort((x, y) => CK.contrast(y, band) - CK.contrast(x, band))[0];
        const strike = [accC, ink, dark ? [255, 255, 255] : [0, 0, 0]].find((c) => CK.contrast(c, emRgb) >= 2 && CK.contrast(c, bgC) >= 3) || (dark ? [255, 255, 255] : [0, 0, 0]);
        let dim = 1;                                  /* gạch bỏ: nhạt đi nhưng vẫn ≥ 4,5:1 trên nền đặc; không biết nền (ảnh) thì giữ nguyên */
        if (bg) for (let a = 0.9; a >= 0.6 - 1e-6; a -= 0.05) { if (CK.contrast(mixC(bg, emRgb, a), bg) >= 4.5) dim = a; else break; }
        const root = s.root, rb = root.getBoundingClientRect(), hb = el.getBoundingClientRect(), k = rb.width / (root.offsetWidth || W) || 1;
        const fx0 = (hb.left - rb.left) / k, fy0 = (hb.top - rb.top) / k, M = 48, eh = el.offsetHeight, ew = el.offsetWidth;
        const A = { host: host, band: toHex(band), onBand: CK.contrast(emRgb, band) >= 4.5 ? null : toHex(okOn), strike: toHex(strike), dim: Math.round(dim * 100) / 100,
          /* chỗ trống tới mép khung (trừ lề 48 px) – dùng khi không có chữ nào bên đó; trên / dưới khối chữ chỉ ra thêm 0,3 cỡ chữ (chữ khác của cảnh có thể nằm đó) */
          frame: (p) => ({ left: fx0 + p.l - M, right: W - fx0 - p.r - M, above: Math.min(fy0 + p.top - M, p.top + p.fs * 0.3 + Math.max(0, (fy0 - M) * 0.35)),
            below: Math.min(H - fy0 - p.bot - M, eh - p.bot + p.fs * 0.3 + Math.max(0, (H - fy0 - eh) * 0.35)) }),
          rng: (n) => CK.rng(accHash(el.getAttribute("data-ck-text") || el.textContent) + n * 101 + hi * 7919),
          sw: (p) => clamp(p.fs * (0.06 + 0.02 * clamp(((parseFloat(emCs.fontWeight) || 600) - 300) / 600, 0, 1)), 4, 30),   /* nét 6–8 % cỡ chữ theo độ đậm */
          path: function (d, w, col) { return CK.svg(svg, "path", { d: d, fill: "none", stroke: col || toHex(accC), "stroke-width": w.toFixed(1), "stroke-linecap": "round", "stroke-linejoin": "round" }); } };
        runs.forEach(function (run, i) {
          const w = run.parts.reduce((a, p) => a + p.w, 0), dur = fx.dur(w) * pace;
          /* lúc dòng chữ vào xong: tween ngắn cuối cùng của cảnh nhắm vào đơn vị chứa từ (hoặc khối chữ) */
          const chainEls = []; for (let n = run.els[0]; n && n !== el.parentNode; n = n.parentNode) chainEls.push(n);
          const mine = all().filter((tw) => !before.has(tw) ? false : tw.targets && tw.duration() <= 2.5 && tw.startTime() < s.D * 0.7 &&
            tw.targets().some((x) => chainEls.indexOf(x) >= 0 || run.els.indexOf(x) >= 0));
          const land = mine.length ? Math.max.apply(null, mine.map((tw) => tw.startTime() + tw.totalDuration())) : s.at(0.4);
          let t = Math.max(land + wait, chain);                /* mắt đọc dòng chữ trước, rồi mới thấy dấu */
          const toks = run.text.split(/\s+/).map(accNorm).filter(Boolean);
          if (said.length && toks.length) {               /* từ được đọc lúc nào: khớp theo thứ tự, từ mốc của cụm trước */
            for (let j = cursor; j < said.length; j++) {
              if (said[j].w !== toks[0] && !(said[j].w.length > 1 && toks[0].indexOf(said[j].w) === 0)) continue;
              t = Math.max(land + 0.05, chain, said[j].t); cursor = j + 1; break;
            }
          }
          t = Math.max(0, Math.min(t, s.D - dur - 0.35));
          const m = fx.make(A, run, i);
          m.play(sub, t, dur);
          chain = t + dur + 0.15; count++;
        });
      });
      ours = all().filter((tw) => !before.has(tw));
    };
    build();
    try {                                           /* phông còn đang nạp: đo lại một lần khi xong (sau khi cảnh tự bố cục lại) */
      const fs = docOf(s.root).fonts;
      if (fs && fs.status === "loading") fs.ready.then(function () { if (s.root.getClientRects().length) build(); });
    } catch (e) { /* không có FontFaceSet */ }
    return count;
  };

  window.CK = CK;
})();
