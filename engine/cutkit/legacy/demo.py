"""demo – dựng video demo trung tính cho mọi thành phần trong catalog/components.json (RULES #7).

Mỗi thành phần × engine/style hỗ trợ → một plan.json tối thiểu (3–6 s) chỉ có thành phần đó, trên cảnh quay mẫu
(demo-assets/) và thương hiệu mẫu (brands/_demo/) – không bao giờ dùng cảnh/logo/chữ của khách.
Kết quả: catalog/demos/<key>__<engine>[-<style>]__<lang>.mp4 + .jpg (ảnh đại diện) + catalog/demos/index.json (danh sách phẳng
`demos`: key, engine, style, lang, file, poster, duration, width, height, fps – cho trang tài liệu).

Đa ngôn ngữ (RULES #8): mọi chữ mẫu (hook, tiêu đề, phụ đề, chú thích, nhãn số liệu, thẻ, tên người nói, khẩu hiệu,
khung kết, chữ trên logo và nhãn liên hệ của thương hiệu mẫu) nằm trong MỘT bảng catalog/demo-text.json theo ngôn ngữ;
components.json chỉ tham chiếu "$<khóa>". --lang en|vi|all (mặc định all). Bản en dùng brands/_demo/brand.en.json
(logo.en.png) và cảnh mẫu demo-assets/<x>_<v|h>_en.mp4 (nhãn "SCENE A"…); bản vi giữ nguyên brand.json và cảnh gốc.
Plan và thư mục dựng tạm: catalog/.build/<tên demo>/.

  remotion    : node templates/doc-concrete-short/render.mjs plan.json out.mp4 --no-bgm
  "template"  : thành phần có trường `template` (vd. "brand-film-wide") dựng bằng mẫu đó; mẫu có render.mjs →
                node templates/<template>/render.mjs plan.json out.mp4 --no-bgm, không có → render.py

Bỏ qua demo đã mới (dấu vân tay = plan + mã nguồn mẫu + cảnh mẫu + brand). Demo không có tiếng: lời đọc là
mốc giả lập (`words`) chỉ để chạy phụ đề/overlay.

Ví dụ:
  .venv/bin/python -I scripts/demo.py                       # dựng mọi demo còn thiếu/cũ
  .venv/bin/python -I scripts/demo.py --only hook
  .venv/bin/python -I scripts/demo.py --lang en --jobs 2    # chỉ bản tiếng Anh
  .venv/bin/python -I scripts/demo.py --list                # liệt kê, không dựng
  .venv/bin/python -I scripts/demo.py --force --jobs 2
  .venv/bin/python -I scripts/demo.py --sheet               # chỉ ghép contact sheet các ảnh đại diện
  .venv/bin/python -I scripts/demo.py --index               # chỉ ghi lại index.json (+ video đặt cạnh nhau)
"""
import argparse
import concurrent.futures as cf
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time

from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.core import demo_assets as DA  # noqa: E402

CAT = os.path.join(C.ROOT, "catalog")
OUT = os.path.join(CAT, "demos")
BUILD = os.path.join(CAT, ".build")
BRAND_REL = {"vi": "brands/_demo/brand.json", "en": "brands/_demo/brand.en.json"}
LANGS = ("en", "vi")
TEXT = C.load_json(os.path.join(CAT, "demo-text.json"))
PY = os.path.join(C.ROOT, ".venv", "bin", "python")
TEMPLATES = {"remotion": "doc-concrete-short"}
LOCK = threading.Lock()


