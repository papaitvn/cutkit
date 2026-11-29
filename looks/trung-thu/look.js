/* Phong cách «Trung thu» – dụng cụ dùng chung cho các cảnh (window.TT) + chuyển cảnh riêng.
   Đêm chàm sâu, đèn lồng cam, trăng rằm vàng nhạt. Mọi thứ là hàm của thời gian timeline: chỉ fromTo / set trên s.tl,
   không gsap toàn cục, không hẹn giờ, không ngẫu nhiên.
   Chuyển động của phong cách: trăng LÊN chậm và nở to (power2.out ~1,4 s), đèn ông sao ĐUNG ĐƯA MỘT LẦN rồi đứng
   (dao động tắt dần, sine), mây trôi rất chậm ngang mặt trăng, dải hoạ tiết hộp bánh mở ngang. Không nảy, không rung, không chớp.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     tt-trang  một vầng trăng nở từ giữa khung che kín cảnh cũ, cảnh mới mở ra trong vòng tròn giữa lòng trăng  (pre 0,9)
     tt-may    dải mây chàm có mép mây cuộn trôi từ dưới lên che khung rồi đi tiếp, cảnh mới nằm sẵn bên dưới  (pre 0,9)
   Dụng cụ cho cảnh (cảnh riêng của phim – scene: custom – cũng dùng được):
     TT.ready(s, fn)                      bố cục ngay + chạy lại khi phông nạp xong (fn chỉ đổi style, không thêm tween)
     TT.fit(el, rộng, cỡ nhỏ nhất, cao, cỡ đầu)   như CK.fit nhưng gọi lại được; «cao» = số dòng × line-height
     TT.wrap(el, đơn vị, rộng, cỡ nhỏ nhất, cao, cỡ đầu, cỡ ưa)  TT.fit + tự ngắt đôi dòng còn quá rộng ở «cỡ ưa»; trả về đơn vị mới
     TT.count(tl, el, giá trị, t, giây)    số đếm lên, giữ đúng «1.250» / «4,8»
     TT.list(chuỗi) · TT.times(chuỗi, n, t0, bước)
     TT.star(host, {x, y, size, len, glow})   treo một chiếc đèn ông sao (dây dài len từ y) – trả về phần tử để đung đưa
     TT.swing(tl, el, t, {amp, dur})       đung đưa MỘT LẦN quanh đầu dây rồi đứng yên
     TT.rise(tl, el, t, {dur, from})       trăng / khối tròn lên từ dưới, nở dần                                         */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const TT = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, css, cls) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; e.style.cssText = css; host.appendChild(e); return e; };

  const FONTS = ['400 80px "TT Display"', '700 40px "TT Sans"', '600 40px "TT Sans"', '500 40px "TT Sans"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮ 0123"); }); } catch (e) { /* bỏ qua */ }
  TT.ready = function (s, fn) {
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };
  TT.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * ratio : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  TT.wrap = function (el, units, maxW, minPx, maxH, startPx, prefPx) {
    const m0 = prefPx || minPx;                                      /* ngắt dòng trước khi chữ nhỏ hơn prefPx */
    TT.fit(el, maxW, m0, prefPx ? 0 : maxH, startPx);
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
      units = CK.text(el, raw, "line"); TT.fit(el, maxW, m0, prefPx ? 0 : maxH, startPx);
    }
    if (prefPx) TT.fit(el, maxW, minPx, maxH, startPx);
    return units;
  };
  TT.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  TT.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };
  TT.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  TT.count = function (tl, el, v, t, dur) {
    const p = TT.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.3, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* ---------- đèn ông sao ---------- */
  const starPts = function (R, r) {
    const p = []; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? r : R; p.push([Math.cos(a) * q, Math.sin(a) * q]); }
    return p;
  };
  let uid = 0;
  TT.starSVG = function (glow) {
    const id = "tts" + (++uid), P = starPts(92, 38), poly = P.map((x) => x[0].toFixed(1) + "," + x[1].toFixed(1)).join(" ");
    const ribs = P.filter((_, i) => i % 2 === 0).map((x) => '<line x1="0" y1="0" x2="' + x[0].toFixed(1) + '" y2="' + x[1].toFixed(1) + '"/>').join("");
    const inner = P.filter((_, i) => i % 2 === 1).map((x) => x[0].toFixed(1) + "," + x[1].toFixed(1)).join(" ");
    /* tua giấy ở hai cánh ngang */
    const tas = [P[2], P[8]].map((x) => { const sx = x[0] > 0 ? 1 : -1; let g = ""; for (let k = 0; k < 5; k++) { const ox = x[0] + sx * (2 + k * 4); g += '<line x1="' + ox.toFixed(1) + '" y1="' + (x[1] + 2).toFixed(1) + '" x2="' + (ox + sx * 6).toFixed(1) + '" y2="' + (x[1] + 46 - k * 3).toFixed(1) + '"/>'; } return g; }).join("");
    return '<svg viewBox="-120 -120 240 240" width="100%" height="100%" style="overflow:visible">' +
      '<defs><radialGradient id="' + id + 'g" cx=".5" cy=".5" r=".5"><stop offset="0" style="stop-color:var(--tt-glow)" stop-opacity="' + (glow ? .55 : 0) + '"/><stop offset="1" style="stop-color:var(--tt-lantern)" stop-opacity="0"/></radialGradient>' +
      '<linearGradient id="' + id + 'f" x1="0" y1="-1" x2="0" y2="1"><stop offset="0" style="stop-color:var(--tt-lantern-hi)"/><stop offset=".55" style="stop-color:var(--tt-lantern)"/><stop offset="1" style="stop-color:var(--tt-lantern-lo)"/></linearGradient></defs>' +
      '<circle r="118" fill="url(#' + id + 'g)"/>' +
      '<polygon points="' + poly + '" fill="url(#' + id + 'f)" style="stroke:var(--tt-paper-edge)" stroke-width="5" stroke-linejoin="round"/>' +
      '<polygon points="' + inner + '" style="fill:var(--tt-paper-in)" fill-opacity=".55" stroke="none"/>' +
      '<g style="stroke:var(--tt-paper-rib)" stroke-width="3" stroke-linecap="round" opacity=".85">' + ribs + '</g>' +
      '<circle r="15" style="fill:var(--tt-paper-core)"/>' +
      '<g style="stroke:var(--tt-paper-in)" stroke-width="3" stroke-linecap="round">' + tas + '</g></svg>';
  };
  /* treo một chiếc đèn: dây từ (x, y) dài len, đèn cỡ size. Trả về phần tử treo (xoay quanh đầu dây). */
  TT.star = function (host, o) {
    o = o || {}; const size = o.size || 200, len = o.len == null ? 160 : o.len;
    const w = div(host, "position:absolute;left:" + (o.x - size / 2) + "px;top:" + o.y + "px;width:" + size + "px;height:" + (len + size) + "px;transform-origin:50% 0;pointer-events:none;z-index:" + (o.z || 5), "tt-hang");
    div(w, "position:absolute;left:" + (size / 2 - 1.5) + "px;top:0;width:3px;height:" + (len + size * 0.12) + "px;background:linear-gradient(var(--tt-string),var(--tt-gold))");
    const st = div(w, "position:absolute;left:0;top:" + len + "px;width:" + size + "px;height:" + size + "px");
    st.innerHTML = TT.starSVG(o.glow !== false);
    return w;
  };
  /* đung đưa MỘT LẦN: lệch → qua bên kia → nhỏ dần → đứng */
  TT.swing = function (tl, els, t, o) {
    o = o || {}; els = arr(els); const a = o.amp == null ? 12 : o.amp, d = o.dur || 2.2;
    els.forEach(function (el, i) {
      const t0 = t + i * (o.stagger || 0), sgn = i % 2 ? -1 : 1;
      tl.fromTo(el, { rotation: sgn * a, transformOrigin: "50% 0%" }, { rotation: -sgn * a * 0.5, duration: d * 0.4, ease: "sine.inOut" }, t0);
      tl.fromTo(el, { rotation: -sgn * a * 0.5 }, { rotation: sgn * a * 0.2, duration: d * 0.32, ease: "sine.inOut", immediateRender: false }, t0 + d * 0.4);
      tl.fromTo(el, { rotation: sgn * a * 0.2 }, { rotation: 0, duration: d * 0.28, ease: "sine.out", immediateRender: false }, t0 + d * 0.72);
    });
    return t + d;
  };
  /* đèn hạ xuống từ trên (dây dài ra) rồi đung đưa */
  TT.drop = function (tl, els, t, o) {
    o = o || {}; els = arr(els);
    tl.fromTo(els, { yPercent: -110 }, { yPercent: 0, duration: o.dur || 0.9, ease: "power3.out", stagger: o.stagger || 0 }, t);
    TT.swing(tl, els, t + 0.25, { amp: o.amp, dur: o.swing, stagger: o.stagger });
  };
  /* trăng lên: từ dưới lên, hơi nhỏ → đúng cỡ */
  TT.rise = function (tl, el, t, o) {
    o = o || {};
    tl.fromTo(el, { y: o.from == null ? 520 : o.from, scale: o.s0 || 0.82 }, { y: 0, scale: 1, duration: o.dur || 1.5, ease: o.ease || "power2.out" }, t);
    return t + (o.dur || 1.5);
  };
  /* mây trôi ngang suốt cảnh */
  TT.cloud = function (tl, els, d, o) {
    o = o || {}; els = arr(els);
    els.forEach(function (el, i) { const dx = (o.dx || 90) * (i % 2 ? -1 : 1); tl.fromTo(el, { x: -dx / 2 }, { x: dx / 2, duration: d, ease: "none" }, 0); });
  };
  /* một dải mây cuộn (SVG) – mép cuộn tròn kiểu mây lành */
  TT.cloudSVG = function (fill, line) {
    return '<svg viewBox="0 0 600 140" width="100%" height="100%" preserveAspectRatio="none" style="overflow:visible"><path d="M0 120 Q40 120 60 96 A46 46 0 0 1 150 80 A60 60 0 0 1 262 54 A52 52 0 0 1 360 70 A44 44 0 0 1 440 92 Q470 70 510 84 A36 36 0 0 1 560 112 Q580 120 600 120 Z" style="fill:' + fill + '"/>' +
      '<path d="M86 104 A26 26 0 0 1 132 96 M206 78 A34 34 0 0 1 268 76 M370 92 A26 26 0 0 1 418 98" fill="none" style="stroke:' + line + '" stroke-width="5" stroke-linecap="round"/></svg>';
  };

  /* ---------- chuyển cảnh ---------- */
  /* vầng trăng nở từ giữa khung che cảnh cũ; cảnh mới mở ra thành vòng tròn trong lòng trăng (viền trăng còn lại là vành sáng) */
  CK.enters["tt-trang"] = function (s, st) {
    const d = s.pre, a = d * 0.45, b = d - a;
    const moon = div(s.root, "position:absolute;left:" + (W / 2 - 1150) + "px;top:" + (H / 2 - 1150) + "px;width:2300px;height:2300px;border-radius:50%;z-index:40;pointer-events:none;" +
      "background:radial-gradient(circle at 42% 38%, var(--tt-moon-hi) 0%, var(--ck-moon) 40%, var(--ck-moon-2) 100%)");
    st.style.zIndex = 41;
    s.tl.fromTo(moon, { scale: 0.02 }, { scale: 1, duration: a, ease: "power2.in" }, 0);
    s.tl.fromTo(st, { clipPath: "circle(0% at 50% 50%)" }, { clipPath: "circle(75% at 50% 50%)", duration: b, ease: "power2.out" }, a);
    s.tl.set(moon, { opacity: 0 }, d);
  };
  /* dải mây chàm (mép mây cuộn trên và dưới) trôi từ dưới lên qua khung */
  CK.enters["tt-may"] = function (s, st) {
    const d = s.pre, a = d * 0.48, b = d - a, ph = H + 520;
    const band = div(s.root, "position:absolute;left:-40px;top:0;width:" + (W + 80) + "px;height:" + ph + "px;z-index:40;pointer-events:none");
    div(band, "position:absolute;left:0;top:240px;width:100%;height:" + (ph - 480) + "px;background:var(--tt-cloud)");
    const top = div(band, "position:absolute;left:0;top:0;width:100%;height:250px"); top.innerHTML = TT.cloudSVG("var(--tt-cloud)", "var(--tt-cloud-line)");
    const bot = div(band, "position:absolute;left:0;top:" + (ph - 250) + "px;width:100%;height:250px;transform:scaleY(-1)"); bot.innerHTML = TT.cloudSVG("var(--tt-cloud)", "var(--tt-cloud-line)");
    s.tl.fromTo(band, { y: H }, { y: -260, duration: a, ease: "power2.in" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.02, ease: "none" }, Math.max(0, a - 0.02));
    s.tl.fromTo(band, { y: -260 }, { y: -ph - 40, duration: b, ease: "power2.out", immediateRender: false }, a);
  };

  window.TT = TT;
})();
