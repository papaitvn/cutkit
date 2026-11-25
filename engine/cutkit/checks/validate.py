"""validate – kiểm tra plan.json trước khi dựng: cấu trúc, file tồn tại, thời gian, vùng an toàn, phụ đề khớp lời đọc.

Lỗi (✗) làm thoát mã 1; cảnh báo (!) chỉ in ra. Thông báo bằng tiếng Việt, nêu rõ chỗ sai.

Ví dụ:
  .venv/bin/python -I scripts/validate.py work/dc/plan.json
  .venv/bin/python -I scripts/validate.py work/dc/plan.json --json
  .venv/bin/python -I scripts/validate.py projects/khach-a/videos/v1/plan.json      # tự nhận dự án khach-a
  .venv/bin/python -I scripts/validate.py work/x/plan.json --project khach-a          # dự án liên kết

Brand → Project → Video: in bảng thiết lập đã kế thừa và tầng nguồn (thương hiệu / dự án / video), rồi kiểm plan như
sẽ được dựng (thiết lập kế thừa đã điền). Thêm: VIS-05 phông thương hiệu đủ dấu tiếng Việt (✗), từ cấm của thương hiệu
trong chữ/lời dẫn (✗), thương hiệu còn NHÁP (!), plan.brand khác thương hiệu của dự án (!).
Kịch bản (SCR-01..06, scripts/script_check.py): mở bằng lời chào / tên thương hiệu / «xin giới thiệu» (✗); sáo ngữ, câu dài,
liệt kê danh từ, câu mở không có móc, thiếu câu kéo lại, lời kêu gọi chung chung, thiếu plan.script.style (!).
"""
import argparse
import json
import os
import re
import sys

from cutkit.core import dvcommon as C  # noqa: E402

ENGINES = {"remotion", "hyperframes"}
STYLES = {"chac-chan", "ban-ve", "nang-luong", "sang-trong"}
MOVES = {"in", "out", "punch", "still", "auto", "drift", "rise"}  # drift/rise: brand-film-wide
TRANS = {"cut", "wipe", "dip", "whip", "leak", "flash", "blur", "block", "punch", "dissolve", "occlude"}  # dissolve/occlude: brand-film-wide
OVERLAY_TYPES = {"hook", "title", "callout", "checklist", "stat", "word", "lower", "freeze", "endcard", "frame", "level", "dim", "tags",
                 "chapter", "interview", "quote", "place", "brandcard"}  # dòng 2: brand-film-wide (PLAN_SCHEMA "Bổ sung bf-*")
EPS = 0.02


