/* Cutkit – 4 HIỆU ỨNG MỚI viết từ mô tả (fx-library-plan bước 2.7, nhóm «new-scene»; đề xuất fx.json ở _kit/fx/new-scene.json).
   Viết sạch từ mô tả trong pro/notes/fx-candidates.md – không chép mã của kho lưu trữ.
   Nạp SAU kit.js (và sau photo.js). Chỉ THÊM vào CK, không ghi đè khoá đã có. Tất định: chỉ tween / set trên timeline của cảnh,
   không onUpdate, không hẹn giờ, ngẫu nhiên chỉ qua CK.rng(hạt giống). Màu chỉ từ --ck-*; cỡ từ tham số và đo thật.

     xuyen-chu  CK.enters["xuyen-chu"] (chuyển cảnh: "in": "xuyen-chu", pre ≈ 1,3 s) · CK.xuyenChu(s, {word, t, dur, hold}) (mở phim)
                Một CHỮ to, đậm là cửa sổ nhìn vào cảnh mới (nền ngoài chữ = --ck-bg, hoặc --ck-ink khi cảnh mới cùng màu nền);
                khung lao vào một nét chữ (chỗ nét dày nhất, đo trên canvas) cho tới khi cảnh mới phủ kín khung. Năng lượng 3.
                Chữ: o.word / biến xcWord / word, không có thì một từ ngắn (≤ 7 ký tự, ưu tiên *từ nhấn*) của tiêu đề, rồi tên thương hiệu.
                Từ quá dài (cỡ chữ vừa khung < 230 px) → chỉ lấy chữ cái đầu. Không có chữ nào → iris của kit.
     khoa-logo  CK.khoaLogo(s, host, {logo, name, sub, t | at, x, y, size}) → giây xong. Khung kết: một vòng lớn (--ck-accent, nét
                trơn) thu về dấu logo, phanh có vượt; dấu dịch sang trái trong lúc từng chữ của tên trượt ra từ sau dấu (trái → phải).
                Logo: o.logo / biến logo / window.CK_BRAND.logo; không có logo → dấu chữ cái đầu của tên trong đĩa màu nhấn.
                Tên: o.name / biến brand / CK_BRAND.name. Tên quá dài cho một hàng → khoá dọc (dấu lên trên, tên bên dưới).
     xep-chong  CK.xepChong(s, ô[], {t, mode grid|fan|auto, pick, gap, size, press}) · CK.fxPhoto["xep-chong"] (film.json
                "fx": {"photo": "xep-chong"} – áp MỘT lần cho cả nhóm ô ảnh của cảnh). 3–9 ảnh rơi lần lượt xuống một chồng, mỗi lần
                chạm chồng lún 6 px; rồi chia về đúng ô của cảnh (grid) hoặc xoè quạt (fan); một tấm được kéo ra trước, các tấm khác tối đi.
     nhay-gan   CK.fxPhoto["nhay-gan"] – ba nấc phóng KHÔNG tween về tâm khung (data-fx / data-fy): 1 → 1,35 → 1,8, mỗi nấc một nhịp,
                giữa các nấc trôi chậm. o: levels, beats ("0.2;0.9;1.6" giây sau lúc cảnh vào xong), gap, drift, flash (chớp --ck-paper). Năng lượng 3. */
