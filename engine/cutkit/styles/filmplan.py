"""filmplan – đọc / đổi bảng phim film.json của mẫu look-hf cho «Kế hoạch dựng» (STO-11), Studio và các cổng duyệt.

Phim theo phong cách không có thẻ đặt lên cảnh: mỗi dòng của kế hoạch dựng là một CẢNH (mở đầu = cảnh đầu, khung kết = cảnh cuối
có vai cta, còn lại là các cảnh giữa). Đổi một dòng = đổi sang cảnh khác CÙNG VAI CÂU của cùng phong cách, giữ chữ và ảnh.
"""
import os
import re
import sys

from cutkit.core import dvcommon as C  # noqa: E402

from cutkit.styles import lookpath as LP  # noqa: E402
MAIN_KEYS = ("lines", "title", "text", "items", "label", "name")
NOT_TEXT = re.compile(r"^(at\d*|at[a-z]|t[a-z]|x[a-z]|gap|n|pick|y|x|pos|side|mode|bg|mood|full|cross\d*|icons?\d*|i[a-z]|f[a-z]|fill|sign|logo)$")


def is_film(plan):
    return bool(plan) and plan.get("template") == "look-hf"


def film_path(plan, work):
    fp = plan.get("film") or "film.json"
    return fp if os.path.isabs(fp) else os.path.join(work, fp)


def load(plan, work):
    """→ (film | None, look | None, {cảnh: meta})."""
    p = film_path(plan, work)
    if not os.path.exists(p):
        return None, None, {}
    film = C.load_json(p)
    look = LP.load(film.get("look"), film.get("variant")) if film.get("look") else None
    return film, look, LP.scene_meta(look)


def save(plan, work, film):
    C.save_json(film_path(plan, work), film)


def texts(sc):
    out = []
    for k, v in (sc.get("vars") or {}).items():
        if isinstance(v, str) and v.strip() and not NOT_TEXT.match(k) and not re.fullmatch(r"[\d.;,\s]+", v):
            out += [x.replace("*", "").strip() for x in re.split(r"[|]", v) if x.strip()]
    return out


def poster(look_id, scene, look=None):
    """Ảnh mẫu của một cảnh – của biến thể khi có (look đã gộp), không có thì của bản gốc."""
    for d in ([LP.posters_dir(look)] if look and look.get("_vdir") else []) + [os.path.join(LP.look_dir(look_id) or "", "posters")]:
        p = os.path.join(d, f"{scene}.jpg")
        if d and os.path.exists(p):
            return p
    return None


def preferred(look, role, ids):
    """Xếp cảnh theo ưu tiên của biến thể (variant.json › prefer.roles.<vai>, prefer.open cho vai hook) – còn lại giữ thứ tự."""
    pf = (look or {}).get("prefer") or {}
    first = list((pf.get("roles") or {}).get(role) or [])
    if role == "hook" and pf.get("open"):
        first = [pf["open"]] + [x for x in first if x != pf["open"]]
    rank = {x: i for i, x in enumerate(first)}
    return sorted(ids, key=lambda x: rank.get(x, len(rank)))


