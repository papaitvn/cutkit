/* Phong cách «Bảng mẫu» – dụng cụ dùng chung cho các cảnh (window.BM) + hai kiểu chuyển cảnh. Mọi thứ là hàm của thời gian
   timeline: chỉ fromTo / set trên s.tl, không hẹn giờ, không Math.random. Năng lượng 1–2: chậm, chắc tay – không rung / nảy / chớp.
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     bm-dat   ĐẶT TẤM MẪU: cả khung mới được đặt xuống bàn – hạ từ hơi cao (to 4 %), hơi xoay, rồi nằm phẳng (pre 0,6)
     bm-son   LƯỢT SƠN: một dải sơn ô liu lăn từ dưới lên, cảnh mới lộ ra sau mép dưới của dải (pre 0,7)
   Dụng cụ cho cảnh (cảnh riêng của phim cũng dùng được):
     BM.build(s, fn)                         dựng chữ, dựng lại khi phông nạp xong
     BM.flow / BM.fit / BM.shrink            vừa khung cho chữ CK.text (gốc VC.fit / HS.flow)
     BM.sw(host, mã, css, dày)               một MẪU VẬT THẬT: mã = go-soi | oc-cho | san-go | nhung | lanh | boucle | travertine |
                                             terrazzo | day | vua | #mã-màu (mảng sơn)
     BM.lay(tl, el, t, o)                    CHỮ KÝ: đặt mẫu vật xuống bảng – hạ xuống, xoay nhẹ, nằm yên kèm bóng đổ
     BM.shades(hex, n)                       dải sắc độ của một màu sơn (từ nhạt tới đậm) cho thẻ màu
     BM.count(tl, el, giá trị, t, giây)      số đếm lên, giữ đúng «1.250», «4,8»
     BM.list(chuỗi) · BM.times(chuỗi, n, t0, gap)                                                                         */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const BM = { W: W, H: H };
  /* màu ô liu theo bộ áo: đọc --bm-olive của look.css / variant.css */
  Object.defineProperty(BM, "OLIVE", { enumerable: true, get: function () {
    try { const v = getComputedStyle(document.documentElement).getPropertyValue("--bm-olive").trim(); if (v) return v; } catch (e) { /* bỏ qua */ }
    return "currentColor"; } });
  const div = function (host, cls, css) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); if (cls) e.className = cls; e.style.cssText = css || ""; host.appendChild(e); return e; };
  BM.div = div;

  const FONTS = ['600 80px "BM Sans"', '500 80px "BM Sans"', 'italic 400 80px "BM Serif"', '400 80px "BM Sans"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮỀ 0123"); }); } catch (e) { /* bỏ qua */ }
  const fitLabels = function (s) {
    s.$$("[data-fitw]").forEach(function (el) { if (!el.getClientRects().length || !el.textContent) return; BM.shrink(el, Number(el.dataset.fitw), 28); });
  };
  BM.build = function (s, fn) {
    const run = function () {
      const before = new Set(s.tl.getChildren(false, true, true));
      fn(); fitLabels(s);
      return s.tl.getChildren(false, true, true).filter(function (c) { return !before.has(c); });
    };
    let made = run(), ok = true;
    try { ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮỀ 0123"); }); } catch (e) { ok = true; }
    if (!ok) {
      document.fonts.ready.then(function () {
        if (!s.root || !s.root.getClientRects().length) return;
        made.forEach(function (tw) { tw.kill(); });
        made = run();
        if (s.v.fxText) CK.applyTextFx(s, String(s.v.fxText));
      });
    }
  };
  BM.fs = function (el) { return parseFloat(getComputedStyle(el).fontSize) || 0; };
  BM.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; let fs = parseFloat(getComputedStyle(el).fontSize), guard = 90;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && el.offsetHeight > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  const splitWorst = function (raw, units, maxW) {
    const parts = raw.split("|"); let worst = -1, w = maxW + 1;
    units.forEach(function (u, i) { if (u.offsetWidth > w) { w = u.offsetWidth; worst = i; } });
    if (worst < 0 || worst >= parts.length) return null;
    const line = parts[worst].trim(), plain = (x) => x.replace(/\*/g, "").length; let best = -1, bd = 1e9;
    for (let i = 1; i < line.length - 1; i++) if (line[i] === " ") { const d = Math.abs(plain(line.slice(0, i)) - plain(line.slice(i + 1))); if (d < bd) { bd = d; best = i; } }
    if (best < 0) return null;
    let a = line.slice(0, best), b = line.slice(best + 1);
    if ((a.split("*").length - 1) % 2) { a += "*"; b = "*" + b; }
    parts[worst] = a + "|" + b; return parts.join("|");
  };
  const flowAt = function (el, raw0, maxW, maxH, px, minPx) {
    let raw = raw0; el.style.fontSize = px + "px";
    let units = CK.text(el, raw, "line"), guard = 6;
    while (guard-- > 0 && units.length < 6) { const nr = splitWorst(raw, units, maxW); if (!nr) break; raw = nr; units = CK.text(el, raw, "line"); }
    BM.fit(el, maxW, minPx, maxH, px);
    return { raw: raw, fs: BM.fs(el) };
  };
  /* chữ lớn: giữ cỡ lớn và xuống dòng trước, chỉ thu cỡ khi hết chỗ */
  BM.flow = function (el, raw, maxW, maxH, startPx, minPx) {
    raw = String(raw == null ? "" : raw); let best = null;
    for (let px = startPx, k = 0; k < 6 && px >= minPx; k++, px = Math.round(px * 0.9)) {
      const r = flowAt(el, raw, maxW, maxH, px, minPx);
      if (!best || r.fs > best.fs + 0.5) best = { px: px, fs: r.fs };
      if (r.fs >= px - 0.5) break;
    }
    if (best) flowAt(el, raw, maxW, maxH, best.px, minPx);
    return Array.from(el.querySelectorAll(".ck-m-line > .ck-u"));
  };
  BM.shrink = function (el, maxW, minPx, startPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = startPx ? startPx + "px" : ""; let fs = parseFloat(getComputedStyle(el).fontSize), guard = 80;
    const prev = el.style.width; el.style.whiteSpace = "nowrap"; el.style.width = "max-content";
    while (guard-- > 0 && fs > minPx && el.offsetWidth > maxW + 1) { fs = Math.max(minPx, fs * 0.95); el.style.fontSize = fs + "px"; }
    el.style.width = prev;
    return fs;
  };
  BM.list = function (str) { const s = String(str == null ? "" : str); return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean); };
  BM.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };
  BM.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  BM.count = function (tl, el, v, t, dur) {
    const p = BM.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.8, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };

  /* ---------- mẫu vật ---------- */
  const MATS = { "go-soi": "bm-oaksw", "oak": "bm-oaksw", "oc-cho": "bm-walnutsw", "walnut": "bm-walnutsw", "san-go": "bm-parquetsw", "parquet": "bm-parquetsw",
    "nhung": "bm-cord", "nhung-gan": "bm-cord", "lanh": "bm-linen", "vai-lanh": "bm-linen", "boucle": "bm-boucle", "travertine": "bm-travertine", "da": "bm-travertine",
    "terrazzo": "bm-terrazzo", "da-mai": "bm-terrazzo", "day": "bm-jute", "coi": "bm-jute", "vua": "bm-plastersw", "son": "bm-paint" };
  BM.isPaint = function (key) { return /^#[0-9a-f]{3,8}$/i.test(String(key || "").trim()); };
  BM.sw = function (host, key, css, thick) {
    key = String(key || "go-soi").trim().toLowerCase();
    const paint = BM.isPaint(key), cls = paint ? "bm-paint" : (MATS[key] || "bm-oaksw");
    const e = div(host, "bm-sw " + cls + (thick ? " bm-thick" : ""), css);
    if (paint) e.style.setProperty("--c", key);
    return e;
  };
  /* đặt mẫu vật xuống: el đã có left/top/width/height; o.r = góc cuối (độ), o.dur, o.from = {x,y} lệch lúc bắt đầu */
  BM.lay = function (tl, el, t, o) {
    o = o || {}; const r = o.r || 0, f = o.from || {}, d = o.dur || 0.9;
    tl.fromTo(el, { x: f.x || 0, y: f.y == null ? -70 : f.y, scale: o.s0 || 1.07, rotation: r + (o.dr == null ? 4 : o.dr), transformOrigin: "50% 50%" },
      { x: 0, y: 0, scale: 1, rotation: r, duration: d, ease: o.ease || "power3.out" }, t);
    tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: Math.min(0.22, d * 0.3), ease: "none" }, t);
    return t + d;
  };
  BM.rot = function (tl, el, r) { tl.set(el, { rotation: r, transformOrigin: "50% 50%" }, 0); };
  /* dải sắc độ: k từ 0 (nhạt) tới 1 (đậm) quanh màu gốc */
  BM.mix = function (hex, k) {
    const h = String(hex).replace("#", ""), f = h.length === 3 ? h.split("").map((c) => c + c).join("") : h.slice(0, 6);
    const c = [0, 2, 4].map((i) => parseInt(f.slice(i, i + 2), 16));
    const tgt = k < 0.5 ? 255 : 0, a = k < 0.5 ? (0.5 - k) * 1.5 : (k - 0.5) * 1.1;
    const tw = k < 0.5 ? [250, 247, 240] : [22, 24, 16];
    return "rgb(" + c.map((v, i) => Math.round(v + ((tgt ? tw[i] : tw[i]) - v) * a)).join(",") + ")";
  };
  BM.shades = function (hex, n) { const out = []; for (let i = 0; i < n; i++) out.push(BM.mix(hex, n === 1 ? 0.5 : i / (n - 1))); return out; };

  /* ---------- chuyển cảnh ---------- */
  CK.enters["bm-dat"] = function (s, st) {
    const d = s.pre;
    s.tl.fromTo(st, { y: 70, scale: 1.045, rotation: 1.2, transformOrigin: "50% 40%", boxShadow: "0 60px 120px rgba(0,0,0,.5)" },
      { y: 0, scale: 1, rotation: 0, boxShadow: "0 0px 0px rgba(0,0,0,0)", duration: d, ease: "power3.out" }, 0);
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: d * 0.4, ease: "none" }, 0);
  };
  CK.enters["bm-son"] = function (s, st) {
    const d = s.pre, bh = 760;
    const band = div(s.root, "bm-paint", "position:absolute;left:-20px;width:" + (W + 40) + "px;top:0;height:" + bh + "px;z-index:60;pointer-events:none;--c:var(--bm-olive);box-shadow:0 -10px 30px rgba(0,0,0,.25)");
    s.tl.fromTo(band, { y: H }, { y: -bh - 10, duration: d, ease: "power2.inOut" }, 0);
    s.tl.fromTo(st, { clipPath: "inset(" + ((H + bh) / H * 100).toFixed(2) + "% 0 0 0)" }, { clipPath: "inset(-0.5% 0 0 0)", duration: d, ease: "power2.inOut" }, 0);
  };

  window.BM = BM;
})();
