"""genres – giọng văn mặc định theo THỂ LOẠI video (SCR-09, data/genres.csv).

Thể loại quyết định cách viết (câu mở, phải có, cấm, kêu gọi) và cách đọc; phong cách (looks/<id>/look.json › voice.genre)
chỉ cho thể loại mặc định khi đề bài không nói. Thứ tự chọn:
  1. từ khoá trong đề bài (cột `when`, khớp bỏ dấu, theo từ; cụm dài thắng cụm ngắn; bỏ cụm đứng sau «không/no»),
  2. thể loại của phong cách đã chọn (look.json › voice.genre),
  3. loại video (cột `video_types`),
  4. thể loại có cùng kiểu kịch bản, cuối cùng `gioi-thieu` – không bao giờ mặc định kể chuyện.
Cách đọc: thể loại đến từ phong cách → dùng voice.delivery của phong cách (cụ thể hơn); thể loại khác phong cách (vd bản
tin trên phong cách Tết, hoặc đề bài nói rõ) → cách đọc của thể loại.

check(sents, genre) – kiểm heuristic theo thể loại cho script_check: ✗ chỉ cho cụm cấm rõ ràng (`banned_match`),
! cho câu mở / phải có (`hook_check`, `hook_cues`).
"""
import json
import os
import re

from cutkit.kb import kbcore as K  # noqa: E402

FILE = "genres.csv"
FALLBACK = "gioi-thieu"
NEG = {"khong", "no", "not", "chua", "khong co", "without"}
_CACHE = {}


def data_dir():
    return os.environ.get("CUTKIT_DATA") or os.path.join(K.ROOT, "data")


def rows(ddir=None):
    p = os.path.join(ddir or data_dir(), FILE)
    try:
        key = (p, os.path.getmtime(p))
    except OSError:
        return []
    if key not in _CACHE:
        _CACHE.clear()
        _CACHE[key] = K.load_csv(p)
    return _CACHE[key]


def get(gid, ddir=None):
    g = K.fold(gid or "").strip()
    for r in rows(ddir):
        if K.fold(r.get("id", "")) == g or K.fold(r.get("name_vi", "")) == g:
            return r
    return None


def _ft(s):
    return " " + " ".join(re.findall(r"[a-z0-9']+", K.fold(s))) + " "


def has(ft, phrase):
    p = _ft(phrase)
    return p.strip() != "" and p in ft


def cue_hits(brief, ddir=None):
    """{genre id: [matched cue phrases]} – longest phrase wins (a cue inside a longer matched cue is dropped),
    cues right after a negation («không khuyến mãi», «no discount») do not count."""
    toks = _ft(brief).split()
    found = []
    for r in rows(ddir):
        for p in K.split_list(r.get("when", "")):
            pt = _ft(p).split()
            if not pt:
                continue
            n = len(pt)
            for i in range(len(toks) - n + 1):
                if toks[i:i + n] == pt:
                    prev = toks[i - 1] if i else ""
                    prev2 = " ".join(toks[max(0, i - 2):i])
                    if prev in NEG or prev2 in NEG:
                        continue
                    found.append((r["id"], p, i, i + n))
    keep = []
    for g, p, a, b in found:
        inside = any((a2 <= a and b <= b2 and (b2 - a2) > (b - a)) for _, _, a2, b2 in found)
        if not inside:
            keep.append((g, p))
    out = {}
    for g, p in keep:
        if p not in out.setdefault(g, []):
            out[g].append(p)
    return out


def look_voice(look_id):
    """looks/<id>/look.json › voice (genre, delivery…) or {}."""
    if not look_id:
        return {}
    try:
        from cutkit.styles import lookpath as LP
        d = LP.look_dir(look_id) or os.path.join(LP.PUBLIC, look_id)
        with open(os.path.join(d, "look.json"), encoding="utf-8") as f:
            return json.load(f).get("voice") or {}
    except Exception:          # noqa: BLE001 – unknown look: no default
        return {}


