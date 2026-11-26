/* Cutkit Looks – HIỆU ỨNG ĐẶT XUỐNG có tên (fx-library-plan bước 2.2; looks/_kit/fx/landing.json).
   Nạp SAU kit.js. Chỉ THÊM vào CK (không ghi đè khoá đã có). Chỉ là tween transform / opacity trên một phần tử bất kỳ
   (nhãn, ô ảnh, thẻ) – không màu, không phông riêng; thứ duy nhất tự vẽ là cây ghim (màu --ck-accent / --ck-paper / --ck-ink).
   Tất định: không ngẫu nhiên, không hẹn giờ; mọi thứ là hàm của thời gian timeline.

     CK.land(s, el, id, o) → giây kết thúc chuyển động (phần tử cuối).
       s  = đối tượng cảnh của CK.scene (hoặc chính timeline)   el = phần tử / danh sách phần tử
       o.at = giây tính từ lúc cảnh «vào xong» (s.at) · o.t = giây tuyệt đối trên timeline (thắng o.at)
       o.stagger = giây giữa các phần tử · o.rot = góc nghỉ (số hoặc mảng theo thứ tự; bỏ trống: data-r của phần tử, rồi 0)
     CK.landings[id] = { energy(o) → 1..3, run(tl, el, t, o, i, ctx) → giây kết thúc }
     CK.landEnergy(id, o) – năng lượng THẬT theo tuỳ chọn (rung / phanh / nảy = 3, để film_check chặn ở phong cách êm).
     CK.applyLanding(s, id, o) – cho film.json `"fx": {"land": "<id>"}` (bộ dựng → biến fxLand): áp lên [data-land] của cảnh,
       không có thì lên ô ảnh không phủ khung (.ck-photo:not(.ck-full)) với nem-anh / ghim / truot-vao. Tween cũ của CHÍNH phần tử
       bị thay, giữ thời điểm bắt đầu. Trả về số phần tử đã áp. Cảnh tự diễn hoạt ảnh của nó thì cảnh thắng (không có đích → 0).

   Gốc (fx-from-styles.md): dong-dau = nong-san NS.press + mực đậm lúc chạm của nhat-ky NK.thunk · dan-nhan = dán: chung của
   cong-thuc CT.hang / thu-cung; treo: trung-thu TT.drop + nong-san NS.swing · ghim = nha-pho vi-tri.html:92 (bóng) + nhat-ky NK.pin /
   NK.pinDrop · nem-anh = nhat-ky NK.drop + bóng chạm của ngay-vui NV.lay + chia bài của thiep-mung ba-thiep · truot-vao = nong-san
   NS.slide + phanh của xe-may XM.brake + nghiêng về của hoi-dap HD.lift. */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = CK.W || 1080, H = CK.H || 1920;
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const pick = (v, i, d) => (Array.isArray(v) ? (v.length ? v[i % v.length] : d) : (v == null ? d : v));
  const num = (v, d) => { const n = Number(v); return v == null || v === "" || !isFinite(n) ? d : n; };
  const restRot = (el, o, i) => (o.rot != null ? num(pick(o.rot, i, 0), 0) : num(el.dataset && el.dataset.r, 0));
  const cssOf = (el) => ((el.ownerDocument && el.ownerDocument.defaultView) || window).getComputedStyle(el);
  /* hộp của phần tử trong khung cảnh (px khung 1080×1920), KHÔNG tính transform đang có */
  const boxInRoot = function (el, root) {
    let x = 0, y = 0, n = el, g = 32;
    while (n && n !== root && g-- > 0) { x += n.offsetLeft || 0; y += n.offsetTop || 0; n = n.offsetParent; }
    if (n === root) return { x: x, y: y, w: el.offsetWidth, h: el.offsetHeight };
    const a = el.getBoundingClientRect(), b = root ? root.getBoundingClientRect() : { left: 0, top: 0, width: W };
    const k = root && root.offsetWidth ? b.width / root.offsetWidth : 1;
    return { x: (a.left - b.left) / k, y: (a.top - b.top) / k, w: el.offsetWidth, h: el.offsetHeight };
  };
  const rootOf = (el) => (el.closest && (el.closest("[data-composition-id]") || el.closest(".ck-stage"))) || el.ownerDocument.body;
  /* bóng đổ trung tính: --ck-shadow nếu phong cách có (rgb/rgba/hex), không thì đen trong suốt */
  const shadowRgb = function (el) {
    const v = cssOf(el).getPropertyValue("--ck-shadow").trim(); let m = v.match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/);
    if (m) return [m[1], m[2], m[3]].join(",");
    m = v.replace(/^#/, "").match(/^([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i);
    return m ? [1, 2, 3].map((j) => parseInt(m[j], 16)).join(",") : "0,0,0";
  };
  const hasOwnShadow = (el) => { const b = cssOf(el).boxShadow; return b && b !== "none"; };

  const L = {};

  /* ĐÓNG DẤU – từ to (đang ở trên không) ép xuống, xoắn về góc nghỉ; mực chỉ đậm hẳn lúc chạm, rồi lún MỘT nhịp nhỏ (0,965 → 1).
     o: from (cỡ đầu, 1.6) · twist (độ, 8) · dur (0.2) · ink (độ đậm khi còn trên không, 0.55) · sink (0.965) · origin
        · steps (số nấc – kiểu stop-motion) · shake (px rung lúc chạm – NĂNG LƯỢNG 3). Trả về lúc lún xong; lúc chạm = t + dur. */
  L["dong-dau"] = {
    energy: (o) => (o && o.shake ? 3 : 2),
    run: function (tl, el, t, o, i) {
      const r = restRot(el, o, i), d = num(o.dur, 0.2), tw = num(o.twist, 8) * (i % 2 ? -1 : 1), sink = num(o.sink, 0.965);
      const ease = o.steps ? "steps(" + (o.steps | 0) + ")" : "power3.in";
      tl.fromTo(el, { opacity: 0, scale: num(o.from, 1.6), rotation: r - tw, transformOrigin: o.origin || "50% 50%" },
        { opacity: num(o.ink, 0.55), scale: sink, rotation: r, duration: d, ease: ease }, t);
      tl.set(el, { opacity: 1 }, t + d);
      tl.fromTo(el, { scale: sink }, { scale: 1, duration: 0.34, ease: "power2.out", immediateRender: false }, t + d);
      if (o.shake) tl.fromTo(el, { x: -num(o.shake, 10) }, { x: 0, duration: 0.3, ease: "elastic.out(1.2, 0.3)", immediateRender: false }, t + d);
      return t + d + 0.34;
    },
  };

  /* DÁN NHÃN / THẺ TREO.
     Dán (mặc định): nhãn hơi nhấc lên khỏi mặt (to 1.1, lệch góc, lệch chỗ) rồi áp xuống từ một góc và nằm phẳng – không nảy.
       o: from (1.1) · tilt (độ lệch thêm, 7) · dx / dy (px, −26 / −34) · dur (0.34) · origin (góc chạm trước, "0% 0%")
     Treo (o.hang = true): thẻ hạ xuống trên dây rồi đung đưa tắt dần (+a → −0,42a → +0,16a → 0), xoay quanh điểm treo.
       o: drop (px rơi, 240) · amp (độ, 12) · slow (hệ số chậm, 1) · pivot (điểm treo, "50% 0%"; vd "50% -300px" cho dây dài) */
  L["dan-nhan"] = {
    energy: (o) => (o && o.hang ? 2 : 1),
    run: function (tl, el, t, o, i) {
      const r = restRot(el, o, i);
      if (o.hang) {
        const dd = num(o.dur, 0.62), a = num(o.amp, 12) * (i % 2 ? -1 : 1), k = num(o.slow, 1), org = o.pivot || "50% 0%";
        tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.1, ease: "none" }, t);
        tl.fromTo(el, { y: -num(o.drop, 240) }, { y: 0, duration: dd, ease: "power3.out" }, t);
        const t1 = t + dd * 0.4;                 /* đung đưa bắt đầu khi thẻ còn đang hạ (TT.drop: +0,25 s) */
        tl.fromTo(el, { rotation: r + a, transformOrigin: org }, { rotation: r - a * 0.42, duration: 0.62 * k, ease: "sine.inOut" }, t1);
        tl.fromTo(el, { rotation: r - a * 0.42 }, { rotation: r + a * 0.16, duration: 0.56 * k, ease: "sine.inOut", immediateRender: false }, t1 + 0.62 * k);
        tl.fromTo(el, { rotation: r + a * 0.16 }, { rotation: r, duration: 0.5 * k, ease: "sine.inOut", immediateRender: false }, t1 + 1.18 * k);
        return t1 + 1.68 * k;
      }
      const d = num(o.dur, 0.34), sg = i % 2 ? -1 : 1, tilt = num(o.tilt, 7) * sg;
      tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.08, ease: "none" }, t);
      tl.fromTo(el, { scale: num(o.from, 1.1), rotation: r + tilt, x: num(o.dx, -26) * sg, y: num(o.dy, -34), transformOrigin: o.origin || (sg > 0 ? "0% 0%" : "100% 0%") },
        { scale: 1, rotation: r, x: 0, y: 0, duration: d, ease: "power2.out" }, t);
      return t + d;
    },
  };

  /* GHIM – một cây ghim rơi xuống tấm ảnh / thẻ (el), bóng tụ lại đúng lúc chạm, tấm ảnh khẽ nhún một lần. Ghim do hiệu ứng tự dựng
     (màu --ck-accent, ánh --ck-paper) – hoặc el chính là cây ghim (o.self = true / class .ck-pin). Không nảy.
     o: shape ("tack" ghim bấm nhìn từ trên – mặc định · "marker" ghim bản đồ, mũi chạm đúng điểm) · px / py (% vị trí trên el, 50 / 7;
        marker: 50 / 50) · size (px, theo cạnh ngắn của el: ghim bấm 13 % – 56…120, marker 17 % – 60…140) · drop (px rơi của marker, 620) · dur (0.26) · nudge (độ nhún của
        tấm ảnh, 1.2; 0 = không) · color (biến CSS, "var(--ck-accent)") */
  const SVGNS = "http://www.w3.org/2000/svg";
  const mk = (doc, tag, at, host) => { const e = doc.createElementNS(SVGNS, tag); Object.keys(at).forEach((k) => e.setAttribute(k, at[k])); if (host) host.appendChild(e); return e; };
  CK.landPin = CK.landPin || function (host, size, o) {
    o = o || {}; const doc = host.ownerDocument, marker = o.shape === "marker", col = o.color || "var(--ck-accent, #c0392b)";
    const w = doc.createElement("div"); w.className = "ck-pin ck-pin-" + (marker ? "marker" : "tack"); w.setAttribute("data-layout-ignore", "");
    const ph = marker ? size * 4 / 3 : size;
    w.style.cssText = "position:absolute;pointer-events:none;z-index:6;width:" + size + "px;height:" + ph + "px;margin-left:" + (-size / 2) + "px;margin-top:" + (marker ? -ph : -size / 2) + "px";
    const sh = doc.createElement("div"); sh.className = "ck-pin-sh";
    sh.style.cssText = marker
      ? "position:absolute;left:12%;right:12%;bottom:" + (-size * 0.1) + "px;height:" + (size * 0.22) + "px;border-radius:50%;background:rgba(" + o.shadow + ",.34);filter:blur(" + (size * 0.05) + "px)"
      : "position:absolute;left:6%;top:6%;width:88%;height:88%;border-radius:50%;background:rgba(" + o.shadow + ",.38);filter:blur(" + (size * 0.06) + "px)";
    w.appendChild(sh);
    const svg = mk(doc, "svg", { viewBox: marker ? "0 0 60 80" : "0 0 60 60", width: "100%", height: "100%", style: "position:absolute;left:0;top:0;overflow:visible;display:block" }, w);
    if (marker) {
      mk(doc, "path", { d: "M30 77 C30 77 5 46 5 29 A25 25 0 1 1 55 29 C55 46 30 77 30 77 Z", style: "fill:" + col }, svg);
      mk(doc, "circle", { cx: 30, cy: 29, r: 9.5, style: "fill:var(--ck-paper, #fff)" }, svg);
    } else {
      mk(doc, "circle", { cx: 30, cy: 30, r: 27, style: "fill:" + col }, svg);
      mk(doc, "circle", { cx: 30, cy: 30, r: 27, style: "fill:none;stroke:var(--ck-ink, #000);stroke-opacity:.22;stroke-width:2.5" }, svg);
      mk(doc, "circle", { cx: 30, cy: 30, r: 15, style: "fill:var(--ck-ink, #000);fill-opacity:.16" }, svg);
      mk(doc, "ellipse", { cx: 22, cy: 21, rx: 8, ry: 5.5, transform: "rotate(-30 22 21)", style: "fill:var(--ck-paper, #fff);fill-opacity:.6" }, svg);
    }
    w._sh = sh; host.appendChild(w); return w;
  };
  L.ghim = {
    energy: () => 2,
    run: function (tl, el, t, o, i, ctx) {
      const self = o.self || (el.classList && el.classList.contains("ck-pin")), d = num(o.dur, 0.26);
      let pin = el;
      if (!self) {
        const marker = o.shape === "marker", bw = el.offsetWidth || 400, bh = el.offsetHeight || 400;
        const size = num(o.size, marker ? Math.max(60, Math.min(140, Math.min(bw, bh) * 0.17)) : Math.max(56, Math.min(120, Math.min(bw, bh) * 0.13)));
        const clip = cssOf(el).overflow !== "visible";
        const px = num(pick(o.px, i, marker ? 50 : 50), 50) / 100, py = num(pick(o.py, i, marker ? 50 : 7), 7) / 100;
        /* ô ảnh cắt tràn (overflow hidden) thì ghim đặt cạnh ô, cùng lớp cha – vẫn theo góc nghỉ của ô */
        const host = clip ? el.parentNode : el;
        if (clip && cssOf(host).position === "static") host.style.position = "relative";
        pin = CK.landPin(host, size, { shape: o.shape, color: o.color, shadow: shadowRgb(el) });
        if (clip) {
          const r = restRot(el, o, i) * Math.PI / 180, cx = el.offsetLeft + bw / 2, cy = el.offsetTop + bh / 2, ax = (px - 0.5) * bw, ay = (py - 0.5) * bh;
          pin.style.left = (cx + ax * Math.cos(r) - ay * Math.sin(r)).toFixed(1) + "px"; pin.style.top = (cy + ax * Math.sin(r) + ay * Math.cos(r)).toFixed(1) + "px";
          if (host === el.parentNode && el.nextSibling) host.insertBefore(pin, el.nextSibling);
        } else { pin.style.left = (px * 100) + "%"; pin.style.top = (py * 100) + "%"; }
        if (ctx) ctx.made.push(pin);
      }
      const sh = pin._sh || pin.querySelector(".ck-pin-sh");
      if (o.shape === "marker") {
        tl.fromTo(pin, { opacity: 0 }, { opacity: 1, duration: 0.08, ease: "none" }, t);
        tl.fromTo(pin, { y: -num(o.drop, 620) }, { y: 0, duration: d + 0.04, ease: "power2.in" }, t);
        if (sh) tl.fromTo(sh, { scale: 0.2, opacity: 0, y: num(o.drop, 620) }, { scale: 1, opacity: 1, y: 0, duration: d + 0.04, ease: "power2.in" }, t);
        tl.fromTo(pin, { scaleY: 0.86, scaleX: 1.08, transformOrigin: "50% 100%" }, { scaleY: 1, scaleX: 1, duration: 0.28, ease: "power2.out", immediateRender: false }, t + d + 0.04);
      } else {                                   /* ghim bấm: từ phía người xem ấn xuống – to → đúng cỡ, bóng lệch xa → sát chân */
        tl.fromTo(pin, { opacity: 0 }, { opacity: 1, duration: 0.06, ease: "none" }, t);
        tl.fromTo(pin, { scale: num(o.from, 2.3), y: -40, rotation: -14 }, { scale: 1, y: 0, rotation: 0, duration: d, ease: "power3.in" }, t);
        if (sh) tl.fromTo(sh, { x: 34, y: 46, opacity: 0, scale: 1.3 }, { x: 3, y: 5, opacity: 1, scale: 1, duration: d, ease: "power3.in" }, t);
      }
      const hit = t + d + (o.shape === "marker" ? 0.04 : 0), nd = num(o.nudge, 1.2);
      if (!self && nd) {
        const r = restRot(el, o, i);
        tl.fromTo(el, { rotation: r + nd * (i % 2 ? -1 : 1), scale: 1.012 }, { rotation: r, scale: 1, duration: 0.36, ease: "power2.out", immediateRender: false }, hit);
      }
      return hit + 0.36;
    },
  };

  /* NÉM ẢNH LÊN BÀN – tấm ảnh / thẻ bay vào từ một phía, xoay, và nằm xuống ở góc nghỉ; bóng đổ từ xa – mờ thành sát – đậm đúng lúc
     chạm mặt (chỉ khi phần tử chưa có bóng riêng). Nhiều tấm: chia bài – luân phiên trái / phải, so le. Không nảy.
     o: side ("left" | "right" | "top" | "bottom" | mảng; mặc định luân phiên phải / trái) · dist (px, 640) · dy (px lệch dọc, 170) · dr (độ xoay
        thêm, 12) · from (cỡ đầu, 1.08) · dur (0.7) · ease ("power3.out") · fade (false = không hiện dần – đến từ ngoài khung) · shadow (false = không
        bóng) · stagger (0.18) · steps (số nấc) */
  L["nem-anh"] = {
    energy: () => 2,
    run: function (tl, el, t, o, i) {
      const r = restRot(el, o, i), d = num(o.dur, 0.7), side = pick(o.side, i, i % 2 ? "left" : "right");
      const sg = side === "left" || side === "top" ? -1 : 1, dist = num(o.dist, 640), dy = num(o.dy, 170), dr = num(o.dr, 12);
      const a = { rotation: r + dr * sg, scale: num(o.from, 1.08), x: 0, y: 0 }, b = { rotation: r, scale: 1, x: 0, y: 0, duration: d, ease: o.steps ? "steps(" + (o.steps | 0) + ")" : (o.ease || "power3.out") };
      if (side === "top" || side === "bottom") { a.y = dist * sg * 1.6; a.x = dy * -sg * 0.5; } else { a.x = dist * sg; a.y = dy; }
      if (o.fade !== false) tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.1, ease: "none" }, t);
      tl.fromTo(el, a, b, t);
      if (o.shadow !== false && !hasOwnShadow(el)) {
        const c = shadowRgb(el), k = Math.max(0.6, Math.min(1.6, (el.offsetWidth || 600) / 600));
        const far = "0px " + Math.round(70 * k) + "px " + Math.round(90 * k) + "px rgba(" + c + ",0.08), 0px 6px 10px rgba(" + c + ",0.03)";
        const near = "0px " + Math.round(16 * k) + "px " + Math.round(30 * k) + "px rgba(" + c + ",0.26), 0px 2px 5px rgba(" + c + ",0.18)";
        tl.fromTo(el, { boxShadow: far }, { boxShadow: near, duration: d, ease: "power2.in" }, t);
      }
      return t + d;
    },
  };

  /* TRƯỢT VÀO – khối trượt vào từ một mép và dừng hẳn (không mờ). Mặc định đến từ NGOÀI mép khung (đo chỗ của khối); khối nằm trong một
     khung cắt (cha overflow hidden, không phải sân khấu) thì trượt từ sau mép khung cắt (theo % cỡ chính nó).
     o: from ("left" | "right" | "top" | "bottom" | mảng; "left") · dist (px; hoặc "self" = 104 % cỡ khối) · dur (0.7) · ease ("power3.out")
        · tilt (độ nghiêng lúc đến, nằm thẳng khi dừng; 0) · steps (số nấc) · brake (px chạy quá đích rồi lùi về – NĂNG LƯỢNG 3) · stagger (0.12) */
  L["truot-vao"] = {
    energy: (o) => (o && o.brake ? 3 : 1),
    run: function (tl, el, t, o, i) {
      const f = pick(o.from, i, "left"), horiz = f === "left" || f === "right", sg = f === "left" || f === "top" ? -1 : 1, r = restRot(el, o, i);
      const d = num(o.dur, 0.7), ease = o.steps ? "steps(" + (o.steps | 0) + ")" : (o.ease || "power3.out");
      const par = el.parentNode, pcs = par && par.nodeType === 1 ? cssOf(par) : null;
      const masked = o.dist === "self" || (o.dist == null && pcs && pcs.overflow !== "visible" && !(par.classList.contains("ck-stage") || par.hasAttribute("data-composition-id")));
      const a = { rotation: r + num(o.tilt, 0) * -sg }, b = { rotation: r, duration: d, ease: ease };
      let key = horiz ? "x" : "y", far;
      if (masked) { key = horiz ? "xPercent" : "yPercent"; far = 104 * sg; }
      else if (o.dist != null) far = num(o.dist, 600) * sg;
      else {
        const bx = boxInRoot(el, rootOf(el)), m = 40;
        far = horiz ? (sg < 0 ? -(bx.x + bx.w + m) : (W - bx.x + m)) : (sg < 0 ? -(bx.y + bx.h + m) : (H - bx.y + m));
      }
      a[key] = far;
      const over = o.brake ? num(o.brake, 14) * -sg : 0;
      if (over && !masked) {
        b[key] = over; b.duration = d * 0.7; b.ease = "power4.out";
        tl.fromTo(el, a, b, t);
        const c = {}; c[key] = over; const e = { duration: d * 0.3, ease: "power2.inOut", immediateRender: false }; e[key] = 0;
        tl.fromTo(el, c, e, t + d * 0.7);
      } else { b[key] = 0; tl.fromTo(el, a, b, t); }
      return t + d;
    },
  };

  CK.landings = CK.landings || {};
  Object.keys(L).forEach((k) => { if (!CK.landings[k]) CK.landings[k] = L[k]; });

  CK.landEnergy = CK.landEnergy || function (id, o) { const f = CK.landings[id]; return f ? f.energy(o || {}) : 0; };

  const STAG = { "nem-anh": 0.18, "dong-dau": 0.14, "dan-nhan": 0.14, ghim: 0.22, "truot-vao": 0.12 };
  CK.land = CK.land || function (s, els, id, o) {
    o = o || {}; const fx = CK.landings[id]; els = arr(els).filter(Boolean);
    const tl = s && s.tl ? s.tl : s;
    let t = o.t != null ? num(o.t, 0) : (s && s.at ? s.at(num(o.at, 0.2)) : num(o.at, 0));
    if (!fx || !tl || !els.length) return t;
    const st = num(o.stagger, STAG[id] || 0.12), ctx = { made: [] };
    let end = t;
    els.forEach(function (el, i) { end = Math.max(end, fx.run(tl, el, t + i * st, o, i, ctx)); });
    if (s && s.tl) { s._landMade = (s._landMade || []).concat(ctx.made); }
    return end;
  };

  /* film.json "fx": {"land": id} → bộ dựng đưa biến fxLand; gọi SAU fn(s) của cảnh (như applyTextFx). */
  const PHOTO_OK = { "nem-anh": 1, ghim: 1, "truot-vao": 1 };
  /* «tấm ảnh» của cảnh: từ mỗi .ck-photo leo lên tổ tiên CAO NHẤT chỉ chứa đúng một ảnh (khung / viền / nhãn của nó đi cùng);
     tới sân khấu / gốc cảnh mà vẫn một ảnh = ảnh phủ khung → bỏ (không ném cả khung). */
  const photoCards = function (s) {
    const out = [], stop = (n) => !n || n === s.root || n.classList.contains("ck-stage") || n.hasAttribute("data-composition-id");
    s.$$(".ck-photo").forEach(function (p) {
      if (p.closest(".ck-caps")) return;
      let c = p;
      while (!stop(c.parentNode) && c.parentNode.querySelectorAll(".ck-photo").length === 1) c = c.parentNode;
      const full = c.offsetWidth >= W - 2 && c.offsetHeight >= H - 2;
      if (!full && out.indexOf(c) < 0) out.push(c);
    });
    return out;
  };
  CK.applyLanding = CK.applyLanding || function (s, id, o) {
    o = o || {}; const fx = CK.landings[id]; if (!fx || !s || !s.tl) return 0;
    let els = o.sel ? s.$$(o.sel) : s.$$("[data-land]");
    if (!els.length && !o.sel && PHOTO_OK[id]) els = photoCards(s);
    els = els.filter((e) => e.getClientRects().length);
    if (!els.length) return 0;
    const g = (s.root.ownerDocument.defaultView || window).gsap || window.gsap;
    const kids = s.tl.getChildren(true, true, false);
    let first = null;
    els.forEach(function (el) {
      const mine = kids.filter((tw) => tw.targets && tw.targets().indexOf(el) >= 0 && tw.startTime() < s.D * 0.7);
      if (mine.length) { const t0 = Math.min.apply(null, mine.map((tw) => tw.startTime())); first = first == null ? t0 : Math.min(first, t0); }
      mine.forEach((tw) => tw.kill());
      if (g) g.set(el, { clearProps: "transform,opacity,clipPath" });
    });
    const t = first != null ? first : s.at(num(o.at, 0.2));
    const oo = Object.assign({}, o, { t: t });
    if (id === "truot-vao" && oo.from == null && els.length > 1) oo.from = ["left", "right"];   /* nhiều khối: luân phiên hai mép */
    CK.land(s, els, id, oo);
    return els.length;
  };
})();
