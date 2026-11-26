/* Cutkit – HIỆU ỨNG CHỮ MỚI, nhóm «new-text» (fx-library-plan bước 2.7: viết mới theo MÔ TẢ trong pro/notes/fx-candidates.md – không chép mã của ai).
   Nạp SAU kit.js; chỉ THÊM vào CK, không ghi đè khoá nào đã có.
   Hiệu ứng chữ (CK.fx, film.json "fx": {"text": "<id>"}): mo-giua · tu-dau · thu-nhan · cuon-tu · go-sua · cuon-so.
   Hàm cho phong cách mới gọi thẳng: CK.moGiua · CK.tuDau · CK.thuNhan · CK.cuonTu · CK.goSua · CK.cuonSo (+ CK.data["cuon-so"]) · CK.fxVar.
   Từ thay thế (cuon-tu: các từ cuộn qua; go-sua: chữ gõ trước rồi xoá) lấy từ BIẾN CẢNH «fxAlt», nhiều từ ngăn bằng «|» (CK.list):
     film.json hiện nay: "vars": {"fxAlt": "tốt|hời"}  ·  đề xuất cho bộ dựng: "fx": {"text": "cuon-tu", "alt": "tốt|hời"} → biến fxAlt.
   Màu chỉ từ biến --ck-* / currentColor, cỡ từ đo đạc hoặc em; tất định (không ngẫu nhiên, không hẹn giờ); phần tử tạo bằng el.ownerDocument.
   Chuyển động dọc qua mặt nạ luôn ≥ 130 % và mọi clip đều chừa khoảng trên / dưới – dấu chồng (Ẫ Ộ Ữ) không bao giờ bị cắt.
   Số đo phụ thuộc phông (vị trí từ đầu, bề rộng ô từ) được đo LÚC TWEEN BẮT ĐẦU CHẠY (giá trị dạng hàm, immediateRender: false), tức sau khi phông đã nạp. */
