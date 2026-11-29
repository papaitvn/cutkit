"""film_check – kiểm bảng phim film.json của mẫu look-hf (phim dựng theo phong cách) trước khi dựng.

validate.py tự gọi khi plan có `template: look-hf`; chạy riêng:
  PY scripts/film_check.py <video>/plan.json [--json]

Kiểm (✗ = lỗi phải sửa, ! = cảnh báo):
  · phong cách và từng cảnh có thật; cảnh riêng (custom) đúng khung của looks/README.md; đủ ảnh / clip cho cảnh; tệp có thật
  · cảnh phủ kín 0…duration (hở / chồng > 0,05 s = ✗)
  · ĐA DẠNG (VIS-10): không dùng một kiểu cảnh hai lần liền (✗); một kiểu cảnh không quá 1/3 số cảnh (!); phim ≥ 6 cảnh
    phải có ≥ 4 kiểu cảnh (✗); có ít nhất một cảnh chữ chiếm khung hoặc cảnh nhiều ảnh mỗi 20 s (!)
  · MỞ ĐẦU (VIS-11): cảnh đầu là cảnh mở (vai hook) và chữ của nó xuất hiện trong 3 s đầu (✗)
  · KẾT (SCR-06): cảnh cuối là khung kết (vai cta) (!)
  · DAT-01: mọi con số trên màn hình phải có trong lời đọc, kịch bản, đề bài, thương hiệu hay dự án (✗); VIS-09: không số trơn
  · phụ đề: cụm khớp lời đọc theo thứ tự (✗), cụm ≤ 6 chữ (!), 3–8 từ khoá cả phim (!), câu nào không có phụ đề thì phải
    nằm trong cảnh `cap: off` (cảnh mà chữ trên hình chính là câu đó) (!)
  · nhịp: độ dài cảnh trong khoảng của phong cách (!); chuyển cảnh phủ không ở mọi cú cắt (!)
  · hiệu ứng có tên (looks/_kit/fx.json): tên đúng loại – chữ / dấu nhấn / ảnh / đặt xuống trong "fx", chuyển cảnh trong "in" (✗);
    cuon-tu / go-sua cần "alt" (từ thay thế «a|b») (✗);
    mạnh hơn phong cách (!, kể cả tuỳ chọn rung / phanh của đặt xuống); cảnh tự diễn hoạt ảnh / chữ nhấn → «bị bỏ qua ở cảnh này» (!)
"""
import argparse
import importlib.util
import json
import os
import re
import sys

from cutkit.core import dvcommon as C  # noqa: E402

GAP = 0.05
TEXT_ROLES = {"turn", "quote", "payoff"}
PLAIN_NUM = re.compile(r"^\s*(\d{1,2}\s*/\s*\d{1,2}|0\d)\s*$")
TIME_VAR = re.compile(r"^(at\d*|at[a-z]|t[a-z]|x[a-z]|gap|n|pick|y|x|dur|pre|in|pos|side|mode|bg|mood|full|cross\d*|icons?\d*|i[a-z]|f[a-z]|fill|sign|logo|size|shape)$")


class V:
    def __init__(self):
        self.errors, self.warnings, self.infos = [], [], []

    def err(self, m):
        self.errors.append(m)

    def warn(self, m):
        self.warnings.append(m)

    def note(self, m):
        self.infos.append(m)


def _build_mod():
    from cutkit.styles import lookhf_build
    return lookhf_build


def sample_defaults(txt):
    """{biến: chữ mẫu} – các biến CHỮ của cảnh có giá trị mặc định là câu chữ thật (không phải lựa chọn kiểu «left», «cut», «1»)."""
    m = re.search(r"data-composition-variables='(.*?)'", txt, re.S)
    try:
        dec = json.loads(m.group(1)) if m else []
    except ValueError:
        return {}
    out = {}
    for d in dec:
        dv = d.get("default")
        if d.get("type") != "string" or not isinstance(dv, str) or not dv.strip() or d.get("id") in ("in", "pos", "at"):
            continue
        t = dv.replace("|", " ").replace("*", "").strip()
        if not re.search(r"[^\W\d_]", t):
            continue                                   # chỉ số / ký hiệu (vd «1.4;3.0») – là mốc giờ, không phải chữ
        if " " in t or t[:1].isupper() or re.search(r"[^\x00-\x7f]", t):
            out[d["id"]] = dv
    return out