(function () {
  const CK = (typeof window !== "undefined" && window.CK) || null;
  if (!CK) return;
  const W = CK.W || 1080, H = CK.H || 1920;
  const add = (obj, k, v) => { if (obj && !(k in obj)) obj[k] = v; };
  const docOf = (n) => (n && n.ownerDocument) || document;
  const winOf = (n) => (docOf(n).defaultView || window);
  const cssOf = (e) => winOf(e).getComputedStyle(e);
  const mk = (host, css, cls, tag) => {
    if (CK.el) return CK.el(host, css, cls, tag);
    const e = docOf(host).createElement(tag || "div"); e.setAttribute("data-layout-ignore", "");
    if (cls) e.className = cls; if (css) e.style.cssText = css; if (host) host.appendChild(e); return e;
  };
  const svgEl = (host, tag, attrs) => {
    const e = docOf(host).createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attrs || {}).forEach((k) => e.setAttribute(k, attrs[k])); if (host) host.appendChild(e); return e;
  };
  const px = (x) => Math.round(x * 10) / 10 + "px";
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const num = (x, d) => { const n = Number(x); return isFinite(n) ? n : d; };
  const list = (v) => (Array.isArray(v) ? v : String(v == null ? "" : v).split(/[;,]/)).map((x) => String(x).trim()).filter((x) => x !== "").map(Number).filter(isFinite);
  const brand = () => { try { return window.CK_BRAND || {}; } catch (e) { return {}; } };
  let seq = 0;
  const uid = (s, tag) => "ck-" + tag + "-" + String((s.root && s.root.getAttribute("data-composition-id")) || "x").replace(/[^\w-]/g, "") + "-" + (++seq);

  /* màu: đọc biến --ck-* thành [r,g,b]; nền thật của một phần tử (đi lên tới khi gặp nền không trong suốt) */
  const rgb = function (str) {
    str = String(str || "").trim(); if (!str) return null;
    let m = str.match(/^#([0-9a-f]{3,8})$/i);
    if (m) { let h = m[1]; if (h.length <= 4) h = h.split("").map((c) => c + c).join(""); return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)); }
    m = str.match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+%?))?/i);
    if (m) { const a = m[4] == null ? 1 : (/%$/.test(m[4]) ? parseFloat(m[4]) / 100 : Number(m[4])); return a < 0.5 ? null : [Number(m[1]), Number(m[2]), Number(m[3])]; }
    return null;
  };
  const varRgb = (el, name) => { try { return rgb(cssOf(el).getPropertyValue(name)); } catch (e) { return null; } };
  const bgRgb = function (el) {
    for (let n = el; n && n.nodeType === 1; n = n.parentNode) { const c = rgb(cssOf(n).backgroundColor); if (c) return c; }
    return varRgb(el, "--ck-bg") || [255, 255, 255];
  };
  const contrast = (a, b) => (CK.contrast ? CK.contrast(a, b) : 1);
  /* biến màu (trong danh sách) tương phản nhất với nền bg → "var(--x)" */
  const bestOn = function (el, bg, names) {
    let best = null, bc = -1;
    names.forEach((nm) => { const c = varRgb(el, nm); if (c) { const k = contrast(c, bg); if (k > bc) { bc = k; best = nm; } } });
    return { v: best ? "var(" + best + ")" : "var(--ck-ink, #111)", k: bc };
  };
  const rectIn = function (e, root) {
    const a = e.getBoundingClientRect(), b = root.getBoundingClientRect(), k = root.offsetWidth ? b.width / root.offsetWidth : 1;
    return { x: (a.left - b.left) / k, y: (a.top - b.top) / k, w: a.width / k, h: a.height / k };
  };
  const fontsReady = (s, fn, fonts) => (CK.ready ? CK.ready(s, fn, { fonts: fonts }) : fn());

  /* =====================================================================================================================
     xuyen-chu · Xuyên qua chữ
     ===================================================================================================================== */
  const XC_KEYS = ["xcWord", "word", "title", "lines", "text", "quote", "headline", "label", "big", "kicker", "name", "brand"];
  const LETTERS = /[^0-9A-Za-zÀ-ỹĐđ%&]/g;
  /* chọn chữ: rõ ràng (o.word / xcWord / word) thì giữ nguyên; tự lấy từ câu thì một từ ngắn, ưu tiên *từ nhấn* */
  const xcWord = function (s, o) {
    let w = o.word != null ? String(o.word) : (s.v.xcWord || s.v.word || "");
    if (w) return String(w).replace(/[*|]/g, " ").replace(/\s+/g, " ").trim();
    let src = "";
    for (const k of XC_KEYS) if (s.v[k] != null && String(s.v[k]).trim() && !/^[\d.\s;-]+$/.test(String(s.v[k]))) { src = String(s.v[k]); break; }
    if (!src) src = String(brand().name || "");
    if (!src) return "";
    const em = (src.match(/\*([^*]+)\*/) || [])[1];
    const words = (t) => String(t || "").split(/[\s|*]+/).map((x) => x.replace(LETTERS, "")).filter((x) => x.length >= 2);
    const pick = (ws) => ws.find((x) => x.length >= 3 && x.length <= 6) || ws.find((x) => x.length <= 7) || "";
    return pick(words(em)) || pick(words(src)) || (words(src)[0] || src.replace(LETTERS, "")).slice(0, 1);
  };

  /* đo chữ trên canvas: cỡ chữ vừa khung + điểm nằm sâu nhất trong nét (biến đổi khoảng cách chamfer 3-4 trên ảnh thu nhỏ) */
  const xcMeasure = function (doc, word, fam, wt, o) {
    const cv = doc.createElement("canvas"), ctx = cv.getContext && cv.getContext("2d");
    const maxW = o.maxW || 960, maxH = o.maxH || 820, minFs = o.minFs || 230;
    const box = (fs) => {
      if (!ctx) return { l: 0, r: word.length * fs * 0.62, a: fs * 0.72, d: 0 };
      ctx.font = wt + " " + fs + "px " + fam; const m = ctx.measureText(word);
      return { l: m.actualBoundingBoxLeft || 0, r: m.actualBoundingBoxRight || m.width, a: m.actualBoundingBoxAscent || fs * 0.72, d: m.actualBoundingBoxDescent || 0 };
    };
    let b = box(400), fs = 400 * Math.min(maxW / Math.max(1, b.l + b.r), maxH / Math.max(1, b.a + b.d));
    if (fs < minFs && word.length > 1) return null;                   /* quá dài → người gọi lấy chữ cái đầu */
    fs = Math.min(fs, o.maxFs || 1100); b = box(fs);
    const gw = b.l + b.r, gh = b.a + b.d;
    let fx = gw / 2, fy = gh / 2, r = fs * 0.05;
    if (ctx) {
      const q = Math.min(0.3, 260 / Math.max(gw, gh)), pad = 3, cw = Math.ceil(gw * q) + 2 * pad, ch = Math.ceil(gh * q) + 2 * pad;
      cv.width = cw; cv.height = ch;
      ctx.font = wt + " " + (fs * q) + "px " + fam; ctx.fillStyle = "#000"; ctx.textBaseline = "alphabetic"; ctx.textAlign = "left";
      ctx.fillText(word, pad + b.l * q, pad + b.a * q);
      let data = null; try { data = ctx.getImageData(0, 0, cw, ch).data; } catch (e) { data = null; }
      if (data) {
        const D = new Float32Array(cw * ch), BIG = 1e6;
        for (let i = 0; i < cw * ch; i++) D[i] = data[i * 4 + 3] > 127 ? BIG : 0;
        const at = (x, y) => (x < 0 || y < 0 || x >= cw || y >= ch ? 0 : D[y * cw + x]);
        for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) { const i = y * cw + x; if (D[i]) D[i] = Math.min(D[i], at(x - 1, y) + 3, at(x, y - 1) + 3, at(x - 1, y - 1) + 4, at(x + 1, y - 1) + 4); }
        for (let y = ch - 1; y >= 0; y--) for (let x = cw - 1; x >= 0; x--) { const i = y * cw + x; if (D[i]) D[i] = Math.min(D[i], at(x + 1, y) + 3, at(x, y + 1) + 3, at(x + 1, y + 1) + 4, at(x - 1, y + 1) + 4); }
        let mx = 0; for (let i = 0; i < cw * ch; i++) if (D[i] > mx) mx = D[i];
        if (mx > 0) {
          /* trong các điểm đủ sâu (≥ 85 % sâu nhất) lấy điểm gần giữa chữ nhất – lao vào giữa từ đọc tự nhiên hơn lao vào mép */
          let best = -1, bd = 1e9; const cx = cw / 2, cy = ch / 2;
          for (let i = 0; i < cw * ch; i++) if (D[i] >= mx * 0.85) { const x = i % cw, y = (i / cw) | 0, d = Math.abs(x - cx) * 1 + Math.abs(y - cy) * 0.4; if (d < bd) { bd = d; best = i; } }
          fx = ((best % cw) - pad + 0.5) / q; fy = (((best / cw) | 0) - pad + 0.5) / q; r = Math.max(4, (D[best] / 3 - 0.5) / q);
        }
      }
    }
    return { fs, l: b.l, a: b.a, gw, gh, fx, fy, r };
  };

  /* lõi: st nhìn qua chữ từ giây t0, tổng T giây (giữ hold rồi lao vào); trả về giây xong. Không có chữ → null. */
  const xcRun = function (s, st, o, t0, T) {
    const word0 = xcWord(s, o); if (!word0) return null;
    const doc = docOf(s.root), up = o.upper !== false;
    let word = up ? word0.toLocaleUpperCase("vi") : word0;
    const wt = o.weight || 800;
    /* phông: phông tiêu đề của phong cách (--ck-font-display) */
    const probe = mk(s.root, "position:absolute;left:0;top:0;visibility:hidden;font-family:var(--ck-font-display, sans-serif);font-weight:" + wt, "ck-xc-probe");
    const fam = cssOf(probe).fontFamily || "sans-serif"; probe.remove();
    const id = uid(s, "xc"), hold = o.hold != null ? Number(o.hold) : T * 0.36, zoom = Math.max(0.25, T - hold - 0.02);
    const cy = o.y != null ? Number(o.y) : H * 0.46;
    /* nền ngoài chữ: --ck-bg; cảnh mới không có ảnh lớn mà cùng tông nền → --ck-ink (cửa sổ phải thấy được) */
    let bgv = o.bg ? (/^--/.test(o.bg) ? "var(" + o.bg + ")" : o.bg) : "var(--ck-bg, #111)";
    if (!o.bg) {
      const big = Array.from(st.querySelectorAll(".ck-photo")).some((p) => p.classList.contains("ck-full") || (p.offsetWidth * p.offsetHeight > W * H * 0.45));
      const sb = bgRgb(st), b0 = varRgb(s.root, "--ck-bg");
      if (!big && b0 && contrast(sb, b0) < 1.6) bgv = bestOn(s.root, sb, ["--ck-ink", "--ck-accent", "--ck-paper"]).v;
    }
    const back = mk(s.root, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;pointer-events:none;background:" + bgv, "ck-xc-back");
    s.root.insertBefore(back, s.root.firstChild);
    const wrap = mk(s.root, "position:absolute;left:0;top:0;width:0;height:0;overflow:visible;pointer-events:none;--xc-u:0;--xc-v:0", "ck-xc");
    const sv = svgEl(wrap, "svg", { width: "1", height: "1", "aria-hidden": "true", style: "position:absolute;left:0;top:0;overflow:visible" });
    const cp = svgEl(svgEl(sv, "defs", {}), "clipPath", { id: id, clipPathUnits: "userSpaceOnUse" });
    const tx = svgEl(cp, "text", { x: "0", y: "0" });
    tx.textContent = word;
    tx.style.cssText = "font-family:" + fam.replace(/"/g, "'") + ";font-weight:" + wt + ";letter-spacing:0;" +
      "transform:translate(calc(var(--xc-dx) * var(--xc-v)), calc(var(--xc-dy) * var(--xc-v))) translate(var(--xc-x), var(--xc-y)) " +
      "scale(calc(1 + var(--xc-km1) * var(--xc-u))) translate(calc(-1 * var(--xc-x)), calc(-1 * var(--xc-y)))";
    let eps = 0.002;
    const layout = function () {
      let m = xcMeasure(doc, word, fam, wt, o);
      if (!m) { word = word.slice(0, 1); tx.textContent = word; m = xcMeasure(doc, word, fam, wt, Object.assign({}, o, { minFs: 0, maxFs: o.maxFs || 900 })); }
      const left = W / 2 - m.gw / 2, top = cy - m.gh / 2;
      tx.setAttribute("x", px(left + m.l)); tx.setAttribute("y", px(top + m.a)); tx.setAttribute("font-size", px(m.fs)); tx.style.fontSize = px(m.fs);
      const X = left + m.fx, Y = top + m.fy, K = clamp(1.12 * Math.hypot(W / 2, H / 2) / m.r, 6, 160);
      wrap.style.setProperty("--xc-x", px(X)); wrap.style.setProperty("--xc-y", px(Y));
      wrap.style.setProperty("--xc-dx", px(W / 2 - X)); wrap.style.setProperty("--xc-dy", px(H / 2 - Y));
      wrap.style.setProperty("--xc-km1", String(Math.round((K - 1) * 1000) / 1000));
      eps = 0.045 / (K - 1);
    };
    fontsReady(s, layout, [wt + " 100px " + fam]);
    st.style.clipPath = "url(#" + id + ")"; st.style.webkitClipPath = "url(#" + id + ")";
    const tl = s.tl;
    /* giữ: chữ nhích vào rất nhẹ (≈ 4 %); rồi lao vào nét chữ – phóng theo hàm mũ, điểm đích trôi về giữa khung */
    tl.fromTo(wrap, { "--xc-u": 0 }, { "--xc-u": eps, duration: Math.max(0.05, hold), ease: "sine.out" }, t0);
    tl.fromTo(wrap, { "--xc-u": eps }, { "--xc-u": 1, duration: zoom, ease: o.ease || "expo.in", immediateRender: false }, t0 + hold);
    tl.fromTo(wrap, { "--xc-v": 0 }, { "--xc-v": 1, duration: zoom, ease: "power3.in" }, t0 + hold);
    const end = t0 + hold + zoom;
    tl.set(st, { clipPath: "none", webkitClipPath: "none" }, end);
    tl.set([back, wrap], { autoAlpha: 0 }, end);
    return end;
  };

  if (CK.enters && !CK.enters["xuyen-chu"]) {
    CK.enters["xuyen-chu"] = function (s, st) {
      const end = xcRun(s, st, {}, 0, Math.max(0.4, s.pre));
      if (end == null) (CK.enters.iris || CK.enters.dissolve)(s, st);
    };
  }
  /* mở phim (cảnh đầu không có pre): CK.xuyenChu(s, {word, t (giây host, mặc định 0), dur (1,5), hold, target}) → giây xong */
  add(CK, "xuyenChu", function (s, o) {
    o = o || {};
    const st = o.target ? (typeof o.target === "string" ? s.$(o.target) : o.target) : (s.$(".ck-stage") || s.root);
    const T = o.dur != null ? Number(o.dur) : 1.5, t0 = o.t != null ? Number(o.t) : 0;
    const end = xcRun(s, st, Object.assign({ hold: T * 0.4 }, o), t0, T);
    return end == null ? t0 : end;
  });

  /* =====================================================================================================================
     khoa-logo · Khoá logo
     ===================================================================================================================== */
  add(CK, "khoaLogo", function (s, host, o) {
    o = o || {}; host = typeof host === "string" ? s.$(host) : (host || s.$(".ck-stage") || s.root);
    const B = brand(), logo = String(o.logo || s.v.logo || B.logo || "");
    const name = String(o.name || s.v.brand || s.v.brandName || B.name || "").replace(/[*|]/g, " ").replace(/\s+/g, " ").trim();
    if (!logo && !name) return o.t != null ? Number(o.t) : s.at(0);
    const t = o.t != null ? Number(o.t) : s.at(o.at != null ? Number(o.at) : 0.1), tl = s.tl;
    const m = num(o.size, 210), gap = num(o.gap, Math.round(m * 0.2)), cx = num(o.x, W / 2), cy = num(o.y, H * 0.45);
    const bw = Math.max(5, Math.round(m * 0.032)), wt = o.weight || 800;
    const bg = bgRgb(host), ink = o.color ? { v: o.color } : bestOn(s.root, bg, ["--ck-ink", "--ck-paper", "--ck-white", "--ck-bg", "--ck-black"]);
    const box = mk(host, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;pointer-events:none;z-index:" + (o.z || 20) + ";--kl-p:0;--kl-dx:0px;--kl-dy:0px", "ck-kl");
    /* dấu (logo / đĩa chữ cái) + vòng – dịch cùng nhau theo --kl-p */
    const markW = mk(box, "position:absolute;left:" + px(cx - m / 2) + ";top:" + px(cy - m / 2) + ";width:" + px(m) + ";height:" + px(m) +
      ";transform:translate(calc(var(--kl-dx) * var(--kl-p)), calc(var(--kl-dy) * var(--kl-p)))", "ck-kl-markwrap");
    const ringEnd = logo ? m * 1.18 : m, ring0 = Math.hypot(W, H) * 1.05;
    const ring = mk(markW, "position:absolute;left:50%;top:50%;width:" + px(ringEnd) + ";height:" + px(ringEnd) + ";box-sizing:border-box;border-radius:50%;" +
      "border:" + px(bw) + " solid var(--ck-accent);transform:translate(-50%,-50%)", "ck-kl-ring");     /* dưới dấu: lúc vượt vào trong thì nấp sau dấu */
    const mark = mk(markW, "position:absolute;inset:0", "ck-kl-mark");
    if (logo) {
      const im = mk(mark, "position:absolute;inset:0;width:100%;height:100%;object-fit:contain;display:block", "ck-kl-logo", "img");
      im.setAttribute("alt", ""); im.setAttribute("src", logo);
    } else {
      mark.style.cssText += ";border-radius:50%;background:var(--ck-accent);display:flex;align-items:center;justify-content:center";
      const ini = name.split(/\s+/).filter(Boolean), mono = (ini.length === 2 && o.initials !== 1 ? ini[0][0] + ini[1][0] : ini[0][0]).toLocaleUpperCase("vi");
      const on = bestOn(s.root, varRgb(s.root, "--ck-accent") || [0, 0, 0], ["--ck-on-accent", "--ck-paper", "--ck-ink", "--ck-bg", "--ck-white", "--ck-black"]);
      const ch = mk(mark, "font-family:var(--ck-font-display, sans-serif);font-weight:" + wt + ";font-size:" + px(m * (mono.length > 1 ? 0.4 : 0.52)) +
        ";line-height:1;letter-spacing:-0.02em;color:" + on.v + ";transform:translateY(0.04em)", "ck-kl-mono");
      ch.textContent = mono;
    }
    /* tên: từng chữ cái trong mặt nạ riêng (chỉ cắt ngang – dấu tiếng Việt không bị cắt), trượt ra từ sau dấu */
    let wm = null, chars = [];
    if (name) {
      wm = mk(box, "position:absolute;left:0;top:0;white-space:nowrap;font-family:var(--ck-font-display, sans-serif);font-weight:" + wt +
        ";line-height:1.05;letter-spacing:-0.015em;color:" + ink.v + ";clip-path:inset(-60% -4% -40% 0)", "ck-kl-word");
      name.split("").forEach((c) => {
        if (c === " ") { wm.appendChild(docOf(wm).createTextNode(" ")); return; }
        const msk = mk(wm, "display:inline-block;clip-path:inset(-60% -2% -40% 0)", "ck-kl-m", "span");
        const u = mk(msk, "display:inline-block", "ck-kl-c", "span"); u.textContent = c; chars.push(u);
      });
    }
    let sub = null;
    if (o.sub) {
      sub = mk(box, "position:absolute;left:0;top:0;white-space:nowrap;font-family:var(--ck-font-body, sans-serif);font-weight:500;letter-spacing:0.14em;text-transform:uppercase;color:" + ink.v, "ck-kl-sub");
      sub.textContent = String(o.sub);
    }
    let vertical = false;
    const layout = function () {
      vertical = false;
      if (!wm) return;
      const maxH = W - 2 * 84 - m - gap;
      let fs = num(o.fontSize, Math.round(m * 0.5)); wm.style.fontSize = px(fs);
      const minH = Math.max(56, m * 0.3);
      let g = 80; while (g-- > 0 && fs > minH && wm.scrollWidth > maxH) { fs *= 0.96; wm.style.fontSize = px(fs); }
      if (wm.scrollWidth > maxH) {                             /* không vừa một hàng → khoá dọc */
        vertical = true; fs = num(o.fontSize, Math.round(m * 0.42)); wm.style.fontSize = px(fs);
        g = 80; while (g-- > 0 && fs > 52 && wm.scrollWidth > W - 2 * 84) { fs *= 0.96; wm.style.fontSize = px(fs); }
        if (wm.scrollWidth > W - 2 * 84) { wm.style.whiteSpace = "normal"; wm.style.width = px(W - 2 * 84); wm.style.textAlign = "center"; wm.style.lineHeight = "1.25"; }
      }
      const ww = wm.offsetWidth, wh = wm.offsetHeight;
      if (!vertical) {
        const TW = m + gap + ww, ml = cx - TW / 2;
        box.style.setProperty("--kl-dx", px(ml + m / 2 - cx)); box.style.setProperty("--kl-dy", "0px");
        wm.style.left = px(ml + m + gap); wm.style.top = px(cy - wh / 2 - fs * 0.02);
        if (sub) { sub.style.fontSize = px(Math.max(26, fs * 0.3)); sub.style.left = px(ml + m + gap + 2); sub.style.top = px(cy + wh / 2 + fs * 0.12); }
      } else {
        const TH = m + gap + wh, mt = cy - TH / 2;
        box.style.setProperty("--kl-dx", "0px"); box.style.setProperty("--kl-dy", px(mt + m / 2 - cy));
        wm.style.left = px(cx - ww / 2); wm.style.top = px(mt + m + gap);
        if (sub) { sub.style.fontSize = px(Math.max(26, fs * 0.34)); sub.style.left = px(cx - sub.offsetWidth / 2); sub.style.top = px(mt + m + gap + wh + fs * 0.25); }
      }
    };
    fontsReady(s, layout, [wt + " 100px " + (function () { try { return cssOf(wm || box).fontFamily; } catch (e) { return "sans-serif"; } })()]);
    /* 1) vòng thu từ ngoài khung về dấu – phanh có vượt  2) dấu mở từ tâm bên trong vòng  3) vòng tan vào dấu */
    const d1 = num(o.ring, 0.8);
    const ov = ringEnd * (1 - num(o.overshoot, 0.14));            /* phanh: lao vào nhanh, vượt qua đích ~14 % rồi về */
    tl.fromTo(ring, { width: ring0, height: ring0 }, { width: ov, height: ov, duration: d1 * 0.72, ease: "expo.out" }, t);
    tl.fromTo(ring, { width: ov, height: ov }, { width: ringEnd, height: ringEnd, duration: d1 * 0.4, ease: "power2.inOut", immediateRender: false }, t + d1 * 0.72);
    tl.fromTo(mark, { clipPath: "circle(0% at 50% 50%)", scale: 0.82 }, { clipPath: "circle(75% at 50% 50%)", scale: 1, duration: 0.5, ease: "power3.out" }, t + d1 * 0.5);
    if (logo || o.keepRing === false) tl.fromTo(ring, { opacity: 1 }, { opacity: 0, duration: 0.3, ease: "power1.in", immediateRender: false }, t + d1 + 0.05);
    else tl.fromTo(ring, { scale: 1 }, { scale: 1.12, opacity: 0, duration: 0.4, ease: "power2.out", immediateRender: false }, t + d1 + 0.05);
    let end = t + d1 + 0.5;
    if (wm) {
      const t2 = t + d1 + 0.12, sd = num(o.shift, 0.62);
      tl.fromTo(box, { "--kl-p": 0 }, { "--kl-p": 1, duration: sd, ease: "power3.inOut" }, t2);
      const st = clamp(0.5 / Math.max(1, chars.length), 0.022, 0.05);
      chars.forEach((c, i) => {
        tl.fromTo(c, { xPercent: -115 }, { xPercent: 0, duration: 0.5, ease: "power3.out" }, t2 + sd * 0.35 + i * st);
      });
      end = t2 + sd * 0.35 + chars.length * st + 0.5;
      if (sub && CK.wipe) { CK.wipe(tl, sub, end - 0.1, { dir: "right", dur: 0.45, ease: "power3.out" }); end += 0.35; }
    }
    return end;
  });

  /* =====================================================================================================================
     xep-chong · Xếp chồng rồi xoè
     ===================================================================================================================== */
  /* cảnh tự diễn hoạt ô này? (cùng luật với applyPhotoFx – cảnh thắng) */
  const MOVE = ["clipPath", "opacity", "autoAlpha", "visibility", "x", "y", "xPercent", "yPercent", "left", "top", "filter", "webkitClipPath"];
  const owned = function (s, card, ph) {
    /* như applyPhotoFx: tween của cảnh trên chính ô, ảnh trong ô, hay khung bao ô (tới .ck-stage). Lớp phủ / nhãn anh em trong khung thì không tính –
       chúng đi theo tấm */
    const stage = s.$(".ck-stage") || s.root, chain = [];
    for (let n = ph; n && n !== stage && n !== s.root; n = n.parentNode) chain.push(n);
    const kids = Array.from(ph.querySelectorAll("*")).filter((e) => !e.classList.contains("ck-cam"));
    const mine = (x) => x && x.nodeType === 1 && (chain.indexOf(x) >= 0 || kids.indexOf(x) >= 0);
    try {
      return s.tl.getChildren(true, true, false).some((tw) => {
        const tg = tw.targets ? tw.targets() : []; if (!tg.some(mine)) return false;
        const v = tw.vars || {}; return MOVE.some((k) => k in v) || (v.startAt && MOVE.some((k) => k in v.startAt));
      });
    } catch (e) { return false; }
  };
  /* tấm = tổ tiên cao nhất dưới .ck-stage chỉ chứa MỘT ô ảnh (khung ô có overflow ẩn thì cả khung đi cùng ảnh) */
  const cardOf = function (s, ph) {
    const stage = s.$(".ck-stage") || s.root; let c = ph;
    for (let n = ph.parentNode; n && n !== stage && n !== s.root; n = n.parentNode) { if (n.querySelectorAll(".ck-photo").length === 1) c = n; else break; }
    return c;
  };
  const groupSlots = function (s) {
    return s.$$(".ck-photo").filter((ph) => ph.querySelector(".ck-img, .ck-vid") && ph.getClientRects().length &&
      (!ph.hasAttribute("data-ck-pfx") || ph.getAttribute("data-ck-pfx") === "xep-chong"));
  };
  /* biến đổi RIÊNG của hiệu ứng: thuộc tính translate / rotate / scale của CSS qua biến --xs-* – cộng thêm vào transform của cảnh
     (cú giật / phóng của cảnh vẫn chạy nguyên, không tween nào giành nhau) */
  const XS = { x: ["--xs-x", "px"], y: ["--xs-y", "px"], rotation: ["--xs-r", "deg"], scale: ["--xs-s", ""] };
  const V = function (a) {
    const r = {};
    Object.keys(a).forEach((k) => { if (XS[k]) r[XS[k][0]] = XS[k][1] ? Math.round(a[k] * 100) / 100 + XS[k][1] : a[k]; else r[k] = a[k]; });
    return r;
  };
  add(CK, "xepChong", function (s, slots, o) {
    o = o || {};
    let phs = (slots ? Array.from(slots.length != null && !slots.nodeType ? slots : [slots]) : groupSlots(s)).filter(Boolean).slice(0, num(o.max, 9));
    let cards = phs.map((ph) => ({ ph, el: cardOf(s, ph) })).filter((c) => !owned(s, c.el, c.ph));
    const t = o.t != null ? Number(o.t) : s.at(o.at != null ? Number(o.at) : 0);
    const n = cards.length; if (!n) return t;
    const tl = s.tl, rng = CK.rng ? CK.rng(num(o.seed, 7 + n * 131)) : (() => { let k = 0; return () => ((k = (k * 9301 + 49297) % 233280) / 233280); })();
    cards.forEach((c) => { c.r = rectIn(c.el, s.root); c.ph.setAttribute("data-ck-pfx", "xep-chong"); });
    /* chế độ: các ô chồng lên nhau nhiều (hoặc chỉ một chỗ) → xoè quạt; ô trải lưới → chia về ô */
    let over = 0;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const a = cards[i].r, b = cards[j].r, ix = Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)), iy = Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
      over = Math.max(over, ix * iy / Math.max(1, Math.min(a.w * a.h, b.w * b.h)));
    }
    const mode = o.mode === "fan" || o.mode === "grid" ? o.mode : (over > 0.35 ? "fan" : "grid");
    /* chồng: tâm = giữa vùng các ô (hoặc o.stack "x y"), tấm trên chồng rộng ~ o.size */
    const ux0 = Math.min.apply(null, cards.map((c) => c.r.x)), ux1 = Math.max.apply(null, cards.map((c) => c.r.x + c.r.w));
    const uy0 = Math.min.apply(null, cards.map((c) => c.r.y)), uy1 = Math.max.apply(null, cards.map((c) => c.r.y + c.r.h));
    let Cx = clamp((ux0 + ux1) / 2, 300, W - 300), Cy = clamp((uy0 + uy1) / 2, 520, H - 640);
    if (o.stack) { const sp = list(o.stack); if (sp.length === 2) { Cx = sp[0]; Cy = sp[1]; } }
    const S = num(o.size, mode === "fan" ? 500 : 620), press = num(o.press, 6), shadow = "0px 18px 40px var(--ck-shadow, rgba(0,0,0,0.38))", none = "0px 0px 0px rgba(0,0,0,0)";
    const gap = num(o.gap, clamp(1.5 / n, 0.17, 0.34)), fall = num(o.fall, 0.4);
    cards.forEach((c, i) => {
      const r = c.r; c.sc = Math.min(S / r.w, (S * 1.3) / r.h, 2.4);
      c.rot = (rng() * 2 - 1) * 7; const jx = (rng() * 2 - 1) * 16, jy = (rng() * 2 - 1) * 12;
      c.dx = Cx - (r.x + r.w / 2) + jx; c.dy = Cy - (r.y + r.h / 2) + jy - i * 3;
      c.z0 = c.el.style.zIndex || ""; c.el.style.zIndex = String(30 + i);
      c.el.style.boxShadow = shadow; c.el.style.transformOrigin = "50% 50%";
      c.el.style.translate = "var(--xs-x, 0px) var(--xs-y, 0px)"; c.el.style.rotate = "var(--xs-r, 0deg)"; c.el.style.scale = "var(--xs-s, 1)";
    });
    /* A) rơi xuống chồng, lần lượt; mỗi lần chạm cả chồng lún «press» px rồi về */
    cards.forEach((c, i) => {
      const ta = t + i * gap, off = Cy + c.r.h * c.sc / 2 + 260;
      tl.fromTo(c.el, V({ x: c.dx + (rng() * 2 - 1) * 60, y: c.dy - off, rotation: c.rot * 2.4 + (i % 2 ? 9 : -9), scale: c.sc * 1.1 }),
        V({ x: c.dx, y: c.dy, rotation: c.rot, scale: c.sc, duration: fall, ease: "power3.in" }), ta);
      const hit = ta + fall;
      for (let j = 0; j <= i; j++) {
        const d = cards[j], k = press * (1 - (i - j) * 0.12);
        if (k <= 0) continue;
        tl.fromTo(d.el, V({ y: d.dy }), V({ y: d.dy + k, duration: 0.06, ease: "power2.out", immediateRender: false }), hit);
        tl.fromTo(d.el, V({ y: d.dy + k }), V({ y: d.dy, duration: 0.24, ease: "power2.out", immediateRender: false }), hit + 0.06);
      }
    });
    const tb = t + (n - 1) * gap + fall + 0.3 + num(o.hold, 0.25);
    /* B) chia về ô của cảnh (grid) hoặc xoè quạt (fan); tấm trên cùng đi trước */
    const dd = num(o.deal, 0.62), dst = clamp(0.5 / n, 0.05, 0.1);
    const fin = [];
    if (mode === "grid") {
      cards.forEach((c, i) => {
        const k = n - 1 - i, td = tb + k * dst;
        tl.fromTo(c.el, V({ x: c.dx, y: c.dy, rotation: c.rot, scale: c.sc }), V({ x: 0, y: 0, rotation: 0, scale: 1, duration: dd, ease: "power3.inOut", immediateRender: false }), td);
        tl.fromTo(c.el, { boxShadow: shadow }, { boxShadow: none, duration: dd, ease: "power2.in", immediateRender: false }, td);
        fin.push({ x: 0, y: 0, rotation: 0, scale: 1 });
      });
    } else {
      const ch = Math.max.apply(null, cards.map((c) => c.r.h * c.sc)), cw = Math.max.apply(null, cards.map((c) => c.r.w * c.sc));
      const R = ch * 1.25, half = W / 2 - 40;
      /* góc lớn nhất để tấm ngoài cùng (đã xoay) vẫn trong khung: (R + ch/2)·sin a + (cw/2)·cos a ≤ nửa khung */
      let maxA = 0; for (let a = 0; a <= 24; a += 0.5) { const r_ = a * Math.PI / 180; if ((R + ch / 2) * Math.sin(r_) + cw / 2 * Math.cos(r_) <= half) maxA = a; }
      const step = n > 1 ? Math.min(14, (2 * maxA) / (n - 1)) : 0;
      /* quạt nằm dưới chữ của cảnh: đỉnh quạt không lên quá đáy chữ phía trên chồng */
      let top = 0;
      (s._texts || []).concat(s.$$("[data-t]")).forEach((e) => { if (e && e.getClientRects().length && !e.classList.contains("ck-empty")) { const q = rectIn(e, s.root); if (q.y + q.h < Cy) top = Math.max(top, q.y + q.h); } });
      const cyF = clamp(Math.max(Cy, top + 40 + ch / 2 + ch * 0.04), 0, H - ch / 2 - 140);
      cards.forEach((c, i) => {
        const a = (i - (n - 1) / 2) * step, ar = a * Math.PI / 180;
        const f = { x: Cx - (c.r.x + c.r.w / 2) + R * Math.sin(ar), y: cyF - (c.r.y + c.r.h / 2) + R * (1 - Math.cos(ar)), rotation: a, scale: c.sc };
        tl.fromTo(c.el, V({ x: c.dx, y: c.dy, rotation: c.rot, scale: c.sc }), V(Object.assign({ duration: dd, ease: "power3.inOut", immediateRender: false }, f)), tb + i * dst * 0.5);
        fin.push(f);
      });
    }
    let end = tb + (n - 1) * dst + dd;
    /* C) kéo một tấm ra trước: grid – tấm lớn nhất (hoặc o.pick); fan – tấm giữa. Các tấm khác tối đi dưới một lớp --ck-veil */
    if (o.pick !== false && n > 1) {
      let p = o.pick != null ? clamp(Math.round(num(o.pick, 0)), 0, n - 1) : (mode === "fan" ? (n - 1) >> 1 : cards.reduce((b, c, i) => (c.r.w * c.r.h > cards[b].r.w * cards[b].r.h ? i : b), 0));
      const tp = end + 0.12, pc = cards[p], f = fin[p];
      tl.set(pc.el, { zIndex: 60 }, tp);
      if (mode === "grid") {
        tl.fromTo(pc.el, V({ scale: 1 }), V({ scale: Math.min(1.08, 1 + 48 / Math.max(pc.r.w, pc.r.h)), duration: 0.5, ease: "power3.out", immediateRender: false }), tp);
        tl.fromTo(pc.el, { boxShadow: none }, { boxShadow: shadow, duration: 0.5, ease: "power2.out", immediateRender: false }, tp);
      } else {
        tl.fromTo(pc.el, V(f), V({ x: f.x * 0.5 + (Cx - (pc.r.x + pc.r.w / 2)) * 0.5, y: f.y + pc.r.h * pc.sc * 0.05, rotation: 0, scale: f.scale * 1.1, duration: 0.55, ease: "power3.out", immediateRender: false }), tp);
      }
      cards.forEach((c, i) => {
        if (i === p) return;
        const v = mk(c.el, "position:absolute;inset:0;pointer-events:none;z-index:6;background:var(--ck-veil, #0b0b0b);opacity:0", "ck-xc-dim");
        tl.fromTo(v, { opacity: 0 }, { opacity: num(o.dim, 0.42), duration: 0.5, ease: "power2.out", immediateRender: false }, tp);
      });
      end = tp + 0.55;
    }
    cards.forEach((c) => tl.set(c.el, { zIndex: c.z0 || "auto" }, end + 0.01));
    return end;
  });

  /* =====================================================================================================================
     nhay-gan · Nhảy gần ba nấc  (+ sổ CK.fxPhoto cho xep-chong)
     ===================================================================================================================== */
  const REG = {};
  REG["nhay-gan"] = function (s, P, t, o) {
    const tl = s.tl, m = P.media; if (!m) return t;
    let lv = o.levels ? list(o.levels) : [1, 1.35, 1.8]; if (!lv.length) lv = [1, 1.35, 1.8];
    let bt = o.beats ? list(o.beats).map((x) => s.at(x)) : [];
    if (bt.length < lv.length) {
      const g = num(o.gap, clamp((s.D - t - 0.6) / lv.length, 0.45, 0.9));
      bt = lv.map((_, i) => (bt[i] != null ? bt[i] : t + i * g));
    }
    const drift = num(o.drift, 0.035), endT = Math.max(bt[bt.length - 1] + 0.4, s.D);
    m.style.transformOrigin = P.fx + "% " + P.fy + "%";
    lv.forEach((L, i) => {
      const a = bt[i], b = i + 1 < lv.length ? bt[i + 1] : endT;
      tl.fromTo(m, { scale: L }, { scale: L * (1 + drift), duration: Math.max(0.05, b - a), ease: "none", immediateRender: i === 0 }, a);
      if (o.flash && i > 0) {
        const f = mk(P.target, "position:absolute;inset:0;pointer-events:none;z-index:5;background:var(--ck-paper, var(--ck-white, #fff));opacity:0", "ck-ng-flash");
        tl.fromTo(f, { opacity: 0.6 }, { opacity: 0, duration: 0.14, ease: "power2.out", immediateRender: false }, a);
      }
    });
    return bt[bt.length - 1];
  };
  /* xep-chong trong sổ ảnh: applyPhotoFx gọi một lần cho mỗi ô – lần đầu dựng cả nhóm, các lần sau trả lại giây xong */
  const DONE = typeof WeakMap !== "undefined" ? new WeakMap() : null;
  REG["xep-chong"] = function (s, P, t, o) {
    if (DONE && DONE.has(s.root)) return DONE.get(s.root);
    const slots = groupSlots(s); if (slots.indexOf(P.ph) < 0) slots.unshift(P.ph);
    const end = CK.xepChong(s, slots, Object.assign({}, o, { t: t }));
    if (DONE) DONE.set(s.root, end);
    return end;
  };
  add(CK, "fxPhoto", {});
  Object.keys(REG).forEach((k) => add(CK.fxPhoto, k, REG[k]));
})();
