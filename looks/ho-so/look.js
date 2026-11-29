/* Phong cách «Hồ sơ» – dụng cụ dùng chung cho các cảnh (window.HS) + hai kiểu chuyển cảnh. Mọi thứ là hàm của thời gian timeline:
   chỉ fromTo / set trên s.tl, không hẹn giờ, không Math.random (nét bút rung nhẹ dùng hạt giống cố định). Năng lượng 1: chậm, điềm
   tĩnh – không rung / nảy / chớp; con dấu ấn xuống gọn một lần.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     hs-xep    XẾP TỜ: tờ mới trượt từ dưới lên đè lên xấp giấy, hơi nghiêng rồi nằm thẳng, mép trên có bóng đổ (pre 0,7)
     hs-ngan   LẬT NGĂN HỒ SƠ: một tấm phân mục bằng giấy manila quét từ phải sang trái, cảnh mới lộ ra sau mép tấm (pre 0,7)
   Dụng cụ cho cảnh (cảnh riêng của phim – scene: custom – cũng dùng được):
     HS.ready(s, fn)                      bố cục ngay + chạy lại khi phông nạp xong
     HS.fit / HS.wrap / HS.flow / HS.shrink   vừa khung cho chữ dựng bằng CK.text (chép từ TS.* của «Trang sách», gốc VC.fit)
     HS.fills(el)                         *nhấn* của khối chữ thành ô ĐIỀN TAY (mực xanh trên dòng chấm) → mảng nét mực
     HS.writeFills(tl, inks, t)           CHỮ KÝ CỦA PHONG CÁCH: các ô trống được viết tay lần lượt (dài thì viết lâu hơn)
     HS.write(tl, đơn vị, t, o)           dòng chữ tay lộ từ trái sang phải như đang viết
     HS.sign(s, host, el, t, o)           CHỮ KÝ ĐƯỢC KÝ: chữ ký lộ dần theo ngòi bút (có đầu bút ướt chạy theo) + nét hất dưới chữ ký
     HS.stamp(s, host, o)                 con dấu chữ nhật «ĐÃ NHẬN» ấn xuống (mực xanh, vân mực không đều)
     HS.svg / HS.path / HS.tick / HS.ring / HS.penLine   nét bút bi xanh vẽ tay
     HS.count(tl, el, giá trị, t, giây)   số đếm lên, giữ đúng «1.250», «4,8»
     HS.list(chuỗi) · HS.times(chuỗi, n, t0, gap)                                                                         */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const HS = { W: W, H: H };
  /* màu đọc từ token của look.css (biến thể đổi token trong variant.css) – không ghi mã màu ở đây */
  HS.tok = function (name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); };
  Object.defineProperty(HS, "PEN", { get: function () { return HS.tok("--hs-pen"); } });
  Object.defineProperty(HS, "PEN_LIGHT", { get: function () { return HS.tok("--hs-pen-light"); } });
  Object.defineProperty(HS, "FORM", { get: function () { return HS.tok("--hs-form"); } });
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, css, cls) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; e.style.cssText = css || ""; host.appendChild(e); return e; };
  HS.div = div;

  const FONTS = ['600 80px "HS Serif"', '500 80px "HS Serif"', '700 80px "HS Serif"', '300 80px "HS Hand"', '600 40px "HS Label"', '700 40px "HS Label"', '400 80px "HS Sign"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮỀ 0123"); }); } catch (e) { /* bỏ qua */ }
  const fitLabels = function (s) {
    s.$$(".hs-lab[data-fitw]").forEach(function (el) { if (!el.getClientRects().length || !el.textContent) return; HS.shrink(el, Number(el.dataset.fitw), 28); });
  };
  HS.ready = function (s, fn0) {
    const fn = function () { fn0(); fitLabels(s); };
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮỀ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };
  /* Dựng chữ + diễn hoạt của chữ trong fn(); nếu phông chưa nạp xong, khi nạp xong thì huỷ các tween fn đã tạo và dựng lại
     (cỡ chữ, xuống dòng đo bằng phông thật). fn phải dựng lại được nhiều lần (xoá hộp chứa trước khi thêm phần tử). */
  HS.build = function (s, fn) {
    const run = function () {
      const before = new Set(s.tl.getChildren(false, true, true));
      fn();
      fitLabels(s);
      return s.tl.getChildren(false, true, true).filter(function (c) { return !before.has(c); });
    };
    let made = run();
    let ok = true;
    try { ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮỀ 0123"); }); } catch (e) { ok = true; }
    if (!ok) {
      document.fonts.ready.then(function () {
        if (!s.root || !s.root.getClientRects().length) return;
        made.forEach(function (tw) { tw.kill(); });
        made = run();
        if (s.v.fxText) CK.applyTextFx(s, String(s.v.fxText));
      });
    }
  };
  HS.fs = function (el) { return parseFloat(getComputedStyle(el).fontSize) || 0; };
  HS.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => el.offsetHeight;
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  const splitWorst = function (raw, units, maxW) {
    const parts = raw.split("|"); let worst = -1, w = maxW + 1;
    units.forEach(function (u, i) { if (u.offsetWidth > w) { w = u.offsetWidth; worst = i; } });
    if (worst < 0 || worst >= parts.length) return null;
    const line = parts[worst].trim(), plain = (x) => x.replace(/\*/g, "").length; let best = -1, bd = 1e9;
    for (let i = 1; i < line.length - 1; i++) if (line[i] === " ") { const d = Math.abs(plain(line.slice(0, i)) - plain(line.slice(i + 1))); if (d < bd) { bd = d; best = i; } }
    if (best < 0) return null;
    let a = line.slice(0, best), b = line.slice(best + 1);
    if ((a.split("*").length - 1) % 2) { a += "*"; b = "*" + b; }
    parts[worst] = a + "|" + b; return parts.join("|");
  };
  /* chữ chiếm khung: GIỮ cỡ lớn và xuống dòng trước (tách dòng dài nhất ở khoảng trắng cân nhất), chỉ thu cỡ khi hết chỗ */
  /* thử vài cỡ từ startPx trở xuống; ở mỗi cỡ tách dòng tới khi mọi dòng vừa bề ngang (tối đa 6 dòng), rồi co cho vừa chiều cao;
     giữ phương án cho cỡ chữ cuối cùng LỚN NHẤT. */
  const flowAt = function (el, raw0, maxW, maxH, px, minPx) {
    let raw = raw0; el.style.fontSize = px + "px";
    let units = CK.text(el, raw, "line"), guard = 6;
    while (guard-- > 0 && units.length < 6) {
      const nr = splitWorst(raw, units, maxW); if (!nr) break;
      raw = nr; units = CK.text(el, raw, "line");
    }
    HS.fit(el, maxW, minPx, maxH, px);
    return { raw: raw, fs: HS.fs(el) };
  };
  HS.flow = function (el, raw, maxW, maxH, startPx, minPx) {
    raw = String(raw == null ? "" : raw);
    let best = null;
    for (let px = startPx, k = 0; k < 6 && px >= minPx; k++, px = Math.round(px * 0.9)) {
      const r = flowAt(el, raw, maxW, maxH, px, minPx);
      if (!best || r.fs > best.fs + 0.5) best = { px: px, fs: r.fs };
      if (r.fs >= px - 0.5) break;                     /* cỡ này vừa nguyên – không cần thử nhỏ hơn */
    }
    if (best) flowAt(el, raw, maxW, maxH, best.px, minPx);
    return Array.from(el.querySelectorAll(".ck-m-line > .ck-u"));
  };
  HS.shrink = function (el, maxW, minPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = ""; let fs = parseFloat(getComputedStyle(el).fontSize), guard = 80;
    const prev = el.style.width; el.style.whiteSpace = "nowrap"; el.style.width = "max-content";
    while (guard-- > 0 && fs > minPx && el.offsetWidth > maxW + 1) { fs = Math.max(minPx, fs * 0.95); el.style.fontSize = fs + "px"; }
    el.style.width = prev;
    return fs;
  };
  HS.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  HS.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };
  HS.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  HS.count = function (tl, el, v, t, dur) {
    const p = HS.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.8, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };
  HS.rng = function (seed) {
    let a = (seed | 0) || 1;
    return function () { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  };

  /* ---------- ô điền tay: *nhấn* → mực bút xanh viết trên dòng chấm ---------- */
  HS.fills = function (el) {
    const inks = [];
    Array.from(el.querySelectorAll(".ck-em")).forEach(function (em) {
      if (em.querySelector(".hs-ink")) { inks.push(em.querySelector(".hs-ink")); return; }
      const ink = document.createElement("span"); ink.className = "hs-ink"; ink.textContent = em.textContent; em.textContent = ""; em.appendChild(ink); inks.push(ink);
    });
    return inks;
  };
  /* viết lần lượt từng ô: ~0,5 s cho 200 px, tối đa 1,5 s một ô */
  HS.writeFills = function (tl, inks, t, o) {
    o = o || {}; let tt = t;
    arr(inks).forEach(function (ink) {
      const d = Math.max(0.5, Math.min(1.5, (ink.offsetWidth || 300) / 420)) * (o.k || 1);
      tl.fromTo(ink, { clipPath: "inset(-45% 100% -45% -6%)" }, { clipPath: "inset(-45% -18% -45% -6%)", duration: d, ease: "power1.inOut" }, tt);
      tt += d + (o.gap == null ? 0.18 : o.gap);
    });
    return tt;
  };
  /* dòng chữ tay lộ từ trái sang phải */
  HS.write = function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const masks = units.map((u) => (u.parentNode && u.parentNode.classList && u.parentNode.classList.contains("ck-m") ? u.parentNode : u));
    const st = o.stagger == null ? 0.35 : o.stagger, d = o.dur || 1.0;
    tl.fromTo(masks, { clipPath: "inset(-40% 100% -40% -8%)" }, { clipPath: "inset(-40% -8% -40% -8%)", duration: d, ease: o.ease || "power1.inOut", stagger: st }, t);
    return t + d + (masks.length - 1) * st;
  };

  /* ---------- nét bút (SVG) ---------- */
  const NS = "http://www.w3.org/2000/svg";
  HS.svg = function (host, x, y, w, h) {
    const sv = document.createElementNS(NS, "svg"); sv.setAttribute("class", "hs-svg"); sv.setAttribute("data-layout-ignore", "");
    sv.setAttribute("width", w); sv.setAttribute("height", h); sv.setAttribute("viewBox", "0 0 " + w + " " + h);
    sv.style.left = x + "px"; sv.style.top = y + "px"; host.appendChild(sv); return sv;
  };
  HS.path = function (sv, d, stroke, wdt, fill) {
    const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("fill", fill || "none");
    if (stroke) { p.setAttribute("stroke", stroke); p.setAttribute("stroke-width", wdt || 6); p.setAttribute("stroke-linecap", "round"); p.setAttribute("stroke-linejoin", "round"); }
    sv.appendChild(p); return p;
  };
  HS.penLine = function (x0, x1, y, seed, rise) {
    const r = HS.rng(seed || 3), w = x1 - x0, n = Math.max(2, Math.round(w / 140)), lift = -(rise == null ? Math.min(10, w * 0.008) : rise);
    let d = "M" + x0.toFixed(1) + " " + (y + 2).toFixed(1);
    for (let i = 1; i <= n; i++) {
      const x = x0 + (w * i) / n, yy = y + lift * (i / n) + (r() - 0.5) * 4, cx = x - w / n / 2, cy = y + lift * ((i - 0.5) / n) + (r() - 0.5) * 6;
      d += " Q" + cx.toFixed(1) + " " + cy.toFixed(1) + " " + x.toFixed(1) + " " + yy.toFixed(1);
    }
    return d;
  };
  /* dấu tích bút bi trong ô vuông (không vòng tròn) */
  HS.tickD = function (x, y, sz) {
    return "M" + x.toFixed(1) + " " + (y + sz * 0.52).toFixed(1) + " Q" + (x + sz * 0.2).toFixed(1) + " " + (y + sz * 0.68).toFixed(1) + " " + (x + sz * 0.36).toFixed(1) + " " + (y + sz * 0.98).toFixed(1) +
      " Q" + (x + sz * 0.62).toFixed(1) + " " + (y + sz * 0.3).toFixed(1) + " " + (x + sz * 1.18).toFixed(1) + " " + (y - sz * 0.18).toFixed(1);
  };
  HS.tick = function (sv, x, y, sz, color, wdt) { return HS.path(sv, HS.tickD(x, y, sz), color || HS.PEN, wdt || 9); };
  /* vòng khoanh tay (hơi méo, hai đầu chồng lên nhau) quanh tâm (cx, cy) */
  HS.ringD = function (cx, cy, rx, ry, seed) {
    const r = HS.rng(seed || 5), n = 30, a0 = -2.25; let d = "";
    for (let i = 0; i <= n; i++) {
      const a = a0 + (i / n) * Math.PI * 2.16, k = 1 + (r() - 0.5) * 0.04 + (i / n) * 0.07;
      const x = cx + Math.cos(a) * rx * k, y = cy + Math.sin(a) * ry * k;
      d += (i ? " L" : "M") + x.toFixed(1) + " " + y.toFixed(1);
    }
    return d;
  };
  HS.ring = function (sv, cx, cy, rx, ry, seed, color, wdt) { return HS.path(sv, HS.ringD(cx, cy, rx, ry, seed), color || HS.PEN, wdt || 9); };

  /* ---------- CHỮ KÝ: lộ theo ngòi bút + đầu bút ướt chạy theo + nét hất ---------- */
  HS.sign = function (s, host, el, t, o) {
    o = o || {};
    const dur = o.dur || 2.2, rect = { x: el.offsetLeft, y: el.offsetTop, w: el.offsetWidth, h: el.offsetHeight };
    const nib = div(host, "position:absolute;width:16px;height:16px;border-radius:50%;background:radial-gradient(circle at 35% 35%, #6f8be0, #1b3fa0 55%, #0f2670);box-shadow:0 0 0 3px rgba(27,63,160,.12);left:0;top:0;opacity:0");
    const pr = { p: 0 };
    const seed = HS.rng(o.seed || 9), wob = []; for (let i = 0; i < 24; i++) wob.push((seed() - 0.5));
    const paint = function () {
      const p = pr.p, x = rect.x + rect.w * p, k = p * 23, i = Math.floor(k), f = k - i;
      const yy = rect.y + rect.h * (0.52 + 0.34 * ((wob[i] || 0) * (1 - f) + (wob[i + 1] || 0) * f));
      nib.style.left = (x - 8) + "px"; nib.style.top = (yy - 8) + "px";
      el.style.clipPath = "inset(-40% " + Math.max(-8, (1 - p) * 100) + "% -40% -8%)";
    };
    pr.p = 0; paint();
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: dur, ease: "sine.inOut", onUpdate: paint }, t);
    s.tl.fromTo(nib, { opacity: 0 }, { opacity: 0.95, duration: 0.15 }, t);
    s.tl.fromTo(nib, { opacity: 0.95 }, { opacity: 0, duration: 0.35, immediateRender: false }, t + dur + 0.05);
    /* nét hất dưới chữ ký */
    let tail = null;
    if (o.flourish !== false) {
      const sv = HS.svg(host, 0, 0, host.offsetWidth || W, host.offsetHeight || H);
      const x0 = rect.x + rect.w * 0.08, x1 = rect.x + rect.w * 1.02, y = rect.y + rect.h * 0.9;
      tail = HS.path(sv, "M" + x0 + " " + (y - 8) + " C" + (x0 + rect.w * 0.3) + " " + (y + 34) + " " + (x0 + rect.w * 0.62) + " " + (y + 10) + " " + x1 + " " + (y - rect.h * 0.32),
        HS.PEN, Math.max(5, rect.h * 0.035));
      CK.draw(s.tl, tail, t + dur - 0.05, { dur: 0.55, ease: "power2.out" });
    }
    return { end: t + dur + 0.6, nib: nib, tail: tail };
  };

  /* ---------- con dấu «ĐÃ NHẬN» ---------- */
  /* o: { x, y (tâm), w, h, rot, text, date, t } – ấn xuống: hơi to + mờ → đúng cỡ trong 0,2 s, mực đọng lại nhẹ. */
  HS.stamp = function (s, host, o) {
    const w = o.w || 520, h = o.h || (o.date ? 260 : 190);
    const wrap = div(host, "position:absolute;left:" + (o.x - w / 2) + "px;top:" + (o.y - h / 2) + "px;width:" + w + "px;height:" + h + "px;transform:rotate(" + (o.rot == null ? -7 : o.rot) + "deg);pointer-events:none", "");
    const st = div(wrap, "left:0;top:0;width:" + w + "px;height:" + h + "px", "hs-stamp");
    const ink = div(st, "", "hs-stamp-ink");
    div(ink, "", "hs-stamp-b1"); div(ink, "", "hs-stamp-b2");
    const inn = div(ink, "", "hs-stamp-in");
    const tx = div(inn, "font-size:" + Math.round(h * (o.date ? 0.3 : 0.4)) + "px", "hs-stamp-t"); tx.textContent = o.text || "ĐÃ NHẬN";
    if (o.date) { const dd = div(inn, "font-size:" + Math.round(h * 0.15) + "px", "hs-stamp-d"); dd.textContent = o.date; }
    const fitIn = function () { let fs = parseFloat(tx.style.fontSize), g = 40; while (g-- > 0 && tx.offsetWidth > w - 90) { fs *= 0.95; tx.style.fontSize = fs + "px"; } };
    fitIn();
    const t = o.t;
    s.tl.set(st, { opacity: 0 }, 0);
    s.tl.fromTo(st, { opacity: 0, scale: 1.16 }, { opacity: 0.96, scale: 1, duration: 0.2, ease: "power2.in" }, t);
    s.tl.fromTo(st, { opacity: 0.96 }, { opacity: 0.88, duration: 1.2, ease: "sine.out", immediateRender: false }, t + 0.25);
    return wrap;
  };

  /* ---------- chuyển cảnh ---------- */
  CK.enters["hs-xep"] = function (s, st) {
    const sh = div(s.root, "position:absolute;left:0;right:0;top:0;height:120px;z-index:41;pointer-events:none;background:linear-gradient(to top, rgba(10,6,2,.42), rgba(10,6,2,0))");
    s.tl.fromTo(st, { yPercent: 104, rotation: 2.2, transformOrigin: "50% 0%" }, { yPercent: 0, rotation: 0, duration: s.pre, ease: "power3.out" }, 0);
    const pr = { p: 0 };
    const paint = function () { const y = (1 - pr.p) * 1.04 * H; sh.style.transform = "translateY(" + (y - 120) + "px)"; sh.style.opacity = pr.p >= 1 ? 0 : 1; };
    paint();
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: s.pre, ease: "power3.out", onUpdate: paint }, 0);
  };
  CK.enters["hs-ngan"] = function (s, st) {
    const band = div(s.root, "position:absolute;top:-40px;bottom:-40px;width:96px;z-index:42;pointer-events:none;" +
      "background:linear-gradient(to right, rgba(0,0,0,0), rgba(0,0,0,0) 22px, var(--hs-tab-hi) 22px, var(--hs-tab-mid) 70px, var(--hs-tab-lo) 96px);" +
      "box-shadow:-18px 0 30px rgba(20,10,0,.35)");
    const tab = div(band, "position:absolute;left:-60px;top:300px;width:84px;height:260px;border-radius:14px 0 0 14px;background:linear-gradient(to right,var(--hs-tab-flap),var(--hs-manila));box-shadow:-6px 4px 12px rgba(20,10,0,.3)");
    void tab;
    const pr = { p: 0 };
    const paint = function () {
      const x = W - pr.p * (W + 120);
      st.style.clipPath = pr.p >= 1 ? "none" : "inset(0 0 0 " + Math.max(0, x + 40) + "px)";
      band.style.left = x + "px"; band.style.opacity = pr.p >= 1 ? 0 : 1;
    };
    paint();
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: s.pre, ease: "power2.inOut", onUpdate: paint }, 0);
  };

  window.HS = HS;
})();