def check_variety(plan, v):
    """VIS-10: no all-cut film, no transition / camera move on > 60 % of the shots, the same transition or move at most
    2 times in a row, at least one non-cut transition in every 30 s, the same overlay effect at most 2 times in a row."""
    shots = sorted((s for s in plan.get("shots") or [] if num(s.get("start"))), key=lambda s: s["start"])
    n = len(shots)
    if n < 6:
        return
    tr = [(s.get("transitionIn") or "cut", s) for s in shots[1:]]
    def mkey(s):        # hf-push presets / handheld shake are distinct moves (scripts/director.py move_key)
        m = s.get("move") or "auto"
        if m == "hf-push" and isinstance(s.get("push"), dict) and s["push"].get("preset"):
            m = f"hf-push:{s['push']['preset']}"
        return m + ("+handheld" if s.get("shake") else "")
    mv = [(mkey(s), s) for s in shots]
    names = [t for t, _ in tr]
    if all(t == "cut" for t in names):
        v.err(f"VIS-10: cả {n} cảnh đều cắt thẳng – thêm chuyển cảnh theo kế hoạch hiệu ứng (brainstorm.py → «Kế hoạch hiệu ứng»)")
    for label, seq, total in (("chuyển cảnh", names, len(names)), ("chuyển động máy", [m for m, _ in mv], n)):
        cnt = {}
        for x in seq:
            cnt[x] = cnt.get(x, 0) + 1
        for x, c in sorted(cnt.items(), key=lambda kv: -kv[1]):
            if total and c / total > 0.6:
                v.err(f"VIS-10: {label} «{x}» chiếm {c}/{total} cảnh ({c / total:.0%} > 60%) – đổi bớt sang kiểu khác")
            break
    for label, seq in (("chuyển cảnh", tr), ("chuyển động máy", mv)):
        run, prev, hits = 0, None, []
        for x, s in seq:
            run = run + 1 if x == prev else 1
            prev = x
            if run == 3:
                hits.append((x, s.get("id")))
        for x in dict.fromkeys(h[0] for h in hits):
            at = ", ".join(str(i) for y, i in hits if y == x)
            (v.warn if x == "cut" else v.err)(f"VIS-10: {label} «{x}» lặp 3 lần liên tiếp (tới cảnh {at}) – tối đa 2")
    D = float(plan.get("duration") or 0)
    t = 0.0
    while t + 30 <= D + 1e-6 or (t == 0 and D > 0):
        win = [x for x, s in tr if t <= float(s["start"]) < t + 30]
        if len(win) >= 4 and all(x == "cut" for x in win):
            v.err(f"VIS-10: {t:.0f}–{min(D, t + 30):.0f}s toàn cắt thẳng ({len(win)} cú) – cần ít nhất một chuyển cảnh khác")
        t += 15
        if t + 30 > D:
            break
    eff = [o.get("_effect") or (o.get("props") or {}).get("id") or f"{o.get('type')}:{(o.get('props') or {}).get('look', '')}"
           for o in sorted(plan.get("overlays") or [], key=lambda o: o.get("start", 0)) if o.get("type") not in ("endcard", "freeze", "hf-captions")]
    for i in range(2, len(eff)):
        if eff[i] == eff[i - 1] == eff[i - 2]:
            v.warn(f"VIS-10: hiệu ứng chữ «{eff[i]}» lặp 3 lần liên tiếp – đổi một lần sang kiểu khác")
            break



def check_density(plan, v):
    """VIS-11: a designed opening (≥ 3 devices in the first 5 s) and a text / graphic effect at least every 10 s.
    A plan that was thinned out after the effect director ran fails here – restraint means slower, never fewer."""
    from cutkit.legacy import director as DIR   # noqa: E402
    dur = float(plan.get("duration") or 0)
    shots = [s for s in plan.get("shots") or [] if num(s.get("start"))]
    if dur < 12 or len(shots) < 3:
        return
    waived = ((plan.get("look") or {}).get("sparse") or {}).get("approvedBy")
    bad = v.warn if waived else v.err
    names = {"rapid-cuts": "chuỗi cắt nhanh", "transition": "chuyển cảnh", "camera": "chuyển động máy mạnh", "title": "tiêu đề/đồ họa",
             "second-graphic": "đồ họa thứ hai", "sound": "âm thanh nhấn"}
    dev = DIR.opening_devices(plan)
    if len(dev) < 3:
        have = ", ".join(names[d] for d in dev) or "không có gì"
        need = ", ".join(n for k, n in names.items() if k not in dev)
        bad(f"VIS-11: mở đầu chưa được thiết kế – 5 giây đầu mới có {len(dev)}/3 thủ pháp ({have}); thêm: {need} "
            f"(brainstorm.py → «Kế hoạch hiệu ứng», mẫu mở đầu trong thư viện)")
    if dur >= 20:
        d = DIR.density_summary(plan)
        if d["maxGap"] > 10.0:
            bad(f"VIS-11: {d['gapAt'][0]:.1f}–{d['gapAt'][1]:.1f}s ({d['maxGap']:.0f} giây) không có hiệu ứng chữ/đồ họa nào – "
                f"tối đa 10 giây; cả video mới có {d['events']} hiệu ứng ({d['perMinute']:g}/phút). Đặt hiệu ứng theo từng câu "
                f"(thành phần Cutkit); phong cách nhẹ nhàng chỉ làm chậm, không bỏ bớt")
    if waived:
        v.note(f"VIS-11: mật độ thưa được người dùng chấp thuận ({waived})")


