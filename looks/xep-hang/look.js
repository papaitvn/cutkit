/* Phong cách «Xếp hạng» – dụng cụ dùng chung cho các cảnh (window.XH) + hai chuyển cảnh riêng.
   Tất định: chỉ fromTo / set trên s.tl, không hẹn giờ, không Math.random; lặp hữu hạn (repeat = số đếm được).
   Dụng cụ:
     XH.ready(s, fn)                 chạy bố cục ngay + chạy lại khi phông nạp xong
     XH.fit / XH.wrap                co chữ cho vừa (gọi lại được) / tự ngắt đôi dòng quá dài (chép từ BT của «Bản tin» / VC của «Vững chãi»)
     XH.list · XH.times · XH.num · XH.count   danh sách «a|b|c», mốc giây, số giữ đúng «1.250» / «4,8»
     XH.reel(s, el, hạng, t, o)      CHỮ KÝ: cột số lăn NGƯỢC (hạng+6 … hạng) như máy quay số, chậm dần rồi dừng đúng hạng → trả giây dừng
     XH.bulbs(s, host, x, y, w, h, o) viền bóng đèn sân khấu quanh một hình chữ nhật, chạy vòng (ba nhóm sáng lệch nhịp)
     XH.rays(s, host, cx, cy, cls)   tia sáng xoay rất chậm phía sau
     XH.sparks(s, host, pts, t)      tia lấp lánh bốn cánh bật ra đúng lúc chốt hạng (energy 3 – chỉ khoảnh khắc đó)
     XH.flash(s, t)                  loé kem một nhịp
     XH.why(s, host, y)              dải «VÌ SAO» (biến why, whyLabel) – ẩn khi why rỗng; trả về phần tử
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre]):
     xh-man    tấm vàng kéo lên kín khung như màn gameshow rồi kéo tiếp lên để lộ cảnh mới     (pre 0,55)
     xh-lat    cảnh mới lật vào như tấm bảng xoay của gameshow (xoay quanh trục dọc)              (pre 0,5) */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const XH = {};
  const div = function (host, cls, css) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; if (css) e.style.cssText = css; host.appendChild(e); return e; };
  XH.div = div;
  /* token của bộ áo: --xh-tempo (nhịp trang trí, 1 = bản gốc; 2 = chậm gấp đôi) · --xh-sparkle (0 = tắt lấp lánh / loé) */
  const tok = function (name, d) { try { const v = parseFloat(getComputedStyle(document.documentElement).getPropertyValue(name)); return isFinite(v) ? v : d; } catch (e) { return d; } };
  XH.tempo = function () { return Math.max(0.25, tok("--xh-tempo", 1)); };
  XH.sparkle = function () { return tok("--xh-sparkle", 1) > 0; };

  const FONTS = ['400 80px "XH Bungee"', '800 40px "XH Text"', '900 40px "XH Text"', '500 40px "XH Text"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮ 0123"); }); } catch (e) { /* bỏ qua */ }
  XH.ready = function (s, fn) {
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };
  XH.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * ratio : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  XH.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    XH.fit(el, maxW, minPx, maxH, startPx);
    let raw = el.getAttribute("data-ck-text") || "", guard = 3;
    while (guard-- > 0) {
      const us = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), parts = raw.split("|");
      let worst = -1, w = maxW + 1;
      us.forEach(function (u, i) { if (u.offsetWidth > w) { w = u.offsetWidth; worst = i; } });
      if (worst < 0 || worst >= parts.length) break;
      const line = parts[worst].trim(), plain = (x) => x.replace(/\*/g, "").length; let best = -1, bd = 1e9;
      for (let i = 1; i < line.length - 1; i++) if (line[i] === " ") { const d = Math.abs(plain(line.slice(0, i)) - plain(line.slice(i + 1))); if (d < bd) { bd = d; best = i; } }
      if (best < 0) break;
      let a = line.slice(0, best), b = line.slice(best + 1);
      if ((a.split("*").length - 1) % 2) { a += "*"; b = "*" + b; }
      parts[worst] = a + "|" + b; raw = parts.join("|");
      units = CK.text(el, raw, "line"); XH.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  XH.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  XH.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };
  XH.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  XH.count = function (tl, el, v, t, dur) {
    const p = XH.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.1, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* CHỮ KÝ – cột số lăn ngược tới hạng. el: hộp (overflow hidden, cao 1,1 em). Hạng không phải số → hiện thẳng. */
  XH.reel = function (s, el, rank, t, o) {
    o = o || {}; const r = String(rank == null ? "" : rank).trim(); el.textContent = "";
    const col = div(el, "xh-reel-c", "position:relative;display:block;will-change:transform");
    const n = /^\d{1,3}$/.test(r) ? parseInt(r, 10) : null, steps = o.steps || 6;
    const seq = n == null ? [r] : Array.from({ length: steps + 1 }, (_, i) => String(n + steps - i));
    seq.forEach(function (x) { const it = div(col, "xh-reel-i", "display:block;height:1.1em;line-height:1.1em;white-space:nowrap"); it.textContent = x; });
    if (seq.length < 2) return t;
    const dur = (o.dur || 1.05) * XH.tempo();
    s.tl.fromTo(col, { yPercent: 0 }, { yPercent: -100 * (seq.length - 1) / seq.length, duration: dur, ease: o.ease || "power4.out" }, t);
    return t + dur * 0.62;              /* power4.out: con số «đã dừng» bằng mắt ở ~60 % thời lượng */
  };

  /* viền bóng đèn quanh hình chữ nhật (toạ độ trong host). o: gap, size, t0, cls ("on-gold"), sides ("trbl") */
  XH.bulbs = function (s, host, x, y, w, h, o) {
    o = o || {}; const gap = o.gap || 58, sz = o.size || 22, sides = o.sides || "trbl";
    const box = div(host, "xh-bulbs" + (o.cls ? " " + o.cls : ""), "left:" + x + "px;top:" + y + "px;width:" + w + "px;height:" + h + "px");
    const pts = [];
    const nx = Math.max(1, Math.round(w / gap)), ny = Math.max(1, Math.round(h / gap));
    if (sides.indexOf("t") >= 0) for (let i = 0; i <= nx; i++) pts.push([i * w / nx, 0]);
    if (sides.indexOf("r") >= 0) for (let i = 1; i < ny; i++) pts.push([w, i * h / ny]);
    if (sides.indexOf("b") >= 0) for (let i = nx; i >= 0; i--) pts.push([i * w / nx, h]);
    if (sides.indexOf("l") >= 0) for (let i = ny - 1; i > 0; i--) pts.push([0, i * h / ny]);
    const groups = [[], [], []];
    pts.forEach(function (p, i) { const b = div(box, "xh-bulb", "width:" + sz + "px;height:" + sz + "px;left:" + (p[0] - sz / 2) + "px;top:" + (p[1] - sz / 2) + "px"); groups[i % 3].push(b); });
    const t0 = o.t0 == null ? 0 : o.t0, step = (o.step || 0.16) * XH.tempo(), R = Math.max(1, Math.ceil((s.D - t0) / step) + 1);
    groups.forEach(function (g, gi) {
      if (!g.length) return;
      s.tl.set(g, { opacity: 0.32 }, 0);
      s.tl.fromTo(g, { opacity: 0.32 }, { opacity: 1, duration: step, ease: "steps(1)", repeat: R, yoyo: true, immediateRender: false }, t0 + gi * step / 3 * 2);
    });
    return box;
  };
  XH.rays = function (s, host, cx, cy, cls) {
    const r = div(host, "xh-rays" + (cls ? " " + cls : ""), "left:" + cx + "px;top:" + cy + "px");
    s.tl.fromTo(r, { rotation: 0 }, { rotation: 9 * s.D / XH.tempo(), duration: s.D, ease: "none" }, 0);
    return r;
  };
  const SPARK = '<svg viewBox="-40 -40 80 80" width="80" height="80"><path d="M0 -40 C4 -8 8 -4 40 0 C8 4 4 8 0 40 C-4 8 -8 4 -40 0 C-8 -4 -4 -8 0 -40Z"/></svg>';
  XH.sparks = function (s, host, pts, t, cls) {
    if (!XH.sparkle()) return;
    pts.forEach(function (p, i) {
      const e = div(host, "xh-spark" + (cls ? " " + cls : ""), "left:" + (p[0] - 40) + "px;top:" + (p[1] - 40) + "px;z-index:30"); e.innerHTML = SPARK;
      const sc = p[2] || 1, at = t + i * 0.05;
      s.tl.fromTo(e, { scale: 0, rotation: -40, opacity: 1 }, { scale: sc, rotation: 0, duration: 0.32, ease: "back.out(2.4)" }, at);
      s.tl.fromTo(e, { scale: sc, opacity: 1 }, { scale: sc * 0.35, opacity: 0, duration: 0.5, ease: "power2.in", immediateRender: false }, at + 0.7);
    });
  };
  /* vệt bóng loáng chéo quét qua một khối (host overflow hidden) – lặp hữu hạn mỗi `every` giây: cảnh dài không đứng hình */
  XH.glint = function (s, host, t0, o) {
    o = o || {}; const w = host.offsetWidth || 1080, every = o.every || 2.6, pass = o.pass || 0.7;
    const g = div(host, "", "position:absolute;top:-20%;height:140%;width:" + Math.round(w * 0.22) + "px;left:0;pointer-events:none;z-index:2;" +
      "background:linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255," + (o.a || 0.38) + ") 50%, rgba(255,255,255,0) 100%)");
    const R = Math.max(0, Math.floor((s.D - t0 - pass) / every));
    s.tl.fromTo(g, { x: -w * 0.4, skewX: -18 }, { x: w * 1.25, skewX: -18, duration: pass, ease: "power1.inOut", repeat: R, repeatDelay: every - pass }, t0);
    return g;
  };
  XH.flash = function (s, t, a) {
    if (!XH.sparkle()) return;
    const f = div(s.root, "xh-flash");
    s.tl.fromTo(f, { opacity: a == null ? 0.75 : a }, { opacity: 0, duration: 0.35, ease: "power2.out" }, t);
    s.tl.set(f, { opacity: 0 }, 0);
  };
  /* dải VÌ SAO ở mép y; why rỗng → không có dải */
  XH.why = function (s, host, y, o) {
    o = o || {}; const txt = String(s.v.why == null ? "" : s.v.why).trim(); if (!txt) return null;
    const lab = String(s.v.whyLabel == null || s.v.whyLabel === "" ? "Vì sao" : s.v.whyLabel).trim();
    const b = div(host, "xh-why", "top:" + y + "px");
    const l = div(b, "xh-why-l"); l.textContent = lab;
    const t = div(b, "xh-why-t");
    let u = CK.text(t, txt, "line");
    const lw = 90 + 26 + lab.length * 30;
    u = XH.wrap(t, u, 1080 - lw - 28 - 90, 34, o.maxH || 130, o.size || 46);
    b._u = u; b._t = t; b._l = l;
    return b;
  };
  XH.whyIn = function (s, b, t) {
    if (!b) return t;
    s.tl.fromTo(b, { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: 0.42, ease: "expo.out" }, t);
    CK.rise(s.tl, b._u, t + 0.18, { dur: 0.5, stagger: 0.08 });
    return t + 0.6;
  };
  /* nhãn hạng đầy đủ: «Hạng 3» (VIS-09 – không bao giờ số trơn) */
  XH.rankText = function (label, r) { const L = String(label == null || label === "" ? "Hạng" : label).trim(); return (L ? L + " " : "") + String(r); };

  /* ---------- chuyển cảnh ---------- */
  CK.enters["xh-man"] = function (s, st) {
    const d = s.pre, a = d * 0.45;
    const p = div(s.root, "", "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;background:var(--ck-accent);z-index:60;pointer-events:none");
    const edge = div(p, "", "position:absolute;left:0;right:0;top:0;height:36px;background:var(--ck-gold-d)");
    s.tl.fromTo(p, { yPercent: 100 }, { yPercent: 0, duration: a, ease: "power3.in" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.01, ease: "none" }, a - 0.01);
    s.tl.fromTo(p, { yPercent: 0 }, { yPercent: -101, duration: d - a, ease: "power3.out", immediateRender: false }, a);
    s.tl.set(edge, { top: "auto", bottom: 0 }, a);
  };
  CK.enters["xh-lat"] = function (s, st) {
    s.tl.fromTo(st, { rotationY: -88, transformPerspective: 1800, transformOrigin: "0% 50%", opacity: 1 }, { rotationY: 0, duration: s.pre, ease: "power3.out" }, 0);
  };

  /* bộ áo dịu (--xh-sparkle: 0): khối / chữ không «đập + rung» mà trượt xuống rồi đặt yên (bản gốc giữ nguyên CK.slam của kit) */
  const slam0 = CK.slam;
  CK.slam = function (tl, el, t, o) {
    if (XH.sparkle()) return slam0(tl, el, t, o);
    o = o || {}; const d = (o.dur || 0.34) * 2.2;
    tl.fromTo(el, { y: -110, opacity: 0 }, { y: 0, opacity: 1, duration: d, ease: "power3.out" }, t);
    return t + d * 0.55;
  };

  window.XH = XH;
})();
