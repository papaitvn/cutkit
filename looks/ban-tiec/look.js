/* Phong cách «Bàn tiệc» – chuyển cảnh riêng + dụng cụ dùng chung (window.BT).
   Tất định: chỉ fromTo / set trên s.tl, không gsap toàn cục, không hẹn giờ thật, không Math.random.
   Chuyển động năng lượng 1: đồ vật ĐẶT XUỐNG bàn (đĩa, tờ thực đơn, thẻ) – vào chậm, dừng êm (power3.out), không nảy, không
   rung, không chớp. Chữ IN ra trên giấy: từng dòng lộ từ trái sang phải như dòng mực vừa in (BT.print = CK.wipe theo dòng).
   Khoảnh khắc chữ ký: tờ thực đơn trượt lên bàn, xoay về thẳng, rồi từng món in ra đúng lúc được đọc (cảnh thuc-don).
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     bt-khan   một tấm khăn vải lanh kéo chéo qua khung (có nếp gấp), cảnh mới nằm sau      (pre 0,8)
     bt-nen    ánh nến: khung tối dần, cảnh mới sáng lên từ một quầng ấm ở giữa              (pre 0,7)
   Dụng cụ (cảnh riêng của phim cũng dùng được):
     BT.ready(s, fn) · BT.fit(el, rộng, cỡ nhỏ nhất, cao, cỡ đầu) · BT.wrap(el, đơn vị, rộng, cỡ nhỏ nhất, cao, cỡ đầu)
     BT.list(chuỗi) · BT.times(chuỗi, n, t0, gap) · BT.count(tl, el, giá trị, t, giây)  (giữ «1.250», «4,8»)
     BT.print(tl, đơn vị dòng, t, {dur, stagger})   dòng chữ in ra (mép lộ trái → phải)
     BT.lay(tl, el, t, {x, y, rot, rot1, scale, dur}) đặt một đồ vật xuống bàn (không mờ dần: có mặt từ khung đầu)
     BT.breathe(tl, el, D)                           quầng nến thở rất chậm suốt cảnh */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const BT = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, css, cls) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; e.style.cssText = css; host.appendChild(e); return e; };

  const FONTS = ['700 80px "BT Serif"', 'italic 600 80px "BT Serif"', '600 40px "BT Label"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮ 0123"); }); } catch (e) { /* không có FontFaceSet */ }
  BT.ready = function (s, fn) {
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };
  /* như CK.fit nhưng gọi lại được; maxH = chiều cao chữ nhìn thấy (số dòng × line-height) */
  BT.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * ratio : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  /* BT.fit + tự ngắt đôi dòng còn quá rộng ở khoảng trắng gần giữa nhất; trả về đơn vị MỚI */
  BT.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    BT.fit(el, maxW, minPx, maxH, startPx);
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
      units = CK.text(el, raw, "line"); BT.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  BT.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  BT.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };
  /* số người dùng đưa: 120 · 4.8 · «1.250» · «4,8» · «12.500,5» → giữ đúng cách viết khi đếm xong */
  BT.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  BT.count = function (tl, el, v, t, dur) {
    const p = BT.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.4, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* dòng chữ in ra: mặt nạ của từng dòng lộ từ trái sang phải (đổi hiệu ứng chữ có tên vẫn được – đơn vị là của CK.text) */
  BT.print = function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const masks = units.map((u) => u.parentNode);
    tl.fromTo(masks, { clipPath: "inset(-60% 100% -20% 0)" }, { clipPath: "inset(-60% 0% -20% 0)", duration: o.dur || 0.62, ease: o.ease || "power1.inOut", stagger: o.stagger == null ? 0.2 : o.stagger }, t);
    tl.fromTo(units, { opacity: 0.55 }, { opacity: 1, duration: 0.5, ease: "none", stagger: o.stagger == null ? 0.2 : o.stagger }, t + (o.dur || 0.62) * 0.6);
    return t + (o.dur || 0.62) + (units.length - 1) * (o.stagger == null ? 0.2 : o.stagger);
  };
  /* đặt một đồ vật xuống bàn: trượt từ (x, y), xoay về rot1, hơi to → đúng cỡ. Không mờ: có mặt từ khung đầu. */
  BT.lay = function (tl, el, t, o) {
    o = o || {}; if (!el) return t;
    tl.fromTo(el, { x: o.x || 0, y: o.y == null ? 90 : o.y, rotation: o.rot || 0, scale: o.scale || 1.05 },
      { x: 0, y: 0, rotation: o.rot1 || 0, scale: 1, duration: o.dur || 1.0, ease: o.ease || "power3.out" }, t);
    if (o.fade) tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.22, ease: "none" }, t);   /* fade: chỉ cho đồ vật đặt SAU (không nằm dưới phụ đề) */
    return t + (o.dur || 1.0);
  };
  /* quầng nến thở rất chậm (không chớp – một nhịp cả cảnh) */
  BT.breathe = function (tl, els, D, o) {
    o = o || {}; els = arr(els); if (!els.length) return;
    tl.fromTo(els, { opacity: o.a == null ? 0.72 : o.a, scale: 0.97 }, { opacity: 1, scale: 1.04, duration: D, ease: "sine.inOut" }, 0);
  };

  /* ---------- chuyển cảnh ---------- */
  /* khăn vải lanh kéo chéo qua khung: tấm khăn (có nếp gấp và mép viền nghệ) vào từ phải dưới, che kín ở giữa pre, đi tiếp ra trái trên */
  CK.enters["bt-khan"] = function (s, st) {
    const d = s.pre, L = 2600;
    const cloth = div(s.root, "position:absolute;left:" + ((W - L) / 2) + "px;top:" + ((H - L) / 2) + "px;width:" + L + "px;height:" + L + "px;z-index:40;pointer-events:none;" +
      "background-color:var(--bt-cloth);background-image:linear-gradient(90deg, rgba(0,0,0,0) 0 46%, rgba(255,255,255,.6) 47%, rgba(120,95,60,.16) 49%, rgba(0,0,0,0) 51%)," +
      "linear-gradient(90deg, rgba(120,95,60,.22) 0, rgba(0,0,0,0) 6%, rgba(0,0,0,0) 94%, rgba(120,95,60,.22) 100%)," +
      "repeating-linear-gradient(0deg, rgba(90,70,40,.06) 0 1px, rgba(0,0,0,0) 1px 3px),repeating-linear-gradient(90deg, rgba(90,70,40,.05) 0 1px, rgba(0,0,0,0) 1px 4px);" +
      "box-shadow:-40px 0 80px rgba(0,0,0,.45), inset 14px 0 0 var(--bt-cloth-trim), inset 26px 0 0 var(--bt-cloth), inset 29px 0 0 rgba(133,92,0,.7);transform-origin:50% 50%");
    s.tl.fromTo(cloth, { rotation: -28, xPercent: 105, yPercent: 30 }, { rotation: -28, xPercent: -105, yPercent: -30, duration: d, ease: "power2.inOut" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.02, ease: "none" }, d * 0.48);
  };
  /* ánh nến: một màn tối có lỗ sáng ấm ở giữa nở dần ra – cảnh mới «được thắp» từ giữa */
  CK.enters["bt-nen"] = function (s, st) {
    const d = s.pre;
    const veil = div(s.root, "position:absolute;inset:0;z-index:40;pointer-events:none;");
    const pr = { r: 0 };
    const paint = function () {
      const r = pr.r;
      veil.style.background = "radial-gradient(circle at 50% 52%, rgba(20,22,25,0) " + r + "px, rgba(255,184,80,.38) " + (r + 60) + "px, rgba(22,25,28,.96) " + (r + 260) + "px, var(--bt-veil) " + (r + 520) + "px)";
    };
    paint();
    const a = d * 0.4;
    s.tl.fromTo(veil, { opacity: 0 }, { opacity: 1, duration: a, ease: "sine.in" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.02, ease: "none" }, a);
    s.tl.fromTo(pr, { r: 0 }, { r: 1500, duration: d - a, ease: "power2.in", onUpdate: paint, immediateRender: false }, a);
    s.tl.fromTo(veil, { opacity: 1 }, { opacity: 0, duration: 0.2, ease: "none", immediateRender: false }, d);
  };

  window.BT = BT;
})();
