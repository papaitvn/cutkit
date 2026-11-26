/* Cutkit – HIỆU ỨNG SỐ LIỆU dùng chung (fx-library-plan bước 2 mục 5 «Data»). Nạp SAU kit.js; chỉ THÊM vào CK, không ghi đè khoá đã có.
   Khối dựng cho phong cách (người dùng gọi tên sau): CK.chart.count / ring / cols / line / moc / units / bars  +  sổ tên CK.data[id].
   Luật chung:
   - Màu CHỈ từ biến --ck-*: nét / chữ = currentColor (màu chữ của mặt nền mà cảnh đặt khối lên) hoặc o.fg = "--ck-…"; phần đầy = o.accent
     ("--ck-accent" mặc định); nền ray = color-mix của màu chữ. Phông: --ck-font-display (số) / --ck-font-body (nhãn). Không hex, không tên phông.
   - Cỡ từ tham số (x, y, w, h, size …), chữ tự co trong CK.ready. Hình học KHÔNG phụ thuộc phông → mọi tween tạo một lần, tất định.
   - Không onUpdate ngoài phần chữ số đếm (CK.countTo – chữ thì không tween được): vòng = thuộc tính stroke-dashoffset + xoay dấu đầu;
     cột / thanh = scale + «xe chở nhãn» dịch theo % của chính nó; đường = từng đoạn thẳng tuyến tính, thời điểm từ nghịch đảo của ease chung.
   - Số viết kiểu Việt giữ nguyên cách người dùng viết («1.250» · «4,8» · «2,1 triệu» · «+12%» · «$40»): CK.parseNum / CK.fmtVal; tỉ lệ dùng
     p.amount (nên «900 nghìn» và «2,1 triệu» so được với nhau). 2 → 8 mốc đều dựng được.
   Gốc: so-lieu (SL.count/val, vong, cot, duong, o-dem), phong-kham cac-buoc (moc), xep-hang dua-so + so-lieu doi-so (thanh). */
