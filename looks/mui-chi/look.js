/* Phong cách «Mũi chỉ» – dụng cụ dùng chung cho các cảnh (window.MC) + chuyển cảnh riêng. Mọi thứ là hàm của thời gian timeline:
   chỉ fromTo / set trên s.tl, không gsap toàn cục, không hẹn giờ, không Math.random (mép răng cưa dùng hạt giống cố định).
   Năng lượng 1–2: chuyển động chậm, chắc; không rung / nảy / chớp.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     mc-rang   cảnh mới được «cắt» vào bằng kéo răng cưa: mép zíc-zắc quét từ trái sang phải            (pre 0,7)
     mc-trai   cảnh mới được trải xuống như cuộn vải lăn từ trên xuống, có lõi cuộn vải ở mép             (pre 0,8)
   Dụng cụ cho cảnh (cảnh riêng của phim – scene: custom – cũng dùng được):
     MC.ready(s, fn)                         chạy bố cục ngay + chạy lại khi phông nạp xong
     MC.fit / MC.wrap / MC.shrink            vừa khung cho chữ dựng bằng CK.text (chép từ TM.fit / VC.fit)
     MC.sew(s, host, d, t, o)                MŨI CHỈ tự khâu theo đường d (SVG path, toạ độ của host), kim dẫn đầu
     MC.rect(x, y, w, h, r, start)           đường khâu quanh một khung chữ nhật (bắt đầu ở góc trái dưới)
     MC.button(host, x, y, size, o)          khuy áo bốn lỗ khâu chỉ chéo (dấu đầu dòng)
     MC.pin(host, x, y, deg, o)              kim gút đầu tròn ghim mảnh vải / ảnh
     MC.hoop(host, cx, cy, r)                khung thêu gỗ hai vòng + ốc đồng
     MC.pinked(el, w, h, sides, seed)        mép vải cắt kéo răng cưa (clip-path tất định)
     MC.count(tl, el, giá trị, t, giây)      số đếm lên, giữ đúng «1.250», «4,8»
     MC.list(chuỗi) · MC.num(v)                                                                                           */
