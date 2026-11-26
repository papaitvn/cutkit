/* Cutkit – nhóm CHUYỂN CẢNH có tên (fx-library-plan bước 2 mục 3 «Transition skeletons»). Nạp SAU kit.js.
   Chỉ THÊM vào CK: CK.cover (khung «tấm che đi qua, đường cắt nấp dưới nó»), CK.wipeBar (kit wipe có thanh dẫn trên mép),
   và bốn chuyển cảnh có tên trong CK.enters: dai-mau · khep-cua · la-sach · quet-thanh. Không ghi đè khoá nào đã có.
   Như mọi chuyển cảnh của kit: cảnh MỚI tự vẽ trong [0, s.pre]; màu chỉ từ --ck-accent / --ck-ink (+ tuỳ chọn tên biến --ck-*);
   tất định: chỉ tween fromTo / set trên timeline của cảnh, không callback onUpdate, không hẹn giờ, tua tới giây nào cũng đúng hình.
   Gốc (pro/notes/fx-from-styles.md › Generic – transition): cong-truong ct-sweep + nguoi-ke nk-quet (dạng «bật» – snap),
   vung-chai vc-cua / sale-lon sl-sap (khép cửa), san-dien sd-slats (lá che so le), gon gn-thanh + sale-lon sl-gach (thanh dẫn, mép xiên). */
