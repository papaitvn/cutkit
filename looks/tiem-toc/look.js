/* Phong cách «Tiệm tóc» – dụng cụ dùng chung cho các cảnh (window.TT) + chuyển cảnh riêng.
   Mọi thứ là hàm của thời gian timeline: chỉ fromTo / set trên s.tl (hoặc onUpdate của một tween), không hẹn giờ, không ngẫu nhiên.
   Chuyển động của phong cách: SẮC, DỨT KHOÁT – chữ trượt ra từ sau mép (expo.out), khối bật mở; cột đèn xoay đều suốt cảnh;
   CHỮ KÝ: cây lược chải qua khung, phía sau răng lược là hình «sau».
   Dụng cụ:
     TT.ready(s, fn)                     bố cục ngay + chạy lại khi phông nạp xong
     TT.fit / TT.wrap                    co chữ (gọi lại được) / tự ngắt đôi dòng quá dài (chép từ VC của «Vững chãi», qua BT)
     TT.hot(units)                       dòng có *chữ nhấn* → khối kem sau cả dòng (CSS .tt-hotline / .tt-strip)
     TT.lines(tl, els, t, {from})        chữ trượt ra từ sau mép mặt nạ
     TT.pole(s, host, {x,y,w,h,speed})   CỘT ĐÈN XOAY: quả cầu đèn, nắp crôm, ống kính có sọc chéo trôi lên, bóng trụ, vệt kính
     TT.comb(host, {w, h, fine})         cây lược nhựa đen (sống + răng) – phần tử absolute
     TT.combWipe(s, layer, comb, t, d, o) lược chải từ trên xuống: `layer` lộ ra phía trên răng lược, mép lộ có răng cưa như tóc vừa chải
     TT.sheen(tl, el, t, d)              vệt bóng gương lướt qua một lần
     TT.count / TT.num                   số đếm lên giữ «1.250», «4,8»
     TT.list · TT.times                  tách danh sách / mốc giờ */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const TT = {};
  /* màu đọc từ token của look.css (biến thể đổi token) – không ghi mã màu trong cảnh */
  TT.tok = function (name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); };
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, cls, css) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; if (css) e.style.cssText = css; host.appendChild(e); return e; };
  TT.div = div;

  const FONTS = ['850 80px "TT Truc"', '400 80px "TT Bevan"', '500 40px "TT Body"', '800 40px "TT Body"'];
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
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * ratio * (el.classList.contains("tt-strip") ? 1.2 : 1) : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  /* floor: chữ không vừa ngay cả sau khi ngắt dòng → co tiếp tới floor (minPx là cỡ mà dưới đó thì NGẮT DÒNG trước) */
  TT.wrap = function (el, units, maxW, minPx, maxH, startPx, floor) {
    TT.hot(units); TT.fit(el, maxW, minPx, maxH, startPx);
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
      units = TT.hot(CK.text(el, raw, "line")); TT.fit(el, maxW, minPx, maxH, startPx);
    }
    if (floor && floor < minPx) TT.fit(el, maxW, floor, maxH, startPx);
    TT.hot(units);
    return units;
  };
  /* TIÊU ĐỀ TỰ NGẮT DÒNG ĐÚNG LÚC CÓ BỐ CỤC: TT.say dựng chữ + diễn hoạt (anim(units)); TT.relayout (gọi trong TT.ready) đo lại khi
     phông đã nạp và khung đã hiện – dòng nào dài hơn o.w ở cỡ o.min thì ngắt đôi, rồi gắn lại diễn hoạt cho các dòng mới
     (giữ hiệu ứng chữ có tên nếu film.json đổi). o: w (rộng tối đa), h (cao tối đa), start (cỡ bắt đầu), min (dưới cỡ này thì
     ngắt dòng trước), floor (cỡ nhỏ nhất). */
  TT.say = function (s, el, raw, o, anim) {
    el._o = o; el._anim = anim;
    let units = CK.text(el, raw, "line"); units = TT.wrap(el, units, o.w, o.min, o.h, o.start, o.floor);
    anim(units); return units;
  };
  TT.relayout = function (s, el) {
    const o = el._o; if (!o || !el.getClientRects().length) return;
    const widest = function () { return Math.max.apply(null, Array.from(el.querySelectorAll(".ck-m-line > .ck-u")).map(function (u) { return u.offsetWidth; }).concat([0])); };
    TT.fit(el, o.w, o.min, o.h, o.start);
    if (widest() > o.w + 1) {
      const tws = s.tl.getChildren(true, true, false).filter(function (tw) { return (tw.targets ? tw.targets() : []).some(function (x) { return x && x.nodeType === 1 && el.contains(x); }); });
      const t0 = tws.length ? Math.min.apply(null, tws.map(function (tw) { return tw.startTime(); })) : s.at(0);
      tws.forEach(function (tw) { tw.kill(); });
      let units = CK.text(el, el.getAttribute("data-ck-text") || "", "line"); units = TT.wrap(el, units, o.w, o.min, o.h, o.start, o.floor);
      const fx = s.v.fxText && CK.fx[String(s.v.fxText)];
      if (fx) { const raw = el.getAttribute("data-ck-text"); fx(s.tl, el, raw, t0); TT.hot(Array.from(el.querySelectorAll(".ck-m-line > .ck-u"))); }
      else el._anim(units);
    } else if (o.floor) TT.fit(el, o.w, o.floor, o.h, o.start);
  };
  /* dòng chứa chữ nhấn → khối kem sau cả dòng (chỉ có tác dụng trong .tt-hotline / .tt-strip) */
  TT.hot = function (units) { arr(units).forEach(function (u) { if (u.querySelector && u.querySelector(".ck-em")) u.classList.add("tt-hot"); }); return units; };
  TT.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  TT.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };

  /* chữ trượt ra từ sau mép mặt nạ – nhanh, dừng gọn, không mờ */
  TT.lines = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    const f = o.from || "left", a = {}, b = { duration: o.dur || 0.5, ease: o.ease || "expo.out", stagger: o.stagger == null ? 0.08 : o.stagger };
    if (f === "left" || f === "right") { a.xPercent = f === "left" ? -104 : 104; b.xPercent = 0; }
    else { a.yPercent = f === "up" ? 130 : -130; b.yPercent = 0; }
    tl.fromTo(els, a, b, t);
    return t + (o.dur || 0.5) + (els.length - 1) * (o.stagger == null ? 0.08 : o.stagger);
  };

  /* ---------- CỘT ĐÈN XOAY ---------- */
  /* o: x, y (mép trên quả cầu), w (bề ngang ống kính), h (tổng chiều cao), speed (px/giây sọc trôi), globe (true) */
  TT.pole = function (s, host, o) {
    o = o || {}; const w = o.w || 220, h = o.h || 1500, x = o.x || 0, y = o.y || 0;
    const capW = Math.round(w * 1.22), gl = o.globe === false ? 0 : Math.round(w * 0.86), capH = Math.round(w * 0.2), ringH = Math.round(w * 0.08);
    const P = div(host, "tt-pole", "left:" + (x - (capW - w) / 2) + "px;top:" + y + "px;width:" + capW + "px;height:" + h + "px");
    let yy = 0;
    if (gl) { div(P, "tt-pole-globe", "top:0;height:" + gl + "px;left:" + Math.round((capW - gl) / 2) + "px;right:" + Math.round((capW - gl) / 2) + "px"); yy = gl - Math.round(gl * 0.12); }
    div(P, "tt-pole-cap", "top:" + yy + "px;height:" + capH + "px"); yy += capH;
    div(P, "tt-pole-ring", "top:" + yy + "px;height:" + ringH + "px;left:" + Math.round((capW - w) / 2 - 6) + "px;right:" + Math.round((capW - w) / 2 - 6) + "px"); yy += ringH;
    const glassH = h - yy - capH - ringH - Math.round(capH * 0.9);
    const G = div(P, "tt-pole-glass", "top:" + yy + "px;height:" + glassH + "px;left:" + Math.round((capW - w) / 2) + "px;right:" + Math.round((capW - w) / 2) + "px");
    const sp = o.speed || 140, travel = Math.round(sp * Math.max(2, s.D) + 400);
    const st = div(G, "tt-pole-stripes tt-stripes", "height:" + (glassH + travel + 400) + "px;background-size:auto");
    st.style.background = "repeating-linear-gradient(-34deg, var(--tt-cream) 0 " + Math.round(w * .16) + "px, var(--tt-red) " + Math.round(w * .16) + "px " + Math.round(w * .4) + "px, var(--tt-cream) " + Math.round(w * .4) + "px " + Math.round(w * .56) + "px, var(--tt-blue) " + Math.round(w * .56) + "px " + Math.round(w * .8) + "px)";
    div(G, "tt-pole-shade"); div(G, "tt-pole-gloss"); div(G, "tt-pole-gloss2"); div(G, "tt-pole-tube");
    yy += glassH;
    div(P, "tt-pole-ring", "top:" + yy + "px;height:" + ringH + "px;left:" + Math.round((capW - w) / 2 - 6) + "px;right:" + Math.round((capW - w) / 2 - 6) + "px"); yy += ringH;
    div(P, "tt-pole-cap", "top:" + yy + "px;height:" + capH + "px"); yy += capH;
    div(P, "tt-pole-cap", "top:" + yy + "px;height:" + Math.round(capH * 0.9) + "px;left:" + Math.round(capW * .3) + "px;right:" + Math.round(capW * .3) + "px;border-radius:0 0 40px 40px");
    /* sọc trôi LÊN (cột xoay) – đều suốt cảnh, kể cả lúc chuyển cảnh */
    s.tl.fromTo(st, { y: -travel }, { y: 0, duration: s.D, ease: "none" }, 0);
    return P;
  };

  /* ---------- CÂY LƯỢC ---------- */
  TT.comb = function (host, o) {
    o = o || {}; const w = o.w || 1300, sh = o.spine || 74, th = o.teeth || 120;
    const c = div(host, "tt-comb", "left:" + (o.x == null ? -110 : o.x) + "px;top:0;width:" + w + "px;height:" + (sh + th) + "px;z-index:" + (o.z || 9));
    div(c, "tt-comb-teeth" + (o.fine ? " tt-comb-fine" : ""), "top:" + (sh - 6) + "px;height:" + th + "px");
    div(c, "tt-comb-spine", "height:" + sh + "px");
    c._spine = sh; c._teeth = th;
    return c;
  };
  /* lược chải từ trên xuống: `layer` (absolute, phủ khung) lộ ra PHÍA TRÊN răng lược, mép lộ răng cưa.
     comb có thể null (chỉ mép răng cưa). Trả về giây kết thúc. */
  TT.combWipe = function (s, layer, comb, t, d, o) {
    o = o || {}; const tilt = o.tilt == null ? -3 : o.tilt, k = Math.tan(tilt * Math.PI / 180);
    const sh = comb ? comb._spine : 60, th = comb ? comb._teeth : 110, y0 = -(sh + th) - 120, y1 = H + 200;
    const step = 24, jag = 38;
    const paint = function (p) {
      const top = y0 + (y1 - y0) * p;                     /* mép trên của cây lược */
      const edge = top + sh + th * 0.55;                  /* mép lộ: giữa răng lược */
      if (comb) comb.style.transform = "translate(0px," + top.toFixed(1) + "px) rotate(" + tilt + "deg)";
      if (p >= 1) { layer.style.clipPath = "none"; return; }
      const pts = ["0px 0px", W + "px 0px"];
      for (let x = W; x >= -step; x -= step / 2) {
        const i = Math.round(x / (step / 2)), yb = edge + (x - W / 2) * k + ((i % 2) ? jag : 0);
        pts.push(Math.max(-step, x).toFixed(0) + "px " + yb.toFixed(1) + "px");
      }
      layer.style.clipPath = "polygon(" + pts.join(",") + ")";
    };
    paint(0);
    const pr = { p: 0 };
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: d, ease: o.ease || "power2.inOut", onUpdate: function () { paint(pr.p); }, onComplete: function () { paint(1); } }, t);
    return t + d;
  };
  TT.sheen = function (tl, el, t, d) {
    if (!el) return;
    tl.fromTo(el, { xPercent: -140 }, { xPercent: 320, duration: d || 1.6, ease: "power2.inOut" }, t);
  };

  /* ---------- số ---------- */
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
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.1, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* ---------- chuyển cảnh ---------- */
  /* tt-soc: một dải sọc cột đèn (kem – đỏ – kem – xanh) quét từ dưới lên, cảnh mới lộ ra phía sau dải */
  CK.enters["tt-soc"] = function (s, st) {
    const d = s.pre, bandH = 520;
    const band = div(s.root, "tt-stripes", "position:absolute;left:-200px;width:" + (W + 400) + "px;top:0;height:" + bandH + "px;z-index:60;pointer-events:none;box-shadow:0 -20px 40px rgba(0,0,0,.35),0 20px 40px rgba(0,0,0,.35)");
    s.tl.fromTo(band, { y: H }, { y: -bandH, duration: d, ease: "power2.inOut" }, 0);
    s.tl.fromTo(st, { clipPath: "inset(100% 0 0 0)" }, { clipPath: "inset(0% 0 0 0)", duration: d, ease: "power2.inOut" }, 0);
    s.tl.fromTo(band, { opacity: 1 }, { opacity: 0, duration: 0.02, immediateRender: false }, d);
  };
  /* tt-luoc: cây lược chải từ trên xuống, cảnh mới lộ ra phía trên răng lược */
  CK.enters["tt-luoc"] = function (s, st) {
    const comb = TT.comb(s.root, { w: 1300, z: 60 });
    TT.combWipe(s, st, comb, 0, s.pre, { ease: "power2.inOut" });
    s.tl.fromTo(comb, { opacity: 1 }, { opacity: 0, duration: 0.02, immediateRender: false }, s.pre);
  };

  window.TT = TT;
})();
