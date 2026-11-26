"""lookpath – nơi các phong cách nằm: `$CUTKIT_HOME/looks/<id>/` (phong cách người dùng TỰ XÂY – `look.py new`),
`<pro>/looks/<id>/` (riêng) và `<kit>/looks/<id>/` (đi kèm bộ công cụ, cùng bộ dụng cụ `_kit`).

Cùng một id ở nhiều nơi thì bản của người dùng thắng, rồi tới bản riêng (pro). Engine chạy được khi không có pro/ (kbcore.pro_dir() → None).
"""
import os
import sys

from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.kb import kbcore as K  # noqa: E402

PUBLIC = os.path.join(C.ROOT, "looks")
KIT = os.path.join(PUBLIC, "_kit")
USER = os.path.join(C.HOME, "looks")          # phong cách người dùng tự xây – nằm ngoài bộ công cụ nên cập nhật Cutkit không đụng tới


def roots():
    """Thư mục chứa phong cách, ưu tiên trước → sau."""
    out = []
    if os.path.isdir(USER) and os.path.abspath(USER) != os.path.abspath(PUBLIC):
        out.append(USER)
    pro = K.pro_dir()
    if pro and os.path.isdir(os.path.join(pro, "looks")):
        out.append(os.path.join(pro, "looks"))
    from cutkit import ext                    # styles installed from packs (an add-on registers their folder)
    ext.load()
    out += [r for r in ext.STYLE_ROOTS if os.path.isdir(r) and r not in out]
    if os.path.isdir(PUBLIC):
        out.append(PUBLIC)
    return out


def look_dir(look_id):
    """→ thư mục của phong cách `look_id`, hoặc None."""
    if not look_id or str(look_id).startswith(("_", ".")) or "/" in str(look_id):
        return None
    for r in roots():
        d = os.path.join(r, str(look_id))
        if os.path.exists(os.path.join(d, "look.json")):
            if os.path.exists(os.path.join(d, SEALED)):          # encrypted pack: scenes are opened for this process only
                from cutkit import ext
                u = ext.unlock_style(d)
                if u:
                    UNLOCKED.add(os.path.abspath(u))
                    return u
                continue                                         # locked: a plain copy further down may still serve (trial styles)
            return d
    return None


SEALED = "sealed.bin"
UNLOCKED = set()          # style folders opened from an encrypted pack in this process (private temp folders)
_PRIVATE = []


def is_unlocked(style_dir):
    return bool(style_dir) and os.path.abspath(style_dir) in UNLOCKED


def private_dir(name):
    """A private (0700) temp folder for files made from a sealed style – the HyperFrames page of a render, its history.
    Removed when this process ends, so nothing readable of the style stays in the video folder (plan § 3.7)."""
    import atexit
    import shutil
    import tempfile
    d = tempfile.mkdtemp(prefix=f"cutkit-{name}-")
    if not _PRIVATE:
        atexit.register(lambda: [shutil.rmtree(x, ignore_errors=True) for x in _PRIVATE])
    _PRIVATE.append(d)
    return d


def is_sealed(look_id):
    """True when the style is installed from an encrypted pack (its scenes need the licence to open)."""
    found = False
    for r in roots():
        d = os.path.join(r, str(look_id))
        if os.path.exists(os.path.join(d, "look.json")):
            if not os.path.exists(os.path.join(d, SEALED)):
                return False                                     # a plain copy exists somewhere
            found = True
    return found


def kit_scenes():
    """Cảnh dùng chung cho mọi phong cách (looks/_kit/scenes.json) → [meta]."""
    p = os.path.join(KIT, "scenes.json")
    return list((C.load_json(p).get("scenes") or [])) if os.path.exists(p) else []


def scene_meta(look):
    """{id: meta} của một phong cách, gồm cả cảnh dùng chung (cảnh của phong cách che cảnh dùng chung cùng tên)."""
    out = {s["id"]: dict(s, _kit=True) for s in kit_scenes()}
    out.update({s["id"]: s for s in (look or {}).get("scenes", [])})
    return out


