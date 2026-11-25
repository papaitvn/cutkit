"""choices_apply – áp lựa chọn hiệu ứng của người dùng (choices.json → effects) vào plan (STO-06).

Một phép biến đổi DÙNG CHUNG cho hai việc:
  • render.py – trước khi dựng bản đầy đủ: plan.json + choices.json → plan.applied.json (plan.json giữ nguyên);
  • preview.py options --render – clip xem trước của từng lựa chọn = đoạn ngắn của chính plan này đi qua đúng phép biến đổi
    đó, nên clip người dùng xem là đúng thứ bản dựng sẽ ra.

`relevant(plan, gid)` cho biết nhóm có đổi được gì trong plan này không – nhóm không đổi gì thì không hiện cho người dùng chọn
(mỗi video một bộ lựa chọn riêng). Nhóm xử lý ở bước khác (subjectPop / photoLayout / photoLight → cut.py, lúc làm cảnh ảnh)
không có ở đây. Phim theo phong cách (look-hf) và phim Remotion: chỉ nhóm «nhạc» đổi được; các nhóm khác biến đổi lớp phủ
HyperFrames (ck-*, stat, route-line, pin…) của một plan không gắn mẫu dựng.

  PY scripts/choices_apply.py work/<slug>/plan.json            # in những gì sẽ đổi theo choices.json (không ghi file)
"""
import copy, json, os, re, sys

from cutkit.core import dvcommon as C   # noqa: E402

OPENING = 5.0           # cách mở đầu do nhóm «hook» quyết định – các nhóm khác không đụng vào 5 giây đầu
PUNCHY_T = {"whip", "flash", "punch", "block", "hf-whip-pan", "hf-zoom", "hf-chroma", "ck-anamorphic-flare"}
RICH_T = ["hf-zoom", "hf-whip-pan", "punch"]          # chuyển cảnh mạnh thêm vào khi chọn «dày» (luân phiên)
LOC_TYPES = ("route-line", "pin")
CAPTION_FONTS = {"band": {"size": 56, "weight": 800, "case": "none"}, "bold": {"size": 66, "weight": 900, "case": "upper"}}
MUSIC_FILES = {"gentle": "music/gentle.mp3", "cinematic": "music/cinematic.mp3"}


# ---------------------------------------------------------------- helpers
def _body(o):
    """Phần thân video (sau cách mở đầu)."""
    return float(o.get("start") or 0) >= OPENING - 0.01


def _fmt_num(v, decimals=0, group=True, locale="vi-VN"):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return str(v)
    s = f"{x:,.{int(decimals or 0)}f}" if group else f"{x:.{int(decimals or 0)}f}"
    if str(locale).startswith("vi"):
        s = s.replace(",", "§").replace(".", ",").replace("§", ".")
    return s


def _loc_label(o):
    p = o.get("props") or {}
    if o["type"] == "route-line":
        return p.get("hiLabel") or p.get("to") or p.get("title") or "", p.get("title") or p.get("eyebrow") or ""
    return p.get("text") or p.get("label") or "", p.get("sub") or ""


def _stats(plan):
    return [o for o in plan.get("overlays") or [] if o.get("type") == "stat"]


def _locs(plan):
    return [o for o in plan.get("overlays") or [] if o.get("type") in LOC_TYPES and _body(o)]


# ---------------------------------------------------------------- relevance: nhóm này có đổi được gì trong plan này không
ANY_TEMPLATE = {"music"}                 # các nhóm khác sinh lớp phủ / chuyển cảnh HyperFrames riêng


def template_ok(plan, gid):
    return gid in ANY_TEMPLATE or not plan.get("template")


def relevant(plan, gid):
    if not template_ok(plan, gid):
        return False
    shots = plan.get("shots") or []
    if gid == "captions":
        return bool(plan.get("captionGroups"))
    if gid == "statStyle":
        return bool(_stats(plan))
    if gid == "locationStyle":
        return bool(_locs(plan))
    if gid == "music":
        return bool((plan.get("audio") or {}).get("voice") or (plan.get("audio") or {}).get("music"))
    if gid == "energy":
        return len([s for s in shots if _body(s)]) >= 3
    if gid == "textCards":
        return bool(_cards(plan))
    if gid == "speakerPunch":
        return any(s.get("keepAudio") and s.get("move") == "punch" for s in shots) or any(s.get("speech") for s in shots)
    return True


# ---------------------------------------------------------------- appliers: (plan, value, work) → [ghi chú]
def a_captions(plan, v, work):
    look = plan.setdefault("look", {})
    if v == "off":
        n = len(plan.get("captionGroups") or [])
        plan["captionGroups"] = []
        look["captions"] = "off"
        return [f"phụ đề: tắt ({n} cụm)"]
    if v in CAPTION_FONTS:
        look["captionFont"] = dict(CAPTION_FONTS[v])
        look.pop("captions", None)
        return [f"phụ đề: kiểu «{v}» (cỡ {CAPTION_FONTS[v]['size']}, {'in hoa' if CAPTION_FONTS[v]['case'] == 'upper' else 'chữ thường'})"]
    return []