(function () {
  if (typeof CK === "undefined") return;
  const add = (obj, key, val) => { if (obj && !(key in obj)) obj[key] = val; };
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const docOf = (n) => (n && n.ownerDocument) || document;
  const cssOf = (el) => ((el.ownerDocument && el.ownerDocument.defaultView) || window).getComputedStyle(el);
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const span = (doc, cls, css, txt) => { const e = doc.createElement("span"); if (cls) e.className = cls; if (css) e.style.cssText = css; if (txt != null) e.textContent = txt; return e; };
  const deco = (e) => { e.setAttribute("data-layout-ignore", ""); e.setAttribute("aria-hidden", "true"); return e; };
  /* số đo «sống»: đo ngay lúc dựng cảnh (bố cục đã có) và đo lại lúc tween chạy nếu phần tử đang được bày ra (phông đã nạp, cỡ chữ đã co);
     cảnh đang ẩn (offsetWidth = 0 – host ngoài thời gian của nó) thì dùng số đo lúc dựng. fn trả null khi không đo được. */
  const live = function (fn) { const first = fn(); return () => fn() || first || { x: 0, y: 0, s: 1 }; };
  /* vị trí node trong anc, KHÔNG tính transform (chuỗi offsetParent); anc không nằm trong chuỗi thì đo bằng khung + bù tỉ lệ */
  const offIn = function (node, anc) {
    let x = 0, y = 0, n = node;
    while (n && n !== anc) { x += n.offsetLeft || 0; y += n.offsetTop || 0; n = n.offsetParent; }
    if (n === anc) return { x, y };
    const r = node.getBoundingClientRect(), a = anc.getBoundingClientRect(), k = (anc.offsetWidth ? a.width / anc.offsetWidth : 1) || 1;
    return { x: (r.left - a.left) / k, y: (r.top - a.top) / k };
  };
  const rootOf = (el) => (el.closest && el.closest("[data-composition-id]")) || docOf(el).body;
  /* giờ bắt đầu sớm nhất của các tween (còn sống) nhắm vào các phần tử này hoặc con của chúng */
  const starts = (tl, nodes) => tl.getChildren(true, true, false)
    .filter((tw) => (tw.targets ? tw.targets() : []).some((x) => nodes.some((n) => x === n || (x && x.nodeType === 1 && n.contains(x)))))
    .map((tw) => tw.startTime());
  const stageOf = (el) => (el.closest && el.closest(".ck-stage")) || rootOf(el);
  const relative = (el) => { if (cssOf(el).position === "static") el.style.position = "relative"; };
  const lhRatio = function (el) { const c = cssOf(el), fs = parseFloat(c.fontSize) || 80, lh = parseFloat(c.lineHeight); return lh > 0 ? lh / fs : 1.2; };
  /* CSS dùng chung (con trỏ của go-sua) – chèn một lần vào đúng tài liệu */
  const css = function (doc) {
    if (doc.getElementById("ck-newtext-css")) return;
    const st = doc.createElement("style"); st.id = "ck-newtext-css";
    st.textContent = ".ck-gs-c{position:relative}" +
      ".ck-gs-c[data-cur='1']::after,.ck-gs-c[data-cur='pre']::before{content:'';position:absolute;top:.1em;bottom:.04em;width:max(3px,.07em);background:currentColor}" +
      ".ck-gs-c[data-cur='1']::after{left:100%;margin-left:.03em}.ck-gs-c[data-cur='pre']::before{right:100%;margin-right:.03em}";
    (doc.head || doc.documentElement).appendChild(st);
  };

  /* ---------- CK.fxVar(el, tên): biến cảnh cho hiệu ứng chữ – phần tử / tổ tiên có data-ck-<tên> → giá trị bộ dựng ghi trên host
     (data-variable-values) → mặc định khai báo trong cảnh (data-composition-variables). Không có thì "". */
  add(CK, "fxVar", function (el, key) {
    try {
      const a = "data-ck-" + key.replace(/^fx/, "").toLowerCase(), own = el.closest && el.closest("[" + a + "]");
      if (own) return own.getAttribute(a) || "";
      const host = el.closest && el.closest("[data-variable-values]");
      if (host) { const v = JSON.parse(host.getAttribute("data-variable-values") || "{}"); if (v[key] != null && v[key] !== "") return String(v[key]); }
      const dec = el.closest && el.closest("[data-composition-variables]");
      if (dec) { const d = (JSON.parse(dec.getAttribute("data-composition-variables") || "[]") || []).find((x) => x && x.id === key); if (d && d.default != null) return String(d.default); }
    } catch (e) { /* biến hỏng = không có */ }
    return "";
  });

  /* ---------- MỞ TỪ GIỮA: dòng mở ra từ chính giữa (0,34 s, nảy ~9 %), chữ lớn dần 0,4 → 1 cùng nhịp; hai thanh trơn màu nhấn bật ra hai
     mép dòng rồi thu lại. Viết mới từ mô tả (ý «mở từ tâm» của CK.wipe center-x). Không mờ, không trượt dọc.
     o: dur (0,34), stagger (0,12), bars (true), keep (false = mở xong hai thanh bật tiếp ra ngoài và tắt trong ~0,3 s; true = giữ thanh), color ("var(--ck-accent)"). */
  add(CK, "moGiua", function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const dur = o.dur || 0.34, st = o.stagger == null ? 0.12 : o.stagger, ease = o.ease || "back.out(1.5)";
    units.forEach(function (u, i) {
      const doc = docOf(u), m = u.parentNode, at = t + i * st;
      if (m && m.classList && m.classList.contains("ck-m")) m.style.overflow = "visible";       /* thanh nằm ngoài mép dòng */
      u.style.position = "relative";
      const inner = span(doc, "ck-mg-in", "display:inline-block");
      while (u.firstChild) inner.appendChild(u.firstChild);
      u.appendChild(inner);
      tl.fromTo(inner, { clipPath: "inset(-60% 50% -40% 50%)", scale: 0.4, transformOrigin: "50% 60%" },
        { clipPath: "inset(-60% -6% -40% -6%)", scale: 1, duration: dur, ease: ease }, at);
      tl.set(inner, { clipPath: "none" }, at + dur + 0.02);
      if (o.bars === false) return;
      const bar = (side) => deco(span(doc, "ck-mg-bar", "position:absolute;top:.06em;bottom:0;left:50%;width:max(3px,.06em);margin-left:-.03em;" +
        "pointer-events:none;transform-origin:50% 50%;background:" + (o.color || "var(--ck-accent)")));
      const L = bar(), R = bar(); u.appendChild(L); u.appendChild(R);
      tl.set([L, R], { opacity: 0 }, 0); tl.set([L, R], { opacity: 1 }, at);
      tl.fromTo(L, { left: "50%", marginLeft: "-0.03em" }, { left: "0%", marginLeft: "-0.24em", duration: dur, ease: ease }, at);
      tl.fromTo(R, { left: "50%", marginLeft: "-0.03em" }, { left: "100%", marginLeft: "0.18em", duration: dur, ease: ease }, at);
      if (!o.keep) {                                  /* mở xong: hai thanh tiếp tục bật ra ngoài và tắt hẳn – không đứng lại cạnh chữ */
        const go = at + dur + 0.06;
        tl.fromTo(L, { marginLeft: "-0.24em" }, { marginLeft: "-0.7em", duration: 0.26, ease: "power2.in", immediateRender: false }, go);
        tl.fromTo(R, { marginLeft: "0.18em" }, { marginLeft: "0.64em", duration: 0.26, ease: "power2.in", immediateRender: false }, go);
        tl.fromTo([L, R], { opacity: 1 }, { opacity: 0, duration: 0.22, ease: "power1.in", immediateRender: false }, go + 0.04);
      }
    });
    return t + dur + (units.length - 1) * st;
  });

  /* ---------- TỪ ĐẦU PHÓNG TO (năng lượng 3): từ đầu tiên hiện to ~2,3× giữa khung, vẫn đẩy vào thêm 6 % trong 0,4 s; rồi MỘT đường cong
     thu nó về đúng cỡ, đúng chỗ, trong lúc các từ còn lại lần lượt đẩy vào từ bên phải (trượt ngang sau mặt nạ của từng từ, không mờ).
     units = mảng .ck-u theo TỪ (CK.text … "word"). Một từ thì chỉ có nhịp phóng to → về chỗ. o: big (2,3), hold (0,4), move (0,6), stagger (0,05). */
  add(CK, "tuDau", function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const first = units[0], rest = units.slice(1), host = first.closest("[data-ck-text]") || first.parentNode.parentNode, stage = stageOf(first);
    const hold = o.hold || 0.4, mv = o.move || 0.6, st = o.stagger == null ? 0.05 : o.stagger;
    relative(host);
    if (first.parentNode.classList.contains("ck-m")) { first.parentNode.style.overflow = "visible"; first.parentNode.style.position = "relative"; first.parentNode.style.zIndex = "3"; }
    first.style.willChange = "auto";                                   /* chữ phóng to phải được vẽ lại nét, không phóng ảnh mờ */
    const g = live(function () {
      const w = first.offsetWidth, h = first.offsetHeight; if (!w || !h) return null;
      const p = offIn(first, host), e = offIn(host, stage);
      const SW = stage.offsetWidth || CK.W, S = clamp(Math.min(o.big || 2.3, (SW * 0.9) / w), 1, o.big || 2.3);
      return { x: SW / 2 - e.x - (p.x + w / 2), y: (host.offsetHeight || h) / 2 - (p.y + h / 2), s: S };
    });
    tl.set(first, { opacity: 0 }, 0); tl.set(first, { opacity: 1 }, t);
    tl.fromTo(first, { x: () => g().x, y: () => g().y, scale: () => g().s * 0.94, transformOrigin: "50% 55%" },
      { x: () => g().x, y: () => g().y, scale: () => g().s, duration: hold, ease: "sine.out", immediateRender: false }, t);
    tl.fromTo(first, { x: () => g().x, y: () => g().y, scale: () => g().s }, { x: 0, y: 0, scale: 1, duration: mv, ease: "expo.inOut", immediateRender: false }, t + hold);
    if (rest.length) tl.fromTo(rest, { xPercent: 125 }, { xPercent: 0, duration: 0.5, ease: "power3.out", stagger: st }, t + hold + mv * 0.35);
    return t + hold + mv + (rest.length ? 0.5 * 0.35 + rest.length * st : 0);
  });

  /* ---------- THU VỀ LÀM NHÃN (năng lượng 1): nhãn của cảnh (biến kicker – hoặc khối chữ đầu tiên nếu cảnh không có nhãn) hiện TO giữa khung
     như một tiêu đề, đứng một nhịp, rồi trong MỘT chuyển động 0,85 s thu nhỏ (~0,22) và bay về đúng ô nhãn (thường ở góc trên trái); nội dung
     chính của cảnh (các khối chữ dựng bằng CK.text) chỉ hiện ra sau khi nhãn đã về chỗ.
     CK.thuNhan(tl, el, t, o) → giây nhãn về chỗ. el = phần tử nhãn (giữ nguyên chữ). o: hold (0,55), move (0,85), big (4,5 = 1/0,22), y (tỉ lệ khung cho tâm dọc; mặc định giữa ô nhãn và tâm khung),
     wipe (true = nhãn lộ bằng đường quét; false = cảnh tự cho chữ vào, vd trồi lên trong mặt nạ). */
  add(CK, "thuNhan", function (tl, el, t, o) {
    o = o || {}; if (!el) return t;
    const doc = docOf(el), stage = stageOf(el), hold = o.hold || 0.55, mv = o.move || 0.85, appear = 0.36;
    /* đo chữ qua một khối nội tuyến vừa khít chữ; biến đổi CHÍNH phần tử nhãn (nền / khung của nhãn – thẻ màu – đi cùng chữ), quanh tâm chữ.
       transform sẵn có của nhãn (vd translateX(-50%) để căn giữa) được giữ làm gốc. */
    const node = span(doc, "ck-tn-in", "display:inline-block");
    while (el.firstChild) node.appendChild(el.firstChild);
    el.appendChild(node);
    el.style.willChange = "auto"; relative(el);
    const gp = (k, d) => { try { return Number(gsap.getProperty(el, k)) || d; } catch (e) { return d; } };
    const B = { x: gp("x", 0), y: gp("y", 0), s: gp("scale", 1) };
    const g = live(function () {
      const w = node.offsetWidth, h = node.offsetHeight; if (!w || !h) return null;
      const a = offIn(node, el), b = offIn(el, stage), p = { x: a.x + b.x, y: a.y + b.y };
      const SW = stage.offsetWidth || CK.W, SH = stage.offsetHeight || CK.H;
      const S = Math.max(1, Math.min(o.big || 4.5, (SW * 0.84) / w, (SH * 0.34) / h));
      /* tâm: giữa khung theo chiều ngang; theo chiều dọc giữa ô nhãn và tâm khung (o.y = tỉ lệ khung để ép đúng một chỗ) – chữ to nằm trên phần
         trang / nền của chính cảnh thay vì đè lên ảnh, rồi bay một quãng vừa phải về ô nhãn */
      const cy = o.y ? SH * o.y : (p.y + h / 2 + SH * 0.46) / 2;
      return { x: B.x + SW / 2 - (p.x + w / 2), y: B.y + cy - (p.y + h / 2), s: B.s * S, o: (a.x + w / 2).toFixed(1) + "px " + (a.y + h / 2).toFixed(1) + "px" };
    });
    if (cssOf(el).position !== "static") {               /* lúc to giữa khung: nằm trên các khối khác của cảnh; về chỗ thì trả lại thứ tự cũ */
      const z0 = el.style.zIndex || "";
      tl.set(el, { zIndex: 40 }, 0); tl.set(el, { zIndex: z0 === "" ? "auto" : z0 }, t + appear + hold + mv);
    }
    if (o.wipe !== false) {                               /* nhãn lộ ra bằng một đường quét ngang (chừa trên / dưới cho dấu chồng) */
      tl.set(el, { opacity: 0 }, 0); tl.set(el, { opacity: 1 }, t);
      tl.fromTo(el, { clipPath: "inset(-45% 104% -45% -4%)" }, { clipPath: "inset(-45% -4% -45% -4%)", duration: appear, ease: "power3.out" }, t);
      tl.set(el, { clipPath: "none" }, t + appear + 0.02);
    }
    tl.fromTo(el, { x: () => g().x, y: () => g().y, scale: () => g().s, transformOrigin: () => g().o },
      { x: () => g().x, y: () => g().y, scale: () => g().s * 1.03, duration: appear + hold, ease: "none", immediateRender: false }, t);
    tl.fromTo(el, { x: () => g().x, y: () => g().y, scale: () => g().s * 1.03 }, { x: B.x, y: B.y, scale: B.s, duration: mv, ease: "power3.inOut", immediateRender: false }, t + appear + hold);
    return t + appear + hold + mv;
  });
  const TN = typeof WeakMap !== "undefined" ? new WeakMap() : null;
  /* một kế hoạch cho cả cảnh: nhãn nào thu về, lúc nào bắt đầu, lúc nào nội dung được hiện */
  const tnPlan = function (tl, el, t) {
    const root = rootOf(el), have = TN && TN.get(root); if (have) return have;
    const texts = Array.from(root.querySelectorAll("[data-ck-text]")).filter((x) => !x.classList.contains("ck-empty"));
    let lab = root.querySelector('[data-t="kicker"]:not(.ck-empty)');
    if (lab && (!lab.textContent.trim() || lab.hasAttribute("data-ck-text"))) lab = null;
    const inside = (tw, n) => (tw.targets ? tw.targets() : []).some((x) => x === n || (x && x.nodeType === 1 && n.contains(x)));
    const kids = tl.getChildren(true, true, false);
    const pool = (lab ? [lab] : []).concat(texts), starts = kids.filter((tw) => pool.some((n) => inside(tw, n))).map((tw) => tw.startTime());
    const T0 = Math.min.apply(null, starts.concat([t]));
    const plan = { lab: lab || texts[0] || el, isText: !lab, T0: T0, land: T0 };
    if (lab) {                                            /* nhãn không dựng bằng CK.text: bỏ cách vào riêng của cảnh cho nhãn, thu nhãn về chỗ */
      kids.filter((tw) => inside(tw, lab)).forEach((tw) => tw.kill());
      gsap.set(lab, { clearProps: "transform,opacity,clipPath" });
      lab.querySelectorAll("*").forEach((x) => gsap.set(x, { clearProps: "transform,opacity,clipPath" }));
      plan.land = CK.thuNhan(tl, lab, T0);
    }
    if (TN) TN.set(root, plan);
    return plan;
  };

  /* ---------- CUỘN ĐỔI TỪ: câu đứng yên, MỘT ô từ cuộn dọc qua 2–4 từ thay thế (0,25 s chuyển + 0,45 s dừng mỗi từ; 70 % out-quint + 30 % out-back)
     rồi dừng ở từ cuối – chính từ *nhấn* của câu, đúng kiểu chữ nhấn của phong cách; bề rộng ô co giãn theo từng từ.
     CK.cuonTu(tl, el, chữ gốc, các từ thay thế, t, o). Ô từ = từ *nhấn* CUỐI của câu (không có thì từ cuối câu, tô --ck-accent).
     Không có từ thay thế → chỉ là chữ trồi lên từng dòng (troi). o: first (giây tới lần cuộn đầu, 0,85), move (0,25), rest (0,45), max (4). */
  const outQuint = (p) => 1 - Math.pow(1 - p, 5);
  const outBack = (p) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2); };
  const rollEase = (p) => 0.7 * outQuint(p) + 0.3 * outBack(p);
  const lastWordSpan = function (el) {                  /* câu không có *nhấn*: tách từ cuối câu thành một span */
    const doc = docOf(el), w = doc.createTreeWalker(el, 4, null); let n, last = null;
    while ((n = w.nextNode())) if (n.nodeValue.trim()) last = n;
    if (!last) return null;
    const m = last.nodeValue.match(/^([\s\S]*?)(\S+)(\s*)$/); if (!m) return null;
    const s = span(doc, "ck-ct-last", "color:var(--ck-accent)", m[2]);
    const p = last.parentNode; p.insertBefore(doc.createTextNode(m[1]), last); p.insertBefore(s, last); if (m[3]) p.insertBefore(doc.createTextNode(m[3]), last); p.removeChild(last);
    return s;
  };
  add(CK, "cuonTu", function (tl, el, raw, alts, t, o) {
    o = o || {}; const units = CK.text(el, raw, "line"); if (!units.length) return t;
    const end = CK.rise(tl, units, t, { dur: 0.9, stagger: 0.12 });
    const ems = el.querySelectorAll(".ck-em"), target = ems.length ? ems[ems.length - 1] : lastWordSpan(el);
    let list = CK.list(alts);
    if (!target || !list.length) return end;
    const fin = target.textContent.trim();
    if (list.length && list[list.length - 1].toLowerCase() === fin.toLowerCase()) list.pop();
    list = list.slice(-(o.max || 4)); if (!list.length) return end;
    const doc = docOf(el), up = o.travel || 170;            /* % chiều cao dòng mỗi lần cuộn (≥ 130) */
    const slot = span(doc, "ck-ct", "display:inline-block;position:relative;white-space:nowrap;clip-path:inset(-0.45em -0.14em -0.32em -0.04em)");
    const sizer = target.cloneNode(true); sizer.style.visibility = "hidden"; slot.appendChild(sizer);
    const items = list.map((w) => deco(span(doc, "ck-ct-alt", "position:absolute;left:0;top:0;white-space:nowrap", w)));
    const last = deco(target.cloneNode(true)); last.style.position = "absolute"; last.style.left = "0"; last.style.top = "0"; last.style.whiteSpace = "nowrap";
    items.push(last);
    items.forEach((x) => slot.appendChild(x));
    target.parentNode.replaceChild(slot, target);
    /* bề rộng ô theo em (đo lúc dựng; lúc chạy đo lại nếu đang hiện) – cỡ chữ co lại sau đó vẫn đúng tỉ lệ */
    const fsx = () => parseFloat(cssOf(slot).fontSize) || 80;
    const wEm = items.map((x) => (x.offsetWidth ? x.offsetWidth / fsx() : 0));
    const wOf = (x) => () => (x.offsetWidth ? x.offsetWidth / fsx() : wEm[items.indexOf(x)] || 1) + "em";
    tl.set(items.slice(1), { yPercent: up }, 0); tl.set(items[0], { yPercent: 0 }, 0);
    tl.set(slot, { width: wOf(items[0]), immediateRender: false }, 0);
    let at = t + (o.first || 0.85); const mvd = o.move || 0.25, rest = o.rest || 0.45;
    for (let k = 1; k < items.length; k++) {
      tl.fromTo(items[k - 1], { yPercent: 0 }, { yPercent: -up, duration: mvd, ease: rollEase, immediateRender: false }, at);
      tl.fromTo(items[k], { yPercent: up }, { yPercent: 0, duration: mvd, ease: rollEase, immediateRender: false }, at);
      tl.fromTo(slot, { width: wOf(items[k - 1]) }, { width: wOf(items[k]), duration: mvd, ease: "power3.out", immediateRender: false }, at);
      at += mvd + (k < items.length - 1 ? rest : 0);
    }
    tl.set(slot, { width: "auto" }, at + 0.05);            /* khung cuối: ô từ đúng bằng từ nhấn của câu */
    return Math.max(end, at);
  });

  /* ---------- GÕ SAI RỒI SỬA: gõ câu; tới ô từ thì gõ chữ A (15 ký tự/s), con trỏ nháy hai lần, xoá lùi A (20 ký tự/s), gõ chữ B mạnh hơn
     nhanh hơn (30 ký tự/s), rồi gõ nốt câu. B = từ *nhấn* cuối của câu (không có thì từ cuối), A = biến fxAlt (từ đầu tiên).
     Mở rộng «go» của kit (CK.type giữ nguyên): không có A thì đúng là «go». Con trỏ = vạch màu chữ, theo đúng ký tự vừa gõ.
     CK.goSua(tl, el, chữ gốc, A, t, o). o: cps (22 phần câu), cpsA (15), cpsDel (20), cpsB (30), blinks (2). */
  add(CK, "goSua", function (tl, el, raw, alt, t, o) {
    o = o || {}; const units = CK.text(el, raw, "char"); if (!units.length) return t;
    const A = String(alt == null ? "" : alt).trim();
    if (!A) return CK.type(tl, units, t, { cps: 26 });
    const doc = docOf(el); css(doc);
    units.forEach((u) => { u.classList.add("ck-gs-c"); const m = u.parentNode; if (m && m.classList.contains("ck-m")) m.style.overflow = "visible"; });
    let e = -1, b;
    for (let i = units.length - 1; i >= 0; i--) if (units[i].classList.contains("ck-em")) { e = i; break; }
    if (e < 0) { const lw = units[units.length - 1].parentNode.parentNode; e = units.length - 1; b = e; while (b > 0 && units[b - 1].parentNode.parentNode === lw) b--; }
    else { b = e; while (b > 0 && units[b - 1].classList.contains("ck-em")) b--; }
    const B = units.slice(b, e + 1), pre = units.slice(0, b), suf = units.slice(e + 1);
    const m0 = B[0].parentNode; m0.style.position = "relative";
    const ov = deco(span(doc, "ck-gs-a", "position:absolute;left:.08em;top:.38em;white-space:pre;pointer-events:none"));
    m0.appendChild(ov);
    const AU = Array.from(A).map((c) => { const s = span(doc, "ck-gs-c", "display:inline-block;white-space:pre", c); ov.appendChild(s); return s; });
    const all = units.concat(AU);
    tl.set(all, { opacity: 0, attr: { "data-cur": "0" } }, 0);
    let at = t, cur = null;
    const put = (n, v, time) => { if (cur && cur !== n) tl.set(cur, { attr: { "data-cur": "0" } }, time); tl.set(n, { attr: { "data-cur": v } }, time); cur = n; };
    const type = (list, cps) => list.forEach((n) => { tl.set(n, { opacity: 1 }, at); put(n, "1", at); at += 1 / cps; });
    const blink = (n, k) => { for (let i = 0; i < k; i++) { tl.set(n, { attr: { "data-cur": "0" } }, at + 0.2); tl.set(n, { attr: { "data-cur": "1" } }, at + 0.42); at += 0.44; } };
    put(pre.length ? pre[0] : B[0], "pre", at);
    type(pre, o.cps || 22);
    at += 0.06; type(AU, o.cpsA || 15);
    blink(AU[AU.length - 1], o.blinks == null ? 2 : o.blinks); at += 0.1;
    for (let i = AU.length - 1; i >= 0; i--) {
      at += 1 / (o.cpsDel || 20); tl.set(AU[i], { opacity: 0 }, at);
      if (i > 0) put(AU[i - 1], "1", at); else if (pre.length) put(pre[pre.length - 1], "1", at); else put(B[0], "pre", at);
    }
    at += 0.14; type(B, o.cpsB || 30);
    type(suf, o.cps || 26);
    const fin = at; const n = cur; blink(n, 2); tl.set(n, { attr: { "data-cur": "0" } }, at + 0.2);
    return fin;
  });

  /* ---------- SỐ CUỘN (công tơ mét): mỗi chữ số là một dải 0–9 dọc trượt tới số đích, các cột lệch nhịp (trái tới trước, phải quay nhiều vòng hơn);
     dấu ngăn kiểu Việt («1.250» · «4,8»), dấu +/−, tiền tố / hậu tố đứng yên. Đọc số bằng CK.parseNum – không phải một số thì giữ nguyên chữ.
     CK.cuonSo(tl, el, giá trị, t, o) – el nhận chuỗi người viết rồi được cuộn; trả {p, el, end}. o: dur (1,3 / cột), stagger (0,08), spins (3 = vòng tối đa).
     Bên trong một câu (hiệu ứng chữ «cuon-so»): mọi số trong chữ chính của cảnh cuộn, phần chữ còn lại trồi lên từng dòng. */
  const NUM_RE = /[+\-−]?\d[\d.,]*\d|[+\-−]?\d/g;
  const rollToken = function (doc, tok, lh, maxSpins) {
    const wrap = span(doc, "ck-cs", "display:inline-block;white-space:nowrap"), cols = [];   /* chữ số của chính phông (không ép tabular) – khung cuối y hệt chữ thường */
    const step = Math.max(1.32 * lh, lh + 0.36);        /* khoảng giữa hai chữ số trên dải (em) – ≥ 130 % dòng */
    Array.from(tok).forEach(function (c) {
      if (!/\d/.test(c)) { wrap.appendChild(span(doc, "ck-cs-fix", "", c)); return; }
      const col = span(doc, "ck-cs-col", "display:inline-block;position:relative;clip-path:inset(-0.12em -0.3em -0.12em -0.3em)");   /* hai bên rộng: chữ nghiêng / số rộng đi qua cột hẹp không bị xén */
      col.appendChild(span(doc, "", "visibility:hidden", c));
      const strip = deco(span(doc, "ck-cs-strip", "position:absolute;left:0;right:0;top:0;display:block;text-align:center"));
      col.appendChild(strip); wrap.appendChild(col); cols.push({ strip, d: Number(c), step });
    });
    const n = cols.length;
    cols.forEach(function (k, i) {                       /* trái → phải: 0, 1, 2, 3 vòng + số đích */
      k.spins = Math.min(maxSpins == null ? 3 : maxSpins, i); k.N = k.spins * 10 + k.d + 1;
      for (let j = 0; j < k.N; j++) k.strip.appendChild(span(doc, "", "display:block;height:" + k.step.toFixed(3) + "em", String(j % 10)));
      k.i = i; k.n = n;
    });
    return { wrap, cols };
  };
  const rollCols = function (tl, cols, t, o) {
    o = o || {}; const dur = o.dur || 1.3, st = o.stagger == null ? 0.08 : o.stagger; let end = t;
    cols.forEach(function (k) {
      const N = k.N;
      if (N <= 1) return;
      const at = t + k.i * st;
      tl.fromTo(k.strip, { yPercent: 0 }, { yPercent: (-100 * (N - 1)) / N, duration: dur, ease: o.ease || "power3.out" }, at);
      end = Math.max(end, at + dur);
    });
    return end;
  };
  /* mọi số trong một khối chữ → cấu trúc cuộn (bỏ qua «24/7», «8:30», «2-3», «3x4») */
  const rollText = function (root) {
    const doc = docOf(root), lh = lhRatio(root), w = doc.createTreeWalker(root, 4, null), nodes = []; let n, cols = [];
    while ((n = w.nextNode())) nodes.push(n);
    nodes.forEach(function (tn) {
      const s = tn.nodeValue; let m, last = 0, frag = null; NUM_RE.lastIndex = 0;
      while ((m = NUM_RE.exec(s))) {
        const before = s[m.index - 1] || "", after = s.slice(m.index + m[0].length, m.index + m[0].length + 2);
        if (/[/:x×\-–]/.test(before) || /^[/:x×\-–]\d/.test(after) || !CK.parseNum(m[0]).ok) continue;
        frag = frag || doc.createDocumentFragment();
        if (m.index > last) frag.appendChild(doc.createTextNode(s.slice(last, m.index)));
        const r = rollToken(doc, m[0], lh, 3); frag.appendChild(r.wrap); cols = cols.concat(r.cols); last = m.index + m[0].length;
      }
      if (!frag) return;
      if (last < s.length) frag.appendChild(doc.createTextNode(s.slice(last)));
      tn.parentNode.replaceChild(frag, tn);
    });
    return cols;
  };
  add(CK, "cuonSo", function (tl, el, v, t, o) {
    o = o || {}; const p = CK.parseNum(v); el.textContent = p.final;
    if (!p.ok) return { p, el, end: t };
    const doc = docOf(el), i = p.final.indexOf(p.num); if (i < 0) return { p, el, end: t };
    el.textContent = "";
    if (i > 0) el.appendChild(doc.createTextNode(p.final.slice(0, i)));
    const r = rollToken(doc, p.num, lhRatio(el), o.spins); el.appendChild(r.wrap);
    if (i + p.num.length < p.final.length) el.appendChild(doc.createTextNode(p.final.slice(i + p.num.length)));
    return { p, el, end: rollCols(tl, r.cols, t, o) };
  });
  /* khối số liệu cùng chữ ký CK.data[id](s, host, o): o.el (phần tử số có sẵn) hoặc tự tạo một khối số trong host (x, y, w, size, value, t). */
  if (CK.data) add(CK.data, "cuon-so", function (s, host, o) {
    o = o || {}; let el = o.el;
    if (!el) {
      el = CK.el(host, "position:absolute;left:" + (o.x || 90) + "px;top:" + (o.y || 700) + "px;width:" + (o.w || 900) + "px;font-family:var(--ck-font-display);" +
        "font-size:" + (o.size || 300) + "px;line-height:1;text-align:center;white-space:nowrap;color:currentColor", "ck-cs-box");
      el.removeAttribute("data-layout-ignore");
    }
    const r = CK.cuonSo(s.tl, el, o.value, o.t == null ? s.at(0.15) : o.t, o);
    if (!o.el && CK.ready && CK.fitLine) CK.ready(s, function () { CK.fitLine(el, o.w || 900, o.min || 90, o.size || 300); });
    return r;
  });

  /* ---------- đăng ký hiệu ứng chữ có tên (CK.applyTextFx gọi fx(tl, el, chữ gốc, t)) ---------- */
  if (!CK.fx) return;
  add(CK.fx, "mo-giua", (tl, el, raw, t) => CK.moGiua(tl, CK.text(el, raw, "line"), t));
  /* cảnh có nhiều khối chữ (vd mỗi dòng một khối): chỉ khối ĐẦU TIÊN phóng to từ đầu; các khối sau chỉ đẩy từ vào, nối sau cú thu về */
  const TD = typeof WeakMap !== "undefined" ? new WeakMap() : null;
  add(CK.fx, "tu-dau", function (tl, el, raw, t) {
    const root = rootOf(el), texts = Array.from(root.querySelectorAll("[data-ck-text]")).filter((x) => !x.classList.contains("ck-empty"));
    let pl = TD && TD.get(root);
    if (!pl) { pl = { first: texts[0] || el, T0: Math.min.apply(null, starts(tl, texts).concat([t])), n: 0 }; if (TD) TD.set(root, pl); }
    const units = CK.text(el, raw, "word");
    if (el === pl.first) return CK.tuDau(tl, units, pl.T0);
    pl.n++;
    const at = Math.max(t, pl.T0 + 0.4 + 0.6 * 0.35 + 0.18 + pl.n * 0.1);
    tl.fromTo(units, { xPercent: 125 }, { xPercent: 0, duration: 0.5, ease: "power3.out", stagger: 0.05 }, at);
    return at + 0.5 + units.length * 0.05;
  });
  add(CK.fx, "thu-nhan", function (tl, el, raw, t) {
    const plan = tnPlan(tl, el, t), units = CK.text(el, raw, "line");
    if (plan.isText && el === plan.lab) {                 /* cảnh không có nhãn: khối chữ đầu tiên tự thu về chỗ của nó */
      CK.rise(tl, units, plan.T0, { dur: 0.6, stagger: 0.1 });
      plan.land = CK.thuNhan(tl, el, plan.T0, { wipe: false, big: 2.2 });
      return;
    }
    CK.rise(tl, units, Math.max(t, plan.land - 0.05), { dur: 0.8, stagger: 0.12 });
  });
  add(CK.fx, "cuon-tu", (tl, el, raw, t) => CK.cuonTu(tl, el, raw, CK.fxVar(el, "fxAlt"), t));
  add(CK.fx, "go-sua", (tl, el, raw, t) => CK.goSua(tl, el, raw, CK.list(CK.fxVar(el, "fxAlt"))[0] || "", t));
  add(CK.fx, "cuon-so", function (tl, el, raw, t) {
    const units = CK.text(el, raw, "line"), end = CK.rise(tl, units, t, { dur: 0.85, stagger: 0.12 });
    units.forEach((u, i) => rollCols(tl, rollText(u), t + 0.15 + i * 0.12));
    return end;
  });
})();