def all_dirs():
    """→ [(id, thư mục)] mọi phong cách đang có, xếp theo id (bản pro che bản công khai cùng id)."""
    seen = {}
    for r in roots():
        for name in sorted(os.listdir(r)):
            if name not in seen and not name.startswith(("_", ".")) and os.path.exists(os.path.join(r, name, "look.json")):
                seen[name] = os.path.join(r, name)
    return sorted(seen.items())


CATALOG = os.path.join(KIT, "catalog.json")   # mọi phong cách của Cutkit (cả Studio) – `look.py catalog` viết; bản Free giữ tệp này


def catalog():
    """{id: {name_vi, name_en, free}} – danh mục đầy đủ, kể cả phong cách không có trong bản đang chạy."""
    return (C.load_json(CATALOG).get("looks") or {}) if os.path.exists(CATALOG) else {}


def missing_note(look_id):
    """Câu báo khi không tìm thấy phong cách: phong cách Studio (bản này không có) → nói rõ cần nâng cấp."""
    if is_sealed(look_id):
        from cutkit import ext
        return ext.locked_note(look_id) or f"phong cách «{look_id}» cần kích hoạt Cutkit Studio trên máy này mới dùng được."
    c = catalog().get(str(look_id or ""))
    if c and not look_dir(look_id):
        name = c.get("name_vi") or look_id
        return (f"phong cách «{name}» ({look_id}) chỉ có trong Cutkit Studio – bản Cutkit đang dùng không có. "
                f"Báo người dùng: muốn dùng phong cách này thì cần nâng cấp lên Cutkit Studio; "
                f"hoặc chọn một phong cách có sẵn (look.py pick / look.py list).")
    return f"không có phong cách «{look_id}» – đang có: {', '.join(i for i, _ in all_dirs())}"


# ---------- dấu nhấn (film.json "fx": {"accent": …}) – cảnh nào nhận được (fx-library-plan bước 2.1) ----------
import re as _re  # noqa: E402

_EM = r"\.ck-em(?![\w-])"
_MARK = _re.compile(r"^\s*(background(?:-color|-image)?|border(?:-[a-z]+)*|box-shadow|text-decoration(?:-line)?|outline)\s*:\s*(.+?)\s*(?:!important)?\s*$")
_NOMARK = {"none", "transparent", "0", "inherit", "initial", "unset", "currentcolor"}


def _marks_body(body):
    for decl in body.split(";"):
        m = _MARK.match(decl)
        if m and m.group(2).strip().lower() not in _NOMARK and not m.group(2).strip().lower().startswith(("none", "0 0 0 0")):
            return True
    return False


def _css_marks(css):
    """[(selector, có vẽ dấu)] của các luật CSS nhắm vào .ck-em mà VẼ dấu (nền, viền, gạch, ::before…) – chỉ màu / kiểu chữ thì không tính."""
    out = []
    for sel, body in _re.findall(r"([^{}]+)\{([^{}]*)\}", _re.sub(r"/\*.*?\*/", "", css, flags=_re.S)):
        for one in sel.split(","):
            if _re.search(_EM, one) and (_marks_body(body) or _re.search(r"::?(before|after)", one)):
                out.append(one.strip())
    return out


def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _js_code(js):
    return _re.sub(r"/\*.*?\*/", "", _re.sub(r"(?m)//.*$", "", js), flags=_re.S)


