/* Cutkit – HIỆU ỨNG CHỮ CÓ TÊN, nhóm «Text» (fx-library-plan bước 2 mục 6). Nạp SAU kit.js; chỉ THÊM vào CK, không ghi đè khoá nào đã có.
   Hiệu ứng chữ (CK.fx, film.json "fx": {"text": "<id>"}): so-le · chay-ngang · in-xuong · khoi-hop · viet-tay.
   Hàm dùng chung (phong cách mới gọi thẳng): CK.soLe · CK.chayNgang · CK.inXuong · CK.khoiHop · CK.vietTay · CK.slamOpts.
   Màu chỉ từ biến --ck-*, cỡ từ đo đạc; tất định (không ngẫu nhiên, không hẹn giờ); phần tử tạo bằng el.ownerDocument.
   Chuyển động dọc qua mặt nạ luôn ≥ 130 % và mọi clip đều chừa khoảng trên / dưới – dấu chồng (Ẫ Ộ Ữ) không bao giờ bị cắt. */
(function () {
  if (typeof CK === "undefined") return;
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const add = (obj, key, val) => { if (!(key in obj)) obj[key] = val; };
  const docOf = (n) => (n && n.ownerDocument) || document;
  const fsOf = (el) => { try { return parseFloat(((el.ownerDocument && el.ownerDocument.defaultView) || window).getComputedStyle(el).fontSize) || 80; } catch (e) { return 80; } };
  const pick = (v, i, dflt) => (Array.isArray(v) ? v[i % v.length] : (v == null ? dflt : v));
  const masks = (units) => units.map((u) => u.parentNode);

  /* ---------- SO LE HAI PHÍA: mỗi dòng lao ra từ sau mép mặt nạ, bên trái / bên phải xen kẽ, vượt nhẹ rồi về chỗ – không mờ.
     Gốc: san-dien SD.snap (bốn hướng, một tween) + độ vượt của xe-may XM.lines + mảng hướng theo dòng của nong-san NS.slide.
     o: from = "alt" (mặc định: trái, phải, trái…) | "left" | "right" | "up" | "down" | mảng theo dòng; over (px vượt, mặc định 0,1 em);
        dur, stagger, ease. Ngang: đi hết bề rộng mặt nạ (dòng căn giữa cũng khuất hẳn). Dọc: ≥ 130 % chiều cao dòng. */
  add(CK, "soLe", function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const dur = o.dur || 0.5, st = o.stagger == null ? 0.12 : o.stagger, ease = o.ease || "power4.out";
    units.forEach(function (u, i) {
      let f = pick(o.from, i, "alt"); if (f === "alt") f = i % 2 ? "right" : "left";
      const m = u.parentNode, at = t + i * st, over = o.over == null ? Math.round(fsOf(u) * 0.1) : o.over;
      if (f === "up" || f === "down") {
        const sg = f === "down" ? -1 : 1, from = Math.max(130, o.dist || 130);
        tl.fromTo(u, { yPercent: sg * from, y: 0 }, { yPercent: 0, y: -sg * over * 0.5, duration: dur * 0.72, ease: ease }, at);
        tl.fromTo(u, { y: -sg * over * 0.5 }, { y: 0, duration: dur * 0.28, ease: "power2.inOut", immediateRender: false }, at + dur * 0.72);
        return;
      }
      const sg = f === "right" ? 1 : -1, w = Math.max(m.offsetWidth || 0, u.offsetWidth || 0, 200) + fsOf(u) * 0.4;
      tl.fromTo(u, { x: sg * w }, { x: -sg * over, duration: dur * 0.72, ease: ease }, at);
      tl.fromTo(u, { x: -sg * over }, { x: 0, duration: dur * 0.28, ease: "power2.inOut", immediateRender: false }, at + dur * 0.72);
    });
    return t + dur + (units.length - 1) * st;
  });

  /* ---------- CHỮ CHẠY NGANG: mỗi dòng thành một dải lặp chính cụm chữ đó (dấu chấm màu chữ ngăn cách), lao vào nhanh rồi PHANH: bản gốc
     dừng trọn trong hộp chữ, bản lặp hai bên nhạt thành vệt; vẫn, tràn ngang hết khung (spill: false = chỉ trong hộp chữ) – quãng đi hữu hạn, không lặp vòng. Dòng xen kẽ chiều. Gốc: san-dien SD.ticker + SD.run (lặp tới đủ dài,
     kick + tốc độ không đổi), sửa chỗ thiếu của gốc: bản lặp nằm trong khối inline nên phông nạp xong tự dàn lại (không cần đo lại).
     o: dir = "alt" | "left" | "right" | mảng; speed (px/s quãng chạy thêm, 50); kick (px, mặc định 0,6 bề rộng dải); land (giây tới lúc dừng, 1,2–2,2); trail (độ đậm vệt, 0,18); ease; D (giây cả cảnh – mặc định đọc
        từ host data-duration). Cuối cùng cụm chữ đứng trọn, đọc được, đúng chỗ cảnh đặt. */
  const hostDur = function (el, tl, t) {
    let h = el.closest ? el.closest("[data-composition-src][data-duration]") : null, D = h ? parseFloat(h.getAttribute("data-duration")) : NaN;
    if (!(D > 0)) D = Math.max((tl && tl.duration && tl.duration()) || 0, t + 3.2);
    return D;
  };
  add(CK, "chayNgang", function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const sp = o.speed == null ? 50 : o.speed, st = o.stagger == null ? 0.1 : o.stagger, D = o.D || hostDur(units[0], tl, t);
    units.forEach(function (u, i) {
      const m = u.parentNode, doc = docOf(u), fs = fsOf(u); let dir = pick(o.dir, i, "alt"); if (dir === "alt") dir = i % 2 ? "right" : "left";
      const sg = dir === "right" ? 1 : -1, at = t + i * st, mw = Math.max(m.offsetWidth || 0, 400), uw = Math.max(u.offsetWidth || 0, fs * 2);
      /* dải chạy rồi PHANH: bản gốc dừng đúng chỗ của nó (căn theo dòng) sau L giây; bản lặp hai bên nhạt dần thành vệt mờ */
      const L = o.land || Math.min(2.2, Math.max(1.2, (D - at) - 0.9)), dist = o.kick == null ? mw * 0.6 + sp * L : o.kick + sp * L;
      const need = mw + dist + fs, n = Math.max(2, Math.min(30, Math.ceil(need / (uw + fs * 0.9)) + 1));
      u.style.position = "relative";
      /* dải tràn ngang ra hết khung (khung tự cắt), dọc vẫn cắt đúng hộp mặt nạ (đã chừa .38em trên cho dấu chồng) – không di chuyển dọc */
      if (o.spill !== false && m.classList.contains("ck-m")) { m.style.overflow = "visible"; m.style.clipPath = "inset(0px -4000px 0px -4000px)"; }
      const side = function (left) {               /* dải bản lặp bám mép trái / phải của dòng gốc */
        const b = doc.createElement("span"); b.className = "ck-cn-band"; b.setAttribute("data-layout-ignore", ""); b.setAttribute("aria-hidden", "true");
        b.style.cssText = "position:absolute;top:0;white-space:nowrap;pointer-events:none;" + (left ? "right:100%" : "left:100%");
        for (let k = 0; k < n; k++) {
          const dot = doc.createElement("span");
          dot.style.cssText = "display:inline-block;width:.2em;height:.2em;margin:0 .35em;border-radius:50%;vertical-align:.3em;background:currentColor;opacity:.55";
          const c = doc.createElement("span"); c.style.cssText = "display:inline-block"; Array.from(u.childNodes).forEach((x) => { if (x !== b && !(x.classList && x.classList.contains("ck-cn-band"))) c.appendChild(x.cloneNode(true)); });
          if (left) { b.insertBefore(dot, b.firstChild); b.insertBefore(c, b.firstChild); } else { b.appendChild(dot); b.appendChild(c); }
        }
        return b;
      };
      const BL = side(true), BR = side(false); u.appendChild(BL); u.appendChild(BR);
      tl.set(u, { opacity: 0 }, 0); tl.set(u, { opacity: 1 }, at);
      tl.fromTo(u, { x: -sg * dist }, { x: 0, duration: L, ease: o.ease || "power3.out" }, at);
      tl.fromTo([BL, BR], { opacity: 1 }, { opacity: o.trail == null ? 0.18 : o.trail, duration: L * 0.45, ease: "power1.inOut" }, at + L * 0.55);
    });
    return t + (o.land || 1.6) + (units.length - 1) * st;
  });

  /* ---------- IN XUỐNG: chữ được ấn xuống tại chỗ – hiện trong ~0,1 s, co nhẹ về đúng cỡ, không nảy, không trượt.
     Gốc: nong-san NS.print (dòng; ở đây 1,14 → 1 cho rõ hơn); dạng từng chữ của san-tap K.words (1,34 → 1). Mặt nạ được mở (overflow visible) trong lúc
     ấn để mép chữ lớn hơn một chút không bị cắt – chữ không dịch chuyển nên không có gì ló ra.
     o: from (cỡ đầu), dur, stagger, origin ("50% 62%"). */
  add(CK, "inXuong", function (tl, units, t, o) {
    o = o || {}; units = arr(units); if (!units.length) return t;
    const st = o.stagger == null ? 0.14 : o.stagger, dur = o.dur || 0.34, from = o.from || 1.14;
    units.forEach((u) => { if (u.parentNode && u.parentNode.classList.contains("ck-m")) u.parentNode.style.overflow = "visible"; });
    tl.fromTo(units, { opacity: 0 }, { opacity: 1, duration: 0.1, ease: "none", stagger: st }, t);
    tl.fromTo(units, { scale: from, transformOrigin: o.origin || "50% 62%" }, { scale: 1, duration: dur, ease: "power3.out", stagger: st }, t);
    return t + dur + (units.length - 1) * st;
  });

  /* ---------- KHỐI QUÉT MỞ HỘP: một khối màu dẫn đầu quét qua hộp, nội dung lộ ra NGAY SAU khối (hộp được cắt mở), rồi khối rút đi
     về phía bên kia. Dùng được cho một hộp bất kỳ (nhãn, thẻ, ô ảnh) hoặc từng dòng chữ. Gốc: san-tap K.flag (màu là tuỳ chọn,
     mặc định var(--ck-accent); phía; hai thời lượng); dùng host.ownerDocument. Khác kit «khoi»: không bật / tắt độ mờ – hộp bị cắt mở.
     o: color, from ("left" | "right" | "alt" theo phần tử), dur (khối phủ), out (khối rút), stagger, calm (true → chỉ quét mở chậm). */
  add(CK, "khoiHop", function (tl, boxes, t, o) {
    o = o || {}; boxes = arr(boxes); if (!boxes.length) return t;
    const a = o.dur || 0.24, b = o.out || 0.3, st = o.stagger == null ? 0.16 : o.stagger;
    boxes.forEach(function (box, i) {
      let f = pick(o.from, i, "left"); if (f === "alt") f = i % 2 ? "right" : "left";
      const at = t + i * st, L = f !== "right";
      if (o.calm) { CK.wipe(tl, box, at, { dir: L ? "right" : "left", dur: 0.7 }); return; }
      const cs = ((box.ownerDocument && box.ownerDocument.defaultView) || window).getComputedStyle(box);
      if (cs.position === "static") box.style.position = "relative";
      const blk = CK.el(box, "position:absolute;left:0;top:" + (o.top == null ? 0 : o.top) + ";right:0;bottom:" + (o.bottom == null ? 0 : o.bottom) +
        ";z-index:6;pointer-events:none;background:" + (o.color || "var(--ck-accent)"), "ck-kh-blk");
      tl.fromTo(box, { clipPath: L ? "inset(0% 100% 0% 0%)" : "inset(0% 0% 0% 100%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: a, ease: "power3.in" }, at);
      tl.fromTo(blk, { scaleX: 1, transformOrigin: L ? "100% 50%" : "0% 50%" }, { scaleX: 0, duration: b, ease: "power3.out", immediateRender: false }, at + a);
    });
    return t + a + b + (boxes.length - 1) * st;
  });

  /* ---------- VIẾT TAY: dòng lộ dần như ngòi bút đi qua, nhịp theo ĐỘ DÀI dòng (ký tự / cps), các dòng nối nhau; clip chừa khoảng
     trên / dưới (head) và hai bên (bleed) để dấu chồng và nét đầu / cuối không bị cắt; xong thì bỏ clip hẳn (san-khau SK.print).
     Gốc: tiem-nho TN.write (cps, kẹp 0,35–1,6 s, nối dòng) + hướng của gon GN.lines + chừa hai bên của thiep-mung TM.write.
     o: cps (16), head (% trên / dưới, 45), bleed (% hai bên, 6), dir ("right" = trái → phải | "left" | "down" = trên → dưới),
        gap (giây giữa hai dòng, 0,08), min / max (giây một dòng), ease ("power1.inOut"; vd "steps(8)" cho nét máy). */
  add(CK, "vietTay", function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    const cps = o.cps || 16, H = o.head == null ? 45 : o.head, B = o.bleed == null ? 6 : o.bleed, dir = o.dir || "right";
    const lo = o.min || 0.35, hi = o.max || 1.6, gap = o.gap == null ? 0.08 : o.gap; let at = t;
    const clip = (p) => {                          /* p = phần đã viết 0..1 */
      const r = (100 + B) * (1 - p) - (p >= 1 ? B : 0);
      if (dir === "left") return "inset(-" + H + "% -" + B + "% -" + H + "% " + (p >= 1 ? -B : r).toFixed(2) + "%)";
      if (dir === "down") return "inset(-" + H + "% -" + B + "% " + ((100 + H) * (1 - p) - (p >= 1 ? H : 0)).toFixed(2) + "% -" + B + "%)";
      return "inset(-" + H + "% " + (p >= 1 ? -B : r).toFixed(2) + "% -" + H + "% -" + B + "%)";
    };
    els.forEach(function (e) {
      const n = Math.max(4, (e.textContent || "").replace(/\s+/g, " ").trim().length), d = Math.min(hi, Math.max(lo, n / cps));
      tl.fromTo(e, { clipPath: clip(0) }, { clipPath: clip(1), duration: d, ease: o.ease || "power1.inOut" }, at);
      tl.set(e, { clipPath: "none" }, at + d + 0.01);
      at += d + gap;
    });
    return at - gap;
  });

  /* ---------- CK.slamOpts: «đập xuống» có tuỳ chọn – CK.slam giữ nguyên. Gốc: san-tap K.slam (from / dur / origin / stagger) + nghiêng
     rồi đặt của san-khau SK.slam (rot → to) + «chỉ rung cái cuối» của xep-hang. Hiện gần như tức thì (độ mờ 0,04 s), không mờ dần.
     o: from (2.2), dur (0.3), ease ("expo.in"), origin ("50% 55%"), stagger (0.2), rot (độ nghiêng lúc đầu), to (độ nghiêng cuối),
        shake (false | true = rung mọi phần tử | "last" = chỉ phần tử cuối; rung = năng lượng 3), amp (px rung, 10). Trả về lúc chạm. */
  add(CK, "slamOpts", function (tl, els, t, o) {
    o = o || {}; els = arr(els); if (!els.length) return t;
    const dur = o.dur || 0.3, st = o.stagger == null ? 0.2 : o.stagger, from = o.from || 2.2, amp = o.amp || 10;
    els.forEach(function (e, i) {
      const at = t + i * st, last = i === els.length - 1;
      tl.fromTo(e, { opacity: 0 }, { opacity: 1, duration: 0.04, ease: "none" }, at);
      tl.fromTo(e, { scale: from, rotation: o.rot || 0, transformOrigin: o.origin || "50% 55%" }, { scale: 1, rotation: o.to || 0, duration: dur, ease: o.ease || "expo.in" }, at);
      if (o.shake === true || (o.shake === "last" && last)) tl.fromTo(e, { x: -amp }, { x: 0, duration: 0.3, ease: "elastic.out(1.2, 0.3)", immediateRender: false }, at + dur);
    });
    return t + dur + (els.length - 1) * st;
  });

  /* ---------- đăng ký hiệu ứng chữ có tên (CK.applyTextFx gọi fx(tl, el, chữ gốc, t)) ---------- */
  if (!CK.fx) return;
  add(CK.fx, "so-le", (tl, el, raw, t) => CK.soLe(tl, CK.text(el, raw, "line"), t));
  add(CK.fx, "chay-ngang", (tl, el, raw, t) => CK.chayNgang(tl, CK.text(el, raw, "line"), t));
  add(CK.fx, "in-xuong", (tl, el, raw, t) => CK.inXuong(tl, CK.text(el, raw, "line"), t));
  /* khối mang MÀU CHỮ của dòng (dòng toàn chữ nhấn → màu chữ nhấn): luôn tương phản với nền như chính chữ – màu nhấn có thể trùng
     nền / dải màu của cảnh (sale-lon: chữ nhấn nằm trên dải hồng) */
  const inkOf = function (u) {
    const em = u.querySelector(".ck-em"), all = em && em.textContent.trim() === u.textContent.trim(), n = all ? em : u;
    try { return ((n.ownerDocument && n.ownerDocument.defaultView) || window).getComputedStyle(n).color; } catch (e) { return "currentColor"; }
  };
  add(CK.fx, "khoi-hop", (tl, el, raw, t) => { const u = CK.text(el, raw, "line");
    u.forEach((x, i) => CK.khoiHop(tl, x.parentNode, t + i * 0.16, { top: "0.26em", bottom: "0.12em", color: inkOf(x) })); });
  add(CK.fx, "viet-tay", (tl, el, raw, t) => CK.vietTay(tl, CK.text(el, raw, "line"), t));
})();
