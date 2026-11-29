/* Phong cách «Bảng trắng» – dụng cụ riêng (window.BT) + chuyển cảnh riêng. Nguồn: tự viết (ý tưởng nét rung, bút đi theo nét, chữ hiện theo
   đầu bút học từ phim mẫu của chính mình du-an/opus-whiteboard và style-lab/ban-tay-ve.html – viết lại hoàn toàn cho khung dọc, không chép mã).
   Tất định: mọi thứ là hàm của thời gian timeline (s.tl) – chỉ fromTo / set, hình «rung tay» từ CK.rng(hạt giống), không hẹn giờ, không callback.

   BT.setup(s)                        mặt bảng + vệt bóng trôi chậm; trả về { under, over, pen }: hai lớp SVG phủ khung (dưới / trên chữ) và cây bút
   BT.p(svg, d, ink, w)               một nét bút (ink = "k" đen · "b" xanh · "o" cam · "fill-o" / "fill-b" mảng tô)
   BT.R.*                             hình vẽ tay → chuỗi d: line, ring, box, arrow (→ [thân, đầu]), under, wave, zig (tô kín), curve, drop
   BT.icon(svg, tên, cx, cy, cỡ, hạt)  hình vẽ to (bong-den, kinh-lup, giot-nuoc, la, trai-dat, co-dich, dong-ho) → mảng path
   BT.box(s, el) / BT.lines(s, el) / BT.em(s, el)   hộp (px trên khung, không tính transform) của phần tử / từng dòng / từ *nhấn*
   pen.stroke(paths, t, giây)         bút vẽ lần lượt các nét trong khoảng [t, t + giây]; bàn tay đi theo đầu nét
   pen.write(el, t, giây)             chữ (CK.text theo dòng) hiện từ trái sang theo đầu bút, từng dòng
   pen.done({rest})                   dựng đường đi của bàn tay (gọi SAU mọi stroke / write); rest = chỗ tay nghỉ cuối cảnh (mặc định ra khỏi khung)
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre]):
     bt-truot   cả tấm bảng trượt sang chỗ trống bên phải – như máy quay lia sang vùng bảng mới     (pre 0,7)
     bt-lui     máy quay lùi ra từ một chi tiết trên bảng                                           (pre 0,6)   */
