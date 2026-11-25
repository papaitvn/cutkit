"""buildplan – «Kế hoạch dựng» (STO-11): trước khi quay bản đầy đủ, người dùng XEM mở đầu, hiệu ứng từng đoạn và khung kết
sẽ dựng, đổi được từng cái, rồi CHỐT. Áp dụng cả chế độ thủ công lẫn tự động. Chốt xong → lưu làm mặc định của dự án
(mở đầu, bộ hiệu ứng, khung kết, phong cách, nhạc, giọng, phụ đề) để video sau trong dự án dùng lại.

Tệp: work/<slug>/buildplan.json
  {"status": "draft"|"confirmed", "pins": {"opening": key, "effects": {"<giây>": key}, "endcard": key},
   "confirmedAt": "…", "by": "…"}
Mặc định dự án: projects/<p>/project.json → "buildDefaults": {"opening", "effects": [key…], "endcard", "from", "at"}
                                            "defaults" (kế thừa sẵn có): mode, music, voice, voiceSpeed, captions

  buildplan.py show <work> [--json]
  buildplan.py options <work> <opening|effect|endcard> [--at <giây>] [--json]
  buildplan.py set <work> <opening|effect|endcard> <key> [--at <giây>]
  buildplan.py confirm <work> [--by "…"]

Phim theo phong cách (look-hf): mỗi dòng là một cảnh của film.json, «Đổi» thay kiểu cảnh (scripts/filmplan.py). Phim Remotion
(doc-concrete-short / brand-film-wide): mỗi dòng là một overlay của plan.json; chỉ khung kết đổi được kiểu (kêu gọi / thương hiệu).
"""
import argparse
import copy
import datetime
import json
import os
import sys

try:                                   # phim theo phong cách
    from cutkit.styles import filmplan as FP  # noqa: E402
except ImportError:
    FP = None
from cutkit.core import dvcommon as C  # noqa: E402

FILE = "buildplan.json"
OPENING = 5.0
SKIP = {"hf-grain", "grain", "ck-tag", "frame", "watermark", "hf-captions", "captions", "freeze", "dim", "level"}
_NAMES = {}