(function () {
  const CK = window.CK; if (!CK) return;
  const add = (obj, k, v) => { if (!(k in obj)) obj[k] = v; };
  add(CK, "chart", {}); add(CK, "data", {});
  const X = {};                                           /* nội bộ */

  /* ---------- màu / chữ ---------- */
  const tok = (name, dflt) => (typeof name === "string" && /^--ck-[a-z0-9-]+$/i.test(name) ? "var(" + name + ")" : dflt);
  X.col = function (o) {
    const fg = tok(o.fg, "currentColor"), acc = tok(o.accent, "var(--ck-accent)");
    return { fg, acc, onAcc: tok(o.onAccent, "var(--ck-on-accent, var(--ck-bg))"),
      track: "color-mix(in srgb, " + fg + " " + (o.trackMix || 14) + "%, transparent)",
      soft: "color-mix(in srgb, " + fg + " " + (o.softMix || 34) + "%, transparent)",
      muted: "color-mix(in srgb, " + fg + " 66%, transparent)",
      wash: "color-mix(in srgb, " + acc + " " + (o.areaMix || 22) + "%, transparent)" };
  };
  const NUMF = "font-family:var(--ck-font-display);font-weight:var(--ck-num-weight, 700);font-variant-numeric:lining-nums tabular-nums;line-height:1;white-space:nowrap;";
  const BODYF = "font-family:var(--ck-font-body);line-height:1.15;";
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const px = (x) => Math.round(x * 10) / 10 + "px";
  const box = (host, o, css) => CK.el(host, "position:absolute;left:" + px(o.x || 0) + ";top:" + px(o.y || 0) + ";width:" + px(o.w) + ";height:" + px(o.h) + ";" + (css || ""), o.cls || "ck-chart");
  /* CK.ready với danh sách phông lấy từ chính các phần tử (để chạy lại bố cục khi phông THẬT nạp xong – không có danh sách thì
     document.fonts có thể báo «loaded» trước khi phông của khối được yêu cầu, và chữ bị đo bằng phông dự phòng) */
  X.ready = function (s, els, fn) {
    const seen = {}, fonts = [];
    els.forEach(function (e) {
      if (!e || !e.ownerDocument) return; const cs = (e.ownerDocument.defaultView || window).getComputedStyle(e);
      const f = (cs.fontStyle === "italic" ? "italic " : "") + cs.fontWeight + " 64px " + cs.fontFamily;
      if (cs.fontFamily && !seen[f]) { seen[f] = 1; fonts.push(f); }
    });
    CK.ready(s, fn, fonts.length ? { fonts } : undefined);
  };
  const T = (s, o, dflt) => (o.t != null ? Number(o.t) : s.at(dflt == null ? 0.3 : dflt));
  const P = (v) => (v && typeof v === "object" && "ok" in v ? v : CK.parseNum(v));
  /* ease chung của đường / ô: thời điểm đạt tiến độ c (0..1) – nghịch đảo của ease (để chia thành đoạn tuyến tính mà vẫn «êm») */
  X.inv = function (ease, c) {
    c = clamp(c, 0, 1);
    if (ease === "sine.inOut") return Math.acos(1 - 2 * c) / Math.PI;
    if (ease === "sine.out") return Math.asin(c) * 2 / Math.PI;
    if (ease === "power1.inOut") return c < 0.5 ? Math.sqrt(c / 2) : 1 - Math.sqrt((1 - c) / 2);
    if (ease === "power1.out") return 1 - Math.sqrt(1 - c);
    if (ease === "power2.out") return 1 - Math.cbrt(1 - c);
    if (ease === "power2.inOut") return c < 0.5 ? Math.cbrt(c / 4) : 1 - Math.cbrt(2 * (1 - c)) / 2;
    return c;                                                             /* "none" (ease khác: coi như tuyến tính) */
  };

  /* CK.series(v) – «Nhãn: giá trị | Nhãn: giá trị» (hoặc «;»; mảng chuỗi / [{label, value}] / số) → [{label, p}] (chỉ mốc đọc được số).
     Nhãn tách ở dấu «:» hoặc «=» CUỐI (nhãn «Q1: 2024» vẫn đúng). Gốc: so-lieu SL.series. */
  add(CK, "series", function (v) {
    const items = Array.isArray(v) ? v : CK.list(v);
    return items.map(function (it) {
      if (it && typeof it === "object") return { label: String(it.label == null ? "" : it.label), p: P(it.value) };
      if (typeof it === "number") return { label: "", p: P(it) };
      const s = String(it), i = Math.max(s.lastIndexOf(":"), s.lastIndexOf("="));
      return { label: i >= 0 ? s.slice(0, i).trim() : "", p: P(i >= 0 ? s.slice(i + 1).trim() : s.trim()) };
    }).filter((d) => d.p.ok);
  });

  /* tách «tiền tố» + số + «hậu tố» thành ba span (phần chữ nhỏ hơn: o.fix); trả về phần tử nhận số (el nếu không tách) */
  X.split = function (el, p, o) {
    const pre = (p.pre || "").trim(), suf = (p.suf || "").trim();
    if (!p.ok || o.split === false || !(pre || suf)) return el;
    el.textContent = ""; const fix = "font-size:" + (o.fix || ".5em") + ";";
    const sp = (cls, css) => { const e = CK.el(el, css, cls, "span"); e.removeAttribute("data-layout-ignore"); return e; };
    if (pre) sp("ck-num-pre", fix).textContent = pre;
    const n = sp("ck-num-n", ""); n.textContent = p.num;
    if (suf) sp("ck-num-suf", fix).textContent = (/^\s/.test(p.suf) && !/^\s*%/.test(p.suf) ? " " : "") + suf;
    return n;
  };

  /* ---------- dem: ĐẾM SỐ ----------
     CK.chart.count(s, el, giá trị, t, {dur, ease, from, split, fix}) – el giữ sẵn chuỗi cuối (đo cỡ bằng nó), đếm from → giá trị, khung cuối = đúng chuỗi
     người viết. split (mặc định: có khi có tiền tố / hậu tố) → «tiền tố nhỏ» + số + «hậu tố nhỏ» (fix = cỡ phần chữ, mặc định .5em) – chỉ phần số chạy.
     Trả về {p, el (phần tử nhận số), t, dur, end}. */
  add(CK.chart, "count", function (s, el, v, t, o) {
    o = o || {}; const p = P(v), dur = o.dur || 1.2; t = t == null ? s.at(0.2) : t;
    const target = X.split(el, p, o);
    CK.countTo(s.tl, target, p, t, { dur, ease: o.ease, from: o.from, part: target === el ? "" : "num" });
    return { p, el: target, t, dur, end: t + dur };
  });
  /* chuỗi cuối của một số (để đo cỡ trước khi đếm) */
  X.finalText = (p) => (p.ok ? p.final : p.final || "");
  /* bản đếm có ghi chuỗi cuối để đo */
  X.count = function (s, el, p, t, o) {
    p = P(p);
    const r = CK.chart.count(s, el, p, t, o);
    if (r.el !== el) r.el.setAttribute("data-final", p.ok ? p.num : p.final);
    el.setAttribute("data-final-all", X.finalText(p));
    return r;
  };
  X.fit = function (el, maxW, minPx, startPx) {
    const n = el.querySelector(".ck-num-n");
    if (n) { const keep = n.textContent; n.textContent = n.getAttribute("data-final") || keep; const fs = CK.fitLine(el, maxW, minPx, startPx); el.style.width = ""; el.style.whiteSpace = "nowrap"; el._fw = el.offsetWidth; n.textContent = keep; return fs; }
    const keep = el.textContent; el.textContent = el.getAttribute("data-final-all") || keep;
    const fs = CK.fitLine(el, maxW, minPx, startPx); el.style.width = ""; el.style.whiteSpace = "nowrap"; el._fw = el.offsetWidth; el.textContent = keep; return fs;
  };

  /* ---------- vong: VÒNG LẤP ĐẦY ----------
     CK.chart.ring(s, host, {value, max, x, y, size, thick, arc (360 | 180–300 = đồng hồ), cap, marker, num, label, t, dur, ease, fg, accent})
     Cung chạy tới value / max (thuộc tính stroke-dashoffset trên pathLength 1 – dạng an toàn của CK.draw), dấu đầu cung xoay cùng tween,
     con số giữa vòng đếm cùng thời lượng + ease. Trả về {el, num, p, end}. Gốc: so-lieu vong.html (+ dấu đầu của net-so so.html). */
  add(CK.chart, "ring", function (s, host, o) {
    o = o || {}; const c = X.col(o), size = o.size || 720, th = o.thick || size * 0.1, r = (size - th) / 2, mid = size / 2;
    const arcDeg = clamp(Number(o.arc) || 360, 60, 360), a = arcDeg / 360, start = arcDeg >= 360 ? -90 : 90 + (360 - arcDeg) / 2;
    const p = P(o.value), mx = P(o.max == null || o.max === "" ? 100 : o.max);
    const full = mx.ok && mx.amount > 0 ? mx.amount : 100, frac = p.ok ? clamp(p.amount / full, 0, 1) : 0;
    const t = T(s, o), dur = o.dur || 1.6, ease = o.ease || "power2.out", cap = o.cap || "butt";
    const el = box(host, { x: o.x, y: o.y, w: size, h: size, cls: o.cls }, "color:" + c.fg + ";");
    const svg = CK.svg(el, "svg", { width: size, height: size, viewBox: "0 0 " + size + " " + size, style: "position:absolute;left:0;top:0;overflow:visible" });
    const circ = (cls, stroke) => CK.svg(svg, "circle", { class: cls, cx: mid, cy: mid, r: r, fill: "none", "stroke-width": th, "stroke-linecap": cap,
      transform: "rotate(" + start + " " + mid + " " + mid + ")", pathLength: "1", style: "stroke:" + stroke });
    const track = circ("ck-ring-track", c.track); track.setAttribute("stroke-dasharray", a + " 2");
    const arc = circ("ck-ring-arc", c.acc); arc.setAttribute("stroke-dasharray", "1 2"); arc.setAttribute("stroke-dashoffset", "1");
    s.tl.fromTo(arc, { attr: { "stroke-dashoffset": 1 } }, { attr: { "stroke-dashoffset": 1 - frac * a }, duration: dur, ease }, t);
    let mk = null;
    if (o.marker !== false && frac > 0) {                     /* dấu đầu cung: đĩa trên đường tâm nét, quay quanh tâm vòng */
      const arm = CK.el(el, "position:absolute;left:0;top:0;width:" + size + "px;height:" + size + "px;transform-origin:50% 50%;");
      const d = th * 0.46;
      mk = CK.el(arm, "position:absolute;left:" + px(mid - d / 2) + ";top:" + px(th / 2 - d / 2) + ";width:" + px(d) + ";height:" + px(d) + ";border-radius:50%;background:" + c.onAcc + ";");
      s.tl.set(arm, { rotation: start + 90, opacity: 0 }, 0);
      s.tl.set(arm, { opacity: 1 }, t);
      s.tl.fromTo(arm, { rotation: start + 90 }, { rotation: start + 90 + arcDeg * frac, duration: dur, ease, immediateRender: false }, t);
    }
    let num = null, lab = null, cnt = null;
    const inner = (size - th * 2) * (arcDeg >= 360 ? 0.8 : 0.86);
    if (o.num !== false) {
      const mid2 = CK.el(el, "position:absolute;left:0;top:0;width:" + size + "px;height:" + size + "px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;");
      num = CK.el(mid2, NUMF + "position:relative;font-size:" + px(o.numSize || size * 0.27) + ";color:" + c.fg + ";", "ck-ring-num");
      cnt = X.count(s, num, p, t, { dur, ease, fix: o.fix });
      if (o.label) { lab = CK.el(mid2, BODYF + "position:relative;margin-top:" + px(size * 0.025) + ";max-width:" + px(inner) + ";font-size:" + px(o.labelSize || Math.max(34, size * 0.06)) + ";color:" + c.muted + ";", "ck-ring-label"); CK.rich(lab, o.label); }
      if (arcDeg < 360) mid2.style.paddingTop = px(size * 0.12);
    }
    X.ready(s, [num, lab, num && num.querySelector(".ck-num-suf")], function () {
      if (num) X.fit(num, inner, 40, o.numSize || size * 0.27);
      if (lab) { CK.fitLine(lab, inner, 30, o.labelSize || Math.max(34, size * 0.06)); lab.style.width = ""; }
    });
    return { el, num: cnt && cnt.el, p, frac, t, end: t + dur };
  });

  /* ---------- cot: CỘT MỌC ----------
     CK.chart.cols(s, host, {series, x, y, w, h, hl (1..N; mặc định cột cao nhất; 0 = không tô riêng), t, dur, stagger, ease, labels, fg, accent})
     Cột scaleY từ đường đáy; nhãn số «đi xe» trên đỉnh cột (một hộp cao đúng bằng cột, dịch yPercent 100 → 0 cùng tween) và đếm cùng thời lượng.
     Cột tô riêng chậm 0,15 s. Trả về {el, end}. Gốc: so-lieu cot.html (màu là lớp, không hex; làn rộng theo N). */
  add(CK.chart, "cols", function (s, host, o) {
    o = o || {}; const c = X.col(o), data = CK.series(o.series), N = data.length, w = o.w || 900, h = o.h || 900;
    const el = box(host, o, "color:" + c.fg + ";"); if (!N) return { el, end: T(s, o) };
    const lane = w / N, bw = Math.min(o.maxBar || 300, lane * (o.fill || 0.72)), hasLab = o.labels !== false && data.some((d) => d.label);
    const lfs = o.labelSize || clamp(lane * 0.2, 30, 46), lh = hasLab ? lfs * 1.5 : 0;
    const vfs = o.valueSize || clamp(lane * 0.34, 38, 110), vh = vfs * 1.25;
    const top = Math.max(...data.map((d) => Math.max(0, d.p.amount)), 1e-9), room = h - lh - vh - 8;
    let hl = o.hl == null ? -1 : Number(o.hl) - 1; if (o.hl == null) { hl = 0; data.forEach((d, i) => { if (d.p.amount > data[hl].p.amount) hl = i; }); }
    const t0 = T(s, o, 0.25), dur = o.dur || 1.3, ease = o.ease || "power2.out", st = o.stagger == null ? Math.min(0.2, 1.1 / N) : o.stagger;
    const base = CK.el(el, "position:absolute;left:0;top:" + px(h - lh) + ";width:" + px(w) + ";height:" + px(Math.max(3, h * 0.004)) + ";background:" + c.fg + ";");
    CK.grow(s.tl, base, t0 - 0.3, { dur: 0.5, ease: "power2.inOut" });
    const nums = [], labs = []; let end = t0;
    data.forEach(function (d, i) {
      const ch = Math.max(6, Math.max(0, d.p.amount) / top * room), left = lane * i + (lane - bw) / 2, on = hl < 0 || i === hl;
      const col = CK.el(el, "position:absolute;left:" + px(left) + ";top:" + px(h - lh - ch) + ";width:" + px(bw) + ";height:" + px(ch) + ";background:" + (on ? c.acc : c.soft) + ";transform-origin:50% 100%;", "ck-col" + (i === hl ? " ck-hl" : ""));
      const ride = CK.el(el, "position:absolute;left:" + px(lane * i) + ";top:" + px(h - lh - ch) + ";width:" + px(lane) + ";height:" + px(ch) + ";", "ck-col-ride");
      const v = CK.el(ride, NUMF + "position:absolute;left:50%;bottom:100%;margin-bottom:" + px(vfs * 0.16) + ";transform:translateX(-50%);font-size:" + px(vfs) + ";color:" + c.fg + ";", "ck-col-val");
      const t = t0 + i * st + (i === hl && hl >= 0 && o.hl !== 0 ? 0.15 : 0);
      s.tl.fromTo(col, { scaleY: 0 }, { scaleY: 1, duration: dur, ease }, t);
      s.tl.fromTo(ride, { yPercent: 100 }, { yPercent: 0, duration: dur, ease }, t);
      s.tl.fromTo(v, { opacity: 0 }, { opacity: 1, duration: 0.2, ease: "none" }, t);
      X.count(s, v, d.p, t, { dur, ease, fix: o.fix || ".55em" }); nums.push(v);
      if (hasLab) { const l = CK.el(el, BODYF + "position:absolute;left:" + px(lane * i) + ";top:" + px(h - lh + lfs * 0.35) + ";width:" + px(lane) + ";text-align:center;white-space:nowrap;font-size:" + px(lfs) + ";color:" + c.muted + ";", "ck-col-lab"); l.textContent = d.label; labs.push(l);
        CK.wipe(s.tl, l, t, { dir: "right", dur: 0.4 }); }
      end = Math.max(end, t + dur);
    });
    X.ready(s, nums.slice(0, 1).concat(labs.slice(0, 1)), function () {
      nums.forEach((v) => X.fit(v, lane - 10, 28, vfs));
      labs.forEach((l) => { l.style.width = px(lane); CK.fitLine(l, lane - 8, 24, lfs); l.style.width = px(lane); l.style.textAlign = "center"; });
    });
    return { el, hl, end };
  });

  /* ---------- duong: ĐƯỜNG VẼ DẦN ----------
     CK.chart.line(s, host, {series, x, y, w, h, stroke, area, tip, dots, values ("ends"|"all"|"none"), labels, num (phần tử nhận con số chạy theo đầu đường),
       zero (đáy = 0), t, dur, ease ("power1.inOut" | "sine.inOut" | "none" …), fg, accent})
     Nét tự vẽ, CHẤM ĐẦU ĐƯỜNG chạy đúng trên nét, vùng dưới nét lộ theo, chấm mốc hiện khi đi qua, con số (num) đọc đúng giá trị tại đầu đường.
     Không onUpdate: mỗi đoạn là các tween tuyến tính (dashoffset, x / y, clip), mốc thời gian lấy từ nghịch đảo của ease chung.
     Gốc: so-lieu duong.html (SL.track) viết lại không callback. */
  add(CK.chart, "line", function (s, host, o) {
    o = o || {}; const c = X.col(o), data = CK.series(o.series), N = data.length, w = o.w || 900, h = o.h || 700;
    const el = box(host, o, "color:" + c.fg + ";"); if (!N) return { el, end: T(s, o) };
    const sw = o.stroke || clamp(w * 0.016, 6, 22), lfs = o.labelSize || clamp(w / Math.max(N, 4) * 0.2, 30, 42);
    const hasLab = o.labels !== false && data.some((d) => d.label), lh = hasLab ? lfs * 1.7 : 0;
    const vfs = o.valueSize || clamp(lfs * 1.45, 40, 64), padT = (o.values === "none" ? sw * 3 : vfs * 1.6), padX = o.padX == null ? Math.max(sw * 2, 22) : o.padX;
    const am = data.map((d) => d.p.amount), lo0 = Math.min(...am), hi = Math.max(...am), lo = o.zero ? Math.min(0, lo0) : lo0;
    const yTop = padT, yBot = h - lh - sw * 2;
    const xs = data.map((d, i) => (N > 1 ? padX + (w - 2 * padX) * i / (N - 1) : w / 2));
    const ys = am.map((v) => (hi > lo ? yBot - (v - lo) / (hi - lo) * (yBot - yTop) : (yTop + yBot) / 2));
    const svg = CK.svg(el, "svg", { width: w, height: h, viewBox: "0 0 " + w + " " + h, style: "position:absolute;left:0;top:0;overflow:visible" });
    let dd = ""; xs.forEach((x, i) => { dd += (i ? " L " : "M ") + x.toFixed(1) + " " + ys[i].toFixed(1); }); if (N === 1) dd += " L " + (xs[0] + 0.1) + " " + ys[0];
    let area = null;                                   /* vùng dưới nét: SVG riêng để clip theo hộp w × h (clip trên path sẽ theo hộp bao của path) */
    if (o.area !== false && N > 1) {
      area = CK.svg(el, "svg", { width: w, height: h, viewBox: "0 0 " + w + " " + h, style: "position:absolute;left:0;top:0;overflow:visible" });
      el.insertBefore(area, svg);
      CK.svg(area, "path", { d: dd + " L " + xs[N - 1].toFixed(1) + " " + (h - lh) + " L " + xs[0].toFixed(1) + " " + (h - lh) + " Z", style: "fill:" + c.wash + ";stroke:none" });
    }
    const axis = CK.el(el, "position:absolute;left:0;top:" + px(h - lh) + ";width:" + px(w) + ";height:" + px(Math.max(2, sw * 0.25)) + ";background:" + c.soft + ";");
    const path = CK.svg(svg, "path", { d: dd, fill: "none", "stroke-width": sw, "stroke-linejoin": "round", "stroke-linecap": "round", pathLength: "1", "stroke-dasharray": "1 2", "stroke-dashoffset": "1", style: "stroke:" + c.acc });
    const cum = [0]; for (let i = 1; i < N; i++) cum.push(cum[i - 1] + Math.hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1]));
    const L = Math.max(1e-6, cum[N - 1] || 0), t0 = T(s, o), dur = o.dur || Math.min(3.2, 1.2 + 0.25 * N), ease = o.ease || "power1.inOut";
    const at = (k) => t0 + dur * X.inv(ease, k);                       /* giây khi đầu đường tới tiến độ k */
    const tl = s.tl, tipD = o.tipSize || sw * 3, dotD = sw * 1.7;
    CK.grow(tl, axis, t0 - 0.35, { dur: 0.5, ease: "power2.inOut" });
    tl.set(path, { attr: { "stroke-dashoffset": 1 } }, 0);
    if (area) tl.set(area, { clipPath: "inset(0px " + px(w - xs[0]) + " 0px 0px)" }, 0);
    let tip = null;
    if (o.tip !== false) {
      tip = CK.el(el, "position:absolute;left:0;top:0;width:" + px(tipD) + ";height:" + px(tipD) + ";margin:" + px(-tipD / 2) + " 0 0 " + px(-tipD / 2) + ";border-radius:50%;background:" + c.acc + ";box-shadow:0 0 0 " + px(sw * 0.55) + " " + tok(o.ring, "var(--ck-bg)") + ";", "ck-line-tip");
      tl.set(tip, { x: xs[0], y: ys[0], opacity: 0 }, 0); tl.set(tip, { opacity: 1 }, t0 - 0.05);
    }
    const dots = [], vals = [], labs = [];
    const showVal = (i) => o.values === "all" || (o.values !== "none" && (N <= 5 || i === 0 || i === N - 1));
    data.forEach(function (d, i) {
      if (o.dots !== false) { const dt = CK.el(el, "position:absolute;left:" + px(xs[i] - dotD / 2) + ";top:" + px(ys[i] - dotD / 2) + ";width:" + px(dotD) + ";height:" + px(dotD) + ";border-radius:50%;background:" + c.fg + ";", "ck-line-dot"); dots.push(dt); }
      const al = N > 1 && i === 0 ? "left" : N > 1 && i === N - 1 ? "right" : "center", tx = al === "left" ? "0%" : al === "right" ? "-100%" : "-50%";
      const ax = al === "left" ? xs[i] - dotD / 2 : al === "right" ? xs[i] + dotD / 2 : xs[i];
      if (showVal(i) && !(o.num && i === N - 1 && o.values !== "all")) {
        const q = X.spot(xs, ys, i, X.estW(d.p.final, vfs), vfs * 1.1, w, h - lh, sw + dotD / 2);
        const v = CK.el(el, NUMF + "position:absolute;left:" + px(q.x) + ";top:" + px(q.y) + ";font-size:" + px(vfs) + ";color:" + c.fg + ";", "ck-line-val");
        v.textContent = d.p.final; vals.push([v, i]);
      }
      if (hasLab && (N <= 6 || i === 0 || i === N - 1)) {
        const l = CK.el(el, BODYF + "position:absolute;left:" + px(ax) + ";top:" + px(h - lh + lfs * 0.45) + ";transform:translateX(" + tx + ");white-space:nowrap;font-size:" + px(lfs) + ";color:" + c.muted + ";", "ck-line-lab");
        l.textContent = d.label; labs.push([l, i]);
      }
    });
    /* điểm i được đi qua lúc at(cum[i]/L) */
    const reach = (i) => (N > 1 ? at(cum[i] / L) : t0);
    labs.forEach(([l, i]) => { tl.set(l, { opacity: 0 }, 0); tl.set(l, { opacity: 1 }, Math.max(t0 - 0.3, reach(i) - 0.25)); });
    dots.forEach((dt, i) => { tl.set(dt, { opacity: 0 }, 0); tl.set(dt, { opacity: 1 }, reach(i)); });
    vals.forEach(([v, i]) => { tl.set(v, { opacity: 0 }, 0); tl.fromTo(v, { opacity: 0 }, { opacity: 1, duration: 0.25, ease: "none", immediateRender: false }, reach(i)); });
    /* con số đi cùng đầu đường: đếm từng đoạn, viết theo kiểu của mốc cuối */
    const last = data[N - 1].p, mult = last.mult || 1;
    const vv = am.map((x) => x / mult);
    const fake = (x) => Object.assign({}, last, { to: x, abs: Math.abs(x), amount: x * mult, num: CK.fmtNum(last, x), final: CK.fmtVal(last, x) });
    let numEl = o.num && o.num.nodeType ? o.num : null, cntEl = null;
    if (numEl) {
      cntEl = X.split(numEl, last, o);
      if (cntEl !== numEl) cntEl.setAttribute("data-final", last.num);
      numEl.setAttribute("data-final-all", last.final);
    }
    const part = numEl && cntEl !== numEl ? "num" : "";
    for (let i = 1; i < N; i++) {
      const a = reach(i - 1), b = reach(i), d = Math.max(0.001, b - a), lin = { duration: d, ease: "none", immediateRender: false };
      tl.fromTo(path, { attr: { "stroke-dashoffset": 1 - cum[i - 1] / L } }, Object.assign({ attr: { "stroke-dashoffset": 1 - cum[i] / L } }, lin), a);
      if (tip) tl.fromTo(tip, { x: xs[i - 1], y: ys[i - 1] }, Object.assign({ x: xs[i], y: ys[i] }, lin), a);
      if (area) tl.fromTo(area, { clipPath: "inset(0px " + px(w - xs[i - 1]) + " 0px 0px)" }, Object.assign({ clipPath: "inset(0px " + px(w - xs[i]) + " 0px 0px)" }, lin), a);
      if (cntEl) CK.countTo(tl, cntEl, i === N - 1 ? last : fake(vv[i]), a, { dur: d, ease: "none", from: vv[i - 1], part });
    }
    if (cntEl) cntEl.textContent = part ? CK.fmtNum(last, vv[0]) : CK.fmtVal(last, vv[0]);
    if (N === 1) { tl.fromTo(path, { attr: { "stroke-dashoffset": 1 } }, { attr: { "stroke-dashoffset": 0 }, duration: 0.3, immediateRender: false }, t0); }
    X.ready(s, labs.concat(vals).map((x) => x[0]).slice(0, 2).concat([numEl]), function () {
      const lw = N > 1 ? (w - 2 * padX) / (N - 1) : w;
      labs.forEach(([l]) => CK.fitLine(l, Math.max(120, lw * (N > 6 ? 2 : 0.96)), 24, lfs));
      vals.forEach(([v]) => CK.fitLine(v, Math.max(140, lw * 0.96), 26, vfs));
      labs.concat(vals).forEach(([e]) => { e.style.width = ""; e.style.whiteSpace = "nowrap"; });
    });
    return { el, xs, ys, tip, end: t0 + dur };
  });

  /* nhãn giá trị cạnh điểm i: thử trên / dưới × giữa / trái / phải, lấy chỗ đầu tiên không chạm nét và nằm trong hộp (ước bề rộng chữ) */
  X.estW = (str, fs) => String(str).length * fs * 0.56;
  X.spot = function (xs, ys, i, tw, th, W, H, g) {
    const x = xs[i], y = ys[i], segs = [];
    for (let j = Math.max(1, i - 1); j <= Math.min(xs.length - 1, i + 2); j++) segs.push([xs[j - 1], ys[j - 1], xs[j], ys[j]]);
    const hit = (r) => segs.some(([a, b, c, d]) => { for (let k = 0; k <= 24; k++) { const px_ = a + (c - a) * k / 24, py = b + (d - b) * k / 24;
      if (px_ > r.x - g * 0.6 && px_ < r.x + tw + g * 0.6 && py > r.y - g * 0.6 && py < r.y + th + g * 0.6) return true; } return false; });
    const cands = [[x - tw / 2, y - g - th], [x - tw - g * 0.5, y - g - th], [x + g * 0.5, y - g - th], [x + g * 0.5, y + g], [x - tw - g * 0.5, y + g], [x - tw / 2, y + g]];
    for (const [cx, cy] of cands) { const r = { x: cx, y: cy }; if (cx >= 0 && cx + tw <= W && cy >= 0 && cy + th <= H && !hit(r)) return r; }
    const r = { x: clamp(x - tw / 2, 0, Math.max(0, W - tw)), y: Math.max(0, y - g - th) }; return r;
  };

  /* ---------- moc: TRỤC MỐC ----------
     CK.chart.moc(s, host, {items («2019: Thành lập | 2021: Nhà máy 2»; phần trước «:» = đầu mốc, sau = lời), times (giây trên timeline, 1 mỗi mốc) | t + gap,
       axis "y" (dọc, mặc định) | "x" (ngang, nhãn trên / dưới xen kẽ), x, y, w, h, node, headSize, textSize, fg, accent})
     Ray mờ trải sẵn; đoạn tới mốc kế mọc NGAY TRƯỚC mốc của nó; nút đầy màu nhấn đúng lúc; đầu mốc quét ra, lời trồi lên (không mờ-rồi-trồi).
     Trả về {el, times, end}. Gốc: phong-kham cac-buoc.html (thời lượng đoạn lấy từ khoảng cách hai mốc). */
  add(CK.chart, "moc", function (s, host, o) {
    o = o || {}; const c = X.col(o), items = CK.list(o.items).slice(0, 8), n = items.length, w = o.w || 900, h = o.h || 1000, vert = o.axis !== "x";
    const el = box(host, o, "color:" + c.fg + ";"); if (!n) return { el, times: [], end: T(s, o) };
    const t0 = T(s, o, 0.2), gap = o.gap || Math.min(0.9, 2.4 / n);
    const times = Array.isArray(o.times) && o.times.length >= n ? o.times.map(Number) : items.map((_, i) => t0 + i * gap);
    const step = vert ? h / n : w / n;
    const nd = o.node || clamp(step * (vert ? 0.3 : 0.2), 30, 70), bd = Math.max(4, nd * 0.14), line = Math.max(4, nd * 0.12);
    const hfs = o.headSize || clamp(vert ? step * 0.34 : step * 0.3, 34, 96), tfs = o.textSize || clamp(hfs * 0.6, 28, 54);
    const pos = (i) => (vert ? { x: nd / 2, y: step * i + nd / 2 } : { x: step * i + step / 2, y: h / 2 });
    const p0 = pos(0), pN = pos(n - 1);
    const rail = (a, b) => (vert ? "left:" + px(a.x - line / 2) + ";top:" + px(a.y) + ";width:" + px(line) + ";height:" + px(b.y - a.y) + ";"
      : "left:" + px(a.x) + ";top:" + px(a.y - line / 2) + ";width:" + px(b.x - a.x) + ";height:" + px(line) + ";");
    if (n > 1) { const tr = CK.el(el, "position:absolute;" + rail(p0, pN) + "background:" + c.track + ";"); CK.grow(s.tl, tr, Math.max(0, times[0] - 0.5), { axis: vert ? "y" : "x", origin: vert ? "50% 0%" : "0% 50%", dur: 0.5, ease: "power2.inOut" }); }
    const rows = items.map(function (it, i) {
      const k = it.indexOf(":"), head = (k > 0 ? it.slice(0, k) : it).trim(), txt = k > 0 ? it.slice(k + 1).trim() : "";
      const q = pos(i);
      if (i > 0) {
        const sg = CK.el(el, "position:absolute;" + rail(pos(i - 1), q) + "background:" + c.acc + ";");
        const a = Math.max(times[i - 1] + 0.1, times[i] - 0.5), d = clamp(times[i] - a, 0.15, 0.5);
        CK.grow(s.tl, sg, a, { axis: vert ? "y" : "x", origin: vert ? "50% 0%" : "0% 50%", dur: d, ease: "power2.inOut" });
      }
      const node = CK.el(el, "position:absolute;left:" + px(q.x - nd / 2) + ";top:" + px(q.y - nd / 2) + ";width:" + px(nd) + ";height:" + px(nd) + ";border-radius:50%;border:" + px(bd) + " solid " + c.fg + ";background:" + tok(o.ring, "var(--ck-bg)") + ";", "ck-moc-node");
      const fill = CK.el(node, "position:absolute;left:" + px(bd * 0.6) + ";top:" + px(bd * 0.6) + ";right:" + px(bd * 0.6) + ";bottom:" + px(bd * 0.6) + ";border-radius:50%;background:" + c.acc + ";");
      CK.pop(s.tl, node, times[i] - 0.25, { from: 0.3, dur: 0.35, ease: "back.out(2)" });
      s.tl.fromTo(fill, { scale: 0 }, { scale: 1, duration: 0.4, ease: "power2.out" }, times[i]);
      const side = vert ? 0 : (i % 2 ? 1 : -1);
      const lw = vert ? w - nd - nd * 0.6 : step * 0.96;
      const lab = CK.el(el, "position:absolute;width:" + px(lw) + ";" + (vert ? "left:" + px(nd * 1.6) + ";top:" + px(q.y - hfs * 0.62) + ";"
        : "left:" + px(q.x - lw / 2) + ";text-align:center;" + (side < 0 ? "bottom:" + px(h - q.y + nd * 0.9) + ";" : "top:" + px(q.y + nd * 0.9) + ";")), "ck-moc-lab");
      const hd = CK.el(lab, NUMF + "position:relative;display:block;font-size:" + px(hfs) + ";color:" + c.fg + ";", "ck-moc-head"); hd.textContent = head; hd.removeAttribute("data-layout-ignore");
      let tu = [], tx = null;
      if (txt) { tx = CK.el(lab, BODYF + "position:relative;display:block;margin-top:" + px(hfs * 0.12) + ";font-size:" + px(tfs) + ";color:" + c.muted + ";", "ck-moc-text"); tx.removeAttribute("data-layout-ignore"); tu = CK.text(tx, txt, "line"); }
      CK.wipe(s.tl, hd, times[i] + 0.02, { dir: "right", dur: 0.45, ease: "power3.out" });
      if (tu.length) CK.rise(s.tl, tu, times[i] + 0.12, { dur: 0.6, stagger: 0.08 });
      return { hd, tx, lw };
    });
    X.ready(s, rows.length ? [rows[0].hd, rows[0].tx] : [], function () {
      rows.forEach(function (r) {
        CK.fitLine(r.hd, r.lw, 26, hfs); r.hd.style.width = ""; r.hd.style.whiteSpace = "nowrap";
        if (r.tx) CK.fitBox(r.tx, { w: r.lw, min: 24, h: vert ? Math.max(tfs * 1.2, step - hfs * 1.2) : tfs * 2.6, start: tfs });
      });
    });
    return { el, times, end: times[n - 1] + 0.6 };
  });

  /* ---------- o-dem: Ô SÁNG DẦN («7 trên 10») ----------
     CK.chart.units(s, host, {value, total, x, y, w, h, cols, shape "rect" | "dot", gap, ratio (cao / rộng tối đa của ô), num (phần tử đếm cùng nhịp),
       t, dur, drain (tắt dần từ cuối – giây trên timeline), fg, accent})
     k ô (k = value; value «70%» với total 10 → 7 ô) sáng lần lượt, rải đều trong dur; con số đếm TUYẾN TÍNH cùng dur nên ô và số luôn khớp.
     Trả về {el, k, total, end}. Gốc: so-lieu o-dem.html (+ drain của pixel PX.drain). */
  add(CK.chart, "units", function (s, host, o) {
    o = o || {}; const c = X.col(o), p = P(o.value), tp = P(o.total == null || o.total === "" ? 10 : o.total);
    const total = tp.ok ? clamp(Math.round(tp.amount), 1, 100) : 10;
    const pct = p.ok && /%/.test(p.suf || "") && total !== 100 ? p.amount / 100 * total : p.amount;
    const k = p.ok ? clamp(Math.round(pct), 0, total) : 0, w = o.w || 900, h = o.h || 700;
    const el = box(host, o, "color:" + c.fg + ";");
    const cols = o.cols || (total <= 5 ? total : total <= 10 ? Math.ceil(total / 2) : total <= 40 ? 10 : Math.ceil(Math.sqrt(total * w / h)));
    const rows = Math.ceil(total / cols), gap = o.gap == null ? clamp(w / cols * 0.08, 6, 22) : o.gap;
    const cw = (w - gap * (cols - 1)) / cols, ch = Math.min(cw * (o.ratio || (o.shape === "dot" ? 1 : 1.6)), (h - gap * (rows - 1)) / rows);
    const dot = o.shape === "dot", cs = dot ? Math.min(cw, ch) : 0, used = rows * ch + (rows - 1) * gap;
    const t0 = T(s, o, 0.4), dur = o.dur || clamp(0.14 * k + 0.4, 0.8, 2.2), each = Math.min(0.24, dur / Math.max(2, k));
    const fills = [];
    for (let i = 0; i < total; i++) {
      const cx = (i % cols) * (cw + gap) + (dot ? (cw - cs) / 2 : 0), cy = Math.floor(i / cols) * (ch + gap) + (h - used) / 2 + (dot ? (ch - cs) / 2 : 0);
      const cell = CK.el(el, "position:absolute;overflow:hidden;left:" + px(cx) + ";top:" + px(cy) + ";width:" + px(dot ? cs : cw) + ";height:" + px(dot ? cs : ch) + ";background:" + c.track + ";" + (dot ? "border-radius:50%;" : "border-radius:" + px(Math.min(cw, ch) * (o.round || 0)) + ";"), "ck-unit");
      const f = CK.el(cell, "position:absolute;inset:0;background:" + c.acc + ";transform-origin:50% 100%;");
      s.tl.set(f, { scaleY: 0 }, 0);
      if (i < k) fills.push(f);
    }
    CK.wipe(s.tl, Array.from(el.children), t0 - 0.5, { dir: "up", dur: 0.45, stagger: Math.min(0.025, 0.5 / total) });
    if (k) s.tl.fromTo(fills, { scaleY: 0 }, { scaleY: 1, duration: each, ease: "power2.out", stagger: k > 1 ? (dur - each) / (k - 1) : 0, immediateRender: false }, t0);
    if (o.num && o.num.nodeType) X.count(s, o.num, p, t0, { dur, ease: "none", fix: o.fix });
    if (o.drain != null && k) s.tl.to(fills.slice().reverse(), { scaleY: 0, duration: 0.18, ease: "power2.in", stagger: Math.min(0.12, 0.8 / k) }, Number(o.drain));
    return { el, k, total, t: t0, dur, end: t0 + dur };
  });

  /* ---------- thanh: THANH THEO GIÁ TRỊ ----------
     CK.chart.bars(s, host, {series, max (mặc định giá trị lớn nhất), sort (true = lớn trước), x, y, w, h, race (thời lượng ∝ giá trị), lead (chữ nhãn
       «dẫn đầu» bật ra ở thanh lớn nhất khi nó chạy xong), t, dur, stagger, ease, fg, accent})
     Bề dài ∝ value / max; nhãn số «đi xe» ở mũi thanh (hộp dài đúng bằng thanh dịch xPercent −100 → 0) và đếm cùng nhịp; thanh lớn nhất màu nhấn.
     Trả về {el, lead, end}. Gốc: xep-hang dua-so.html (onUpdate width / left → scaleX + xPercent), so-lieu doi-so.html. */
  add(CK.chart, "bars", function (s, host, o) {
    o = o || {}; const c = X.col(o); let data = CK.series(o.series).slice(0, 8);
    if (o.sort !== false && o.sort !== "no") data = data.map((d, i) => [d, i]).sort((a, b) => b[0].p.amount - a[0].p.amount || a[1] - b[1]).map((x) => x[0]);
    const n = data.length, w = o.w || 900, h = o.h || 800, el = box(host, o, "color:" + c.fg + ";"); if (!n) return { el, end: T(s, o) };
    const mxp = o.max != null && o.max !== "" ? P(o.max) : null, max = mxp && mxp.ok && mxp.amount > 0 ? mxp.amount : Math.max(...data.map((d) => d.p.amount), 1e-9);
    let lead = 0; data.forEach((d, i) => { if (d.p.amount > data[lead].p.amount) lead = i; });
    const rh = Math.min(h / n, o.rowMax || 240), nfs = o.labelSize || clamp(rh * 0.24, 28, 54), bh = o.bar || clamp(rh * 0.36, 16, 90), vfs = o.valueSize || clamp(bh * 0.95, 30, 84);
    const t0 = T(s, o, 0.35), dur = o.dur || 1.3, ease = o.ease || "power2.out", st = o.stagger == null ? Math.min(0.12, 0.8 / n) : o.stagger;
    const off = (h - rh * n) / 2, made = []; let tEnd = t0;
    data.forEach(function (d, i) {
      const y = off + i * rh, on = i === lead || o.hl === "all";
      const nm = CK.el(el, BODYF + "position:absolute;left:0;top:" + px(y) + ";white-space:nowrap;font-size:" + px(nfs) + ";color:" + c.fg + ";", "ck-bar-name"); nm.textContent = d.label;
      const by = y + nfs * 1.35;
      const bar = CK.el(el, "position:absolute;left:0;top:" + px(by) + ";width:0px;height:" + px(bh) + ";background:" + (on ? c.acc : c.soft) + ";transform-origin:0% 50%;", "ck-bar");
      const ride = CK.el(el, "position:absolute;left:0;top:" + px(by) + ";width:0px;height:" + px(bh) + ";", "ck-bar-ride");
      const v = CK.el(ride, NUMF + "position:absolute;left:100%;top:50%;margin-left:" + px(bh * 0.3) + ";transform:translateY(-52%);font-size:" + px(vfs) + ";color:" + c.fg + ";", "ck-bar-val");
      const dd = o.race ? dur * (0.6 + 0.6 * d.p.amount / max) : dur, t = t0 + (o.race ? 0 : i * st);
      CK.wipe(s.tl, nm, t - 0.25, { dir: "right", dur: 0.4, ease: "expo.out" });
      s.tl.fromTo(bar, { scaleX: 0 }, { scaleX: 1, duration: dd, ease }, t);
      s.tl.fromTo(ride, { xPercent: -100 }, { xPercent: 0, duration: dd, ease }, t);
      s.tl.fromTo(v, { opacity: 0 }, { opacity: 1, duration: 0.2, ease: "none" }, t);
      X.count(s, v, d.p, t, { dur: dd, ease, fix: o.fix || ".6em" });
      if (i === lead) tEnd = t + dd;
      made.push({ bar, ride, v, d });
    });
    let tag = null;
    if (o.lead) {
      const L = made[lead]; tag = CK.el(L.ride, BODYF + "position:absolute;right:" + px(bh * 0.25) + ";top:50%;margin-top:" + px(-nfs * 0.62) + ";padding:0 " + px(nfs * 0.4) + ";font-weight:700;white-space:nowrap;font-size:" + px(nfs * 0.8) + ";line-height:" + px(nfs * 1.24) + ";color:" + c.onAcc + ";", "ck-bar-tag");
      tag.textContent = o.lead; s.tl.set(tag, { opacity: 0 }, 0);
      s.tl.fromTo(tag, { opacity: 0, scale: 1.7 }, { opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2.4)", immediateRender: false }, tEnd);
    }
    X.ready(s, made.length ? [made[0].v, el.querySelector(".ck-bar-name")] : [], function () {
      let vw = 0;
      made.forEach((m) => { X.fit(m.v, w * 0.4, 26, vfs); vw = Math.max(vw, m.v._fw || m.v.offsetWidth); });
      const span = Math.max(w * 0.3, w - vw - bh * 0.5);
      made.forEach(function (m) {
        const bw = Math.max(6, span * clamp(m.d.p.amount / max, 0, 1)) + "px"; m.bar.style.width = bw; m.ride.style.width = bw;
      });
      el.querySelectorAll(".ck-bar-name").forEach((nm) => CK.fitLine(nm, w, 24, nfs));
      el.querySelectorAll(".ck-bar-name").forEach((nm) => { nm.style.width = ""; });
      if (tag && tag.offsetWidth > parseFloat(made[lead].ride.style.width) - bh * 0.4) { tag.style.right = "auto"; tag.style.left = "100%"; tag.style.marginLeft = px(made[lead].v.offsetWidth + bh * 0.6); }
    });
    return { el, lead, end: tEnd };
  });

  /* ---------- sổ tên (id trong fx.json, kind "data") ----------
     CK.data[id](s, host, o) – cùng chữ ký cho mọi khối; «dem» nhận o.el (phần tử số) hoặc tự tạo một khối số trong host. */
  add(CK.data, "dem", function (s, host, o) {
    o = o || {}; let el = o.el;
    if (!el) { el = box(host, { x: o.x, y: o.y, w: o.w || 900, h: o.h || 360 }, NUMF + "font-size:" + px(o.size || 300) + ";color:" + tok(o.fg, "currentColor") + ";"); }
    const r = X.count(s, el, o.value, T(s, o, 0.15), o);
    X.ready(s, [el], function () { X.fit(el, o.w || 900, o.min || 90, o.size || 300); });
    return r;
  });
  add(CK.data, "vong", (s, host, o) => CK.chart.ring(s, host, o));
  add(CK.data, "cot", (s, host, o) => CK.chart.cols(s, host, o));
  add(CK.data, "duong", (s, host, o) => CK.chart.line(s, host, o));
  add(CK.data, "moc", (s, host, o) => CK.chart.moc(s, host, o));
  add(CK.data, "o-dem", (s, host, o) => CK.chart.units(s, host, o));
  add(CK.data, "thanh", (s, host, o) => CK.chart.bars(s, host, o));
})();