(function () {
  const CK = (typeof window !== "undefined" && window.CK) || null;
  if (!CK) return;
  const W = CK.W || 1080, H = CK.H || 1920;
  const put = (id, fn) => { if (!CK.enters[id]) CK.enters[id] = fn; };
  const add = (k, v) => { if (CK[k] === undefined) CK[k] = v; };
  const col = (c, dflt) => { c = c || dflt; return /^--/.test(c) ? "var(" + c + ")" : c; };   /* "--ck-ink" → var(--ck-ink) */
  const node = (host, css) => {
    const e = (host.ownerDocument || document).createElement("div");
    e.setAttribute("data-layout-ignore", ""); e.style.cssText = css; host.appendChild(e); return e;
  };

  /* CK.cover(s, st, {pieces, split, lag, z, easeIn, easeOut}) – KHUNG chung «tấm che vào, bật cảnh, tấm che đi».
     pieces(wrap) → [{el, inn: [từ, tới], out: [từ, tới]}]: mỗi mảnh che đi từ inn[0] → inn[1] trong [0, a] (a = split·pre),
     cảnh mới bật 0 → 1 trong 0,02 s ngay trước a (lúc khung đã kín), rồi mảnh đi out[0] → out[1] trong [a, pre].
     lag = giây so le giữa các mảnh (sóng); wrap = lớp phủ kín khung, overflow ẩn, tự ẩn ở giây pre. Trả về wrap. */
  add("cover", function (s, st, o) {
    o = o || {};
    const d = s.pre, a = d * (o.split == null ? 0.46 : o.split), b = d - a;
    const wrap = node(s.root, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;overflow:hidden;pointer-events:none;z-index:" + (o.z || 40));
    const ps = (o.pieces ? o.pieces(wrap) : []) || [];
    const n = ps.length, lag = Math.max(0, Math.min(o.lag || 0, n > 1 ? Math.min(a, b) * 0.6 / (n - 1) : 0));
    const ia = Math.max(0.04, a - (n - 1) * lag), ib = Math.max(0.04, b - (n - 1) * lag);
    ps.forEach(function (p, i) {
      s.tl.fromTo(p.el, p.inn[0], Object.assign({ duration: ia, ease: o.easeIn || "power3.in" }, p.inn[1]), i * lag);
      s.tl.fromTo(p.el, p.out[0], Object.assign({ duration: ib, ease: o.easeOut || "power3.out", immediateRender: false }, p.out[1]), a + i * lag);
    });
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.02, ease: "none" }, Math.max(0, a - 0.02));
    s.tl.set(wrap, { autoAlpha: 0 }, d);
    return wrap;
  });

  /* CK.wipeBar(s, st, {dir, bar, rule, lean, color, ruleColor, ease}) – kit wipe (cùng hướng như wipe-up / down / left / right)
     có một thanh màu đi ngay TRƯỚC mép đang mở. bar = bề dày thanh (px), rule = vạch mảnh ở mép trước của thanh (0 = không),
     lean = mép xiên tính bằng px (0 = thẳng; thanh xoay theo mép, đa giác thay cho inset). Mép và thanh dùng cùng một tween. */
  add("wipeBar", function (s, st, o) {
    o = o || {};
    const dir = o.dir || "up", bw = o.bar || 120, rl = o.rule == null ? 12 : o.rule, lean = o.lean || 0, d = s.pre;
    const ease = o.ease || "power3.inOut", vert = dir === "up" || dir === "down";
    const len = (vert ? W : H) + 2 * Math.abs(lean) + 240;    /* thanh dài hơn cạnh để mép xiên không hở góc */
    const bar = node(s.root, "position:absolute;pointer-events:none;z-index:40;background:" + col(o.color, "--ck-accent") + ";" +
      (vert ? "left:" + (-(len - W) / 2) + "px;top:0;width:" + len + "px;height:" + bw + "px"
            : "top:" + (-(len - H) / 2) + "px;left:0;height:" + len + "px;width:" + bw + "px"));
    if (rl > 0) {
      const side = { up: "top", down: "bottom", left: "left", right: "right" }[dir];
      node(bar, "position:absolute;background:" + col(o.ruleColor, "--ck-ink") + ";" + side + ":0;" +
        (vert ? "left:0;width:100%;height:" + rl + "px" : "top:0;height:100%;width:" + rl + "px"));
    }
    const ang = (lean ? Math.atan2(lean, vert ? W : H) * 180 / Math.PI : 0) * ({ up: -1, down: 1, right: 1, left: -1 }[dir]);
    /* p = khoảng đã mở tính từ mép bắt đầu (px): từ -bw-|lean| (thanh còn ngoài khung) tới cạnh + |lean| (thanh đã ra khỏi khung);
       thanh chiếm [p, p + bw] phía trước mép */
    const p0 = -bw - Math.abs(lean), p1 = (vert ? H : W) + Math.abs(lean);
    let clip, barFrom, barTo;
    if (!lean) {
      const ins = { up: (p) => "inset(" + (H - p) + "px 0px 0px 0px)", down: (p) => "inset(0px 0px " + (H - p) + "px 0px)",
                    left: (p) => "inset(0px 0px 0px " + (W - p) + "px)", right: (p) => "inset(0px " + (W - p) + "px 0px 0px)" }[dir];
      clip = [ins(p0), ins(p1)];
    } else {
      /* mép xiên: một đầu đi trước đầu kia «lean» px; đa giác 4 đỉnh có cùng số đỉnh ở hai đầu tween */
      const P = {
        up: (p) => "polygon(0px " + (H - p + lean / 2) + "px, " + W + "px " + (H - p - lean / 2) + "px, " + W + "px " + (H + 2 * Math.abs(lean)) + "px, 0px " + (H + 2 * Math.abs(lean)) + "px)",
        down: (p) => "polygon(0px " + (-2 * Math.abs(lean)) + "px, " + W + "px " + (-2 * Math.abs(lean)) + "px, " + W + "px " + (p + lean / 2) + "px, 0px " + (p - lean / 2) + "px)",
        right: (p) => "polygon(" + (-2 * Math.abs(lean)) + "px 0px, " + (p + lean / 2) + "px 0px, " + (p - lean / 2) + "px " + H + "px, " + (-2 * Math.abs(lean)) + "px " + H + "px)",
        left: (p) => "polygon(" + (W - p - lean / 2) + "px 0px, " + (W + 2 * Math.abs(lean)) + "px 0px, " + (W + 2 * Math.abs(lean)) + "px " + H + "px, " + (W - p + lean / 2) + "px " + H + "px)" }[dir];
      clip = [P(p0), P(p1)];
    }
    /* thanh nằm ngay trước mép (tâm thanh trên trục giữa khung, nơi mép xiên đi qua đúng p) */
    const at = { up: (p) => ({ y: H - p - bw }), down: (p) => ({ y: p }), left: (p) => ({ x: W - p - bw }), right: (p) => ({ x: p }) }[dir];
    barFrom = Object.assign({ rotation: ang }, at(p0));
    barTo = Object.assign({ rotation: ang }, at(p1));
    s.tl.fromTo(st, { clipPath: clip[0] }, { clipPath: clip[1], duration: d, ease: ease }, 0);
    s.tl.fromTo(bar, barFrom, Object.assign({ duration: d, ease: ease }, barTo), 0);
    s.tl.set(bar, { autoAlpha: 0 }, d);
    s.tl.set(st, { clipPath: "none" }, d);
    return bar;
  });

  /* ---------- bốn chuyển cảnh có tên ---------- */

  /* dai-mau – Dải màu quét: một tấm màu nhấn quét từ trái kín khung, cảnh bật dưới nó, tấm đi tiếp ra phải; mép sau của tấm là vạch
     màu mực – chính nó chạy trên đường mở cảnh mới (như ct-sweep) */
  put("dai-mau", function (s, st) {
    const edge = 56;
    CK.cover(s, st, { split: 0.46, pieces: function (wrap) {
      const band = node(wrap, "position:absolute;left:0;top:0;width:" + (W + edge) + "px;height:" + H + "px;background:var(--ck-accent)");
      node(band, "position:absolute;left:0;top:0;width:" + edge + "px;height:100%;background:var(--ck-ink)");
      return [{ el: band, inn: [{ x: -W - edge }, { x: -edge }], out: [{ x: -edge }, { x: W }] }];
    } });
  });

  /* khep-cua – Khép cửa: hai cánh màu nhấn (mép trong là nẹp màu mực) khép lại ở đường giữa dọc, cảnh bật, hai cánh mở ra */
  put("khep-cua", function (s, st) {
    const hw = W / 2, rim = 18;
    CK.cover(s, st, { split: 0.44, easeIn: "power3.in", easeOut: "power3.inOut", pieces: function (wrap) {
      const base = "position:absolute;top:0;width:" + (hw + 1) + "px;height:" + H + "px;background:var(--ck-accent);";
      const Lp = node(wrap, base + "left:0"), Rp = node(wrap, base + "left:" + (hw - 1) + "px");
      node(Lp, "position:absolute;right:0;top:0;width:" + rim + "px;height:100%;background:var(--ck-ink)");
      node(Rp, "position:absolute;left:0;top:0;width:" + rim + "px;height:100%;background:var(--ck-ink)");
      return [{ el: Lp, inn: [{ x: -hw - 2 }, { x: 0 }], out: [{ x: 0 }, { x: -hw - 2 }] },
              { el: Rp, inn: [{ x: hw + 2 }, { x: 0 }], out: [{ x: 0 }, { x: hw + 2 }] }];
    } });
  });

  /* la-sach – Lá sách: tám lá ngang lật từ cạnh (nghiêng 90°) về phẳng, so le từ trên xuống, kín khung; cảnh bật; các lá lật tiếp
     và biến mất theo cùng sóng – như cửa lá sách xoay. Lá màu nhấn, gờ dưới màu mực; bóng của lá khi nghiêng là lớp mực mờ. */
  put("la-sach", function (s, st) {
    const n = 8, h = Math.ceil(H / n), lip = 10;
    CK.cover(s, st, { split: 0.5, lag: 0.035, easeIn: "power2.out", easeOut: "power2.in", pieces: function (wrap) {
      const out = [];
      for (let i = 0; i < n; i++) {
        const sl = node(wrap, "position:absolute;left:0;top:" + (i * h - 1) + "px;width:" + W + "px;height:" + (h + 2) + "px;background:var(--ck-accent)");
        node(sl, "position:absolute;left:0;bottom:0;width:100%;height:" + lip + "px;background:var(--ck-ink)");
        out.push({ el: sl, inn: [{ rotationX: -90, transformPerspective: 1600, transformOrigin: "50% 50%" }, { rotationX: 0 }],
                   out: [{ rotationX: 0, transformPerspective: 1600, transformOrigin: "50% 50%" }, { rotationX: 90 }] });
      }
      return out;
    } });
  });

  /* quet-thanh – Quét có thanh dẫn: kit wipe-up, một thanh màu nhấn (vạch mực ở mép trước) đi ngay trên mép đang mở */
  put("quet-thanh", function (s, st) { CK.wipeBar(s, st, { dir: "up", bar: 120, rule: 12 }); });
})();
