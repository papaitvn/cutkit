/* Phong cách «Sân tập» – chuyển cảnh riêng + dụng cụ dùng chung cho các cảnh (window.ST).
   Mọi thứ là hàm của thời gian timeline: chỉ fromTo / set trên timeline của cảnh (s.tl), không hẹn giờ, không ngẫu nhiên.
   Chuyển động của phong cách: cắt đúng nhịp; chữ ĐẬP vào từ cỡ lớn hoặc bật từng chữ; ảnh nhích vào vài phần trăm ở mỗi cú đập;
   khối volt quét ngang như cờ trọng tài; đồng hồ chạy số. Rung / chớp chỉ ở MỘT khoảnh khắc của cảnh (VIS-01).
   GIỌNG ÊM (yoga, pilates, giãn cơ): cảnh nhận biến calm = "1" → mọi cú đập đổi thành hiện tại chỗ / quét mở chậm, không rung,
   không chớp, ảnh nhích rất nhẹ. Dùng kèm chuyển cảnh «dissolve» hoặc «st-lan» và bảng màu riêng của phim (film.json › palette).
   Chuyển cảnh (cảnh MỚI tự vẽ trong [0, pre] trước đường cắt):
     st-whip   cảnh mới quất ngang vào thật gắt (mép volt dẫn đầu) rồi nhích về đúng cỡ             (pre 0,26)
     st-lan    bốn làn chạy volt quét so le che kín khung rồi rút đi – cờ trọng tài phất             (pre 0,5)
     st-giat   cắt giật ba nhịp: cảnh mới nháy vào – mất – vào lại, mỗi lần gần đúng cỡ hơn          (pre 0,2)
   Dụng cụ cho cảnh (cả cảnh riêng của phim – scene: custom – cũng dùng được):
     ST.kit(s) → K: K.calm · K.open(el) · K.slam(els, t, o) · K.words(units, t, o) · K.punch(el, t, biên độ) · K.flash(t) ·
                    K.shake(el, t) · K.flag(hộp, t, o) · K.line(els, t, o) · K.veil(el, t)
     ST.ready(s, fn)              chạy bố cục ngay + chạy lại khi phông nạp xong (fn chỉ đổi style, không thêm tween)
     ST.fit(el, rộng, cỡ nhỏ nhất, cao, cỡ đầu)   như CK.fit nhưng gọi lại được, đo được cả chữ tách theo từ (st-nowrap)
     ST.span(el, rộng, cỡ lớn nhất, cỡ nhỏ nhất)  đặt cỡ chữ để dòng rộng ĐÚNG bằng «rộng» (dòng áp phích căn đều hai mép)
     ST.tab(thẻ, rộng, cỡ nhỏ nhất) thu thẻ chữ đề cho vừa · ST.wrap(el, đơn vị, rộng, cỡ nhỏ nhất, cao, cỡ đầu) fit + tự ngắt đôi dòng quá dài
     ST.clock(host, {cs}) → đồng hồ «00:45» (+ «.00»), mỗi chữ số một ô; ST.run(tl, đồng hồ, từ giây, tới giây, t, thời lượng, ease)
     ST.num(v) / ST.count(tl, el, v, t, giây)     số đếm lên, giữ đúng «1.250», «4,8» của người viết
     ST.list(chuỗi) · ST.times(chuỗi, n, t0, bước)                                                                        */