class V:
    def __init__(self):
        self.errors, self.warnings, self.infos = [], [], []

    def note(self, m):
        self.infos.append(m)

    def err(self, m):
        self.errors.append(m)

    def warn(self, m):
        self.warnings.append(m)



ILLUS = re.compile(r"minh\s*h(?:ọa|oạ|oa)|illustrat", re.I)


def illustrative_cover(ovs, s0, s1):
    """DAT-01: số liệu minh họa (thương hiệu hư cấu, demo) được phép khi một chữ trên hình ghi rõ «… minh họa» /
    «illustrative» suốt khoảng [s0, s1] (vd. overlay lower «HÌNH & THÔNG TIN MINH HỌA»)."""
    import unicodedata
    for o in ovs or []:
        p = o.get("props") or {}
        txt = unicodedata.normalize("NFC", " ".join(str(p.get(k, "")) for k in ("text", "sub", "role", "name", "label", "kicker")))
        try:
            a, b = float(o["start"]), float(o["start"]) + float(o["dur"])
        except (KeyError, TypeError, ValueError):
            continue
        if ILLUS.search(txt) and a <= s0 + 0.05 and b >= s1 - 0.05:
            return True
    return False

def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


COUNTER_RE = re.compile(r"^\s*(\d+\s*/\s*\d+|0\d+)\s*$")     # VIS-09: «1/3», «01 / 03», «02»


def text_values(x, path=""):
    """Mọi chuỗi chữ trong props (đệ quy) → [(đường dẫn, chuỗi)]."""
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, dict):
        for k, val in x.items():
            if k not in ("src", "clip", "look", "transitionIn", "side", "align", "group", "dm", "locale", "shot"):
                yield from text_values(val, f"{path}.{k}" if path else k)
    elif isinstance(x, list):
        for i, val in enumerate(x):
            yield from text_values(val, f"{path}[{i}]")


def check_counters(plan, v):
    """VIS-09: cảnh báo số thứ tự trơn / dạng phân số trong chữ hiển thị (overlay props, sections, captionGroups)."""
    srcs = [(f"overlay {o.get('type')}@{o.get('start')}", o.get("props") or {}) for o in plan.get("overlays") or []]
    srcs += [(f"section {s.get('id')}", {"num": s.get("num", ""), "title": s.get("title", ""), "sub": s.get("sub", "")}) for s in plan.get("sections") or []]
    srcs += [(f"phụ đề @{g.get('s')}", {"text": g.get("text", "")}) for g in plan.get("captionGroups") or []]
    for where, props in srcs:
        for path, txt in text_values(props):
            if COUNTER_RE.match(txt):
                v.warn(f"VIS-09: {where} {path} = «{txt}» là số thứ tự trơn – ghi danh từ + số («Phòng 1», «Bước 2», «Step 2»)")


_COV = {}


def check_brand_rules(plan, b, bd, v):
    """Brand v2 + VIS-05: phông đủ dấu tiếng Việt, thương hiệu nháp, từ cấm của thương hiệu trong chữ/lời dẫn."""
    from cutkit.core import brand as B   # noqa: E402 (scripts/brand.py)
    if b.get("status") == "draft" or plan.get("brand", "").endswith("brand.draft.json"):
        v.warn("brand đang là NHÁP – duyệt bằng `brand.py approve` trước khi giao video")
    for k, p in (b.get("fonts") or {}).items():
        fp = os.path.join(bd, p)
        if os.path.exists(fp):
            if fp not in _COV:
                _COV[fp] = B.vi_coverage(fp)
            cov = _COV[fp]
            if cov["error"]:
                v.warn(f"brand: phông {k} ({p}) không đọc được bảng ký tự: {cov['error']}")
            elif not cov["ok"]:
                v.err(f"VIS-05: phông {k} ({cov['family'] or p}) thiếu chữ tiếng Việt: {''.join(cov['missing'][:16])}")
    w = b.get("wording") or {}
    banned = [x for x in (w.get("banned") or []) + (w.get("bannedClaims") or []) if x and B.fold(x)]
    if not banned:
        return
    srcs = [(f"overlay {o.get('type')}@{o.get('start')}", o.get("props") or {}) for o in plan.get("overlays") or []]
    srcs += [(f"section {s.get('id')}", {"title": s.get("title", ""), "sub": s.get("sub", "")}) for s in plan.get("sections") or []]
    srcs.append(("lời dẫn", {"words": " ".join(x.get("w", "") for x in plan.get("words") or [])}))
    srcs += [(f"phụ đề @{g.get('s')}", {"text": g.get("text", "")}) for g in plan.get("captionGroups") or []]
    for where, props in srcs:
        for path, txt in text_values(props):
            ft = " " + " ".join(re.findall(r"[a-z0-9]+", _fold_spaced(txt))) + " "
            for x in banned:
                fx = " " + " ".join(re.findall(r"[a-z0-9]+", _fold_spaced(x))) + " "
                if fx.strip() and fx in ft:
                    v.err(f"thương hiệu cấm «{x}»: có trong {where} {path} – «{txt[:60]}»")