# ---------------------------------------------------------------- dữ liệu
def deep_merge(a, b):
    """b ghi đè a; dict gộp sâu, list/giá trị thay hẳn."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = dict(a)
        for k, v in b.items():
            out[k] = deep_merge(a.get(k), v) if k in a else copy.deepcopy(v)
        return out
    return copy.deepcopy(b)


def T(lang, key):
    """Chuỗi mẫu theo ngôn ngữ (bảng catalog/demo-text.json)."""
    tab = TEXT[lang]
    if key not in tab:
        C.die(f"demo-text.json thiếu khóa «{key}» cho {lang}")
    return copy.deepcopy(tab[key])


def localize(obj, lang):
    """Thay mọi chuỗi "$<khóa>" bằng chữ mẫu của ngôn ngữ `lang` (đệ quy)."""
    if isinstance(obj, dict):
        return {k: localize(v, lang) for k, v in obj.items()}
    if isinstance(obj, list):
        return [localize(v, lang) for v in obj]
    if isinstance(obj, str) and obj.startswith("$") and len(obj) > 1:
        return T(lang, obj[1:])
    return obj


def syllable_dur(w):
    n = len(w.strip(".,;:!?…*"))
    return 0.16 + 0.025 * min(n, 7)


def speech(sample):
    """Câu mẫu → words + captionGroups giả lập (mỗi âm tiết ~0,2–0,33 s, nghỉ ngắn sau dấu phẩy, dài sau dấu chấm)."""
    t = float(sample.get("start", 0.3))
    words, groups = [], []
    for g in sample["groups"]:
        emph = g.startswith("*") and g.endswith("*")
        text = g.strip("*")
        i0 = len(words)
        s0 = t
        for w in text.split():
            d = syllable_dur(w)
            words.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)})
            t += d + 0.05
        e = words[-1]["e"]
        groups.append({"text": text, "s": round(s0, 3), "e": e, "emph": emph, "i": [i0, len(words)]})
        t += 0.28 if text.endswith((".", "?", "!")) else 0.14 if text.endswith(",") else 0.04
    return words, groups


def demo_name(key, engine, style, lang):
    return f"{key}__{engine}" + (f"-{style}" if style else "") + f"__{lang}"


def make_plan(cat, comp, engine, style, work, lang):
    frag = localize(deep_merge(comp["fragment"], (comp.get("overrides") or {}).get(engine, {})), lang)
    fmt = frag.get("format") or {"w": 1080, "h": 1920, "fps": 30}
    tag = "h" if fmt["w"] > fmt["h"] else "v"
    name = demo_name(comp["key"], engine, style, lang)
    plan = {
        "version": 1,
        "slug": name,
        "engine": engine,
        "template": comp.get("template") or TEMPLATES[engine],
        "format": fmt,
        "duration": frag["duration"],
        "brand": BRAND_REL[lang],
        "audio": {"voice": [], "music": None, "sfx": []},
        "words": [],
        "captionGroups": [],
        "sections": frag.get("sections", []),
        "shots": [],
        "overlays": copy.deepcopy(frag.get("overlays", [])),
        "locale": "en-US" if lang == "en" else "vi-VN",     # VIS-09 (danh từ trước số thứ tự) + định dạng số theo ngôn ngữ
        "_demo": {"component": comp["key"], "lang": lang, "note": "demo trung tính (RULES #7) – sinh bởi scripts/demo.py, đừng sửa tay"},
    }
    if style:
        plan["style"] = style
    if frag.get("speech"):
        plan["words"], plan["captionGroups"] = speech(localize(cat["samples"][frag["speech"]], lang))
    for s in frag.get("shots", []):
        s = dict(s)
        src = s["src"]
        if src.startswith("@"):
            src = os.path.relpath(DA.clip_path(src[1:], tag, lang), work)
        s["src"] = src
        s.setdefault("transitionIn", "cut")
        s.setdefault("keepAudio", False)
        plan["shots"].append(s)
    return plan


# ---------------------------------------------------------------- dấu vân tay
_FP = {}


def tree_hash(paths, exts):
    h = hashlib.sha1()
    for base in paths:
        if os.path.isfile(base):
            files = [base]
        else:
            files = sorted(os.path.join(d, f) for d, ds, fs in os.walk(base) if "node_modules" not in d and "__pycache__" not in d
                           for f in fs if os.path.splitext(f)[1] in exts)
        for f in files:
            h.update(os.path.relpath(f, C.ROOT).encode())
            with open(f, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


def env_fingerprint(engine, lang, template=None):
    template = template or TEMPLATES[engine]
    if (template, lang) not in _FP:
        tdir = os.path.join(C.ROOT, "templates", template)
        if os.path.exists(os.path.join(tdir, "render.mjs")):
            t = tree_hash([os.path.join(tdir, "src"), os.path.join(tdir, "render.mjs"), os.path.join(tdir, "package-lock.json")],
                          {".ts", ".tsx", ".mjs", ".json", ".css"})
        else:
            t = tree_hash([os.path.join(tdir, "compositions"), os.path.join(tdir, "lib"), os.path.join(tdir, "build.py"),
                           os.path.join(C.ROOT, "engine", "cutkit", "pipeline", "render.py")], {".html", ".js", ".py", ".css"})
        bj = os.path.join(C.ROOT, BRAND_REL[lang])
        logo = C.load_json(bj).get("logo", "logo.png")
        bd = os.path.dirname(bj)
        b = tree_hash([bj, os.path.join(bd, logo), os.path.join(bd, "logo-mark.png"), os.path.join(bd, "fonts")], {".ttf"})
        _FP[(template, lang)] = hashlib.sha1((t + b).encode()).hexdigest()
    return _FP[(template, lang)]


def fingerprint(plan, work):
    """plan + mã nguồn mẫu + brand mẫu + đúng những cảnh mẫu plan dùng (đổi một cảnh chỉ dựng lại demo dùng nó)."""
    srcs = sorted({os.path.normpath(os.path.join(work, s["src"])) for s in plan["shots"]})
    return hashlib.sha1((json.dumps(plan, sort_keys=True, ensure_ascii=False) + env_fingerprint(plan["engine"], plan["_demo"]["lang"], plan.get("template")) +
                         tree_hash(srcs, set())).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- dựng
def log(msg):
    with LOCK:
        C.info(msg)


def check_one(job):
    """HyperFrames: dựng + `hyperframes check` (không render) – bắt lỗi tương phản/bố cục nhanh."""
    cat, comp, engine, style, lang = job
    name = demo_name(comp["key"], engine, style, lang)
    work = os.path.join(BUILD, name)
    os.makedirs(work, exist_ok=True)
    plan_path = os.path.join(work, "plan.json")
    C.save_json(plan_path, make_plan(cat, comp, engine, style, work, lang))
    if engine != "hyperframes":
        return {"name": name, "status": "fresh", "secs": 0.0}
    t0 = time.time()
    r = subprocess.run(C.step_cmd("render", plan_path, "--check-only"), cwd=C.ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    errs = [ln.strip() for ln in r.stdout.splitlines() if "error]" in ln or "✗" in ln]
    return {"name": name, "status": "rendered" if r.returncode == 0 else "failed", "secs": time.time() - t0,
            "warnings": errs, "log": plan_path, "tail": "\n".join(errs)[-900:]}


def render_one(job, force=False):
    cat, comp, engine, style, lang = job
    name = demo_name(comp["key"], engine, style, lang)
    work = os.path.join(BUILD, name)
    os.makedirs(work, exist_ok=True)
    plan = make_plan(cat, comp, engine, style, work, lang)
    plan_path = os.path.join(work, "plan.json")
    C.save_json(plan_path, plan)
    mp4, jpg, stamp = (os.path.join(OUT, f"{name}{e}") for e in (".mp4", ".jpg", ".fp"))
    fp = fingerprint(plan, work)
    if not force and os.path.exists(mp4) and os.path.exists(jpg) and os.path.exists(stamp) and open(stamp).read().strip() == fp:
        return {"name": name, "status": "fresh", "secs": 0.0}
    t0 = time.time()
    logf = os.path.join(work, "render.log")
    with open(logf, "w", encoding="utf-8") as lf:
        mjs = os.path.join(C.ROOT, "templates", plan["template"], "render.mjs")
        if os.path.exists(mjs):  # dispatch by the template's own render.mjs (Remotion contract)
            tmp = os.path.join(work, "render", f"{name}.mp4")
            os.makedirs(os.path.dirname(tmp), exist_ok=True)
            cmd = ["node", mjs, plan_path, tmp, "--no-bgm"]
        else:
            tmp = os.path.join(work, "render", f"{name}.mp4")
            cmd = C.step_cmd("render", plan_path)
        r = subprocess.run(cmd, cwd=C.ROOT, stdout=lf, stderr=subprocess.STDOUT)
    if r.returncode != 0 or not os.path.exists(tmp):
        tail = open(logf, encoding="utf-8", errors="replace").read()[-1500:]
        return {"name": name, "status": "failed", "secs": time.time() - t0, "log": logf, "tail": tail}
    os.makedirs(OUT, exist_ok=True)
    # bản giao: H.264 yuv420p faststart, không tiếng (demo câm)
    C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", tmp, "-an", "-c:v", "libx264", "-threads", "2", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4])
    pt = float(((comp.get("overrides") or {}).get(engine) or {}).get("poster", comp.get("poster", plan["duration"] * 0.6)))
    C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{pt:.3f}", "-i", mp4, "-frames:v", "1",
           "-vf", "scale='if(gt(iw,ih),1280,720)':-2", "-q:v", "3", jpg])
    with open(stamp, "w") as f:
        f.write(fp + "\n")
    warns = [ln.strip() for ln in open(logf, encoding="utf-8", errors="replace") if ln.strip().startswith(("⚠", "CẢNH BÁO", "! ", "  CẢNH BÁO"))]
    return {"name": name, "status": "rendered", "secs": time.time() - t0, "warnings": warns}


def jobs_for(cat, only=None, engine=None, langs=LANGS):
    out = []
    for lang in langs:
        for comp in cat["components"]:
            if only and comp["key"] not in only:
                continue
            if comp.get("demo") == "deferred" and not only:
                continue        # demo renders wait for the user
            for eng, styles in comp["engines"].items():
                if engine and eng != engine:
                    continue
                for st in styles:
                    out.append((cat, comp, eng, st, lang))
    return out


SBS_STYLE = "all"      # <key>__<engine>-all.mp4 = các phong cách đặt cạnh nhau (thành phần có "sideBySide": true)


def side_by_side(cat, comp, lang, engine="hyperframes"):
    """Ghép các demo cùng plan khác phong cách thành một video đặt cạnh nhau, có nhãn tên phong cách dưới mỗi cột."""
    from PIL import Image, ImageDraw, ImageFont
    styles = [s for s in comp["engines"].get(engine, []) if s]
    srcs = [os.path.join(OUT, demo_name(comp["key"], engine, s, lang) + ".mp4") for s in styles]
    if len(srcs) < 2 or not all(os.path.exists(s) for s in srcs):
        return None
    name = demo_name(comp["key"], engine, SBS_STYLE, lang)
    mp4, jpg, stamp = (os.path.join(OUT, f"{name}{e}") for e in (".mp4", ".jpg", ".fp"))
    fp = hashlib.sha1("".join(open(s[:-4] + ".fp").read().strip() if os.path.exists(s[:-4] + ".fp") else s for s in srcs).encode()
                      ).hexdigest()[:16] + "-sbs1"
    if os.path.exists(mp4) and os.path.exists(jpg) and os.path.exists(stamp) and open(stamp).read().strip() == fp:
        return name
    cw, ch, gap, band = 540, 960, 12, 84
    W = len(srcs) * cw + (len(srcs) - 1) * gap
    lab = Image.new("RGB", (W, band), (18, 20, 24))
    d = ImageDraw.Draw(lab)
    fnt = ImageFont.truetype(os.path.join(DA.BRAND, "fonts", DA.XBOLD), 30)
    for i, s in enumerate(styles):
        t = TEXT[lang].get(f"style.{s}", s.upper())
        b = fnt.getbbox(t)
        d.text((i * (cw + gap) + (cw - (b[2] - b[0])) / 2 - b[0], (band - (b[3] - b[1])) / 2 - b[1]), t, font=fnt, fill=(235, 235, 235))
    os.makedirs(os.path.join(BUILD, name), exist_ok=True)
    labp = os.path.join(BUILD, name, "labels.png")
    lab.save(labp)
    inputs = [x for s in srcs for x in ("-i", s)] + ["-i", labp]
    n = len(srcs)
    fc = "".join(f"[{i}]scale={cw}:{ch},pad={cw + (gap if i < n - 1 else 0)}:{ch}:0:0:color=0x121418[c{i}];" for i in range(n))
    fc += "".join(f"[c{i}]" for i in range(n)) + f"hstack={n}[row];[row]pad={W}:{ch + band}:0:0:color=0x121418[p];[p][{n}]overlay=0:{ch}[v]"
    C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-an",
           "-c:v", "libx264", "-threads", "2", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4])
    pt = float(((comp.get("overrides") or {}).get(engine) or {}).get("poster", comp.get("poster", 1.0)))
    C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{pt:.3f}", "-i", mp4, "-frames:v", "1",
           "-vf", "scale=1280:-2", "-q:v", "3", jpg])
    with open(stamp, "w") as f:
        f.write(fp + "\n")
    return name


def probe_video(path):
    p = C.ffprobe(path)
    v = next(s for s in p["streams"] if s.get("codec_type") == "video")
    num, den = (v.get("r_frame_rate") or "30/1").split("/")
    return {"duration": round(float(p["format"]["duration"]), 3), "width": int(v["width"]), "height": int(v["height"]),
            "fps": round(float(num) / float(den or 1), 3)}


def write_index(cat):
    """catalog/demos/index.json cho trang tài liệu: `demos` = danh sách phẳng mọi video demo (đường dẫn tương đối
    với chính thư mục catalog/demos/), mỗi dòng có `lang` (en|vi); `components` = thông tin từng thành phần (demos theo
    từng ngôn ngữ), `notDemoed` = cặp không có demo + lý do."""
    items, flat = [], []
    for comp in cat["components"]:
        demos = []
        variants = [(eng, st) for eng, styles in comp["engines"].items() for st in styles]
        if comp.get("sideBySide"):
            variants += [(eng, SBS_STYLE) for eng, styles in comp["engines"].items() if len(styles) > 1]
        for lang in LANGS:
            for eng, st in variants:
                name = demo_name(comp["key"], eng, st, lang)
                mp4, jpg = os.path.join(OUT, f"{name}.mp4"), os.path.join(OUT, f"{name}.jpg")
                if not os.path.exists(mp4):
                    continue
                info = probe_video(mp4)
                row = {"key": comp["key"], "engine": eng, "style": st, "lang": lang, "file": f"{name}.mp4",
                       "poster": f"{name}.jpg" if os.path.exists(jpg) else None, **info}
                if st == SBS_STYLE:
                    row["variant"] = "side-by-side"
                    row["styles"] = [s for s in comp["engines"][eng] if s]
                flat.append({"name": comp.get("name"), "group": comp.get("group"), **row})
                demos.append({k: row[k] for k in ("engine", "style", "lang", "file", "poster", "duration", "width", "height")})
        items.append({k: comp.get(k) for k in ("key", "name", "group", "use", "say", "notes")} | {"engines": comp["engines"], "demos": demos})
    C.save_json(os.path.join(OUT, "index.json"), {
        "_note": "sinh bởi scripts/demo.py từ catalog/components.json + catalog/demo-text.json – đừng sửa tay. file/poster tương đối "
                 "với thư mục chứa index.json. style null = engine không có phong cách (Remotion); style \"all\" = các phong cách "
                 "đặt cạnh nhau. lang = ngôn ngữ chữ trong video (RULES #8).",
        "version": 3,
        "langs": list(LANGS),
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "count": len(flat),
        "countByLang": {lg: sum(1 for r in flat if r["lang"] == lg) for lg in LANGS},
        "demos": flat,
        "components": items,
        "notDemoed": cat.get("notDemoed", [])})


def contact_sheet(path, cols=8, lang=None):
    """Ghép mọi ảnh đại diện (dọc) thành một tấm để duyệt bằng mắt; ảnh ngang xếp riêng ở cuối. lang: chỉ bản ngôn ngữ đó."""
    from PIL import Image, ImageDraw, ImageFont
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".jpg") and not f.startswith("_") and (not lang or f.endswith(f"__{lang}.jpg")))
    if not files:
        return None
    tw, th = 270, 480
    ims = []
    for f in files:
        im = Image.open(os.path.join(OUT, f)).convert("RGB")
        im.thumbnail((tw, th) if im.height > im.width else (tw * 2 + 8, th // 2 + 60))
        ims.append((f[:-4], im))
    fnt = ImageFont.truetype(os.path.join(DA.BRAND, "fonts", DA.MED), 15)
    W = cols * (tw + 8) + 8
    place = []
    x, y, rowh = 8, 8, 0
    for name, im in ims:
        if x + im.width + 8 > W:
            x, y = 8, y + rowh + 30
            rowh = 0
        place.append((name, im, x, y))
        x += im.width + 8
        rowh = max(rowh, im.height)
    H = y + rowh + 38
    sheet = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    for name, im, x, y in place:
        sheet.paste(im, (x, y))
        d.text((x, y + im.height + 4), name.replace("__", " · "), font=fnt, fill=(220, 220, 220))
    sheet.save(path, quality=88)
    return path


def sheets(langs):
    return [contact_sheet(os.path.join(OUT, f"_sheet_{lg}.jpg"), lang=lg) for lg in langs]


def main():
    ap = argparse.ArgumentParser(description="Dựng video demo trung tính cho từng thành phần trong catalog/components.json")
    ap.add_argument("--only", action="append", help="chỉ thành phần này (lặp lại được, hoặc 'a,b')")
    ap.add_argument("--engine", choices=list(TEMPLATES), help="chỉ engine này")
    ap.add_argument("--lang", choices=[*LANGS, "all"], default="all", help="ngôn ngữ chữ trong demo: en | vi | all (mặc định all, RULES #8)")
    ap.add_argument("--force", action="store_true", help="dựng lại dù đã mới")
    ap.add_argument("--jobs", type=int, default=1, help="số demo dựng song song (mặc định 1)")
    ap.add_argument("--list", action="store_true", help="liệt kê demo, không dựng")
    ap.add_argument("--sheet", action="store_true", help="chỉ ghép contact sheet catalog/demos/_sheet_<lang>.jpg")
    ap.add_argument("--index", action="store_true", help="chỉ ghép video đặt cạnh nhau + ghi lại catalog/demos/index.json, không dựng")
    ap.add_argument("--check-only", action="store_true", help="HyperFrames: chỉ dựng + hyperframes check, không render")
    ap.add_argument("--assets", action="store_true", help="dựng lại thương hiệu mẫu + cảnh mẫu trước")
    ap.add_argument("--pause", type=float, default=0, help="nghỉ N giây sau mỗi demo cho máy nguội (RULES #10)")
    a = ap.parse_args()

    cat = C.load_json(os.path.join(CAT, "components.json"))
    langs = LANGS if a.lang == "all" else (a.lang,)
    only = {x for o in (a.only or []) for x in o.split(",") if x} or None
    if only:
        unknown = only - {c["key"] for c in cat["components"]}
        if unknown:
            C.die(f"không có thành phần: {', '.join(sorted(unknown))}")
    if a.sheet:
        for p in sheets(langs):
            C.info(p or "chưa có ảnh")
        return
    if a.index:
        for lang in langs:
            for comp in cat["components"]:
                if comp.get("sideBySide") and (not only or comp["key"] in only):
                    C.info(f"  ⧉ {side_by_side(cat, comp, lang) or comp['key'] + f' ({lang}): thiếu demo phong cách'}")
        write_index(cat)
        C.info(os.path.join(OUT, "index.json"))
        return
    jobs = jobs_for(cat, only, a.engine, langs)
    if a.list:
        for _, comp, eng, st, lang in jobs:
            C.info(demo_name(comp["key"], eng, st, lang))
        C.info(f"{len(jobs)} demo")
        return
    DA.ensure(a.assets)
    t0 = time.time()
    res = []
    C.info(f"{len(jobs)} demo …")
    with cf.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        futs = {ex.submit(check_one, j) if a.check_only else ex.submit(render_one, j, a.force): j for j in jobs}
        for fu in cf.as_completed(futs):
            r = fu.result()
            res.append(r)
            if a.pause and r["status"] == "rendered":
                time.sleep(a.pause)
            mark = {"fresh": "=", "rendered": "✓", "failed": "✗"}[r["status"]]
            log(f"  {mark} {r['name']}  {r['secs']:.0f}s" + ("" if r["status"] != "failed" else f"  → {r['log']}"))
            for w in r.get("warnings", [])[:6]:
                log(f"      {w}")
            if r["status"] == "failed":
                log("      " + r["tail"].replace("\n", "\n      ")[-900:])
    if a.check_only:
        C.info(f"check xong {time.time() - t0:.0f}s: {sum(r['status'] == 'failed' for r in res)} lỗi")
        sys.exit(1 if any(r["status"] == "failed" for r in res) else 0)
    for lang in langs:
        for comp in cat["components"]:
            if comp.get("sideBySide") and (not only or comp["key"] in only):
                sbs = side_by_side(cat, comp, lang)
                if sbs:
                    C.info(f"  ⧉ {sbs}")
    write_index(cat)
    sheets(langs)
    n = {s: sum(1 for r in res if r["status"] == s) for s in ("rendered", "fresh", "failed")}
    C.info(f"xong {time.time() - t0:.0f}s: {n['rendered']} dựng, {n['fresh']} đã mới, {n['failed']} lỗi → {OUT}")
    sys.exit(1 if n["failed"] else 0)


if __name__ == "__main__":
    main()
