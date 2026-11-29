/* Phong cách «Màu nước» – động cơ màu nước (nguồn: tự viết cho Cutkit, không chép mã nào).
   Vệt màu loang = nhiều lớp đa giác rung theo nhiễu có hạt giống + loang mép đọng + bông loang + hạt màu lắng, vẽ MỘT lần thành
   ảnh đệm (canvas) rồi lộ ra sau mép ướt (clip-path / clip canvas) – mỗi khung chỉ đổi đường cắt, không vẽ nhiễu toàn khung.
   Mọi màu đọc từ token CSS (--ck-*, --mn-*) để biến thể chỉ đổi token. Tất định: CK.rng, không hẹn giờ. */
(function () {
  const MN = (window.MN = window.MN || {});
  const clamp = (x, a, b) => Math.max(a == null ? 0 : a, Math.min(b == null ? 1 : b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const ss = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
  MN.clamp = clamp; MN.lerp = lerp; MN.ss = ss;

  /* ---------- màu từ token ---------- */
  const scratch = {};
  const ctx2 = (doc) => { if (!scratch.c) scratch.c = doc.createElement("canvas").getContext("2d"); return scratch.c; };
  MN.tok = function (s, name) { return getComputedStyle(s.root).getPropertyValue(name).trim(); };
  MN.rgb = function (s, c) {
    if (Array.isArray(c)) return c;
    let v = String(c || "");
    if (v.indexOf("--") === 0) v = MN.tok(s, v);
    const g = ctx2(s.root.ownerDocument); g.fillStyle = "black"; g.fillStyle = v || "black"; const h = g.fillStyle;
    if (h[0] === "#") return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
    const m = h.match(/[\d.]+/g) || [0, 0, 0]; return [+m[0], +m[1], +m[2]];
  };
  MN.rgba = (c, a) => "rgba(" + Math.round(c[0]) + "," + Math.round(c[1]) + "," + Math.round(c[2]) + "," + clamp(a).toFixed(3) + ")";
  MN.mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
  MN.num = function (s, name, dflt) { const v = parseFloat(MN.tok(s, name)); return isNaN(v) ? dflt : v; };

  /* ---------- nhiễu có hạt giống ---------- */
  MN.noise = function (seed) {   /* nhiễu trơn một chiều */
    const r = CK.rng(seed), T = []; for (let i = 0; i < 256; i++) T.push(r());
    return (x) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return lerp(T[i & 255], T[(i + 1) & 255], u); };
  };
  MN.loop = function (seed, F) {  /* nhiễu khép vòng: u ∈ [0,1) → [0,1], u = 0 và u = 1 trùng nhau */
    const r = CK.rng(seed), T = []; for (let i = 0; i < F; i++) T.push(r());
    return (u) => { const x = (((u % 1) + 1) % 1) * F, i = Math.floor(x), f = x - i, k = f * f * (3 - 2 * f); return lerp(T[i % F], T[(i + 1) % F], k); };
  };

  /* ---------- hình ---------- */
  /* vệt tròn / bầu dục có mép gợn */
  MN.blob = function (seed, cx, cy, rx, ry, o) {
    o = o || {}; const n = o.n || 72, wob = o.wob == null ? 0.14 : o.wob, A = MN.loop(seed, o.f || 7), B = MN.loop(seed + 3, 23), rot = o.rot || 0;
    const c = Math.cos(rot), si = Math.sin(rot), P = [];
    for (let i = 0; i < n; i++) {
      const u = i / n, a = u * Math.PI * 2, k = 1 + wob * (A(u) - 0.5) * 2 + wob * 0.3 * (B(u) - 0.5) * 2;
      const x = Math.cos(a) * rx * k, y = Math.sin(a) * ry * k; P.push([cx + x * c - y * si, cy + x * si + y * c]);
    }
    return P;
  };
  /* chữ nhật mép rách / loang (khung ảnh, mảnh giấy) */
  MN.rag = function (seed, x, y, w, h, amp, o) {
    o = o || {}; const step = o.step || 12, P = [], A = MN.noise(seed), B = MN.noise(seed + 11); let d = 0;
    const edge = (x0, y0, x1, y1, nx, ny) => {
      const L = Math.hypot(x1 - x0, y1 - y0), n = Math.max(2, Math.round(L / step));
      for (let i = 0; i < n; i++) { const t = i / n, k = (A(d * 0.018) - 0.5) * 2 * amp + (B(d * 0.11) - 0.5) * amp * 0.55; d += L / n;
        P.push([lerp(x0, x1, t) + nx * k, lerp(y0, y1, t) + ny * k]); }
    };
    edge(x, y, x + w, y, 0, -1); edge(x + w, y, x + w, y + h, 1, 0); edge(x + w, y + h, x, y + h, 0, 1); edge(x, y + h, x, y, -1, 0);
    return P;
  };
  /* vũng màu: vài vệt chồng lệch nhau (chỗ chồng đậm hơn như màu nước thật) */
  MN.puddle = function (seed, cx, cy, w, h) {
    const r = CK.rng(seed);
    return [MN.blob(seed, cx, cy, w / 2, h / 2, { wob: 0.2, f: 5, rot: (r() - 0.5) * 0.3 }),
      MN.blob(seed + 1, cx - w * (0.12 + r() * 0.12), cy + h * 0.1, w * 0.3, h * 0.42, { wob: 0.22, f: 6 }),
      MN.blob(seed + 2, cx + w * (0.14 + r() * 0.12), cy - h * 0.06, w * 0.26, h * 0.36, { wob: 0.22, f: 6 })];
  };
  MN.smooth = function (P, it) { for (let k = 0; k < (it || 2); k++) { const Q = []; for (let i = 0; i < P.length; i++) { const a = P[i], b = P[(i + 1) % P.length];
    Q.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25], [a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]); } P = Q; } return P; };
  MN.move = (P, dx, dy, k, rot) => { const c = Math.cos(rot || 0), si = Math.sin(rot || 0); k = k == null ? 1 : k;
    return P.map(([x, y]) => [dx + (x * c - y * si) * k, dy + (x * si + y * c) * k]); };
  const bbox = (polys, pad) => { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    polys.forEach((P) => P.forEach(([x, y]) => { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }));
    return [Math.floor(x0 - pad), Math.floor(y0 - pad), Math.ceil(x1 + pad), Math.ceil(y1 + pad)]; };
  const path = (c, P) => { c.beginPath(); P.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); };
  const centroid = (P) => { let x = 0, y = 0; P.forEach((p) => { x += p[0]; y += p[1]; }); return [x / P.length, y / P.length]; };
  const radius = (P, c) => Math.max.apply(null, P.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1])));

  /* hạt màu lắng (granulation) – một ô lặp cho mỗi tài liệu */
  const granOf = function (doc, c) {
    if (doc.__mnGran) return c.createPattern(doc.__mnGran, "repeat");
    const g = doc.createElement("canvas"); g.width = g.height = 256; const x = g.getContext("2d"), r = CK.rng(4242);
    for (let i = 0; i < 5200; i++) { const rr = r() < 0.88 ? 0.4 + r() * 0.8 : 1 + r() * 1.5; x.beginPath(); x.arc(r() * 256, r() * 256, rr, 0, 7);
      x.fillStyle = "rgba(40,30,22," + (0.05 + r() * 0.2).toFixed(3) + ")"; x.fill(); }
    doc.__mnGran = g; return c.createPattern(g, "repeat");
  };

  /* ---------- VỆT MÀU LOANG → ảnh đệm ----------
     polys: các đa giác (toạ độ khung), col: [r,g,b]; o: {a, soft, jit, blooms, gran, edge, mix:[[r,g,b]…], seed, res} */
  MN.washSprite = function (s, polys, col, o) {
    o = o || {}; const doc = s.root.ownerDocument, res = o.res || 0.75, a = o.a == null ? 0.6 : o.a, soft = o.soft == null ? 5 : o.soft;
    const jit = o.jit == null ? 4 : o.jit, seed = o.seed || 1, r = CK.rng(seed * 7 + 3), dark = MN.mix(col, MN.rgb(s, "--mn-sepia"), 0.42);
    const [x0, y0, x1, y1] = bbox(polys, soft * 3 + jit + 8), w = x1 - x0, h = y1 - y0;
    const cv = doc.createElement("canvas"); cv.width = Math.max(1, Math.ceil(w * res)); cv.height = Math.max(1, Math.ceil(h * res));
    const c = cv.getContext("2d"); c.scale(res, res); c.translate(-x0, -y0);
    const jitP = (P, k) => { const A = MN.loop(seed * 13 + k * 5, 9), B = MN.loop(seed * 17 + k * 7, 9);
      return P.map(([x, y], i) => { const u = i / P.length; return [x + (A(u) - 0.5) * 2 * jit, y + (B(u) - 0.5) * 2 * jit]; }); };
    const union = (fn) => { c.save(); c.beginPath(); polys.forEach((P) => { P.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); }); c.clip(); fn(); c.restore(); };
    /* 1. ba lượt nước, lượt đầu nhoè */
    polys.forEach((P, pi) => { for (let k = 0; k < 3; k++) { c.filter = k === 0 && soft ? "blur(" + (soft * res).toFixed(1) + "px)" : "none";
      path(c, jitP(P, k + pi * 3)); c.fillStyle = MN.rgba(col, a * (k === 0 ? 0.45 : 0.32)); c.fill(); } });
    c.filter = "none";
    const all = [].concat.apply([], polys), ce = centroid(all), R = radius(all, ce);
    /* 2. màu thứ hai loang ướt trong ướt + 3. bông loang (chỗ nước lùi, mép hoa súp lơ) + 4. đậm dần về một phía */
    union(() => {
      (o.mix || []).forEach((mc, mi) => { for (let k = 0; k < 3; k++) { const p = all[Math.floor(r() * all.length)], t = 0.2 + r() * 0.6;
        const bx = lerp(ce[0], p[0], t), by = lerp(ce[1], p[1], t), br = R * (0.25 + r() * 0.35), g = c.createRadialGradient(bx, by, 0, bx, by, br);
        g.addColorStop(0, MN.rgba(mc, a * (0.42 + mi * 0.05))); g.addColorStop(1, MN.rgba(mc, 0)); c.fillStyle = g; c.fillRect(bx - br, by - br, br * 2, br * 2); } });
      const sh = c.createLinearGradient(ce[0] - R, ce[1] - R, ce[0] + R, ce[1] + R);
      sh.addColorStop(0, MN.rgba(col, 0)); sh.addColorStop(1, MN.rgba(dark, a * 0.22)); c.fillStyle = sh; c.fillRect(ce[0] - R, ce[1] - R, R * 2, R * 2);
      const nb = o.blooms == null ? 3 : o.blooms;
      for (let k = 0; k < nb; k++) { const p = all[Math.floor(r() * all.length)], t = 0.25 + r() * 0.55, bx = lerp(ce[0], p[0], t), by = lerp(ce[1], p[1], t);
        const br = R * (0.1 + r() * 0.2);
        c.save(); c.globalCompositeOperation = "destination-out"; const g = c.createRadialGradient(bx, by, 0, bx, by, br);
        g.addColorStop(0, "rgba(0,0,0,0.38)"); g.addColorStop(0.75, "rgba(0,0,0,0.2)"); g.addColorStop(1, "rgba(0,0,0,0)"); c.fillStyle = g; c.fillRect(bx - br, by - br, br * 2, br * 2); c.restore();
        path(c, MN.blob(seed * 31 + k, bx, by, br * 0.9, br * 0.9, { wob: 0.22, f: 11 })); c.lineWidth = 1.6; c.strokeStyle = MN.rgba(dark, a * 0.3); c.stroke(); }
      /* hạt màu lắng */
      if (o.gran !== 0) { c.globalAlpha = clamp((o.gran == null ? 0.5 : o.gran) * (a / 0.6)); c.fillStyle = granOf(doc, c); c.fillRect(x0, y0, w, h); c.globalAlpha = 1; }
    });
    /* 5. mép đọng: viền đậm khi nước khô */
    const ed = o.edge == null ? 0.55 : o.edge;
    if (ed > 0) polys.forEach((P, pi) => { const Q = jitP(P, 1 + pi * 3);
      c.filter = "blur(" + (1.2 * res).toFixed(1) + "px)"; path(c, Q); c.lineWidth = 3.2; c.lineJoin = "round"; c.strokeStyle = MN.rgba(dark, ed * a * 0.55); c.stroke();
      c.filter = "none"; path(c, Q); c.lineWidth = 1.1; c.strokeStyle = MN.rgba(dark, ed * a * 0.45); c.stroke(); });
    return { cv, x: x0, y: y0, w, h };
  };

  /* ---------- NÉT CỌ (dải rộng thay đổi + vệt khô) ---------- */
  const catmull = function (P, step) {
    if (P.length < 3) { const out = []; const L = Math.hypot(P[1][0] - P[0][0], P[1][1] - P[0][1]), n = Math.max(2, Math.round(L / step));
      for (let i = 0; i <= n; i++) out.push([lerp(P[0][0], P[1][0], i / n), lerp(P[0][1], P[1][1], i / n)]); return out; }
    const out = [];
    for (let i = 0; i < P.length - 1; i++) { const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)];
      const L = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]), n = Math.max(2, Math.round(L / step));
      for (let j = 0; j < n; j++) { const t = j / n, t2 = t * t, t3 = t2 * t;
        out.push([0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                  0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)]); } }
    out.push(P[P.length - 1]); return out;
  };
  MN.brush = function (seed, ctrl, w, o) {
    o = o || {}; const P = catmull(ctrl, o.step || 5), n = P.length, A = MN.noise(seed), r = CK.rng(seed + 99), ws = [], nx = [], ny = [];
    const prof = o.prof || "taper";
    for (let i = 0; i < n; i++) { const t = i / (n - 1); let f;
      if (prof === "even") f = Math.min(1, t / 0.05 + 0.4) * Math.min(1, (1 - t) / 0.06 + 0.45);
      else if (prof === "tip") f = Math.pow(1 - t * 0.9, 0.8) * Math.min(1, t / 0.04 + 0.55);
      else f = Math.pow(Math.sin(Math.PI * (0.04 + t * 0.92)), 0.6);
      ws.push(Math.max(0.6, w * f * (1 + 0.22 * (A(i * 0.25) - 0.5) * 2)));
      const a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1; nx.push(-dy / L); ny.push(dx / L); }
    const nb = w >= 7 ? Math.min(7, Math.round(w / 3)) : 0, br = [];
    for (let j = 0; j < nb; j++) { const dash = []; for (let k = 0; k < 6; k++) dash.push(k % 2 ? 2 + r() * w * 0.5 : 20 + r() * 80); br.push({ off: (r() - 0.5) * 0.9, bw: Math.max(0.8, w / nb * (0.6 + r() * 0.6)), a: 0.25 + r() * 0.4, end: 0.75 + r() * 0.25, dash }); }
    return { P, ws, nx, ny, br, a: o.a == null ? 0.85 : o.a };
  };
  MN.drawBrush = function (c, b, p, col, am) {
    if (p <= 0) return; am = am == null ? 1 : am;
    const P = b.P, n = P.length, m = (n - 1) * clamp(p), k = Math.floor(m), cnt = Math.min(n, k + 2);
    c.beginPath();
    for (let i = 0; i < cnt; i++) { const hw = b.ws[i] / 2; const x = P[i][0] + b.nx[i] * hw, y = P[i][1] + b.ny[i] * hw; i ? c.lineTo(x, y) : c.moveTo(x, y); }
    for (let i = cnt - 1; i >= 0; i--) { const hw = b.ws[i] / 2; c.lineTo(P[i][0] - b.nx[i] * hw, P[i][1] - b.ny[i] * hw); }
    c.closePath(); c.fillStyle = MN.rgba(col, b.a * (b.br.length ? 0.62 : 0.92) * am); c.fill();
    if (b.br.length) { c.lineCap = "round"; c.lineJoin = "round";
      b.br.forEach((q) => { const e = Math.min(m, (n - 1) * q.end), kk = Math.floor(e); if (kk < 2) return; c.beginPath();
        for (let i = 0; i <= kk; i++) { const hw = b.ws[i] * q.off; const x = P[i][0] + b.nx[i] * hw, y = P[i][1] + b.ny[i] * hw; i ? c.lineTo(x, y) : c.moveTo(x, y); }
        c.setLineDash(q.dash); c.lineWidth = q.bw; c.strokeStyle = MN.rgba(col, b.a * q.a * am); c.stroke(); });
      c.setLineDash([]); }
  };

  /* ---------- mép ướt: đường cắt lộ dần ---------- */
  /* trả về hàm p → đa giác (toạ độ hộp w × h). mode "sweep" (ang = hướng mép ướt đi tới, rad) hoặc "bloom" (cx, cy theo tỉ lệ) */
  MN.front = function (w, h, o) {
    o = o || {}; const seed = o.seed || 5, A = MN.loop(seed, 13), B = MN.loop(seed + 2, 31);
    if ((o.mode || "sweep") === "bloom") {
      const cx = (o.cx == null ? 0.5 : o.cx) * w, cy = (o.cy == null ? 0.5 : o.cy) * h;
      const Rm = Math.max(Math.hypot(cx, cy), Math.hypot(w - cx, cy), Math.hypot(cx, h - cy), Math.hypot(w - cx, h - cy)) * 1.32, N = 64;
      return (p) => { const R = Rm * p, out = []; for (let i = 0; i < N; i++) { const u = i / N, a = u * Math.PI * 2, k = 1 + 0.2 * (A(u + p * 0.15) - 0.5) * 2 + 0.07 * (B(u) - 0.5) * 2;
        out.push([cx + Math.cos(a) * R * k, cy + Math.sin(a) * R * k]); } return out; };
    }
    const ang = o.ang == null ? 0 : o.ang, ux = Math.cos(ang), uy = Math.sin(ang), vx = -uy, vy = ux, cx = w / 2, cy = h / 2;
    const proj = [[0, 0], [w, 0], [0, h], [w, h]].map(([x, y]) => (x - cx) * ux + (y - cy) * uy), lo = Math.min.apply(null, proj), hi = Math.max.apply(null, proj);
    const L = Math.hypot(w, h) * 0.75, amp = o.amp || Math.min(60, Math.max(14, Math.hypot(w, h) * 0.035)), N = 40;
    return (p) => { const pos = lerp(lo - amp * 1.6, hi + amp * 1.6, p), out = [];
      for (let i = 0; i <= N; i++) { const q = -L + (2 * L * i) / N, off = pos + amp * (A(i / N * 0.6 + p * 0.25) - 0.5) * 2 + amp * 0.4 * (B(i / N) - 0.5) * 2;
        out.push([cx + vx * q + ux * off, cy + vy * q + uy * off]); }
      out.push([cx + vx * L + ux * (lo - 400), cy + vy * L + uy * (lo - 400)], [cx - vx * L + ux * (lo - 400), cy - vy * L + uy * (lo - 400)]);
      return out; };
  };
  const polyCss = (P) => "polygon(" + P.map((p) => p[0].toFixed(1) + "px " + p[1].toFixed(1) + "px").join(",") + ")";
  /* lộ một phần tử sau mép ướt (clip-path), xong thì bỏ cắt */
  MN.wet = function (s, el, t, o) {
    o = o || {}; const w = o.w || el.offsetWidth || parseFloat(el.style.width) || 1080, h = o.h || el.offsetHeight || parseFloat(el.style.height) || 1920;
    const F = MN.front(w, h, o), pr = { p: 0 };
    el.style.clipPath = polyCss(F(0));
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: o.dur || 0.9, ease: o.ease || "power1.out", immediateRender: false,
      onUpdate: function () { el.style.clipPath = pr.p >= 1 ? "none" : polyCss(F(pr.p)); } }, t);
    return el;
  };

  /* ---------- canvas vẽ: vệt màu + nét cọ lộ dần trên MỘT canvas ---------- */
  MN.painter = function (s, host, x, y, w, h, o) {
    o = o || {}; const doc = s.root.ownerDocument, res = o.res || 1;
    const cv = doc.createElement("canvas"); cv.setAttribute("data-layout-ignore", ""); cv.setAttribute("data-mn-gen", ""); cv.className = "mn-paint " + (o.cls || "");
    cv.width = Math.ceil(w * res); cv.height = Math.ceil(h * res);
    cv.style.cssText = "left:" + x + "px;top:" + y + "px;width:" + w + "px;height:" + h + "px;" + (o.z != null ? "z-index:" + o.z + ";" : "");
    host.appendChild(cv);
    const c = cv.getContext("2d"), items = [];
    const P = { el: cv, c, items, x, y, w, h,
      draw: function () {
        c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, cv.width, cv.height); c.setTransform(res, 0, 0, res, -x * res, -y * res);
        items.forEach((it) => { if (it.p <= 0) return;
          if (it.sp) { const sp = it.sp;
            if (it.p < 1) { c.save(); path(c, it.F(it.p).map(([u, v]) => [sp.x + u, sp.y + v])); c.clip(); }
            c.globalAlpha = it.am == null ? 1 : it.am; c.drawImage(sp.cv, sp.x, sp.y, sp.w, sp.h); c.globalAlpha = 1;
            if (it.p < 1) c.restore();
          } else if (it.b) MN.drawBrush(c, it.b, it.p, it.col, it.am);
        });
      },
      /* vệt màu: (đa giác, màu, tuỳ chọn vệt, t, dur, mép ướt) – t == null → có sẵn từ đầu */
      wash: function (polys, col, wo, t, dur, fo) {
        const sp = MN.washSprite(s, polys, MN.rgb(s, col), wo); const it = { sp, p: t == null ? 1 : 0, F: MN.front(sp.w, sp.h, fo || {}) };
        items.push(it); if (t != null) P.anim(it, t, dur || 0.9, (fo && fo.ease) || "power1.out"); return it;
      },
      stroke: function (seed, ctrl, wd, col, bo, t, dur) {
        const it = { b: MN.brush(seed, ctrl, wd, bo), col: MN.rgb(s, col), p: t == null ? 1 : 0, am: bo && bo.am };
        items.push(it); if (t != null) P.anim(it, t, dur || 0.5, (bo && bo.ease) || "power1.inOut"); return it;
      },
      anim: function (it, t, dur, ease) {
        const pr = { p: 0 }; s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: dur, ease, immediateRender: false, onUpdate: function () { it.p = pr.p; P.draw(); } }, t);
      },
    };
    return P;
  };

  /* ---------- MẪU VẼ (tiêu bản tô màu nước) ----------
     MN.motif(s, P, tên, cx, cy, size, t, dur, o) – vẽ lên painter P từng lớp: nền màu → đậm nhạt → nét chi tiết, mỗi lớp lộ sau mép ướt. */
  MN.MOTIFS = ["buom", "la", "hoa", "giot", "mat-troi", "doi", "cay", "ca"];
  MN.motif = function (s, P, name, cx, cy, size, t, dur, o) {
    o = o || {}; const k = size / 600, seed = o.seed || 7, L = [];   /* L: {kind:"w"|"b", …, ph: pha 0..1} */
    const W = (polys, col, wo, ph, fo) => L.push({ kind: "w", polys, col, wo: Object.assign({ seed: seed + L.length * 3 }, wo || {}), ph, fo });
    const B = (ctrl, wd, col, bo, ph) => L.push({ kind: "b", ctrl, wd, col, bo, ph });
    const T = (pts) => MN.move(pts, cx, cy, k, o.rot || 0);
    const S = "--mn-sepia", P1 = "--mn-p1", P2 = "--mn-p2", P3 = "--mn-p3", P4 = "--mn-p4", P5 = "--mn-p5";
    if (name === "buom") {
      const FW = [[4, -14], [40, -90], [104, -160], [184, -196], [240, -186], [252, -146], [222, -88], [160, -36], [78, -4], [12, 4]];
      const HW = [[8, 8], [76, 14], [148, 48], [190, 102], [184, 160], [146, 200], [96, 206], [52, 170], [24, 112], [8, 56]];
      const m = (Q) => Q.map(([x, y]) => [-x, y]);
      const sh = (Q, f, ox, oy) => Q.map(([x, y]) => [ox + (x - ox) * f, oy + (y - oy) * f]);
      [FW, HW].forEach((Q, qi) => [Q, m(Q)].forEach((R, si) => W([T(MN.smooth(R, 2))], P2, { a: 0.62, mix: [MN.rgb(s, P5)], blooms: 2, jit: 5 * k + 1 }, 0.0 + qi * 0.08 + si * 0.04, { ang: si ? Math.PI : 0 })));
      [FW, HW].forEach((Q, qi) => [Q, m(Q)].forEach((R, si) => W([T(MN.smooth(sh(R, 0.5, si ? -10 : 10, qi ? 20 : -20), 2))], P5, { a: 0.42, blooms: 1, edge: 0.3 }, 0.32)));
      /* mép cánh sẫm + chấm sáng */
      [[FW, [2, 3, 4, 5, 6, 7], [118, -110]], [HW, [3, 4, 5, 6, 7], [90, 110]]].forEach(([Q, idx, cc]) => [1, -1].forEach((sg) => {
        const sm = [].concat.apply([], idx.slice(0, -1).map((i, j) => [0, 0.33, 0.66].map((f) => [lerp(Q[i][0], Q[idx[j + 1]][0], f), lerp(Q[i][1], Q[idx[j + 1]][1], f)]))).concat([Q[idx[idx.length - 1]]]), outer = sm.map(([x, y]) => [x * sg, y]);
        const inner = sm.map(([x, y], j) => { const f = 0.8 + 0.06 * Math.sin(j * 1.7); return [(cc[0] + (x - cc[0]) * f) * sg, cc[1] + (y - cc[1]) * f]; }).reverse();
        W([T(outer.concat(inner))], S, { a: 0.5, soft: 2, jit: 2, blooms: 1, gran: 0.6, edge: 0.4 }, 0.55); }));
      [[150, -150], [196, -150], [120, 160], [-150, -150], [-196, -150], [-120, 160]].forEach(([x, y], i) => W([T(MN.blob(seed + 50 + i, x, y, 15, 12, { wob: 0.2 }))], P1, { a: 0.85, edge: 0.4, gran: 0.2, soft: 1.5 }, 0.66));
      /* gân cánh */
      [[[10, -20], [90, -110], [190, -170]], [[14, -10], [120, -80], [220, -120]], [[12, 14], [90, 70], [150, 160]], [[10, 20], [60, 110], [90, 190]]].forEach((v) => [1, -1].forEach((sg) => B(T(v.map(([x, y]) => [x * sg, y])), 3.5 * k + 0.8, S, { prof: "tip", a: 0.45 }, 0.62)));
      B(T([[0, -70], [0, -20], [0, 40], [0, 120]]), 30 * k + 4, S, { prof: "taper", a: 0.92 }, 0.72);
      B(T([[0, -72], [-24, -130], [-60, -168]]), 4 * k + 1, S, { prof: "tip", a: 0.8 }, 0.84);
      B(T([[0, -72], [24, -130], [60, -168]]), 4 * k + 1, S, { prof: "tip", a: 0.8 }, 0.86);
    } else if (name === "la" || name === "cay") {
      const leaf = (ox, oy, ang, Ln, Wd, ph, sd) => {
        const N = 30, pt = (t, side) => { const x = t * Ln, hw = (Wd / 2) * Math.pow(Math.sin(Math.PI * clamp(t)), 0.8) * (1 - 0.3 * t), y = -Ln * 0.08 * Math.sin(Math.PI * t) + side * hw;
          const c = Math.cos(ang), si = Math.sin(ang); return [ox + x * c - y * si, oy + x * si + y * c]; };
        const poly = []; for (let i = 0; i <= N; i++) poly.push(pt(i / N, -1)); for (let i = N - 1; i >= 1; i--) poly.push(pt(i / N, 1));
        const half = []; for (let i = 2; i <= N - 2; i++) half.push(pt(i / N, 0.05)); for (let i = N - 2; i >= 2; i--) half.push(pt(i / N, 0.95));
        W([T(poly)], P3, { a: 0.62, mix: [MN.rgb(s, P2)], blooms: 3, jit: 3 * k + 1, seed: sd }, ph, { ang });
        W([T(half)], P3, { a: 0.34, blooms: 1, edge: 0.25, seed: sd + 1 }, ph + 0.22, { ang });
        B(T([pt(-0.08, 0), pt(0.3, 0), pt(0.7, 0), pt(0.96, 0)]), 7 * k + 1.5, S, { prof: "tip", a: 0.55 }, ph + 0.4);
        for (let v = 1; v <= 5; v++) [-1, 1].forEach((sg) => { const t0 = 0.1 + v * 0.14; B(T([pt(t0, 0), pt(t0 + 0.06, sg * 0.45), pt(t0 + 0.12, sg * 0.8)]), 3 * k + 0.7, S, { prof: "tip", a: 0.3 }, ph + 0.5); });
      };
      if (name === "la") { B(T([[-300, 300], [-250, 240], [-215, 205]]), 12 * k + 2, P5, { prof: "even", a: 0.85 }, 0.0);
        leaf(-220, 200, -0.68, 600, 270, 0.04, seed); leaf(-230, 215, -1.32, 360, 160, 0.24, seed + 9); }
      else {   /* cây: tán tròn + thân */
        B(T([[0, 260], [-6, 160], [4, 40], [0, -20]]), 46 * k + 6, P5, { prof: "even", a: 0.85 }, 0);
        W([T(MN.blob(seed, -90, -120, 190, 160, { wob: 0.18 })), T(MN.blob(seed + 1, 100, -150, 180, 150, { wob: 0.2 })), T(MN.blob(seed + 2, 0, -260, 200, 150, { wob: 0.18 }))], P3, { a: 0.6, mix: [MN.rgb(s, P2), MN.rgb(s, P1)], blooms: 4, jit: 6 * k + 1 }, 0.1, { mode: "bloom", cx: 0.5, cy: 0.6 });
        W([T(MN.blob(seed + 3, 60, -110, 150, 110, { wob: 0.2 }))], P3, { a: 0.38, blooms: 1 }, 0.45);
        W([T(MN.blob(seed + 4, 0, 285, 260, 30, { wob: 0.1 }))], P3, { a: 0.3, edge: 0.2 }, 0.6);
      }
    } else if (name === "hoa") {
      B(T([[0, 300], [10, 180], [-6, 60], [0, 0]]), 12 * k + 2, P3, { prof: "even", a: 0.85 }, 0);
      const lf = MN.blob(seed + 9, 0, 0, 90, 34, { wob: 0.08 }); W([T(MN.move(lf, 80, 190, 1, -0.5))], P3, { a: 0.55, blooms: 1 }, 0.08);
      for (let i = 0; i < 6; i++) { const a = (i / 6) * Math.PI * 2 + 0.3, pet = MN.blob(seed + i, 0, 0, 120, 62, { wob: 0.12 }).map(([x, y]) => [x + 110, y]);
        W([T(MN.move(pet, 0, -40, 1, a))], P4, { a: 0.6, mix: [MN.rgb(s, "--ck-accent")], blooms: 1, jit: 3 }, 0.15 + i * 0.05, { mode: "bloom", cx: 0.2, cy: 0.5 }); }
      W([T(MN.blob(seed + 20, 0, -40, 62, 62, { wob: 0.15 }))], P2, { a: 0.85, mix: [MN.rgb(s, P5)], gran: 0.8 }, 0.55, { mode: "bloom" });
      for (let i = 0; i < 9; i++) { const a = i * 0.7, rr = 20 + (i % 3) * 12; W([T(MN.blob(seed + 30 + i, Math.cos(a) * rr, -40 + Math.sin(a) * rr, 6, 6, { wob: 0.2 }))], S, { a: 0.7, soft: 1, edge: 0, gran: 0 }, 0.7); }
    } else if (name === "giot") {
      const N = 60, drop = []; for (let i = 0; i < N; i++) { const u = i / N, a = u * Math.PI * 2, r0 = 200 * (1 - 0.55 * Math.pow(Math.max(0, -Math.sin(a)), 3));
        drop.push([Math.cos(a) * r0 * (1 - 0.5 * Math.max(0, -Math.sin(a))), 60 + Math.sin(a) * 230 * (Math.sin(a) < 0 ? 1.25 : 1)]); }
      W([T(drop)], P1, { a: 0.68, mix: [MN.rgb(s, P3)], blooms: 2, edge: 0.8 }, 0, { ang: -Math.PI / 2 });
      W([T(MN.blob(seed + 5, -60, 20, 40, 70, { wob: 0.1, rot: 0.3 }))], P1, { a: 0.2, edge: 0.1, gran: 0 }, 0.4);
      W([T(MN.blob(seed + 6, 0, 330, 240, 36, { wob: 0.14 }))], P1, { a: 0.35, edge: 0.4 }, 0.5);
      [[-200, 300], [210, 290], [150, 340], [-150, 350]].forEach(([x, y], i) => W([T(MN.blob(seed + 40 + i, x, y, 14 - i, 10, { wob: 0.25 }))], P1, { a: 0.6, soft: 1 }, 0.62));
    } else if (name === "mat-troi") {
      W([T(MN.blob(seed, 0, 0, 170, 170, { wob: 0.08 }))], P2, { a: 0.75, mix: [MN.rgb(s, "--ck-accent")], blooms: 2, edge: 0.6 }, 0, { mode: "bloom" });
      for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2, r0 = 215, r1 = 285 + (i % 2) * 25;
        B(T([[Math.cos(a) * r0, Math.sin(a) * r0], [Math.cos(a + 0.03) * (r0 + r1) / 2, Math.sin(a + 0.03) * (r0 + r1) / 2], [Math.cos(a) * r1, Math.sin(a) * r1]]), 22 * k + 3, P2, { prof: "taper", a: 0.8 }, 0.4 + i * 0.03); }
    } else if (name === "doi") {
      const hill = (y0, amp, sd) => { const out = [[-300, 300]]; for (let i = 0; i <= 24; i++) { const x = -300 + i * 25; out.push([x, y0 - amp * Math.sin((i / 24) * Math.PI * (1.1 + (sd % 3) * 0.2) + sd) - 10 * Math.sin(i * 1.7 + sd)]); } out.push([300, 300]); return out; };
      W([T(MN.blob(seed + 1, 140, -170, 70, 70, { wob: 0.08 }))], P2, { a: 0.8, mix: [MN.rgb(s, "--ck-accent")] }, 0, { mode: "bloom" });
      W([T(hill(-30, 90, 1))], P1, { a: 0.4, blooms: 2 }, 0.1, { ang: -Math.PI / 2 });
      W([T(hill(70, 80, 2.4))], P3, { a: 0.5, mix: [MN.rgb(s, P1)], blooms: 2 }, 0.3, { ang: -Math.PI / 2 });
      W([T(hill(170, 60, 4.1))], P3, { a: 0.62, mix: [MN.rgb(s, P5), MN.rgb(s, P2)], blooms: 2 }, 0.5, { ang: -Math.PI / 2 });
      [[-150, -150], [-90, -190], [-40, -140]].forEach(([x, y], i) => B(T([[x - 24, y - 6], [x - 8, y - 2], [x, y + 6], [x + 8, y - 2], [x + 24, y - 8]]), 5 * k + 1, S, { prof: "even", a: 0.7 }, 0.75 + i * 0.04));
    } else if (name === "ca") {
      const body = []; for (let i = 0; i < 60; i++) { const u = i / 60, a = u * Math.PI * 2; body.push([Math.cos(a) * 230, Math.sin(a) * 110 * (1 - 0.35 * Math.max(0, Math.cos(a)))]); }
      W([T(body)], P1, { a: 0.62, mix: [MN.rgb(s, P2)], blooms: 2 }, 0, { ang: Math.PI });
      W([T([[200, 0], [300, -90], [280, 0], [300, 90]])], P1, { a: 0.6 }, 0.25);
      W([T(MN.blob(seed + 4, -20, 40, 150, 40, { wob: 0.1 }))], P2, { a: 0.35, edge: 0.2 }, 0.35);
      W([T(MN.blob(seed + 5, -150, -20, 18, 18, { wob: 0.1 }))], S, { a: 0.85, soft: 1, gran: 0 }, 0.6);
      [[-60, -100, 20, -40], [0, -96, 60, -30], [40, 100, 110, 30]].forEach(([a1, b1, a2, b2], i) => B(T([[a1, b1], [(a1 + a2) / 2 + 10, (b1 + b2) / 2], [a2, b2]]), 4 * k + 1, S, { prof: "tip", a: 0.4 }, 0.55 + i * 0.05));
      [[-280, -60, 26], [-320, -140, 18], [-300, -220, 12]].forEach(([x, y, rr], i) => W([T(MN.blob(seed + 60 + i, x, y, rr, rr, { wob: 0.15 }))], P1, { a: 0.35, edge: 0.7, gran: 0 }, 0.7));
    }
    /* lên lịch: pha × dur; mỗi lớp lộ trong ~38 % thời lượng */
    const out = [];
    L.forEach((it, i) => {
      const t0 = t == null ? null : t + it.ph * dur * 0.7, d = Math.max(0.18, dur * (it.kind === "w" ? 0.36 : 0.24));
      if (it.kind === "w") out.push(P.wash(it.polys, it.col, Object.assign({ res: o.res || 0.8 }, it.wo), t0, d, Object.assign({ seed: seed + i }, it.fo || {})));
      else out.push(P.stroke(seed + i * 5, it.ctrl, it.wd, it.col, it.bo, t0, d));
    });
    P.draw();
    return out;
  };

  /* ---------- ẢNH QUA MÀU NƯỚC ----------
     frame: khối chứa .ck-photo (CSS tự đặt vị trí, kích thước). Ảnh được cắt theo vệt loang mép rách (mặt nạ), có vân giấy lên ảnh,
     mép đọng màu và quầng màu loang ra ngoài khung. o: {shape: "rag"|"blob", col, seed, amp, halo, reveal: t|null, dur, mode} */
  MN.photo = function (s, frame, o) {
    o = o || {}; const doc = s.root.ownerDocument, w = frame.offsetWidth, h = frame.offsetHeight, seed = o.seed || 3, amp = o.amp || 16;
    const shape = o.shape === "blob" ? MN.blob(seed, w / 2, h / 2, w / 2 - amp * 1.4, h / 2 - amp * 1.4, { wob: 0.07, f: 6, n: 96 })
      : MN.rag(seed, amp * 1.2, amp * 1.2, w - amp * 2.4, h - amp * 2.4, amp, { step: 10 });
    /* mặt nạ (độ phân giải 0,5) */
    const res = 0.5, m = doc.createElement("canvas"); m.width = Math.ceil(w * res); m.height = Math.ceil(h * res);
    const c = m.getContext("2d"); c.scale(res, res);
    const inset = (P, d) => P.map(([x, y]) => { const dx = x - w / 2, dy = y - h / 2, L = Math.hypot(dx, dy) || 1; return [x - (dx / L) * d, y - (dy / L) * d]; });
    for (let k = 0; k < 3; k++) { const A = MN.loop(seed + k * 9, 11), Bn = MN.loop(seed + k * 9 + 4, 11);
      c.filter = k === 0 ? "blur(7px)" : "blur(1.5px)"; path(c, shape.map(([x, y], i) => [x + (A(i / shape.length) - 0.5) * amp * 0.7, y + (Bn(i / shape.length) - 0.5) * amp * 0.7])); c.fillStyle = "rgba(0,0,0," + (k === 0 ? 0.5 : 0.3) + ")"; c.fill(); }
    c.filter = "blur(4px)"; path(c, inset(shape, amp * 0.9)); c.fillStyle = "rgba(0,0,0,0.75)"; c.fill();
    c.filter = "none"; path(c, inset(shape, amp * 2.2)); c.fillStyle = "black"; c.fill();
    /* lỗ giấy li ti ở mép (vệt khô) */
    const r = CK.rng(seed + 77); c.globalCompositeOperation = "destination-out";
    for (let i = 0; i < 260; i++) { const p = shape[Math.floor(r() * shape.length)], cc = [w / 2, h / 2], t = r() * 0.06, x = lerp(p[0], cc[0], t), y = lerp(p[1], cc[1], t);
      c.beginPath(); c.arc(x, y, 0.8 + r() * 2.6, 0, 7); c.fillStyle = "rgba(0,0,0," + (0.3 + r() * 0.6).toFixed(2) + ")"; c.fill(); }
    c.globalCompositeOperation = "source-over";
    const url = "url(" + m.toDataURL() + ")";
    frame.style.webkitMaskImage = url; frame.style.maskImage = url;
    frame.style.webkitMaskSize = "100% 100%"; frame.style.maskSize = "100% 100%"; frame.style.webkitMaskRepeat = "no-repeat"; frame.style.maskRepeat = "no-repeat";
    /* vân giấy + mép đọng màu trên ảnh */
    CK.el(frame, "", "mn-tooth").setAttribute("data-mn-gen", "");
    const col = MN.rgb(s, o.col || "--mn-p1"), dark = MN.mix(col, MN.rgb(s, "--mn-sepia"), 0.35);
    const ov = doc.createElement("canvas"); ov.setAttribute("data-layout-ignore", ""); ov.setAttribute("data-mn-gen", ""); ov.className = "mn-edge"; ov.width = Math.ceil(w * 0.75); ov.height = Math.ceil(h * 0.75);
    frame.appendChild(ov); const e = ov.getContext("2d"); e.scale(0.75, 0.75);
    e.filter = "blur(14px)"; path(e, shape); e.lineWidth = amp * 4.5; e.strokeStyle = MN.rgba(col, 0.5); e.stroke();
    e.filter = "blur(5px)"; path(e, shape); e.lineWidth = amp * 1.6; e.strokeStyle = MN.rgba(col, 0.45); e.stroke();
    e.filter = "none"; e.save(); path(e, shape); e.lineWidth = amp * 5; e.clip(); e.globalAlpha = 0.55; e.fillStyle = granOf(doc, e); e.fillRect(0, 0, w, h); e.restore();
    e.save(); e.beginPath(); e.rect(0, 0, w, h); inset(shape, amp * 4).forEach(([x, y], i) => (i ? e.lineTo(x, y) : e.moveTo(x, y))); e.closePath(); e.clip("evenodd"); e.globalAlpha = 0.5; e.fillStyle = granOf(doc, e); e.fillRect(0, 0, w, h); e.restore();
    e.filter = "blur(1.2px)"; path(e, shape); e.lineWidth = 3.5; e.strokeStyle = MN.rgba(dark, 0.55); e.stroke(); e.filter = "none";
    for (let i = 0; i < 5; i++) { const p = shape[Math.floor(r() * shape.length)], br = Math.min(w, h) * (0.08 + r() * 0.1), g = e.createRadialGradient(p[0], p[1], 0, p[0], p[1], br);
      g.addColorStop(0, MN.rgba(col, 0.35)); g.addColorStop(1, MN.rgba(col, 0)); e.fillStyle = g; e.fillRect(p[0] - br, p[1] - br, br * 2, br * 2); }
    /* quầng màu loang ra ngoài khung */
    let halo = null;
    if (o.halo !== false && frame.parentNode) {
      const P = MN.painter(s, frame.parentNode, frame.offsetLeft - 90, frame.offsetTop - 90, w + 180, h + 180, { res: 0.6, cls: "mn-halo" });
      frame.parentNode.insertBefore(P.el, frame);
      const big = shape.map(([x, y]) => [frame.offsetLeft + w / 2 + (x - w / 2) * (1 + 50 / w), frame.offsetTop + h / 2 + (y - h / 2) * (1 + 50 / h)]);
      P.wash([big], o.col || "--mn-p1", { a: o.haloA || 0.5, soft: 12, jit: 22, blooms: 3, seed: seed + 5, res: 0.6, mix: o.mix ? [MN.rgb(s, o.mix)] : null }, o.haloAt == null ? null : o.haloAt, o.haloDur || 1.0, { mode: "bloom", seed: seed });
      P.draw(); halo = P;
    }
    if (o.reveal != null) MN.wet(s, frame, o.reveal, { dur: o.dur || 1.0, mode: o.mode || "bloom", ang: o.ang, cx: o.cx, cy: o.cy, seed: seed + 1 });
    return { halo, shape };
  };

  /* lớp màu sẫm láng (glaze) mép trên gợn – đỡ phụ đề / chữ sáng trên ảnh; có sẵn từ khung đầu */
  MN.glaze = function (s, host, x, y, w, h, seed, a) {
    const P = MN.painter(s, host, x - 30, y - 40, w + 60, h + 80, { res: 0.5, cls: "mn-glaze" });
    P.wash([MN.rag(seed || 13, x, y, w, h, 22, { step: 14 })], "--mn-glaze", { a: a || 0.62, soft: 10, jit: 10, blooms: 2, gran: 0.25, edge: 0.3, seed: seed || 13, res: 0.5 });
    P.draw(); return P;
  };
  /* mũi tên cọ: thân cong + hai nét đầu, vẽ lần lượt */
  MN.arrow = function (P, seed, pts, wd, col, t, dur) {
    P.stroke(seed, pts, wd, col, { prof: "taper", a: 0.9 }, t, dur * 0.75);
    const n = pts.length, e = pts[n - 1], b = pts[n - 2], a = Math.atan2(e[1] - b[1], e[0] - b[0]), L = wd * 2.6;
    [0.55, -0.55].forEach((d, i) => P.stroke(seed + 3 + i, [[e[0] - Math.cos(a + d) * L, e[1] - Math.sin(a + d) * L], [e[0] - Math.cos(a + d) * L * 0.45, e[1] - Math.sin(a + d) * L * 0.45], e], wd * 0.8, col, { prof: "tip", a: 0.9 }, t == null ? null : t + dur * 0.7, dur * 0.3));
  };

  /* mảnh giấy mép rách (mặt nạ) – nền đỡ chữ trên ảnh */
  MN.patch = function (s, el, seed, amp) {
    const doc = s.root.ownerDocument, w = el.offsetWidth, h = el.offsetHeight; amp = amp || 9;
    const m = doc.createElement("canvas"); m.width = Math.ceil(w / 2); m.height = Math.ceil(h / 2); const c = m.getContext("2d"); c.scale(0.5, 0.5);
    const P = MN.rag(seed || 9, amp * 1.5, amp * 1.5, w - amp * 3, h - amp * 3, amp, { step: 7 });
    c.filter = "blur(1px)"; path(c, P); c.fillStyle = "black"; c.fill(); c.filter = "none";
    const url = "url(" + m.toDataURL() + ")";
    el.style.webkitMaskImage = url; el.style.maskImage = url; el.style.webkitMaskSize = "100% 100%"; el.style.maskSize = "100% 100%";
    return el;
  };

  /* ---------- CHỮ ----------
     offset trong stage (bỏ qua transform của chuyển cảnh) */
  MN.off = function (el, anc) { let x = 0, y = 0, n = el; while (n && n !== anc) { x += n.offsetLeft || 0; y += n.offsetTop || 0; n = n.offsetParent; } return [x, y]; };
  /* tiêu đề: CK.text + vừa hộp + quét mở theo chiều nét cọ; từ *nhấn* có vệt màu loang phía sau (đúng lúc dòng hiện) */
  MN.title = function (s, el, raw, o) {
    o = o || {}; if (!raw) { el.style.display = "none"; return []; }
    CK.text(el, raw, "line");
    const units = CK.fitBox(el, { w: o.w || 900, h: o.h || 0, min: o.min || 64, start: o.start || 0, pref: o.pref || 0 });
    const t = o.t == null ? s.at(0.1) : o.t, st = o.stagger == null ? 0.16 : o.stagger;
    CK.wipe(s.tl, units.map((u) => u.parentNode), t, { dir: "right", dur: o.dur || 0.75, stagger: st, ease: "power2.out" });
    if (o.swash !== false) MN.swash(s, el, t + 0.35, o);
    return units;
  };
  /* vệt màu loang sau từ nhấn */
  MN.swash = function (s, el, t, o) {
    o = o || {}; const stage = o.stage || s.$(".ck-stage") || s.root, ems = Array.from(el.querySelectorAll(".ck-em")); if (!ems.length) return;
    const rows = [];
    ems.forEach((em) => { const [x, y] = MN.off(em, stage), w = em.offsetWidth, h = em.offsetHeight; if (!w) return;
      const last = rows[rows.length - 1]; if (last && Math.abs(last.y - y) < h * 0.4) { last.x1 = Math.max(last.x1, x + w); } else rows.push({ x0: x, x1: x + w, y, h }); });
    rows.forEach((rw, i) => {
      const fs = parseFloat(getComputedStyle(el).fontSize) || 100, padX = fs * 0.14, top = rw.y + rw.h * 0.42, bot = rw.y + rw.h * 0.94;
      const x = rw.x0 - padX, w = rw.x1 - rw.x0 + padX * 2, h = bot - top, sd = (o.seed || 21) + i * 7;
      const P = MN.painter(s, stage, x - 40, top - 40, w + 80, h + 80, { res: 0.7, cls: "mn-swash" });
      const poly = MN.rag(sd, x, top, w, h, Math.min(10, h * 0.12), { step: 9 }).map(([px, py]) => [px, py + (px - x) / w * -h * 0.08]);
      P.wash([poly], o.swashCol || "--mn-swash", { a: 0.62, soft: 3, jit: 4, blooms: 2, seed: sd, gran: 0.35, res: 0.7 }, t + i * 0.2, 0.7, { ang: 0, seed: sd });
    });
  };
  /* chữ thường: lộ tại chỗ (mực thấm) */
  MN.ink = function (s, el, t, o) { o = o || {}; if (!el || el.classList.contains("ck-empty")) return;
    s.tl.fromTo(el, { opacity: 0, filter: "blur(5px)" }, { opacity: 1, filter: "blur(0px)", duration: o.dur || 0.7, ease: "power1.out" }, t); };

  /* ---------- dựng cảnh, chờ phông ----------
     fn(s) đo chữ để đặt vệt màu, tiêu bản, khung ảnh. Phông còn đang nạp → khi nạp xong, gỡ mọi tween fn đã thêm và mọi lớp màu
     đã sinh rồi dựng lại một lần (vị trí theo đúng phông). */
  const FONTS = ['700 100px "MN Brush"', '400 40px "MN Text"', '600 40px "MN Text"'], PROBE = "ẪỘỮ ế 0123";
  MN.build = function (s, fn) {
    const fs = s.root.ownerDocument.fonts;
    try { FONTS.forEach((f) => fs.load(f, PROBE)); } catch (e) { /* không có FontFaceSet */ }
    const run = () => { const before = new Set(s.tl.getChildren(false, true, true)); fn(s); return s.tl.getChildren(false, true, true).filter((x) => !before.has(x)); };
    let mine = run(), ok = true;
    try { ok = FONTS.every((f) => fs.check(f, PROBE)); } catch (e) { ok = true; }
    if (ok || !fs) return;
    fs.ready.then(function () {
      if (!s.root.getClientRects().length) return;
      mine.forEach((tw) => tw.kill());
      s.root.querySelectorAll("[data-mn-gen]").forEach((n) => n.parentNode && n.parentNode.removeChild(n));
      const keep = CK._cur, fx = CK._fxNow; s._texts = []; CK._cur = s._texts; CK._fxNow = s.v.fxText ? String(s.v.fxText) : "";
      try { mine = run(); } finally { CK._cur = keep; CK._fxNow = fx; }
      if (s.v.fxText) CK.applyTextFx(s, String(s.v.fxText));
      s.tl.seek(s.tl.time(), false);
    });
  };

  /* ---------- chuyển cảnh riêng ---------- */
  /* loang: cảnh mới nở ra từ một giọt màu (mép gợn), xong trong pre */
  CK.enters["mn-loang"] = function (s, st) { MN.wet(s, st, 0, { w: 1080, h: 1920, dur: s.pre, mode: "bloom", cx: 0.5, cy: 0.44, seed: 31, ease: "power2.inOut" }); };
  /* chảy: mép nước ướt chảy từ trên xuống phủ cảnh mới */
  CK.enters["mn-chay"] = function (s, st) { MN.wet(s, st, 0, { w: 1080, h: 1920, dur: s.pre, ang: Math.PI / 2, amp: 70, seed: 17, ease: "power2.inOut" }); };
})();