def brand_variants(bp):
    """brand.en.json / brand.vi.json next to brand.json (same brand, other-language name such as «Lollo Mart»)."""
    d = os.path.dirname(bp)
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if re.fullmatch(r"brand\.[a-z]{2}\.json", f)
            and os.path.join(d, f) != bp]


def check_script(plan, brands, v):
    """SCR-01..06: lời dẫn trong plan (audio.voice[].text, không có thì words) – scripts/script_check.py."""
    from cutkit.checks import script_check as SC   # noqa: E402
    res = SC.check_plan(plan, brands)
    for m in res["errors"]:
        v.err(m)
    for m in res["warnings"]:
        v.warn(m)
    for m in res.get("infos", []):
        v.note(m)


def _fold_spaced(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s).lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def tiers_report(plan, work, project=None):
    """Brand → Project → Video: giá trị đã kế thừa + tầng nguồn (project.resolve)."""
    from cutkit.core import project as P   # noqa: E402 (scripts/project.py)
    try:
        res = P.resolve(plan, work, project)
    except SystemExit:
        return None, [f"không thấy dự án {project}"]
    msgs = []
    pb = (res.get("projectData") or {}).get("brand")
    vb = P.brand_slug_of(plan.get("brand"))
    if pb and vb and pb != vb:
        msgs.append(f"plan.brand «{vb}» khác thương hiệu của dự án «{pb}» – video đang ghi đè (cố ý?)")
    if res.get("project") and vb and vb.startswith("_demo"):
        msgs.append(f"video thuộc dự án {res['project']} nhưng plan.brand là thương hiệu MẪU {vb}")
    for k in ("intro", "outro"):
        x = res["values"].get(k)
        if x and not os.path.exists(str(x["value"])):
            msgs.append(f"dự án: {k} {x['value']} không tồn tại")
    return res, msgs


def check_voice_takes(au, work, v):
    """VO-05: lời dẫn là một lượt đọc liền. Một file take đặt nhiều lần = lỗi (chép nhầm timeline.voice thay vì
    timeline.audioVoice); lời đọc từng câu (voice/manifest.json mode "lines" / không có mode mà nhiều phần) = cảnh báo."""
    srcs = [x.get("src") for x in au.get("voice") or []]
    dup = sorted({x for x in srcs if x and srcs.count(x) > 1})
    if dup:
        v.err(f"VO-05: audio.voice đặt cùng một file nhiều lần ({', '.join(dup)}) – dùng timeline.audioVoice (một mục mỗi take)")
    man = C.load_json(os.path.join(work, "voice", "manifest.json"), {}) if work else {}
    if srcs and man.get("sections") and man.get("mode", "lines") == "lines" and len(man["sections"]) > 1:
        v.warn("VO-05: lời dẫn đọc từng câu rồi ghép (voice.py --mode lines) – ngữ điệu bị ngắt mỗi câu; đọc lại một lượt "
               "liền bằng voice.py (mặc định), chỉ đọc lại riêng một câu hỏng bằng --only")