def choose(brief, look_id=None, vt_id=None, script_style=None, ddir=None):
    """→ {"id", "row", "source", "why", "delivery", "script_style", "cues"} or None when data/genres.csv is missing."""
    rs = rows(ddir)
    if not rs:
        return None
    byid = {r["id"]: r for r in rs}
    lv = look_voice(look_id)
    lg = lv.get("genre") if lv.get("genre") in byid else None
    hits = cue_hits(brief or "", ddir)
    gid, source, why, cues = None, None, "", []
    if hits:
        order = [r["id"] for r in rs]
        score = lambda g: sum(len(p.split()) + 1 for p in hits[g])   # noqa: E731
        best = max(hits, key=lambda g: (score(g), g == lg, -order.index(g)))
        gid, source, cues = best, "brief", hits[best]
        why = "đề bài nhắc: " + ", ".join(f"«{c}»" for c in cues)
    elif lg:
        gid, source = lg, "look"
        why = f"thể loại mặc định của phong cách «{look_id}» (look.json › voice.genre)"
    else:
        for r in rs:
            if vt_id and vt_id in K.split_list(r.get("video_types", "")):
                gid, source = r["id"], "video-type"
                why = f"loại video «{vt_id}» (data/genres.csv › video_types)"
                break
    if not gid and script_style:
        for r in rs:
            if r.get("script_style") == script_style and r["id"] != "ke-chuyen":
                gid, source, why = r["id"], "script-style", f"cùng kiểu kịch bản «{script_style}»"
                break
    if not gid:
        gid, source, why = (FALLBACK if FALLBACK in byid else rs[0]["id"]), "default", "mặc định (không kể chuyện)"
    row = byid[gid]
    delivery = row.get("delivery") or ""
    if lg == gid and lv.get("delivery"):
        delivery = lv["delivery"]          # the look's own delivery for its own genre is the more specific one
    return {"id": gid, "row": row, "source": source, "why": why, "delivery": delivery,
            "script_style": row.get("script_style") or "", "cues": cues, "look_genre": lg}


def style_for(g, current=None, voice=None):
    """Script style to use for genre `g`: keep `current` when it is the genre's own, listed in `also_styles` (e.g. the
    real-estate advisor voice for an intro) or a text-only style (no narration – the brief asked for it); otherwise the
    genre's `script_style`. Talk-to-one-friend / storytelling never survive for an ad, intro, review or news."""
    row = g.get("row") or g
    own = row.get("script_style") or ""
    if current and (current == own or current in K.split_list(row.get("also_styles", "")) or voice == "text-only"):
        return current
    return own or current


# ---------------------------------------------------------------- script check by genre
NUM_VI = {"hai", "ba", "bon", "sau", "bay", "tam", "chin", "muoi", "tram", "nghin", "ngan", "trieu", "ty", "mung", "ruoi"}
NUM_AMBIG = {"mot", "nam"}          # «một» / «năm» count only before a unit («năm ngày», «một tỷ»), not «năm nay», «một căn»
UNITS_VI = {"ngay", "gio", "phut", "giay", "thang", "tuan", "trieu", "ty", "nghin", "tram", "muoi", "met", "phong", "tang",
            "nam", "lan", "buoc", "km"}
VERDICT = ["dang", "nen", "chon", "hop voi", "phu hop", "ket luan", "thang", "hon", "neu ban", "danh cho"]
SOURCE = ["theo", "thong bao", "quyet dinh", "cong van", "nghi dinh", "bo luat", "luat", "van ban", "nguon"]
DEADLINE = ["den", "het", "chi", "truoc", "ngay", "cuoi tuan", "hom nay", "toi nay", "chu nhat", "thu"]


def _numeric(s):
    ft = _ft(s)
    if re.search(r"\d", s) or any(f" {w} " in ft for w in NUM_VI):
        return True
    t = ft.split()
    return any(w in NUM_AMBIG and n in UNITS_VI for w, n in zip(t, t[1:]))


def _proper(s):
    w = re.findall(r"[\w’']+", s)
    return any(x[:1].isupper() and not x.isupper() for x in w[1:]) or any(len(x) >= 2 and x.isupper() for x in w)


