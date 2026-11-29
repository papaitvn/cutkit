/* Phong cách «Túi tiền» – dụng cụ dùng chung cho các cảnh (window.TT) + chuyển cảnh riêng.
   Mọi thứ là hàm của thời gian timeline: chỉ fromTo / set trên s.tl, không gsap toàn cục, không hẹn giờ, không Math.random
   (vị trí đồng xu lấy từ bộ sinh số có hạt giống – cùng hạt giống thì cùng đống xu ở mọi khung hình).
   Chuyển động: đồ vật được ĐẶT XUỐNG có trọng lượng (power3.out), đồng xu RƠI (power2.in) rồi nằm yên; chồng xu cao dần từng đồng;
   hoá đơn in ra từng dòng; chữ trượt ra từ sau mép mặt nạ. Không nảy, không rung, không chớp.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre]):
     tt-xu     vòng đồng xu vàng nở từ giữa khung, cảnh mới lộ ra bên trong vòng              (pre 0,7)
     tt-giay   một tờ giấy kem viền xanh lá trượt lên qua khung, cảnh mới lộ ra dưới mép giấy (pre 0,7)
   Dụng cụ:
     TT.ready · TT.fit · TT.wrap · TT.list · TT.times · TT.lines   (chép từ «Vững chãi» / «Số liệu», đổi tên)
     TT.val(chuỗi) · TT.fmtNum · TT.count(tl, el, p, t, giây, ease)   số giữ đúng cách viết «1.250.000», «4,8», «2,5 triệu»
     TT.items(chuỗi)                       «Tiền nhà: 3.000.000 | Đi chợ: 2.500.000» → [{label, value, p}]
     TT.rng(hạt giống)                     bộ sinh số tất định 0..1
     TT.jar(host, {x, y, w, h, neck})      dựng một hũ thuỷ tinh (lưng kính, đống xu, cổ hũ, mặt kính, miệng hũ, bóng đổ)
     TT.pile(jar, {level, d, seed})        sắp sẵn đống xu trong hũ (từ đáy lên tới mức level 0..1) → mảng đồng xu
     TT.drop(tl, coins, t0, t1)            từng đồng rơi qua miệng hũ đúng lượt (rải đều trong [t0, t1]) → giây đồng cuối nằm yên
     TT.stack(host, {x, bottom, w, n, seed, kind})   chồng xu nhìn ngang, n đồng → mảng đồng (dưới lên)
     TT.grow(tl, coins, t0, t1)            chồng xu cao dần từng đồng                                                        */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const TT = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, cls, css) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; if (css) e.style.cssText = css; host.appendChild(e); return e; };
  TT.div = div;

  const FONTS = ['800 80px "TT Dosis"', '700 80px "TT Dosis"', '500 40px "TT Cabin"', '700 40px "TT Cabin"', '600 40px "TT Cabin"'];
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
  TT.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    TT.fit(el, maxW, minPx, maxH, startPx);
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
      units = CK.text(el, raw, "line"); TT.fit(el, maxW, minPx, maxH, startPx);
    }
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
  TT.lines = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    const f = o.from || "up", a = {}, b = { duration: o.dur || 0.6, ease: o.ease || "power3.out", stagger: o.stagger == null ? 0.09 : o.stagger };
    if (f === "left" || f === "right") { a.xPercent = f === "left" ? -104 : 104; b.xPercent = 0; }
    else { a.yPercent = f === "up" ? 130 : -130; b.yPercent = 0; }
    tl.fromTo(els, a, b, t);
    return t + (o.dur || 0.6) + (els.length - 1) * (o.stagger == null ? 0.09 : o.stagger);
  };

  /* ---------- con số (giữ đúng cách viết của người dùng) ---------- */
  TT.val = function (v) {
    const raw = String(v == null ? "" : v).trim();
    const m = raw.match(/^([^\d+\-−]*?)\s*([+\-−]?)\s*(\d[\d.,]*)(.*)$/);
    const bad = { ok: false, final: raw, pre: "", suf: "", neg: false, to: 0, abs: 0, dec: 0, grp: "", dm: ",", sign: "", num: raw };
    if (!m) return bad;
    const pre = m[1], sign = m[2], n = m[3], suf = m[4];
    let to, dec = 0, grp = "", dm = ",", k;
    if ((k = n.match(/^(\d{1,3}(?:\.\d{3})+)(?:,(\d+))?$/))) { to = parseFloat(k[1].replace(/\./g, "") + (k[2] ? "." + k[2] : "")); dec = (k[2] || "").length; grp = "."; }
    else if ((k = n.match(/^(\d{1,3}(?:,\d{3})+)(?:\.(\d+))?$/)) && n.split(",").length > 2) { to = parseFloat(k[1].replace(/,/g, "") + (k[2] ? "." + k[2] : "")); dec = (k[2] || "").length; grp = ","; dm = "."; }
    else if ((k = n.match(/^(\d+),(\d+)$/))) { to = parseFloat(k[1] + "." + k[2]); dec = k[2].length; }
    else if ((k = n.match(/^(\d+)\.(\d{1,2})$/))) { to = parseFloat(n); dec = k[2].length; dm = "."; }
    else if ((k = n.match(/^\d+$/))) { to = parseFloat(n); }
    else return bad;
    const neg = sign === "-" || sign === "−";
    return { ok: true, to: neg ? -to : to, abs: to, dec, grp, dm, pre, sign, suf, neg, num: sign + n, final: raw };
  };
  TT.fmtNum = function (p, x) {
    const a = Math.abs(x), s = CK.num(a, p.dec, p.grp, p.dm);
    return (x < 0 ? (p.sign === "−" ? "−" : "-") : (p.sign === "+" ? "+" : "")) + s;
  };
  /* el nhận phần SỐ; khi xong hiện đúng chuỗi số gốc */
  TT.count = function (tl, el, p, t, dur, ease) {
    el.textContent = p.ok ? p.num : p.final; if (!p.ok || p.to === 0) return p;
    el.textContent = TT.fmtNum(p, 0);
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.4, ease: ease || "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.num : TT.fmtNum(p, pr.x); } }, t);
    return p;
  };
  /* số lớn: tiền tố nhỏ + số + hậu tố nhỏ → trả về phần tử nhận số */
  TT.bigNum = function (host, p) {
    host.textContent = "";
    if (p.pre && p.pre.trim()) { const a = document.createElement("span"); a.className = "tt-pre"; a.textContent = p.pre.trim(); host.appendChild(a); }
    const n = document.createElement("span"); n.className = "tt-n"; n.textContent = p.ok ? p.num : p.final; host.appendChild(n);
    if (p.suf && p.suf.trim()) { const b = document.createElement("span"); b.className = "tt-fix"; b.textContent = p.suf.trim(); host.appendChild(b); }
    return n;
  };
  TT.shrink = function (el, maxW, minPx, startPx) {
    el.style.fontSize = startPx + "px"; let fs = startPx, g = 80;
    while (g-- > 0 && fs > minPx && el.scrollWidth > maxW) { fs *= 0.95; el.style.fontSize = fs + "px"; }
    return fs;
  };
  /* «nhãn: giá trị» – nhãn trước dấu «:» cuối cùng; giá trị có thể trống */
  TT.items = function (str) {
    return TT.list(str).map(function (it) {
      const i = it.lastIndexOf(":");
      const label = (i >= 0 ? it.slice(0, i) : it).trim(), value = i >= 0 ? it.slice(i + 1).trim() : "";
      return { label, value, p: TT.val(value) };
    });
  };


  /* vật xuất hiện đúng lúc t (ẩn trước đó): «đặt xuống» từ from → 0, không mờ dần */
  TT.place = function (tl, els, t, from, o) {
    o = o || {}; els = arr(els); if (!els.length) return;
    if (t > 0.001) tl.set(els, { opacity: 0 }, 0);
    const a = Object.assign({ opacity: 1 }, from), b = { duration: o.dur || 0.55, ease: o.ease || "power3.out", immediateRender: false };
    Object.keys(from).forEach(function (k) { b[k] = 0; });
    tl.fromTo(els, a, b, t);
  };
  /* đồng xu nhìn chính diện (nằm trên bàn / đứng): x, y, d (đường kính), kind "" | "s" */
  TT.flat = function (host, x, y, d, kind, z) {
    const c = div(host, "tt-flat " + (kind || ""), "left:" + x + "px;top:" + y + "px;width:" + d + "px;height:" + d + "px;z-index:" + (z || 6));
    div(c, "e", "box-shadow:0 " + Math.round(d * 0.05) + "px " + Math.round(d * 0.08) + "px rgba(40,25,5,.45)"); div(c, "f", ""); div(c, "g", "");
    return c;
  };
  /* mặt sau phong bì: flap = true thì nắp tam giác đóng (cao flapH px) */
  TT.envb = function (host, css, flap, flapH) {
    const e = div(host, "tt-envb", css);
    div(e, "sl", ""); div(e, "sr", ""); const bw = div(e, "bw", ""); div(bw, "bt", "");
    if (flap) { const fw = div(e, "fw", "height:" + (flapH || 300) + "px"); div(fw, "fl", ""); }
    return e;
  };

  /* ---------- tất định ---------- */
  TT.rng = function (seed) {
    let a = (seed >>> 0) || 1;
    return function () { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  };

  /* ---------- hũ thuỷ tinh ---------- */
  /* x, y = góc trên trái của CỔ hũ (miệng); w = bề ngang thân; h = cao cả hũ (cổ + thân); neck = tỉ lệ bề ngang cổ */
  TT.jar = function (host, o) {
    const w = o.w, h = o.h, nw = Math.round(w * (o.neck || 0.66)), nh = Math.round(Math.max(60, w * 0.13)), bh = h - nh;
    const J = div(host, "tt-jar", "left:" + o.x + "px;top:" + o.y + "px;width:" + w + "px;height:" + h + "px");
    const sh = div(J, "tt-jar-shadow", "left:" + (-w * 0.12) + "px;top:" + (h - w * 0.07) + "px;width:" + (w * 1.24) + "px;height:" + (w * 0.16) + "px");
    const back = div(J, "tt-jar-back", "left:0;top:" + nh + "px;width:" + w + "px;height:" + bh + "px");
    const pad = Math.round(w * 0.045);
    /* đống xu: vùng trong thân hũ; phía trên mở để đồng xu rơi qua miệng hũ */
    const pile = div(J, "tt-jar-pile", "left:0;top:" + nh + "px;width:" + w + "px;height:" + bh + "px;clip-path:inset(-" + (nh + (o.open == null ? 70 : o.open)) + "px " + pad + "px " + pad + "px " + pad + "px round 0 0 " + Math.round(w * 0.1) + "px " + Math.round(w * 0.1) + "px)");
    const neck = div(J, "tt-jar-neck", "left:" + ((w - nw) / 2) + "px;top:0;width:" + nw + "px;height:" + (nh + 4) + "px");
    div(J, "tt-jar-thread", "left:" + ((w - nw) / 2 - 6) + "px;top:" + (nh * 0.3) + "px;width:" + (nw + 12) + "px");
    div(J, "tt-jar-thread", "left:" + ((w - nw) / 2 - 6) + "px;top:" + (nh * 0.62) + "px;width:" + (nw + 12) + "px");
    const front = div(J, "tt-jar-front", "left:0;top:" + nh + "px;width:" + w + "px;height:" + bh + "px");
    const rh = Math.round(nw * 0.16);
    const rim = div(J, "tt-jar-rim", "left:" + ((w - nw) / 2 - 8) + "px;top:" + (-rh / 2) + "px;width:" + (nw + 16) + "px;height:" + rh + "px");
    return { el: J, w, h, nw, nh, bh, pad, pile, back, front, neck, rim, shadow: sh, x: o.x, y: o.y };
  };
  /* đống xu trong hũ, xếp từ đáy lên tới level (0..1 chiều cao thân). Trả về các đồng theo thứ tự rơi (dưới lên). */
  TT.pile = function (jar, o) {
    o = o || {}; const R = TT.rng(o.seed || 7), d = o.d || Math.round(jar.w / 6.6);
    const ch = Math.round(d * 0.44), step = Math.round(d * 0.27);
    const left = jar.pad, iw = jar.w - 2 * jar.pad, bottom = jar.bh - jar.pad;
    const level = Math.max(0, Math.min(0.97, o.level == null ? 0.8 : o.level));
    const rows = Math.max(1, Math.round((level * (jar.bh - jar.pad) - ch) / step) + 1);
    const per = Math.max(2, Math.round(iw / (d * 0.74)));
    const kinds = o.kinds || ["", "", "", "s", "", "c"];
    const coins = [];
    for (let r = 0; r < rows; r++) {
      const top = r === rows - 1;
      for (let j = 0; j < per; j++) {
        if (top && R() < 0.35) continue;                                 /* mặt đống không phẳng */
        const fx = (j + (r % 2 ? 0.5 : 0.1) + (R() - 0.5) * 0.5) / per;
        const x = Math.round(left - d * 0.25 + fx * (iw + d * 0.1));
        const y = Math.round(bottom - ch - r * step - (R() - 0.5) * step * 0.9 - (top ? 0 : 0));
        const c = div(jar.pile, "tt-coin " + kinds[Math.floor(R() * kinds.length)], "left:" + x + "px;top:" + y + "px;width:" + d + "px;height:" + ch + "px;font-size:" + d + "px;z-index:" + (r * 40 + j));
        c._rot = Math.round((R() - 0.5) * 26); c._y = y; c._r0 = Math.round((R() - 0.5) * 220);
        gsap.set(c, { rotation: c._rot });
        coins.push(c);
      }
    }
    return coins;
  };
  /* từng đồng rơi từ trên miệng hũ xuống chỗ nằm của nó, rải đều trong [t0, t1] (dưới lên) */
  TT.drop = function (tl, coins, t0, t1, o) {
    o = o || {}; const n = coins.length; if (!n) return t0;
    const top = o.from == null ? -420 : o.from; let last = t0;
    coins.forEach(function (c, i) {
      const ti = t0 + (n > 1 ? (t1 - t0) * i / (n - 1) : 0), fall = c._y - top, fd = 0.22 + Math.min(0.3, fall / 5200);
      if (ti > 0.001) tl.set(c, { opacity: 0 }, 0);
      tl.fromTo(c, { y: -fall, opacity: 1, rotation: c._r0 }, { y: 0, rotation: c._rot, duration: fd, ease: "power2.in", immediateRender: false }, ti);
      last = ti + fd;
    });
    return last;
  };

  /* ---------- chồng xu nhìn ngang ---------- */
  TT.stack = function (host, o) {
    const R = TT.rng(o.seed || 3), w = o.w, eh = Math.round(w * (o.ell || 0.26)), lh = Math.round(w * (o.thick || 0.085)), n = Math.max(1, o.n | 0);
    const kind = o.kind || "";
    const coins = [];
    for (let i = 0; i < n; i++) {
      const jx = Math.round((R() - 0.5) * w * (o.jit == null ? 0.05 : o.jit));
      const c = div(host, "tt-stk", "position:absolute;left:" + (o.x + jx) + "px;top:" + (o.bottom - eh - lh - i * lh) + "px;width:" + w + "px;height:" + (eh + lh) + "px;z-index:" + (10 + i));
      div(c, "tt-layer " + kind, "top:" + (eh / 2) + "px;width:" + w + "px;height:" + (lh + eh / 2) + "px;border-radius:0 0 50% 50% / 0 0 " + (eh / 2) + "px " + (eh / 2) + "px");
      div(c, "tt-top " + kind, "top:0;width:" + w + "px;height:" + eh + "px");
      coins.push(c);
    }
    return { coins, lh, eh, topY: function (k) { return o.bottom - eh - lh - (k - 1) * lh; } };
  };
  TT.grow = function (tl, coins, t0, t1, o) {
    o = o || {}; const n = coins.length; if (!n) return t0; let last = t0;
    coins.forEach(function (c, i) {
      const ti = t0 + (n > 1 ? (t1 - t0) * i / (n - 1) : 0), fd = o.fd || 0.2;
      if (ti > 0.001) tl.set(c, { opacity: 0 }, 0);
      tl.fromTo(c, { y: -(o.fall || 160), opacity: 1 }, { y: 0, duration: fd, ease: "power2.in", immediateRender: false }, ti);
      last = ti + fd;
    });
    return last;
  };

  /* ---------- chuyển cảnh ---------- */
  CK.enters["tt-xu"] = function (s, st) {
    const ring = div(s.root, "", "position:absolute;left:540px;top:900px;width:0;height:0;border-radius:50%;z-index:40;pointer-events:none;" +
      "box-shadow:0 0 0 22px #e6b444, 0 0 0 30px #a8761f, 0 0 0 34px rgba(30,15,0,.35), inset 0 0 0 8px #fff1bd, inset 0 0 0 14px #c48d27");
    const pr = { r: 0 }, R = 1250;
    const paint = function () { const r = pr.r; st.style.clipPath = "circle(" + r + "px at 540px 900px)";
      ring.style.left = (540 - r) + "px"; ring.style.top = (900 - r) + "px"; ring.style.width = (2 * r) + "px"; ring.style.height = (2 * r) + "px";
      ring.style.opacity = r >= R - 1 ? 0 : 1; };
    s.tl.fromTo(pr, { r: 0 }, { r: R, duration: s.pre, ease: "power2.inOut", onUpdate: paint, onStart: paint }, 0);
    s.tl.set(st, { clipPath: "none" }, s.pre + 0.001);
    s.tl.set(ring, { opacity: 0 }, s.pre + 0.001);
  };
  CK.enters["tt-giay"] = function (s, st) {
    const sheet = div(s.root, "", "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;z-index:40;pointer-events:none;" +
      "background:linear-gradient(180deg,var(--ck-accent) 0 26px,var(--tt-paper) 26px 100%);box-shadow:0 -30px 50px rgba(30,20,5,.35), 0 30px 50px rgba(30,20,5,.35)");
    const pr = { p: 0 };
    const paint = function () { const top = H - 2 * H * pr.p, bot = top + H;
      sheet.style.transform = "translateY(" + top + "px)"; st.style.clipPath = "inset(" + Math.max(0, Math.min(H, bot)) + "px 0 0 0)"; };
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: s.pre, ease: "power2.inOut", onUpdate: paint, onStart: paint }, 0);
    s.tl.set(st, { clipPath: "none" }, s.pre + 0.001);
    s.tl.set(sheet, { opacity: 0 }, s.pre + 0.001);
  };

  window.TT = TT;
})();
