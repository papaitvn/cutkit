/* Phong cách «Biểu tượng» – đồ nghề riêng (BT.*). Tất định: không ngẫu nhiên thật, không hẹn giờ; mọi màu đọc từ token CSS.
   Nguồn: hoạ tiết ô (motif/pattern), người đi bộ, dấu chân, hình biển chuyển từ du-an/opus-pictogram/film.js (Xưởng Phim – mã
   của chúng ta, viết lại cho khung dọc và token); bộ hình biểu tượng SVG, ảnh ghép ô, chuyển cảnh – tự viết. */
(function () {
  const BT = (window.BT = window.BT || {});
  const S = 180;                                    /* cạnh một ô hoạ tiết */
  const HUES = ["troi", "ot", "la", "nang", "dem"];

  /* ---------- token ---------- */
  BT.tok = function (el, name, fb) {
    const v = getComputedStyle(el).getPropertyValue(name).trim();
    return v || fb || "";
  };
  BT.hue = function (v, fb) { return HUES.indexOf(v) >= 0 ? v : (fb || "troi"); };
  BT.tones = function (el, hue) { return [0, 1, 2, 3, 4].map((i) => BT.tok(el, "--bt-" + hue + "-" + i)); };

  /* ---------- hoạ tiết ô (5 sắc độ của một màu) ---------- */
  const disc = (c, x, y, r, col) => { if (r <= 0) return; c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); };
  function motif(c, kind, x, y, s, a, b, cc, r) {
    c.save(); c.beginPath(); c.rect(x, y, s, s); c.clip();
    c.fillStyle = a; c.fillRect(x, y, s, s);
    c.translate(x + s / 2, y + s / 2); c.rotate(Math.floor(r() * 4) * Math.PI / 2); c.translate(-s / 2, -s / 2);
    switch (kind) {
      case 0: disc(c, 0, 0, s, b); break;                                                   /* phần tư tròn */
      case 1: disc(c, s / 2, s, s / 2, b); break;                                           /* nửa tròn */
      case 2: disc(c, s / 2, s / 2, s / 2, b); disc(c, s * .62, s * .42, s * .13, cc); break;
      case 3: { c.save(); c.beginPath(); c.arc(s / 2, s, s / 2, Math.PI, 0); c.clip();      /* nửa tròn sọc */
        for (let i = 0; i < 7; i++) { c.fillStyle = i % 2 ? b : cc; c.fillRect(0, s / 2 + i * s / 14, s, s / 14); } c.restore(); break; }
      case 4: { const k = s / 4;                                                            /* vảy */
        for (let row = 0; row < 5; row++) for (let i = -1; i < 5; i++) { const cx = i * k + (row % 2 ? k / 2 : 0), cy = row * k * .5 + k * .5; disc(c, cx, cy, k * .5, row % 2 ? b : cc); disc(c, cx, cy, k * .3, a); } break; }
      case 5: { disc(c, s / 2, s / 2, s / 2, b); c.save(); c.beginPath(); c.arc(s / 2, s / 2, s / 2, 0, Math.PI * 2); c.clip();
        const k = s / 6; for (let j = 0; j < 7; j++) for (let i = 0; i < 7; i++) disc(c, i * k + (j % 2 ? k / 2 : 0), j * k, k * .36, cc); c.restore(); break; }
      case 6: for (let i = 5; i >= 1; i--) disc(c, 0, s, s * i / 5, i % 2 ? b : a); break;   /* vòng đồng tâm */
      case 7: { const R = s * .3; c.fillStyle = b; c.beginPath();                           /* bánh xe mặt trời */
        for (let i = 0; i < 16; i++) { const t0 = i / 16 * Math.PI * 2; c.moveTo(s / 2, s / 2); c.arc(s / 2, s / 2, R * 1.35, t0, t0 + Math.PI / 32); }
        c.fill(); disc(c, s / 2, s / 2, R, b); disc(c, s / 2, s / 2, R * .55, cc); break; }
      case 8: { disc(c, s, s, s * .9, b); const k = s / 7;                                    /* ô cờ */
        for (let j = 0; j < 7; j++) for (let i = 0; i < 7; i++) if ((i + j) % 2 === 0) { c.fillStyle = cc; c.fillRect(i * k + k * .2, j * k + k * .2, k * .6, k * .6); } break; }
      case 9: disc(c, s / 2, s / 2, s * .46, b); disc(c, s * .66, s * .38, s * .4, a); break; /* trăng khuyết */
      case 10: disc(c, 0, s / 2, s / 2, b); disc(c, s, s / 2, s / 2, cc); break;              /* sóng chữ S */
      case 11: for (let i = 0; i < 4; i++) { c.fillStyle = i % 2 ? cc : b; c.fillRect(s * (.08 + i * .23), s * .12, s * .14, s * .76); } break; /* vạch ngựa vằn */
      case 12: { c.lineJoin = "round"; c.lineCap = "round"; c.strokeStyle = b; c.lineWidth = s * .1;   /* mũi tên kép */
        for (let i = 0; i < 2; i++) { c.beginPath(); c.moveTo(s * (.28 + i * .24), s * .25); c.lineTo(s * (.48 + i * .24), s * .5); c.lineTo(s * (.28 + i * .24), s * .75); c.stroke(); } break; }
      case 13: disc(c, s / 2, s / 2, s * .4, b); disc(c, s / 2, s / 2, s * .24, a); disc(c, s / 2, s / 2, s * .08, cc); break;
      case 14: { const k = s / 3; for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) {      /* vảy tam giác */
        c.fillStyle = (i + j) % 2 ? b : cc; c.beginPath(); c.moveTo(i * k + k / 2, j * k + k * .18); c.lineTo(i * k + k * .9, j * k + k * .86); c.lineTo(i * k + k * .1, j * k + k * .86); c.closePath(); c.fill(); } break; }
    }
    c.restore();
  }
  const MOTIFS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 11, 12, 13, 13, 14];
  /* tones: «light» = chỉ ba sắc nhạt (chữ mực đặt lên vẫn ≥ 4,5:1) · «full» = cả năm sắc */
  function paintRow(cv, T, seed, j, density) {
    const c = cv.getContext("2d"), r = CK.rng(seed * 7919 + j * 131 + 13), cols = Math.round(cv.width / S);
    c.fillStyle = T[1]; c.fillRect(0, 0, cv.width, S);
    for (let i = -1; i < cols; i++) {
      const k = r(), cx = i * S;
      if (k < .34) disc(c, cx + S, S, S, T[Math.floor(r() * T.length)]);
      else if (k < .5) { disc(c, cx + S, S, S, T[T.length - 1]); disc(c, cx + S, S, S * .5, T[0]); }
    }
    for (let i = 0; i < cols; i++) {
      if (r() > density) continue;
      const pick = () => T[Math.floor(r() * T.length)];
      let a = pick(), b = pick(), g = 0; while (b === a && g++ < 9) b = pick();
      let cc = pick(); g = 0; while (cc === b && g++ < 9) cc = pick();
      motif(c, MOTIFS[Math.floor(r() * MOTIFS.length)], i * S, 0, S, a, b, cc, r);
    }
  }
  /* BT.pattern(s, host, {hue, seed, y0, y1, light, density, slam, drift}) – các hàng ô (mỗi hàng một canvas) phủ host từ y0 tới y1.
     slam = giây các hàng trượt vào từ hai phía (chữ ký) · drift = px trôi suốt cảnh (hàng chẵn sang phải, lẻ sang trái). */
  BT.pattern = function (s, host, o) {
    o = o || {};
    const hue = BT.hue(o.hue), y0 = o.y0 || 0, y1 = o.y1 == null ? 1920 : o.y1, seed = o.seed || 7;
    let T = BT.tones(host, hue);
    if (o.light) T = [T[2], T[3], T[4], T[3]];
    else if (o.mid) T = [T[1], T[2], T[3], T[4]];
    const box = CK.el(host, "top:" + y0 + "px;height:" + (y1 - y0) + "px", "bt-pat");
    const rows = [], n = Math.ceil((y1 - y0) / S), w = 1080 + 3 * S;
    for (let j = 0; j < n; j++) {
      const cv = CK.el(box, "top:" + (j * S) + "px;left:" + (-S) + "px;width:" + w + "px;height:" + S + "px", "bt-row", "canvas");
      cv.width = w; cv.height = S;
      paintRow(cv, T, seed, j, o.density == null ? .5 : o.density);
      rows.push(cv);
    }
    const d = o.drift == null ? 60 : o.drift;
    rows.forEach((cv, j) => {
      const dir = j % 2 ? -1 : 1, off = (CK.rng(seed + j)() - .5) * S * .8;
      if (o.slam != null) {
        const t = Math.max(0, o.slam + (j % 4) * 0.05);
        s.tl.fromTo(cv, { x: off - dir * 1200 }, { x: off, duration: 0.55, ease: "expo.out" }, t);
        s.tl.fromTo(cv, { x: off }, { x: off + dir * d, duration: Math.max(0.5, s.D - t - 0.55), ease: "none", immediateRender: false }, t + 0.55);
      } else {
        s.tl.fromTo(cv, { x: off - dir * d / 2 }, { x: off + dir * d / 2, duration: s.D, ease: "none" }, 0);
      }
    });
    box.rows = rows;
    return box;
  };

  /* ---------- hình biểu tượng (SVG khung 100×100, màu chính = currentColor, phần phụ = .i2) ---------- */
  const P = {
    nguoi: '<circle cx="50" cy="15" r="12" fill="currentColor"/><rect x="34" y="31" width="32" height="36" rx="10" fill="currentColor"/><rect x="21" y="33" width="10" height="32" rx="5" fill="currentColor"/><rect x="69" y="33" width="10" height="32" rx="5" fill="currentColor"/><rect x="35" y="58" width="13" height="40" rx="6.5" fill="currentColor"/><rect x="52" y="58" width="13" height="40" rx="6.5" fill="currentColor"/>',
    "di-bo": '<circle cx="55" cy="13" r="11" fill="currentColor"/><rect x="42" y="27" width="20" height="36" rx="10" transform="rotate(10 52 45)" fill="currentColor"/><rect x="45" y="55" width="12" height="40" rx="6" transform="rotate(-24 51 58)" fill="currentColor"/><rect x="45" y="55" width="12" height="40" rx="6" transform="rotate(26 51 58)" fill="currentColor"/><rect x="47" y="30" width="10" height="30" rx="5" transform="rotate(-38 52 32)" fill="currentColor"/><rect x="47" y="30" width="10" height="30" rx="5" transform="rotate(42 52 32)" fill="currentColor"/>',
    "tre-em": '<g transform="translate(-4 14) scale(.62)"><circle cx="50" cy="15" r="12" fill="currentColor"/><rect x="34" y="31" width="32" height="36" rx="10" fill="currentColor"/><rect x="35" y="58" width="13" height="40" rx="6.5" fill="currentColor"/><rect x="52" y="58" width="13" height="40" rx="6.5" fill="currentColor"/><rect x="21" y="33" width="10" height="30" rx="5" fill="currentColor"/></g><g transform="translate(44 28) scale(.48)"><circle cx="50" cy="15" r="12" fill="currentColor"/><rect x="34" y="31" width="32" height="36" rx="10" fill="currentColor"/><rect x="35" y="58" width="13" height="40" rx="6.5" fill="currentColor"/><rect x="52" y="58" width="13" height="40" rx="6.5" fill="currentColor"/><rect x="69" y="33" width="10" height="30" rx="5" fill="currentColor"/></g><rect x="30" y="44" width="24" height="7" rx="3.5" fill="currentColor"/>',
    giot: '<path d="M50 6 C50 6 20 44 20 63 A30 30 0 0 0 80 63 C80 44 50 6 50 6 Z" fill="currentColor"/><path class="i2" d="M34 62 A16 16 0 0 0 46 79 L44 85 A23 23 0 0 1 27 63 Z"/>',
    cay: '<rect x="44" y="56" width="12" height="38" rx="5" fill="currentColor"/><circle cx="50" cy="36" r="26" fill="currentColor"/><circle cx="30" cy="52" r="17" fill="currentColor"/><circle cx="70" cy="52" r="17" fill="currentColor"/>',
    nha: '<path d="M50 10 L92 46 H80 V92 H20 V46 H8 Z" fill="currentColor"/><rect class="i2" x="41" y="62" width="18" height="30" rx="3"/><rect class="i2" x="62" y="54" width="11" height="11" rx="2"/>',
    "bong-den": '<circle cx="50" cy="38" r="28" fill="currentColor"/><rect x="36" y="54" width="28" height="20" rx="4" fill="currentColor"/><rect x="38" y="78" width="24" height="7" rx="3.5" fill="currentColor"/><rect x="42" y="88" width="16" height="6" rx="3" fill="currentColor"/><path class="i2" d="M36 36 A14 14 0 0 1 48 22 L48 28 A8 8 0 0 0 42 36 Z"/>',
    "mat-troi": '<circle cx="50" cy="50" r="21" fill="currentColor"/><g fill="currentColor"><rect x="46" y="4" width="8" height="18" rx="4"/><rect x="46" y="78" width="8" height="18" rx="4"/><rect x="4" y="46" width="18" height="8" rx="4"/><rect x="78" y="46" width="18" height="8" rx="4"/><rect x="46" y="4" width="8" height="18" rx="4" transform="rotate(45 50 50)"/><rect x="46" y="78" width="8" height="18" rx="4" transform="rotate(45 50 50)"/><rect x="4" y="46" width="18" height="8" rx="4" transform="rotate(45 50 50)"/><rect x="78" y="46" width="18" height="8" rx="4" transform="rotate(45 50 50)"/></g>',
    may: '<circle cx="34" cy="56" r="18" fill="currentColor"/><circle cx="56" cy="44" r="24" fill="currentColor"/><circle cx="74" cy="60" r="15" fill="currentColor"/><rect x="18" y="56" width="68" height="20" rx="10" fill="currentColor"/>',
    mua: '<circle cx="34" cy="38" r="16" fill="currentColor"/><circle cx="54" cy="28" r="21" fill="currentColor"/><circle cx="72" cy="42" r="13" fill="currentColor"/><rect x="18" y="38" width="66" height="18" rx="9" fill="currentColor"/><g fill="currentColor"><rect x="28" y="64" width="7" height="18" rx="3.5" transform="rotate(18 31 73)"/><rect x="48" y="66" width="7" height="22" rx="3.5" transform="rotate(18 51 77)"/><rect x="68" y="64" width="7" height="18" rx="3.5" transform="rotate(18 71 73)"/></g>',
    sach: '<path d="M8 22 Q28 14 47 24 V88 Q28 78 8 86 Z" fill="currentColor"/><path d="M92 22 Q72 14 53 24 V88 Q72 78 92 86 Z" fill="currentColor"/>',
    tim: '<path d="M50 88 C20 66 8 50 8 34 A21 21 0 0 1 50 25 A21 21 0 0 1 92 34 C92 50 80 66 50 88 Z" fill="currentColor"/>',
    xe: '<rect x="6" y="46" width="88" height="24" rx="10" fill="currentColor"/><rect x="24" y="26" width="48" height="30" rx="12" fill="currentColor"/><rect class="i2" x="31" y="32" width="15" height="14" rx="4"/><rect class="i2" x="51" y="32" width="14" height="14" rx="4"/><circle cx="28" cy="72" r="12" fill="currentColor"/><circle cx="72" cy="72" r="12" fill="currentColor"/><circle class="i2" cx="28" cy="72" r="5"/><circle class="i2" cx="72" cy="72" r="5"/>',
    "xe-dap": '<g fill="none" stroke="currentColor" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"><circle cx="24" cy="66" r="17"/><circle cx="76" cy="66" r="17"/><path d="M24 66 L40 36 H66 L76 66 M40 36 L52 66 H24 M62 26 H72 M36 30 H48"/></g>',
    "dong-ho": '<circle cx="50" cy="50" r="42" fill="currentColor"/><circle class="i2" cx="50" cy="50" r="33"/><rect x="46" y="24" width="8" height="30" rx="4" fill="currentColor"/><rect x="46" y="46" width="8" height="24" rx="4" transform="rotate(-60 50 50)" fill="currentColor"/>',
    tien: '<circle cx="50" cy="50" r="40" fill="currentColor"/><circle class="i2" cx="50" cy="50" r="30"/><circle cx="50" cy="50" r="22" fill="currentColor"/><rect class="i2" x="46" y="34" width="8" height="32" rx="3"/>',
    dien: '<path d="M58 4 L20 56 H46 L38 96 L80 40 H54 L64 4 Z" fill="currentColor"/>',
    rac: '<rect x="18" y="20" width="64" height="10" rx="5" fill="currentColor"/><rect x="38" y="10" width="24" height="10" rx="4" fill="currentColor"/><path d="M24 34 H76 L70 94 H30 Z" fill="currentColor"/><g class="i2"><rect x="37" y="44" width="6" height="40" rx="3"/><rect x="47" y="44" width="6" height="40" rx="3"/><rect x="57" y="44" width="6" height="40" rx="3"/></g>',
    la: '<path d="M14 86 C14 42 46 14 88 12 C88 54 62 86 14 86 Z" fill="currentColor"/><path class="i2" d="M22 80 L74 26 L78 30 L26 84 Z"/>',
    "dien-thoai": '<rect x="28" y="6" width="44" height="88" rx="10" fill="currentColor"/><rect class="i2" x="34" y="16" width="32" height="58" rx="3"/><circle class="i2" cx="50" cy="84" r="4"/>',
    "mui-ten": '<path d="M8 40 H54 V20 L92 50 L54 80 V60 H8 Z" fill="currentColor"/>',
    ca: '<ellipse cx="44" cy="50" rx="34" ry="22" fill="currentColor"/><path d="M70 50 L94 28 V72 Z" fill="currentColor"/><circle class="i2" cx="28" cy="45" r="5"/>',
    "an-uong": '<rect x="18" y="8" width="7" height="34" rx="3.5" fill="currentColor"/><rect x="30" y="8" width="7" height="34" rx="3.5" fill="currentColor"/><rect x="42" y="8" width="7" height="34" rx="3.5" fill="currentColor"/><rect x="18" y="34" width="31" height="14" rx="7" fill="currentColor"/><rect x="28" y="44" width="11" height="48" rx="5.5" fill="currentColor"/><path d="M62 8 C80 10 84 34 76 52 H70 V92 H62 Z" fill="currentColor"/>',
  };
  BT.ICONS = Object.keys(P);
  BT.iconSvg = function (name) { return '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">' + (P[name] || P.nguoi) + "</svg>"; };
  /* biển: cam (vòng đỏ + gạch chéo) · tron (tròn xanh) · tamgiac (viền đỏ lòng vàng) · vuong (vuông xanh) · dia (đĩa kem) */
  const tri = (cx, cy, rr) => [0, 1, 2].map((i) => { const a = -Math.PI / 2 + i * Math.PI * 2 / 3; return (cx + Math.cos(a) * rr).toFixed(1) + "," + (cy + Math.sin(a) * rr).toFixed(1); }).join(" ");
  const inner = (name, x, y, k, cls) => '<g class="' + cls + '" transform="translate(' + x + " " + y + ") scale(" + k + ')">' + (P[name] || "") + "</g>";
  BT.signSvg = function (kind, icon) {
    let b = "";
    if (kind === "cam") b = '<circle class="s-face" cx="50" cy="50" r="50"/><circle class="s-red" cx="50" cy="50" r="46"/><circle class="s-face" cx="50" cy="50" r="35"/>' +
      (icon ? '<g style="color:var(--bt-ink)">' + inner(icon, 27, 27, .46, "s-on-face") + "</g>" : "") + '<rect class="s-red" x="10" y="44.5" width="80" height="11" rx="2" transform="rotate(-45 50 50)"/>';
    else if (kind === "tamgiac") b = '<polygon class="s-face" points="' + tri(50, 60, 56) + '" stroke-linejoin="round" style="stroke:var(--bt-sign-face);stroke-width:10"/><polygon class="s-red" points="' + tri(50, 60, 48) + '" stroke-linejoin="round" style="stroke:var(--bt-sign-red);stroke-width:8"/><polygon class="s-yel" points="' + tri(50, 60, 33) + '" stroke-linejoin="round" style="stroke:var(--bt-sign-yel);stroke-width:4"/>' +
      (icon ? '<g style="color:var(--bt-ink)">' + inner(icon, 35, 47, .3, "s-on-yel") + "</g>" : "");
    else if (kind === "vuong") b = '<rect class="s-face" x="0" y="0" width="100" height="100" rx="14"/><rect class="s-blue" x="5" y="5" width="90" height="90" rx="10"/>' +
      (icon ? '<g style="color:var(--bt-sign-face)">' + inner(icon, 20, 20, .6, "s-on-blue") + "</g>" : "");
    else if (kind === "dia") b = '<circle class="s-face" cx="50" cy="50" r="50"/>' + (icon ? '<g style="color:var(--bt-ink)">' + inner(icon, 21, 21, .58, "s-on-face") + "</g>" : "");
    else b = '<circle class="s-face" cx="50" cy="50" r="50"/><circle class="s-blue" cx="50" cy="50" r="46"/>' +
      (icon ? '<g style="color:var(--bt-sign-face)">' + inner(icon, 22, 22, .56, "s-on-blue") + "</g>" : "");
    return '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">' + b + "</svg>";
  };
  BT.SIGNS = ["cam", "tron", "tamgiac", "vuong", "dia"];
  /* gắn một hình vào host: x, y = tâm; size = cạnh khung 100 → px */
  BT.icon = function (host, name, o) {
    o = o || {}; const sz = o.size || 200;
    const e = CK.el(host, "left:" + ((o.x || 0) - sz / 2) + "px;top:" + ((o.y || 0) - sz / 2) + "px;width:" + sz + "px;height:" + sz + "px;" + (o.css || ""), "bt-svg bt-ic" + (o.cls ? " " + o.cls : ""));
    e.innerHTML = BT.iconSvg(name); return e;
  };
  BT.sign = function (host, kind, icon, o) {
    o = o || {}; const sz = o.size || 300;
    const e = CK.el(host, "left:" + ((o.x || 0) - sz / 2) + "px;top:" + ((o.y || 0) - sz / 2) + "px;width:" + sz + "px;height:" + sz + "px;" + (o.css || ""), "bt-svg bt-sg");
    e.innerHTML = BT.signSvg(BT.SIGNS.indexOf(kind) >= 0 ? kind : "tron", icon && P[icon] ? icon : (icon === "" ? "" : "nguoi")); return e;
  };
  BT.iconName = function (v, fb) { return P[v] ? v : fb; };
  /* «tron:giot; tamgiac:tre-em» → [{kind, icon}] (biển:hình; thiếu biển thì «tron») */
  BT.specs = function (v) {
    return CK.list(v || "").map((x) => { const p = String(x).split(":").map((y) => y.trim());
      return p.length > 1 ? { kind: BT.SIGNS.indexOf(p[0]) >= 0 ? p[0] : "tron", icon: P[p[1]] ? p[1] : "nguoi" } : (BT.SIGNS.indexOf(p[0]) >= 0 ? { kind: p[0], icon: "nguoi" } : { kind: "tron", icon: P[p[0]] ? p[0] : "nguoi" }); });
  };

  /* ---------- chuyển động ---------- */
  /* hình biểu tượng «đặt vào»: xoay một phần tư vòng + phóng từ nhỏ, dừng gọn (không nảy – năng lượng 2) */
  BT.pop = function (s, els, t, o) {
    o = o || {};
    s.tl.fromTo(els, { scale: o.from == null ? 0.3 : o.from, rotation: o.rot == null ? -40 : o.rot, opacity: 0, transformOrigin: "50% 50%" },
      { scale: 1, rotation: 0, opacity: 1, duration: o.dur || 0.5, ease: "expo.out", stagger: o.stagger || 0.12 }, t);
  };
  /* chữ chính: dựng bằng CK.text, vừa hộp bằng CK.fitBox, bố cục lại khi phông nạp xong */
  BT.text = function (s, el, raw, o) {
    o = o || {}; if (!raw) { el.style.display = "none"; return []; }
    CK.text(el, raw, "line");
    const fit = () => CK.fitBox(el, { w: o.w || 900, h: o.h || 400, min: o.min || 64, start: o.start || 150, pref: o.pref });
    let units = fit();
    CK.ready(s, function () { units = fit(); }, { fonts: ['900 120px "BT Hinh"', '800 80px "BT Hinh"', '600 40px "BT Chu"'] });
    return el.querySelectorAll(".ck-m-line > .ck-u").length ? Array.from(el.querySelectorAll(".ck-m-line > .ck-u")) : units;
  };
  BT.lines = function (el) { return Array.from(el.querySelectorAll(".ck-m-line > .ck-u")); };
  /* người đi bộ: hình SVG có hai chân / hai tay đung đưa, đi từ x0 tới x1 trong [t0, t1] */
  BT.walker = function (s, host, o) {
    o = o || {}; const h = o.h || 200, dir = o.dir || 1;
    const e = CK.el(host, "left:" + (o.x0 - h / 2) + "px;top:" + (o.y - h) + "px;width:" + h + "px;height:" + h + "px;" + (dir < 0 ? "" : ""), "bt-svg bt-ic" + (o.cls ? " " + o.cls : ""));
    e.innerHTML = '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><g transform="' + (dir < 0 ? "translate(100 0) scale(-1 1)" : "") + '">' +
      '<g class="w-l2"><rect x="44" y="56" width="12" height="40" rx="6" fill="currentColor"/></g><g class="w-a2"><rect x="46" y="29" width="10" height="30" rx="5" fill="currentColor"/></g>' +
      '<circle cx="54" cy="12" r="11" fill="currentColor"/><rect x="41" y="25" width="21" height="36" rx="10" transform="rotate(8 51 43)" fill="currentColor"/>' +
      '<g class="w-l1"><rect x="44" y="56" width="12" height="40" rx="6" fill="currentColor"/></g><g class="w-a1"><rect x="46" y="29" width="10" height="30" rx="5" fill="currentColor"/></g></g></svg>';
    const g = (q) => e.querySelector(q), t0 = o.t0 || 0, t1 = o.t1 == null ? s.D : o.t1, dur = Math.max(0.3, t1 - t0);
    const step = o.step || 0.5, n = Math.max(1, Math.round(dur / step));
    const sw = (el, a, ox, oy) => s.tl.fromTo(el, { rotation: a, svgOrigin: ox + " " + oy }, { rotation: -a, svgOrigin: ox + " " + oy, duration: step, ease: "sine.inOut", repeat: n - 1, yoyo: true }, t0);
    sw(g(".w-l1"), 26, 50, 58); sw(g(".w-l2"), -26, 50, 58); sw(g(".w-a1"), -34, 51, 31); sw(g(".w-a2"), 34, 51, 31);
    s.tl.fromTo(e, { x: 0 }, { x: o.x1 - o.x0, duration: dur, ease: "none" }, t0);
    return e;
  };
  /* dấu chân dọc một đường (mảng điểm) hiện lần lượt */
  BT.footprints = function (s, host, pts, t0, o) {
    o = o || {}; const sz = o.size || 34, col = o.color || "var(--bt-ink)", out = [];
    pts.forEach((p, i) => {
      const side = i % 2 ? 1 : -1, a = p[2] || 0, nx = Math.cos(a) * side * sz * .35, ny = Math.sin(a) * side * sz * .35;
      const e = CK.el(host, "left:" + (p[0] + nx - sz / 2) + "px;top:" + (p[1] + ny - sz / 2) + "px;width:" + sz + "px;height:" + sz + "px;transform:rotate(" + (a * 180 / Math.PI + 90) + "deg)", "bt-svg");
      e.style.zIndex = o.z || 4;
      e.innerHTML = '<svg viewBox="0 0 100 100"><g style="fill:' + col + '"><ellipse cx="50" cy="36" rx="22" ry="32"/><ellipse cx="50" cy="84" rx="17" ry="15"/></g></svg>';
      s.tl.fromTo(e, { opacity: 0 }, { opacity: o.op || 1, duration: 0.08 }, t0 + i * (o.gap || 0.22));
      out.push(e);
    });
    return out;
  };
  /* số đếm lên theo đúng cách viết Việt */
  BT.count = function (s, el, v, t, dur) { if (!v) { el.style.display = "none"; return; } CK.countTo(s.tl, el, v, t, { dur: dur || 1.4 }); };

  /* ---------- ảnh ghép ô hoạ tiết: một số ô của lưới 180 px trên ảnh là ô hoạ tiết màu chương ---------- */
  BT.mosaic = function (s, host, o) {
    o = o || {}; const hue = BT.hue(o.hue, "la"), T = BT.tones(host, hue), seed = o.seed || 21;
    const r = CK.rng(seed), cols = Math.ceil((o.w || 1080) / S), rows = Math.ceil((o.h || 1920) / S), tiles = [];
    const keep = o.keep || function () { return true; };
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const x = i * S, y = j * S, edge = Math.min(i, cols - 1 - i, j, rows - 1 - j);
      const p = edge === 0 ? (o.pEdge == null ? 0.42 : o.pEdge) : edge === 1 ? (o.pIn == null ? 0.12 : o.pIn) : 0;
      if (r() > p || !keep(x, y)) continue;
      const cv = CK.el(host, "left:" + x + "px;top:" + y + "px;width:" + S + "px;height:" + S + "px", "bt-row", "canvas");
      cv.width = S; cv.height = S;
      const c = cv.getContext("2d"), pick = () => T[1 + Math.floor(r() * 4)];
      let a = pick(), b = pick(), g = 0; while (b === a && g++ < 9) b = pick();
      motif(c, MOTIFS[Math.floor(r() * MOTIFS.length)], 0, 0, S, a, b, T[Math.floor(r() * 5)], r);
      tiles.push({ el: cv, i: i, j: j });
    }
    return tiles;
  };

  /* ---------- chuyển cảnh riêng ---------- */
  /* bt-hang: các dải ngang (cao một ô) của cảnh mới trượt vào xen kẽ trái / phải */
  CK.enters["bt-hang"] = function (s, st) {
    const n = Math.ceil(1920 / S), pr = { p: 0 };
    const paint = () => {
      let d = "";
      for (let j = 0; j < n; j++) {
        const k = Math.max(0, Math.min(1, (pr.p * 1.6) - (j % 4) * 0.12)), e = 1 - Math.pow(1 - k, 3), w = (1080 * e).toFixed(1), y = j * S;
        d += j % 2 ? "M" + (1080 - w) + " " + y + "H1080V" + (y + S + 1) + "H" + (1080 - w) + "Z" : "M0 " + y + "H" + w + "V" + (y + S + 1) + "H0Z";
      }
      st.style.clipPath = pr.p >= 1 ? "none" : "path('" + d + "')";
    };
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: s.pre, ease: "none", onUpdate: paint, onStart: paint }, 0);
    paint();
  };
  /* bt-o: lưới ô tròn nở dần theo đường chéo cho tới khi phủ kín */
  CK.enters["bt-o"] = function (s, st) {
    const cols = Math.ceil(1080 / S), rows = Math.ceil(1920 / S), pr = { p: 0 };
    const paint = () => {
      if (pr.p >= 1) { st.style.clipPath = "none"; return; }
      let d = "";
      for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
        const dl = ((i + j) / (cols + rows)) * 0.5, k = Math.max(0, Math.min(1, (pr.p - dl) / 0.5)), rr = S * 0.75 * (1 - Math.pow(1 - k, 3));
        if (rr < 0.5) continue;
        const cx = i * S + S / 2, cy = j * S + S / 2;
        d += "M" + (cx - rr).toFixed(1) + " " + cy + "a" + rr.toFixed(1) + " " + rr.toFixed(1) + " 0 1 0 " + (2 * rr).toFixed(1) + " 0a" + rr.toFixed(1) + " " + rr.toFixed(1) + " 0 1 0 " + (-2 * rr).toFixed(1) + " 0Z";
      }
      st.style.clipPath = "path('" + (d || "M0 0Z") + "')";
    };
    s.tl.fromTo(pr, { p: 0 }, { p: 1, duration: s.pre, ease: "none", onUpdate: paint, onStart: paint }, 0);
    paint();
  };
})();