def check(sents, genre, lang="vi"):
    """→ (errors, warnings, infos, passed_hook). `genre` = row or id. Heuristics only warn; banned phrases are errors."""
    g = genre if isinstance(genre, dict) else get(genre)
    errs, warns, infos = [], [], []
    if not g or not sents:
        return errs, warns, infos, False
    name = f"«{g.get('name_vi') or g['id']}»"
    for i, s in enumerate(sents):
        fs = _ft(s)
        for p in K.split_list(g.get("banned_match", "")):
            if has(fs, p):
                errs.append(f"SCR-09: thể loại {name} cấm «{p}» (câu {i + 1}) – {g.get('banned', '')[:110]}")
    if lang != "vi":
        return errs, warns, infos, False
    first2 = " ".join(sents[:2])
    f2 = _ft(first2)
    kind = (g.get("hook_check") or "none").strip()
    cues = K.split_list(g.get("hook_cues", ""))
    cue_in = lambda txt: any(has(_ft(txt), c) for c in cues)   # noqa: E731
    ok = True
    hook_rule = g.get("hook_rule", "")
    if kind == "service":
        ok = cue_in(first2) or any(len(x) >= 2 and x.isupper() for x in re.findall(r"\w+", first2))
        if not ok:
            warns.append(f"SCR-09: {name} – hai câu đầu chưa gọi tên dịch vụ; {hook_rule}")
    elif kind == "subject":
        ok = _numeric(first2) or _proper(first2) or cue_in(first2)
        if not ok:
            warns.append(f"SCR-09: {name} – hai câu đầu chưa nói sản phẩm/căn là gì kèm con số hoặc điểm mạnh; {hook_rule}")
    elif kind == "verdict":
        ok = "?" in sents[0] or cue_in(sents[0])
        if not ok:
            warns.append(f"SCR-09: {name} – câu mở chưa đặt câu hỏi kết luận / phép so; {hook_rule}")
        body = sents[1:-1] if len(sents) > 2 else []
        if body and not any(any(has(_ft(s), v) for v in VERDICT) for s in body):
            warns.append(f"SCR-09: {name} – chưa có câu kết luận (hợp với ai / nên chọn) trước lời kêu gọi")
    elif kind == "fact":
        ok = _numeric(first2)
        if not ok:
            warns.append(f"SCR-09: {name} – hai câu đầu chưa có ngày/con số; {hook_rule}")
        if not any(any(has(_ft(s), c) for c in SOURCE + cues) for s in sents):
            warns.append(f"SCR-09: {name} – chưa nêu nguồn (văn bản, cơ quan, «theo …»)")
    elif kind == "offer":
        ok = _numeric(first2) or "%" in first2 or cue_in(first2)
        if not ok:
            warns.append(f"SCR-09: {name} – hai câu đầu chưa nói ưu đãi/sự kiện có con số; {hook_rule}")
        if not any(any(has(_ft(s), c) for c in DEADLINE) for s in sents[1:]):
            warns.append(f"SCR-09: {name} – chưa có hạn chót / thời gian áp dụng")
    elif kind == "steps":
        ok = _numeric(first2) or cue_in(first2)
        if not any(cue_in(s) for s in sents):
            warns.append(f"SCR-09: {name} – chưa có các bước theo thứ tự («bước một», «sau đó», «cuối cùng»)")
        if not ok:
            warns.append(f"SCR-09: {name} – hai câu đầu chưa nói kết quả hoặc số bước; {hook_rule}")
    elif kind == "proof":
        ok = _numeric(first2)
        if not ok:
            warns.append(f"SCR-09: {name} – hai câu đầu chưa có con số năng lực; {hook_rule}")
    elif kind == "problem":
        ok = "?" in sents[0] or cue_in(sents[0])
        if not ok:
            warns.append(f"SCR-09: {name} – câu mở chưa nêu vấn đề người xem nhận ra; {hook_rule}")
    elif kind == "wish":
        ok = any(cue_in(s) for s in sents)
        if not ok:
            warns.append(f"SCR-09: {name} – chưa có lời chúc / cảm ơn")
    else:
        ok = False
    infos.append(f"SCR-09: thể loại {name} – cách đọc «{g.get('delivery')}», kiểu kịch bản «{g.get('script_style')}»")
    return errs, warns, infos, ok