(function () {
  const CK = window.CK; if (!CK) return;
  const MC = {};
  const NS = "http://www.w3.org/2000/svg";
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  /* màu theo bộ áo: đọc token của look.css / variant.css (SVG không nhận var() trong thuộc tính) */
  MC.col = function (name, fb) {
    try { const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim(); if (v) return v; } catch (e) { /* bỏ qua */ }
    return fb || "currentColor";
  };
  MC.div = function (host, css, cls) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; e.style.cssText = css || ""; host.appendChild(e); return e; };

  const FONTS = ['600 80px "MC Serif"', 'italic 500 80px "MC Serif"', '700 40px "MC Sans"', '400 40px "MC Sans"', '400 60px "MC Hand"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮỀ 0123"); }); } catch (e) { /* bỏ qua */ }
  MC.ready = function (s, fn) {
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮỀ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };

  /* ---------- vừa khung ---------- */
  MC.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => el.offsetHeight;
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  MC.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    MC.fit(el, maxW, minPx, maxH, startPx);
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
      units = CK.text(el, raw, "line"); MC.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  MC.shrink = function (el, maxW, minPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = ""; let fs = parseFloat(getComputedStyle(el).fontSize), guard = 80;
    const prev = el.style.width; el.style.whiteSpace = "nowrap"; el.style.width = "max-content";
    while (guard-- > 0 && fs > minPx && el.offsetWidth > maxW + 1) { fs = Math.max(minPx, fs * 0.95); el.style.fontSize = fs + "px"; }
    el.style.width = prev;
    return fs;
  };
  MC.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  MC.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  MC.count = function (tl, el, v, t, dur) {
    const p = MC.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.6, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* ---------- số ngẫu nhiên tất định ---------- */
  MC.rng = function (seed) {
    let a = (seed | 0) || 1;
    return function () { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  };

  /* ---------- SVG ---------- */
  let gid = 0;
  MC.svg = function (host, x, y, w, h, z) {
    const sv = document.createElementNS(NS, "svg"); sv.setAttribute("class", "mc-svg"); sv.setAttribute("data-layout-ignore", "");
    sv.setAttribute("width", w); sv.setAttribute("height", h); sv.setAttribute("viewBox", "0 0 " + w + " " + h);
    sv.style.left = x + "px"; sv.style.top = y + "px"; if (z != null) sv.style.zIndex = z; host.appendChild(sv); return sv;
  };
  const el = function (parent, tag, attrs) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); parent.appendChild(e); return e; };
  MC.el = el;

  /* đường khâu quanh khung chữ nhật, bo góc r, bắt đầu ở góc trái dưới (kim đi lên, sang phải, xuống, về trái) */
  MC.rect = function (x, y, w, h, r) {
    r = r || 0;
    return "M" + x + " " + (y + h - r) + " L" + x + " " + (y + r) + (r ? " Q" + x + " " + y + " " + (x + r) + " " + y : "") +
      " L" + (x + w - r) + " " + y + (r ? " Q" + (x + w) + " " + y + " " + (x + w) + " " + (y + r) : "") +
      " L" + (x + w) + " " + (y + h - r) + (r ? " Q" + (x + w) + " " + (y + h) + " " + (x + w - r) + " " + (y + h) : "") +
      " L" + (x + r) + " " + (y + h) + (r ? " Q" + x + " " + (y + h) + " " + x + " " + (y + h - r) : "");
  };

  /* kim khâu: mũi ở (0,0) chỉ theo trục +x; thân bạc, lỗ kim, đuôi chỉ denim */
  MC.needle = function (parent, thread) {
    const g = el(parent, "g", {}), id = "mcn" + (++gid);
    const defs = el(g, "defs", {});
    defs.innerHTML = '<linearGradient id="' + id + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbfcfd"/><stop offset=".35" stop-color="#c9ced4"/>' +
      '<stop offset=".7" stop-color="#7d858f"/><stop offset="1" stop-color="#4b525b"/></linearGradient>' +
      '<filter id="' + id + 'f" x="-20%" y="-200%" width="140%" height="500%"><feDropShadow dx="3" dy="6" stdDeviation="3" flood-color="' + MC.col("--mc-shade") + '" flood-opacity=".38"/></filter>';
    const body = el(g, "g", { filter: "url(#" + id + "f)" });
    if (thread !== false) el(body, "path", { d: "M-232 0 C -262 4, -292 22, -330 26 C -360 29, -388 22, -410 30", fill: "none", stroke: thread || MC.col("--mc-thread"), "stroke-width": 5.5, "stroke-linecap": "round" });
    el(body, "path", { d: "M0 0 L-34 -3.6 L-214 -5 Q-246 -5 -246 0 Q-246 5 -214 5 L-34 3.6 Z", fill: "url(#" + id + ")" });
    el(body, "rect", { x: -236, y: -1.6, width: 22, height: 3.2, rx: 1.6, fill: "#3a3128" });
    el(body, "path", { d: "M-30 -1.4 L-200 -2.6", stroke: "rgba(255,255,255,.85)", "stroke-width": 1.2, "stroke-linecap": "round", fill: "none" });
    return g;
  };

  /* MŨI CHỈ tự khâu theo đường d trên host (tọa độ px của host). o: {w, h (cỡ svg; mặc định cỡ host), dash [chỉ, khoảng], width,
     color, dur, needle (true), park (kim nằm lại cuối đường), ease, z}. Trả về {svg, paths, end}. */
  MC.sew = function (s, host, d, t, o) {
    o = o || {};
    const w = o.w || host.offsetWidth || 1080, h = o.h || host.offsetHeight || 1920;
    const sv = MC.svg(host, o.x || 0, o.y || 0, w, h, o.z);
    const id = "mcs" + (++gid), dash = o.dash || [26, 15], sw = o.width || 6.5, col = o.color || MC.col("--mc-thread");
    const defs = el(sv, "defs", {});
    const mask = el(defs, "mask", { id: id, maskUnits: "userSpaceOnUse", x: -50, y: -50, width: w + 100, height: h + 100 });
    const mp = el(mask, "path", { d: d, fill: "none", stroke: "#fff", "stroke-width": sw * 5, "stroke-linecap": "butt", "stroke-linejoin": "round" });
    const g = el(sv, "g", { mask: "url(#" + id + ")" });
    const da = dash.join(" ");
    const ps = [mp];
    ps.push(el(g, "path", { d: d, fill: "none", stroke: "rgba(40,28,12,.32)", "stroke-width": sw, "stroke-dasharray": da, "stroke-linecap": "round", transform: "translate(1.6 2.6)" }));
    ps.push(el(g, "path", { d: d, fill: "none", stroke: col, "stroke-width": sw, "stroke-dasharray": da, "stroke-linecap": "round" }));
    ps.push(el(g, "path", { d: d, fill: "none", stroke: o.hi || "rgba(255,255,255,.38)", "stroke-width": Math.max(1.2, sw * 0.28), "stroke-dasharray": da, "stroke-linecap": "round", transform: "translate(-0.8 -1.4)" }));
    const dur = o.dur || 2.2;
    CK.draw(s.tl, mp, t, { dur: dur, ease: o.ease || "none" });
    let nd = null;
    if (o.needle !== false) {
      nd = MC.needle(sv, o.thread);
      const pr = { p: 0 }, park = o.park !== false;
      const place = function (p) {
        const L = mp.getTotalLength(), a = Math.max(0, Math.min(L, p * L)), b = Math.min(L, a + 2), pa = mp.getPointAtLength(a), pb = mp.getPointAtLength(b);
        let ang = Math.atan2(pb.y - pa.y, pb.x - pa.x) * 180 / Math.PI; if (a >= L - 2) { const pc = mp.getPointAtLength(Math.max(0, L - 4)); ang = Math.atan2(pa.y - pc.y, pa.x - pc.x) * 180 / Math.PI; }
        nd.setAttribute("transform", "translate(" + (pa.x + Math.cos(ang * Math.PI / 180) * 30).toFixed(1) + " " + (pa.y + Math.sin(ang * Math.PI / 180) * 30).toFixed(1) + ") rotate(" + ang.toFixed(2) + ") scale(" + (o.nscale || 1.5) + ")");
      };
      place(0);
      s.tl.set(nd, { opacity: 0 }, 0);
      s.tl.set(nd, { opacity: 1 }, t);
      s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: dur, ease: o.ease || "none", onUpdate: function () { place(pr.p); } }, t);
      if (!park) s.tl.fromTo(nd, { opacity: 1 }, { opacity: 0, duration: 0.35, ease: "power1.in", immediateRender: false }, t + dur);
    }
    /* bố cục đổi (phông nạp xong) → vẽ lại đường khâu theo cỡ mới */
    const update = function (d2, w2, h2) {
      ps.forEach(function (p) { p.setAttribute("d", d2); });
      if (w2) { sv.setAttribute("width", w2); sv.setAttribute("height", h2); sv.setAttribute("viewBox", "0 0 " + w2 + " " + h2); }
    };
    return { svg: sv, mask: mp, needle: nd, end: t + dur, update: update };
  };

  /* khuy áo bốn lỗ (màu ngà / sừng), chỉ denim khâu chéo qua lỗ */
  MC.button = function (host, x, y, size, o) {
    o = o || {};
    const sv = MC.svg(host, x, y, size, size), id = "mcb" + (++gid), r = size / 2;
    const tone = o.tone || [MC.col("--mc-btn-1"), MC.col("--mc-btn-2"), MC.col("--mc-btn-3"), MC.col("--mc-btn-4")];
    const defs = el(sv, "defs", {});
    defs.innerHTML = '<radialGradient id="' + id + '" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="' + tone[0] + '"/><stop offset=".5" stop-color="' + tone[1] + '"/>' +
      '<stop offset=".85" stop-color="' + tone[2] + '"/><stop offset="1" stop-color="' + tone[3] + '"/></radialGradient>' +
      '<filter id="' + id + 'f" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="2" dy="5" stdDeviation="3.5" flood-color="' + MC.col("--mc-shade") + '" flood-opacity=".4"/></filter>';
    const g = el(sv, "g", { filter: "url(#" + id + "f)" });
    el(g, "circle", { cx: r, cy: r, r: r * 0.9, fill: "url(#" + id + ")" });
    el(g, "circle", { cx: r, cy: r, r: r * 0.66, fill: "none", stroke: "rgba(80,60,30,.22)", "stroke-width": size * 0.03 });
    el(g, "circle", { cx: r, cy: r, r: r * 0.62, fill: "none", stroke: "rgba(255,255,255,.5)", "stroke-width": size * 0.015 });
    const hp = r * 0.26, hr = size * 0.062, holes = [[-hp, -hp], [hp, -hp], [hp, hp], [-hp, hp]];
    holes.forEach(function (p) { el(g, "circle", { cx: r + p[0], cy: r + p[1], r: hr, fill: MC.col("--mc-btn-hole") }); });
    const tw = size * 0.065, col = o.thread || MC.col("--mc-thread");
    [[0, 2], [1, 3]].forEach(function (pair) {
      const a = holes[pair[0]], b = holes[pair[1]];
      el(g, "line", { x1: r + a[0], y1: r + a[1], x2: r + b[0], y2: r + b[1], stroke: col, "stroke-width": tw, "stroke-linecap": "round" });
      el(g, "line", { x1: r + a[0], y1: r + a[1] - tw * 0.2, x2: r + b[0], y2: r + b[1] - tw * 0.2, stroke: "rgba(255,255,255,.35)", "stroke-width": tw * 0.3, "stroke-linecap": "round" });
    });
    return sv;
  };

  /* kim gút đầu tròn: đầu ở (x,y), thân bạc chếch theo deg */
  MC.pin = function (host, x, y, deg, o) {
    o = o || {};
    const sv = MC.svg(host, x - 40, y - 40, 260, 260), id = "mcp" + (++gid);
    sv.style.transformOrigin = "40px 40px"; sv.style.transform = "rotate(" + (deg || 0) + "deg)";
    const head = o.head || ["#f7f9fc", "#dfe6f1", "#9fb0c8"];
    const defs = el(sv, "defs", {});
    defs.innerHTML = '<radialGradient id="' + id + '" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="' + head[0] + '"/><stop offset=".55" stop-color="' + head[1] + '"/><stop offset="1" stop-color="' + head[2] + '"/></radialGradient>' +
      '<filter id="' + id + 'f" x="-50%" y="-50%" width="200%" height="200%"><feDropShadow dx="3" dy="6" stdDeviation="3" flood-color="' + MC.col("--mc-shade") + '" flood-opacity=".38"/></filter>';
    const g = el(sv, "g", { filter: "url(#" + id + "f)" });
    el(g, "line", { x1: 40, y1: 40, x2: 40 + (o.len || 150), y2: 40, stroke: "#8d949c", "stroke-width": 3.4, "stroke-linecap": "round" });
    el(g, "line", { x1: 40, y1: 39, x2: 40 + (o.len || 150) - 6, y2: 39, stroke: "rgba(255,255,255,.8)", "stroke-width": 1.1 });
    el(g, "circle", { cx: 40, cy: 40, r: o.r || 15, fill: "url(#" + id + ")" });
    return sv;
  };

  /* khung thêu gỗ: hai vòng gỗ sồi + ốc đồng ở đỉnh. Trả về svg (cỡ 2r + 120) */
  MC.hoop = function (host, cx, cy, r, z) {
    const pad = 70, size = 2 * r + 2 * pad, sv = MC.svg(host, cx - r - pad, cy - r - pad, size, size, z), id = "mch" + (++gid), c = r + pad;
    const defs = el(sv, "defs", {});
    defs.innerHTML = '<linearGradient id="' + id + '" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="' + MC.col("--mc-hoop-1") + '"/><stop offset=".3" stop-color="' + MC.col("--mc-hoop-2") + '"/>' +
      '<stop offset=".55" stop-color="' + MC.col("--mc-hoop-3") + '"/><stop offset=".8" stop-color="' + MC.col("--mc-hoop-4") + '"/><stop offset="1" stop-color="' + MC.col("--mc-hoop-5") + '"/></linearGradient>' +
      '<linearGradient id="' + id + 'b" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8a6a2c"/><stop offset=".35" stop-color="#f0d692"/><stop offset=".6" stop-color="#c49a45"/><stop offset="1" stop-color="#7a5a22"/></linearGradient>' +
      '<filter id="' + id + 'f" x="-10%" y="-10%" width="120%" height="120%"><feDropShadow dx="4" dy="12" stdDeviation="9" flood-color="' + MC.col("--mc-shade") + '" flood-opacity=".42"/></filter>';
    const g = el(sv, "g", { filter: "url(#" + id + "f)" });
    el(g, "circle", { cx: c, cy: c, r: r + 13, fill: "none", stroke: "url(#" + id + ")", "stroke-width": 26 });
    el(g, "circle", { cx: c, cy: c, r: r + 1, fill: "none", stroke: "rgba(70,45,15,.45)", "stroke-width": 2 });
    el(g, "circle", { cx: c, cy: c, r: r + 22, fill: "none", stroke: "rgba(255,240,210,.55)", "stroke-width": 2 });
    el(g, "circle", { cx: c, cy: c, r: r + 27, fill: "none", stroke: "rgba(70,45,15,.4)", "stroke-width": 1.6 });
    /* ốc đồng + hai má kẹp */
    el(g, "rect", { x: c - 30, y: c - r - 58, width: 60, height: 34, rx: 6, fill: "url(#" + id + ")", stroke: "rgba(70,45,15,.5)", "stroke-width": 1.5 });
    el(g, "rect", { x: c - 46, y: c - r - 50, width: 92, height: 16, rx: 7, fill: "url(#" + id + "b)" });
    el(g, "circle", { cx: c + 54, cy: c - r - 42, r: 15, fill: "url(#" + id + "b)" });
    el(g, "circle", { cx: c + 54, cy: c - r - 42, r: 6, fill: "rgba(90,60,20,.6)" });
    return sv;
  };

  /* mép vải cắt kéo răng cưa: sides chuỗi gồm t r b l; răng cao a, bước st */
  MC.pinked = function (el2, w, h, sides, a, st) {
    a = a || 10; st = st || 22; sides = sides || "trbl"; const pts = [];
    const tooth = (i) => (i % 2 ? a : 0);
    if (sides.indexOf("t") >= 0) { for (let x = 0, i = 0; x <= w; x += st / 2, i++) pts.push([Math.min(x, w), tooth(i)]); } else pts.push([0, 0], [w, 0]);
    if (sides.indexOf("r") >= 0) { for (let y = st / 2, i = 1; y <= h; y += st / 2, i++) pts.push([w - tooth(i), Math.min(y, h)]); } else pts.push([w, h]);
    if (sides.indexOf("b") >= 0) { for (let x = w - st / 2, i = 1; x >= 0; x -= st / 2, i++) pts.push([Math.max(x, 0), h - tooth(i)]); } else pts.push([0, h]);
    if (sides.indexOf("l") >= 0) { for (let y = h - st / 2, i = 1; y > 0; y -= st / 2, i++) pts.push([tooth(i), y]); }
    el2.style.clipPath = "polygon(" + pts.map((p) => p[0].toFixed(1) + "px " + p[1].toFixed(1) + "px").join(",") + ")";
  };

  /* đặt một mảnh vải / ảnh xuống bàn: hạ từ trên, hơi xoay */
  MC.lay = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    tl.fromTo(els, { y: o.y == null ? -60 : o.y, rotation: o.r0 || 0, scale: o.s0 || 1.04, opacity: o.fade === false ? 1 : 0 },
      { y: 0, rotation: o.r || 0, scale: 1, opacity: 1, duration: o.dur || 0.9, ease: o.ease || "power3.out", stagger: o.stagger || 0.12 }, t);
    return t + (o.dur || 0.9);
  };

  /* ---------- chuyển cảnh riêng ---------- */
  CK.enters["mc-rang"] = function (s, st) {
    const H = 1920, tooth = 34, a = 30, pr = { p: 0 };
    const poly = function (X) {
      const pts = ["-10px -10px", (X).toFixed(1) + "px -10px"];
      for (let y = 0, i = 0; y <= H + tooth; y += tooth / 2, i++) pts.push((X + (i % 2 ? a : 0)).toFixed(1) + "px " + y + "px");
      pts.push("-10px " + (H + 20) + "px");
      return "polygon(" + pts.join(",") + ")";
    };
    st.style.clipPath = poly(-60);
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: s.pre, ease: "power2.inOut", onUpdate: function () { st.style.clipPath = pr.p >= 1 ? "none" : poly(-60 + pr.p * 1180); } }, 0);
  };
  CK.enters["mc-trai"] = function (s, st) {
    const roll = MC.div(s.root, "position:absolute;left:-20px;right:-20px;top:0;height:86px;z-index:42;pointer-events:none;box-shadow:0 18px 26px rgba(20,14,6,.45)", "mc-denim-flat");
    MC.div(roll, "position:absolute;inset:0;background:linear-gradient(to bottom, rgba(10,16,30,.55), rgba(255,255,255,.2) 30%, rgba(255,255,255,.04) 50%, rgba(10,16,30,.55) 92%)");
    s.tl.fromTo(st, { clipPath: "inset(0% 0% 100% 0%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: s.pre, ease: "power2.inOut" }, 0);
    s.tl.fromTo(roll, { y: -86, opacity: 1 }, { y: 1920, duration: s.pre, ease: "power2.inOut" }, 0);
    s.tl.set(roll, { opacity: 0 }, s.pre);
  };

  window.MC = MC;
})();
