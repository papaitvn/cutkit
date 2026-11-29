/* Phong cách «Một nét» – động cơ nét liền (nguồn: tự viết cho Cutkit, không chép mã nào).
   Mỗi cảnh là MỘT nét bút không nhấc lên: nét đi vào từ mép trái ở «mặt đất» (y = MT.J), leo lên vẽ sự vật (hình vẽ một nét
   trong MT.MOTIFS – mỗi hình đi vào từ mặt đất và trở về mặt đất, cành / lá vẽ đi rồi đi ngược lại trên chính nét cũ), vòng quanh
   ảnh, gạch quanh chữ nhấn… rồi đi ra mép phải, nối sang cảnh sau. Một đầu bút mảnh chạy đúng đầu nét.
   Nét = các đoạn cubic Bézier tính sẵn → <path>; vẽ dần bằng stroke-dashoffset theo MỘT biến tiến độ (cùng biến đặt vị trí bút) nên
   bút và nét luôn khớp. Mọi màu đọc từ token CSS (--mt-*, --ck-*). Tất định: CK.rng, không hẹn giờ. */
(function () {
  const G = typeof window !== "undefined" ? window : globalThis;
  const MT = (G.MT = G.MT || {});
  const J = 1600;                       /* mặt đất chung: nét vào / ra khung ở đây để hai cảnh nối nhau */
  MT.J = J;
  const R = (x) => Math.round(x * 10) / 10;
  const rad = (a) => (a * Math.PI) / 180;
  const rngOf = (seed) => (G.CK && G.CK.rng ? G.CK.rng(seed) : (function (a) { return function () { a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; })(seed));

  /* ---------- NÉT: bộ dựng đường liền ----------
     Toạ độ px của khung (1080 × 1920). Mọi lệnh nối tiếp từ điểm hiện tại. Trong một hình vẽ (motif) toạ độ là toạ độ riêng
     của hình: gốc (0, 0) = điểm chạm đất lúc vào, y âm = lên trên, cao ~100 đơn vị; bộ dựng tự đổi sang px. */
  function Line(x, y, o) {
    o = o || {};
    this.parts = [{ x0: x, y0: y, segs: [], cls: o.cls || "" }];
    this.cx = x; this.cy = y; this.f = { ox: 0, oy: 0, k: 1, sx: 1 }; this.rng = rngOf(o.seed || 7); this.wob = o.wob == null ? 1 : o.wob;
  }
  MT.Line = Line;
  const P = Line.prototype;
  P.T = function (x, y) { const f = this.f; return [f.ox + f.sx * f.k * x, f.oy + f.k * y]; };
  P.U = function (X, Y) { const f = this.f; return [(X - f.ox) / (f.sx * f.k), (Y - f.oy) / f.k]; };   /* px → toạ độ khung hiện tại */
  P._push = function (c) { const p = this.parts[this.parts.length - 1]; p.segs.push(c); this.cx = c[4]; this.cy = c[5]; };
  P.C = function (x1, y1, x2, y2, x, y) { const a = this.T(x1, y1), b = this.T(x2, y2), c = this.T(x, y); this._push([a[0], a[1], b[0], b[1], c[0], c[1]]); return this; };
  P.Q = function (x1, y1, x, y) { const p0 = this.U(this.cx, this.cy);
    return this.C(p0[0] + (x1 - p0[0]) * 2 / 3, p0[1] + (y1 - p0[1]) * 2 / 3, x + (x1 - x) * 2 / 3, y + (y1 - y) * 2 / 3, x, y); };
  /* đoạn thẳng «tay vẽ»: hai điểm điều khiển lệch rất nhẹ khỏi đường thẳng */
  P.L = function (x, y, wob) {
    const a = [this.cx, this.cy], b = this.T(x, y), dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy);
    if (L < 0.01) return this;
    const w = (wob == null ? this.wob : wob) * Math.min(5, L * 0.014), nx = -dy / L, ny = dx / L;
    const j1 = (this.rng() - 0.5) * 2 * w, j2 = (this.rng() - 0.5) * 2 * w;
    this._push([a[0] + dx / 3 + nx * j1, a[1] + dy / 3 + ny * j1, a[0] + dx * 2 / 3 + nx * j2, a[1] + dy * 2 / 3 + ny * j2, b[0], b[1]]);
    return this;
  };
  /* cung elip tâm (cx, cy) bán kính (rx, ry) từ góc a0 tới a1 (độ; 0 = phải, 90 = xuống, -90 = lên; a1 < a0 = ngược chiều kim đồng hồ) */
  P.ell = function (cx, cy, rx, ry, a0, a1) {
    const s = this.T(cx + rx * Math.cos(rad(a0)), cy + ry * Math.sin(rad(a0)));
    if (Math.hypot(s[0] - this.cx, s[1] - this.cy) > 0.6) { const u = this.U(s[0], s[1]); this.L(u[0], u[1], 0); }
    const n = Math.max(1, Math.ceil(Math.abs(a1 - a0) / 90 - 1e-6)), d = (a1 - a0) / n;
    for (let i = 0; i < n; i++) {
      const a = rad(a0 + d * i), b = rad(a0 + d * (i + 1)), kk = (4 / 3) * Math.tan(rad(d) / 4);
      const p0 = [cx + rx * Math.cos(a), cy + ry * Math.sin(a)], p3 = [cx + rx * Math.cos(b), cy + ry * Math.sin(b)];
      this.C(p0[0] - kk * rx * Math.sin(a), p0[1] + kk * ry * Math.cos(a), p3[0] + kk * rx * Math.sin(b), p3[1] - kk * ry * Math.cos(b), p3[0], p3[1]);
    }
    return this;
  };
  P.arc = function (cx, cy, r, a0, a1) { return this.ell(cx, cy, r, r, a0, a1); };
  /* cung elip XOAY rot độ (góc a đo trong hệ của elip) */
  P.rell = function (cx, cy, rx, ry, rot, a0, a1) {
    const co = Math.cos(rad(rot)), si = Math.sin(rad(rot)), X = (x, y) => [cx + x * co - y * si, cy + x * si + y * co];
    const s0 = X(rx * Math.cos(rad(a0)), ry * Math.sin(rad(a0))), s = this.T(s0[0], s0[1]);
    if (Math.hypot(s[0] - this.cx, s[1] - this.cy) > 0.6) this.L(s0[0], s0[1], 0);
    const n = Math.max(1, Math.ceil(Math.abs(a1 - a0) / 90 - 1e-6)), d = (a1 - a0) / n;
    for (let i = 0; i < n; i++) {
      const a = rad(a0 + d * i), b = rad(a0 + d * (i + 1)), kk = (4 / 3) * Math.tan(rad(d) / 4);
      const c1 = X(rx * Math.cos(a) - kk * rx * Math.sin(a), ry * Math.sin(a) + kk * ry * Math.cos(a));
      const c2 = X(rx * Math.cos(b) + kk * rx * Math.sin(b), ry * Math.sin(b) - kk * ry * Math.cos(b)), e = X(rx * Math.cos(b), ry * Math.sin(b));
      this.C(c1[0], c1[1], c2[0], c2[1], e[0], e[1]);
    }
    return this;
  };
  /* tia đi ra rồi quay về trên chính nó (cành, tia nắng, sợi râu) – từ điểm hiện tại theo hướng góc a (độ, toạ độ khung), dài len */
  P.spike = function (a, len, gap) {
    const p = this.U(this.cx, this.cy), g = gap || 0, ux = Math.cos(rad(a)), uy = Math.sin(rad(a));
    if (g) this.L(p[0] + ux * g, p[1] + uy * g, 0);
    this.L(p[0] + ux * (g + len), p[1] + uy * (g + len), 0.4); this.L(p[0] + ux * g, p[1] + uy * g, 0.4);
    if (g) this.L(p[0], p[1], 0);
    return this;
  };
  /* đánh dấu / đi ngược lại đúng đoạn đã vẽ giữa hai dấu (nét đi ngược trên nét cũ – nhìn như không có) */
  P.mark = function () { const pi = this.parts.length - 1; return { pi, i: this.parts[pi].segs.length, x: this.cx, y: this.cy }; };
  P.rev = function (m0, m1) {
    m1 = m1 || this.mark(); const list = [];
    for (let pi = m0.pi; pi <= m1.pi; pi++) {
      const sg = this.parts[pi].segs, a = pi === m0.pi ? m0.i : 0, b = pi === m1.pi ? m1.i : sg.length;
      for (let i = a; i < b; i++) list.push({ c: sg[i], s: i > 0 ? [sg[i - 1][4], sg[i - 1][5]] : [this.parts[pi].x0, this.parts[pi].y0] });
    }
    if (!list.length) return this;
    const last = list[list.length - 1].c;
    if (Math.hypot(last[4] - this.cx, last[5] - this.cy) > 0.6) { const u = this.U(last[4], last[5]); this.L(u[0], u[1], 0); }
    for (let i = list.length - 1; i >= 0; i--) { const c = list[i].c, s0 = list[i].s; this._push([c[2], c[3], c[0], c[1], s0[0], s0[1]]); }
    return this;
  };
  /* vẽ chuỗi điểm khép kín mềm (Catmull-Rom → Bézier), bắt đầu ở điểm i0; over = phần đi quá điểm đầu (0..1 vòng) */
  P.smooth = function (pts, o) {
    o = o || {}; const n = pts.length, i0 = o.i0 || 0, closed = o.closed !== false, t = o.tension == null ? 1 : o.tension;
    const at = (i) => (closed ? pts[((i % n) + n) % n] : pts[Math.max(0, Math.min(n - 1, i))]);
    const first = at(i0);
    if (Math.hypot(first[0] - this.cx, first[1] - this.cy) > 0.6 && !o.noLead) { const u = this.U(first[0], first[1]); this.L(u[0], u[1], 0); }
    const steps = (closed ? n : n - 1) + Math.round((o.over || 0) * n);
    for (let k = 0; k < steps; k++) {
      const i = i0 + k, p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2);
      const c1 = [p1[0] + (p2[0] - p0[0]) * t / 6, p1[1] + (p2[1] - p0[1]) * t / 6], c2 = [p2[0] - (p3[0] - p1[0]) * t / 6, p2[1] - (p3[1] - p1[1]) * t / 6];
      const a = this.U(c1[0], c1[1]), b = this.U(c2[0], c2[1]), e = this.U(p2[0], p2[1]);
      this.C(a[0], a[1], b[0], b[1], e[0], e[1]);
    }
    return this;
  };
  /* tách phần mới (để hẹn giờ riêng / đổi lớp màu) – nét vẫn liền vì phần mới bắt đầu đúng chỗ phần cũ dừng */
  P.seg = function (cls) {
    const last = this.parts[this.parts.length - 1];
    if (!last.segs.length) { last.cls = cls || ""; return this; }
    this.parts.push({ x0: this.cx, y0: this.cy, segs: [], cls: cls || "" }); return this;
  };
  /* một hình vẽ một nét tại điểm hiện tại (đang ở mặt đất): size = px cho 100 đơn vị; o.flip = soi gương (đi từ phải sang trái) */
  P.motif = function (name, size, o) {
    o = o || {}; const fn = MT.MOTIFS[name] || MT.MOTIFS.tim, keep = this.f;
    this.f = { ox: this.cx, oy: this.cy, k: size / 100, sx: o.flip ? -1 : 1 };
    try { fn(this, o); } finally { this.f = keep; }
    return this;
  };
  P.width = function (name, size) { return ((MT.MOTIFS[name] || MT.MOTIFS.tim).w || 100) * size / 100; };
  P.d = function (part) {
    return "M" + R(part.x0) + " " + R(part.y0) + part.segs.map((c) => "C" + c.map(R).join(" ")).join("");
  };
  /* các điểm dọc nét (để làm đường cắt ảnh) */
  MT.bez = function (p0, c, t) {
    const u = 1 - t, a = u * u * u, b = 3 * u * u * t, d = 3 * u * t * t, e = t * t * t;
    return [a * p0[0] + b * c[0] + d * c[2] + e * c[4], a * p0[1] + b * c[1] + d * c[3] + e * c[5]];
  };

  /* ---------- HÌNH VẼ MỘT NÉT (tự vẽ) ----------
     Mỗi hình: vào ở (0, 0) trên mặt đất, ra ở (w, 0). Cao ~100 đơn vị (một số hình cao hơn). */
  const M = (MT.MOTIFS = {});
  const def = (name, w, fn) => { fn.w = w; M[name] = fn; };
  def("hat", 84, (g) => {                                        /* hạt thóc nằm trên đất: vỏ trấu bầu dục, đường sống giữa, đuôi nhọn */
    g.L(22, 0); g.rell(44, -13, 26, 11.5, -7, 100, 460); g.L(70, -16, 0.2); g.L(80, -20, 0.2); g.L(72, -11, 0.2); g.L(66, -3, 0.3); g.L(84, 0);
  });
  def("mam", 46, (g) => {                                        /* mầm hai lá */
    g.L(20, 0); const m0 = g.mark(); g.C(20, -20, 19, -40, 21, -58); const m1 = g.mark();
    g.C(10, -60, 0, -70, -3, -85); g.C(10, -86, 20, -76, 21, -60);
    g.C(27, -75, 38, -84, 53, -81); g.C(48, -66, 35, -60, 21, -58);
    g.rev(m0, m1); g.L(46, 0);
  });
  def("lua", 74, (g) => {                                        /* khóm lúa trĩu bông */
    g.L(14, 0); g.C(10, -18, 0, -38, -12, -56); g.C(-2, -42, 8, -22, 17, -3);
    const m0 = g.mark(); g.C(18, -40, 22, -76, 30, -98); const m1 = g.mark();
    const p0 = g.U(g.cx, g.cy), c = [42, -112, 64, -100, 68, -66];
    g.C(c[0], c[1], c[2], c[3], c[4], c[5]);
    for (let i = 0; i < 4; i++) {                                 /* hạt thóc là những vòng nhỏ dọc bông, đi ngược từ ngọn về */
      const t = 1 - i * 0.24, q = MT.bez(p0, c, t), q2 = MT.bez(p0, c, Math.max(0, t - 0.02));
      const tx = q[0] - q2[0], ty = q[1] - q2[1], L = Math.hypot(tx, ty) || 1, rot = (Math.atan2(ty, tx) * 180) / Math.PI;
      const nx = -ty / L, ny = tx / L, r = 5.2, cx = q[0] + nx * r * 1.1, cy = q[1] + ny * r * 1.1;
      g.L(q[0], q[1], 0); const a = (Math.atan2(q[1] - cy, q[0] - cx) * 180) / Math.PI - rot;
      g.rell(cx, cy, r * 1.5, r, rot + 90, a - 90, a + 270);
      g.L(q[0], q[1], 0);
    }
    g.L(30, -98, 0); g.rev(m0, m1); g.C(26, -2, 30, 0, 36, 0); g.L(74, 0);
  });
  def("cay", 96, (g) => {                                        /* cây tán tròn */
    g.L(42, 0); const m0 = g.mark(); g.C(43, -14, 45, -30, 45, -46); const m1 = g.mark();
    const cx = 47, cy = -76, Rr = 32, A = [];
    for (let i = 0; i <= 7; i++) A.push(100 + i * (340 / 7));
    let prev = [cx + Rr * Math.cos(rad(A[0])), cy + Rr * Math.sin(rad(A[0]))];
    g.L(prev[0], prev[1], 0);
    for (let i = 1; i < A.length; i++) {
      const a = rad(A[i]), m = rad((A[i] + A[i - 1]) / 2), p = [cx + Rr * Math.cos(a), cy + Rr * Math.sin(a)], b = Rr * 0.42;
      const mo = [cx + (Rr + b) * Math.cos(m), cy + (Rr + b) * Math.sin(m)];
      g.C(prev[0] + (mo[0] - cx) * 0.25 + (mo[0] - prev[0]) * 0.5, prev[1] + (mo[1] - cy) * 0.25 + (mo[1] - prev[1]) * 0.5,
        p[0] + (mo[0] - cx) * 0.25 + (mo[0] - p[0]) * 0.5, p[1] + (mo[1] - cy) * 0.25 + (mo[1] - p[1]) * 0.5, p[0], p[1]);
      prev = p;
    }
    g.L(45, -46, 0); g.L(56, -64, 0.3); g.L(45, -50, 0.3);       /* một cành nhỏ trong tán */
    g.rev(m0, m1); g.L(96, 0);
  });
  def("hoa", 72, (g) => {                                        /* bông hoa năm cánh + lá */
    g.L(30, 0); g.C(36, -6, 48, -20, 62, -24); g.C(55, -10, 43, -3, 31, -1);
    const m0 = g.mark(); g.C(30, -26, 32, -50, 30, -64); const m1 = g.mark();
    const cx = 30, cy = -82, r = 8, L = 26;
    for (let i = 0; i < 5; i++) {
      const a = 90 + i * 72, p = [cx + r * Math.cos(rad(a)), cy + r * Math.sin(rad(a))];
      g.arc(cx, cy, r, i ? a - 72 : a, a);
      g.rell(cx + (r + L / 2) * Math.cos(rad(a)), cy + (r + L / 2) * Math.sin(rad(a)), L / 2 + 1, 8.5, a, 180, 540);
      g.L(p[0], p[1], 0);
    }
    g.arc(cx, cy, r, 378, 450); g.L(30, -64, 0);
    g.rev(m0, m1); g.L(72, 0);
  });
  def("la", 62, (g) => {                                         /* chiếc lá có gân */
    g.L(20, 0); const m0 = g.mark(); g.C(22, -10, 26, -18, 30, -25); const m1 = g.mark();
    g.C(8, -40, 10, -82, 48, -104); g.C(66, -72, 60, -36, 30, -25);
    const v0 = g.mark(); const pts = [[34, -40], [38, -58], [42, -76], [45, -92]];
    pts.forEach((p, i) => { g.L(p[0], p[1], 0.3); if (i < 3) { g.spike(-150 + i * 6, 14 - i * 2); g.spike(-40 - i * 6, 13 - i * 2); } });
    g.rev(v0); g.rev(m0, m1); g.L(62, 0);
  });
  def("bong-den", 84, (g) => {                                   /* bóng đèn – ý tưởng */
    g.L(36, 0); g.L(36, -16, 0.2);
    g.L(38, -30, 0.2); g.L(34, -40, 0.2); g.L(40, -47, 0.2); g.L(46, -40, 0.2); g.L(42, -30, 0.2); g.L(44, -16, 0.2);
    g.C(44, -24, 62, -32, 62, -52);
    const cx = 40, cy = -54, r = 22;
    [[0, -40], [-40, -65], [-65, -90], [-90, -115], [-115, -140], [-140, -180]].forEach((ab, i) => {
      g.arc(cx, cy, r, ab[0], ab[1]); if (i < 5) g.spike(ab[1], 13, 7);
    });
    g.C(18, -32, 36, -24, 36, -16); g.L(44, -13, 0); g.L(36, -10, 0); g.L(44, -7, 0); g.L(40, -4, 0); g.L(40, 0, 0); g.L(84, 0);
  });
  def("sach", 108, (g) => {                                      /* quyển sách mở */
    g.L(6, 0); g.L(6, -50); g.C(20, -57, 38, -57, 52, -46); const m0 = g.mark(); g.L(52, 0, 0.3); g.L(52, -46, 0);
    g.C(64, -57, 84, -57, 98, -50);
    [-38, -28, -18].forEach((y) => { g.L(98, y, 0.3); g.L(64, y + 1, 0.5); g.L(98, y, 0.3); });
    g.L(98, 0, 0.3); g.L(108, 0);
  });
  def("nha", 108, (g) => {                                       /* ngôi nhà có ống khói */
    g.L(14, 0); g.L(14, -46); g.L(4, -44); g.L(50, -88); g.L(70, -70); g.L(70, -82); g.L(79, -82); g.L(79, -62); g.L(96, -44); g.L(86, -46);
    g.L(86, 0); g.L(62, 0); g.L(62, -30); g.L(44, -30); g.L(44, 0); g.L(108, 0);
  });
  def("tim", 104, (g) => {                                       /* trái tim */
    g.L(50, 0); g.C(28, -18, 6, -38, 12, -62); g.C(17, -80, 44, -82, 50, -62); g.C(56, -82, 83, -80, 88, -62); g.C(94, -38, 72, -18, 50, 0); g.L(104, 0);
  });
  def("mat-troi", 110, (g) => {                                  /* mặt trời trên đồi */
    g.L(4, 0); g.C(22, 0, 34, -30, 56, -30); const m0 = g.mark(); g.L(57, -46, 0.3); const m1 = g.mark();
    const cx = 58, cy = -66, r = 18;
    for (let i = 0; i < 8; i++) { const a = 90 + i * 45; g.arc(cx, cy, r, a, a + 45); if (i < 7) g.spike(a + 45, 13, 6); }
    g.L(57, -46, 0); g.rev(m0, m1); g.C(74, -30, 86, -6, 102, 0); g.L(110, 0);
  });
  def("chim", 96, (g) => {                                       /* chú chim đứng */
    g.L(32, 0); g.L(40, -12, 0.3);
    g.ell(44, -26, 22, 14, 100, 172); g.L(4, -36, 0.3); g.L(22, -29, 0.3);
    g.ell(44, -26, 22, 14, 186, 320);
    const hx = 67, hy = -42, hr = 9; g.arc(hx, hy, hr, 131, 360); g.spike(4, 12); g.arc(hx, hy, hr, 0, 491);
    g.ell(44, -26, 22, 14, 320, 452); g.L(50, 0, 0.3); g.L(96, 0);
  });
  def("ca", 106, (g) => {                                        /* con cá bơi trên sóng nước */
    g.C(6, -6, 14, -6, 20, 0); g.C(26, 6, 34, 6, 40, 0);
    g.C(42, -8, 40, -16, 34, -24); g.L(48, -36, 0.3);
    g.C(62, -22, 86, -20, 98, -36); g.C(86, -52, 62, -52, 48, -36); g.L(34, -48, 0.3); g.L(42, -36, 0.3);
    g.C(54, -24, 58, -10, 62, 0); g.C(68, 6, 76, 6, 84, 0); g.C(90, -6, 98, -6, 106, 0);
  });
  def("bat-com", 112, (g) => {                                   /* bát cơm bốc khói */
    g.L(30, 0); g.L(32, -6, 0.2); g.C(12, -12, 4, -32, 6, -42);
    g.C(12, -56, 24, -60, 34, -56); g.C(40, -64, 48, -66, 52, -64);
    const m0 = g.mark(); g.C(46, -74, 58, -82, 52, -92); g.C(46, -100, 56, -108, 51, -118); g.rev(m0);
    g.C(58, -66, 64, -62, 68, -56); g.C(78, -60, 88, -56, 94, -42);
    g.L(6, -42, 0.4); g.L(94, -42, 0.4); g.L(112, -78, 0.3); g.L(96, -46, 0.3); g.L(106, -84, 0.3); g.L(92, -44, 0.3);
    g.C(96, -32, 90, -12, 68, -6); g.L(70, 0, 0.2); g.L(112, 0);
  });
  def("dong-ho", 104, (g) => {                                   /* đồng hồ báo thức */
    g.L(24, 0); const cx = 52, cy = -44, r = 30;
    g.L(cx + r * Math.cos(rad(130)), cy + r * Math.sin(rad(130)), 0.3);
    g.arc(cx, cy, r, 130, 230);
    const bell = (a) => { const p = [cx + r * Math.cos(rad(a)), cy + r * Math.sin(rad(a))], c = [cx + (r + 9) * Math.cos(rad(a)), cy + (r + 9) * Math.sin(rad(a))];
      const s = (Math.atan2(p[1] - c[1], p[0] - c[0]) * 180) / Math.PI; g.arc(c[0], c[1], 9, s, s + 360); };
    bell(230); g.arc(cx, cy, r, 230, 270); g.L(cx, cy, 0.3); g.L(cx + 15, cy + 7, 0.3); g.L(cx, cy, 0.3); g.L(cx, cy - r, 0.3);
    g.arc(cx, cy, r, 270, 310); bell(310); g.arc(cx, cy, r, 310, 410); g.L(80, 0, 0.3); g.L(104, 0);
  });
  def("nui", 108, (g) => {                                       /* dãy núi */
    g.L(8, 0); g.L(30, -44); g.L(38, -34); g.L(60, -86); g.L(73, -60); g.L(80, -68); g.L(102, 0); g.L(108, 0);
  });
  def("ngoi-sao", 104, (g) => {                                  /* ngôi sao đứng trên hai cánh */
    const cx = 52, cy = -31, Ro = 38, Ri = 16, pt = (a, r) => [cx + r * Math.cos(rad(a)), cy + r * Math.sin(rad(a))];
    const s = pt(126, Ro); g.L(s[0] - 4, 0); g.L(s[0], s[1], 0.3);
    for (let i = 1; i <= 10; i++) { const p = pt(126 + i * 36, i % 2 ? Ri : Ro); g.L(p[0], p[1], 0.5); }
    g.L(pt(54, Ro)[0] + 4, 0, 0.3); g.L(104, 0);
  });
  def("cau-hoi", 74, (g) => {                                    /* dấu hỏi */
    g.L(42, 0); g.arc(47, -6, 5, 180, 540); const m0 = g.mark(); g.L(47, -22, 0.2); g.L(47, -36, 0.2);
    g.C(47, -46, 66, -50, 66, -68); g.C(66, -86, 52, -94, 44, -94); g.C(33, -94, 25, -87, 25, -75); g.rev(m0); g.L(74, 0);
  });
  def("coc", 100, (g) => {                                       /* cốc nước ấm */
    g.L(24, 0); g.C(22, -16, 20, -36, 20, -52); g.L(46, -52, 0.3);
    const m0 = g.mark(); g.C(40, -62, 52, -70, 46, -80); g.C(40, -90, 50, -98, 45, -106); g.rev(m0);
    g.L(72, -52, 0.3); g.L(72, -42, 0.3); g.C(92, -44, 94, -14, 70, -16); g.C(70, -10, 70, -4, 68, 0); g.L(100, 0);
  });
  def("nguoi", 84, (g) => {                                      /* người đứng dang tay */
    g.L(34, 0); g.L(44, -40, 0.4); const m0 = g.mark(); g.L(45, -70, 0.4); const m1 = g.mark();
    g.L(26, -52, 0.4); g.L(45, -68, 0.4); g.L(64, -52, 0.4); g.L(45, -70, 0.4);
    g.arc(45, -81, 11, 90, 450); g.rev(m0, m1); g.L(56, 0, 0.4); g.L(84, 0);
  });
  def("mat", 100, (g) => {                                       /* gương mặt nhìn nghiêng – một nét */
    g.L(22, 0); g.C(24, -18, 20, -38, 22, -54);
    g.C(32, -56, 38, -64, 32, -71); g.C(28, -76, 23, -71, 24, -64);
    g.C(12, -72, 16, -98, 42, -102); g.C(62, -106, 76, -94, 78, -80); g.C(79, -74, 79, -71, 80, -67);
    const m0 = g.mark(); g.L(71, -66, 0.3); g.ell(70, -64, 4.5, 2.6, -180, 180); g.L(71, -66, 0); g.L(80, -67, 0.3);
    g.L(89, -56, 0.3); g.L(81, -52, 0.3); g.C(85, -49, 81, -47, 83, -45); g.C(85, -43, 81, -41, 81, -39);
    g.C(83, -33, 75, -28, 67, -30); g.C(64, -20, 66, -10, 66, 0); g.L(100, 0);
  });
  def("nut", 30, (g) => { g.L(15, 0); g.arc(15, -11, 11, 90, 450); g.L(30, 0); });   /* nút thắt nhỏ (đánh dấu bước) */
  MT.MOTIF_LIST = Object.keys(M).filter((k) => k !== "nut");
  MT.motif = (name) => (M[name] ? name : null);

  /* ---------- KHUNG ẢNH bằng nét ---------- */
  /* vòng mềm quanh (cx, cy): n điểm, lệch nhẹ có hạt giống; bắt đầu ở góc a0 (độ) và đi theo chiều kim đồng hồ */
  MT.blob = function (seed, cx, cy, rx, ry, o) {
    o = o || {}; const n = o.n || 14, wob = o.wob == null ? 0.05 : o.wob, r = rngOf(seed), a0 = o.a0 == null ? 90 : o.a0, sq = o.sq || 0, pts = [];
    for (let i = 0; i < n; i++) {
      const a = rad(a0 + (i * 360) / n), k = 1 + (r() - 0.5) * 2 * wob;
      let x = Math.cos(a), y = Math.sin(a);
      if (sq) { const m = Math.pow(Math.pow(Math.abs(x), 2 + sq * 6) + Math.pow(Math.abs(y), 2 + sq * 6), 1 / (2 + sq * 6)); x /= m; y /= m; }   /* vuông dần (siêu elip) */
      pts.push([cx + x * rx * k, cy + y * ry * k]);
    }
    return pts;
  };
  /* đường cắt CSS (clip-path: path()) của chuỗi điểm khép kín, toạ độ tính từ góc (ox, oy) của khung ảnh */
  MT.clipPath = function (pts, ox, oy) {
    const ln = new Line(pts[0][0], pts[0][1], { wob: 0 }); ln.smooth(pts, { i0: 0 });
    const p = ln.parts[0]; return "path('M" + R(p.x0 - ox) + " " + R(p.y0 - oy) + p.segs.map((c) => "C" + c.map((v, i) => R(v - (i % 2 ? oy : ox))).join(" ")).join("") + "Z')";
  };
  MT.bbox = function (pts, pad) {
    pad = pad || 0; const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
    const x = Math.min.apply(null, xs) - pad, y = Math.min.apply(null, ys) - pad;
    return { x, y, w: Math.max.apply(null, xs) + pad - x, h: Math.max.apply(null, ys) + pad - y };
  };
  /* đặt khung ảnh .mt-ph theo vòng nét pts, cắt theo đúng vòng (lùi vào trong in px để nét đè lên mép ảnh) */
  MT.frame = function (ph, pts, inset) {
    const c = pts.reduce((a, p) => [a[0] + p[0] / pts.length, a[1] + p[1] / pts.length], [0, 0]), k = inset || 0;
    const inner = pts.map((p) => { const dx = p[0] - c[0], dy = p[1] - c[1], L = Math.hypot(dx, dy) || 1; return [p[0] - (dx / L) * k, p[1] - (dy / L) * k]; });
    const b = MT.bbox(inner, 2);
    Object.assign(ph.style, { left: b.x + "px", top: b.y + "px", width: b.w + "px", height: b.h + "px" });
    ph.style.clipPath = MT.clipPath(inner, b.x, b.y);
    return b;
  };
  /* ảnh tràn ra từ điểm bút bắt đầu vòng (mực loang) – xong khi vòng khép */
  MT.flood = function (s, ph, b, from, t, dur) {
    const cam = ph.querySelector(".ck-photo") || ph, fx = from[0] - b.x, fy = from[1] - b.y, rr = Math.hypot(Math.max(fx, b.w - fx), Math.max(fy, b.h - fy)) + 20;
    s.tl.fromTo(cam, { clipPath: "circle(0px at " + R(fx) + "px " + R(fy) + "px)" }, { clipPath: "circle(" + R(rr) + "px at " + R(fx) + "px " + R(fy) + "px)", duration: dur, ease: "power1.inOut" }, t);
  };

  /* ---------- dựng lớp nét + bút trong cảnh ---------- */
  MT.tok = (s, name) => getComputedStyle(s.root).getPropertyValue(name).trim();
  MT.off = function (el, stop) {                /* toạ độ của el trong stop (không bị ảnh hưởng bởi transform) */
    let x = 0, y = 0, n = el;
    while (n && n !== stop) { x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; }
    return [x, y];
  };
  MT.layer = function (s, host, o) {
    o = o || {}; const svg = CK.svg(host, "svg", { class: "mt-svg", viewBox: "0 0 1080 1920", width: "1080", height: "1920" });
    svg.setAttribute("data-mt-gen", ""); svg.setAttribute("data-layout-ignore", ""); if (o.z != null) svg.style.zIndex = o.z;
    return svg;
  };
  /* bút: đầu ngòi mảnh + bóng đổ xiên, chạy theo đầu nét */
  MT.pen = function (s, svg) {
    const g = CK.svg(svg, "g", { class: "mt-pen" }), sh = CK.svg(g, "g", { transform: "translate(34 26)" });
    const ang = rad(-58), ux = Math.cos(ang), uy = Math.sin(ang), nx = -uy, ny = ux;
    const poly = (pts) => pts.map((p) => R(p[0]) + "," + R(p[1])).join(" ");
    const at = (d, w) => [ux * d + nx * w, uy * d + ny * w];
    const body = [at(0, 0), at(34, 6.5), at(46, 9), at(520, 11), at(520, -11), at(46, -9), at(34, -6.5)];
    CK.svg(sh, "polygon", { class: "mt-pen-sh", points: poly(body) });
    CK.svg(g, "polygon", { class: "mt-pen-body", points: poly(body) });
    CK.svg(g, "polygon", { class: "mt-pen-hi", points: poly([at(48, -5), at(510, -6), at(510, -3), at(48, -2.5)]) });
    g.style.opacity = "0";
    return g;
  };
  /* vẽ một phần của nét từ t trong dur giây; bút (nếu có) đi theo đầu nét */
  MT.draw = function (s, path, t, dur, o) {
    o = o || {}; const pen = o.pen; path.setAttribute("pathLength", "1"); path.setAttribute("stroke-dasharray", "1 2"); path.setAttribute("stroke-dashoffset", "1");
    const pr = { p: 0 };
    const paint = function () {
      path.setAttribute("stroke-dashoffset", String(1 - pr.p));
      if (pen) { let L = 0; try { L = path.getTotalLength(); } catch (e) { L = 0; }
        if (L) { const q = path.getPointAtLength(L * pr.p); pen.setAttribute("transform", "translate(" + R(q.x) + " " + R(q.y) + ")"); } }
    };
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: Math.max(0.05, dur), ease: o.ease || "sine.inOut", onUpdate: paint, onStart: paint }, t);
    return t + dur;
  };
  /* dựng mọi phần của một Line thành <path> trong svg; plan = [[t, dur, ease?], …] theo từng phần (thiếu thì nối tiếp) */
  MT.ink = function (s, svg, line, plan, o) {
    o = o || {}; const els = [], pen = o.pen;
    line.parts.forEach((p, i) => {
      if (!p.segs.length) return;
      const el = CK.svg(svg, "path", { class: "mt-ln" + (p.cls ? " " + p.cls : ""), d: line.d(p) });
      if (pen) svg.appendChild(pen);           /* bút luôn nằm trên nét */
      els.push(el);
      const pl = (plan && plan[i]) || null;
      if (pl) MT.draw(s, el, pl[0], pl[1], { pen, ease: pl[2] });
      else el.setAttribute("stroke-dashoffset", "0");
    });
    if (pen && line.parts.length) {
      const p0 = line.parts[0]; pen.setAttribute("transform", "translate(" + R(p0.x0) + " " + R(p0.y0) + ")");
      s.tl.set(pen, { opacity: 1 }, 0);
    }
    return els;
  };

  /* ---------- chữ ---------- */
  /* chữ hiện từ trái sang như được viết (quét theo chiều viết); dựng bằng CK.text → hiệu ứng chữ có tên đổi được */
  MT.write = function (s, el, raw, o) {
    o = o || {}; if (!raw) { el.style.display = "none"; return []; }
    CK.text(el, raw, "line");
    const units = CK.fitBox(el, { w: o.w || 900, h: o.h || 0, min: o.min || 56, start: o.start || 0, pref: o.pref || (o.start ? Math.round(o.start * 0.84) : 0) });
    const t = o.t == null ? s.at(0.05) : o.t;
    CK.wipe(s.tl, units.map((u) => u.parentNode), t, { dir: "right", dur: o.dur || 0.8, stagger: o.stagger == null ? 0.24 : o.stagger, ease: "power2.inOut" });
    return units;
  };
  MT.show = function (s, el, t, o) {            /* chữ nhỏ: hiện tại chỗ */
    o = o || {}; if (!el || el.classList.contains("ck-empty") || el.style.display === "none") return;
    s.tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: o.dur || 0.6, ease: "power1.out" }, t);
  };
  /* hộp bao các chữ nhấn của el (toạ độ trong stop) → [{x0, x1, y, h}] theo hàng */
  MT.emRows = function (el, stop) {
    const rows = [];
    Array.from(el.querySelectorAll(".ck-em")).forEach((em) => {
      const [x, y] = MT.off(em, stop), w = em.offsetWidth, h = em.offsetHeight; if (!w) return;
      const last = rows[rows.length - 1];
      if (last && Math.abs(last.y - y) < h * 0.4) last.x1 = Math.max(last.x1, x + w); else rows.push({ x0: x, x1: x + w, y, h });
    });
    return rows;
  };

  /* ---------- dựng cảnh: chờ phông rồi dựng lại một lần ---------- */
  const FONTS = ['360 100px "MT Serif"', '300 40px "MT Text"', '400 40px "MT Text"'], PROBE = "ẪỘỮ ếệ 0123";
  MT.build = function (s, fn) {
    const doc = s.root.ownerDocument, fs = doc.fonts;
    try { FONTS.forEach((f) => fs.load(f, PROBE)); } catch (e) { /* bỏ qua */ }
    const run = () => { const before = new Set(s.tl.getChildren(false, true, true)); fn(s); return s.tl.getChildren(false, true, true).filter((x) => !before.has(x)); };
    let mine = run(), ok = true;
    try { ok = FONTS.every((f) => fs.check(f, PROBE)); } catch (e) { ok = true; }
    if (ok || !fs) return;
    fs.ready.then(function () {
      if (!s.root.getClientRects().length) return;
      mine.forEach((tw) => tw.kill());
      s.root.querySelectorAll("[data-mt-gen]").forEach((n) => n.parentNode && n.parentNode.removeChild(n));
      const keep = CK._cur, fx = CK._fxNow; s._texts = []; CK._cur = s._texts; CK._fxNow = s.v.fxText ? String(s.v.fxText) : "";
      try { mine = run(); } finally { CK._cur = keep; CK._fxNow = fx; }
      if (s.v.fxText) CK.applyTextFx(s, String(s.v.fxText));
      s.tl.seek(s.tl.time(), false);
    });
  };
  /* khung chung của một cảnh: vân giấy, máy quay trôi rất chậm, lớp nét, bút */
  MT.base = function (s, o) {
    o = o || {}; const st = s.$(".ck-stage"), cam = s.$(".mt-cam") || st;
    if (o.grain !== false) { const gr = CK.el(st, "", "mt-grain"); gr.setAttribute("data-mt-gen", ""); st.insertBefore(gr, st.firstChild); }
    const svg = MT.layer(s, cam, { z: o.z == null ? 5 : o.z });
    const pen = o.pen === false ? null : MT.pen(s, svg);
    if (cam !== st) s.tl.fromTo(cam, { scale: 1 }, { scale: o.drift || 1.025, duration: s.D, ease: "sine.inOut" }, 0);
    return { st, cam, svg, pen };
  };
  /* mốc thời gian của nét theo độ dài cảnh: nét chính vẽ trong khoảng [a, b] giây của phần nội dung, đuôi ra mép phải ở cuối */
  MT.tail = function (s, after) { const t = Math.max(after + 0.15, s.D - 1.05); return [t, Math.min(0.85, Math.max(0.35, s.D - 0.1 - t))]; };
  MT.span = function (s, k) { return Math.max(0.6, Math.min(k || 2.4, s.d * 0.62)); };

  /* ---------- chuyển cảnh riêng ---------- */
  /* theo nét: cả tờ giấy mới trượt vào từ phải như máy quay lia theo nét bút sang chỗ kế tiếp (nét nối nhau ở mặt đất) */
  if (G.CK) {
    CK.enters["theo-net"] = function (s, st) { s.tl.fromTo(st, { xPercent: 100 }, { xPercent: 0, duration: s.pre, ease: "power2.inOut" }, 0); };
    /* lùi ra: cảnh mới hiện ra từ cận cảnh đầu nét ở mặt đất, máy quay lùi về toàn cảnh */
    CK.enters["lui-ra"] = function (s, st) {
      s.tl.fromTo(st, { scale: 1.22, opacity: 0, transformOrigin: "8% 83%" }, { scale: 1, opacity: 1, duration: s.pre, ease: "power2.out" }, 0);
    };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = MT;
})();