def check(plan, work, v, check_files=True):
    check_counters(plan, v)
    # --- đầu plan
    for k in ("version", "slug", "engine", "template", "format", "duration", "brand"):
        if k not in plan:
            v.err(f"thiếu trường bắt buộc «{k}»")
    if plan.get("engine") not in ENGINES:
        v.err(f"engine «{plan.get('engine')}» không hợp lệ (remotion | hyperframes)")
    tpl = plan.get("template")
    if tpl and not os.path.isdir(os.path.join(C.ROOT, "templates", tpl)):
        v.err(f"không có mẫu templates/{tpl}")
    if "style" in plan and plan["style"] not in STYLES:
        v.err(f"style «{plan['style']}» không hợp lệ ({' | '.join(sorted(STYLES))})")
    f = plan.get("format") or {}
    W, H, fps = f.get("w"), f.get("h"), f.get("fps")
    if (W, H) not in ((1080, 1920), (1920, 1080)):
        v.warn(f"format {W}x{H} không phải 1080x1920 / 1920x1080 – mẫu có thể không hỗ trợ")
    if not num(fps) or not 10 <= fps <= 120:
        v.err(f"format.fps «{fps}» không hợp lệ")
    W, H = W or 1080, H or 1920
    D = plan.get("duration")
    if not num(D) or D <= 0:
        v.err("duration phải là số > 0")
        D = 1e9
    portrait = H > W
    if plan.get("brand"):
        bp = C.brand_path(plan["brand"], work)
        if not os.path.exists(bp):
            v.err(f"không thấy brand {plan['brand']}")
        else:
            b = C.load_json(bp)
            bd = os.path.dirname(bp)
            for k in ("colors", "fonts", "logo", "contact"):
                if k not in b:
                    v.warn(f"brand thiếu «{k}»")
            for k, p in (b.get("fonts") or {}).items():
                if not os.path.exists(os.path.join(bd, p)):
                    v.err(f"brand: phông {k} không tồn tại ({p})")
            if b.get("logo") and not os.path.exists(os.path.join(bd, b["logo"])):
                v.err(f"brand: logo không tồn tại ({b['logo']})")
            check_brand_rules(plan, b, bd, v)
            check_script(plan, [b] + [C.load_json(x) for x in brand_variants(bp)], v)
    elif plan.get("words") or (plan.get("audio") or {}).get("voice"):
        check_script(plan, [], v)

    def fexists(rel, what):
        if check_files and rel and not os.path.exists(C.resolve(work, rel)):
            v.err(f"{what}: không thấy file {rel}")
            return False
        return True

    def span(what, s, d):
        if not num(s) or not num(d):
            v.err(f"{what}: start/dur phải là số")
            return False
        if s < -EPS:
            v.err(f"{what}: start {s} < 0")
        if d <= 0:
            v.err(f"{what}: dur {d} ≤ 0")
        if s + d > D + EPS:
            v.err(f"{what}: kết thúc {s + d:.2f}s vượt duration {D}s")
        return True

    # --- tiếng
    au = plan.get("audio") or {}
    for i, x in enumerate(au.get("voice") or []):
        what = f"audio.voice[{i}] {x.get('src')}"
        if fexists(x.get("src"), what) and check_files and num(x.get("start")):
            dd = C.media_duration(C.resolve(work, x["src"]))
            if x["start"] + dd > D + EPS:
                v.err(f"{what}: lời dẫn kết thúc {x['start'] + dd:.2f}s, quá duration {D}s")
    check_voice_takes(au, work, v)
    vs = sorted((x.get("start", 0), x.get("src")) for x in au.get("voice") or [])
    if check_files:
        for (s1, a1), (s2, a2) in zip(vs, vs[1:]):
            if os.path.exists(C.resolve(work, a1)) and s1 + C.media_duration(C.resolve(work, a1)) > s2 + EPS:
                v.warn(f"lời dẫn {a1} chồng lên {a2}")
    m = au.get("music")
    if m:
        fexists(m.get("src"), "audio.music")
        if not 0 <= m.get("volume", 0.3) <= 1.5:
            v.warn("audio.music.volume ngoài 0–1.5")
    for i, x in enumerate(au.get("sfx") or []):
        fexists(x.get("src"), f"audio.sfx[{i}]")
        if num(x.get("start")) and x["start"] > D:
            v.err(f"audio.sfx[{i}] bắt đầu {x['start']}s sau khi video kết thúc")

    # --- chữ + phụ đề
    words = plan.get("words") or []
    prev = -1
    for i, w in enumerate(words):
        if not (num(w.get("s")) and num(w.get("e"))) or w["e"] < w["s"]:
            v.err(f"words[{i}] «{w.get('w')}»: mốc s/e sai")
            continue
        if w["s"] < prev - EPS:
            v.err(f"words[{i}] «{w['w']}» không theo thứ tự thời gian")
        if w["w"] in C.DASHES:
            v.warn(f"words[{i}] là gạch ngang – nên bỏ")
        prev = w["s"]
        if w["e"] > D + EPS:
            v.err(f"words[{i}] «{w['w']}» kết thúc sau duration")
    norm = [C.norm_word(w.get("w", "")) for w in words]
    cursor, pe = 0, -1
    for g, cg in enumerate(plan.get("captionGroups") or []):
        toks = [C.norm_word(t) for t in cg.get("text", "").split() if t not in C.DASHES]
        if not toks:
            v.err(f"captionGroups[{g}] rỗng")
            continue
        # tìm vị trí khớp: ưu tiên chỉ số "i", rồi tìm tiếp từ cursor
        cand = [cg["i"][0]] if isinstance(cg.get("i"), list) else []
        cand += [j for j in range(cursor, len(norm)) if norm[j] == toks[0]]
        hit = next((j for j in cand if norm[j:j + len(toks)] == toks), None)
        if hit is None:
            near = " ".join(w["w"] for w in words[cursor:cursor + len(toks) + 2])
            v.err(f"captionGroups[{g}] «{cg.get('text')}» không khớp lời đọc theo thứ tự (lời đọc tiếp theo: «{near}»)")
            continue
        if hit < cursor:
            v.err(f"captionGroups[{g}] «{cg.get('text')}» lùi lại chữ đã dùng")
        cursor = hit + len(toks)
        ws, we = words[hit]["s"], words[cursor - 1]["e"]
        if abs(cg.get("s", ws) - ws) > 0.15 or abs(cg.get("e", we) - we) > 0.15:
            v.warn(f"captionGroups[{g}] «{cg['text']}»: mốc {cg.get('s')}–{cg.get('e')} lệch với chữ ({ws:.2f}–{we:.2f})")
        if cg.get("s", 0) < pe - EPS:
            v.err(f"captionGroups[{g}] chồng lên cụm trước")
        pe = cg.get("e", 0)
        if len(cg.get("text", "")) > 26:
            v.warn(f"captionGroups[{g}] «{cg['text']}» dài {len(cg['text'])} ký tự – dễ xuống 2 dòng")

    # --- cảnh
    shots = plan.get("shots") or []
    ids = [s.get("id") for s in shots]
    if len(set(ids)) != len(ids):
        v.err("shots có id trùng")
    for s in shots:
        what = f"shot {s.get('id')}"
        span(what, s.get("start"), s.get("dur"))
        if s.get("move", "auto") not in MOVES:
            v.err(f"{what}: move «{s.get('move')}» không hợp lệ")
        if s.get("transitionIn", "cut") not in TRANS:
            v.err(f"{what}: transitionIn «{s.get('transitionIn')}» không hợp lệ")
        if s.get("src"):
            if check_files and os.path.exists(C.resolve(work, s["src"])):
                need = s["dur"] + (0.5 if s.get("transitionIn") == "wipe" and s.get("start", 0) >= 0.5 else 0)
                have = C.media_duration(C.resolve(work, s["src"]))
                if have + 0.05 < need:
                    v.warn(f"{what}: file dài {have:.2f}s < cần {need:.2f}s (khung cuối đứng hình)")
            elif not s.get("clip"):
                fexists(s["src"], what)
            else:
                v.warn(f"{what}: chưa cắt (chạy cut.py)")
        elif not s.get("clip"):
            v.err(f"{what}: thiếu cả src lẫn clip")
        else:
            v.warn(f"{what}: chưa cắt (chạy cut.py)")
    ss = sorted((s for s in shots if num(s.get("start")) and num(s.get("dur"))), key=lambda s: s["start"])
    ends = [o for o in plan.get("overlays") or [] if o.get("type") in ("endcard", "brandcard")]
    cover_end = min([o["start"] for o in ends] + [D])
    t = 0.0
    for s in ss:
        if s["start"] > t + EPS:
            v.warn(f"khoảng trống {t:.2f}–{s['start']:.2f}s không có cảnh (màn đen)")
        if s["start"] < t - EPS:
            v.err(f"shot {s['id']} ({s['start']}s) chồng lên cảnh trước (kết thúc {t:.2f}s)")
        t = max(t, s["start"] + s["dur"])
    if ss and t < cover_end - EPS:
        v.warn(f"cảnh kết thúc {t:.2f}s nhưng video (trước khung kết) dài tới {cover_end:.2f}s")

    # --- overlay
    ovs = plan.get("overlays") or []
    y0, y1 = (168, 1330) if portrait else (0, H)
    x0, x1 = (0, W) if portrait else (W * 0.05, W * 0.95)
    lanes = {}
    for i, o in enumerate(ovs):
        t_, p = o.get("type"), o.get("props") or {}
        what = f"overlay[{i}] {t_}@{o.get('start')}"
        if t_ not in OVERLAY_TYPES:
            v.warn(f"{what}: kiểu lạ – mẫu sẽ bỏ qua")
        if not span(what, o.get("start"), o.get("dur")):
            continue
        s0, s1 = o["start"], o["start"] + o["dur"]

        def inside(t):
            return s0 - EPS <= t <= s1 + EPS

        def pt(name, xy, text=True):
            if not (isinstance(xy, list) and len(xy) == 2 and all(num(c) for c in xy)):
                v.err(f"{what}: {name} phải là [x, y]")
                return
            x, y = xy
            if not (0 <= x <= W and 0 <= y <= H):
                v.err(f"{what}: {name} {xy} nằm ngoài khung {W}x{H}")
            elif text and not (y0 - 60 <= y <= y1 and x0 <= x <= x1):
                v.warn(f"{what}: {name} {xy} ngoài vùng an toàn chữ (y {y0}–{y1})")

        if t_ == "callout":
            if "target" in p:
                pt("target", p["target"], text=False)
            if "anchor" in p:
                pt("anchor", p["anchor"])
            if not p.get("text"):
                v.err(f"{what}: thiếu text")
        elif t_ in ("checklist", "tags"):
            for k, it in enumerate(p.get("items") or []):
                if "at" in it and not inside(it["at"]):
                    v.err(f"{what}: items[{k}].at {it['at']} ngoài khoảng {s0}–{s1:.2f} (at là giây tuyệt đối)")
        elif t_ == "word":
            for k, ln in enumerate(p.get("lines") or []):
                if "at" in ln and not inside(ln["at"]):
                    v.err(f"{what}: lines[{k}].at {ln['at']} ngoài khoảng {s0}–{s1:.2f}")
        elif t_ == "stat":
            if not num(p.get("value")):
                v.err(f"{what}: value phải là số (và phải là số liệu THẬT khách đưa)")
            if p.get("placeholder"):
                v.warn(f"{what}: số liệu còn là chỗ trống của kế hoạch hiệu ứng – điền số THẬT khách đưa rồi bỏ «placeholder» (DAT-01), không có số thì đổi hiệu ứng")
        elif t_ == "level":
            if "target" in p:
                pt("target", p["target"], text=False)
            if "lockAt" in p and not inside(p["lockAt"]):
                v.err(f"{what}: lockAt {p['lockAt']} ngoài khoảng overlay (giây tuyệt đối)")
        elif t_ == "dim":
            for k in ("from", "to"):
                if k not in p:
                    v.err(f"{what}: thiếu {k}")
                else:
                    pt(k, p[k], text=False)
        elif t_ == "frame":
            for k, x in enumerate(p.get("sheets") or []):
                if "at" in x and not inside(x["at"]):
                    v.err(f"{what}: sheets[{k}].at ngoài khoảng overlay")
        elif t_ == "hook" and not p.get("lines"):
            v.err(f"{what}: thiếu lines")
        elif t_ == "freeze":
            if p.get("shot") and p["shot"] not in ids:
                v.err(f"{what}: shot «{p['shot']}» không có trong shots")
        lane = {"hook": "big", "word": "big", "stat": "big", "endcard": "end", "title": "title", "checklist": "card", "frame": "frame"}.get(t_)
        if lane:
            for (a, b, w2) in lanes.get(lane, []):
                if s0 < b - EPS and a < s1 - EPS:
                    v.warn(f"{what}: chồng thời gian với {w2} (cùng vùng màn hình)")
            lanes.setdefault(lane, []).append((s0, s1, what))
    if sum(1 for o in ovs if o.get("type") == "word") > 2:
        v.warn("quá 2 overlay word (câu lớn tối đa 2 lần mỗi video)")
    check_variety(plan, v)
    check_density(plan, v)
    if plan.get("template") == "look-hf":         # LOOK-01: the film sheet is the plan – scripts/film_check.py
        try:
            from cutkit.styles import film_check as FC   # noqa: E402
        except ImportError:
            FC = None
            v.err("plan dùng mẫu look-hf (dựng theo phong cách) nhưng bản Cutkit này không có phần phong cách")
        if FC:
            FC.check(plan, work, v, check_files)
    return v