def summary(work, plan, out):
    film, look, meta = load(plan, work)
    if film is None or look is None:
        out.update(ready=False, why="Chưa có bảng phim (film.json) – trợ lý chọn phong cách rồi viết bảng phim trước.")
        return out
    scs = sorted(film.get("scenes") or [], key=lambda s: float(s.get("start", 0)))
    lid = look["id"]

    def row(i):
        sc = scs[i]
        m = meta.get(sc.get("scene"), {})
        custom = sc.get("scene") == "custom"
        return {"i": i, "at": round(float(sc.get("start", 0)), 1), "dur": round(float(sc.get("dur", 0)), 1),
                "key": sc.get("scene") if not custom else "custom:" + os.path.basename(str(sc.get("src"))),
                "name": "Cảnh riêng của phim" if custom else m.get("name_vi", sc.get("scene")), "lib": not custom,
                "role": (m.get("roles") or sc.get("roles") or [""])[0], "poster": None if custom else poster(lid, sc.get("scene"), look),
                "texts": texts(sc)[:3], "media": len(sc.get("media") or [])}
    has_end = bool(scs) and "cta" in (meta.get(scs[-1].get("scene"), {}).get("roles") or [])
    out["opening"] = dict(row(0), flashes=0, note="cảnh mở") if scs else {}
    out["effects"] = [row(i) for i in range(1, len(scs) - (1 if has_end else 0))]
    out["ending"] = row(len(scs) - 1) if has_end else None
    if out["ending"] is not None:
        out["ending"]["cta"] = (scs[-1].get("vars") or {}).get("cta") or (texts(scs[-1]) or [""])[0]
    tr = [s.get("in") or (look.get("transitions") or {}).get("default", "cut") for s in scs[1:]]
    out["motion"] = {"transitions": sum(1 for t in tr if t != "cut"), "moves": sum(len(s.get("media") or []) for s in scs),
                     "kinds": sorted(set(t for t in tr if t != "cut"))[:8]}
    ch = C.load_json(os.path.join(work, "choices.json"), {}) or {}
    out["look"] = {"mode": look.get("name_vi"), "template": "look-hf", "lookId": lid, "variant": look.get("variant"),
                   "music": ((plan.get("audio") or {}).get("music") or {}).get("src"), "voice": ch.get("voice"),
                   "captions": "off" if film.get("captions") is False else (look.get("captions") or {}).get("mode", "phrase")}
    kinds = [s.get("scene") for s in scs]
    out["variety"] = {"scenes": len(kinds), "kinds": len(set(kinds)), "custom": kinds.count("custom")}
    out["libraryShare"] = [len(kinds) - kinds.count("custom"), len(kinds)]
    out["film"] = True
    return out


def _target(scs, meta, kind, at):
    if not scs:
        return None
    if kind == "opening":
        return 0
    if kind == "endcard":
        return len(scs) - 1 if "cta" in (meta.get(scs[-1].get("scene"), {}).get("roles") or []) else None
    if at is None:
        return None
    mid = list(range(1, len(scs)))
    return min(mid, key=lambda j: abs(float(scs[j].get("start", 0)) - float(at))) if mid else None


def options(work, plan, kind, at=None, limit=24):
    """Các cảnh khác của cùng phong cách mang cùng vai câu và dùng được số ảnh hiện có của cảnh đang đổi."""
    film, look, meta = load(plan, work)
    if film is None or look is None:
        return []
    scs = sorted(film.get("scenes") or [], key=lambda s: float(s.get("start", 0)))
    i = _target(scs, meta, kind, at)
    roles = ["hook"] if kind == "opening" else (["cta"] if kind == "endcard" else [])
    have = 99
    if i is not None:
        roles = meta.get(scs[i].get("scene"), {}).get("roles") or roles
        have = len(scs[i].get("media") or [])
    out = []
    for m in look.get("scenes", []):
        common = [r for r in roles if r in (m.get("roles") or [])]
        if common and int(m.get("media") or 0) <= have and m["id"] not in [x["key"] for x in out]:
            out.append({"key": m["id"], "name": m.get("name_vi", m["id"]), "desc": m.get("use_vi", ""), "source": look["id"], "fit": "high",
                        "role": common[0], "poster": poster(look["id"], m["id"], look)})
    if look.get("prefer"):                       # biến thể: cảnh nó ưu tiên cho vai này lên trước
        order = preferred(look, roles[0] if roles else "", [x["key"] for x in out])
        out.sort(key=lambda x: order.index(x["key"]))
    return out[:limit]