(function () {
  const CK = window.CK; if (!CK) return;
  const W = 1080, H = 1920;
  const ST = {};
  const arr = (x) => (x == null ? [] : (x.length != null && !x.nodeType ? Array.from(x) : [x]));
  const div = function (host, css) { const e = document.createElement("div"); e.setAttribute("data-layout-ignore", ""); e.style.cssText = css; host.appendChild(e); return e; };

  /* nạp phông sớm để phép đo bề rộng chữ đúng ngay lần đầu */
  const FONTS = ['400 80px "ST Display"', '500 40px "ST Body"', '700 40px "ST Body"', '800 40px "ST Body"'];
  try { FONTS.forEach(function (f) { document.fonts.load(f, "ẪỘỮ 0123"); }); } catch (e) { /* không có FontFaceSet */ }
  ST.ready = function (s, fn) {
    fn();
    try {
      const ok = FONTS.every(function (f) { return document.fonts.check(f, "ẪỘỮ 0123"); });
      if (!ok) document.fonts.ready.then(function () { if (s.root && s.root.getClientRects().length) fn(); });
    } catch (e) { /* bỏ qua */ }
  };

  /* ---------- đo / vừa khung ---------- */
  ST.fit = function (el, maxW, minPx, maxH, startPx) {
    if (!el || !el.getClientRects().length) return 0;                       /* đang ẩn: không đo được – để nguyên */
    el.style.fontSize = startPx ? startPx + "px" : ""; const cs = getComputedStyle(el); let fs = parseFloat(cs.fontSize), guard = 110;
    const ratio = (parseFloat(cs.lineHeight) || fs) / fs;
    const units = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), n = units.length;
    const brs = el.querySelectorAll("br").length + 1;
    const wide = () => (n ? Math.max.apply(null, units.map((u) => u.offsetWidth)) : el.scrollWidth);
    const high = () => fs * (n || brs) * ratio;
    while (guard-- > 0 && fs > minPx && (wide() > maxW + 1 || (maxH && high() > maxH + 1))) { fs = Math.max(minPx, fs * 0.96); el.style.fontSize = fs + "px"; }
    return fs;
  };
  /* một dòng rộng đúng bằng maxW (không vượt cỡ maxPx, không dưới minPx) */
  ST.span = function (el, maxW, maxPx, minPx) {
    if (!el || !el.getClientRects().length) return 0;
    el.style.fontSize = "100px";
    const u = el.querySelector(".ck-u") || el, w = u.offsetWidth || 1;
    const fs = Math.max(minPx || 72, Math.min(maxPx || 400, 100 * maxW / w));
    el.style.fontSize = fs + "px";
    return fs;
  };
  /* thẻ chữ đề (st-tab) dài quá thì thu cỡ chữ tới khi cả thẻ (tính cả đệm) vừa maxW */
  ST.tab = function (el, maxW, minPx) {
    if (!el || !el.getClientRects().length) return;
    el.style.fontSize = ""; let fs = parseFloat(getComputedStyle(el).fontSize), g = 50;
    while (g-- > 0 && fs > (minPx || 44) && el.offsetWidth > maxW) { fs -= 3; el.style.fontSize = fs + "px"; }
  };
  /* Vừa khung cho chữ dựng bằng CK.text theo dòng: thu cỡ chữ (ST.fit); dòng nào tới cỡ nhỏ nhất vẫn rộng hơn maxW thì tự ngắt đôi
     ở khoảng trắng gần giữa nhất (giữ dấu *nhấn*) rồi dựng lại. Trả về mảng đơn vị MỚI. Tween đặt trên đơn vị cũ sẽ mất đích –
     dùng cho chữ lộ ra nhờ hộp chứa nó (cờ phất / quét mở hộp), không dùng cho chữ tự diễn hoạt từng dòng. */
  ST.wrap = function (el, units, maxW, minPx, maxH, startPx) {
    ST.fit(el, maxW, minPx, maxH, startPx);
    let raw = el.getAttribute("data-ck-text") || "", guard = 2;
    while (guard-- > 0) {
      const us = Array.from(el.querySelectorAll(".ck-m-line > .ck-u")), parts = raw.split("|");
      let worst = -1, w = maxW + 1;
      us.forEach(function (u, i) { if (u.offsetWidth > w) { w = u.offsetWidth; worst = i; } });
      if (worst < 0 || worst >= parts.length) break;
      const line = parts[worst].trim(), plain = (x) => x.replace(/\*/g, "").length; let best = -1, bd = 1e9;
      for (let i = 1; i < line.length - 1; i++) if (line[i] === " ") { const d = Math.abs(plain(line.slice(0, i)) - plain(line.slice(i + 1))); if (d < bd) { bd = d; best = i; } }
      if (best < 0) break;
      let a = line.slice(0, best), b = line.slice(best + 1);
      if ((a.split("*").length - 1) % 2) { a += "*"; b = "*" + b; }
      parts[worst] = a + "|" + b; raw = parts.join("|");
      const keep = CK._cur; CK._cur = null; units = CK.text(el, raw, "line"); CK._cur = keep;
      ST.fit(el, maxW, minPx, maxH, startPx);
    }
    return units;
  };
  ST.list = function (str) {
    const s = String(str == null ? "" : str);
    return s.split(s.indexOf(";") >= 0 ? ";" : "|").map((x) => x.trim()).filter(Boolean);
  };
  ST.times = function (str, n, t0, gap) {
    const given = String(str == null ? "" : str).split(/[;,|]/).map(parseFloat).filter((x) => !isNaN(x));
    const out = []; for (let i = 0; i < n; i++) out.push(given[i] != null ? given[i] : t0 + i * gap); return out;
  };

  /* ---------- con số ---------- */
  /* số JSON (120, 4.8) hoặc chuỗi kiểu Việt («1.250», «4,8», «12.500,5») hay «2.5» → { ok, to, dec, grp, dm, final } */
  ST.num = function (v) {
    const raw = String(v == null ? "" : v).trim(); let m;
    if (typeof v === "number" && isFinite(v)) { const dec = (raw.split(".")[1] || "").length; return { ok: true, to: v, dec: dec, grp: ".", dm: ",", final: CK.num(v, dec, ".", ",") }; }
    if ((m = raw.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/))) return { ok: true, to: parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : "")), dec: (m[2] || "").length, grp: m[1].indexOf(".") >= 0 ? "." : "", dm: ",", final: raw };
    if ((m = raw.match(/^(\d+)\.(\d{1,2})$/))) return { ok: true, to: parseFloat(raw), dec: m[2].length, grp: "", dm: ".", final: raw };
    return { ok: false, final: raw };
  };
  /* số đếm lên trong MỘT phần tử chữ: phần tử mang sẵn giá trị CUỐI (đo bề rộng đúng) */
  ST.count = function (tl, el, v, t, dur) {
    const p = ST.num(v); el.textContent = p.final; if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.0, ease: "power2.out",
      onUpdate: function () { el.textContent = this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm); } }, t);
    return p;
  };
  /* số đếm lên trên BẢNG Ô (bảng điểm): mỗi ký tự một ô; ô trống ở bên trái khi số còn ngắn. cells = mảng phần tử ô theo final */
  ST.board = function (tl, cells, v, t, dur) {
    const p = ST.num(v), n = cells.length;
    const put = function (str) { const pad = n - str.length; cells.forEach(function (c, i) { c.textContent = i < pad ? "" : str[i - pad]; }); };
    put(p.final); if (!p.ok || p.to === 0) return p;
    const pr = { x: 0 };
    tl.fromTo(pr, { x: 0 }, { x: p.to, duration: dur || 1.0, ease: "power2.out",
      onUpdate: function () { put(this.progress() >= 1 ? p.final : CK.num(pr.x, p.dec, p.grp, p.dm)); } }, t);
    return p;
  };

  /* ---------- đồng hồ bấm giờ ---------- */
  const two = (x) => (x < 10 ? "0" : "") + x;
  ST.clockText = function (sec, cs) {
    sec = Math.max(0, sec); const whole = Math.floor(sec + 1e-6), m = Math.floor(whole / 60), s = whole % 60;
    return two(m) + ":" + two(s) + (cs ? "." + two(Math.min(99, Math.floor((sec - whole) * 100 + 1e-6))) : "");
  };
  /* dựng các ô chữ số trong host. o.cs = có phần trăm giây («.00», cỡ nhỏ hơn – lớp st-ck-cs) */
  ST.clock = function (host, o) {
    o = o || {}; host.textContent = "";
    const main = document.createElement("span"); main.className = "st-ck-main"; host.appendChild(main);
    const mk = function (parent, ch) { const c = document.createElement("span"); c.className = "st-dg" + (ch === ":" || ch === "." ? " st-dg-c" : ""); c.textContent = ch; parent.appendChild(c); return c; };
    const cells = Array.from("00:00").map((ch) => mk(main, ch));
    let sub = null;
    if (o.cs) { sub = document.createElement("span"); sub.className = "st-ck-cs"; host.appendChild(sub); Array.from(".00").forEach((ch) => cells.push(mk(sub, ch))); }
    const ck = { host: host, cells: cells, cs: !!o.cs, set: function (sec) { const t = ST.clockText(sec, ck.cs); cells.forEach(function (c, i) { c.textContent = t[i] || ""; }); } };
    return ck;
  };
  /* chạy số từ «from» tới «to» giây trong «dur» giây của phim (ease "none" + dur = |to − from| là chạy đúng giờ thật) */
  ST.run = function (tl, ck, from, to, t, dur, ease) {
    const pr = { x: from };
    tl.fromTo(pr, { x: from }, { x: to, duration: Math.max(0.05, dur), ease: ease || "none", immediateRender: false,
      onUpdate: function () { ck.set(this.progress() >= 1 ? to : pr.x); } }, t);
  };

  /* ---------- chuyển động theo giọng của cảnh ---------- */
  ST.kit = function (s) {
    const tl = s.tl, calm = !!(s.v.calm && String(s.v.calm) !== "0" && String(s.v.calm) !== "false");
    const K = { calm: calm };
    /* cho chữ đập vào không bị mặt nạ cắt – chỉ khi cảnh dùng cách vào mặc định (không đổi hiệu ứng chữ, không giọng êm) */
    K.open = function (el) { if (!CK._fxNow && !calm && el) el.classList.add("st-open"); return el; };
    /* ĐẬP: từ cỡ lớn về đúng cỡ, dừng cứng. Giọng êm: hiện tại chỗ. */
    K.slam = function (els, t, o) {
      o = o || {}; els = arr(els); if (!els.length) return t;
      if (calm) { tl.fromTo(els, { opacity: 0 }, { opacity: 1, duration: 0.7, ease: "power2.out", stagger: o.stagger || 0 }, t); return t + 0.7; }
      tl.fromTo(els, { scale: o.from || 1.6, opacity: 0, transformOrigin: o.origin || "50% 55%" }, { scale: 1, opacity: 1, duration: o.dur || 0.15, ease: "power3.in", stagger: o.stagger || 0 }, t);
      return t + (o.dur || 0.15) + (els.length - 1) * (o.stagger || 0);
    };
    /* BẬT TỪNG CHỮ: mỗi chữ hiện ngay ở cỡ hơi lớn rồi co về. Giọng êm: trồi lên sau mặt nạ. */
    K.words = function (units, t, o) {
      o = o || {}; units = arr(units); if (!units.length) return t; const st = o.stagger == null ? 0.09 : o.stagger;
      if (calm) return CK.rise(tl, units, t, { dur: 0.9, stagger: 0.07 });
      tl.fromTo(units, { opacity: 0, scale: 1.34, transformOrigin: "50% 60%" }, { opacity: 1, scale: 1, duration: 0.14, ease: "power2.out", stagger: st }, t);
      return t + 0.14 + (units.length - 1) * st;
    };
    /* ẢNH NHÍCH VÀO ở cú đập: el = lớp bọc quanh .ck-photo (không phải .ck-cam – máy quay của kit đang dùng nó) */
    const els_ = (x) => arr(x).filter(Boolean);
    K.punch = function (el, t, amt) {
      els_(el).forEach(function (e) {
        if (calm) tl.fromTo(e, { scale: 1 + (amt || 0.06) * 0.35 }, { scale: 1, duration: 1.4, ease: "power2.out", immediateRender: false }, t);
        else tl.fromTo(e, { scale: 1 + (amt || 0.06) }, { scale: 1, duration: 0.5, ease: "expo.out", immediateRender: false }, t);
      });
    };
    /* CHỚP một lần (trắng) – chỉ ở khoảnh khắc đáng nhấn của cảnh */
    K.flash = function (t, peak) {
      if (calm) return;
      const st = s.$(".ck-stage") || s.root; let f = st.querySelector(":scope > .st-flash");
      if (!f) { f = document.createElement("div"); f.className = "st-flash"; f.setAttribute("data-layout-ignore", ""); st.appendChild(f); }
      tl.fromTo(f, { opacity: peak || 0.85 }, { opacity: 0, duration: 0.24, ease: "power2.out", immediateRender: false }, t);
    };
    /* RUNG ngắn theo phương ngang */
    K.shake = function (el, t, amp) {
      if (calm || !el) return;
      tl.fromTo(el, { x: -(amp || 14) }, { x: 0, duration: 0.34, ease: "elastic.out(1.3, 0.26)", immediateRender: false }, t);
    };
    /* CỜ PHẤT: khối volt quét từ trái qua che hộp rồi rút sang phải, để lộ hộp. Hộp phải có position. Giọng êm: quét mở chậm. */
    K.flag = function (box, t, o) {
      o = o || {}; if (!box) return t;
      const from = o.from === "right" ? "right" : "left";
      if (calm) return CK.wipe(tl, box, t, { dir: from === "left" ? "right" : "left", dur: 0.7 });
      const a = o.dur || 0.2, b = o.out || 0.26;
      const blk = div(box, "position:absolute;left:0;top:0;right:0;bottom:0;z-index:6;pointer-events:none;background:" + (o.color || "var(--ck-accent)"));
      const c0 = from === "left" ? "inset(0px 100% 0px 0px)" : "inset(0px 0px 0px 100%)";
      tl.fromTo(box, { clipPath: c0 }, { clipPath: "inset(0px 0% 0px 0%)", duration: a, ease: "power3.in" }, t);
      tl.fromTo(blk, { scaleX: 1, transformOrigin: from === "left" ? "100% 50%" : "0% 50%" }, { scaleX: 0, duration: b, ease: "power3.out", immediateRender: false }, t + a);
      return t + a + b;
    };
    /* VẠCH SÂN quét ra */
    K.line = function (els, t, o) {
      o = o || {};
      return CK.grow(tl, els, t, { axis: o.axis, origin: o.origin, dur: o.dur || (calm ? 0.9 : 0.32), ease: calm ? "power2.inOut" : "power4.out", stagger: o.stagger || 0 });
    };
    /* tắt lớp tối trên một ảnh (ảnh «bật đèn» đúng lúc được nhắc) */
    K.veil = function (el, t) {
      if (!el) return; const o0 = parseFloat(getComputedStyle(el).opacity); 
      tl.fromTo(el, { opacity: isNaN(o0) ? 1 : o0 }, { opacity: 0, duration: calm ? 0.8 : 0.08, ease: calm ? "power2.inOut" : "none" }, t);
    };
    return K;
  };

  /* ---------- chuyển cảnh ---------- */
  /* quất ngang: cảnh mới lao vào từ phải, mép volt dẫn đầu, tới nơi thì nhích từ hơi lớn về đúng cỡ */
  CK.enters["st-whip"] = function (s, st) {
    const d = s.pre, bw = 120;
    const edge = div(s.root, "position:absolute;left:0;top:0;width:" + bw + "px;height:" + H + "px;background:var(--ck-accent);z-index:40;pointer-events:none");
    s.tl.fromTo(st, { x: W }, { x: 0, duration: d, ease: "power4.in" }, 0);
    s.tl.fromTo(edge, { x: W - bw }, { x: -bw, duration: d, ease: "power4.in" }, 0);
    s.tl.fromTo(st, { scale: 1.09 }, { scale: 1, duration: 0.42, ease: "expo.out", immediateRender: false }, d);
  };
  /* làn chạy: bốn dải volt (vạch trắng giữa các làn) quét so le từ trái che kín khung, rồi rút sang phải để lộ cảnh mới */
  CK.enters["st-lan"] = function (s, st) {
    const d = s.pre, n = 4, lag = d * 0.07, a = d * 0.46 - lag * (n - 1) * 0.5, b = d - a - lag * (n - 1), h = H / n;
    const lanes = [];
    for (let i = 0; i < n; i++) {
      const ln = div(s.root, "position:absolute;left:0;top:" + (i * h) + "px;width:" + W + "px;height:" + (h + 1) + "px;background:var(--ck-accent);z-index:40;pointer-events:none");
      if (i) div(ln, "position:absolute;left:0;top:0;width:100%;height:10px;background:var(--ck-white)");
      lanes.push(ln);
    }
    const cover = a + lag * (n - 1);
    lanes.forEach(function (ln, i) {
      s.tl.fromTo(ln, { x: -W - 2 }, { x: 0, duration: a, ease: "power3.in" }, i * lag);
      s.tl.fromTo(ln, { x: 0 }, { x: W + 2, duration: b, ease: "power3.out", immediateRender: false }, cover + (n - 1 - i) * lag * 0.6);
    });
    s.tl.fromTo(st, { opacity: 0 }, { opacity: 1, duration: 0.02, ease: "none" }, Math.max(0, cover - 0.02));
  };
  /* cắt giật ba nhịp (mỗi nhịp 1–2 khung hình): vào ở cỡ lớn – mất – vào gần hơn – mất – vào đúng cỡ ở đường cắt */
  CK.enters["st-giat"] = function (s, st) {
    const d = s.pre, f = d / 6;
    s.tl.set(st, { opacity: 1, scale: 1.14, x: -26 }, 0);
    s.tl.set(st, { opacity: 0 }, f * 2);
    s.tl.set(st, { opacity: 1, scale: 1.06, x: 18 }, f * 3.5);
    s.tl.set(st, { opacity: 0 }, f * 5);
    s.tl.set(st, { opacity: 1, scale: 1, x: 0 }, d);
  };

  window.ST = ST;
})();