def _js_owners(js):
    """Tên hàm của look.js có đụng tới .ck-em trong MÃ (không tính chú thích) – kể cả hàm gọi qua hàm khác."""
    code = _js_code(js)
    heads = [(m.start(), m.group(1) or m.group(2) or m.group(3), bool(m.group(1))) for m in _re.finditer(
        r"(?m)^\s{0,2}(?:\w+\.([\w$]+)\s*=\s*(?:function|\()|function\s+([\w$]+)\s*\(|(?:const|let|var)\s+([\w$]+)\s*=\s*(?:function|\())", code)]
    blocks = [(name, code[a:(heads[i + 1][0] if i + 1 < len(heads) else len(code))]) for i, (a, name, _) in enumerate(heads)]
    public = {name for _, name, pub in heads if pub}
    own = {n for n, b in blocks if _re.search(r"ck-em(?![\w-])", b)}
    for _ in range(4):
        more = {n for n, b in blocks if n not in own and any(_re.search(r"(?<![\w$])" + _re.escape(o) + r"\s*\(", b) for o in own)}
        if not more:
            break
        own |= more
    return own & public                          # cảnh chỉ gọi được hàm công khai (NS.tên) – hàm riêng truyền «quyền» qua hàm gọi nó


def accent_support(look, scene_id, txt=None):
    """→ (nhận được?, lý do). Mặc định: cảnh dựng chữ bằng CK.text. look.json "fx": {"accent": "all" | [cảnh]} ghi đè.
    Cảnh TỰ vẽ dấu lên .ck-em (CSS nền / viền / gạch, mã nhắm .ck-em, hàm look.js làm vậy) → cảnh thắng, hiệu ứng bị bỏ qua."""
    decl = ((look or {}).get("fx") or {}).get("accent")
    d = (look or {}).get("_dir") or ""
    if txt is None:
        p = os.path.join(d, "scenes", f"{scene_id}.html")
        if not os.path.exists(p):
            p = os.path.join(KIT, "scenes", f"{scene_id}.html")
        txt = _read(p) if os.path.exists(p) else ""
    if isinstance(decl, list):
        return (scene_id in decl, "" if scene_id in decl else "phong cách chỉ nhận dấu nhấn ở: " + ", ".join(decl))
    if decl != "all" and "CK.text(" not in txt:
        return False, "cảnh không dựng chữ bằng CK.text"
    code = "\n".join(_re.findall(r"<script[^>]*>(.*?)</script>", txt, flags=_re.S))
    css = "\n".join(_re.findall(r"<style[^>]*>(.*?)</style>", txt, flags=_re.S))
    if _css_marks(css) or _re.search(r"ck-em(?![\w-])", _js_code(code)):
        return False, "cảnh tự vẽ dấu riêng lên chữ nhấn"
    lcss = os.path.join(d, "look.css")
    for sel in (_css_marks(_read(lcss)) if os.path.exists(lcss) else []):
        scope = [c for c in _re.findall(r"\.([\w-]+)", sel) if not c.startswith("ck-")]   # lớp của phong cách (không tính lớp của kit)
        if all(_re.search(r"(?<![\w-])" + _re.escape(c) + r"(?![\w-])", txt) for c in scope):
            return False, f"phong cách tự vẽ dấu lên chữ nhấn ({sel})"
    ljs = os.path.join(d, "look.js")
    if os.path.exists(ljs):
        for name in sorted(_js_owners(_read(ljs))):
            if _re.search(r"\.\s*" + _re.escape(name) + r"\s*\(", _js_code(code)):
                return False, f"cảnh tự vẽ dấu riêng lên chữ nhấn ({name})"
    return True, ""


# ---------- thư viện hiệu ứng: tệp mã nhóm (looks/_kit/fx/*.js) và ảnh / đặt xuống (fx-library-plan bước 2) ----------
FX_DIR = os.path.join(KIT, "fx")
# thứ tự nạp CỐ ĐỊNH (sau kit.js, trước look.js của phong cách): đồ nghề chữ → chuyển cảnh → ảnh → đặt xuống → số liệu
# → chữ mới (new-text: cần CK.data của data.js) → cảnh mới (new-scene: cần CK.fxPhoto của photo.js, CK.wipe).
# Tệp lạ trong fx/ (nhóm mới) nạp sau, xếp theo tên. Mỗi tệp chỉ THÊM vào CK (không ghi đè khoá đã có).
FX_ORDER = ("text", "transition", "photo", "landing", "data", "new-text", "new-scene")
# hiệu ứng đặt xuống đi được lên «tấm ảnh» của cảnh khi cảnh không có [data-land] (khớp PHOTO_OK trong fx/landing.js)
LAND_ON_PHOTO = ("nem-anh", "ghim", "truot-vao")


