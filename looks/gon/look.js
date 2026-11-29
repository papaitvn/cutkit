/* Phong cách «Gọn» – chuyển cảnh riêng + dụng cụ dùng chung cho các cảnh (window.GN).
   Mọi thứ là hàm của thời gian timeline: chỉ fromTo / set trên timeline của cảnh (s.tl), không gsap toàn cục, không hẹn giờ.
   Chuyển động của phong cách: MỘT THANH MÀU NHẤN đi theo lưới rồi dừng đúng chỗ (power3.inOut 0,45–0,7 s) – nó mọc ra, trượt,
   nhảy sang ô kế, hoặc làm mặt nạ mở ảnh; chữ lộ ra bằng mặt nạ quét ngang. Không nảy, không rung, không chớp.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     gn-thanh  thanh màu nhấn dựng đứng quét ngang khung, cảnh mới lộ ra sau lưng nó               (pre 0,6)
     gn-cot    cảnh mới mở theo bốn cột lưới, từng cột kéo xuống so le                               (pre 0,7)
     gn-nhay   thanh màu nhấn nhảy ba nấc trên cảnh cũ rồi cắt thẳng sang cảnh mới                  (pre 0,3)
   Dụng cụ cho cảnh (cả cảnh riêng của phim – scene: custom – cũng dùng được):
     GN.tones()                        tính màu chữ đi cùng màu nhấn (màu nhấn đổi theo thương hiệu vẫn đủ tương phản):
                                       --gn-on-acc (chữ TRÊN thanh màu) · --gn-acc-paper (chữ nhấn trên giấy) · --gn-acc-dark (chữ nhấn trên nền tối)
     GN.ready(s, fn)                   chạy bố cục ngay + chạy lại khi phông nạp xong (fn chỉ đổi style, không thêm tween)
     GN.fit(el, rộng, cỡ nhỏ nhất, cao, cỡ đầu)   như CK.fit nhưng gọi lại được; «cao» = chiều cao CHỮ nhìn thấy (số dòng × line-height)
     GN.wrap(el, đơn vị, rộng, cỡ nhỏ nhất, cao, cỡ đầu)   GN.fit + tự ngắt đôi dòng còn quá rộng; trả về đơn vị mới
     GN.lines(tl, đơn vị, t, {dir, dur, stagger})  chữ (đơn vị của CK.text) lộ ra bằng mặt nạ quét: right | left | up | down
     GN.reveal(tl, ảnh, tấm che, t, {axis, d1, d2})  tấm màu nhấn phủ qua ô ảnh rồi rút đi – ảnh lộ ra sau tấm
     GN.count(tl, el, giá trị, t, giây) số đếm lên; giữ đúng dấu ngăn nghìn / số lẻ của giá trị gốc («1.250», «4,8»)
     GN.list(chuỗi) · GN.times(chuỗi, n, t0, gap)  tách danh sách / mốc giây
   Lớp dùng chung trong look.css: gn-ink (trang mực), gn-h (tiêu đề), gn-k (chữ đề in hoa nhỏ), gn-b (chữ thường), gn-num (con số),
     gn-bar (thanh màu nhấn), gn-rule (kẻ mực), gn-on-dark (chữ trên ảnh / nền tối).  */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const GN = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, css) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); e.style.cssText = css; host.appendChild(e); return e; };

  /* ---------- màu nhấn đổi được: tính màu chữ đi cùng nó ---------- */
  const parseHex = function (v) {
    let h = String(v == null ? "" : v).trim().replace(/^#/, "");
    if (/^[0-9a-f]{3,4}$/i.test(h)) h = h.split("").map((c) => c + c).join("");
    if (!/^[0-9a-f]{6}([0-9a-f]{2})?$/i.test(h)) return null;
    return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  };
  const lum = function (c) { const f = (x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = function (a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const mix = (a, b, k) => a.map((x, i) => Math.round(x + (b[i] - x) * k));
  const hex = (c) => "#" + c.map((x) => ("0" + x.toString(16)).slice(-2)).join("");
  /* đẩy màu nhấn về phía «to» (đen / trắng) từng nấc cho tới khi đạt 4,5:1 trên nền «on» */
  const toward = function (acc, to, on, min) { let k = 0, c = acc; while (k < 1 && ratio(c, on) < (min || 4.5)) { k += 0.03; c = mix(acc, to, k); } return c; };
  /* Nền sáng thì đẩy màu nhấn về đen, nền tối (biến thể «Mực đen», «Giấy màu») thì về trắng – chọn phía tương phản hơn với nền. */
  const W3 = [255, 255, 255], K3 = [0, 0, 0];
  const away = (g) => (ratio(g, W3) > ratio(g, K3) ? W3 : K3);
  /* giảm bão hoà màu nhấn (biến thể «Nhẹ»: --gn-desat 0…1) – mặc định 0, bản gốc không đổi */
  const desat = function (c, k) { const m = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; return c.map((x) => Math.round(x + (m - x) * k)); };
  GN.tones = function () {
    try {
      const root = document.documentElement;
      const dk = parseFloat(getComputedStyle(root).getPropertyValue("--gn-desat")) || 0;
      if (dk > 0) root.style.removeProperty("--ck-accent");            /* đọc lại màu nhấn gốc (thương hiệu) trước khi giảm bão hoà */
      const cs = getComputedStyle(root);
      let acc = parseHex(cs.getPropertyValue("--ck-accent")); if (!acc) return;
      const paper = parseHex(cs.getPropertyValue("--ck-paper")) || [244, 243, 238], ink = parseHex(cs.getPropertyValue("--ck-ink")) || [17, 17, 17];
      const key = acc.join() + "|" + paper.join() + "|" + ink.join() + "|" + dk;
      if (dk > 0) { acc = desat(acc, dk); root.style.setProperty("--ck-accent", hex(acc)); }
      if (GN._tones === key) return; GN._tones = key;
      root.style.setProperty("--gn-on-acc", hex(ratio(acc, W3) >= ratio(acc, K3) ? W3 : K3));
      root.style.setProperty("--gn-acc-paper", hex(toward(acc, away(paper), paper)));
      root.style.setProperty("--gn-acc-dark", hex(toward(acc, away(ink), ink, 4.6)));
    } catch (e) { /* giữ giá trị mặc định trong look.css */ }
  };
  GN.tones();

  /* nạp phông sớm để phép đo bề rộng chữ (fit) đúng ngay lần đầu */
  const FONTS = ['800 80px "GN Sans"', '500 40px "GN Sans"', '700 40px "GN Sans"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮ 0123"); }); } catch (e) { /* không có FontFaceSet – bỏ qua */ }
  /* Bố cục phụ thuộc bề rộng chữ: chạy ngay, và chạy lại khi phông nạp xong. fn chỉ đổi kích thước / vị trí (style). */
  GN.ready = function (s, fn) {
    GN.tones();
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮ 0123"); });
      /* chạy lại CHỈ khi lúc đầu phông chưa sẵn và cảnh đang được bày ra (cảnh đang ẩn thì đo ra 0 – giữ kết quả lần đầu) */
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };
  /* Như CK.fit nhưng gọi lại được (đặt lại cỡ chữ theo CSS / startPx trước khi đo). maxH tính theo chiều cao CHỮ nhìn thấy
     (số dòng × line-height – look.css đã khử phần lề gộp của .ck-m-line), không theo offsetHeight (còn tính cả đệm mặt nạ). */
  GN.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;                       /* đang ẩn: không đo được – để nguyên */
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 90;
    const lh = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => (n ? fs * n * lh : el.offsetHeight);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  /* chiều cao chữ nhìn thấy của một khối CK.text (số dòng × cỡ chữ × line-height) */
  GN.high = function (el) {
    const cs = getComputedStyle(el), fs = parseFloat(cs.fontSize), n = el.querySelectorAll(".ck-m-line").length || 1;
    return n * (parseFloat(cs.lineHeight) || fs * 1.1);
  };
  /* Vừa khung cho chữ dựng bằng CK.text: thu cỡ chữ (GN.fit); dòng nào tới cỡ nhỏ nhất vẫn rộng hơn maxW thì tự ngắt đôi ở
     khoảng trắng gần giữa nhất (giữ đúng dấu *nhấn*) rồi dựng lại bằng CK.text – chữ dài không bao giờ tràn mép khung.
     Trả về mảng đơn vị MỚI (dùng nó để diễn hoạt). Gọi trước khi thêm tween cho chữ. */
  GN.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    GN.fit(el, maxW, minPx, maxH, startPx);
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
      if ((a.split("*").length - 1) % 2) { a += "*"; b = "*" + b; }               /* ngắt giữa một cụm nhấn: đóng rồi mở lại */
      parts[worst] = a + "|" + b; raw = parts.join("|");
      units = CK.text(el, raw, "line"); GN.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  GN.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  GN.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };

  /* ---------- chuyển động ---------- */
  const INS = { right: ["inset(0% 100% 0% 0%)", "inset(0% 0% 0% 0%)"], left: ["inset(0% 0% 0% 100%)", "inset(0% 0% 0% 0%)"],
    up: ["inset(100% 0% 0% 0%)", "inset(0% 0% 0% 0%)"], down: ["inset(0% 0% 100% 0%)", "inset(0% 0% 0% 0%)"] };
  /* chữ lộ ra bằng mặt nạ quét (không mờ, không trồi): tween đặt trên MẶT NẠ của từng dòng (.ck-m) – nằm trong phần tử chữ,
     nên hiệu ứng chữ có tên (film.json › fx.text) thay được nó */
  GN.lines = function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const p = INS[o.dir || "right"], d = o.dur || 0.55, st = o.stagger == null ? 0.09 : o.stagger;
    tl.fromTo(units.map((u) => u.parentNode), { clipPath: p[0] }, { clipPath: p[1], duration: d, ease: o.ease || "power3.inOut", stagger: st }, t);
    return t + d + (units.length - 1) * st;
  };
  /* một khối (nhãn, bảng giấy, ô ảnh) mở bằng mặt nạ thẳng */
  GN.open = function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t; const p = INS[o.dir || "right"];
    tl.fromTo(els, { clipPath: p[0] }, { clipPath: p[1], duration: o.dur || 0.55, ease: o.ease || "power3.inOut", stagger: o.stagger || 0 }, t);
    return t + (o.dur || 0.55);
  };
  /* tấm màu nhấn phủ qua ô ảnh rồi rút đi, ảnh lộ ra sau tấm. axis "x": phủ trái → phải, rút về mép phải; "y": phủ trên → dưới, rút xuống đáy.
     keep (0–1): phần tấm che còn lại sau khi rút (vd 44 / chiều cao ô = thanh màu nằm lại ở mép) */
  GN.reveal = function (tl, photo, cover, t, o) {
    o = o || {}; const y = o.axis === "y", d1 = o.d1 || 0.34, d2 = o.d2 || 0.5, sc = y ? "scaleY" : "scaleX", keep = o.keep || 0;
    const a = { transformOrigin: y ? "50% 0%" : "0% 50%" }, b = { duration: d1, ease: "power2.in" }; a[sc] = 0; b[sc] = 1;
    tl.fromTo(cover, a, b, t);
    tl.fromTo(photo, { clipPath: y ? INS.down[0] : INS.right[0] }, { clipPath: INS.right[1], duration: d1, ease: "power2.in" }, t);
    const c = { transformOrigin: o.back ? (y ? "50% 0%" : "0% 50%") : (y ? "50% 100%" : "100% 50%") }, e = { duration: d2, ease: "power3.out", immediateRender: false }; c[sc] = 1; e[sc] = keep;
    tl.fromTo(cover, c, e, t + d1 + 0.02);
    return t + d1 + d2;
  };
  /* Đọc một con số do người dùng đưa: số JSON (120, 4.8, 1250) hoặc chuỗi kiểu Việt («1.250», «4,8», «12.500,5») hay «2.5».
     → { ok, to, dec, grp, dm, final }. final = đúng chuỗi sẽ hiện khi đếm xong (không làm tròn, không đổi dấu của người viết). */
  GN.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  /* số đếm lên: phần tử mang sẵn giá trị CUỐI (đo bề rộng đúng; trình dựng bỏ qua callback thì số vẫn đúng) */
  GN.count = function (tl, el, v, t, dur) {
    const p = GN.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.1, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* ---------- chuyển cảnh ---------- */
  /* thanh màu nhấn dựng đứng quét từ trái sang phải; cảnh mới lộ ra ngay sau lưng thanh */
  CK.enters["gn-thanh"] = function (s, st) {
    const bw = 132, d = s.pre;
    const bar = div(s.root, "position:absolute;left:0;top:0;width:" + bw + "px;height:" + H + "px;background:var(--ck-accent);z-index:40;pointer-events:none");
    s.tl.fromTo(st, { clipPath: "inset(0px " + (W + bw) + "px 0px 0px)" }, { clipPath: "inset(0px 0px 0px 0px)", duration: d, ease: "power3.inOut" }, 0);
    s.tl.fromTo(bar, { x: -bw }, { x: W, duration: d, ease: "power3.inOut" }, 0);
  };
  /* cảnh mới mở theo bốn cột lưới, từng cột kéo từ trên xuống so le. Mặt nạ là MỘT đa giác bậc thang; đáy từng cột là một
     biến CSS (--gn-c0…3) được tween – không dùng callback, nên tua tới giây nào cũng ra đúng hình; hết chuyển cảnh thì đa giác phủ kín khung */
  CK.enters["gn-cot"] = function (s, st) {
    const n = 4, cw = W / n, d = s.pre, lag = d * 0.13, each = d - (n - 1) * lag, pts = ["0px 0px"];
    for (let i = 0; i < n; i++) {
      st.style.setProperty("--gn-c" + i, "0px");
      pts.push(Math.round(i * cw) + "px var(--gn-c" + i + ")", Math.round((i + 1) * cw) + "px var(--gn-c" + i + ")");
    }
    pts.push(W + "px 0px");
    st.style.clipPath = "polygon(" + pts.join(", ") + ")";
    for (let i = 0; i < n; i++) {
      const a = {}, b = { duration: each, ease: "power3.inOut" }; a["--gn-c" + i] = "0px"; b["--gn-c" + i] = (H + 4) + "px";
      s.tl.fromTo(st, a, b, i * lag);
    }
  };
  /* cắt thẳng có chủ ý: thanh màu nhấn hiện trên cảnh cũ, nhảy ba nấc theo lưới, tới nấc cuối thì cảnh mới cắt vào */
  CK.enters["gn-nhay"] = function (s, st) {
    const d = s.pre, bh = 132, ys = [1344, 768, 192];
    const bar = div(s.root, "position:absolute;left:0;top:0;width:" + W + "px;height:" + bh + "px;background:var(--ck-accent);z-index:40;pointer-events:none;visibility:hidden");
    s.tl.set(st, { opacity: 0 }, 0);
    ys.forEach(function (y, i) { s.tl.set(bar, { y: y, visibility: "visible" }, (d * i) / ys.length); });
    s.tl.set(st, { opacity: 1 }, d);
    s.tl.set(bar, { visibility: "hidden" }, d);
  };

  window.GN = GN;
})();