(function () {
  const CK = window.CK; if (!CK) return;
  const NS = "http://www.w3.org/2000/svg";
  const BT = {}; window.BT = BT;
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const f1 = (x) => Math.round(x * 10) / 10;
  BT.FONTS = ['400 120px "BT Hand"', '500 34px "BT Text"', '800 50px "BT Text"'];
  try { BT.FONTS.forEach((f) => document.fonts.load(f, "ẪỘỮ ế 0123")); } catch (e) { /* bỏ qua */ }

  /* ---------- hình học vẽ tay ---------- */
  BT.curve = function (pts, closed) {
    const n = pts.length; if (n < 2) return "";
    let d = "M" + f1(pts[0][0]) + " " + f1(pts[0][1]);
    if (n === 2) return d + " L" + f1(pts[1][0]) + " " + f1(pts[1][1]);
    for (let i = 0; i < n - 1; i++) {
      const p0 = pts[i - 1] || (closed ? pts[n - 2] : pts[i]), p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || (closed ? pts[1] : p2);
      d += " C" + f1(p1[0] + (p2[0] - p0[0]) / 6) + " " + f1(p1[1] + (p2[1] - p0[1]) / 6) + " " + f1(p2[0] - (p3[0] - p1[0]) / 6) + " " + f1(p2[1] - (p3[1] - p1[1]) / 6) + " " + f1(p2[0]) + " " + f1(p2[1]);
    }
    return d;
  };
  const jit = (r, a) => (r() - 0.5) * 2 * a;
  /* rung tay: lệch vuông góc nhẹ cho các điểm giữa */
  const shake = function (pts, r, amt) {
    return pts.map((p, i) => { if (i === 0 || i === pts.length - 1) return p;
      const a = pts[i - 1], b = pts[i + 1], tx = b[0] - a[0], ty = b[1] - a[1], l = Math.hypot(tx, ty) || 1, o = jit(r, amt);
      return [p[0] - ty / l * o, p[1] + tx / l * o]; });
  };
  const R = {};
  R.line = function (x0, y0, x1, y1, r, o) {
    o = o || {}; const d = Math.hypot(x1 - x0, y1 - y0) || 1, nx = -(y1 - y0) / d, ny = (x1 - x0) / d, bow = jit(r, (o.bow == null ? 0.025 : o.bow) * d);
    const n = Math.max(2, Math.round(d / 120)), pts = [];
    for (let i = 0; i <= n; i++) { const u = i / n, b = Math.sin(Math.PI * u) * bow; pts.push([x0 + (x1 - x0) * u + nx * b, y0 + (y1 - y0) * u + ny * b]); }
    return BT.curve(shake(pts, r, o.shake == null ? 2.2 : o.shake));
  };
  /* vòng khoanh: hơi xoáy, đè lên đầu nét một đoạn (lap) */
  R.ring = function (cx, cy, rx, ry, r, o) {
    o = o || {}; const lap = o.lap == null ? 0.32 : o.lap, a0 = o.a0 == null ? -2.5 : o.a0, dir = o.dir || 1, n = 30, pts = [];
    for (let i = 0; i <= n; i++) {
      const u = i / n, a = a0 + dir * (Math.PI * 2 + lap) * u, k = 1 + 0.07 * (u - 0.5) + jit(r, 0.018);
      pts.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]);
    }
    return BT.curve(pts);
  };
  /* hộp vẽ tay: bốn cạnh hơi cong, góc chờm qua nhau */
  R.box = function (x, y, w, h, r, o) {
    o = o || {}; const e = o.over == null ? 14 : o.over;
    const P = [[x - e * 0.6, y + jit(r, 4)], [x + w + e * 0.4, y + jit(r, 4)], [x + w + jit(r, 4), y + h + e * 0.5], [x - e * 0.3, y + h + jit(r, 4)], [x + jit(r, 3), y - e]];
    let d = "M" + f1(P[0][0]) + " " + f1(P[0][1]);
    for (let i = 1; i < P.length; i++) { const a = P[i - 1], b = P[i], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, bw = jit(r, L * 0.012);
      d += " Q" + f1((a[0] + b[0]) / 2 - (b[1] - a[1]) / L * bw) + " " + f1((a[1] + b[1]) / 2 + (b[0] - a[0]) / L * bw) + " " + f1(b[0]) + " " + f1(b[1]); }
    return d;
  };
  /* mũi tên: thân cong qua các điểm + đầu hai nét */
  R.arrow = function (pts, r, o) {
    o = o || {}; const shaft = shake(pts, r, o.shake == null ? 3 : o.shake), n = shaft.length;
    const a = shaft[n - 2], b = shaft[n - 1], ang = Math.atan2(b[1] - a[1], b[0] - a[0]), hl = o.head || 36;
    const h1 = [b[0] + Math.cos(ang + 2.6) * hl, b[1] + Math.sin(ang + 2.6) * hl], h2 = [b[0] + Math.cos(ang - 2.6) * hl, b[1] + Math.sin(ang - 2.6) * hl];
    return [BT.curve(shaft), "M" + f1(h1[0]) + " " + f1(h1[1]) + " L" + f1(b[0]) + " " + f1(b[1]) + " L" + f1(h2[0]) + " " + f1(h2[1])];
  };
  R.under = function (x0, x1, y, r) { return R.line(x0 - 8, y + jit(r, 3), x1 + 14, y - 6 + jit(r, 3), r, { bow: 0.012, shake: 1.6 }); };
  R.wave = function (x0, x1, y, amp, lam, r) {
    const pts = []; for (let x = x0; x <= x1 + 0.1; x += lam / 4) pts.push([x, y + Math.sin((x - x0) / lam * Math.PI * 2) * amp * (1 + jit(r, 0.12))]);
    return BT.curve(pts);
  };
  /* tô kín một vùng bằng nét zích zắc (bút to) */
  R.zig = function (x, y, w, h, r, o) {
    o = o || {}; const step = o.step || 34, pts = []; let flip = 0;
    for (let yy = y; yy <= y + h + 0.1; yy += step) { const a = [x + jit(r, 10), yy + jit(r, 4)], b = [x + w + jit(r, 10), yy + step * 0.5 + jit(r, 4)];
      pts.push(flip ? b : a, flip ? a : b); flip ^= 1; }
    return "M" + pts.map((p) => f1(p[0]) + " " + f1(p[1])).join(" L");
  };
  /* giọt nước (mũi nhọn ở trên) */
  R.drop = function (cx, cy, s, r) {
    const P = [[0, -1], [0.42, -0.35], [0.62, 0.18], [0.45, 0.62], [0, 0.82], [-0.45, 0.62], [-0.62, 0.18], [-0.42, -0.35], [0.02, -1.02]];
    return BT.curve(shake(P.map((p) => [cx + p[0] * s, cy + p[1] * s]), r, s * 0.012));
  };
  BT.R = R;

  /* ---------- lớp SVG + nét ---------- */
  BT.svg = function (host, z) {
    const sv = CK.svg(host, "svg", { class: "bt-svg", viewBox: "0 0 1080 1920", width: "1080", height: "1920" });
    sv.setAttribute("data-layout-ignore", ""); if (z != null) sv.style.zIndex = z; return sv;
  };
  BT.p = function (svg, d, ink, w) {
    const p = CK.svg(svg, "path", { d: d || "M0 0", class: "bt-" + (ink || "k"), "stroke-width": w || 10 });
    p.setAttribute("pathLength", "1"); p.setAttribute("stroke-dasharray", "1 2"); p.setAttribute("stroke-dashoffset", "1");
    return p;
  };

  /* ---------- hình vẽ to (toạ độ chuẩn −100…100) ---------- */
  const ICONS = {
    "bong-den": (r) => [["k", R.ring(0, -22, 62, 64, r, { a0: 2.2, lap: -0.95 })], ["k", R.line(-34, 30, -28, 58, r) + " " + R.line(34, 30, 28, 58, r)],
      ["k", R.line(-30, 66, 30, 66, r) + " " + R.line(-26, 80, 26, 80, r) + " " + R.line(-14, 94, 14, 94, r)],
      ["o", BT.curve([[-20, 30], [-14, -18], [-6, 4], [2, -20], [10, 4], [18, -18], [22, 30]])],
      ["o", R.line(-96, -40, -78, -36, r) + " " + R.line(-74, -100, -60, -84, r) + " " + R.line(0, -128, 0, -108, r) + " " + R.line(74, -100, 60, -84, r) + " " + R.line(96, -40, 78, -36, r)]],
    "kinh-lup": (r) => [["k", R.ring(-18, -18, 66, 66, r)], ["k", R.line(30, 30, 92, 92, r, { shake: 1 })], ["k", R.line(40, 26, 96, 82, r, { shake: 1 })],
      ["b", BT.curve([[-58, -24], [-50, -50], [-26, -64]])], ["o", R.line(-40, 6, 4, 6, r) + " " + R.line(-18, -16, -18, 28, r)]],
    "giot-nuoc": (r) => [["b", R.drop(0, -14, 92, r)], ["b", BT.curve([[-34, 10], [-38, 34], [-20, 52]])], ["b", R.wave(-96, 96, 96, 7, 48, r)],
      ["o", R.line(-80, -70, -64, -60, r) + " " + R.line(80, -70, 64, -60, r) + " " + R.line(0, -132, 0, -116, r)]],
    "la": (r) => [["k", BT.curve([[-70, 80], [-80, 10], [-40, -60], [40, -96], [70, -90], [76, -40], [40, 40], [-20, 76], [-70, 80]])],
      ["k", BT.curve([[-96, 100], [-40, 30], [10, -30], [56, -74]])], ["b", R.line(-40, 30, -50, -20, r) + " " + R.line(-10, -4, -10, -50, r) + " " + R.line(20, -40, 22, -70, r)],
      ["o", R.line(-40, 30, 4, 34, r) + " " + R.line(-10, -4, 30, -6, r)]],
    "trai-dat": (r) => [["k", R.ring(0, 0, 78, 78, r)], ["b", BT.curve([[-50, -48], [-20, -40], [-30, -10], [-6, 10], [-26, 40]]) + " " + BT.curve([[20, -60], [40, -30], [30, 0], [52, 30], [36, 56]])],
      ["o", R.ring(0, 6, 112, 30, r, { a0: 0.3, lap: -0.6 })]],
    "co-dich": (r) => [["k", R.line(-50, 96, -50, -96, r, { shake: 1 })], ["o", BT.curve([[-48, -92], [-8, -104], [26, -82], [70, -94], [64, -40], [24, -30], [-12, -50], [-48, -40]])],
      ["k", R.line(-100, 98, 100, 96, r)], ["b", R.line(-4, 60, 40, 60, r) + " " + R.line(16, 76, 76, 76, r)]],
    "dong-ho": (r) => [["k", R.ring(0, 0, 86, 86, r)], ["k", R.line(0, 0, 0, -56, r) + " " + R.line(0, 0, 40, 18, r)],
      ["b", R.line(0, -78, 0, -66, r) + " " + R.line(78, 0, 66, 0, r) + " " + R.line(0, 78, 0, 66, r) + " " + R.line(-78, 0, -66, 0, r)], ["o", R.ring(0, 0, 8, 8, r, { lap: 0.2 })]],
  };
  BT.icon = function (svg, name, cx, cy, size, seed) {
    const fn = ICONS[name] || ICONS["bong-den"], r = CK.rng(seed || 7), k = size / 200, out = [];
    fn(r).forEach(function (it) {
      const d = it[1].replace(/(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)/g, (m, x, y) => f1(cx + Number(x) * k) + " " + f1(cy + Number(y) * k));
      out.push(BT.p(svg, d, it[0], clamp(size / 50, 8, 16)));
    });
    return out;
  };
  BT.ICONS = Object.keys(ICONS);

  /* ---------- hộp của chữ (px trên khung; theo offset – không bị transform của chuyển cảnh làm lệch) ---------- */
  const stageOf = (el) => el.closest(".ck-stage");
  BT.box = function (s, el) {
    const st = stageOf(el); let x = 0, y = 0, n = el;
    while (n && n !== st) { x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; }
    return { x: x, y: y, w: el.offsetWidth, h: el.offsetHeight };
  };
  BT.lines = function (s, el) {
    const us = Array.from(el.querySelectorAll(".ck-m-line > .ck-u"));
    if (us.length) return us.map((u) => BT.box(s, u));
    const b = BT.box(s, el), n = String(el.getAttribute("data-ck-text") || "x").split("|").length, out = [];
    for (let i = 0; i < n; i++) out.push({ x: b.x, y: b.y + b.h * i / n, w: b.w, h: b.h / n });
    return out;
  };
  /* hộp của từ *nhấn* đầu tiên (gộp các đơn vị nhấn liền nhau trên cùng dòng); không có thì dòng cuối */
  BT.em = function (s, el) {
    const ems = Array.from(el.querySelectorAll(".ck-em"));
    if (!ems.length) { const L = BT.lines(s, el); return L[L.length - 1]; }
    const b0 = BT.box(s, ems[0]); let x0 = b0.x, x1 = b0.x + b0.w, y0 = b0.y, y1 = b0.y + b0.h;
    ems.slice(1).forEach((e) => { const b = BT.box(s, e); if (Math.abs(b.y - b0.y) < b0.h * 0.5) { x0 = Math.min(x0, b.x); x1 = Math.max(x1, b.x + b.w); y1 = Math.max(y1, b.y + b.h); } });
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  };
  BT.tok = (s, name) => (s.root.ownerDocument.defaultView || window).getComputedStyle(s.root).getPropertyValue(name).trim();

  /* ---------- bàn tay cầm bút (đầu bút ở 0,0; bút nằm theo trục x rồi xoay xuống phải) ---------- */
  const HAND = '<svg class="bt-handsvg" width="10" height="10" viewBox="0 0 10 10"><g transform="rotate(36) scale(0.86)">' +
    '<path class="h-sleeve" d="M318 -70 L760 -150 L820 150 L352 118 Z"/><path class="h-sleeve2" d="M318 -70 L372 -78 L404 116 L352 118 Z"/>' +
    '<path class="h-skin" d="M128 6 C140 70 200 112 268 112 C320 112 350 80 352 30 C356 -20 336 -62 298 -74 C250 -86 190 -70 150 -44 C132 -30 124 -12 128 6 Z"/>' +
    '<path class="h-ink" d="M0 0 L24 -10 L24 10 Z"/><rect class="h-grey" x="24" y="-15" width="26" height="30" rx="3"/>' +
    '<rect class="h-body" x="48" y="-24" width="300" height="48" rx="9"/><rect class="h-ink" x="168" y="-24" width="96" height="48"/>' +
    '<rect class="h-ink" x="338" y="-27" width="64" height="54" rx="12"/>' +
    '<path class="h-skin" d="M150 -22 C128 -50 150 -82 196 -74 C236 -66 262 -50 258 -30 C254 -14 206 -12 150 -22 Z"/>' +
    '<path class="h-skin" d="M124 18 C108 30 112 56 136 60 C160 64 176 50 176 36 C176 22 150 10 124 18 Z"/>' +
    '<path class="h-skin" d="M170 30 C156 46 166 76 194 78 C222 80 236 62 232 46 C228 30 196 20 170 30 Z"/>' +
    '<path class="h-skin" d="M226 40 C214 58 228 88 256 88 C284 88 294 68 288 52 C282 36 250 30 226 40 Z"/>' +
    '<path class="h-skin2" d="M290 -60 C320 -40 334 0 330 40 C350 20 352 -30 330 -56 Z"/>' +
    '<path class="h-line" d="M206 -40 C222 -40 236 -36 244 -30"/></g></svg>';

  BT.pen = function (s, stage) {
    const wrap = CK.el(stage, "", "bt-handwrap"); wrap.innerHTML = HAND;
    const svgEl = wrap.firstChild, inks = Array.from(wrap.querySelectorAll(".h-ink"));
    const P = { ev: [], park: { x: 1300, y: 2300 } };
    const setInk = (t, ink) => { inks.forEach((e) => s.tl.set(e, { attr: { style: "fill: var(--bt-" + ink + ")" } }, t)); };
    /* các nét: bút vẽ lần lượt, thời gian chia theo độ dài */
    P.stroke = function (paths, t, dur, o) {
      o = o || {}; paths = (Array.isArray(paths) ? paths : [paths]).filter(Boolean); if (!paths.length) return t + dur;
      const lens = paths.map((p) => { try { return Math.max(20, p.getTotalLength()); } catch (e) { return 100; } });
      const gap = Math.min(0.06, dur * 0.06), tot = lens.reduce((a, b) => a + b + 60, 0), avail = Math.max(0.05, dur - gap * (paths.length - 1));
      let tt = t; const ease = o.ease || "power1.inOut", E = gsap.parseEase(ease);
      paths.forEach(function (p, i) {
        const di = avail * (lens[i] + 60) / tot;
        s.tl.fromTo(p, { attr: { "stroke-dashoffset": 1 } }, { attr: { "stroke-dashoffset": 0 }, duration: di, ease: ease }, tt);
        const K = clamp(Math.round(lens[i] / 45), 3, 140), A = [];
        const calc = function () { let L = 0; try { L = p.getTotalLength(); } catch (e) { /* */ } if (!(L > 0)) return;
          for (let k = 0; k <= K; k++) { let q = { x: 0, y: 0 }; try { q = p.getPointAtLength(E(k / K) * L); } catch (e) { /* */ } A[k] = { x: q.x, y: q.y }; } };
        const pts = () => A;
        P.ev.push({ t0: tt, t1: tt + di, K: K, calc: calc, pt: (k) => pts()[k] || pts()[pts().length - 1] || P.park, ink: (p.getAttribute("class") || "bt-k").replace("bt-", "").replace("fill-", "") });
        tt += di + gap;
      });
      return tt - gap;
    };
    /* chữ viết: từng dòng lộ từ trái sang, đầu bút chạy theo (đi zích zắc như đang viết) */
    P.write = function (el, t, dur, o) {
      o = o || {}; if (!el || !el.textContent.trim()) return t;
      const masks = Array.from(el.querySelectorAll(".ck-m-line")), raw = String(el.getAttribute("data-ck-text") || el.textContent).split("|");
      const n = masks.length || 1, lens = (masks.length ? masks.map((m) => m.textContent.length) : [el.textContent.length]).map((x) => Math.max(3, x));
      const gap = Math.min(0.08, dur * 0.08), tot = lens.reduce((a, b) => a + b, 0), avail = Math.max(0.05, dur - gap * (n - 1));
      let tt = t; const ink = o.ink || "k";
      for (let i = 0; i < n; i++) {
        const di = avail * lens[i] / tot, tgt = masks[i] ? (masks[i].querySelector(".ck-u") || masks[i]) : el;
        s.tl.fromTo(tgt, { clipPath: "inset(-45% 104% -35% -6%)" }, { clipPath: "inset(-45% -6% -35% -6%)", duration: di, ease: "none" }, tt);
        const K = clamp(Math.round(lens[i] * 0.9), 4, 30), li = i, A = [];
        const calc = function () { const L = BT.lines(s, el), b = L[Math.min(li, L.length - 1)]; if (!b || (!b.w && !b.h)) return;
          for (let k = 0; k <= K; k++) A[k] = { x: b.x + b.w * k / K, y: b.y + b.h * (0.6 + (k % 2 ? 0.1 : -0.1)) }; };
        const pts = () => A;
        P.ev.push({ t0: tt, t1: tt + di, K: K, calc: calc, pt: (k) => pts()[k] || pts()[pts().length - 1] || P.park, ink: ink });
        tt += di + gap;
      }
      return tt - gap;
    };
    /* dựng đường đi của bàn tay */
    P.recalc = function () { P.ev.forEach((e) => e.calc()); };
    P.done = function (o) {
      o = o || {}; P.recalc(); const tl = s.tl, ev = P.ev.slice().sort((a, b) => a.t0 - b.t0), park = P.park, rest = o.rest || park;
      tl.set(wrap, { x: park.x, y: park.y }, 0);
      if (!ev.length) return;
      setInk(0, ev[0].ink);
      const mv = (fromF, toF, t, d, ease) => tl.fromTo(wrap, { x: () => fromF().x, y: () => fromF().y }, { x: () => toF().x, y: () => toF().y, duration: Math.max(0.02, d), ease: ease || "none", immediateRender: false }, t);
      const e0 = ev[0], d0 = Math.min(0.45, Math.max(0.02, e0.t0));
      mv(() => park, () => e0.pt(0), e0.t0 - d0, d0, "power2.out");
      ev.forEach(function (e, i) {
        if (i) { const a = ev[i - 1], gap = e.t0 - a.t1; if (gap > 0.01) mv(() => a.pt(a.K), () => e.pt(0), a.t1, gap, "power1.inOut"); if (e.ink !== a.ink) setInk(Math.max(a.t1, e.t0 - 0.12), e.ink); }
        const step = (e.t1 - e.t0) / e.K;
        for (let k = 0; k < e.K; k++) { const kk = k; mv(() => e.pt(kk), () => e.pt(kk + 1), e.t0 + k * step, step); }
      });
      const L = ev[ev.length - 1];
      mv(() => L.pt(L.K), () => rest, L.t1, o.restDur || 0.55, "power2.inOut");
      if (o.rest) tl.fromTo(svgEl, { y: 0 }, { y: 10, duration: Math.max(0.5, s.D - L.t1 - 0.5), ease: "sine.inOut" }, L.t1 + 0.55);
    };
    return P;
  };

  /* ---------- mặt bảng ---------- */
  BT.setup = function (s, o) {
    o = o || {}; const st = s.$(".ck-stage"); st.classList.add("bt-board");
    const gl = CK.el(st, "", "bt-glare"); CK.el(gl, "", "bt-glare-in");
    s.tl.fromTo(gl, { x: -120 }, { x: 260, duration: s.D, ease: "none" }, 0);
    const under = BT.svg(st, 2), over = BT.svg(st, 20);
    const pen = BT.pen(s, st); s._btPen = pen;
    return { st: st, under: under, over: over, pen: pen };
  };
  /* bố cục chạy lại khi phông nạp xong (fn chỉ đổi style / thuộc tính d) */
  BT.ready = function (s, fn) { CK.ready(s, function () { fn(); if (s._btPen) s._btPen.recalc(); }, { fonts: BT.FONTS }); };
  /* chữ dựng theo dòng + vừa hộp; trả về hàm vừa-lại (không tách lại) cho BT.ready */
  BT.fitText = function (el, text, box) {
    CK.text(el, text, "line"); if (!text) { el.classList.add("ck-empty"); return () => {}; }
    CK.fitBox(el, box);
    return () => CK.fitBox(el, Object.assign({}, box, { wrap: false }));
  };

  /* ---------- chuyển cảnh ---------- */
  CK.enters["bt-truot"] = function (s, st) {
    s.tl.fromTo(st, { xPercent: 100 }, { xPercent: 0, duration: s.pre, ease: "power3.inOut" }, 0);
  };
  CK.enters["bt-lui"] = function (s, st) {
    s.tl.fromTo(st, { scale: 2.1, transformOrigin: "50% 40%" }, { scale: 1, duration: s.pre, ease: "expo.out" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: Math.min(0.16, s.pre * 0.3), ease: "none" }, 0);
  };
})();
