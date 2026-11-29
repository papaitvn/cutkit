/* Phong cách «Ngày vui» – cưới hỏi, đính hôn, sự kiện, studio ảnh, tiệm hoa. Dụng cụ dùng chung cho các cảnh (window.NV) +
   chuyển cảnh riêng. Mọi thứ là hàm của thời gian timeline: chỉ fromTo / set trên s.tl, không gsap toàn cục, không hẹn giờ.
   Chất liệu: vải lanh (nền), ảnh in viền trắng đặt xuống như trang album, giấy can (vellum) mờ đục, hoa ép (bóng hoa phẳng),
   thiệp hẹn ngày, sáp niêm phong đỏ rượu, vệt sáng mềm quét qua. Năng lượng 1: chậm, êm – không rung, không nảy, không chớp.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     nv-vellum   một tấm giấy can kéo lên phủ khung rồi đi tiếp, cảnh mới nằm sẵn bên dưới           (pre 0,9)
     nv-trang    lật trang album: cảnh mới trượt vào từ phải, mép trang có bóng mềm                  (pre 0,9)
     nv-sang     vệt sáng ấm quét chéo qua khung trong lúc hai cảnh hoà vào nhau                    (pre 0,8)
   Dụng cụ cho cảnh (cả cảnh riêng của phim – scene: custom – cũng dùng được):
     NV.ready(s, fn)                  chạy bố cục ngay + chạy lại khi phông nạp xong (fn chỉ đổi style)
     NV.fit / NV.wrap                 vừa khung cho chữ dựng bằng CK.text (chép từ VC.fit / VC.wrap của «Vững chãi»)
     NV.ink(tl, đơn vị, t, o)         chữ hiện như mực viết: mỗi dòng lộ từ trái sang phải (mặt nạ clip-path), chậm
     NV.write(tl, el, t, o)           tên / chữ viết tay (Dancing Script) lộ dần từ trái sang phải như đang được viết
     NV.lay(tl, ảnh in, t, o)         tấm ảnh in được ĐẶT XUỐNG mặt vải: hơi to + bóng xa → đúng cỡ + bóng sát, xoay data-r độ
     NV.corners(ảnh in)               bốn góc dán ảnh album màu đỏ rượu
     NV.press(s)                      vẽ hoa ép vào mọi .nv-press[data-kind = euca | fern | flower | breath | leaf]
     NV.pressIn(tl, els, t)           hoa ép hiện tại chỗ + xoay rất chậm suốt cảnh
     NV.sweep(tl, host, t, o)         vệt sáng mềm quét chéo qua host (ảnh / thiệp)
     NV.count(tl, el, giá trị, t, giây) số đếm lên, giữ đúng «1.250», «4,8»
     NV.list(chuỗi) · NV.times(chuỗi, n, t0, gap)                                                                       */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const NV = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, css, cls) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; e.style.cssText = css; host.appendChild(e); return e; };

  const FONTS = ['500 80px "NV Serif"', '400 80px "NV Serif"', 'italic 500 80px "NV Serif"', '600 80px "NV Script"', '700 80px "NV Script"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮỀ 0123"); }); } catch (e) { /* bỏ qua */ }
  NV.ready = function (s, fn) {
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮỀ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };
  NV.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * ratio : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  NV.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    NV.fit(el, maxW, minPx, maxH, startPx);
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
      units = CK.text(el, raw, "line"); NV.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  /* chữ một dòng (tên viết tay, nhãn): thu cỡ tới khi vừa rộng */
  NV.shrink = function (el, maxW, minPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = ""; let fs = parseFloat(getComputedStyle(el).fontSize), guard = 80;
    /* đo bề rộng CHỮ (max-content), không phải bề rộng hộp – hộp có left/right cố định luôn rộng bằng chỗ của nó */
    const prev = el.style.width; el.style.whiteSpace = "nowrap"; el.style.width = "max-content";
    while (guard-- > 0 && fs > minPx && el.offsetWidth > maxW + 1) { fs = Math.max(minPx, fs * 0.95); el.style.fontSize = fs + "px"; }
    el.style.width = prev;
    return fs;
  };
  NV.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  NV.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };
  NV.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  NV.count = function (tl, el, v, t, dur) {
    const p = NV.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.6, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* ---------- chuyển động của phong cách ---------- */
  /* chữ như mực: từng dòng lộ ra từ trái sang phải (mặt nạ .ck-m giữ chỗ cho dấu) */
  NV.ink = function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const masks = units.map((u) => u.parentNode);
    const st = o.stagger == null ? 0.26 : o.stagger, d = o.dur || 1.15;
    tl.fromTo(masks, { clipPath: "inset(-60% 100% -20% 0%)" }, { clipPath: "inset(-60% 0% -20% 0%)", duration: d, ease: o.ease || "power2.inOut", stagger: st }, t);
    return t + d + (masks.length - 1) * st;
  };
  /* chữ viết tay (một khối): lộ dần từ trái sang phải; khối có đệm trên / dưới nên dấu chồng không bị cắt */
  NV.write = function (tl, el, t, o) {
    o = o || {}; const els = arr(el); if (!els.length) return t; const d = o.dur || 1.3;
    tl.fromTo(els, { clipPath: "inset(-30% 100% -30% -4%)" }, { clipPath: "inset(-30% -4% -30% -4%)", duration: d, ease: o.ease || "power1.inOut", stagger: o.stagger || 0 }, t);
    return t + d;
  };
  const SH0 = "0px 70px 90px rgba(70, 42, 32, 0.10), 0px 6px 10px rgba(70, 42, 32, 0.04)";
  const SH1 = "0px 16px 30px rgba(70, 42, 32, 0.26), 0px 2px 5px rgba(70, 42, 32, 0.20)";
  /* tấm ảnh in được đặt xuống: hơi to, bóng xa, lệch góc → nằm xuống mặt vải. Góc xoay cuối = data-r (độ). */
  NV.lay = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t; const d = o.dur || 1.35, st = o.stagger || 0;
    els.forEach(function (el, i) {
      const r = Number(el.dataset.r || 0), dr = o.dr == null ? (i % 2 ? -3 : 3) : o.dr, at = t + i * st;
      tl.fromTo(el, { scale: o.from || 1.1, y: o.y == null ? -36 : o.y, x: o.x || 0, rotation: r + dr, boxShadow: SH0 },
        { scale: 1, y: 0, x: 0, rotation: r, boxShadow: SH1, duration: d, ease: "power2.out" }, at);
      tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: Math.min(0.55, d * 0.45), ease: "sine.out" }, at);
    });
    return t + d + (els.length - 1) * st;
  };
  /* đặt ảnh in xuống ngay (khung đầu đã có) – chỉ lắng nhẹ về chỗ; dùng cho thứ nằm dưới phụ đề */
  NV.settle = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t; const d = o.dur || 1.4;
    els.forEach(function (el) { const r = Number(el.dataset.r || 0);
      tl.fromTo(el, { scale: 1.035, rotation: r + (o.dr || 1.2), boxShadow: SH0 }, { scale: 1, rotation: r, boxShadow: SH1, duration: d, ease: "power2.out" }, t); });
    return t + d;
  };
  NV.corners = function (print) {
    ["tl", "tr", "bl", "br"].forEach(function (k) { div(print, "", "nv-corner nv-c-" + k); });
  };

  /* ---------- hoa ép (bóng hoa phẳng, tô kín – không phải nét vẽ) ---------- */
  const P = {};
  /* nhành bạch đàn: thân cong + cặp lá tròn nhỏ dần về ngọn */
  P.euca = function (c1, c2) {
    let s = '<path d="M100 396 C 96 300, 112 210, 92 110 S 104 30, 112 6" fill="none" stroke="' + c2 + '" stroke-width="4" stroke-linecap="round"/>';
    const pts = [[99, 360, 30], [97, 318, 29], [100, 276, 27], [104, 236, 25], [101, 196, 23], [95, 156, 21], [93, 118, 18], [97, 84, 15], [104, 52, 12], [110, 26, 9]];
    pts.forEach(function (p, i) {
      const side = i % 2 ? 1 : -1, x = p[0] + side * p[2] * 0.95, y = p[1] - 4;
      s += '<ellipse cx="' + x + '" cy="' + y + '" rx="' + p[2] + '" ry="' + (p[2] * 0.86) + '" fill="' + (i % 3 ? c1 : c2) + '" opacity="' + (0.82 + (i % 2) * 0.12) + '"/>';
      if (i < 7) s += '<ellipse cx="' + (p[0] - side * p[2] * 0.8) + '" cy="' + (p[1] - 22) + '" rx="' + (p[2] * 0.72) + '" ry="' + (p[2] * 0.62) + '" fill="' + c1 + '" opacity="0.78"/>';
    });
    return s;
  };
  /* nhành dương xỉ / lá dài */
  P.fern = function (c1, c2) {
    let s = '<path d="M100 398 C 104 300, 96 190, 104 4" fill="none" stroke="' + c2 + '" stroke-width="3.5" stroke-linecap="round"/>';
    for (let i = 0; i < 14; i++) {
      const y = 370 - i * 25, len = 74 - i * 4.4, side = i % 2 ? 1 : -1, x = 101 + (i % 3) - 1;
      s += '<path d="M' + x + ' ' + y + ' Q ' + (x + side * len * 0.55) + ' ' + (y - 30) + ' ' + (x + side * len) + ' ' + (y - 16) + ' Q ' + (x + side * len * 0.5) + ' ' + (y - 6) + ' ' + x + ' ' + y + ' Z" fill="' + (i % 2 ? c1 : c2) + '" opacity="0.88"/>';
      s += '<path d="M' + x + ' ' + (y - 10) + ' Q ' + (x - side * len * 0.5) + ' ' + (y - 38) + ' ' + (x - side * len * 0.9) + ' ' + (y - 26) + ' Q ' + (x - side * len * 0.45) + ' ' + (y - 14) + ' ' + x + ' ' + (y - 10) + ' Z" fill="' + c1 + '" opacity="0.8"/>';
    }
    return s;
  };
  /* bông hoa năm cánh (hoa hồng dại ép) */
  P.flower = function (c1, c2) {
    let s = '<path d="M100 398 C 104 330, 92 280, 100 214" fill="none" stroke="' + c2 + '" stroke-width="4" stroke-linecap="round"/>' +
      '<path d="M99 320 Q 60 300 50 262 Q 86 270 99 320 Z" fill="' + c2 + '" opacity="0.85"/>';
    for (let i = 0; i < 5; i++) {
      const a = (i * 72 - 90) * Math.PI / 180, cx = 100 + Math.cos(a) * 40, cy = 150 + Math.sin(a) * 40;
      s += '<ellipse cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" rx="44" ry="34" transform="rotate(' + (i * 72) + ' ' + cx.toFixed(1) + ' ' + cy.toFixed(1) + ')" fill="' + c1 + '" opacity="0.9"/>';
    }
    s += '<circle cx="100" cy="150" r="20" fill="' + c2 + '" opacity="0.9"/>';
    return s;
  };
  /* hoa baby: cành mảnh + chùm chấm tròn */
  P.breath = function (c1, c2) {
    let s = "";
    const br = [[100, 398, 96, 60], [98, 300, 40, 90], [99, 260, 160, 110], [97, 200, 60, 30], [96, 170, 150, 40]];
    br.forEach(function (b) { s += '<path d="M' + b[0] + ' ' + b[1] + ' Q ' + ((b[0] + b[2]) / 2 + 6) + ' ' + ((b[1] + b[3]) / 2) + ' ' + b[2] + ' ' + b[3] + '" fill="none" stroke="' + c2 + '" stroke-width="2.6"/>'; });
    const dots = [[96, 60], [84, 48], [108, 46], [92, 34], [104, 70], [40, 90], [30, 78], [50, 76], [36, 102], [160, 110], [170, 98], [150, 98], [166, 122], [60, 30], [70, 20], [50, 22], [150, 40], [140, 30], [160, 30], [118, 58], [76, 62]];
    dots.forEach(function (d, i) { s += '<circle cx="' + d[0] + '" cy="' + d[1] + '" r="' + (7 + (i % 3) * 2) + '" fill="' + c1 + '" opacity="0.92"/>'; });
    return s;
  };
  /* một chiếc lá lớn đơn */
  P.leaf = function (c1, c2) {
    return '<path d="M100 396 C 30 300, 34 120, 100 10 C 166 120, 170 300, 100 396 Z" fill="' + c1 + '" opacity="0.9"/>' +
      '<path d="M100 392 L 100 30" stroke="' + c2 + '" stroke-width="3.5" fill="none"/>';
  };
  const TONES = {
    euca: ["var(--nv-euca)", "var(--nv-euca-deep)"], blush: ["var(--nv-blush-deep)", "var(--nv-euca-deep)"],
    wine: ["rgba(255, 220, 226, .16)", "rgba(255, 220, 226, .24)"], cream: ["rgba(255, 250, 244, .62)", "rgba(255, 250, 244, .8)"]
  };
  NV.press = function (s) {
    s.$$(".nv-press").forEach(function (el) {
      const k = el.dataset.kind || "euca", t = TONES[el.dataset.tone || (k === "flower" || k === "breath" ? "blush" : "euca")] || TONES.euca;
      el.innerHTML = '<svg viewBox="0 0 200 400" preserveAspectRatio="xMidYMid meet" style="width:100%;height:100%;overflow:visible">' + (P[k] || P.euca)(t[0], t[1]) + "</svg>";
    });
  };
  NV.pressIn = function (tl, els, t, D, o) {
    o = o || {}; els = arr(els); if (!els.length) return;
    els.forEach(function (el, i) {
      const r = Number(el.dataset.r || 0);
      tl.fromTo(el, { opacity: 0 }, { opacity: el.dataset.op ? Number(el.dataset.op) : 1, duration: 0.9, ease: "sine.out" }, t + i * (o.stagger || 0.12));
      tl.fromTo(el, { rotation: r - 2.5 }, { rotation: r + 2.5, duration: D, ease: "sine.inOut" }, 0);
    });
  };
  /* vệt sáng mềm quét chéo (không phải chớp: biên độ thấp, chậm) */
  NV.sweep = function (tl, host, t, o) {
    o = o || {}; if (!host) return;
    const g = div(host, "position:absolute;left:0;top:-20%;width:70%;height:140%;pointer-events:none;z-index:5;mix-blend-mode:screen;" +
      "background:linear-gradient(100deg, rgba(255,246,236,0) 0%, rgba(255,246,236," + (o.a || 0.34) + ") 48%, rgba(255,246,236,0) 100%)");
    tl.fromTo(g, { xPercent: -160 }, { xPercent: 230, duration: o.dur || 2.4, ease: "sine.inOut" }, t);
  };

  /* ---------- chuyển cảnh ---------- */
  /* tấm giấy can kéo lên phủ khung (cảnh cũ mờ đi sau nó), rồi đi tiếp lên trên để lộ cảnh mới */
  CK.enters["nv-vellum"] = function (s, st) {
    const d = s.pre, a = d * 0.5, b = d - a;
    const sh = div(s.root, "position:absolute;left:0;top:0;width:" + W + "px;height:" + (H + 260) + "px;z-index:40;pointer-events:none;" +
      "background:linear-gradient(to bottom, rgba(250,246,240,0) 0px, rgba(250,246,240,.94) 220px, rgba(250,246,240,.96) " + (H + 40) + "px, rgba(250,246,240,0) " + (H + 260) + "px)");
    s.tl.fromTo(sh, { y: H }, { y: -130, duration: a, ease: "power2.in" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.02, ease: "none" }, Math.max(0, a - 0.02));
    s.tl.fromTo(sh, { y: -130 }, { y: -H - 300, duration: b, ease: "power2.out", immediateRender: false }, a);
  };
  /* lật trang album: trang mới trượt vào từ phải, mép trái có bóng mềm */
  CK.enters["nv-trang"] = function (s, st) {
    const sh = div(s.root, "position:absolute;left:-90px;top:0;width:90px;height:" + H + "px;z-index:41;pointer-events:none;" +
      "background:linear-gradient(to left, rgba(60,36,30,.30), rgba(60,36,30,0))");
    s.tl.fromTo(st, { x: W }, { x: 0, duration: s.pre, ease: "power2.inOut" }, 0);
    s.tl.fromTo(sh, { x: W }, { x: 0, duration: s.pre, ease: "power2.inOut" }, 0);
    s.tl.fromTo(sh, { opacity: 1 }, { opacity: 0, duration: 0.25, ease: "sine.out", immediateRender: false }, s.pre);
  };
  /* vệt sáng ấm quét chéo trong lúc hai cảnh hoà vào nhau */
  CK.enters["nv-sang"] = function (s, st) {
    const d = s.pre;
    const g = div(s.root, "position:absolute;left:-40%;top:-30%;width:80%;height:160%;z-index:41;pointer-events:none;" +
      "background:linear-gradient(100deg, rgba(255,247,238,0) 0%, rgba(255,247,238,.55) 50%, rgba(255,247,238,0) 100%)");
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: d * 0.8, ease: "sine.inOut" }, d * 0.15);
    s.tl.fromTo(g, { xPercent: -80 }, { xPercent: 260, duration: d + 0.35, ease: "sine.inOut" }, 0);
  };

  window.NV = NV;
})();