def _stat_big(o, locale):
    p = o.get("props") or {}
    num = _fmt_num(p.get("value", 0), p.get("decimals", 0), p.get("group", True), locale)
    text = f"{p.get('prefix', '')}{num}" + (f" *{p['unit']}*" if p.get("unit") else "")
    return {"type": "ck-type", "start": o["start"], "dur": o["dur"], "_effect": "stat-big",
            "props": {"eyebrow": "", "text": text, "sub": p.get("label", ""), "size": 260, "y": p.get("y", 700) if isinstance(p.get("y"), (int, float)) else 700,
                      "upper": False, "panel": 0.8, "scrim": 0.0, "hideCaptions": True}}


def a_location(plan, v, work):
    locs = _locs(plan)
    if not locs:
        return []
    out, n = [], 0
    for o in plan["overlays"]:
        if o not in locs:
            out.append(o)
            continue
        label, sub = _loc_label(o)
        if v == "route" and o["type"] == "route-line" or v == "pin" and o["type"] == "pin":
            out.append(o)
            continue
        n += 1
        if v == "route":
            out.append({"type": "route-line", "start": o["start"], "dur": max(2.6, float(o["dur"])), "_effect": "route-line",
                        "props": {"title": sub or label, "from": "", "to": label, "stations": 8, "hi": 7, "hiLabel": label, "panel": 0.78}})
        elif v == "pin":
            out.append({"type": "pin", "start": o["start"], "dur": max(2.8, float(o["dur"])), "_effect": "pin",
                        "props": {"target": [540, 860], "text": label, "sub": sub, "at": round(float(o["start"]) + 0.2, 2)}})
        elif v == "tag":
            st, d = float(o["start"]), max(2.4, float(o["dur"]))
            # nhãn góc đang hiện cùng lúc (nhãn chương) → đặt ngay dưới nó, không chồng lên
            busy = [float((x.get("props") or {}).get("y") or 210) for x in plan["overlays"] if x.get("type") == "ck-tag"
                    and float(x["start"]) < st + d and float(x["start"]) + float(x["dur"]) > st]
            y = (max(busy) + 130) if busy else 210
            out.append({"type": "ck-tag", "start": st, "dur": d, "_effect": "ck-tag",
                        "props": {"look": "corner", "text": label, "sub": sub, "pos": "tl", "y": y, "solid": True}})
    plan["overlays"] = out
    return [f"địa điểm: {n} chỗ đổi sang kiểu «{v}»"] if n else []


def a_music(plan, v, work):
    au = plan.setdefault("audio", {})
    if v == "off":
        if au.pop("music", None) is not None:
            return ["nhạc nền: tắt"]
        return []
    rel = MUSIC_FILES.get(v)
    m = au.get("music") or {}
    if v == "cinematic" and m.get("src") and (m.get("mood") in (None, "cinematic")):
        return []                                     # nhạc điện ảnh đang có của video = lựa chọn này
    if not rel:
        return []
    need = float(plan.get("duration") or 30) + 2
    path = C.resolve(work, rel)
    if not (os.path.exists(path) and (C.media_duration(path) or 0) >= need - 2.5):
        from cutkit.pipeline import music as MU   # noqa: E402   người dùng đã chọn kiểu nhạc này → tạo bản đủ dài (ElevenLabs Music)
        MU.ensure(work, v, need, path)
    au["music"] = {"src": rel, "offset": 0.0, "volume": float(m.get("volume", 0.4)), "duckUnderVoice": True,
                   "fadeOut": float(m.get("fadeOut", 1.2)), "mood": v}
    return [f"nhạc nền: «{v}» ({rel})"]


def a_energy(plan, v, work):
    shots = plan.get("shots") or []
    notes = []
    if v == "calm":
        n = 0
        for s in shots:
            if not _body(s):
                continue
            if s.get("transitionIn") in PUNCHY_T:
                s["transitionIn"] = "blur"
                n += 1
            if s.get("move") == "punch":
                s["move"] = "in"
                n += 1
            if s.pop("shake", None):
                n += 1
        for x in (plan.get("audio") or {}).get("sfx") or []:
            if float(x.get("start", 0)) >= OPENING:
                x["volume"] = round(float(x.get("volume", 0.5)) * 0.6, 3)
        for o in plan.get("overlays") or []:
            if o.get("type") == "ck-type" and _body(o):
                p = o.setdefault("props", {})
                p["pace"] = round(max(float(p.get("pace") or 0.6), 0.6) * 1.3, 2)
        notes.append(f"mức hiệu ứng: chậm rãi ({n} chỗ mạnh đổi sang nhẹ)")
    elif v == "rich":
        n, k = 0, 0
        body = [s for s in shots if _body(s)]
        for i, s in enumerate(body):
            if (s.get("transitionIn") or "cut") == "cut" and i % 2 == 1:
                s["transitionIn"] = RICH_T[k % len(RICH_T)]
                k += 1
                n += 1
            elif i % 4 == 2 and s.get("move") in ("in", "out", "still", None) and not s.get("keepAudio"):
                s["move"] = "punch"
                n += 1
        notes.append(f"mức hiệu ứng: dày ({n} chỗ thêm chuyển cảnh mạnh / phóng nhanh)")
    return notes


