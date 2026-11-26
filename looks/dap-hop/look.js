/* Phong cách «Đập hộp» – dụng cụ dùng chung cho các cảnh (window.DH) + chuyển cảnh riêng.
   Mọi thứ là hàm của thời gian timeline: chỉ fromTo / set trên s.tl, không hẹn giờ, không Math.random (răng cưa băng keo lấy từ
   bộ sinh số có hạt giống). Chuyển động: băng keo TRẢI ra như kéo từ cuộn (mặt nạ chạy theo chiều dài băng), nắp thùng MỞ
   về phía máy (xoay 3D quanh mép gấp), đồ trong hộp TRƯỢT ra / NÂNG lên có trọng lượng (power3.out). Không nảy, không chớp.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre]):
     dh-nap    hai nắp thùng carton gập lại che khung rồi mở bung về phía máy, cảnh mới ở bên trong      (pre 0,8)
     dh-bang   một dải băng keo lớn quét chéo qua khung, cảnh mới lộ ra sau mép băng                        (pre 0,6)
   Dụng cụ:
     DH.ready · DH.fit · DH.wrap · DH.list · DH.lines            (chép từ «Túi tiền» / «Vững chãi», đổi tên)
     DH.val · DH.fmtNum · DH.count · DH.bigNum · DH.items         số giữ đúng cách viết «1.250», «4,8», «299.000đ»
     DH.tape(host, {x,y,w,h,rot,v,seed}) → {el, inner, text}     một mẩu băng keo đầu xé răng cưa
     DH.lay(tl, tape, t, o)                                       trải băng ra như kéo từ cuộn
     DH.disclose(s)                                               nhãn «Có tiếp thị liên kết» khi biến disclose có chữ        */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const DH = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, cls, css) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; if (css) e.style.cssText = css; host.appendChild(e); return e; };
  DH.div = div;

  const FONTS = ['900 80px "DH Commissioner"', '520 40px "DH Commissioner"', '800 40px "DH Commissioner"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮ 0123"); }); } catch (e) { /* bỏ qua */ }
  DH.ready = function (s, fn) {
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };
  DH.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * ratio : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  /* fit + tự ngắt dòng quá dài ở khoảng trắng giữa dòng (người viết quên «|») */
  DH.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    DH.fit(el, maxW, minPx, maxH, startPx);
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
      units = CK.text(el, raw, "line"); DH.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  DH.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  DH.lines = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    const f = o.from || "up", a = {}, b = { duration: o.dur || 0.6, ease: o.ease || "power3.out", stagger: o.stagger == null ? 0.09 : o.stagger };
    if (f === "left" || f === "right") { a.xPercent = f === "left" ? -104 : 104; b.xPercent = 0; }
    else { a.yPercent = f === "up" ? 130 : -130; b.yPercent = 0; }
    tl.fromTo(els, a, b, t);
    return t + (o.dur || 0.6) + (els.length - 1) * (o.stagger == null ? 0.09 : o.stagger);
  };

  /* ---------- con số (giữ đúng cách viết của người dùng) ---------- */
  DH.val = function (v) {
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
  DH.fmtNum = function (p, x) {
    const a = Math.abs(x), s = CK.num(a, p.dec, p.grp, p.dm);
    return (x < 0 ? (p.sign === "−" ? "−" : "-") : (p.sign === "+" ? "+" : "")) + s;
  };
  DH.count = function (tl, el, p, t, dur, ease) {
    el.textContent = p.ok ? p.num : p.final; if (!p.ok || p.to === 0) return p;
    el.textContent = DH.fmtNum(p, 0);
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.4, ease: ease || "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.num : DH.fmtNum(p, pr.x); } }, t);
    return p;
  };
  DH.bigNum = function (host, p) {
    host.textContent = "";
    if (p.pre && p.pre.trim()) { const a = document.createElement("span"); a.className = "dh-pre"; a.textContent = p.pre.trim(); host.appendChild(a); }
    const n = document.createElement("span"); n.className = "dh-n"; n.textContent = p.ok ? p.num : p.final; host.appendChild(n);
    if (p.suf && p.suf.trim()) { const b = document.createElement("span"); b.className = "dh-fix"; b.textContent = p.suf.trim(); host.appendChild(b); }
    return n;
  };
  DH.items = function (str) {
    return DH.list(str).map(function (it) {
      const i = it.lastIndexOf(":");
      const label = (i >= 0 ? it.slice(0, i) : it).trim(), value = i >= 0 ? it.slice(i + 1).trim() : "";
      return { label, value };
    });
  };

  /* ---------- tất định ---------- */
  DH.rng = function (seed) {
    let a = (seed >>> 0) || 1;
    return function () { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  };

  /* ---------- băng keo ---------- */
  /* đường răng cưa của đầu băng bị xé (polygon theo px) */
  DH.tornClip = function (w, h, v, seed, ends) {
    const R = DH.rng(seed || 5), tooth = 9, dep = 9, pts = [];
    ends = ends || "both";
    if (!v) {
      const L = ends !== "right", Rr = ends !== "left";
      pts.push([L ? dep : 0, 0], [Rr ? w - dep : w, 0]);
      if (Rr) for (let y = 0; y <= h; y += tooth) pts.push([w - (Math.floor(y / tooth) % 2 ? dep * (0.3 + R() * 0.7) : 0), Math.min(h, y)]);
      else pts.push([w, h]);
      pts.push([Rr ? w - dep : w, h], [L ? dep : 0, h]);
      if (L) for (let y = h; y >= 0; y -= tooth) pts.push([(Math.floor(y / tooth) % 2 ? dep * (0.3 + R() * 0.7) : 0), Math.max(0, y)]);
      else pts.push([0, 0]);
    } else {
      const T = ends !== "bottom", B = ends !== "top";
      pts.push([0, T ? dep : 0]);
      if (T) for (let x = 0; x <= w; x += tooth) pts.push([Math.min(w, x), (Math.floor(x / tooth) % 2 ? dep * (0.3 + R() * 0.7) : 0)]);
      pts.push([w, T ? dep : 0], [w, B ? h - dep : h]);
      if (B) for (let x = w; x >= 0; x -= tooth) pts.push([Math.max(0, x), h - (Math.floor(x / tooth) % 2 ? dep * (0.3 + R() * 0.7) : 0)]);
      pts.push([0, B ? h - dep : h]);
    }
    return "polygon(" + pts.map((p) => Math.round(p[0] * 10) / 10 + "px " + Math.round(p[1] * 10) / 10 + "px").join(",") + ")";
  };
  /* một mẩu băng keo: o = {x, y, w, h, rot, v (dọc), seed, ends, z, cls} → {el, inner, text} */
  DH.tape = function (host, o) {
    const el = div(host, "dh-tape" + (o.v ? " v" : "") + (o.cls ? " " + o.cls : ""),
      "left:" + o.x + "px;top:" + o.y + "px;width:" + o.w + "px;height:" + o.h + "px;z-index:" + (o.z || 8));
    const inner = div(el, "dh-tape-i", "clip-path:" + DH.tornClip(o.w, o.h, o.v, o.seed, o.ends));
    if (o.rot) gsap.set(el, { rotation: o.rot, transformOrigin: o.v ? "50% 0%" : "0% 50%" });
    const text = div(el, "dh-tape-t", "");
    return { el, inner, text, o };
  };
  /* đặt lại kích thước băng (sau khi đo chữ) */
  DH.resize = function (tp, w, h) {
    tp.el.style.width = w + "px"; tp.el.style.height = h + "px";
    tp.inner.style.clipPath = DH.tornClip(w, h, tp.o.v, tp.o.seed, tp.o.ends);
  };
  /* trải băng ra như kéo từ cuộn: mặt nạ chạy theo chiều dài; băng hơi «miết» xuống (scale 1.03 → 1) */
  DH.lay = function (tl, tp, t, o) {
    o = o || {}; const el = tp.el || tp, v = tp.o && tp.o.v, dir = o.dir || (v ? "down" : "right");
    const from = { right: "inset(-20px 100% -20px -20px)", left: "inset(-20px -20px -20px 100%)", down: "inset(-20px -20px 100% -20px)", up: "inset(100% -20px -20px -20px)" }[dir];
    tl.fromTo(el, { clipPath: from }, { clipPath: "inset(-20px -20px -20px -20px)", duration: o.dur || 0.42, ease: o.ease || "power2.out", immediateRender: true }, t);
    return t + (o.dur || 0.42);
  };

  /* ---------- nhãn «Có tiếp thị liên kết» ---------- */
  /* có mặt từ khung đầu của cảnh (không mờ dần) – chỉ khi biến disclose có chữ; top tuỳ cảnh */
  DH.disclose = function (s, o) {
    o = o || {}; const txt = String(s.v.disclose || "").trim(); if (!txt) return null;
    const host = s.$(".ck-stage") || s.root;
    const el = div(host, "dh-disc", (o.top != null ? "top:" + o.top + "px;" : "") + (o.left != null ? "left:" + o.left + "px;" : ""));
    el.textContent = txt;
    return el;
  };

  /* ---------- ảnh cắt nền trắng: hoà vào nền sáng ---------- */
  DH.contain = function (s, sel) { s.$$(sel + " .ck-img, " + sel + " .ck-vid").forEach(function (m) { m.style.objectFit = "contain"; }); };

  /* ---------- chuyển cảnh ---------- */
  /* hai nắp carton: gập vào che khung (nửa đầu), mở bung về phía máy (nửa sau), cảnh mới ở bên trong */
  CK.enters["dh-nap"] = function (s, st) {
    const P = s.pre, half = P * 0.42;
    const mk = function (left) {
      const f = div(s.root, "dh-card", "position:absolute;top:0;height:" + H + "px;width:" + (W / 2 + 2) + "px;z-index:45;pointer-events:none;" +
        (left ? "left:0;box-shadow:inset -18px 0 26px rgba(60,30,5,.35)" : "left:" + (W / 2 - 2) + "px;box-shadow:inset 18px 0 26px rgba(60,30,5,.35)"));
      const t = div(f, "dh-tape v", "top:0;height:" + H + "px;width:130px;" + (left ? "right:0;" : "left:0;"));
      div(t, "dh-tape-i", "");
      gsap.set(f, { transformPerspective: 1500, transformOrigin: left ? "0% 50%" : "100% 50%" });
      return f;
    };
    const L = mk(true), R = mk(false);
    s.tl.fromTo(L, { rotationY: -95 }, { rotationY: 0, duration: half, ease: "power2.in" }, 0);
    s.tl.fromTo(R, { rotationY: 95 }, { rotationY: 0, duration: half, ease: "power2.in" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.01 }, half);
    s.tl.fromTo(L, { rotationY: 0 }, { rotationY: -105, duration: P - half, ease: "power2.out", immediateRender: false }, half);
    s.tl.fromTo(R, { rotationY: 0 }, { rotationY: 105, duration: P - half, ease: "power2.out", immediateRender: false }, half);
    s.tl.set([L, R], { opacity: 0 }, P + 0.001);
  };
  /* dải băng keo lớn quét chéo, cảnh mới lộ ra sau mép băng */
  CK.enters["dh-bang"] = function (s, st) {
    const TH = 440, ANG = 62, half = (TH / 2) / Math.sin(ANG * Math.PI / 180), run = (H / 2) / Math.tan(ANG * Math.PI / 180);
    const band = div(s.root, "dh-tape", "left:" + (W / 2 - 1400) + "px;top:" + (H / 2 - TH / 2) + "px;width:2800px;height:" + TH + "px;z-index:45;pointer-events:none");
    div(band, "dh-tape-i", "");
    const pr = { c: 0 }, c0 = -half - run - 20, c1 = W + half + run + 20;
    const paint = function () {
      const c = pr.c;                                     /* x của tâm dải ở giữa chiều cao khung */
      band.style.transform = "translateX(" + (c - W / 2) + "px) rotate(-" + ANG + "deg)";
      const e = c - half;                                 /* mép sau của dải ở giữa chiều cao – bên trái là cảnh mới */
      st.style.clipPath = "polygon(-10px 0px," + (e + run) + "px 0px," + (e - run) + "px " + H + "px,-10px " + H + "px)";
    };
    s.tl.fromTo(pr, { c: c0 }, { c: c1, duration: s.pre, ease: "power2.inOut", onUpdate: paint, onStart: paint }, 0);
    s.tl.set(st, { clipPath: "none" }, s.pre + 0.001);
    s.tl.set(band, { opacity: 0 }, s.pre + 0.001);
  };

  window.DH = DH;
})();
