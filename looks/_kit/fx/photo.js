/* Cutkit – HIỆU ỨNG ẢNH CÓ TÊN (fx-library-plan bước 2.4; mục fx.json › photo – đề xuất ở _kit/fx/photo.json).
   Nạp SAU kit.js. Chỉ THÊM vào CK (không ghi đè khoá đã có). Tất định: chỉ tween, không onUpdate, không hẹn giờ, không ngẫu nhiên.
   Đích: một ô .ck-photo do bộ dựng đặt vào cảnh (.ck-photo > .ck-cam > img.ck-img | video.ck-vid). Camera của CK.media
   (tween trên .ck-cam) vẫn chạy nguyên; hiệu ứng chỉ chạm ô ảnh, lớp phủ do nó tự tạo, và ảnh bên trong camera (anh-luot).

     CK.photoFx(s, ô, id, tuỳ chọn)  → giây kết thúc. ô = phần tử .ck-photo (hoặc selector trong cảnh).
     CK.applyPhotoFx(s, id, tuỳ chọn) → số ô đã áp. Móc cho film.json `"fx": {"photo": "<id>"}`: gọi SAU khi cảnh dựng xong;
       ô nào cảnh tự diễn hoạt (clip / mờ / trượt trên chính ô hay khung bao nó) hoặc cảnh khai báo data-ck-own-photos thì cảnh thắng – bỏ qua.
     CK.fxPhoto[id](s, P, t, o) – bảng hiệu ứng (P = các phần của ô, xem parts()).

   Luật nhìn (RULES VIS-*): không làm nhoè ảnh bằng filter blur; không «mờ rồi trồi»; chữ trên ảnh luôn đọc được – nếu ô ảnh nằm
   dưới vùng phụ đề hoặc dưới chữ của cảnh thì ảnh KHÔNG bao giờ biến mất: nó chờ dưới một lớp tối (under: "dim") rồi mới mở sáng.
   Màu chỉ từ --ck-*: tấm che / vành / thanh = --ck-accent; lớp tối = --ck-veil (mặc định #0b0b0b như nền .ck-photo); vệt sáng = --ck-paper.

   Gốc:  che-mo   gon/look.js GN.reveal (hai pha, keep, back) + bốn hướng của cong-truong/look.js CT.cover
         sang-len san-tap/look.js K.veil (lớp tối tắt đúng lúc nhắc) + vệt sáng mềm ngay-vui/look.js NV.sweep
         mo-tron  diu-nhe/look.js DN.open (circle() từ tâm khung) + vành nhấn bám mép
         anh-luot ảnh trượt vào có thị sai: cửa sổ mở theo một hướng, ảnh trong camera lướt chậm hơn khung (thanh dẫn như quet-thanh)
         truoc-sau van-de/scenes/hai-cach.html (đa giác clip-path P(0)→P(1) + đường nối trượt, hai tween thường – không onUpdate) */