def swap(work, plan, kind, key, at=None):
    """Đổi cảnh ở vị trí (kind, at) sang cảnh `key` của cùng phong cách; chữ chính và ảnh được giữ. → (ok, lý do, giây)"""
    film, look, meta = load(plan, work)
    if film is None or look is None:
        return False, "chưa có bảng phim (film.json)", None
    if key not in meta:
        return False, f"phong cách «{look['id']}» không có cảnh «{key}»", None
    scs = sorted(film.get("scenes") or [], key=lambda s: float(s.get("start", 0)))
    i = _target(scs, meta, kind, at)
    if i is None:
        return False, "không có mục này trong kế hoạch" if kind != "effect" or at is not None else "thiếu --at", None
    sc, new = scs[i], meta[key]
    if int(new.get("media") or 0) > len(sc.get("media") or []):
        return False, f"cảnh «{new.get('name_vi', key)}» cần {new.get('media')} ảnh, cảnh này mới có {len(sc.get('media') or [])}", None
    for j in (i - 1, i + 1):
        if 0 <= j < len(scs) and scs[j].get("scene") == key:
            return False, f"cảnh liền kề đã là «{new.get('name_vi', key)}» – không dùng một kiểu cảnh hai lần liền (VIS-10)", None
    old = dict(sc.get("vars") or {})
    main = next((old[k] for k in MAIN_KEYS if isinstance(old.get(k), str) and old[k].strip()), "")
    nv = {}
    for k in (new.get("vars") or {}):
        if k in old:
            nv[k] = old[k]
    if not any(k in nv for k in MAIN_KEYS) and main:
        tgt = next((k for k in MAIN_KEYS if k in (new.get("vars") or {})), None)
        if tgt is None:
            return False, f"cảnh «{new.get('name_vi', key)}» không có chỗ cho chữ của cảnh này", None
        nv[tgt] = main
    C.taste_event("swap", work, frm=sc.get("scene"), to=key, role=(new.get("roles") or [kind])[0], slot=kind, look=look["id"])
    sc["scene"], sc["vars"] = key, nv
    sc.pop("src", None)
    sc.pop("cap", None)
    film["scenes"] = scs
    save(plan, work, film)
    return True, f"đã đổi sang «{new.get('name_vi', key)}»", float(sc.get("start", 0))


def cut(film, seconds, words, src_work):
    """N giây đầu của bảng phim cho mẫu thử: cảnh bắt đầu trước N được giữ (cảnh cuối cắt ở N; cảnh còn < 1,2 s thì bỏ và cảnh
    trước kéo dài tới N), đường dẫn ảnh / cảnh riêng thành tuyệt đối (mẫu nằm ở thư mục khác), phụ đề chỉ giữ cụm nói xong trước N."""
    import copy
    import importlib.util
    n = float(seconds)
    f = copy.deepcopy(film)
    scs = []
    for sc in sorted(f.get("scenes") or [], key=lambda x: float(x.get("start", 0))):
        st = float(sc.get("start", 0))
        if st >= n - 1.2:
            break
        sc["dur"] = round(min(float(sc.get("dur", 0)), n - st), 3)
        for m in sc.get("media") or []:
            if isinstance(m, dict) and m.get("src") and not os.path.isabs(m["src"]):
                m["src"] = os.path.abspath(os.path.join(src_work, m["src"]))
        if sc.get("scene") == "custom" and sc.get("src") and not os.path.isabs(sc["src"]):
            sc["src"] = os.path.abspath(os.path.join(src_work, sc["src"]))
        scs.append(sc)
    if scs:
        scs[-1]["dur"] = round(n - float(scs[-1]["start"]), 3)
    f["scenes"] = scs
    cap = f.get("captions")
    if isinstance(cap, dict) and cap.get("phrases"):
        from cutkit.styles import lookhf_build as mod
        keep, i = [], 0
        for ph in cap["phrases"]:                       # theo thứ tự: dừng ở cụm đầu tiên không còn khớp trong phần lời đã cắt
            g, w = mod.match_phrases(keep + [ph], words)
            if w or len(g) != len(keep) + 1 or g[-1]["e"] > n - 0.05:
                break
            keep.append(ph)
        cap["phrases"] = keep
    for x in f.get("sfx") or []:
        if x.get("src") and not os.path.isabs(x["src"]):
            x["src"] = os.path.abspath(os.path.join(src_work, x["src"]))
    f["sfx"] = [x for x in f.get("sfx") or [] if float(x.get("start", 0)) < n - 0.3]
    return f
