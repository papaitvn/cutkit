"""look – phong cách theo ngành (looks/<id>/): chọn theo đề bài, xem bảng cảnh, dựng ảnh mẫu.

  look.py list                              mọi phong cách đang có (tên, ngành, số cảnh)
  look.py pick "<đề bài>" [--industry …]    phong cách hợp nhất + 2 phong cách KHÁC HẲN để người dùng chọn bằng mắt
  look.py show <id>                         bảng cảnh: vai câu, số ảnh, biến, vùng phụ đề, ảnh mẫu
  look.py posters <id> [--only a,b] [--mid] [--reel]   ảnh mẫu từng cảnh (chữ tiếng Việt trong look.json) → looks/<id>/posters/
  look.py check <id>                        kiểm hợp đồng của phong cách (đủ vai câu, biến khai báo, phông, tệp)
  look.py fx [<id>]                         thư viện HIỆU ỨNG CÓ TÊN (chữ, dấu nhấn, ảnh, đặt xuống, chuyển cảnh, số liệu) – người dùng gọi tên,
                                            trợ lý ghi vào film.json; có <id> thì kê cảnh nào nhận loại nào
  look.py posters <id> --fx                 clip mẫu của từng hiệu ứng chữ trên phong cách đó
  look.py posters <id> --fx accent [--out d] clip mẫu của từng DẤU NHẤN (bút dạ, gạch chân, khoanh, gạch bỏ, mũi tên)

Ảnh mẫu dùng ảnh trong looks/<id>/sample/media/ (xếp theo tên; cảnh ghi "sample": [chỉ số…] để chọn ảnh).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

from cutkit.core import dvcommon as C  # noqa: E402

from cutkit.styles import lookpath as LP  # noqa: E402
HF_BIN = os.path.join(C.ROOT, "node_modules", ".bin", "hyperframes")
MEDIA_EXT = (".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov", ".webm")
NEED_ROLES = {"hook": 2, "label": 3, "stat": 1, "list": 1, "cta": 1}
VN_CHARS = "ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ" + "ĂÂĐÊÔƠƯẪỘỮỀẾỂỄỆẤẦẨẬẮẰẲẴẶỐỒỔỖỚỜỞỠỢỨỪỬỰỲÝỶỸỴ"   # cả chữ hoa có dấu chồng


def fold(s):
    s = unicodedata.normalize("NFD", str(s).lower()).replace("đ", "d")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def all_looks():
    out = []
    for _name, d_ in LP.all_dirs():
        d = C.load_json(os.path.join(d_, "look.json"))
        d["_dir"] = d_
        out.append(d)
    return out


def get(look_id):
    for lk in all_looks():
        if lk["id"] == look_id:
            return lk
    C.die(LP.missing_note(look_id))


def _has(needle, hay, hay_folded, accented):
    """Từ khoá có trong đề bài không. Đề bài viết CÓ DẤU thì so có dấu («quán» không khớp «quần»); viết không dấu thì gập dấu."""
    n = unicodedata.normalize("NFC", str(needle).lower())
    if accented and fold(n) != n:
        return re.search(r"(?<![\w])" + re.escape(n) + r"(?![\w])", hay, re.UNICODE) is not None
    return re.search(r"(?<![a-z0-9])" + re.escape(fold(n)) + r"(?![a-z0-9])", hay_folded) is not None


def score(look, brief, industry):
    b = fold(brief)
    raw = unicodedata.normalize("NFC", str(brief).lower())
    accented = fold(raw) != raw
    hits = [k for k in look.get("keywords", []) if _has(k, raw, b, accented)]
    feel = [k for k in look.get("feel_vi", []) if fold(k) in b]
    avoid = [k for k in look.get("avoid_for_vi", []) if fold(k) in b]
    ind = 0
    if industry:
        i = fold(industry)
        ind = max((3 if fold(x) == i else 2 if fold(x).startswith(i) or i.startswith(fold(x).split("/")[0]) else 0)
                  for x in look.get("industries", [""]))
    return 2.0 * len(hits) + 1.0 * len(feel) + 3.0 * ind - 2.0 * len(avoid), hits, feel


def cmd_catalog(a):
    """Danh mục mọi phong cách đang có (tên + Free/Studio) → looks/_kit/catalog.json. Chạy ở bản Pro trước khi xuất bản Free."""
    fp = os.path.join(LP.KIT, "free.json")
    free = set(C.load_json(fp).get("free") or []) if os.path.exists(fp) else set()
    old = LP.catalog()
    i18n = {}
    ip = os.path.join(C.ROOT, "site", "src", "i18n", "looks-i18n.json")
    if os.path.exists(ip):
        i18n = C.load_json(ip).get("looks") or {}
    out = dict(old)
    for lid, d in LP.all_dirs():
        if not d.startswith(LP.PUBLIC):
            continue                                    # phong cách người dùng tự xây không vào danh mục
        lk = C.load_json(os.path.join(d, "look.json"))
        out[lid] = {"name_vi": lk.get("name_vi", lid), "name_en": ((i18n.get(lid) or {}).get("en") or {}).get("name", ""), "free": lid in free}
    for lid in out:
        out[lid]["free"] = lid in free
    C.save_json(LP.CATALOG, {"_doc": "Mọi phong cách của Cutkit (Free + Studio). Bản Free dùng để báo «phong cách này chỉ có trong Cutkit Studio – cần nâng cấp» thay vì «không có». Viết bằng look.py catalog.",
                             "looks": dict(sorted(out.items()))})
    print(f"{len(out)} phong cách → {LP.CATALOG} ({sum(1 for v in out.values() if v['free'])} Free)")


def cmd_list(a):
    for lk in all_looks():
        print(f"{lk['id']:<16} {lk['name_vi']:<18} năng lượng {lk.get('energy', '?')} · {len(lk.get('scenes', []))} cảnh · {lk.get('tagline_vi', '')}")
        print(f"{'':<16} ngành: {', '.join(lk.get('industries', []))}")


NEUTRAL = "gon"          # phong cách trung tính: dùng khi đề bài không khớp ngành nào; luôn là một phương án phụ


def pick(brief, industry=None, alternates=2):
    """→ {main, why, alternates, looks: {id: look}} | None khi chưa có phong cách nào. Hai phương án còn lại phải KHÁC HẲN."""
    looks = all_looks()
    ranked = sorted(((score(lk, brief, industry), lk) for lk in looks), key=lambda x: -x[0][0])
    if not ranked:
        return None
    (s0, hits, feel), main = ranked[0]
    neutral = next((x for x in ranked if x[1]["id"] == NEUTRAL), None)
    if s0 < 2 and neutral:                       # chưa trúng từ khoá ngành nào (chỉ trúng chữ tả cảm giác)                      # đề bài không khớp ngành nào → phong cách trung tính, không chọn đại theo bảng chữ cái
        (s0, hits, feel), main = neutral
        ranked = [neutral] + [x for x in ranked if x is not neutral]
    # hai phương án còn lại: ưu tiên phong cách cũng khớp đề bài (vd thời trang ↔ bán lẻ), rồi tới phong cách khác năng lượng
    rest = sorted(ranked[1:], key=lambda x: (-(x[0][0] > 0), -(abs(x[1].get("energy", 2) - main.get("energy", 2)) > 0), -x[0][0]))[:alternates]
    if neutral and main["id"] != NEUTRAL and neutral not in rest and rest and rest[-1][0][0] <= 0:
        rest[-1] = neutral                       # phương án phụ không khớp gì thì nhường chỗ cho phong cách trung tính
    return {"main": main["id"], "why": {"keywords": hits, "feel": feel, "score": s0, "confident": s0 >= 4},
            "alternates": [x[1]["id"] for x in rest], "looks": {lk["id"]: lk for lk in [main] + [x[1] for x in rest]}}


def cmd_pick(a):
    got = pick(a.brief, a.industry, a.alternates)
    if not got:
        C.die("chưa có phong cách nào trong looks/")
    main = got["looks"][got["main"]]
    s0, hits, feel = got["why"]["score"], got["why"]["keywords"], got["why"]["feel"]
    rest = [(None, got["looks"][i]) for i in got["alternates"]]
    res = {k: got[k] for k in ("main", "why", "alternates")}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    conf = "" if s0 >= 4 else "  (đề bài không khớp rõ ngành nào – cho người dùng xem ảnh mẫu rồi chọn)"
    print(f"Phong cách chính: {main['name_vi']} (`{main['id']}`){conf}")
    print(f"  vì: {', '.join(hits + feel) or 'gần nhất'} · {main.get('tagline_vi', '')}")
    print(f"  ảnh mẫu: {os.path.join(main['_dir'], 'posters', '_sheet.jpg')}")
    for (_, lk) in [(x[0], x[1]) for x in rest]:
        print(f"Khác hẳn:      {lk['name_vi']} (`{lk['id']}`) – {lk.get('tagline_vi', '')}")
        print(f"  ảnh mẫu: {os.path.join(lk['_dir'], 'posters', '_sheet.jpg')}")
    print("Cho người dùng XEM ba tờ ảnh mẫu rồi chọn (STO-05); đừng tự chọn thay khi đề bài không khớp rõ.")


def cmd_show(a):
    lk = get(a.id)
    print(f"# {lk['name_vi']} (`{lk['id']}`) – {lk.get('tagline_vi', '')}")
    print(f"Chuyển động: {lk.get('motion_vi', '')}")
    p = lk.get("pace") or {}
    print(f"Nhịp: cảnh {p.get('shot_len_s', ['?', '?'])[0]}–{p.get('shot_len_s', ['?', '?'])[1]} s · {p.get('note_vi', '')}")
    tr = lk.get("transitions") or {}
    print(f"Chuyển cảnh: mặc định `{tr.get('default', 'cut')}`; có: {', '.join(f'`{k}`' for k in (tr.get('kinds') or {}))} · {tr.get('note_vi', '')}")
    cp = lk.get("captions") or {}
    print(f"Phụ đề: {cp.get('mode', 'phrase')} / {cp.get('anim', 'fade')} · {cp.get('note_vi', '')}")
    print(f"Nhạc: {', '.join(lk.get('music_vi', []))}\n")
    print("| Cảnh | Vai câu | Ảnh (ô ảnh) | Phụ đề | Dùng khi | Biến (chữ mẫu) |")
    print("|---|---|---|---|---|---|")
    for s in lk.get("scenes", []):
        vars_ = "; ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in (s.get("vars") or {}).items())
        print(f"| `{s['id']}` {s.get('name_vi', '')} | {', '.join(s.get('roles', []))} | {s.get('media', 0)}{(' – ' + '; '.join(s['slots'])) if s.get('slots') else ''} | {s.get('cap', 'low')} / {s.get('capTone', 'light')} | {s.get('use_vi', '')} | {vars_} |")
    for s in LP.kit_scenes():
        vars_ = "; ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in (s.get("vars") or {}).items())
        print(f"| `{s['id']}` {s.get('name_vi', '')} _(dùng chung mọi phong cách)_ | {', '.join(s.get('roles', []))} | {s.get('media', 0)}{(' – ' + '; '.join(s['slots'])) if s.get('slots') else ''} | {s.get('cap', 'low')} / {s.get('capTone', 'light')} | {s.get('use_vi', '')} | {vars_} |")
    if lk.get("signatures"):
        print()
        print_signatures(lk)
    print(f"\nẢnh mẫu từng cảnh: {os.path.join(lk['_dir'], 'posters')}/<cảnh>.jpg · cả bộ: _sheet.jpg")
    print("Câu nào không có cảnh hợp → tự viết cảnh riêng (scene: custom) theo looks/README.md.")


def print_signatures(lk):
    """look.json › signatures – hiệu ứng CHỮ KÝ của phong cách (không có trong thư viện chung; gọi bằng cách chọn đúng cảnh)."""
    sig = lk.get("signatures") or []
    if not sig:
        return
    print(f"# Hiệu ứng riêng của phong cách «{lk['name_vi']}» (chữ ký – muốn có thì chọn đúng cảnh, không gọi bằng \"fx\")")
    for g in sig:
        sc = ", ".join(f"`{x}`" for x in (g.get("scenes") or []))
        print(f"  {g.get('id', ''):<14} {g.get('name_vi', '')} – {g.get('desc_vi', '')}" + (f"  · cảnh: {sc}" if sc else ""))


def sample_media(lk):
    d = os.path.join(lk["_dir"], "sample", "media")
    if not os.path.isdir(d):
        return []
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(MEDIA_EXT)]


def fx_registry():
    """looks/_kit/fx.json → {"text": [...], "transition": [...]} – hiệu ứng có tên dùng được ở mọi phong cách."""
    p = os.path.join(LP.KIT, "fx.json")
    return C.load_json(p) if os.path.exists(p) else {"text": [], "transition": []}


def scene_takes_text_fx(lk, scene_id):
    """Cảnh dựng chữ bằng CK.text thì đổi được hiệu ứng chữ (film.json → "fx": {"text": …})."""
    if (lk.get("fx") or {}).get("text") == "all":            # phong cách có cách dựng chữ riêng và tự theo hiệu ứng được yêu cầu
        return True
    p = os.path.join(lk["_dir"], "scenes", f"{scene_id}.html")
    return os.path.exists(p) and "CK.text(" in open(p, encoding="utf-8").read()


def cmd_fx(a):
    reg = fx_registry()
    lk = get(a.id) if a.id else None
    en = int((lk or {}).get("energy", 3))
    print("# Hiệu ứng chữ – ghi trên cảnh: \"fx\": {\"text\": \"<id>\"}" + (f"   (phong cách {lk['name_vi']}, năng lượng {en})" if lk else ""))
    for f in reg.get("text", []):
        fit = "" if not lk else ("  ✓ hợp" if int(f.get("energy", 1)) <= en else "  ! mạnh hơn phong cách này")
        print(f"  {f['id']:<9} {f['name_vi']:<24} {f.get('desc_vi', '')}{fit}")
    print("  (cuon-tu / go-sua cần từ thay thế: \"fx\": {\"text\": \"cuon-tu\", \"alt\": \"tốt|hời\"} – go-sua dùng từ đầu tiên làm chữ gõ trước)")
    print("# Dấu nhấn trên từ *nhấn* – ghi trên cảnh: \"fx\": {\"accent\": \"<id>\"} (đánh dấu đúng lúc từ được đọc)")
    for f in reg.get("accent", []):
        fit = "" if not lk else ("  ✓ hợp" if int(f.get("energy", 1)) <= en else "  ! mạnh hơn phong cách này")
        print(f"  {f['id']:<9} {f['name_vi']:<24} {f.get('desc_vi', '')}{fit}")
    print("# Ảnh vào – ghi trên cảnh: \"fx\": {\"photo\": \"<id>\"} (ô ảnh mà cảnh tự diễn hoạt thì cảnh thắng)")
    for f in reg.get("photo", []):
        fit = "" if not lk else ("  ✓ hợp" if int(f.get("energy", 1)) <= en else "  ! mạnh hơn phong cách này")
        print(f"  {f['id']:<9} {f['name_vi']:<24} {f.get('desc_vi', '')}{fit}")
    print("# Đặt xuống (tem, nhãn, tấm ảnh) – ghi trên cảnh: \"fx\": {\"land\": \"<id>\"} · tuỳ chọn: {\"land\": {\"id\": \"truot-vao\", \"brake\": 14}}")
    for f in reg.get("land", []):
        fit = "" if not lk else ("  ✓ hợp" if int(f.get("energy", 1)) <= en else "  ! mạnh hơn phong cách này")
        print(f"  {f['id']:<9} {f['name_vi']:<24} {f.get('desc_vi', '')}{fit}")
    print("  (rung – dong-dau \"shake\" – và phanh – truot-vao \"brake\" – là năng lượng 3; dan-nhan \"hang\": true = thẻ treo đung đưa)")
    print("# Chuyển cảnh – ghi trên cảnh: \"in\": \"<id>\"")
    for f in reg.get("transition", []):
        fit = "" if not lk else ("  ✓ hợp" if int(f.get("energy", 1)) <= en else "  ! mạnh hơn phong cách này")
        print(f"  {f['id']:<14} {f['name_vi']:<16} {f.get('desc_vi', '')}{fit}")
    if reg.get("data"):
        print("# Số liệu – khối dựng cho phong cách (CK.chart.*), chưa gọi theo cảnh được: " + ", ".join(f"`{f['id']}` ({f['name_vi']})" for f in reg["data"]))
    for kind_, label_ in (("opener", "Mở phim"), ("endcard", "Khung kết")):
        if reg.get(kind_):
            print(f"# {label_} – khối dựng cho phong cách, chưa gọi theo cảnh được: " + ", ".join(
                f"`{f['id']}` ({f['name_vi']}: {str(f.get('api', '')).split(' · ')[0]})" for f in reg[kind_]))
    if lk:
        own = (lk.get("transitions") or {}).get("kinds") or {}
        mine = [k for k in own if k not in {x["id"] for x in reg.get("transition", [])}]
        if mine:
            print(f"# Chuyển cảnh riêng của «{lk['name_vi']}»: " + ", ".join(f"`{k}`" + (f" ({own[k]['name_vi']})" if isinstance(own[k], dict) and own[k].get("name_vi") else "") for k in mine))
        can = [s["id"] for s in lk.get("scenes", []) if scene_takes_text_fx(lk, s["id"])]
        print(f"# Cảnh đổi được hiệu ứng chữ: {', '.join(can) or '—'}")
        acc = [(s["id"],) + tuple(LP.accent_support(lk, s["id"])) for s in lk.get("scenes", [])]
        print(f"# Cảnh nhận dấu nhấn: {', '.join(x[0] for x in acc if x[1]) or '—'}")
        own = [f"{x[0]} ({x[2]})" for x in acc if not x[1] and "CK.text" not in x[2]]
        if own:
            print(f"# Cảnh tự vẽ dấu riêng (dấu nhấn bị bỏ qua): {'; '.join(own)}")
        rows = []
        for s_ in lk.get("scenes", []):
            ph = LP.photo_support(lk, s_["id"])
            la = [x["id"] for x in reg.get("land", []) if LP.land_support(lk, s_["id"], x["id"])[0]]
            rows.append((s_["id"], ph, la))
        print(f"# Cảnh nhận hiệu ứng ảnh: {', '.join(r[0] for r in rows if r[1][0]) or '—'}")
        skip = [f"{r[0]} ({r[1][1]})" for r in rows if not r[1][0] and "không có ô ảnh" not in r[1][1]]
        if skip:
            print(f"# Cảnh tự lo ảnh (hiệu ứng ảnh bị bỏ qua): {'; '.join(skip)}")
        print(f"# Cảnh nhận đặt xuống: {', '.join(r[0] + ('' if len(r[2]) == len(reg.get('land', [])) else ' (' + ', '.join(r[2]) + ')') for r in rows if r[2]) or '—'}")
        print_signatures(lk)
        print(f"# Clip mẫu: look.py posters {lk['id']} --fx  → posters/_fx.mp4 + _fx_mid.jpg · dấu nhấn: --fx accent → _fx-accent.mp4")
    print("# Kiểu cảnh: look.py show <id>. Trộn hiệu ứng mạnh vào phong cách nhẹ thì film_check cảnh báo, vẫn dựng.")


def cmd_posters(a):
    lk = get(a.id)
    fxkind = getattr(a, "fx", None) or ""
    if fxkind and fxkind not in ("text", "accent"):
        C.die(f"--fx {fxkind}: chỉ có «text» (hiệu ứng chữ) hoặc «accent» (dấu nhấn)")
    fxmode = bool(fxkind)
    scenes = [s for s in lk.get("scenes", []) if not a.only or s["id"] in a.only.split(",")]
    if fxkind == "accent":                        # clip mẫu của từng DẤU NHẤN trên một cảnh nhận dấu nhấn của phong cách này
        cand = [s for s in lk.get("scenes", []) if LP.accent_support(lk, s["id"])[0] and (not a.scene or s["id"] == a.scene)]
        cand.sort(key=lambda s: (int(s.get("media", 0)) > 0, not (set(s.get("roles", [])) & {"turn", "quote", "payoff"})))
        if not cand:
            C.die(f"phong cách «{lk['id']}» chưa có cảnh nào nhận dấu nhấn (cần chữ dựng bằng CK.text, không tự vẽ dấu riêng)")
        base = cand[0]
        key = next((k for k in ("lines", "text", "title", "quote", "label") if k in (base.get("vars") or {})), None)
        if not key:
            C.die(f"cảnh «{base['id']}» không có biến chữ chính (lines / text / title)")
        scenes = []
        for f in fx_registry().get("accent", []):
            # câu mẫu: từ nhấn nằm GIỮA dòng (không phải cả dòng) để thấy dấu bám đúng chữ
            sample = {"gach-sua": "Giá cũ *450 nghìn*|nay chỉ 299"}.get(f["id"], "Nhớ đúng|*một điều* này")
            scenes.append(dict(base, id=f"acc-{f['id']}", _scene=base["id"], _acc=f["id"], vars=dict(base.get("vars") or {}, **{key: sample})))
        a.mid, a.reel, a.only = True, True, None
        a.seconds = max(float(a.seconds), 4.2)
    elif fxmode:                                  # clip mẫu của từng hiệu ứng chữ, dựng trên một cảnh của chính phong cách này
        cand = [s for s in lk.get("scenes", []) if scene_takes_text_fx(lk, s["id"]) and (not a.scene or s["id"] == a.scene)]
        cand.sort(key=lambda s: (int(s.get("media", 0)) > 0, not (set(s.get("roles", [])) & {"turn", "quote", "payoff"})))
        if not cand:
            C.die(f"phong cách «{lk['id']}» chưa có cảnh nào dựng chữ bằng CK.text – chưa đổi được hiệu ứng chữ")
        base = cand[0]
        key = next((k for k in ("lines", "title", "text", "label") if k in (base.get("vars") or {})), None)
        if not key:
            C.die(f"cảnh «{base['id']}» không có biến chữ chính (lines / title / text)")
        scenes = []
        for f in fx_registry().get("text", []):
            w = f["name_vi"].split()
            name = " ".join(w[:max(1, len(w) // 2)]) + "|*" + " ".join(w[max(1, len(w) // 2):]) + "*" if len(w) > 1 else f["name_vi"]
            scenes.append(dict(base, id=f"fx-{f['id']}", _scene=base["id"], _fx=f["id"], vars=dict(base.get("vars") or {}, **{key: name})))
        a.mid, a.reel, a.only = True, True, None
    media = sample_media(lk)
    need = max([int(s.get("media", 0)) for s in scenes] or [0])
    if need and not media:
        C.die(f"phong cách «{lk['id']}» chưa có ảnh mẫu trong {os.path.join(lk['_dir'], 'sample', 'media')}")
    D, film, t, k, shots = float(a.seconds), [], 0.0, 0, []
    for s in scenes:
        n = int(s.get("media", 0))
        idx = s.get("sample") or [(k + i) % max(1, len(media)) for i in range(n)]
        k += n
        kinds_ = [x for x in ((lk.get("transitions") or {}).get("kinds") or {}) if x != "cut"]
        tin = kinds_[(len(film) - 1) % len(kinds_)] if (a.reel and not fxmode and film and kinds_) else "cut"   # phim mẫu: xem luôn các kiểu chuyển cảnh
        entry = {"scene": s.get("_scene", s["id"]), "start": round(t, 3), "dur": D, "in": "cut", "_reel_in": tin, "vars": s.get("vars") or {},
                 "media": [{"src": media[i % len(media)], "focus": [50, 50], "move": "in"} for i in idx[:n]]}
        if s.get("_fx"):
            entry["fx"] = {"text": s["_fx"]}
        if s.get("_acc"):
            entry["fx"] = {"accent": s["_acc"]}
        film.append(entry)
        mid = round(t + (2.0 if s.get("_acc") else min(0.7, D / 3)), 3)          # dấu nhấn: chụp giữa nét (sau khi dòng chữ vào xong)
        shots.append((s["id"], round(t + D - 0.25, 3), mid))
        t += D
    work = tempfile.mkdtemp(prefix=f"cutkit-posters-{lk['id']}-")
    C.save_json(os.path.join(work, "film.json"), {"look": lk["id"], "scenes": film})
    C.save_json(os.path.join(work, "plan.json"), {"version": 1, "slug": "posters", "engine": "hyperframes", "template": "look-hf",
                                                   "format": {"w": 1080, "h": 1920, "fps": 30}, "duration": round(t, 3), "audio": {},
                                                   "words": [], "film": "film.json", "_preview": True})
    from cutkit.styles import lookhf_build as mod
    hf, warns = mod.build(os.path.join(work, "plan.json"))
    for w in warns:
        C.info(f"  ! {w}")
    # SYS-01: mỗi lúc MỘT lần chụp / quay trên cả máy – nhiều phiên cùng dựng phong cách thì xếp hàng ở đây (cùng khoá với render.py)
    import fcntl
    os.makedirs(C.HOME, exist_ok=True)
    lock = open(os.path.join(C.HOME, ".render.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        C.info("  máy đang chụp / quay việc khác – chờ lượt (SYS-01)…")
        fcntl.flock(lock, fcntl.LOCK_EX)
    out = os.path.abspath(a.out) if getattr(a, "out", None) else os.path.join(lk["_dir"], "posters")   # --out: thử nghiệm ngoài thư mục phong cách
    os.makedirs(out, exist_ok=True)
    for tag, col in (("", 1), ("_mid", 2)) if a.mid else (("", 1),):
        snap = os.path.join(work, "snap" + tag)
        times = ",".join(str(x[col]) for x in shots)
        r = subprocess.run([HF_BIN, "snapshot", "--at", times, "--no-end", "-o", snap, hf], cwd=hf, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True)
        pngs = sorted(f for f in os.listdir(snap) if f.startswith("frame-") and f.endswith(".png")) if os.path.isdir(snap) else []
        if len(pngs) != len(shots):
            C.die(f"hyperframes snapshot không ra đủ ảnh ({len(pngs)}/{len(shots)}):\n{r.stdout[-1200:]}")
        files = []
        for (sid, _, _), png in zip(shots, pngs):
            dst = os.path.join(out, f"{sid}{tag}.jpg")
            C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", os.path.join(snap, png), "-vf", "scale=540:960", "-q:v", "3", dst])
            files.append(dst)
        if a.only and not fxmode:                # --only: tờ tổng vẫn gồm MỌI cảnh (ảnh cũ của cảnh không dựng lại)
            files = [f for f in (os.path.join(out, f"{x['id']}{tag}.jpg") for x in lk.get("scenes", [])) if os.path.exists(f)]
        cols = min(6, len(files))
        rows = (len(files) + cols - 1) // cols
        ins = []
        for f in files:
            ins += ["-i", f]
        lay = "|".join(f"{(i % cols) * 368}_{(i // cols) * 648}" for i in range(len(files)))
        fc = "".join(f"[{i}:v]scale=360:640[a{i}];" for i in range(len(files))) + "".join(f"[a{i}]" for i in range(len(files))) + \
            (f"xstack=inputs={len(files)}:layout={lay}:fill=white[o]" if len(files) > 1 else "null[o]")
        sheet = os.path.join(out, f"{('_fx-accent' if fxkind == 'accent' else '_fx') if fxmode else '_sheet'}{tag}.jpg")
        C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "[o]", "-frames:v", "1", "-q:v", "3", sheet])
        C.info(f"ảnh mẫu{' (giữa chuyển động)' if tag else ''}: {sheet}  ({cols}x{rows}; vừa dựng: {', '.join(x[0] for x in shots)})")
    if a.reel:
        if any(e.get("_reel_in", "cut") != "cut" for e in film):
            # ảnh mẫu ở trên chụp trên phim CẮT THẲNG (không dính khung chuyển cảnh của cảnh kế); phim mẫu mới dùng chuyển cảnh của phong cách
            for e in film:
                e["in"] = e.get("_reel_in", "cut")
            C.save_json(os.path.join(work, "film.json"), {"look": lk["id"], "scenes": film})
            hf, _ = mod.build(os.path.join(work, "plan.json"))
        reel = os.path.join(out, ("_fx-accent.mp4" if fxkind == "accent" else "_fx.mp4") if fxmode else "_reel.mp4")
        r = subprocess.run([HF_BIN, "render", "--output", reel, "--fps", "30", "--quality", "draft", "--workers", "2", hf], cwd=hf,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode != 0 or not os.path.exists(reel):
            C.die(f"hyperframes render thất bại:\n{r.stdout[-1500:]}")
        C.info(f"phim mẫu các cảnh nối nhau ({t:.0f} s, không tiếng): {reel}")
    C.info("MỞ XEM từng ảnh (QA-02): chữ đủ lớn, không tràn, cả khung có thiết kế, các cảnh khác nhau.")


def font_cmap(path):
    """Bảng ký tự (code point) của một tệp .ttf / .otf – đọc thẳng bảng cmap (định dạng 4 và 12), không cần thư viện ngoài."""
    import struct
    with open(path, "rb") as fh:
        d = fh.read()
    n = struct.unpack(">H", d[4:6])[0]
    tabs = {}
    for i in range(n):
        t, _cs, off, _ln = struct.unpack(">4sIII", d[12 + 16 * i:28 + 16 * i])
        tabs[t] = off
    off = tabs[b"cmap"]
    cps = set()
    for i in range(struct.unpack(">H", d[off + 2:off + 4])[0]):
        _pid, _eid, so = struct.unpack(">HHI", d[off + 4 + 8 * i:off + 12 + 8 * i])
        o = off + so
        fmt = struct.unpack(">H", d[o:o + 2])[0]
        if fmt == 4:
            segx2 = struct.unpack(">H", d[o + 6:o + 8])[0]
            sc = segx2 // 2
            ends = struct.unpack(">%dH" % sc, d[o + 14:o + 14 + segx2])
            starts = struct.unpack(">%dH" % sc, d[o + 16 + segx2:o + 16 + 2 * segx2])
            for x, y in zip(starts, ends):
                cps.update(range(x, y + 1))
        elif fmt == 12:
            for g in range(struct.unpack(">I", d[o + 12:o + 16])[0]):
                x, y, _ = struct.unpack(">III", d[o + 16 + 12 * g:o + 28 + 12 * g])
                cps.update(range(x, y + 1))
    return cps


def check_look(lk):
    """→ (lỗi, cảnh báo) theo hợp đồng trong looks/README.md."""
    err, warn = [], []
    d = lk["_dir"]
    for f in ("look.css",):
        if not os.path.exists(os.path.join(d, f)):
            err.append(f"thiếu {f}")
    for k in ("name_vi", "tagline_vi", "industries", "keywords", "energy", "fonts", "palette", "transitions", "captions", "scenes"):
        if not lk.get(k) and not (k == "industries" and k in lk and lk.get("id") == NEUTRAL):   # phong cách trung tính không gắn ngành
            err.append(f"look.json thiếu «{k}»")
    roles = {}
    for s in lk.get("scenes", []):
        p = os.path.join(d, "scenes", f"{s['id']}.html")
        if not os.path.exists(p):
            err.append(f"cảnh «{s['id']}» không có tệp scenes/{s['id']}.html")
            continue
        txt = open(p, encoding="utf-8").read()
        for r in s.get("roles", []):
            roles[r] = roles.get(r, 0) + 1
        if txt.count("{{ID}}") < 2:
            err.append(f"{s['id']}: phải có {{{{ID}}}} ở data-composition-id và __timelines")
        if "CK.scene(" not in txt or "window.__timelines[" not in txt:
            err.append(f"{s['id']}: thiếu CK.scene(…) hoặc đăng ký __timelines trong script nội tuyến")
        m = re.search(r"data-composition-variables='(.*?)'", txt, re.S)
        try:
            dec = {v["id"] for v in json.loads(m.group(1))} if m else set()
        except ValueError:
            dec = set()
            err.append(f"{s['id']}: data-composition-variables không phải JSON")
        for need in ("dur", "pre", "in"):
            if need not in dec:
                err.append(f"{s['id']}: chưa khai báo biến «{need}»")
        for v in (s.get("vars") or {}):
            if v not in dec:
                err.append(f"{s['id']}: look.json có biến «{v}» nhưng cảnh không khai báo")
        slots = {int(x) for x in re.findall(r'data-slot="(\d+)"', txt)}
        if len(slots) != int(s.get("media", 0)):
            err.append(f"{s['id']}: look.json ghi {s.get('media', 0)} ảnh nhưng cảnh có {len(slots)} ô ảnh")
        if re.search(r"\b(?:tl|gsap)\.from\(", txt):
            err.append(f"{s['id']}: dùng from() – đổi sang fromTo()")
        if re.search(r"Math\.random|Date\.now|setTimeout|setInterval|repeat:\s*-1", txt):
            err.append(f"{s['id']}: có Math.random / Date.now / hẹn giờ / repeat -1 (không tất định)")
        for px in re.findall(r"font-size:\s*(\d+(?:\.\d+)?)px", txt):
            if float(px) < 28:
                warn.append(f"{s['id']}: cỡ chữ {px}px < 28px (VIS-13)")
    for r, n in NEED_ROLES.items():
        if roles.get(r, 0) < n:
            err.append(f"cần ít nhất {n} cảnh cho vai «{r}», mới có {roles.get(r, 0)}")
    if not (roles.get("turn") or roles.get("quote") or roles.get("payoff")):
        err.append("cần ít nhất 1 cảnh chữ chiếm khung (turn / quote / payoff)")
    fd = os.path.join(d, "fonts")
    fonts = [f for f in os.listdir(fd)] if os.path.isdir(fd) else []
    if not any(f.lower().endswith((".ttf", ".otf", ".woff2")) for f in fonts):
        err.append("fonts/ chưa có tệp phông")
    for f in fonts:
        if f.lower().endswith((".ttf", ".otf")):
            try:
                cm = font_cmap(os.path.join(fd, f))
            except Exception as e:  # noqa: BLE001 – tệp phông lạ: báo để người dựng nhìn ảnh mẫu
                warn.append(f"không đọc được bảng ký tự của phông {f} ({e}) – nhìn ảnh mẫu để chắc")
                continue
            miss = [c for c in VN_CHARS if ord(c) not in cm]
            if miss:
                err.append(f"phông {f} thiếu dấu tiếng Việt: {''.join(miss)} (VIS-05)")
    if not os.path.exists(os.path.join(d, "posters", "_sheet.jpg")):
        warn.append("chưa có ảnh mẫu – chạy look.py posters " + lk["id"])
    return err, warn


# Đồ nghề đã nằm trong kit (looks/_kit/kit.js, fx-library-plan bước 1): `look.py new` không chép bản riêng của phong cách mẫu nữa –
# mỗi hàm cùng chữ ký được thay bằng một dòng trỏ về CK.* (các cảnh khung vẫn gọi tên cũ, ví dụ GN.wrap, và vẫn chạy).
SHARED_HELPERS = {
    ("ready", "s, fn"): "return CK.ready(s, fn, { fonts: FONTS_ });",
    ("fit", "el, maxW, minPx, maxH, startPx"): "return CK.fitBox(el, { w: maxW, min: minPx, h: maxH, start: startPx, wrap: false }).fs;",
    ("wrap", "el, units, maxW, minPx, maxH, startPx"): "return CK.fitBox(el, { w: maxW, min: minPx, h: maxH, start: startPx });",
    ("list", "str"): "return CK.list(str);",
    ("list", "v"): "return CK.list(v);",
    ("times", "str, n, t0, gap"): "return CK.times(str, n, t0, gap);",
    ("num", "v"): "return CK.parseNum(v);",
    ("val", "v"): "return CK.parseNum(v);",
    ("fmtNum", "p, x"): "return CK.fmtNum(p, x);",
    ("count", "tl, el, v, t, dur"): "return CK.countTo(tl, el, v, t, { dur: dur });",
    ("count", "tl, el, p, t, dur, from, ease"): "return CK.countTo(tl, el, p, t, { dur: dur, from: from, ease: ease, part: \"num\" });",
    ("count", "tl, el, p, t, dur, ease"): "return CK.countTo(tl, el, p, t, { dur: dur, ease: ease, part: \"num\" });",
    ("shrink", "el, maxW, minPx, startPx"): "return CK.fitLine(el, maxW, minPx, startPx);",
    ("shrink", "el, maxW, minPx"): "return CK.fitLine(el, maxW, minPx);",
    ("fit1", "el, maxW, minPx, startPx"): "return CK.fitLine(el, maxW, minPx, startPx);",
    ("rng", "seed"): "return CK.rng(seed);",
}


def share_helpers(js):
    """look.js của phong cách mẫu → bản dùng đồ nghề của kit: thân các hàm trong SHARED_HELPERS (đúng tên + đúng chữ ký, ở cấp đầu
    của IIFE) đổi thành một dòng gọi CK.*; hàm khác (chuyển cảnh, chuyển động riêng) giữ nguyên. → (js mới, [tên đã thay])."""
    lines, out, done, i = js.split("\n"), [], [], 0
    has_fonts = re.search(r"^\s*const FONTS\s*=", js, re.M) is not None
    while i < len(lines):
        m = re.match(r"^  ([A-Za-z_$][\w$]*)\.(\w+) = function \(([^)]*)\) \{(.*)$", lines[i])
        body = SHARED_HELPERS.get((m.group(2), m.group(3).strip())) if m and m.group(1) != "CK" else None
        if not body:
            out.append(lines[i]); i += 1; continue
        rest = m.group(4)
        if rest.rstrip().endswith("};") and rest.count("{") + 1 == rest.count("}"):
            j = i                                            # cả hàm nằm trên một dòng
        else:
            j = next((k for k in range(i + 1, len(lines)) if lines[k] == "  };"), None)
            if j is None:
                out.append(lines[i]); i += 1; continue
        if m.group(2) == "ready" and (m.group(1) + ".") in "\n".join(lines[i + 1:j + 1]):
            out.extend(lines[i:j + 1]); i = j + 1; continue   # ready() of this style does more (e.g. GN.tones) – keep it
        body = body.replace("FONTS_", "FONTS" if has_fonts else "null")
        out.append(f"  {m.group(1)}.{m.group(2)} = function ({m.group(3)}) {{ {body} }};   /* đồ nghề của kit */")
        done.append(f"{m.group(1)}.{m.group(2)}")
        i = j + 1
    js = "\n".join(out)
    if done:
        js = ("/* Khung từ `look.py new`: đồ nghề (vừa khung, số, danh sách, mốc giờ, phông, ngẫu nhiên) nằm trong kit – CK.ready, CK.fitBox,\n"
              "   CK.fitLine, CK.parseNum, CK.countTo, CK.list, CK.times, CK.rng, CK.tones, CK.el, CK.svg (looks/README.md). Đừng dán bản riêng;\n"
              "   các dòng «… đồ nghề của kit» dưới đây chỉ giữ tên cũ cho cảnh khung – cảnh mới gọi thẳng CK.*. */\n") + js
    return js, done


def cmd_new(a):
    """Khung cho một phong cách TỰ XÂY trong $CUTKIT_HOME/looks/<id>/: ba cảnh mẫu (mở, ảnh + nhãn, kết) chép từ một phong cách
    có sẵn để có thứ chạy được ngay, rồi người dùng / trợ lý thiết kế lại theo looks/BUILD-A-STYLE.md (tiếng Việt: XAY-PHONG-CACH.md)."""
    import shutil
    lid = a.id.strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9-]{1,30}", lid):
        C.die("id chỉ gồm chữ thường không dấu, số và dấu gạch nối (vd «quan-toi»)")
    if LP.look_dir(lid):
        C.die(f"đã có phong cách «{lid}» ở {LP.look_dir(lid)}")
    src = LP.look_dir(a.frm) if a.frm else None
    if a.frm and not src:
        C.die(f"không có phong cách «{a.frm}» để làm khung – xem `look.py list`")
    if not src:
        have = dict(LP.all_dirs())
        src = have.get(NEUTRAL) or (next(iter(have.values())) if have else None)
    if not src:
        C.die("bản Cutkit này chưa kèm phong cách nào để làm khung")
    base = C.load_json(os.path.join(src, "look.json"))
    dst = os.path.join(LP.USER, lid)
    os.makedirs(os.path.join(dst, "scenes"))
    os.makedirs(os.path.join(dst, "sample", "media"))
    if os.path.exists(os.path.join(src, "look.css")):
        shutil.copy2(os.path.join(src, "look.css"), os.path.join(dst, "look.css"))
    shared = []
    if os.path.exists(os.path.join(src, "look.js")):          # chuyển cảnh + chuyển động riêng giữ lại; đồ nghề trỏ về kit
        js, shared = share_helpers(open(os.path.join(src, "look.js"), encoding="utf-8").read())
        open(os.path.join(dst, "look.js"), "w", encoding="utf-8").write(js)
    for d in ("fonts", "img"):
        if os.path.isdir(os.path.join(src, d)):
            shutil.copytree(os.path.join(src, d), os.path.join(dst, d))
    keep = []
    for want in (("hook",), ("label", "locate"), ("cta",)):          # một cảnh mở, một cảnh ảnh + nhãn, một cảnh kết
        sc = next((s for s in base.get("scenes", []) if s["id"] not in [k["id"] for k in keep]
                   and set(want) & set(s.get("roles", [])) and (want[0] != "label" or int(s.get("media") or 0) >= 1)), None)
        if sc and os.path.exists(os.path.join(src, "scenes", sc["id"] + ".html")):
            shutil.copy2(os.path.join(src, "scenes", sc["id"] + ".html"), os.path.join(dst, "scenes", sc["id"] + ".html"))
            keep.append(sc)
    look = dict(base, id=lid, name_vi=a.name or lid, tagline_vi="", industries=[], keywords=[], scenes=keep, _from=base.get("id"))
    look.pop("avoid_for_vi", None)
    C.save_json(os.path.join(dst, "look.json"), look)
    open(os.path.join(dst, "sample", "SOURCES.txt"), "w", encoding="utf-8").write(
        "Ảnh mẫu của phong cách – mỗi dòng: tệp — tiêu đề — tác giả — giấy phép — URL\n"
        "Chỉ dùng ảnh bạn có quyền dùng (ảnh của bạn, hoặc ảnh giấy phép tự do như Wikimedia Commons CC0 / CC BY / CC BY-SA).\n")
    guide = os.path.join(LP.PUBLIC, "BUILD-A-STYLE.md") + "  (tiếng Việt: XAY-PHONG-CACH.md)"
    print(f"✓ khung phong cách «{lid}» ở {dst}")
    print(f"  chép từ «{base.get('id')}»: look.css, look.js, phông và {len(keep)} cảnh ({', '.join(s['id'] for s in keep)}) – ĐÂY LÀ KHUNG, chưa phải phong cách của bạn")
    if shared:
        print(f"  đồ nghề lấy từ kit, không chép: {', '.join(shared)} → dùng CK.ready / CK.fitBox / CK.fitLine / CK.parseNum / CK.countTo / CK.list / CK.times / CK.rng")
    print(f"Làm tiếp theo {guide}:")
    print("  1. viết 5 dòng đề bài mỹ thuật (thế giới đồ vật, một màu nhấn, hai phông, khoảnh khắc chữ ký, không được giống gì)")
    print("  2. đổi palette + phông trong look.json / look.css, bỏ ảnh mẫu vào sample/media/, ghi sample/SOURCES.txt")
    print("  3. thiết kế lại ba cảnh khung và viết thêm cho đủ vai câu –", f"`look.py check {lid}` nói còn thiếu gì")
    print(f"  4. `look.py posters {lid} --mid` → mở posters/_sheet.jpg và NHÌN → sửa → lặp lại; cuối cùng `--reel`, `--fx`")


def cmd_check(a):
    lk = get(a.id)
    err, warn = check_look(lk)
    for m in warn:
        print(f"  ! {m}")
    for m in err:
        print(f"  ✗ {m}")
    print(f"{lk['id']}: {'ĐẠT' if not err else f'{len(err)} lỗi'} ({len(lk.get('scenes', []))} cảnh, {len(warn)} cảnh báo)")
    sys.exit(1 if err else 0)


def main():
    ap = argparse.ArgumentParser(description="Phong cách theo ngành (looks/)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    sub.add_parser("catalog", help="viết looks/_kit/catalog.json – danh mục mọi phong cách (cả Studio) để bản Free báo «cần nâng cấp»").set_defaults(fn=cmd_catalog)
    p = sub.add_parser("pick")
    p.add_argument("brief")
    p.add_argument("--industry", help="ngành TikTok (vd business-services/real-estate-and-home-rentals)")
    p.add_argument("--alternates", type=int, default=2)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_pick)
    p = sub.add_parser("show")
    p.add_argument("id")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("posters")
    p.add_argument("id")
    p.add_argument("--only", help="chỉ các cảnh này (a,b,c)")
    p.add_argument("--seconds", default=3.6, help="giây mỗi cảnh (mặc định 3.6)")
    p.add_argument("--mid", action="store_true", help="thêm tờ ảnh giữa chuyển động (0,7 s)")
    p.add_argument("--reel", action="store_true", help="quay thêm phim các cảnh nối nhau (posters/_reel.mp4) để xem chuyển động và chuyển cảnh")
    p.add_argument("--fx", nargs="?", const="text", choices=["text", "accent"],
                   help="clip mẫu của từng HIỆU ỨNG CHỮ có tên trên một cảnh của phong cách (posters/_fx.mp4, _fx_mid.jpg); --fx accent = từng DẤU NHẤN (_fx-accent.mp4)")
    p.add_argument("--scene", help="--fx: dùng cảnh này làm nền (mặc định: cảnh chữ chiếm khung)")
    p.add_argument("--out", help="ghi ảnh / phim mẫu vào thư mục này thay vì looks/<id>/posters/ (thử nghiệm, so sánh trước / sau)")
    p.set_defaults(fn=cmd_posters)
    p = sub.add_parser("check")
    p.add_argument("id")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("fx")
    p.add_argument("id", nargs="?", help="phong cách (để biết hiệu ứng nào hợp và cảnh nào đổi được)")
    p.set_defaults(fn=cmd_fx)
    p = sub.add_parser("new", help="khung cho một phong cách tự xây trong $CUTKIT_HOME/looks/<id>/ (xem looks/BUILD-A-STYLE.md · tiếng Việt: looks/XAY-PHONG-CACH.md)")
    p.add_argument("id")
    p.add_argument("--name", help="tên tiếng Việt của phong cách")
    p.add_argument("--from", dest="frm", help="chép khung từ phong cách này (mặc định: phong cách trung tính)")
    p.set_defaults(fn=cmd_new)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