def lint_scene(txt, name):
    """Lỗi hợp đồng của một tệp cảnh (dùng cho cảnh của phong cách và cảnh riêng của phim)."""
    out = []
    if txt.count("{{ID}}") < 2:
        out.append(f"{name}: phải có {{{{ID}}}} ở data-composition-id và __timelines")
    if "CK.scene(" not in txt or "window.__timelines[" not in txt:
        out.append(f"{name}: thiếu CK.scene(…) hoặc đăng ký __timelines trong script nội tuyến")
    m = re.search(r"data-composition-variables='(.*?)'", txt, re.S)
    try:
        dec = {v["id"] for v in json.loads(m.group(1))} if m else set()
    except ValueError:
        dec = set()
        out.append(f"{name}: data-composition-variables không phải JSON")
    for need in ("dur", "pre", "in"):
        if need not in dec:
            out.append(f"{name}: chưa khai báo biến «{need}»")
    if re.search(r"\b(?:tl|gsap)\.from\(", txt):
        out.append(f"{name}: dùng from() – đổi sang fromTo()")
    if re.search(r"Math\.random|Date\.now|setTimeout|setInterval|repeat:\s*-1", txt):
        out.append(f"{name}: có Math.random / Date.now / hẹn giờ / repeat -1 (không tất định)")
    return out, dec


def sources_text(plan, work):
    parts = [" ".join(str(w.get("w") or w.get("text") or "") for w in plan.get("words") or [])]
    for f in ("brief.txt", "script.txt", "edit-system.md"):
        p = os.path.join(work, f)
        if os.path.exists(p):
            parts.append(open(p, encoding="utf-8").read())
    for v in (plan.get("audio") or {}).get("voice") or []:
        parts.append(str(v.get("text") or ""))
    bp = C.brand_path(plan.get("brand", ""), work) if plan.get("brand") else None
    if bp and os.path.exists(bp) and not os.path.basename(os.path.dirname(bp)).startswith("_demo"):
        parts.append(json.dumps(C.load_json(bp), ensure_ascii=False))     # thương hiệu mẫu (_demo*) là hư cấu – không phải nguồn số liệu
    pj = os.path.join(os.path.dirname(os.path.dirname(work)), "project.json")
    if os.path.exists(pj):
        parts.append(open(pj, encoding="utf-8").read())
    return " ".join(parts)


def text_vars(vars_):
    for k, val in (vars_ or {}).items():
        if TIME_VAR.match(k) or not isinstance(val, str):
            if k == "value" and val not in (None, ""):
                yield k, str(val)
            continue
        yield k, val


