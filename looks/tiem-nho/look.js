/* Phong cách «Tiệm nhỏ» – dụng cụ dùng chung cho các cảnh (window.TN) + chuyển cảnh riêng.
   Mọi thứ là hàm của thời gian timeline: chỉ fromTo / set trên s.tl; không ngẫu nhiên, không hẹn giờ, không repeat.
   Chuyển động của phong cách: chậm, êm (power2 / power3 / expo .out, 0,6–1,1 s); không nảy, không rung, không chớp.
   Dụng cụ (cảnh riêng của phim – scene: custom – cũng dùng được):
     TN.fit(el, rộng, cỡ nhỏ nhất, cao, cỡ đầu)        như CK.fit nhưng gọi lại được (lấy từ vung-chai › VC.fit)
     TN.wrap(el, đơn vị, rộng, cỡ nhỏ nhất, cao, cỡ đầu) TN.fit + tự ngắt đôi dòng còn quá rộng; trả về đơn vị MỚI
     TN.list(chuỗi) · TN.times(chuỗi, n, t0, bước)       tách danh sách «;» hoặc «|» · mốc giây
     TN.num(v) · TN.count(tl, el, v, t, giây)          số đếm lên, giữ đúng «1.250», «4,8» (lấy từ VC.count)
     TN.zig(el, {top, bottom, tooth, depth})            mép răng cưa của giấy hoá đơn (clip-path)
     TN.write(tl, els, t, {cps})                         chữ viết tay hiện ra từ trái sang như đang viết (clip-path)
     TN.press(tl, el, t, {rot, from})                    dấu mực ấn xuống: to → đúng cỡ, mực đậm dần; KHÔNG nảy
     TN.cup(host, {size, dark})                          ly cà phê nhìn từ trên xuống (SVG) – đĩa, ly, lớp crema, quai
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre]):
     tn-giay   một dải giấy hoá đơn (mép răng cưa) kéo từ dưới lên che khung rồi đi tiếp, cảnh mới nằm sau    (pre 0,8)
     tn-trang  lật trang thực đơn: cảnh mới mở từ phải sang, mép trang có bóng chạy theo                         (pre 0,7) */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const TN = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, css) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); e.style.cssText = css; host.appendChild(e); return e; };
  try { ['600 80px "TN Serif"', 'italic 500 80px "TN Serif"', '400 50px "TN Hand"'].forEach(function (f) { document.fonts.load(f, "ẪỘỮ đ 0123"); }); } catch (e) { /* bỏ qua */ }

  TN.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * ratio : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  TN.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    TN.fit(el, maxW, minPx, maxH, startPx);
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
      units = CK.text(el, raw, "line"); TN.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  TN.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  TN.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };
  TN.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  TN.count = function (tl, el, v, t, dur) {
    const p = TN.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.2, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* mép răng cưa: clip-path polygon theo kích thước thật của phần tử */
  TN.zig = function (el, o) {
    o = o || {}; const w = el.offsetWidth, h = el.offsetHeight, t = o.tooth || 22, d = o.depth || 12, n = Math.max(2, Math.round(w / t)), st = w / n;
    const pts = [];
    if (o.top) { for (let i = 0; i <= n; i++) pts.push((i * st).toFixed(1) + "px " + (i % 2 ? 0 : d) + "px"); }
    else { pts.push("0px 0px", w + "px 0px"); }
    if (o.bottom) { for (let i = n; i >= 0; i--) pts.push((i * st).toFixed(1) + "px " + (h - (i % 2 ? 0 : d)) + "px"); }
    else { pts.push(w + "px " + h + "px", "0px " + h + "px"); }
    el.style.clipPath = "polygon(" + pts.join(",") + ")";
  };
  /* chữ viết tay: lộ từ trái sang theo độ dài dòng (như ngòi bút đi qua) */
  TN.write = function (tl, els, t, o) {
    o = o || {}; els = arr(els); let at = t; const cps = o.cps || 16;
    els.forEach(function (e) {
      const n = Math.max(4, (e.textContent || "").length), d = Math.min(1.6, Math.max(0.35, n / cps));
      tl.fromTo(e, { clipPath: "inset(-30% 100% -30% 0)" }, { clipPath: "inset(-30% 0% -30% 0)", duration: d, ease: "power1.inOut" }, at);
      at += d + (o.gap == null ? 0.08 : o.gap);
    });
    return at;
  };
  /* dấu mực ấn xuống: hơi to + mờ → đúng cỡ, mực đậm; xoay nhẹ cố định; không nảy */
  TN.press = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    tl.fromTo(els, { scale: o.from || 1.35, opacity: 0, rotation: (o.rot || 0) - 4, transformOrigin: "50% 50%" },
      { scale: 1, opacity: o.to == null ? 0.94 : o.to, rotation: o.rot || 0, duration: o.dur || 0.32, ease: "power3.out", stagger: o.stagger || 0 }, t);
    return t + (o.dur || 0.32);
  };
  /* ly cà phê nhìn từ trên xuống: đĩa, ly, lớp crema, quai */
  TN.cup = function (host, o) {
    o = o || {}; const S = o.size || 520, dk = !!o.dark;
    const plate = dk ? "var(--tn-plate-dk)" : "var(--tn-plate)", rim = dk ? "var(--tn-rim-dk)" : "var(--tn-rim)", cup = dk ? "var(--tn-cup-dk)" : "var(--tn-cup)";
    host.innerHTML = '<svg viewBox="0 0 200 200" width="' + S + '" height="' + S + '" style="display:block;overflow:visible">' +
      '<circle cx="100" cy="100" r="96" fill="' + plate + '" />' +
      '<circle cx="100" cy="100" r="80" fill="none" stroke="' + rim + '" stroke-width="2" />' +
      '<rect x="146" y="88" width="40" height="24" rx="12" fill="' + cup + '" stroke="' + rim + '" stroke-width="2" />' +
      '<circle cx="100" cy="100" r="58" fill="' + cup + '" stroke="' + rim + '" stroke-width="2" />' +
      '<circle cx="100" cy="100" r="47" fill="var(--tn-coffee)" />' +
      '<circle cx="100" cy="100" r="44" fill="var(--ck-crema)" opacity=".75" />' +
      '<path d="M100 72 C 84 84 84 104 100 124 C 116 104 116 84 100 72 Z" fill="var(--tn-latte)" opacity=".9" />' +
      '<path d="M100 124 L 100 132" stroke="var(--tn-latte)" stroke-width="3" stroke-linecap="round" opacity=".9" />' +
      '</svg>';
    return host.firstChild;
  };

  /* ---------- chuyển cảnh ---------- */
  CK.enters["tn-giay"] = function (s, st) {
    const d = s.pre, a = d * 0.5, b = d - a, bw = 860, bh = H + 260;
    const strip = div(s.root, "position:absolute;left:" + ((W - bw) / 2) + "px;top:0;width:" + bw + "px;height:" + bh + "px;z-index:40;pointer-events:none;" +
      "background:linear-gradient(to bottom,var(--tn-slip-hi),var(--ck-paper-2) 50%,var(--tn-slip-lo));box-shadow:0 0 0 9999px rgba(var(--tn-esp-rgb),0);");
    const side = div(s.root, "position:absolute;inset:0;z-index:39;pointer-events:none;background:var(--tn-side)");
    /* mép răng cưa trên và dưới */
    const n = 40, st_ = bw / n, dd = 14, pts = [];
    for (let i = 0; i <= n; i++) pts.push((i * st_).toFixed(1) + "px " + (i % 2 ? 0 : dd) + "px");
    for (let i = n; i >= 0; i--) pts.push((i * st_).toFixed(1) + "px " + (bh - (i % 2 ? 0 : dd)) + "px");
    strip.style.clipPath = "polygon(" + pts.join(",") + ")";
    s.tl.fromTo(side, { opacity: 0 }, { opacity: 1, duration: a * 0.8, ease: "power1.out" }, 0);
    s.tl.fromTo(strip, { y: H + 20 }, { y: -130, duration: a, ease: "power2.inOut" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.02, ease: "none" }, Math.max(0, a - 0.02));
    s.tl.fromTo(side, { opacity: 1 }, { opacity: 0, duration: 0.02, ease: "none", immediateRender: false }, a);
    s.tl.fromTo(strip, { y: -130 }, { y: -bh - 40, duration: b, ease: "power2.in", immediateRender: false }, a);
  };
  CK.enters["tn-trang"] = function (s, st) {
    const edge = div(s.root, "position:absolute;top:0;left:0;width:90px;height:" + H + "px;z-index:40;pointer-events:none;" +
      "background:linear-gradient(to right, rgba(var(--tn-esp-rgb),0), rgba(var(--tn-esp-rgb),.28) 70%, rgba(var(--tn-esp-rgb),.05));");
    s.tl.fromTo(st, { clipPath: "inset(0 0 0 100%)" }, { clipPath: "inset(0 0 0 0%)", duration: s.pre, ease: "power3.inOut" }, 0);
    s.tl.fromTo(edge, { x: W }, { x: -90, duration: s.pre, ease: "power3.inOut" }, 0);
  };

  window.TN = TN;
})();