def fx_files(ext=".js"):
    """→ [tên tệp] trong looks/_kit/fx/ theo thứ tự nạp cố định (FX_ORDER, rồi các tệp khác theo tên)."""
    if not os.path.isdir(FX_DIR):
        return []
    have = sorted(f for f in os.listdir(FX_DIR) if f.endswith(ext) and not f.startswith((".", "_")))
    first = [g + ext for g in FX_ORDER if g + ext in have]
    return first + [f for f in have if f not in first]


def land_energy(entry, opts):
    """Năng lượng THẬT của một hiệu ứng đặt xuống theo tuỳ chọn – bản Python của CK.landEnergy (fx/landing.js):
    dong-dau + shake / truot-vao + brake = 3 (rung, phanh), dan-nhan + hang = 2 (treo đung đưa), còn lại = mức trong fx.json."""
    o, lid = opts or {}, (entry or {}).get("id")
    if lid == "dong-dau" and o.get("shake"):
        return 3
    if lid == "truot-vao" and o.get("brake"):
        return 3
    if lid == "dan-nhan":
        return 2 if o.get("hang") else 1
    return int((entry or {}).get("energy", 1))


# hiệu ứng chữ cần từ thay thế (film.json "fx": {"text": id, "alt": "a|b"} → biến cảnh fxAlt, fx/new-text.js)
FX_NEEDS_ALT = ("cuon-tu", "go-sua")


def fx_alt(val):
    """"alt" của "fx" – chuỗi «a|b» hoặc danh sách → chuỗi «a|b» (bỏ ô trống); không có → ""."""
    if isinstance(val, (list, tuple)):
        parts = [str(x) for x in val]
    elif isinstance(val, str):
        parts = val.split("|")
    else:
        return ""
    return "|".join(p.strip() for p in parts if p.strip())


def fx_req(val):
    """Giá trị trong film.json "fx": {loại: …} – chuỗi id, hoặc {"id": …, tuỳ chọn…} → (id, {tuỳ chọn})."""
    if isinstance(val, dict):
        return str(val.get("id") or ""), {k: v for k, v in val.items() if k != "id"}
    return str(val or ""), {}


class _Slots:
    """Đọc markup của cảnh: mỗi ô ảnh (data-slot) → lớp / id của các tổ tiên (trong .ck-stage) và của các anh em cạnh ô."""
    def __init__(self, txt):
        from html.parser import HTMLParser
        VOID = {"img", "br", "hr", "input", "meta", "link", "source", "path", "circle", "rect", "line", "polyline", "polygon", "ellipse", "use", "stop"}
        st, out, kids = [], [], {0: []}
        me = self

        class P(HTMLParser):
            def handle_starttag(self, tag, attrs, closed=False):
                a = dict(attrs)
                node = {"tag": tag, "cls": (a.get("class") or "").split(), "id": a.get("id") or "", "slot": a.get("data-slot"),
                        "land": "data-land" in a, "ign": "data-layout-ignore" in a, "kids": []}
                (st[-1]["kids"] if st else kids[0]).append(node)
                node["up"] = list(st)
                if node["slot"] is not None:
                    out.append(node)
                if not closed and tag not in VOID:
                    st.append(node)

            def handle_startendtag(self, tag, attrs):
                self.handle_starttag(tag, attrs, closed=True)

            def handle_endtag(self, tag):
                for i in range(len(st) - 1, -1, -1):
                    if st[i]["tag"] == tag:
                        del st[i:]
                        break
        body = _re.sub(r"<(script|style)[^>]*>.*?</\1>", "", txt, flags=_re.S)
        try:
            P().feed(body)
        except Exception:  # noqa: BLE001 – markup lạ: coi như không đọc được ô nào
            out = []
        me.slots, me.land = out, bool(_re.search(r"\bdata-land\b", body))

    @staticmethod
    def names(node):
        """Tên chọn được (lớp không thuộc kit, id) của tổ tiên trong sân khấu + anh em trang trí cạnh ô (data-layout-ignore: tấm che, màn tối…)."""
        n, chain = set(), []
        for u in reversed(node["up"]):
            if "ck-stage" in u["cls"] or u["id"] == "root":
                break
            chain.append(u)
        sib = [k for k in (node["up"][-1]["kids"] if node["up"] else []) if k is not node and k["ign"] and k["tag"] != "svg"]   # tấm che / màn tối cạnh ô
        for u in chain + [node] + sib:
            n |= {"." + c for c in u["cls"] if not c.startswith("ck-")}
            if u["id"] and u["id"] != "root":
                n.add("#" + u["id"])
        return n


