/* Phong cách «Bút sáp» – động cơ nét sáp (nguồn: tự viết cho Cutkit, không chép mã nào).
   Mỗi «trang sáp» (BS.pad) là MỘT canvas: nét viền sáp (nhiều sợi sáp mảnh chồng nhau, áp lực đổi dọc nét), mảng tô (nét qua lại
   tràn khỏi viền), chấm tô. Sau mỗi lần vẽ, hạt giấy được khoét khỏi lớp sáp (mẫu lặp neo theo trang) nên sáp lộ giấy như thật.
   Một tween «lái» duy nhất cho mỗi trang tính tiến độ mọi nét từ thời gian cảnh và bước rung (12 hình/giây, 3 tư thế lặp) –
   chỉ vẽ lại khi có gì đổi. Mọi màu đọc từ token CSS (--ck-*, --bs-*) để biến thể chỉ đổi token. Tất định: CK.rng, không hẹn giờ. */
(function () {
  const BS = (window.BS = window.BS || {});
  const clamp = (x, a, b) => Math.max(a == null ? 0 : a, Math.min(b == null ? 1 : b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  BS.clamp = clamp; BS.lerp = lerp;

  /* ---------- màu từ token ---------- */
  const scratch = {};
  BS.tok = function (s, name) { return getComputedStyle(s.root).getPropertyValue(name).trim(); };
  BS.num = function (s, name, dflt) { const v = parseFloat(BS.tok(s, name)); return isNaN(v) ? dflt : v; };
  BS.rgb = function (s, c) {
    if (Array.isArray(c)) return c;
    let v = String(c || "");
    if (v.indexOf("--") === 0) v = BS.tok(s, v);
    if (!scratch.c) scratch.c = s.root.ownerDocument.createElement("canvas").getContext("2d");
    const g = scratch.c; g.fillStyle = "black"; g.fillStyle = v || "black"; const h = g.fillStyle;
    if (h[0] === "#") return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
    const m = h.match(/[\d.]+/g) || [0, 0, 0]; return [+m[0], +m[1], +m[2]];
  };
  BS.rgba = (c, a) => "rgba(" + Math.round(c[0]) + "," + Math.round(c[1]) + "," + Math.round(c[2]) + "," + clamp(a).toFixed(3) + ")";
  BS.mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
  /* bộ màu sáp theo tên ngắn: "c1".."c9", "line", "white", "accent" hoặc một token đầy đủ */
  BS.col = function (s, k) {
    if (Array.isArray(k)) return k;
    if (/^c\d$/.test(k)) return BS.rgb(s, "--bs-" + k);
    if (k === "line") return BS.rgb(s, "--bs-line");
    if (k === "white") return BS.rgb(s, "--bs-white");
    if (k === "accent") return BS.rgb(s, "--ck-accent");
    return BS.rgb(s, k);
  };

  /* ---------- nhiễu có hạt giống ---------- */
  const hsh = (a, b) => { let h = (a * 374761393 + b * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16; return (h >>> 0) / 4294967296; };
  BS.h = hsh;
  BS.noise = function (seed) {
    const T = []; for (let i = 0; i < 256; i++) T.push(hsh(seed * 7919 + 13, i));
    return (x) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return lerp(T[i & 255], T[(i + 1) & 255], u); };
  };

  /* hạt giấy: ô lặp 256 px, đục (alpha) ở chỗ giấy lõm – dùng để khoét lớp sáp. Một lần cho mỗi tài liệu. */
  const toothTile = function (doc) {
    if (doc.__bsTooth) return doc.__bsTooth;
    const N = 256, cv = doc.createElement("canvas"); cv.width = cv.height = N; const g = cv.getContext("2d"), im = g.createImageData(N, N);
    const oct = [[64, 0.5, 3], [32, 0.3, 5], [16, 0.2, 9]];
    const grid = oct.map(([n, , sd]) => { const a = []; for (let i = 0; i < n * n; i++) a.push(hsh(sd, i)); return a; });
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      let v = 0;
      oct.forEach(([n, wt], k) => { const fx = (x / N) * n, fy = (y / N) * n, ix = Math.floor(fx), iy = Math.floor(fy), u = fx - ix, w = fy - iy;
        const G = grid[k], at = (i, j) => G[((j % n) * n + (i % n))];
        const uu = u * u * (3 - 2 * u), ww = w * w * (3 - 2 * w);
        v += wt * lerp(lerp(at(ix, iy), at(ix + 1, iy), uu), lerp(at(ix, iy + 1), at(ix + 1, iy + 1), uu), ww); });
      v += (hsh(x + 1, y + 7) - 0.5) * 0.18;
      const a = clamp((0.47 - v) / 0.12);                     /* chỗ lõm → khoét sáp */
      const o = (y * N + x) * 4; im.data[o] = im.data[o + 1] = im.data[o + 2] = 0; im.data[o + 3] = Math.round(a * 255);
    }
    g.putImageData(im, 0, 0); doc.__bsTooth = cv; return cv;
  };

  /* ---------- hình vẽ tay (toạ độ khung) ---------- */
  /* lấy mẫu lại một đường gấp khúc theo bước (px) → [[x, y, s]] (s = quãng đường) */
  const resample = function (pts, step) {
    const out = [[pts[0][0], pts[0][1], 0]]; let s = 0, carry = 0;
    for (let i = 1; i < pts.length; i++) {
      const ax = pts[i - 1][0], ay = pts[i - 1][1], bx = pts[i][0], by = pts[i][1], L = Math.hypot(bx - ax, by - ay); if (L < 1e-6) continue;
      let d = step - carry;
      while (d <= L) { out.push([ax + (bx - ax) * d / L, ay + (by - ay) * d / L, s + d]); d += step; }
      carry = L - (d - step); s += L;
    }
    const last = pts[pts.length - 1], lp = out[out.length - 1];
    if (Math.hypot(last[0] - lp[0], last[1] - lp[1]) > 0.5) out.push([last[0], last[1], s]);
    return out;
  };
  BS.resample = resample;
  /* đường cong mềm qua các điểm (Catmull-Rom) */
  BS.curve = function (P, n, closed) {
    n = n || 8; const m = P.length, out = [], N = closed ? m : m - 1;
    for (let i = 0; i < N; i++) {
      const p0 = P[closed ? (i - 1 + m) % m : Math.max(0, i - 1)], p1 = P[i], p2 = P[(i + 1) % m], p3 = P[closed ? (i + 2) % m : Math.min(m - 1, i + 2)];
      for (let k = 0; k < n; k++) { const t = k / n, t2 = t * t, t3 = t2 * t;
        out.push([0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                  0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)]); }
    }
    out.push(closed ? out[0] : P[m - 1]); return out;
  };
  /* vòng tròn / bầu dục vẽ tay: điểm cuối vượt qua điểm đầu một đoạn, hơi méo */
  BS.loop = function (cx, cy, rx, ry, seed, over, rot) {
    over = over == null ? 0.1 : over; const n = 64, a0 = hsh(seed, 1) * 6.283, out = [], N = BS.noise(seed), c = Math.cos(rot || 0), si = Math.sin(rot || 0);
    for (let i = 0; i <= n * (1 + over); i++) { const u = i / n, a = a0 + u * 6.283, k = 1 + 0.05 * (N(u * 5) - 0.5) * 2 + (u > 1 ? 0.035 * (u - 1) / over : 0);
      const x = Math.cos(a) * rx * k, y = Math.sin(a) * ry * k; out.push([cx + x * c - y * si, cy + x * si + y * c]); }
    return out;
  };
  /* bầu dục đóng (để tô) */
  BS.ell = function (cx, cy, rx, ry, rot, seed) {
    const n = 48, out = [], c = Math.cos(rot || 0), si = Math.sin(rot || 0), N = BS.noise(seed || 3);
    for (let i = 0; i < n; i++) { const a = (i / n) * 6.283, k = 1 + 0.03 * (N(i * 0.3) - 0.5) * 2, x = Math.cos(a) * rx * k, y = Math.sin(a) * ry * k;
      out.push([cx + x * c - y * si, cy + x * si + y * c]); }
    return out;
  };
  /* chữ nhật vẽ tay một nét: các góc hơi vượt, cạnh hơi cong */
  BS.box = function (x, y, w, h, seed, o) {
    o = o || {}; const r = CK.rng(seed), j = o.j == null ? Math.min(10, Math.min(w, h) * 0.02) : o.j, ov = o.over == null ? 14 : o.over;
    const c = [[x + (r() - 0.5) * j, y + (r() - 0.5) * j], [x + w + (r() - 0.5) * j, y + (r() - 0.5) * j], [x + w + (r() - 0.5) * j, y + h + (r() - 0.5) * j], [x + (r() - 0.5) * j, y + h + (r() - 0.5) * j]];
    const out = [];
    for (let i = 0; i < 4; i++) { const a = c[i], b = c[(i + 1) % 4], mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, L = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const nx = -(b[1] - a[1]) / L, ny = (b[0] - a[0]) / L, bow = (r() - 0.5) * Math.min(18, L * 0.025);
      out.push(a, [mx + nx * bow, my + ny * bow]); }
    const a = c[0], b = c[1], L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    out.push([a[0] + (b[0] - a[0]) * ov / L, a[1] + (b[1] - a[1]) * ov / L]);
    return out;
  };
  /* đa giác chữ nhật lượn sóng nhẹ (mặt nạ ảnh, mảnh giấy) */
  BS.wrect = function (x, y, w, h, seed, amp) {
    amp = amp == null ? 6 : amp; const N = BS.noise(seed), out = []; let d = 0;
    const side = (x0, y0, x1, y1, nx, ny) => { const L = Math.hypot(x1 - x0, y1 - y0), n = Math.max(2, Math.round(L / 16));
      for (let i = 0; i < n; i++) { const t = i / n, k = (N(d * 0.012) - 0.5) * 2 * amp; d += L / n; out.push([lerp(x0, x1, t) + nx * k, lerp(y0, y1, t) + ny * k]); } };
    side(x, y, x + w, y, 0, -1); side(x + w, y, x + w, y + h, 1, 0); side(x + w, y + h, x, y + h, 0, 1); side(x, y + h, x, y, -1, 0);
    return out;
  };
  BS.move = (P, dx, dy, k, rot) => { const c = Math.cos(rot || 0), si = Math.sin(rot || 0); k = k == null ? 1 : k;
    return P.map(([x, y]) => [dx + (x * c - y * si) * k, dy + (x * si + y * c) * k]); };
  BS.star = function (cx, cy, r, rot) { const out = []; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + (rot || 0) + (i * Math.PI) / 5, rr = i % 2 ? r * 0.45 : r; out.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); } return out; };
  BS.heart = function (cx, cy, r) { const out = []; for (let i = 0; i < 48; i++) { const t = (i / 48) * 6.283, x = 16 * Math.pow(Math.sin(t), 3), y = -(13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t));
    out.push([cx + (x * r) / 16, cy + (y * r) / 16]); } return out; };

  /* ---------- NÉT SÁP ---------- */
  /* it: {R (điểm đã lấy mẫu), L, w, col, press, seed, wob}. b = tư thế rung 0..2 (thêm lệch nhẹ), p = tiến độ */
  const drawLine = function (c, it, p, b, amp, rainbow) {
    const R = it.R, n = R.length; if (n < 2 || p <= 0) return;
    const lim = it.L * clamp(p), w = it.w, seed = it.seed, N1 = it.N1, N2 = it.N2, N3 = it.N3;
    const jx = (hsh(seed, 11 + b) - 0.5) * 2 * amp, jy = (hsh(seed, 23 + b) - 0.5) * 2 * amp, bo = b * 17.3;
    const P = [], Wd = [];
    const tl = Math.min(it.L * 0.18, w * 2.2);
    for (let i = 0; i < n; i++) {
      const s = R[i][2]; if (s > lim) break;
      const a = R[Math.max(0, i - 1)], e = R[Math.min(n - 1, i + 1)]; let tx = e[0] - a[0], ty = e[1] - a[1]; const tn = Math.hypot(tx, ty) || 1; tx /= tn; ty /= tn;
      const off = (N1(s / 80) - 0.5) * 2 * it.wob + (N2(s / 34 + bo) - 0.5) * 2 * amp * 0.7;
      P.push([R[i][0] - ty * off + jx, R[i][1] + tx * off + jy, -ty, tx]);
      const end = Math.min(s, Math.min(lim, it.L) - s), tp = it.taper ? 0.35 + 0.65 * clamp(end / (tl + 1e-3)) : 1;
      Wd.push(w * (0.78 + 0.44 * N3(s / 60)) * tp);
    }
    if (P.length < 2) return;
    const K = Math.max(3, Math.min(9, Math.round(w / 2.4))), col = it.col, pr = it.press;
    c.lineCap = "round"; c.lineJoin = "round";
    let grad = null;
    if (rainbow && it.rainbow !== false) { grad = c.createLinearGradient(0, 0, 1080, 1920);
      ["--bs-c1", "--bs-c2", "--bs-c3", "--bs-c4", "--bs-c5", "--bs-c7", "--bs-c8"].forEach((k, i) => grad.addColorStop(i / 6, BS.rgba(rainbow[i], 1))); }
    for (let j = 0; j < K; j++) {
      const f = K === 1 ? 0 : (j / (K - 1) - 0.5) * 0.9, NJ = it.NJ[j % it.NJ.length], lw = Math.max(1.2, (w / K) * 1.9);
      const CH = 5;
      for (let i0 = 0; i0 < P.length - 1; i0 += CH) {
        const i1 = Math.min(P.length - 1, i0 + CH), sm = R[i0][2];
        const a = pr * (0.3 + 0.55 * NJ(sm / 26 + j * 3.1)) * (Math.abs(f) > 0.35 ? 0.7 : 1);
        if (a < 0.06) continue;
        c.beginPath();
        for (let i = i0; i <= i1; i++) { const q = P[i], d = f * Wd[i]; const x = q[0] + q[2] * d, y = q[1] + q[3] * d; i === i0 ? c.moveTo(x, y) : c.lineTo(x, y); }
        c.strokeStyle = grad || BS.rgba(col, clamp(a)); if (grad) c.globalAlpha = clamp(a);
        c.lineWidth = lw; c.stroke(); c.globalAlpha = 1;
      }
    }
  };

  /* mảng tô: nét qua lại theo góc ang, khoảng hàng gap, tràn khỏi viền over; polys = một hay nhiều vòng (chẵn – lẻ: tô được vành) */
  const hatchPlan = function (polys, o, b) {
    const ang = (o.ang == null ? -0.5 : o.ang) + (hsh(o.seed, 40 + b) - 0.5) * 0.04, gap = o.gap, over = o.over, seed = o.seed;
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const rings = polys.map((P) => P.map(([x, y]) => [x * ca + y * sa, -x * sa + y * ca]));
    let y0 = 1e9, y1 = -1e9; rings.forEach((P) => P.forEach((q) => { y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]); }));
    const paths = []; let cur = null, prev = null, r = 0, y = y0 + gap * (0.3 + 0.4 * hsh(seed, 7 + b));
    while (y < y1) {
      const xs = [];
      rings.forEach((P) => { for (let i = 0; i < P.length; i++) { const a = P[i], e = P[(i + 1) % P.length];
        if ((a[1] <= y && e[1] > y) || (e[1] <= y && a[1] > y)) xs.push(a[0] + ((y - a[1]) / (e[1] - a[1])) * (e[0] - a[0])); } });
      xs.sort((p, q) => p - q);
      const spans = []; for (let i = 0; i + 1 < xs.length; i += 2) spans.push([xs[i], xs[i + 1]]);
      const yj = (hsh(seed * 3 + r, 50 + b) - 0.5) * gap * 0.4;
      if (spans.length === 1) {
        const sp = spans[0], oa = over * (0.2 + hsh(seed + r, 61 + b)), ob = over * (0.2 + hsh(seed + r, 71 + b));
        const A = [sp[0] - oa, y + yj], B = [sp[1] + ob, y + yj + (hsh(seed + r, 81) - 0.5) * gap * 0.5];
        if (cur && prev && sp[0] < prev[1] && sp[1] > prev[0]) cur.push(...(cur.length % 4 === 0 ? [A, B] : [B, A]));
        else { cur = [A, B]; paths.push(cur); }
        prev = sp;
      } else { cur = null; prev = null; spans.forEach((sp) => paths.push([[sp[0] - over * 0.4, y + yj], [sp[1] + over * 0.4, y + yj]])); }
      r++; y += gap * (0.82 + 0.36 * hsh(seed * 5 + r, 91));
    }
    const back = (q) => [q[0] * ca - q[1] * sa, q[0] * sa + q[1] * ca];
    let total = 0;
    const out = paths.map((pp) => { const Q = pp.map(back); let L = 0; for (let i = 1; i < Q.length; i++) L += Math.hypot(Q[i][0] - Q[i - 1][0], Q[i][1] - Q[i - 1][1]); total += L; return { Q, L }; });
    return { paths: out, total };
  };
  const drawFill = function (c, it, p, b) {
    if (p <= 0) return;
    const plan = it.plans[b] || (it.plans[b] = hatchPlan(it.polys, it, b));
    let budget = plan.total * clamp(p);
    c.lineCap = "round"; c.lineJoin = "round";
    for (let k = 0; k < plan.paths.length && budget > 0; k++) {
      const Q = plan.paths[k].Q;
      for (let i = 1; i < Q.length && budget > 0; i++) {
        const ax = Q[i - 1][0], ay = Q[i - 1][1]; let bx = Q[i][0], by = Q[i][1]; const L = Math.hypot(bx - ax, by - ay);
        if (L > budget) { bx = ax + (bx - ax) * budget / L; by = ay + (by - ay) * budget / L; }
        budget -= L;
        const pr = it.press * (0.7 + 0.45 * hsh(it.seed * 13 + k, i));
        c.beginPath(); c.moveTo(ax, ay); c.lineTo(bx, by);
        c.strokeStyle = BS.rgba(it.col, pr * 0.55); c.lineWidth = it.w; c.stroke();
        c.strokeStyle = BS.rgba(it.col, pr * 0.35); c.lineWidth = it.w * 0.45; c.stroke();
      }
    }
  };

  /* ---------- TRANG SÁP: một canvas, nhiều nét, một tween lái ----------
     BS.pad(s, host, x, y, w, h, {res, cls, z, first, boil, tooth})
       .line(pts, col, w, {press, wob, taper, seed}, t, dur, ease)   – t == null → có sẵn từ đầu
       .fill(polys, col, {gap, w, over, ang, press, seed}, t, dur)   – polys: một đa giác hoặc mảng đa giác
       .dot(cx, cy, r, col, o, t, dur)                                – chấm tô nhỏ (mắt, má hồng) */
  BS.pad = function (s, host, x, y, w, h, o) {
    o = o || {}; const doc = s.root.ownerDocument, res = o.res || 0.75;
    const cv = doc.createElement("canvas"); cv.setAttribute("data-layout-ignore", ""); cv.setAttribute("data-bs-gen", ""); cv.className = "bs-pad " + (o.cls || "");
    cv.width = Math.ceil(w * res); cv.height = Math.ceil(h * res);
    cv.style.cssText = "left:" + x + "px;top:" + y + "px;width:" + w + "px;height:" + h + "px;" + (o.z != null ? "z-index:" + o.z + ";" : "");
    if (o.first && host.firstChild) host.insertBefore(cv, host.firstChild); else if (o.before) host.insertBefore(cv, o.before); else host.appendChild(cv);
    const c = cv.getContext("2d"), items = [];
    const press = BS.num(s, "--bs-press", 1), toothA = o.tooth == null ? BS.num(s, "--bs-tooth", 0.5) : o.tooth;
    const amp = o.boil == null ? 1.3 : o.boil, rb = BS.num(s, "--bs-rainbow", 0) > 0 ? ["--bs-c1", "--bs-c2", "--bs-c3", "--bs-c4", "--bs-c5", "--bs-c7", "--bs-c8"].map((k) => BS.rgb(s, k)) : null;
    let pat = null, sig = "";
    const P = { el: cv, c, items, x, y, w, h, s,
      draw: function (b) {
        b = b || 0;
        c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, cv.width, cv.height); c.setTransform(res, 0, 0, res, -x * res, -y * res);
        items.forEach((it) => { if (it.p <= 0) return; if (it.k === "l") drawLine(c, it, it.p, b, amp, rb); else drawFill(c, it, it.p, b); });
        if (toothA > 0) { if (!pat) pat = c.createPattern(toothTile(doc), "repeat");
          c.globalCompositeOperation = "destination-out"; c.globalAlpha = toothA; c.fillStyle = pat; c.fillRect(x, y, w, h);
          c.globalCompositeOperation = "source-over"; c.globalAlpha = 1; }
      },
      add: function (it, t, dur, ease) {
        it.t0 = t; it.dur = Math.max(0.05, dur || 0.6); it.ease = gsap.parseEase(ease || "power1.inOut"); it.p = t == null ? 1 : 0; items.push(it); return it;
      },
      line: function (pts, col, wd, lo, t, dur, ease) {
        lo = lo || {}; const seed = lo.seed || items.length * 7 + 3, R = resample(pts, lo.step || 3.5);
        const it = { k: "l", R, L: R[R.length - 1][2], w: wd, col: BS.col(s, col), press: (lo.press == null ? 0.9 : lo.press) * press, seed, wob: lo.wob == null ? 1.6 : lo.wob,
          taper: lo.taper !== false, rainbow: lo.rainbow, N1: BS.noise(seed), N2: BS.noise(seed + 5), N3: BS.noise(seed + 9), NJ: [BS.noise(seed + 21), BS.noise(seed + 33), BS.noise(seed + 47)] };
        return P.add(it, t, dur, ease);
      },
      fill: function (polys, col, fo, t, dur, ease) {
        fo = fo || {}; if (polys.length && typeof polys[0][0] === "number") polys = [polys];
        const it = { k: "f", polys, col: BS.col(s, col), gap: fo.gap || 11, w: fo.w || 13, over: fo.over == null ? 9 : fo.over, ang: fo.ang, press: (fo.press == null ? 0.75 : fo.press) * press,
          seed: fo.seed || items.length * 11 + 5, plans: {} };
        return P.add(it, t, dur, ease || "none");
      },
      dot: function (cx, cy, r, col, fo, t, dur) {
        fo = fo || {}; return P.fill(BS.ell(cx, cy, r, r * (fo.sq || 1), 0, fo.seed), col, Object.assign({ gap: Math.max(3, r * 0.28), w: Math.max(4, r * 0.4), over: r * 0.12, press: 0.95 }, fo), t, dur || 0.25);
      },
      /* tween lái: tiến độ mọi nét + bước rung, vẽ lại khi có gì đổi */
      run: function () {
        const pr = { t: 0 }, D = Math.max(0.1, s.D);
        const tick = function () {
          const t = pr.t, b = amp > 0 ? Math.floor(t * 12) % 3 : 0; let key = b + ":";
          items.forEach((it) => { if (it.t0 != null) { const u = clamp((t - it.t0) / it.dur); it.p = u <= 0 ? 0 : u >= 1 ? 1 : it.ease(u); } key += Math.round(it.p * 400) + ","; });
          if (key !== sig) { sig = key; P.draw(b); }
        };
        s.tl.fromTo(pr, { t: 0 }, { t: D, duration: D, ease: "none", immediateRender: false, onUpdate: tick }, 0);
        tick();
        return P;
      },
    };
    return P;
  };

  /* ---------- MẪU VẼ (tranh bé vẽ: viền sáp rồi tô) ----------
     BS.ve(P, tên, cx, cy, size, t, dur, o) – hình trong hộp 600 × 600 quanh (cx, cy). */
  BS.MOTIFS = ["mat-troi", "nha", "hoa", "cay", "cau-vong", "ca", "sao", "tim", "may", "be"];
  BS.ve = function (P, name, cx, cy, size, t, dur, o) {
    o = o || {}; const k = size / 600, seed = o.seed || 7, Lr = [];
    const T = (pts) => BS.move(pts, cx, cy, k, o.rot || 0), W = (x) => Math.max(3, x * Math.pow(k, 0.7));
    const F = (poly, col, fo, ph, d) => Lr.push({ f: 1, poly: T(Array.isArray(poly[0][0]) ? poly : poly), col, fo: Object.assign({ gap: W(12), w: W(14), over: W(10), seed: seed + Lr.length * 3 }, fo || {}), ph, d: d || 0.3 });
    const Fm = (polys, col, fo, ph, d) => Lr.push({ f: 1, polys: polys.map(T), col, fo: Object.assign({ gap: W(12), w: W(14), over: W(10), seed: seed + Lr.length * 3 }, fo || {}), ph, d: d || 0.3 });
    const Ln = (pts, col, wd, lo, ph, d) => Lr.push({ f: 0, pts: T(pts), col, wd: W(wd), lo: Object.assign({ seed: seed + Lr.length * 5 }, lo || {}), ph, d: d || 0.22 });
    const face = (x, y, r, ph) => { Ln(BS.loop(x - r * 0.35, y - r * 0.12, r * 0.07, r * 0.07, seed + 1, 0.2), "line", 7, {}, ph, 0.08);
      Ln(BS.loop(x + r * 0.35, y - r * 0.12, r * 0.07, r * 0.07, seed + 2, 0.2), "line", 7, {}, ph + 0.02, 0.08);
      Ln(BS.curve([[x - r * 0.4, y + r * 0.2], [x, y + r * 0.45], [x + r * 0.4, y + r * 0.2]], 8), "line", 7, {}, ph + 0.05, 0.1); };
    if (name === "mat-troi") {
      F(BS.ell(0, 0, 150, 150, 0, seed), "c3", { press: 0.9 }, 0.12, 0.3);
      Ln(BS.loop(0, 0, 150, 150, seed, 0.12), "c2", 14, {}, 0, 0.18);
      for (let i = 0; i < 12; i++) { const a = (i / 12) * 6.283 + 0.13, r0 = 185, r1 = i % 2 ? 265 : 290;
        Ln([[Math.cos(a) * r0, Math.sin(a) * r0], [Math.cos(a) * r1, Math.sin(a) * r1]], "c2", 13, {}, 0.42 + i * 0.025, 0.07); }
      face(0, 0, 150, 0.8);
    } else if (name === "nha") {
      F([[-170, -10], [170, -10], [170, 240], [-170, 240]], "c1", {}, 0.18, 0.28);
      F([[-215, -10], [0, -215], [215, -10]], "c9", {}, 0.3, 0.2);
      F([[-40, 110], [40, 110], [40, 240], [-40, 240]], "c3", { press: 0.95 }, 0.52, 0.1);
      F([[70, 30], [150, 30], [150, 100], [70, 100]], "c5", { press: 0.9 }, 0.56, 0.1);
      Ln(BS.box(-170, -10, 340, 250, seed), "line", 13, {}, 0, 0.14);
      Ln([[-225, -4], [0, -220], [225, -4]], "line", 13, {}, 0.1, 0.1);
      Ln(BS.box(-40, 110, 80, 130, seed + 2, { over: 6 }), "line", 9, {}, 0.45, 0.07);
      Ln(BS.box(70, 30, 80, 70, seed + 3, { over: 6 }), "line", 9, {}, 0.48, 0.07);
      Ln([[110, 30], [110, 100]], "line", 7, {}, 0.6, 0.04); Ln([[70, 65], [150, 65]], "line", 7, {}, 0.62, 0.04);
      F([[90, -175], [140, -175], [140, -110], [90, -150]], "c9", {}, 0.66, 0.06);
      Ln(BS.curve([[115, -190], [90, -230], [130, -255], [100, -290]], 6), "c5", 10, {}, 0.72, 0.12);
      Ln(BS.curve([[-280, 250], [-140, 238], [0, 252], [140, 240], [280, 250]], 6), "c4", 16, {}, 0.82, 0.12);
    } else if (name === "hoa") {
      Ln(BS.curve([[0, 20], [12, 140], [-6, 290]], 8), "c4", 18, { taper: false }, 0, 0.12);
      F(BS.ell(60, 190, 70, 28, -0.5, seed), "c4", {}, 0.12, 0.1); F(BS.ell(-56, 230, 62, 26, 0.5, seed + 1), "c4", {}, 0.16, 0.1);
      for (let i = 0; i < 6; i++) { const a = (i / 6) * 6.283; F(BS.ell(Math.cos(a) * 105, -90 + Math.sin(a) * 105, 78, 52, a, seed + i), i % 2 ? "c8" : "c1", {}, 0.22 + i * 0.05, 0.1);
        Ln(BS.loop(Math.cos(a) * 105, -90 + Math.sin(a) * 105, 80, 54, seed + 10 + i, 0.08, a), "line", 9, {}, 0.2 + i * 0.05, 0.08); }
      F(BS.ell(0, -90, 58, 58, 0, seed + 30), "c3", { press: 0.95 }, 0.6, 0.12);
      Ln(BS.loop(0, -90, 60, 60, seed + 31, 0.1), "c2", 11, {}, 0.66, 0.08);
    } else if (name === "cay") {
      F([[-38, 40], [38, 40], [44, 285], [-44, 285]], "c9", {}, 0.12, 0.14);
      Ln(BS.box(-40, 40, 82, 245, seed, { over: 6 }), "line", 11, {}, 0.02, 0.1);
      const crown = BS.curve([[-210, 20], [-250, -110], [-150, -230], [0, -270], [150, -230], [250, -110], [210, 20], [60, 70], [-60, 70]], 6, true);
      F(crown, "c4", {}, 0.25, 0.3); Ln(crown, "line", 13, {}, 0.18, 0.14);
      [[-110, -120], [60, -170], [140, -40], [-40, -30], [-160, -10]].forEach(([x, y], i) => { F(BS.ell(x, y, 30, 30, 0, seed + 40 + i), "c1", { press: 1, gap: W(5), w: W(8), over: W(3) }, 0.62 + i * 0.04, 0.06);
        Ln(BS.loop(x, y, 30, 30, seed + 60 + i, 0.1), "c1", 7, {}, 0.6 + i * 0.04, 0.05); });
      Ln(BS.curve([[-280, 290], [-100, 280], [100, 292], [280, 284]], 6), "c4", 16, {}, 0.86, 0.1);
    } else if (name === "cau-vong") {
      ["c1", "c2", "c3", "c4", "c6", "c7"].forEach((cl, i) => { const R = 270 - i * 34, pts = []; for (let j = 0; j <= 40; j++) { const a = Math.PI + (j / 40) * Math.PI; pts.push([Math.cos(a) * R, 120 + Math.sin(a) * R]); }
        Ln(pts, cl, 34, { taper: false, wob: 2.2, rainbow: false }, 0.04 + i * 0.1, 0.16); });
      [[-230, 130], [230, 130]].forEach(([x, y], i) => { const cl = BS.curve([[x - 110, y + 30], [x - 100, y - 30], [x - 40, y - 60], [x + 20, y - 50], [x + 80, y - 70], [x + 120, y - 10], [x + 110, y + 34]], 6, true);
        F(cl, "white", { press: 1 }, 0.72 + i * 0.05, 0.1); Ln(cl, "c5", 12, {}, 0.7 + i * 0.05, 0.1); });
    } else if (name === "ca") {
      const body = BS.ell(-30, 0, 200, 115, 0, seed);
      F(body, "c2", {}, 0.12, 0.26); F([[150, 0], [270, -95], [255, 0], [270, 95]], "c2", {}, 0.3, 0.1);
      Ln(BS.loop(-30, 0, 202, 117, seed + 1, 0.06), "line", 12, {}, 0, 0.14); Ln([[150, 0], [272, -98], [252, 0], [272, 98], [150, 4]], "line", 11, {}, 0.1, 0.1);
      F(BS.ell(-140, -25, 22, 22, 0, seed + 3), "line", { press: 1 }, 0.5, 0.05);
      [[-40, -20], [20, 10], [-10, 50], [60, -40]].forEach(([x, y], i) => Ln(BS.curve([[x - 22, y - 18], [x + 6, y], [x - 22, y + 18]], 6), "c1", 8, {}, 0.55 + i * 0.03, 0.04));
      [[-260, -110, 22], [-290, -180, 15], [-270, -240, 10]].forEach(([x, y, r], i) => Ln(BS.loop(x, y, r, r, seed + 50 + i, 0.15), "c5", 8, {}, 0.72 + i * 0.04, 0.05));
    } else if (name === "sao") {
      const st = BS.star(0, 10, 260, 0.05);
      F(st, "c3", { press: 0.95 }, 0.15, 0.32); Ln(st.concat([st[0], st[1]]), "c2", 14, { taper: false }, 0, 0.2);
      face(0, 40, 120, 0.7);
    } else if (name === "tim") {
      const ht = BS.heart(0, 10, 250);
      F(ht, "c1", { press: 0.95 }, 0.15, 0.32); Ln(ht.concat([ht[0], ht[1]]), "line", 13, {}, 0, 0.2);
      Ln(BS.curve([[-140, -80], [-110, -130], [-60, -140]], 6), "white", 14, {}, 0.65, 0.06);
    } else if (name === "may") {
      const cl = BS.curve([[-230, 40], [-250, -40], [-170, -110], [-80, -100], [-20, -170], [90, -160], [140, -90], [230, -80], [250, 20], [170, 70], [-140, 70]], 6, true);
      F(cl, "c5", { press: 0.45 }, 0.15, 0.25); Ln(cl, "c6", 13, {}, 0, 0.18);
      for (let i = 0; i < 7; i++) { const x = -180 + i * 60, y = 120 + (i % 2) * 50; Ln([[x + 10, y], [x - 8, y + 60]], "c6", 11, {}, 0.5 + i * 0.05, 0.05); }
    } else if (name === "be") {
      F(BS.ell(0, -170, 85, 90, 0, seed), "c8", { press: 0.4 }, 0.1, 0.12);
      Ln(BS.loop(0, -170, 86, 92, seed, 0.1), "line", 12, {}, 0, 0.12);
      Ln(BS.curve([[-80, -210], [-40, -270], [30, -265], [85, -215]], 6), "c9", 26, {}, 0.12, 0.08);
      face(0, -165, 80, 0.2);
      const dress = [[-20, -76], [20, -76], [130, 170], [-130, 170]];
      F(dress, "c7", {}, 0.36, 0.2); Ln(dress.concat([dress[0], dress[1]]), "line", 12, {}, 0.3, 0.1);
      Ln([[-40, -40], [-150, -110], [-175, -150]], "line", 11, {}, 0.55, 0.06); Ln([[40, -40], [150, -110], [175, -150]], "line", 11, {}, 0.58, 0.06);
      Ln([[-50, 170], [-60, 280], [-95, 285]], "line", 11, {}, 0.64, 0.06); Ln([[50, 170], [60, 280], [95, 285]], "line", 11, {}, 0.66, 0.06);
    }
    Lr.forEach((it) => {
      const t0 = t == null ? null : t + it.ph * dur, d = Math.max(0.06, dur * it.d * 1.6);
      if (it.f) P.fill(it.polys || it.poly, it.col, it.fo, t0, d);
      else P.line(it.pts, it.col, it.wd, it.lo, t0, d);
    });
  };

  /* bút sáp nằm (đồ vật của thế giới): thân màu + giấy bọc + đầu nhọn; vẽ bằng nét viền và tô */
  BS.crayon = function (P, cx, cy, len, ang, col, t, seed) {
    const th = len * 0.13, c = Math.cos(ang), si = Math.sin(ang), T = (pts) => pts.map(([x, y]) => [cx + x * c - y * si, cy + x * si + y * c]);
    const L2 = len / 2, body = [[-L2, -th], [L2 - th * 1.6, -th], [L2, 0], [L2 - th * 1.6, th], [-L2, th]];
    P.fill(T(body), col, { gap: th * 0.5, w: th * 0.6, over: 2, press: 1, ang: ang + 1.2, seed }, t, 0.35);
    P.fill(T([[-L2 * 0.62, -th * 1.02], [L2 * 0.38, -th * 1.02], [L2 * 0.38, th * 1.02], [-L2 * 0.62, th * 1.02]]), "white", { gap: th * 0.35, w: th * 0.5, over: 1, press: 0.9, seed: seed + 1 }, t == null ? null : t + 0.2, 0.25);
    P.line(T([[-L2 * 0.45, -th * 0.4], [L2 * 0.2, -th * 0.4]]), col, th * 0.22, { seed: seed + 2 }, t == null ? null : t + 0.35, 0.15);
    P.line(T(body.concat([body[0]])), "line", Math.max(4, th * 0.18), { seed: seed + 3, taper: false }, t, 0.4);
  };

  /* ---------- ẢNH QUA SÁP ----------
     frame: khối chứa .ck-photo (CSS đặt vị trí, cỡ). Ảnh được cắt theo hình vẽ tay (rect | oval), vân giấy in lên ảnh,
     viền ảnh bị tô sáp tràn vào (vành màu), nét viền sáp vẽ quanh. o: {shape, col, line, seed, band, lineW, t, dur, rot, reveal, pad} */
  BS.anh = function (s, frame, o) {
    o = o || {}; const doc = s.root.ownerDocument, w = frame.offsetWidth, h = frame.offsetHeight, seed = o.seed || 3;
    const shape = o.shape === "oval" ? BS.ell(w / 2, h / 2, w / 2 - 6, h / 2 - 6, 0, seed) : BS.wrect(6, 6, w - 12, h - 12, seed, o.amp == null ? 5 : o.amp);
    /* mặt nạ hình vẽ tay */
    const m = doc.createElement("canvas"), mr = 0.5; m.width = Math.ceil(w * mr); m.height = Math.ceil(h * mr);
    const g = m.getContext("2d"); g.scale(mr, mr); g.beginPath(); shape.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fillStyle = "black"; g.fill();
    const url = "url(" + m.toDataURL() + ")";
    frame.style.webkitMaskImage = url; frame.style.maskImage = url; frame.style.webkitMaskSize = "100% 100%"; frame.style.maskSize = "100% 100%";
    frame.style.webkitMaskRepeat = "no-repeat"; frame.style.maskRepeat = "no-repeat";
    CK.el(frame, "", "bs-grain").setAttribute("data-bs-gen", "");
    /* vành sáp tô tràn vào mép ảnh + nét viền – trên một trang sáp phủ quanh khung (toạ độ cha) */
    const host = frame.parentNode, fx = frame.offsetLeft, fy = frame.offsetTop, band = o.band == null ? 34 : o.band, pad = o.pad == null ? 40 : o.pad;
    const P = BS.pad(s, host, fx - pad, fy - pad, w + pad * 2, h + pad * 2, { res: 0.7, cls: "bs-top", z: o.z == null ? 2 : o.z });
    const S = shape.map(([x, y]) => [fx + x, fy + y]);
    if (band > 0) {
      const cxy = [fx + w / 2, fy + h / 2], inner = S.map(([x, y]) => { const dx = x - cxy[0], dy = y - cxy[1], L = Math.hypot(dx, dy) || 1; return [x - (dx / L) * band, y - (dy / L) * band]; });
      const outer = S.map(([x, y]) => { const dx = x - cxy[0], dy = y - cxy[1], L = Math.hypot(dx, dy) || 1; return [x + (dx / L) * 10, y + (dy / L) * 10]; });
      P.fill([outer, inner.slice().reverse()], o.col || "c5", { gap: 9, w: 12, over: 12, press: o.bandPress || 0.8, ang: o.ang == null ? -0.9 : o.ang, seed: seed + 4 }, o.t == null ? null : o.t, o.dur || 0.8);
    }
    if (o.line !== false) P.line(o.shape === "oval" ? BS.loop(fx + w / 2, fy + h / 2, w / 2 + 2, h / 2 + 2, seed + 7, 0.08) : BS.box(fx + 2, fy + 2, w - 4, h - 4, seed + 7),
      o.line || "line", o.lineW || 12, { seed: seed + 8 }, o.t == null ? null : o.t + 0.1, (o.dur || 0.8) * 0.7);
    return P;
  };

  /* mảng sáp tối đỡ phụ đề / chữ sáng trên ảnh – có sẵn từ khung đầu (CSS + một lớp nét tô ở mép trên) */
  BS.shade = function (s, host, y, h, ramp) {
    /* ramp: % dốc ở mép trên; "band" = dải giữa (trong suốt – đặc – trong suốt) chỉ đỡ vùng phụ đề */
    const g = ramp == null ? "" : ramp === "band" ? "background:linear-gradient(to bottom, transparent 0, var(--bs-shade) 30%, var(--bs-shade) 68%, transparent 100%);"
      : "background:linear-gradient(to bottom, transparent 0, var(--bs-shade) " + ramp + "%, var(--bs-shade) 100%);";
    CK.el(host, "top:" + y + "px;height:" + h + "px;" + g, "bs-shade").setAttribute("data-bs-gen", "");
  };

  /* mảnh giấy vẽ (mặt nạ mép lượn) – nền đỡ chữ trên ảnh / trên trang tô */
  BS.card = function (s, el, seed, amp) {
    const doc = s.root.ownerDocument, w = el.offsetWidth, h = el.offsetHeight;
    const m = doc.createElement("canvas"); m.width = Math.ceil(w / 2); m.height = Math.ceil(h / 2); const c = m.getContext("2d"); c.scale(0.5, 0.5);
    const P = BS.wrect(4, 4, w - 8, h - 8, seed || 9, amp == null ? 5 : amp); c.beginPath(); P.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); c.fillStyle = "black"; c.fill();
    const url = "url(" + m.toDataURL() + ")";
    el.style.webkitMaskImage = url; el.style.maskImage = url; el.style.webkitMaskSize = "100% 100%"; el.style.maskSize = "100% 100%";
    return el;
  };

  /* ---------- CHỮ ---------- */
  BS.off = function (el, anc) { let x = 0, y = 0, n = el; while (n && n !== anc) { x += n.offsetLeft || 0; y += n.offsetTop || 0; n = n.offsetParent; } return [x, y]; };
  /* rung nhẹ của chữ viết tay: một lớp bọc đổi tư thế 12 lần / giây (3 tư thế lặp) */
  BS.boil = function (s, el, amp) {
    if (!el) return; amp = amp == null ? 1 : amp; const pr = { t: 0 }, D = Math.max(0.1, s.D), seed = (el.className.length * 31) | 0;
    let last = -1;
    const tick = () => { const b = Math.floor(pr.t * 12) % 3; if (b === last) return; last = b;
      el.style.transform = "translate(" + ((hsh(seed, b) - 0.5) * 2.4 * amp).toFixed(2) + "px," + ((hsh(seed, b + 9) - 0.5) * 2.4 * amp).toFixed(2) + "px) rotate(" + ((hsh(seed, b + 19) - 0.5) * 0.5 * amp).toFixed(3) + "deg)"; };
    s.tl.fromTo(pr, { t: 0 }, { t: D, duration: D, ease: "none", immediateRender: false, onUpdate: tick }, 0); tick();
  };
  /* tiêu đề viết sáp: CK.text theo chữ cái, vừa hộp, hiện từng chữ như đang viết (CK._fxNow đổi được); từ *nhấn* đổi màu + gạch chân sáp */
  BS.title = function (s, el, raw, o) {
    o = o || {}; if (!raw) { el.style.display = "none"; return []; }
    CK.text(el, raw, "line");
    let units = CK.fitBox(el, { w: o.w || 900, h: o.h || 0, min: o.min || 64, start: o.start || 0, pref: o.pref || 0 });
    const t = o.t == null ? s.at(0.05) : o.t;
    /* viết: tách lại theo chữ cái, giữ cỡ đã vừa */
    const fs = el.style.fontSize, ch = CK.text(el, el.getAttribute("data-ck-text") || raw, "char"); el.style.fontSize = fs;
    const cps = o.cps || 34, n = ch.length || 1, step = Math.min(1 / cps, (o.max || 1.3) / n);
    ch.forEach((u, i) => s.tl.fromTo(u, { opacity: 0 }, { opacity: 1, duration: 0.01, ease: "none", immediateRender: true }, t + i * step));
    if (o.layout) o.layout();                                   /* cảnh dời khối chữ sau khi đo – trước khi đặt gạch chân */
    if (o.under !== false && !s.v.fxAccent && !s.v.fxText) BS.under(s, el, t + n * step + 0.05, o);   /* dấu nhấn có tên thay gạch chân sáp */
    return ch;
  };
  /* gạch chân sáp dưới từ nhấn (dưới chân chữ, không cắt ngang chữ) */
  BS.under = function (s, el, t, o) {
    o = o || {}; const stage = o.stage || s.$(".ck-stage") || s.root, ems = Array.from(el.querySelectorAll(".ck-em")); if (!ems.length) return;
    const rows = [];
    ems.forEach((em) => { const [x, y] = BS.off(em, stage), w = em.offsetWidth, h = em.offsetHeight; if (!w) return;
      const last = rows[rows.length - 1]; if (last && Math.abs(last.y - y) < h * 0.4) { last.x1 = Math.max(last.x1, x + w); last.x0 = Math.min(last.x0, x); } else rows.push({ x0: x, x1: x + w, y, h }); });
    if (!rows.length) return;
    let X0 = 1e9, Y0 = 1e9, X1 = -1e9, Y1 = -1e9; rows.forEach((r) => { X0 = Math.min(X0, r.x0); X1 = Math.max(X1, r.x1); Y0 = Math.min(Y0, r.y); Y1 = Math.max(Y1, r.y + r.h); });
    const P = BS.pad(s, stage, X0 - 40, Y0, X1 - X0 + 80, Y1 - Y0 + 60, { res: 0.8, cls: "bs-under-em", z: 2 });
    rows.forEach((r, i) => {
      const fz = parseFloat(getComputedStyle(el).fontSize) || 100, yb = r.y + r.h * 0.93, wd = Math.max(8, fz * 0.085);
      const pts = []; const N = 6; for (let j = 0; j <= N; j++) pts.push([lerp(r.x0 - 8, r.x1 + 12, j / N), yb + Math.sin(j * 1.9 + i) * wd * 0.35 + (j / N) * -wd * 0.4]);
      P.line(pts, o.underCol || "accent", wd, { seed: (o.seed || 21) + i * 7, wob: 1.2, rainbow: false }, t + i * 0.22, 0.4, "power1.out");
    });
    P.run();
  };
  /* chữ thường: hiện tại chỗ, chia vài nấc như đang viết */
  BS.ink = function (s, el, t, o) { o = o || {}; if (!el || el.classList.contains("ck-empty")) return;
    s.tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: o.dur || 0.4, ease: "steps(4)" }, t); };

  /* ---------- dựng cảnh, chờ phông ----------
     fn(s) đo chữ để đặt hình vẽ, khung ảnh. Phông còn đang nạp → khi nạp xong, gỡ mọi tween fn đã thêm và mọi lớp đã sinh rồi dựng lại một lần. */
  const FONTS = ['700 100px "BS Hand"', '400 40px "BS Hand"', '400 40px "BS Text"'], PROBE = "ẪỘỮ ế 0123";
  BS.build = function (s, fn) {
    const fs = s.root.ownerDocument.fonts;
    try { FONTS.forEach((f) => fs.load(f, PROBE)); } catch (e) { /* không có FontFaceSet */ }
    const run = () => { const before = new Set(s.tl.getChildren(false, true, true)); fn(s); return s.tl.getChildren(false, true, true).filter((x) => !before.has(x)); };
    let mine = run(), ok = true;
    try { ok = FONTS.every((f) => fs.check(f, PROBE)); } catch (e) { ok = true; }
    if (ok || !fs) return;
    fs.ready.then(function () {
      if (!s.root.getClientRects().length) return;
      mine.forEach((tw) => tw.kill());
      s.root.querySelectorAll("[data-bs-gen]").forEach((n) => n.parentNode && n.parentNode.removeChild(n));
      const keep = CK._cur, fx = CK._fxNow; s._texts = []; CK._cur = s._texts; CK._fxNow = s.v.fxText ? String(s.v.fxText) : "";
      try { mine = run(); } finally { CK._cur = keep; CK._fxNow = fx; }
      if (s.v.fxText) CK.applyTextFx(s, String(s.v.fxText));
      s.tl.seek(s.tl.time(), false);
    });
  };

  /* ---------- chuyển cảnh riêng ---------- */
  /* tô: cảnh mới hiện ra dưới những nét sáp qua lại quét kín khung từ trên xuống (mặt nạ vẽ lại mỗi khung, độ phân giải thấp) */
  CK.enters["bs-to"] = function (s, st) {
    const doc = s.root.ownerDocument, r = 0.2, mw = Math.ceil(1080 * r), mh = Math.ceil(1920 * r);
    const m = doc.createElement("canvas"); m.width = mw; m.height = mh; const g = m.getContext("2d");
    const rows = []; let y = -30; let i = 0; while (y < 1990) { rows.push(y); y += 118 + hsh(5, i++) * 30; }
    const segs = []; rows.forEach((yy, k) => { const a = k % 2 ? [1180, yy + 70] : [-100, yy], b = k % 2 ? [-100, yy + 70] : [1180, yy + 60]; segs.push([a, b]); });
    const tot = segs.length, pr = { p: 0 };
    const paint = () => {
      if (pr.p >= 1) { st.style.webkitMaskImage = "none"; st.style.maskImage = "none"; return; }
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, mw, mh); g.setTransform(r, 0, 0, r, 0, 0); g.lineCap = "round"; g.strokeStyle = "black"; g.lineWidth = 210;
      const done = pr.p * tot;
      for (let k = 0; k < tot && k < done; k++) { const f = Math.min(1, done - k), [a, b] = segs[k]; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(lerp(a[0], b[0], f), lerp(a[1], b[1], f)); g.stroke();
        if (k > 0) { const pb = segs[k - 1][1]; g.beginPath(); g.moveTo(pb[0], pb[1]); g.lineTo(a[0], a[1]); g.stroke(); } }
      const url = "url(" + m.toDataURL() + ")"; st.style.webkitMaskImage = url; st.style.maskImage = url;
      st.style.webkitMaskSize = "1080px 1920px"; st.style.maskSize = "1080px 1920px"; st.style.webkitMaskRepeat = "no-repeat"; st.style.maskRepeat = "no-repeat";
    };
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: s.pre, ease: "power1.inOut", immediateRender: true, onUpdate: paint }, 0); paint();
  };
  /* xé trang: tờ mới lộ ra dưới mép giấy xé răng cưa đi từ trên xuống (như xé một trang tập vẽ) */
  CK.enters["bs-xe"] = function (s, st) {
    const r = CK.rng(77), jag = []; for (let i = 0; i <= 36; i++) jag.push([i * 30, (r() - 0.5) * 46 + (i % 2 ? 14 : -10)]);
    const pr = { p: 0 };
    const paint = () => { if (pr.p >= 1) { st.style.clipPath = "none"; return; }
      const y = lerp(-60, 1990, pr.p), pts = ["0px 0px", "1080px 0px"].concat(jag.slice().reverse().map(([x, d]) => x.toFixed(0) + "px " + (y + d - (x / 1080) * 90).toFixed(1) + "px"));
      st.style.clipPath = "polygon(" + pts.join(",") + ")"; };
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: s.pre, ease: "power2.inOut", immediateRender: true, onUpdate: paint }, 0); paint();
  };
})();