def main():
    ap = argparse.ArgumentParser(description="Kiểm tra plan.json (cấu trúc, file, thời gian, vùng an toàn, phụ đề)")
    ap.add_argument("plan", help="plan.json")
    ap.add_argument("--no-files", action="store_true", help="không kiểm tra file tồn tại")
    ap.add_argument("--json", action="store_true", help="in kết quả JSON")
    ap.add_argument("--project", help="slug dự án (mặc định: tự nhận từ thư mục video / plan.project)")
    a = ap.parse_args()
    plan, work = C.plan_paths(a.plan)
    proj = a.project
    if not proj and str(plan.get("project", "")).startswith("projects/"):
        proj = plan["project"].split("/")[1]
    res, tmsgs = tiers_report(plan, work, proj)
    if res and res["values"]:
        from cutkit.core import project as P   # noqa: E402
        plan_eff, _filled = P.apply(plan, res)     # đánh giá đúng thứ sẽ dựng (render.py điền cùng các giá trị này)
    else:
        plan_eff = plan
    v = check(plan_eff, work, V(), not a.no_files)
    for m in tmsgs:
        v.warn(m)
    if a.json:
        print(json.dumps({"ok": not v.errors, "errors": v.errors, "warnings": v.warnings, "infos": v.infos,
                          "resolved": {k: {"value": x["value"], "source": x["source"]} for k, x in (res or {}).get("values", {}).items()},
                          "project": (res or {}).get("project")}, ensure_ascii=False, indent=2))
    else:
        if res and res["values"]:
            from cutkit.core import project as P   # noqa: E402
            print(f"  Thiết lập kế thừa (thương hiệu → dự án → video){' – dự án ' + res['project'] if res.get('project') else ''}:")
            for r in P.table(res):
                print("  " + r)
        for m in v.errors:
            print(f"  ✗ {m}")
        for m in v.warnings:
            print(f"  ! {m}")
        for m in v.infos:
            print(f"  · {m}")
        print(f"{'HỢP LỆ' if not v.errors else 'KHÔNG HỢP LỆ'}: {len(v.errors)} lỗi, {len(v.warnings)} cảnh báo – {a.plan}")
    sys.exit(1 if v.errors else 0)


if __name__ == "__main__":
    main()