def jload(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return copy.deepcopy(d)


def jsave(p, x):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(x, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def state(work):
    return jload(os.path.join(work, FILE), {"status": "draft", "pins": {}}) or {"status": "draft", "pins": {}}


def save_state(work, st):
    jsave(os.path.join(work, FILE), st)


def names():
    if not _NAMES:
        for c in jload(os.path.join(C.ROOT, "catalog", "components.json"), {}).get("components", []):
            desc = str(c.get("use") or c.get("say") or "").split(" – ")[0]
            nm = str(c.get("nameVi") or c.get("name") or c["key"])
            _NAMES[c["key"]] = {"name": nm, "desc": desc[:140]}
    return _NAMES


OWN_NAMES = {"endcard-cta": "Khung kết kêu gọi", "endcard-brand": "Khung kết thương hiệu", "title": "Tiêu đề phần", "word": "Chữ lớn",
             "type-block": "Chữ khối", "type-cinema": "Chữ điện ảnh", "type-news": "Chữ tin tức", "hook-slam": "Câu mở đập",
             "title-lockup": "Tiêu đề khóa", "lower-rule": "Thẻ tên", "tags": "Nhãn danh sách", "checklist": "Danh sách đánh dấu",
             "hook": "Câu mở đầu", "stat": "Số liệu", "lower": "Thẻ tên", "endcard": "Khung kết", "callout": "Chú thích"}


def label(key):
    if not key:
        return ""
    n = names().get(key)
    return OWN_NAMES.get(key) or (n["name"] if n else key)


def key_of(o):
    k = o.get("_effect") or ""
    return k if k and " " not in k else ((o.get("props") or {}).get("id") if o.get("type") == "ext" else o.get("type"))


def plan_path(work):
    return os.path.join(work, "plan.json")


def load_plan(work):
    return jload(plan_path(work), None)


def _texts(v):
    if isinstance(v, str):
        return [v] if v.strip() and "‹" not in v else []
    if isinstance(v, dict):
        return [x for k, y in v.items() if k not in ("id", "look", "num", "cta") for x in _texts(y)]
    if isinstance(v, list):
        return [x for y in v for x in _texts(y)]
    return []


def texts(o):
    return [t for t in _texts(o.get("props") or {}) if len(t) > 1][:3]


def rows(plan):
    """→ (opening overlay index | None, [effect rows], endcard index | None)."""
    ovs = plan.get("overlays") or []
    gr = [(i, o) for i, o in enumerate(ovs) if o.get("type") not in SKIP]
    end = next((i for i, o in gr if o.get("type") == "endcard"), None)
    body = sorted([(i, o) for i, o in gr if o.get("type") != "endcard"], key=lambda x: float(x[1].get("start", 0)))
    op = next((i for i, o in body if float(o.get("start", 0)) < OPENING), None)
    return op, [i for i, _ in body if i != op], end


def summary(work):
    plan = load_plan(work)
    st = state(work)
    out = {"status": st.get("status", "draft"), "confirmedAt": st.get("confirmedAt"), "by": st.get("by"), "ready": bool(plan)}
    if not plan:
        out["why"] = "Chưa có kế hoạch dựng – cần tư liệu, đề bài và kịch bản trước."
        return out
    if FP and FP.is_film(plan):                   # phim theo phong cách (look-hf): mỗi dòng là một cảnh của film.json
        out = FP.summary(work, plan, out)
        out["project"] = project_info(work)
        return out
    op, eff, end = rows(plan)
    ovs = plan["overlays"]
    flashes = sum(1 for s in plan.get("shots") or [] if s.get("_opening"))

    def row(i):
        o = ovs[i]
        k = key_of(o)
        return {"i": i, "at": round(float(o.get("start", 0)), 1), "dur": round(float(o.get("dur", 0)), 1), "key": k, "name": label(k),
                "lib": False, "texts": texts(o)}
    out["opening"] = dict(row(op) if op is not None else {}, flashes=flashes,
                          note=(f"{flashes} cú cắt nhanh mở màn, rồi " if flashes else "") + "thẻ mở đầu")
    out["effects"] = [row(i) for i in eff]
    out["ending"] = row(end) if end is not None else None
    if out["ending"] is not None:
        p = ovs[end].get("props") or {}
        out["ending"]["look"] = p.get("look")
        out["ending"]["cta"] = p.get("cta")
    tr = [s.get("transitionIn") for s in plan.get("shots") or [] if s.get("transitionIn") not in (None, "cut")]
    mv = [s.get("move") for s in plan.get("shots") or [] if s.get("move") not in (None, "still", "in", "out")]
    out["motion"] = {"transitions": len(tr), "moves": len(mv), "kinds": sorted(set(tr))[:8]}
    ch = jload(os.path.join(work, "choices.json"), {}) or {}
    out["look"] = {"mode": plan.get("style"), "template": plan.get("template"), "music": ((plan.get("audio") or {}).get("music") or {}).get("src"),
                   "voice": ch.get("voice"), "captions": (plan.get("look") or {}).get("captionStyle") or (plan.get("look") or {}).get("captions")}
    out["project"] = project_info(work)
    return out


# ---------------------------------------------------------------- lựa chọn thay thế
ENDCARDS = ("endcard-cta", "endcard-brand")


def options(work, kind, at=None, limit=24):
    plan = load_plan(work)
    if not plan:
        return []
    if FP and FP.is_film(plan):
        return FP.options(work, plan, kind, at, limit)
    if kind == "endcard":                            # phim Remotion: khung kết đổi giữa kêu gọi / thương hiệu
        return [{"key": k, "name": label(k)} for k in ENDCARDS]
    return []


def swap(plan, i, key):
    """Phim Remotion: chỉ khung kết đổi được kiểu (giữ giờ và lời kêu gọi)."""
    o = plan["overlays"][i]
    if o.get("type") != "endcard" or key not in ENDCARDS:
        return False
    p = dict(o.get("props") or {})
    p["look"] = "cta" if key == "endcard-cta" else "brand"
    plan["overlays"][i] = dict(o, props=p, _effect=key)
    return True


def set_pin(work, kind, key, at=None):
    plan = load_plan(work)
    if not plan:
        return False, "chưa có plan.json"
    if FP and FP.is_film(plan):
        ok, why, at_key = FP.swap(work, plan, kind, key, at)
        if not ok:
            return False, why
        _record_pin(work, kind, key, at_key)
        return True, why
    op, eff, end = rows(plan)
    if kind == "opening":
        i = op
    elif kind == "endcard":
        i = end
    else:
        if at is None:
            return False, "thiếu --at"
        i = min(eff, key=lambda j: abs(float(plan["overlays"][j]["start"]) - float(at))) if eff else None
    if i is None:
        return False, "không có mục này trong kế hoạch"
    if not swap(plan, i, key):
        return False, (f"không đặt được mẫu «{key}»" if kind == "endcard" else
                       "phim này chỉ đổi được khung kết – mở đầu và hiệu ứng đổi bằng cách sửa plan.json")
    jsave(plan_path(work), plan)
    return _record_pin(work, kind, key, float(plan["overlays"][i]["start"]))


def _record_pin(work, kind, key, at):
    st = state(work)
    pins = st.setdefault("pins", {})
    if kind == "effect":
        pins.setdefault("effects", {})[f"{at:.1f}"] = key
    else:
        pins[kind] = key
    st["status"] = "draft"                             # đổi sau khi chốt → phải chốt lại
    st.pop("confirmedAt", None)
    save_state(work, st)
    return True, f"đã đổi {label(key)}"


# ---------------------------------------------------------------- dự án
def project_info(work):
    try:
        from cutkit.core import project as PJ  # noqa: E402
        slug = PJ.detect_project(work)
        if not slug or not os.path.exists(PJ.project_file(slug)):
            return None
        d = C.load_json(PJ.project_file(slug))
        return {"slug": slug, "name": d.get("name") or slug, "buildDefaults": d.get("buildDefaults"), "defaults": d.get("defaults") or {},
                "pack": d.get("pack")}
    except Exception:                                  # noqa: BLE001
        return None


def project_pins(work):
    pi = project_info(work)
    bd = (pi or {}).get("buildDefaults") or {}
    return {k: bd[k] for k in ("opening", "endcard") if bd.get(k)}, list(bd.get("effects") or [])


def save_project_defaults(work, plan):
    from cutkit.core import project as PJ  # noqa: E402
    slug = PJ.detect_project(work)
    if not slug or not os.path.exists(PJ.project_file(slug)):
        return None
    d = C.load_json(PJ.project_file(slug))
    op, eff, end = rows(plan)
    ovs = plan["overlays"]
    d["buildDefaults"] = {"opening": key_of(ovs[op]) if op is not None else None, "effects": [],
                          "endcard": key_of(ovs[end]) if end is not None else None,
                          "from": os.path.basename(os.path.normpath(work)), "at": now()}
    return _project_look_defaults(work, plan, d, slug)


def _project_look_defaults(work, plan, d, slug):
    from cutkit.core import project as PJ  # noqa: E402
    ch = jload(os.path.join(work, "choices.json"), {}) or {}
    df = d.setdefault("defaults", {})
    music = ((plan.get("audio") or {}).get("music") or {}).get("src") or ""
    for k, v in (("mode", plan.get("style")), ("template", plan.get("template")), ("voice", ch.get("voice")),
                 ("music", "gentle" if "gentle" in music else ("cinematic" if "cinematic" in music else None)),
                 ("captions", (plan.get("look") or {}).get("captionStyle"))):
        if v:
            df[k] = v
    C.save_json(PJ.project_file(slug), d)
    return slug


def confirm(work, by="người dùng"):
    plan = load_plan(work)
    if not plan:
        return False, "chưa có kế hoạch dựng"
    st = state(work)
    st.update(status="confirmed", confirmedAt=now(), by=by)
    save_state(work, st)
    C.taste_event("confirm", work, by=by, pins=st.get("pins") or None)
    slug = save_project_defaults(work, plan)
    return True, ("đã chốt kế hoạch dựng" + (f" và lưu làm mặc định của dự án «{slug}»" if slug else ""))


def gate(work):
    """→ (ok, lý do) cho render.py (STO-11)."""
    st = state(work)
    if st.get("status") == "confirmed":
        return True, f"kế hoạch dựng đã chốt ({st.get('by', '')}, {st.get('confirmedAt', '')})"
    return False, ("người dùng chưa chốt «Kế hoạch dựng» (mở đầu, hiệu ứng, khung kết) – mở Studio › Kế hoạch dựng, "
                   "hoặc buildplan.py show / set / confirm khi chính người dùng chốt")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("show"); p.add_argument("work"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("options"); p.add_argument("work"); p.add_argument("kind", choices=["opening", "effect", "endcard"])
    p.add_argument("--at", type=float); p.add_argument("--json", action="store_true")
    p = sub.add_parser("set"); p.add_argument("work"); p.add_argument("kind", choices=["opening", "effect", "endcard"])
    p.add_argument("key"); p.add_argument("--at", type=float)
    p = sub.add_parser("confirm"); p.add_argument("work"); p.add_argument("--by", default="người dùng")
    a = ap.parse_args()
    work = C.work_dir(a.work) if hasattr(C, "work_dir") else a.work
    if a.cmd == "show":
        s = summary(work)
        if a.json:
            print(json.dumps(s, ensure_ascii=False, indent=1))
            return
        print(f"Kế hoạch dựng – {s['status']}")
        if not s["ready"]:
            print(" ", s["why"])
            return
        o = s["opening"]
        print(f"  Mở đầu: {o.get('note', '')} – {o.get('name', '—')} {o.get('texts', [])}")
        for r in s["effects"]:
            print(f"  {r['at']:5.1f}s  {r['name']}  {r['texts']}")
        if s["ending"]:
            print(f"  Kết: {s['ending']['name']} ({s['ending'].get('cta') or ''})")
    elif a.cmd == "options":
        xs = options(work, a.kind, a.at)
        print(json.dumps(xs, ensure_ascii=False, indent=1) if a.json else "\n".join(f"{x['key']}  {x['name']}" for x in xs))
    elif a.cmd == "set":
        ok, msg = set_pin(work, a.kind, a.key, a.at)
        print(("✓ " if ok else "✗ ") + msg)
        sys.exit(0 if ok else 1)
    elif a.cmd == "confirm":
        ok, msg = confirm(work, a.by)
        print(("✓ " if ok else "✗ ") + msg)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