def check(plan, work, v, check_files=True):
    fp = plan.get("film") or "film.json"
    fp = fp if os.path.isabs(fp) else os.path.join(work, fp)
    if not os.path.exists(fp):
        if check_files:
            v.err(f"chưa có bảng phim {fp} (trợ lý viết film.json – looks/README.md)")
        else:
            v.note("chưa có bảng phim film.json (bản nháp) – trợ lý chọn phong cách rồi viết sau khi có giọng đọc")
        return v
    try:
        film = C.load_json(fp)
    except ValueError as e:
        v.err(f"film.json không phải JSON: {e}")
        return v
    B = _build_mod()
    lid, vid = B.LP.split_id(film.get("look") or plan.get("lookId"))
    vid = film.get("variant") or plan.get("lookVariant") or vid
    ld = B.LP.look_dir(lid)
    if not ld:
        v.err(f"film.json: {B.LP.missing_note(lid)}")
        return v
    if vid is not None and not isinstance(vid, str):
        v.err("film.json: \"variant\" là tên biến thể (chuỗi), vd \"variant\": \"dem\"")
        return v
    look = B.LP.load(lid, vid)
    if look is None:
        v.err(f"film.json: {B.LP.variant_note(lid, vid)}")
        return v
    fxp = os.path.join(B.KIT, "fx.json")
    FX = C.load_json(fxp) if os.path.exists(fxp) else {"text": [], "transition": []}
    meta = B.LP.scene_meta(look)
    D = float(plan.get("duration") or 0)
    scs = sorted(film.get("scenes") or [], key=lambda s: float(s.get("start", 0)))
    if not scs:
        v.err("film.json chưa có cảnh nào")
        return v
    src_text = sources_text(plan, work)
    src_digits = set(re.findall(r"\d+", src_text))
    spans, kinds, t_prev = [], [], 0.0
    lo, hi = (look.get("pace") or {}).get("shot_len_s", [1.2, 6])
    for k, sc in enumerate(scs):
        name = sc.get("scene")
        tag = f"cảnh {k + 1} «{name}» ({float(sc.get('start', 0)):.2f}s)"
        st, d = float(sc.get("start", 0)), float(sc.get("dur", 0))
        if d <= 0:
            v.err(f"{tag}: dur phải > 0")
        if abs(st - t_prev) > GAP:
            v.err(f"{tag}: {'hở' if st > t_prev else 'chồng'} {abs(st - t_prev):.2f}s so với cảnh trước (cảnh phải nối kín)")
        t_prev = st + d
        txt_scene = None                     # cảnh riêng: chữ mặc định do chính người viết phim ghi – không xét
        if name == "custom":
            p = C.resolve(work, sc.get("src") or "")
            m = {"id": "custom:" + os.path.basename(str(sc.get("src"))), "roles": sc.get("roles") or [], "media": None, "cap": sc.get("cap", "low")}
            if not os.path.exists(p):
                v.err(f"{tag}: không có tệp cảnh riêng {sc.get('src')}")
                dec = set()
            else:
                txt = open(p, encoding="utf-8").read()
                errs, dec = lint_scene(txt, tag)
                for e in errs:
                    v.err(e)
                m["media"] = len({int(x) for x in re.findall(r'data-slot="(\d+)"', txt)})
        else:
            m = meta.get(name)
            if not m:
                v.err(f"{tag}: phong cách «{lid}» không có cảnh này – có: {', '.join(meta)}; hoặc viết cảnh riêng (scene: custom)")
                continue
            sp = B.LP.scene_file(look, name) or ""
            dec = set()
            if os.path.exists(sp):
                txt_scene = open(sp, encoding="utf-8").read()
                _, dec = lint_scene(txt_scene, tag)
        if txt_scene:
            for key, dv in sample_defaults(txt_scene).items():
                if key not in (sc.get("vars") or {}):
                    # một chữ ngắn («Bước», «Trước», «Sau») thường là chữ khung của cảnh → chỉ nhắc; cụm nhiều chữ là nội dung mẫu → lỗi
                    (v.err if " " in dv.replace("|", " ").strip() else v.warn)(f"{tag}: chưa ghi biến «{key}» – chữ mẫu của cảnh («{dv[:40]}») sẽ lọt vào phim (DAT-01); ghi chữ thật, "
                          f"hoặc \"{key}\": \"\" để bỏ trống")
        for key in (sc.get("vars") or {}):
            if dec and key not in dec:
                v.err(f"{tag}: biến «{key}» không có trong cảnh (có: {', '.join(sorted(dec - {'dur', 'pre', 'in'}))})")
        media = sc.get("media") or []
        need = int(m.get("media") or 0)
        if len(media) < need:
            v.err(f"{tag}: cần {need} ảnh / clip, mới có {len(media)}")
        for mm in media:
            src = mm.get("src") if isinstance(mm, dict) else mm
            if check_files and not os.path.exists(C.resolve(work, src or "")):
                v.err(f"{tag}: không thấy tệp {src}")
            f = (mm.get("focus") if isinstance(mm, dict) else None) or [50, 50]
            if not (0 <= float(f[0]) <= 100 and 0 <= float(f[1]) <= 100):
                v.err(f"{tag}: tâm khung {f} phải trong 0–100 (%)")
        if not sc.get("_hold") and (d < float(lo) - 0.4 or d > float(hi) + 1.5):
            v.warn(f"{tag}: dài {d:.1f}s, ngoài nhịp {lo}–{hi}s của phong cách (cố ý thì ghi \"_hold\": true)")
        for key, val in text_vars(sc.get("vars")):
            for part in re.split(r"[|;]", val):
                if PLAIN_NUM.match(part.replace("*", "")):
                    v.err(f"{tag}: «{part.strip()}» là số trơn – ghi danh từ rồi tới số («Bước 1») (VIS-09)")
            for num in re.findall(r"\d+", val):
                if num not in src_digits:
                    v.err(f"{tag}: số «{num}» trong «{val[:40]}» không có trong lời đọc / đề bài / thương hiệu / dự án (DAT-01)")
        fxt = (sc.get("fx") or {}).get("text")
        if fxt and not isinstance(fxt, str):
            v.err(f"{tag}: hiệu ứng chữ ghi bằng tên (chuỗi), vd \"fx\": {{\"text\": \"troi\"}}")
            fxt = None
        if fxt:
            reg = {x["id"]: x for x in FX.get("text", [])}
            if fxt not in reg:
                v.err(f"{tag}: hiệu ứng chữ «{fxt}» không có trong thư viện (look.py fx) – có: {', '.join(reg)}")
            elif name != "custom" and not B.LP.text_support(look, name)[0]:
                v.warn(f"{tag}: hiệu ứng chữ «{fxt}» sẽ bị bỏ qua – {B.LP.text_support(look, name)[1]}")
            elif int(reg[fxt].get("energy", 1)) > int(look.get("energy", 3)):
                v.warn(f"{tag}: hiệu ứng chữ «{reg[fxt]['name_vi']}» mạnh hơn phong cách «{look.get('name_vi')}» – dễ lạc tông (người dùng yêu cầu thì giữ)")
        fxd = sc.get("fx") or {}
        # text, accent, photo, land (data / opener / endcard: khối dựng cho phong cách, callable: false)
        kinds_fx = {k for k in FX if k not in ("_doc", "transition") and all(e.get("callable", True) is not False for e in FX[k])}
        alt_raw = fxd.get("alt")
        if alt_raw is not None and not (isinstance(alt_raw, str) or (isinstance(alt_raw, list) and all(isinstance(x, str) for x in alt_raw))):
            v.err(f"{tag}: \"alt\" là các từ thay thế ngăn bằng «|», vd \"fx\": {{\"text\": \"cuon-tu\", \"alt\": \"tốt|hời\"}}")
            alt_raw = None
        alt = B.LP.fx_alt(alt_raw) or B.LP.fx_alt((sc.get("vars") or {}).get("fxAlt"))
        n_alt = len([x for x in alt.split("|") if x]) if alt else 0
        if fxt in B.LP.FX_NEEDS_ALT:
            if not alt:
                ex = "tốt|hời" if fxt == "cuon-tu" else "tạm được"
                v.err(f"{tag}: hiệu ứng chữ «{fxt}» cần từ thay thế – ghi \"fx\": {{\"text\": \"{fxt}\", \"alt\": \"{ex}\"}}"
                      + (" (2–4 từ cuộn qua trước khi dừng ở từ *nhấn*)" if fxt == "cuon-tu" else " (chữ gõ trước rồi xoá, thay bằng từ *nhấn*)"))
            elif fxt == "cuon-tu" and not 2 <= n_alt <= 4:
                v.err(f"{tag}: «cuon-tu» cần 2–4 từ thay thế trong \"alt\" (đang có {n_alt}: «{alt}»)")
            elif fxt == "go-sua" and n_alt > 1:
                v.warn(f"{tag}: «go-sua» chỉ gõ trước MỘT chữ – dùng «{alt.split('|')[0]}», bỏ phần còn lại của \"alt\"")
            if alt and len(alt) > 60:
                v.err(f"{tag}: \"alt\" quá dài ({len(alt)} ký tự) – mỗi từ thay thế là một từ / cụm ngắn")
            if alt and not any("*" in str(val) for _, val in text_vars(sc.get("vars"))):
                v.warn(f"{tag}: «{fxt}» đổi từ *nhấn* của câu – chưa có từ *nhấn* thì dùng từ cuối")
        elif alt_raw is not None:
            v.warn(f"{tag}: \"alt\" chỉ dùng cho hiệu ứng chữ {' / '.join(B.LP.FX_NEEDS_ALT)} – bỏ qua")
        for kk in fxd:
            if kk == "alt":
                continue
            if kk == "data":
                v.err(f"{tag}: hiệu ứng số liệu (loại «data») chưa gọi theo cảnh được – đó là khối dựng cho phong cách (CK.chart.*); chọn cảnh số liệu của phong cách")
            elif kk in FX and kk not in ("_doc", "transition") and kk not in kinds_fx:
                api = "; ".join(str(e.get("api", "")).split(" · ")[0] for e in FX[kk])
                v.err(f"{tag}: loại «{kk}» chưa gọi theo cảnh được – đó là khối dựng cho phong cách ({api}); chọn cảnh mở / khung kết của phong cách")
            elif kk not in kinds_fx:
                v.err(f"{tag}: \"fx\" không có loại «{kk}» – có: {', '.join(sorted(kinds_fx))} (chuyển cảnh ghi \"in\")")
        look_d = dict(look, _dir=ld)
        cust = open(p, encoding="utf-8").read() if name == "custom" and os.path.exists(p) else None
        for kk, label, sup in (("photo", "hiệu ứng ảnh", lambda i: B.LP.photo_support(look_d, name, cust)),
                               ("land", "hiệu ứng đặt xuống", lambda i: B.LP.land_support(look_d, name, i, cust))):
            if kk not in fxd:
                continue
            fid, fopts = B.LP.fx_req(fxd.get(kk))
            reg = {x["id"]: x for x in FX.get(kk, [])}
            if fid not in reg:
                other = next((k for k in ("text", "accent", "photo", "land", "transition", "data") if k != kk and fid in {x["id"] for x in FX.get(k, [])}), None)
                hint = {"transition": " – đó là chuyển cảnh, ghi \"in\": …", "data": " – đó là khối số liệu của phong cách, chưa gọi theo cảnh được"}.get(
                    other, f" – đó là loại «{other}», ghi \"fx\": {{\"{other}\": \"{fid}\"}}" if other else "")
                v.err(f"{tag}: {label} «{fid}» không có trong thư viện (look.py fx) – có: {', '.join(reg)}{hint}")
                continue
            en_ = B.LP.land_energy(reg[fid], fopts) if kk == "land" else int(reg[fid].get("energy", 1))
            if en_ > int(look.get("energy", 3)):
                more = " (tuỳ chọn rung / phanh làm nó mạnh lên)" if en_ > int(reg[fid].get("energy", 1)) else ""
                v.warn(f"{tag}: {label} «{reg[fid]['name_vi']}» mạnh hơn phong cách «{look.get('name_vi')}»{more} – dễ lạc tông (người dùng yêu cầu thì giữ)")
            ok, why = sup(fid)
            if not ok:
                v.warn(f"{tag}: {label} «{reg[fid]['name_vi']}» bị bỏ qua ở cảnh này – {why}")
        if fxt and fxt in {x["id"] for x in FX.get("accent", [])}:
            v.err(f"{tag}: «{fxt}» là dấu nhấn, không phải hiệu ứng chữ – ghi \"fx\": {{\"accent\": \"{fxt}\"}}")
        fxa = fxd.get("accent")
        if fxa:
            reg = {x["id"]: x for x in FX.get("accent", [])}
            if fxa not in reg:
                hint = " – đó là hiệu ứng chữ, ghi \"fx\": {\"text\": …}" if fxa in {x["id"] for x in FX.get("text", [])} else ""
                v.err(f"{tag}: dấu nhấn «{fxa}» không có trong thư viện (look.py fx) – có: {', '.join(reg)}{hint}")
            else:
                if int(reg[fxa].get("energy", 1)) > int(look.get("energy", 3)):
                    v.warn(f"{tag}: dấu nhấn «{reg[fxa]['name_vi']}» mạnh hơn phong cách «{look.get('name_vi')}» – dễ lạc tông (người dùng yêu cầu thì giữ)")
                look_d = dict(look, _dir=ld)
                ok, why = B.LP.accent_support(look_d, name, open(p, encoding="utf-8").read() if name == "custom" and os.path.exists(p) else None)
                if not ok:
                    v.warn(f"{tag}: dấu nhấn «{reg[fxa]['name_vi']}» bị bỏ qua ở cảnh này – {why}")
                elif not any("*" in str(val) for _, val in text_vars(sc.get("vars"))):
                    v.warn(f"{tag}: dấu nhấn «{reg[fxa]['name_vi']}» cần một từ *nhấn* trong chữ của cảnh (viết *từ* trong vars) – chưa có thì không vẽ gì")
        spans.append({"s": st, "e": st + d, "cap": sc.get("cap", m.get("cap", "low")), "roles": set(m.get("roles") or []),
                      "kind": m["id"], "multi": (m.get("media") or 0) >= 2, "tag": tag, "in": sc.get("in"), "rep": bool(m.get("repeatable"))})
        kinds.append(m["id"])
    if abs(t_prev - D) > GAP:
        v.err(f"cảnh cuối kết thúc ở {t_prev:.2f}s nhưng phim dài {D:.2f}s")
    # ---- đa dạng
    for a, b in zip(spans, spans[1:]):
        if a["kind"] == b["kind"] and not b["rep"]:
            v.err(f"{b['tag']}: cùng kiểu cảnh với cảnh ngay trước – đổi sang kiểu khác hoặc viết cảnh riêng (VIS-10)")
    n = len(kinds)
    distinct = len(set(kinds))
    talk = sum(1 for x in spans if x["rep"]) > n / 2          # phim người nói: phần lớn là các đoạn nói nối nhau
    if n >= 6 and distinct < (2 if talk else 4):
        v.err(f"phim {n} cảnh chỉ dùng {distinct} kiểu cảnh – cần ít nhất 4 (VIS-10: không rập khuôn)")
    for kd in set(kinds):
        c = kinds.count(kd)
        if n >= 6 and c > max(2, n / 3) and not (meta.get(kd) or {}).get("repeatable"):
            v.warn(f"kiểu cảnh «{kd}» dùng {c}/{n} lần – quá 1/3 số cảnh")
    t = 0.0
    while t < D - 12:
        win = [x for x in spans if x["s"] < t + 20 and x["e"] > t]
        if win and not any(x["roles"] & TEXT_ROLES or x["multi"] or x["kind"].startswith("custom") for x in win):
            v.warn(f"đoạn {t:.0f}–{t + 20:.0f}s không có cảnh chữ chiếm khung, cảnh nhiều ảnh hay cảnh riêng nào – phim dễ đều đều")
        t += 10
    # ---- mở đầu / kết
    if "hook" not in spans[0]["roles"] and not spans[0]["kind"].startswith("custom"):
        v.err(f"{spans[0]['tag']}: cảnh đầu phải là cảnh mở (vai hook) – 3 giây đầu được thiết kế (VIS-11)")
    if "cta" not in spans[-1]["roles"] and not spans[-1]["kind"].startswith("custom"):
        v.warn(f"{spans[-1]['tag']}: cảnh cuối chưa phải khung kết (vai cta) – kết phải có một bước tiếp cụ thể (SCR-06)")
    # ---- tiếng gốc của clip (film.json › voice)
    for k, vv in enumerate(film.get("voice") or []):
        if check_files and not os.path.exists(C.resolve(work, vv.get("src") or "")):
            v.err(f"voice[{k}]: không thấy tệp {vv.get('src')}")
        if float(vv.get("dur", 0)) <= 0:
            v.err(f"voice[{k}]: dur phải > 0")
        elif float(vv.get("start", 0)) + float(vv["dur"]) > D + GAP:
            v.err(f"voice[{k}]: kết thúc ở {float(vv.get('start', 0)) + float(vv['dur']):.2f}s, sau khi phim hết ({D:.2f}s)")
    vs = sorted(film.get("voice") or [], key=lambda x: float(x.get("start", 0)))
    for a_, b_ in zip(vs, vs[1:]):
        if float(a_.get("start", 0)) + float(a_.get("dur", 0)) > float(b_.get("start", 0)) + GAP:
            v.err(f"voice: hai đoạn tiếng chồng nhau quanh {float(b_.get('start', 0)):.2f}s")
    # ---- chuyển cảnh
    tr = look.get("transitions") or {}
    cuts = [x for x in spans[1:]]
    soft = [x for x in cuts if (x["in"] or tr.get("default", "cut")) != "cut"]
    if len(cuts) >= 6 and tr.get("default", "cut") == "cut" and len(soft) > 0.6 * len(cuts):
        v.warn(f"{len(soft)}/{len(cuts)} cú cắt có chuyển cảnh phủ – chỉ đặt ở chỗ đổi phần (VIS-10)")
    for x in cuts:
        kd = x["in"]
        kit_tr = {t_["id"]: t_ for t_ in FX.get("transition", [])}
        if kd and kd != "cut" and kd not in (tr.get("kinds") or {}) and kd not in kit_tr:
            other = next((k for k in ("text", "accent", "photo", "land", "data", "opener", "endcard") if kd in {e["id"] for e in FX.get(k, [])}), None)
            hint = (f" – «{kd}» là khối dựng cho phong cách (loại «{other}»), chưa gọi theo cảnh được" if other in ("data", "opener", "endcard")
                    else f" – «{kd}» là hiệu ứng loại «{other}», ghi trong \"fx\"" if other else "")
            v.err(f"{x['tag']}: chuyển cảnh «{kd}» không có trong thư viện hay phong cách «{lid}» (look.py fx {lid}){hint}")
        elif kd in kit_tr and kd not in (tr.get("kinds") or {}) and int(kit_tr[kd].get("energy", 1)) > int(look.get("energy", 3)):
            v.warn(f"{x['tag']}: chuyển cảnh «{kit_tr[kd]['name_vi']}» mạnh hơn phong cách «{look.get('name_vi')}» – dễ lạc tông (người dùng yêu cầu thì giữ)")
    # ---- phụ đề
    cap = film.get("captions")
    words = plan.get("words") or []
    if cap is None and words:
        v.warn("film.json chưa có `captions` – người xem tắt tiếng không theo được (ghi `\"captions\": false` nếu cố ý)")
    if cap:
        phrases = cap.get("phrases") or []
        groups, warn = B.match_phrases(phrases, words)
        for w in warn:
            v.err(w)
        keys = 0
        for ph in phrases:
            text = ph["text"] if isinstance(ph, dict) else str(ph)
            if len(text.replace("*", "").split()) > 6:
                v.warn(f"phụ đề «{text}» dài hơn 6 chữ – ngắt theo cụm nghĩa (CAP-01)")
            keys += len(re.findall(r"\*[^*]+\*", text)) + (1 if isinstance(ph, dict) and ph.get("key") and "*" not in text else 0)
        if phrases and not (3 <= keys <= 8):
            v.warn(f"{keys} từ khoá tô màu trong phụ đề – nên 3–8 cả phim")
        covered = [False] * len(words)
        for g in groups:
            for i, w in enumerate(words):
                if g["s"] - 0.01 <= float(w["s"]) <= g["e"] + 0.01:
                    covered[i] = True
        miss = []
        for i, w in enumerate(words):
            if covered[i]:
                continue
            sp = next((x for x in spans if x["s"] <= float(w["s"]) < x["e"]), None)
            if sp and sp["cap"] not in ("off", False):
                miss.append((sp["tag"], str(w.get("w") or "")))
        if miss:
            by = {}
            for tg, wd in miss:
                by.setdefault(tg, []).append(wd)
            for tg, ws in list(by.items())[:6]:
                v.warn(f"{tg}: lời «{' '.join(ws)[:60]}» không có phụ đề mà cảnh không khai `cap: off`")
        for g in groups:
            sp = next((x for x in spans if x["s"] <= (g["s"] + g["e"]) / 2 < x["e"]), None)
            if sp and sp["cap"] in ("off", False):
                v.warn(f"{sp['tag']}: phụ đề «{g['t']}» rơi vào cảnh `cap: off` nên không hiện – bỏ cụm này hoặc đổi cap")
    v.note(f"phong cách {lid} · {n} cảnh · {distinct} kiểu cảnh · {sum(1 for k in kinds if k.startswith('custom'))} cảnh riêng")
    return v


def main():
    ap = argparse.ArgumentParser(description="Kiểm bảng phim film.json (mẫu look-hf)")
    ap.add_argument("plan", help="plan.json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-files", action="store_true")
    a = ap.parse_args()
    plan, work = C.plan_paths(a.plan)
    v = check(plan, work, V(), not a.no_files)
    if a.json:
        print(json.dumps({"errors": v.errors, "warnings": v.warnings, "info": v.infos}, ensure_ascii=False, indent=1))
    else:
        for m in v.infos:
            print(f"  · {m}")
        for m in v.warnings:
            print(f"  ! {m}")
        for m in v.errors:
            print(f"  ✗ {m}")
        print("ĐẠT" if not v.errors else f"KHÔNG ĐẠT: {len(v.errors)} lỗi, {len(v.warnings)} cảnh báo")
    sys.exit(1 if v.errors else 0)


if __name__ == "__main__":
    main()