(function () {
  if (typeof CK === "undefined") return;
  const add = (obj, k, v) => { if (!(k in obj)) obj[k] = v; };
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const docOf = (n) => (n && n.ownerDocument) || document;
  const cssOf = (e) => ((e.ownerDocument && e.ownerDocument.defaultView) || window).getComputedStyle(e);
  const mk = (host, css, cls, tag) => {
    if (CK.el) return CK.el(host, css, cls, tag);
    const e = docOf(host).createElement(tag || "div"); e.setAttribute("data-layout-ignore", "");
    if (cls) e.className = cls; if (css) e.style.cssText = css; if (host) host.appendChild(e); return e;
  };
  const px = (x) => Math.round(x * 10) / 10 + "px";
  const VEIL = "var(--ck-veil, #0b0b0b)";

  /* hộp của phần tử trong toạ độ root (khung 1080 × 1920), tính cả transform đang có */
  const rectIn = function (e, root) {
    const a = e.getBoundingClientRect(), b = root.getBoundingClientRect(), k = root.offsetWidth ? b.width / root.offsetWidth : 1;
    return { x: (a.left - b.left) / k, y: (a.top - b.top) / k, w: a.width / k, h: a.height / k };
  };
  const hit = (a, b) => a.w > 0 && b.w > 0 && a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  /* vùng phụ đề mặc định (cap low: y 1196) – rộng ra hai phía cho phụ đề hai dòng */
  const CAP = { x: 0, y: 1130, w: 1080, h: 360 };

  /* ảnh có phải nằm dưới chữ không → under "dim" (ảnh chờ dưới lớp tối, không bao giờ để trống dưới chữ) */
  const underText = function (s, ph) {
    const r = rectIn(ph, s.root); if (r.w < 2 || r.h < 2) return false;
    const cap = String((s.v && s.v.cap) || "low");
    if (cap !== "off" && hit(r, CAP)) return true;
    const texts = (s._texts || []).concat(s.$$("[data-t]"));
    return texts.some((t) => t && !ph.contains(t) && !t.classList.contains("ck-empty") && t.getClientRects().length && hit(r, rectIn(t, s.root)));
  };

  /* các phần của ô: ph, cam, media, cỡ, tâm khung, đích để clip (ô; ô đã có clip-path riêng – vòm, bo – thì một lớp bọc bên trong) */
  const parts = function (s, ph, o) {
    const cam = ph.querySelector(".ck-cam"), media = ph.querySelector(".ck-img, .ck-vid");
    const w = ph.offsetWidth || 1080, h = ph.offsetHeight || 1920;
    const fx = ph.dataset.fx == null ? 50 : Number(ph.dataset.fx), fy = ph.dataset.fy == null ? 50 : Number(ph.dataset.fy);
    let target = ph;
    const own = cssOf(ph).clipPath;
    if (own && own !== "none") {               /* giữ clip của cảnh (khung vòm…): clip của hiệu ứng nằm trên lớp bọc */
      target = ph.querySelector(":scope > .ck-pfx-layer");
      if (!target) {
        target = docOf(ph).createElement("div"); target.className = "ck-pfx-layer"; target.setAttribute("data-layout-ignore", "");
        target.style.cssText = "position:absolute;inset:0;overflow:hidden";
        while (ph.firstChild) target.appendChild(ph.firstChild);
        ph.appendChild(target);
        ph.style.background = "transparent";      /* nền đen của ô không lộ ra trong lúc lớp bọc đang khép */
      }
    }
    let under = o.under || "auto";
    if (under === "auto") under = underText(s, ph) ? "dim" : "none";
    return { ph, cam, media, w, h, fx, fy, target, under };
  };
  const veilOf = (P, op, z) => mk(P.target, "position:absolute;inset:0;pointer-events:none;z-index:" + (z || 2) + ";background:" + VEIL + ";opacity:" + op, "ck-pfx-veil");

  const REG = {};

  /* ---------- che-mo · Khối che rồi mở ----------
     tấm màu nhấn phủ kín ô theo một hướng, ảnh mở ra sau tấm, tấm rút đi (hoặc nằm lại thành thanh mép: keep 0–1).
     Ô ảnh nằm dưới chữ (under "dim"): không phủ kín cả ô bằng màu nhấn (chữ sáng trên mảng màu lớn khó đọc) – tấm che thành một DẢI dày
     quét qua ô; trước dải ảnh còn tối, sau dải ảnh sáng (lớp tối và dải là MỘT khối trượt – một tween, không bao giờ lệch nhau).
     o: dir right|left|down|up (mặc định right; ô dọc cao → down) · d1 (0.34) · d2 (0.5) · keep · back (rút về phía đã vào) · color
        · band (0.24 – bề dày dải khi dim, phần của ô) · speed (nhân tốc độ) */
  REG["che-mo"] = function (s, P, t, o) {
    const tl = s.tl, dir = o.dir || (P.h > P.w * 1.6 && !P.ph.classList.contains("ck-full") ? "down" : "right"), sp = o.speed || 1;
    const d1 = (o.d1 || 0.34) / sp, d2 = (o.d2 || 0.5) / sp, keep = o.keep || 0, hz = dir === "right" || dir === "left", sc = hz ? "scaleX" : "scaleY";
    if (P.under === "dim") {
      const L = hz ? P.w : P.h, B = Math.max(90, L * (o.band || 0.24)), fwd = dir === "right" || dir === "down";
      const side = (a, b) => (hz ? a : b);
      /* khối dài L + B: [dải B][lớp tối L] theo chiều đi – phía trước dải còn tối, phía sau dải đã sáng */
      const box = mk(P.target, "position:absolute;pointer-events:none;z-index:4;" + side("top:0;bottom:0;width:" + px(L + B), "left:0;right:0;height:" + px(L + B)) +
        ";" + side(fwd ? "right:0" : "left:0", fwd ? "bottom:0" : "top:0"), "ck-pfx-wiper");
      mk(box, "position:absolute;" + side("top:0;bottom:0;width:" + px(B), "left:0;right:0;height:" + px(B)) + ";" +
        side(fwd ? "left:0" : "right:0", fwd ? "top:0" : "bottom:0") + ";background:" + (o.color || "var(--ck-accent)"), "ck-pfx-band");
      mk(box, "position:absolute;" + side("top:0;bottom:0;width:" + px(L), "left:0;right:0;height:" + px(L)) + ";" +
        side(fwd ? "right:0" : "left:0", fwd ? "bottom:0" : "top:0") + ";background:" + VEIL + ";opacity:" + (o.dim == null ? 0.6 : o.dim), "ck-pfx-veil");
      /* đi tới: khối neo mép xa của ô, lúc đầu dải nằm ngoài mép gần (lệch 0 = lớp tối phủ ô, dải ở [−B, 0]); cuối: lệch L + B → ra hết */
      const k = hz ? "x" : "y", a0 = {}, a1 = { duration: d1 + d2, ease: "power2.inOut" };
      a0[k] = 0; a1[k] = fwd ? L + B : -(L + B);
      tl.fromTo(box, a0, a1, t);
      return t + d1 + d2;
    }
    const NEAR = { right: "0% 50%", left: "100% 50%", down: "50% 0%", up: "50% 100%" }, FAR = { right: "100% 50%", left: "0% 50%", down: "50% 100%", up: "50% 0%" };
    const HIDE = { right: "inset(0% 100% 0% 0%)", left: "inset(0% 0% 0% 100%)", down: "inset(0% 0% 100% 0%)", up: "inset(100% 0% 0% 0%)" };
    const cover = mk(P.target, "position:absolute;inset:0;pointer-events:none;z-index:4;background:" + (o.color || "var(--ck-accent)"), "ck-pfx-cover");
    const a = { transformOrigin: NEAR[dir] }, b = { duration: d1, ease: "power2.in" }; a[sc] = 0; b[sc] = 1;
    tl.fromTo(cover, a, b, t);
    tl.fromTo(P.target, { clipPath: HIDE[dir] }, { clipPath: "inset(0% 0% 0% 0%)", duration: d1, ease: "power2.in" }, t);
    const c = { transformOrigin: o.back ? NEAR[dir] : FAR[dir] }, e = { duration: d2, ease: "power3.out", immediateRender: false }; c[sc] = 1; e[sc] = keep;
    tl.fromTo(cover, c, e, t + d1 + 0.02);
    return t + d1 + 0.02 + d2;
  };

  /* ---------- sang-len · Ảnh chờ rồi sáng ----------
     ảnh có mặt từ khung đầu dưới một lớp tối (và nhạt màu), tới lúc được nhắc thì «bật đèn»: lớp tối tắt, màu về đủ, một vệt sáng mềm lướt qua.
     o: from (độ tối, 0.78) · dur (0.9; fast → 0.14) · sat (0.45 – độ bão hoà lúc chờ; 1 = giữ màu) · sweep (true) · at / t = lúc nhắc */
  REG["sang-len"] = function (s, P, t, o) {
    const tl = s.tl, fast = !!o.fast, dur = (o.dur || (fast ? 0.14 : 0.9)) / (o.speed || 1), ease = fast ? "power1.out" : "power2.inOut";
    const v = veilOf(P, o.from == null ? 0.78 : o.from);
    tl.fromTo(v, { opacity: o.from == null ? 0.78 : o.from }, { opacity: 0, duration: dur, ease: ease }, t);
    const sat = o.sat == null ? 0.45 : Number(o.sat);
    if (P.media && sat < 1) tl.fromTo(P.media, { filter: "saturate(" + sat + ")" }, { filter: "saturate(1)", duration: dur * 1.2, ease: ease }, t);
    let end = t + dur;
    if (o.sweep !== false) {
      const bw = Math.max(160, P.w * 0.42);
      const g = mk(P.target, "position:absolute;left:0;top:-10%;width:" + px(bw) + ";height:120%;pointer-events:none;z-index:3;opacity:" + (o.alpha || 0.26) +
        ";background:linear-gradient(90deg, transparent 0%, var(--ck-paper, #fff) 50%, transparent 100%)", "ck-pfx-sweep");
      const sd = o.sweepDur || Math.max(1.1, dur * 1.4);
      tl.fromTo(g, { x: -bw * 1.3, skewX: -14 }, { x: P.w + bw * 0.3, skewX: -14, duration: sd, ease: "sine.inOut" }, t + dur * 0.15);
      end = Math.max(end, t + dur * 0.15 + sd);
    }
    return end;
  };

  /* ---------- mo-tron · Mở tròn ----------
     ô ảnh mở bằng một vòng tròn nở ra từ tâm khung (mặt người, chi tiết đắt – data-fx / data-fy), một vành màu nhấn bám mép rồi tan.
     o: center "x% y%" (tâm, mặc định tâm khung) · dur (0.95) · ease · ring (true) · dim (0.6, khi under = dim) */
  REG["mo-tron"] = function (s, P, t, o) {
    const tl = s.tl, dur = (o.dur || 0.95) / (o.speed || 1), ease = o.ease || "power2.inOut";
    let cx = P.fx, cy = P.fy;
    if (o.center) { const m = String(o.center).match(/([\d.]+)%?\s+([\d.]+)%?/); if (m) { cx = Number(m[1]); cy = Number(m[2]); } }
    const X = P.w * cx / 100, Y = P.h * cy / 100;
    const R = Math.max(Math.hypot(X, Y), Math.hypot(P.w - X, Y), Math.hypot(X, P.h - Y), Math.hypot(P.w - X, P.h - Y)) + 4;
    if (P.under === "dim") {
      const v = veilOf(P, o.dim == null ? 0.6 : o.dim), g = "radial-gradient(circle at " + px(X) + " " + px(Y) + ", transparent var(--ck-pfx-r), #000 calc(var(--ck-pfx-r) + 2px))";
      v.style.setProperty("--ck-pfx-r", "0px"); v.style.webkitMaskImage = g; v.style.maskImage = g;
      tl.fromTo(v, { "--ck-pfx-r": "0px" }, { "--ck-pfx-r": px(R), duration: dur, ease: ease }, t);
    } else {
      tl.fromTo(P.target, { clipPath: "circle(0px at " + px(X) + " " + px(Y) + ")" }, { clipPath: "circle(" + px(R) + " at " + px(X) + " " + px(Y) + ")", duration: dur, ease: ease }, t);
    }
    if (o.ring !== false) {
      const bw = Math.max(8, Math.min(P.w, P.h) * 0.014) * (R / Math.max(320, Math.min(P.w, P.h) * 0.5));
      const ring = mk(P.target, "position:absolute;left:" + px(X - R) + ";top:" + px(Y - R) + ";width:" + px(2 * R) + ";height:" + px(2 * R) +
        ";box-sizing:border-box;border-radius:50%;border:" + px(bw) + " solid var(--ck-accent);pointer-events:none;z-index:3", "ck-pfx-ring");
      tl.fromTo(ring, { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: dur, ease: ease }, t);
      tl.fromTo(ring, { opacity: 1 }, { opacity: 0, duration: dur * 0.4, ease: "power1.in", immediateRender: false }, t + dur * 0.55);
    }
    return t + dur;
  };

  /* ---------- anh-luot · Ảnh lướt vào ----------
     cửa sổ ảnh mở theo một hướng, ảnh bên trong lướt theo nhưng chậm hơn khung (thị sai nhẹ) và thu về đúng cỡ; một thanh màu nhấn
     mảnh dẫn mép mở rồi tan. o: from right|left|bottom|top (mặc định right) · p (0.14 – độ thị sai) · dur (1.0) · ease (power2.out – cùng nhịp cho cửa sổ và ảnh) · edge (true) */
  REG["anh-luot"] = function (s, P, t, o) {
    const tl = s.tl, from = o.from || "right", p = o.p == null ? 0.14 : Number(o.p), dur = (o.dur || 1.0) / (o.speed || 1), ease = o.ease || "power2.out";
    const HIDE = { right: "inset(0% 0% 0% 100%)", left: "inset(0% 100% 0% 0%)", bottom: "inset(100% 0% 0% 0%)", top: "inset(0% 0% 100% 0%)" };
    const VEND = { right: "inset(0% 100% 0% 0%)", left: "inset(0% 0% 0% 100%)", bottom: "inset(0% 0% 100% 0%)", top: "inset(100% 0% 0% 0%)" };
    const hz = from === "right" || from === "left", sg = from === "right" || from === "bottom" ? 1 : -1;
    if (P.under === "dim") { const v = veilOf(P, o.dim == null ? 0.6 : o.dim); tl.fromTo(v, { clipPath: "inset(0% 0% 0% 0%)" }, { clipPath: VEND[from], duration: dur, ease: ease }, t); }
    else tl.fromTo(P.target, { clipPath: HIDE[from] }, { clipPath: "inset(0% 0% 0% 0%)", duration: dur, ease: ease }, t);
    if (P.media && p > 0) {          /* ảnh dịch p·cỡ về phía nó đến + phóng 1+p quanh mép đó → không bao giờ hở mép */
      const org = { right: "100% 50%", left: "0% 50%", bottom: "50% 100%", top: "50% 0%" }[from], a = { scale: 1 + p, transformOrigin: org }, b = { scale: 1, duration: dur * 1.15, ease: ease };
      if (hz) { a.x = sg * p * P.w; b.x = 0; } else { a.y = sg * p * P.h; b.y = 0; }
      tl.fromTo(P.media, a, b, t);
    }
    if (o.edge !== false) {
      const bw = Math.max(6, (hz ? P.w : P.h) * 0.009);
      const bar = mk(P.target, (hz ? "top:0;bottom:0;left:0;width:" + px(bw) : "left:0;right:0;top:0;height:" + px(bw)) +
        ";position:absolute;background:var(--ck-accent);pointer-events:none;z-index:4", "ck-pfx-edge");
      const L = hz ? P.w : P.h, k0 = sg > 0 ? L : -bw, k1 = sg > 0 ? -bw * 0.5 : L - bw * 0.5, pa = {}, pb = { duration: dur, ease: ease };
      pa[hz ? "x" : "y"] = k0; pb[hz ? "x" : "y"] = k1;
      tl.fromTo(bar, pa, pb, t);
      tl.fromTo(bar, { opacity: 1 }, { opacity: 0, duration: 0.3, ease: "power1.in", immediateRender: false }, t + dur * 0.55);
    }
    return t + dur;
  };

  /* ---------- truoc-sau · Trước / sau ----------
     ảnh «trước» (mặc định: chính ảnh đó, xám và tối hơn) phủ kín ô; một đường nối màu nhấn có nút kéo trượt vào và dừng ở giữa – nửa trước | nửa sau.
     Hai tween thường (clip-path đa giác + vị trí đường nối), cùng thời lượng và nhịp – tua tới giây nào cũng đúng hình.
     o: before (ô .ck-photo / đường dẫn ảnh khác; mặc định ảnh xám) · axis x|y · stop (0.5) · slant (độ, 0) · dur (1.2) · then ("after" = đi tiếp hết ô, sau hold giây)
        · hold (1.2) · labels ["Trước","Sau"] (thẻ chữ, tuỳ chọn) · knob (true) */
  REG["truoc-sau"] = function (s, P, t, o) {
    const tl = s.tl, ax = o.axis === "y" ? "y" : "x", dur = (o.dur || 1.2) / (o.speed || 1), ease = o.ease || "power3.inOut", stop = o.stop == null ? 0.5 : Number(o.stop);
    const host = P.cam || P.target, W_ = P.w, H_ = P.h, L = ax === "x" ? W_ : H_, M = ax === "x" ? H_ : W_;
    const sl = Math.tan((Number(o.slant) || 0) * Math.PI / 180) * M / 2, bw = Math.max(8, Math.min(W_, H_) * 0.011);
    const kd = o.knob === false ? 0 : Math.max(64, Math.min(W_, H_) * 0.09);
    /* lớp «trước» nằm TRONG camera → đi cùng chuyển động máy, khớp ảnh «sau» từng điểm ảnh */
    const lay = mk(host, "position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:1", "ck-pfx-before");
    let src = null, other = null;
    if (o.before && o.before.nodeType) other = o.before.querySelector(".ck-img"); else if (typeof o.before === "string") src = o.before;
    if (other) src = other.currentSrc || other.getAttribute("src");
    const fit = "position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;display:block;object-position:" + P.fx + "% " + P.fy + "%";
    if (src || (P.media && P.media.tagName === "IMG")) {
      const im = mk(lay, fit, "ck-pfx-bimg", "img"); im.setAttribute("alt", ""); im.setAttribute("src", src || P.media.currentSrc || P.media.getAttribute("src"));
      if (!src) im.style.filter = o.filter || "grayscale(1) brightness(0.72) contrast(0.92)";
    } else {
      lay.style.backdropFilter = o.filter || "grayscale(1) brightness(0.72) contrast(0.92)";   /* clip video: lọc chính khung hình phía sau, không chép video */
    }
    const poly = (k) => ax === "x"
      ? "polygon(0px 0px, " + px(k + sl) + " 0px, " + px(k - sl) + " " + px(H_) + ", 0px " + px(H_) + ")"
      : "polygon(0px 0px, " + px(W_) + " 0px, " + px(W_) + " " + px(k - sl) + ", 0px " + px(k + sl) + ")";
    const k0 = L + Math.abs(sl) + bw + kd * 0.6, k1 = L * stop;      /* trước khi vào: đường nối và nút nằm hẳn ngoài ô */
    tl.fromTo(lay, { clipPath: poly(k0) }, { clipPath: poly(k1), duration: dur, ease: ease }, t);
    const seam = mk(host, (ax === "x" ? "top:" + px(-0.1 * H_) + ";left:" + px(-bw / 2) + ";width:" + px(bw) + ";height:" + px(1.2 * H_)
      : "left:" + px(-0.1 * W_) + ";top:" + px(-bw / 2) + ";height:" + px(bw) + ";width:" + px(1.2 * W_)) +
      ";position:absolute;background:var(--ck-accent);pointer-events:none;z-index:2", "ck-pfx-seam");
    const rot = Math.atan2(2 * sl, M) * 180 / Math.PI;
    /* nút kéo: chỗ dọc đường nối không đè chữ của cảnh / vùng phụ đề (thử giữa, rồi lệch dần) */
    let kpos = 0.5;
    if (kd && o.knobAt == null) {
      const pr = rectIn(P.ph, s.root), sx = pr.w / W_ || 1, sy = pr.h / H_ || 1;
      const texts = (s._texts || []).concat(s.$$("[data-t]")).filter((e) => e && !e.classList.contains("ck-empty") && e.getClientRects().length).map((e) => rectIn(e, s.root));
      const cap = String((s.v && s.v.cap) || "low") !== "off" ? [CAP] : [];
      const free = (f) => {
        const c = ax === "x" ? { x: pr.x + (k1 - kd / 2) * sx, y: pr.y + (f * H_ - kd / 2) * sy } : { x: pr.x + (f * W_ - kd / 2) * sx, y: pr.y + (k1 - kd / 2) * sy };
        c.w = kd * sx; c.h = kd * sy; return !texts.concat(cap).some((r) => hit(c, r));
      };
      kpos = [0.5, 0.62, 0.38, 0.74, 0.26, 0.86, 0.14].find(free) || 0.5;
    } else if (o.knobAt != null) kpos = Number(o.knobAt);
    if (o.knob !== false) {
      const kn = mk(seam, "position:absolute;width:" + px(kd) + ";height:" + px(kd) + ";border-radius:50%;" +
        "background:var(--ck-accent);box-shadow:0 0 0 " + px(kd * 0.08) + " var(--ck-paper, #fff);" +
        (ax === "x" ? "left:" + px(bw / 2 - kd / 2) + ";top:" + px((0.1 + kpos) * H_ - kd / 2) : "top:" + px(bw / 2 - kd / 2) + ";left:" + px((0.1 + kpos) * W_ - kd / 2)), "ck-pfx-knob");
      const sv = CK.svg ? CK.svg(kn, "svg", { viewBox: "0 0 100 100", width: "100%", height: "100%" }) : null;
      if (sv) {
        const d = ax === "x" ? "M40 32 L24 50 L40 68 M60 32 L76 50 L60 68" : "M32 40 L50 24 L68 40 M32 60 L50 76 L68 60";
        CK.svg(sv, "path", { d: d, fill: "none", stroke: "var(--ck-on-accent, var(--ck-paper, #fff))", "stroke-width": "8", "stroke-linecap": "round", "stroke-linejoin": "round" });
      }
    }
    const sa = { rotation: ax === "x" ? rot : -rot }, sb = { duration: dur, ease: ease }; sa[ax] = k0; sb[ax] = k1;
    tl.fromTo(seam, sa, sb, t);
    let end = t + dur;
    if (o.then === "after") {
      const h = o.hold == null ? 1.2 : Number(o.hold), k2 = -Math.abs(sl) - bw - kd * 0.6, nb = { duration: dur * 0.8, ease: ease, immediateRender: false }; nb[ax] = k2;
      tl.fromTo(lay, { clipPath: poly(k1) }, { clipPath: poly(k2), duration: dur * 0.8, ease: ease, immediateRender: false }, end + h);
      const na = {}; na[ax] = k1; tl.fromTo(seam, na, nb, end + h);
      end += h + dur * 0.8;
    }
    if (o.labels && o.labels.length) {
      const pad = Math.max(28, Math.min(W_, H_) * 0.04), fs = Math.max(30, Math.min(W_, H_) * 0.05);
      const chip = (txt, side) => {
        const c = mk(P.target, "position:absolute;z-index:5;pointer-events:none;top:" + px(pad) + ";" + side + ":" + px(pad) + ";padding:0.28em 0.6em 0.22em;" +
          "font:700 " + px(fs) + "/1 var(--ck-font-body, sans-serif);letter-spacing:0.06em;text-transform:uppercase;" +
          "background:var(--ck-veil, #0b0b0b);color:var(--ck-white, #fff)", "ck-pfx-chip");
        c.textContent = String(txt); return c;
      };
      const before = o.labels[0] ? chip(o.labels[0], ax === "x" ? "left" : "left") : null, after = o.labels[1] ? chip(o.labels[1], ax === "x" ? "right" : "left") : null;
      if (after && ax === "y") { after.style.top = "auto"; after.style.bottom = px(pad); }
      [before, after].forEach((c, i) => { if (c) CK.wipe(tl, c, t + dur * (i ? 0.75 : 0.2), { dir: "right", dur: 0.35, ease: "power3.out" }); });
    }
    return end;
  };

  /* thời điểm vào mặc định (giây sau lúc cảnh «vào xong»); cảnh đặt o.t (giây host) hoặc o.at (giây như s.at) */
  const AT = { "che-mo": -0.1, "sang-len": 0.15, "mo-tron": -0.1, "anh-luot": -0.15, "truoc-sau": 0.45 };

  add(CK, "fxPhoto", {});
  Object.keys(REG).forEach((k) => add(CK.fxPhoto, k, REG[k]));

  add(CK, "photoFx", function (s, slot, id, o) {
    o = o || {}; const fx = CK.fxPhoto[id]; if (!fx) return 0;
    const ph = typeof slot === "string" ? s.$(slot) : slot; if (!ph || !ph.querySelector) return 0;
    if (!ph.querySelector(".ck-img, .ck-vid")) return 0;
    const P = parts(s, ph, o);
    const t = o.t != null ? Number(o.t) : s.at(o.at != null ? Number(o.at) : (AT[id] || 0));
    ph.setAttribute("data-ck-pfx", id);
    return fx(s, P, t, o);
  });

  /* cảnh có tự diễn hoạt ô này không: tween của cảnh nhắm vào chính ô, ảnh trong ô (trừ camera) hoặc khung bao ô (dưới .ck-stage) mà đổi
     clip / độ mờ / vị trí – cú giật scale (giat-anh) không tính */
  const MOVE = ["clipPath", "opacity", "autoAlpha", "visibility", "x", "y", "xPercent", "yPercent", "left", "top", "filter", "webkitClipPath"];
  const owned = function (s, ph) {
    const stage = s.$(".ck-stage") || s.root, chain = [];
    for (let n = ph; n && n !== stage && n !== s.root; n = n.parentNode) chain.push(n);
    const kids = Array.from(ph.querySelectorAll("*")).filter((e) => !e.classList.contains("ck-cam"));
    const mine = (x) => x && x.nodeType === 1 && (chain.indexOf(x) >= 0 || kids.indexOf(x) >= 0);
    return s.tl.getChildren(true, true, false).some((tw) => {
      const tg = tw.targets ? tw.targets() : []; if (!tg.some(mine)) return false;
      const v = tw.vars || {}; return MOVE.some((k) => k in v) || (v.startAt && MOVE.some((k) => k in v.startAt));
    });
  };
  add(CK, "applyPhotoFx", function (s, id, o) {
    o = o || {}; if (!CK.fxPhoto[id]) return 0;
    if (s.root.hasAttribute("data-ck-own-photos") || s.$("[data-ck-own-photos]")) return 0;     /* cảnh / phong cách tự lo ảnh (vd pixel) */
    let slots = s.$$(".ck-photo").filter((ph) => ph.querySelector(".ck-img, .ck-vid") && ph.getClientRects().length && !ph.hasAttribute("data-ck-pfx") && !owned(s, ph));
    if (id === "truoc-sau") slots = slots.sort((a, b) => b.offsetWidth * b.offsetHeight - a.offsetWidth * a.offsetHeight).slice(0, 1);
    const st = o.stagger == null ? 0.16 : Number(o.stagger), t0 = o.t != null ? Number(o.t) : s.at(o.at != null ? Number(o.at) : (AT[id] || 0));
    slots.forEach((ph, i) => CK.photoFx(s, ph, id, Object.assign({}, o, { t: t0 + i * st })));
    return slots.length;
  });
})();