_PHOTO_CODE = r"ck-(?:photo|cam|img|vid)(?![\w-])|data-slot"
_TWEEN = _re.compile(r"(?:\b(?:tl|gsap)\.(?:fromTo|to|set|from)\(|\b(?:CK|[A-Z]{1,3})\.[a-zA-Z]+\(\s*(?:s\.)?tl\s*,)\s*")


def _photo_js_owners(js):
    """Hàm công khai của look.js có đụng ô ảnh (.ck-photo / .ck-cam / .ck-img) trong MÃ – như _js_owners của dấu nhấn."""
    code = _js_code(js)
    heads = [(m.start(), m.group(1)) for m in _re.finditer(r"(?m)^\s{0,2}\w+\.([\w$]+)\s*=\s*(?:function|\()", code)]
    blocks = [(name, code[a:(heads[i + 1][0] if i + 1 < len(heads) else len(code))]) for i, (a, name) in enumerate(heads)]
    return {n for n, b in blocks if _re.search(_PHOTO_CODE, b) and _re.search(r"fromTo|\.to\(|clipPath|opacity", b)}


def own_media(look):
    """Phong cách thay hẳn CK.media (máy quay riêng, vd pixel đi theo nấc) → nó tự lo mọi ô ảnh: hiệu ứng ảnh / đặt xuống không áp."""
    p = os.path.join((look or {}).get("_dir") or "", "look.js")
    return os.path.exists(p) and _re.search(r"\bCK\.media\s*=(?!=)", _js_code(_read(p))) is not None


def _scene_txt(look, scene_id, txt):
    if txt is not None:
        return txt
    d = (look or {}).get("_dir") or ""
    p = os.path.join(d, "scenes", f"{scene_id}.html")
    if not os.path.exists(p):
        p = os.path.join(KIT, "scenes", f"{scene_id}.html")
    return _read(p) if os.path.exists(p) else ""


