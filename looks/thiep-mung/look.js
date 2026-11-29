/* Phong cách «Thiệp mừng» (hướng «Giấy in nổi») – dụng cụ dùng chung cho các cảnh (window.TM) + chuyển cảnh riêng. Mọi thứ là
   hàm của thời gian timeline: chỉ fromTo / set trên s.tl, không gsap toàn cục, không hẹn giờ, không Math.random (mép giấy xé dùng
   hạt giống cố định). Năng lượng 2 nhưng điềm tĩnh: chuyển động rõ, chậm, không rung / nảy / chớp, không giấy hoa vụn, không nơ.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     tm-nap   cảnh mới mở ra theo hình chữ V từ mép trên xuống – như nắp phong bì vừa được mở           (pre 0,7)
     tm-mo    cảnh mới mở ra như trang thiệp gấp: xoay quanh mép trái về phía máy                        (pre 0,8)
   Dụng cụ cho cảnh (cảnh riêng của phim – scene: custom – cũng dùng được):
     TM.ready(s, fn)                       chạy bố cục ngay + chạy lại khi phông nạp xong
     TM.fit / TM.wrap / TM.shrink          vừa khung cho chữ dựng bằng CK.text (chép từ VC.fit / VC.wrap của «Vững chãi»)
     TM.fillLines(đơn vị, w, max, min)     mỗi dòng tự co giãn cho vừa bề rộng w
     TM.write(tl, đơn vị, t, o)            chữ ký viết tay: từng dòng lộ từ trái sang phải như đang được viết
     TM.deckle(el, w, h, seed) · TM.print(el, seed)   mép giấy xé (tất định); print = bọc thêm lớp bóng để mép xé có bóng đổ
     TM.svg / TM.foilGrad / TM.path        nét nhũ vàng mảnh (SVG)
     TM.count(tl, el, giá trị, t, giây)    số đếm lên, giữ đúng «1.250», «4,8»
     TM.list(chuỗi) · TM.times(chuỗi, n, t0, gap)                                                                        */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const TM = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, css, cls) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; e.style.cssText = css || ""; host.appendChild(e); return e; };
  TM.div = div;

  const FONTS = ['700 80px "TM Sign"', '500 80px "TM Serif"', 'italic 300 80px "TM Serif"', 'italic 400 80px "TM Serif"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮỀ 0123"); }); } catch (e) { /* bỏ qua */ }
  /* chữ đề in hoa giãn (.tm-k) không bao giờ tràn hộp của nó: thu cỡ (≥ 28 px) sau mỗi lần bố cục */
  const fitKickers = function (s) {
    s.$$(".tm-k").forEach(function (el) { if (!el.getClientRects().length || !el.textContent) return; const bw = el.clientWidth; if (bw > 60) TM.shrink(el, bw, 28); });
  };
  TM.ready = function (s, fn0) {
    const fn = function () { fn0(); fitKickers(s); };
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮỀ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };
  TM.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * ratio : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  TM.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    TM.fit(el, maxW, minPx, maxH, startPx);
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
      units = CK.text(el, raw, "line"); TM.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  TM.shrink = function (el, maxW, minPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = ""; let fs = parseFloat(getComputedStyle(el).fontSize), guard = 80;
    const prev = el.style.width; el.style.whiteSpace = "nowrap"; el.style.width = "max-content";
    while (guard-- > 0 && fs > minPx && el.offsetWidth > maxW + 1) { fs = Math.max(minPx, fs * 0.95); el.style.fontSize = fs + "px"; }
    el.style.width = prev;
    return fs;
  };
  TM.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  TM.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };
  TM.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  TM.count = function (tl, el, v, t, dur) {
    const p = TM.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.6, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* ---------- chữ ---------- */
  /* chữ viết tay: mỗi dòng (mặt nạ .ck-m của CK.text) lộ từ trái sang phải – mặt nạ dôi trên / dưới để dấu không bị cắt */
  TM.write = function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const masks = units.map((u) => (u.parentNode && u.parentNode.classList && u.parentNode.classList.contains("ck-m") ? u.parentNode : u));
    const st = o.stagger == null ? 0.3 : o.stagger, d = o.dur || 1.0;
    tl.fromTo(masks, { clipPath: "inset(-40% 100% -40% -6%)" }, { clipPath: "inset(-40% -6% -40% -6%)", duration: d, ease: o.ease || "power1.inOut", stagger: st }, t);
    return t + d + (masks.length - 1) * st;
  };

  /* ---------- số ngẫu nhiên tất định (mép giấy xé) ---------- */
  TM.rng = function (seed) {
    let a = (seed | 0) || 1;
    return function () { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  };
  /* ---------- nét nhũ vàng ---------- */
  let gid = 0;
  const NS = "http://www.w3.org/2000/svg";
  TM.svg = function (host, x, y, w, h, cls) {
    const sv = document.createElementNS(NS, "svg"); sv.setAttribute("class", "tm-svg" + (cls ? " " + cls : "")); sv.setAttribute("data-layout-ignore", "");
    sv.setAttribute("width", w); sv.setAttribute("height", h); sv.setAttribute("viewBox", "0 0 " + w + " " + h);
    sv.style.left = x + "px"; sv.style.top = y + "px"; host.appendChild(sv); return sv;
  };
  TM.foilGrad = function (sv, vertical) {
    const id = "tmfoil" + (++gid) + "x" + Math.floor(Math.abs(Number(sv.getAttribute("width")) * 7 + Number(sv.getAttribute("height")))) ;
    const defs = document.createElementNS(NS, "defs");
    /* userSpaceOnUse: nét thẳng ngang / dọc có hộp bao cao 0 – objectBoundingBox sẽ làm nét biến mất */
    const w = Number(sv.getAttribute("width")) || 100, h = Number(sv.getAttribute("height")) || 100;
    defs.innerHTML = '<linearGradient id="' + id + '" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="' + (vertical ? w * 0.3 : w) + '" y2="' + (vertical ? h : Math.min(h, w * 0.35)) + '">' +
      '<stop offset="0" style="stop-color:var(--tm-foil-1)"/><stop offset=".22" style="stop-color:var(--tm-foil-2)"/><stop offset=".4" style="stop-color:var(--tm-foil-3)"/>' +
      '<stop offset=".55" style="stop-color:var(--tm-foil-4)"/><stop offset=".72" style="stop-color:var(--tm-foil-5)"/><stop offset=".9" style="stop-color:var(--tm-foil-6)"/><stop offset="1" style="stop-color:var(--tm-foil-1)"/></linearGradient>';
    sv.appendChild(defs); return "url(#" + id + ")";
  };
  TM.path = function (sv, d, stroke, wdt, fill) {
    const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("fill", fill || "none");
    if (stroke) { p.setAttribute("stroke", stroke); p.setAttribute("stroke-width", wdt || 4); p.setAttribute("stroke-linecap", "round"); p.setAttribute("stroke-linejoin", "round"); }
    sv.appendChild(p); return p;
  };
  /* nét uốn lượn có hạt thoi ở giữa, rộng w; trả về các nét để CK.draw */
  /* ---------- giấy mép xé, ảnh in ---------- */
  /* mép giấy xé thủ công (deckle): clip-path đa giác răng nhỏ, tất định theo seed, quanh hộp w×h */
  TM.deckle = function (el, w, h, seed, amp) {
    const r = TM.rng(seed || 5), a = amp || 7, pts = [], st = 14;
    for (let x = 0; x <= w; x += st) pts.push([x, r() * a]);
    for (let y = st; y <= h; y += st) pts.push([w - r() * a, y]);
    for (let x = w - st; x >= 0; x -= st) pts.push([x, h - r() * a]);
    for (let y = h - st; y > 0; y -= st) pts.push([r() * a, y]);
    el.style.clipPath = "polygon(" + pts.map((p) => p[0].toFixed(1) + "px " + p[1].toFixed(1) + "px").join(",") + ")";
  };
  /* ảnh in / tấm giấy mép xé CÓ bóng: bọc el trong .tm-print-sh (bóng drop-shadow – clip-path của el không cắt mất bóng) */
  TM.print = function (el, seed, amp) {
    if (!el) return el;
    const sh = document.createElement("div"); sh.className = "tm-print-sh"; sh.setAttribute("data-layout-ignore", "");
    el.parentNode.insertBefore(sh, el); sh.appendChild(el);
    TM.deckle(el, el.offsetWidth, el.offsetHeight, seed, amp);
    return el;
  };
  /* mỗi dòng (đơn vị CK.text "line") tự co giãn cỡ chữ cho vừa bề rộng w */
  TM.fillLines = function (units, w, maxPx, minPx) {
    units.forEach(function (u) {
      u.style.fontSize = maxPx + "px"; const ww = u.offsetWidth || 1;
      u.style.fontSize = Math.max(minPx || 60, Math.min(maxPx, maxPx * w / ww)).toFixed(1) + "px";
    });
  };

  /* ---------- chuyển cảnh riêng ---------- */
  CK.enters["tm-nap"] = function (s, st) {
    s.tl.fromTo(st, { clipPath: "polygon(0% 0%, 100% 0%, 50% 0%)" }, { clipPath: "polygon(-110% 0%, 210% 0%, 50% 320%)", duration: s.pre, ease: "power2.inOut" }, 0);
  };
  CK.enters["tm-mo"] = function (s, st) {
    const sh = div(s.root, "position:absolute;inset:0;z-index:41;pointer-events:none;background:linear-gradient(to right, rgba(var(--tm-shade-rgb),.32), rgba(var(--tm-shade-rgb),0) 60%)");
    s.tl.fromTo(st, { rotationY: -96, transformPerspective: 2600, transformOrigin: "0% 50%" }, { rotationY: 0, duration: s.pre, ease: "power2.out" }, 0);
    s.tl.fromTo(sh, { opacity: 1 }, { opacity: 0, duration: s.pre, ease: "sine.in" }, 0);
  };

  window.TM = TM;
})();