def _cards(plan):
    return [o for o in plan.get("overlays") or [] if o.get("type") == "ck-type" and _body(o) and o.get("_effect") != "stat-big"]


def card_look(plan):
    """Kiểu thẻ chữ nhấn đang dùng nhiều nhất trong plan (mặc định theo phong cách dựng)."""
    looks = [(o.get("props") or {}).get("look") or {"nang-luong": "block", "sang-trong": "cinema"}.get(plan.get("style"), "news")
             for o in _cards(plan)]
    return max(set(looks), key=looks.count) if looks else None


def a_cards(plan, v, work):
    if v not in ("cinema", "block", "news"):
        return []
    n = 0
    for o in _cards(plan):
        pr = o.setdefault("props", {})
        if pr.get("look") != v:
            pr["look"] = v
            n += 1
    return [f"chữ nhấn: {n} thẻ đổi sang kiểu «{v}»"] if n else []


def a_speaker(plan, v, work):
    if v != "off":
        return []
    n = 0
    for s in plan.get("shots") or []:
        if s.get("keepAudio") and s.get("move") == "punch":
            s["move"] = "in"
            n += 1
    return [f"người nói: bỏ {n} lần phóng vào"] if n else []


APPLIERS = {"textCards": a_cards, "captions": a_captions, "locationStyle": a_location, "music": a_music, "energy": a_energy,
            "speakerPunch": a_speaker}


def _apply_stat(plan, v, work):
    st = _stats(plan)
    if not st:
        return []
    if v == "none":
        plan["overlays"] = [o for o in plan["overlays"] if o.get("type") != "stat"]
        return [f"con số: bỏ {len(st)} thẻ số"]
    if v == "count":
        for o in st:
            pr = dict(o.get("props") or {}, look="count")
            pr.setdefault("panel", (plan.get("look") or {}).get("statPanel") or "dark")   # VIS-07: số đếm đặt trên khối màu, không trên cảnh sáng
            o["props"] = pr
        return [f"con số: {len(st)} thẻ số chạy đếm lên"]
    if v == "big":
        loc = plan.get("locale", "vi-VN")
        plan["overlays"] = [_stat_big(o, loc) if o.get("type") == "stat" else o for o in plan["overlays"]]
        return [f"con số: {len(st)} thẻ số hiện ngay, chữ thật to"]
    return []


APPLIERS["statStyle"] = _apply_stat
ORDER = ("energy", "statStyle", "locationStyle", "textCards", "captions", "music", "speakerPunch")


def apply(plan, effects, work):
    """→ (plan mới, [ghi chú]). Không đụng plan gốc."""
    p = copy.deepcopy(plan)
    notes = []
    for gid in ORDER:
        v = (effects or {}).get(gid)
        if v and APPLIERS.get(gid) and template_ok(p, gid):
            notes += APPLIERS[gid](p, v, work)
    if notes:
        p.setdefault("_applied", {})["choices"] = {g: effects[g] for g in ORDER if (effects or {}).get(g)}
        p["_applied"]["notes"] = notes
    return p, notes


def effects_of(work):
    fp = os.path.join(work, "choices.json")
    if not os.path.exists(fp):
        return {}
    with open(fp, encoding="utf-8") as f:
        return (json.load(f).get("effects") or {})


def applied_plan_path(plan_path, plan, work):
    """render.py: có lựa chọn làm đổi plan → ghi plan.applied.json cạnh plan, trả về (đường dẫn, ghi chú); không thì (plan_path, [])."""
    if plan.get("_preview") or plan.get("_applied"):
        return plan_path, []
    new, notes = apply(plan, effects_of(work), work)
    if not notes:
        return plan_path, []
    new["_applied"]["from"] = os.path.basename(plan_path)
    out = os.path.join(os.path.dirname(plan_path), "plan.applied.json")
    C.save_json(out, new)
    return out, notes


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    pp = C.plan_file(sys.argv[1])
    plan, work = C.plan_paths(pp)
    eff = effects_of(work)
    try:
        _, notes = apply(plan, eff, work)
    except SystemExit as e:
        print("✗", e)
        sys.exit(1)
    print(f"lựa chọn: {json.dumps(eff, ensure_ascii=False)}")
    for n in notes or ["(không đổi gì)"]:
        print("  ·", n)


if __name__ == "__main__":
    main()