def _free_slots(look, txt):
    """→ (ô ảnh, ô cảnh KHÔNG tự diễn hoạt, lý do khi không còn ô nào). Cảnh thắng khi mã của nó tween ô ảnh, khung bao ô,
    tấm che / màn tối cạnh ô, hoặc gọi hàm look.js làm vậy. Đoán từ mã (như dấu nhấn); lúc dựng CK.applyPhotoFx còn tự bỏ qua ô bị tween."""
    sl = _Slots(txt)
    if not sl.slots:
        return [], [], "cảnh không có ô ảnh"
    code = _js_code("\n".join(_re.findall(r"<script[^>]*>(.*?)</script>", txt, flags=_re.S)))
    if _re.search(_PHOTO_CODE, code):
        return sl.slots, [], "cảnh tự diễn hoạt ô ảnh của nó"
    ljs = os.path.join((look or {}).get("_dir") or "", "look.js")
    if os.path.exists(ljs):
        for name in sorted(_photo_js_owners(_read(ljs))):
            if _re.search(r"\.\s*" + _re.escape(name) + r"\s*\(", code):
                return sl.slots, [], f"cảnh tự diễn hoạt ô ảnh ({name})"
    var_sel = {}
    for m in _re.finditer(r"([\w$]+)\s*=\s*(?:s\.\$\$?|[\w$.]*querySelector(?:All)?)\(\s*[\"']([^\"']+)[\"']\s*\)", code):
        var_sel.setdefault(m.group(1), set()).add(m.group(2))
    targets = []
    for m in _TWEEN.finditer(code):
        tail = code[m.end():m.end() + 160]
        lit = _re.match(r"(?:s\.\$\$?|[\w$.]*querySelector(?:All)?)\(\s*[\"']([^\"']+)[\"']", tail)
        if lit:
            targets.append(lit.group(1))
            continue
        v = _re.match(r"\[?\s*([\w$]+)", tail)
        if v and v.group(1) in var_sel:
            targets += sorted(var_sel[v.group(1)])
    free = []
    for node in sl.slots:
        nm = _Slots.names(node)
        hit = any(any(_re.search(_re.escape(x) + r"(?![\w-])", t) for x in nm) for t in targets)
        if not hit:
            free.append(node)
    return sl.slots, free, ("" if free else "cảnh tự diễn hoạt ô ảnh của nó")


def photo_support(look, scene_id, txt=None):
    """→ (nhận được?, lý do) cho film.json "fx": {"photo": …}. look.json "fx": {"photo": "all" | [cảnh]} ghi đè.
    Không nhận: cảnh không có ô ảnh; phong cách tự lo ảnh (CK.media riêng – pixel); cảnh khai data-ck-own-photos; cảnh tự diễn hoạt ô ảnh."""
    decl = ((look or {}).get("fx") or {}).get("photo")
    if isinstance(decl, list):
        return (scene_id in decl, "" if scene_id in decl else "phong cách chỉ nhận hiệu ứng ảnh ở: " + ", ".join(decl))
    txt = _scene_txt(look, scene_id, txt)
    slots, free, why = _free_slots(look, txt)
    if not slots:
        return False, why
    if own_media(look):
        return False, "phong cách tự lo chuyển động ảnh (CK.media riêng)"
    if "data-ck-own-photos" in txt:
        return False, "cảnh tự lo ảnh của nó (data-ck-own-photos)"
    if decl == "all":
        return True, ""
    return (True, "") if free else (False, why)


def land_support(look, scene_id, land_id, txt=None):
    """→ (nhận được?, lý do) cho film.json "fx": {"land": …}. Đích: phần tử [data-land] của cảnh; không có thì «tấm ảnh» không
    phủ khung (chỉ nem-anh / ghim / truot-vao). look.json "fx": {"land": "all" | [cảnh]} ghi đè. Cảnh tự diễn hoạt ảnh của nó thì cảnh thắng."""
    decl = ((look or {}).get("fx") or {}).get("land")
    if isinstance(decl, list):
        return (scene_id in decl, "" if scene_id in decl else "phong cách chỉ nhận hiệu ứng đặt xuống ở: " + ", ".join(decl))
    txt = _scene_txt(look, scene_id, txt)
    if _Slots(txt).land:
        return True, ""
    if land_id not in LAND_ON_PHOTO:
        return False, "cảnh không có nhãn / tem nào đánh dấu data-land để đặt xuống"
    if own_media(look):
        return False, "phong cách tự lo chuyển động ảnh (CK.media riêng)"
    if "data-ck-own-photos" in txt:
        return False, "cảnh tự lo ảnh của nó (data-ck-own-photos)"
    slots, free, why = _free_slots(look, txt)
    if not slots:
        return False, "cảnh không có ô ảnh hay data-land để đặt xuống"
    cards = [n for n in free if "ck-full" not in n["cls"]]
    if decl == "all" and any("ck-full" not in n["cls"] for n in slots):
        return True, ""
    if not cards:
        return False, ("ảnh của cảnh phủ kín khung – không có tấm ảnh nào để đặt xuống" if free else why)
    return True, ""
