"""project – dự án của khách (tầng 2 của Brand → Project → Video) + phép kế thừa thiết lập cho từng video.

Dự án nằm ở `$CUTKIT_HOME/projects/<slug>/project.json`; video của dự án ở `projects/<slug>/videos/<video>/` (thư mục
làm việc như work/<slug>), hoặc thư mục work/<x> có sẵn được LIÊN KẾT (`add-video --link`, ghi project.link.json).

Kế thừa: thương hiệu → dự án → video (video ghi đè sau cùng). `resolve()` trả về giá trị + tầng nguồn của từng thiết lập;
brainstorm.py / validate.py / render.py / voice.py dùng nó khi có `--project <slug>` hoặc khi thư mục video nằm trong dự án.
Không có dự án và không có thương hiệu → như trước: thương hiệu MẪU theo ngành (brands/_demo-<ngành>, VIS-08).

Lệnh:
  project.py new <slug> --brand <brand> [--name "…"] [--goal "…"] [--audience "…"] [--platform tiktok …] [--lang vi]
                 [--footage DIR …] [--intro clip.mp4] [--outro clip.mp4] [--template look-hf]
                 [--style <styles.csv id>] [--duration 45] [--cta "…"]
  project.py list [--json]
  project.py add-video <project> <video-slug> [--title "…"] [--link work/<x>]
  project.py show <project> [--json] [--video <video-slug>] [--lang en]   # thiết lập đã kế thừa + nguồn từng giá trị
"""
import argparse
import datetime
import json
import os
import re
import sys

from cutkit.core import dvcommon as C  # noqa: E402

SCHEMA = 1
LINK = "project.link.json"
# thiết lập kế thừa: khóa → mô tả (thứ tự in ra)
KEYS = {
    "brand": "thương hiệu", "lang": "ngôn ngữ", "platform": "nền tảng", "duration": "thời lượng (s)",
    "template": "mẫu dựng", "mode": "chế độ nhịp chuyển động", "style": "phong cách (styles.csv)", "typography": "phông (typography.csv)",
    "captions": "kiểu phụ đề (captions.csv)", "music": "không khí nhạc (music.csv)", "voice": "giọng đọc (ElevenLabs)",
    "voiceSpeed": "tốc độ đọc", "scriptStyle": "kiểu kịch bản (script-styles.csv)", "delivery": "cách đọc (voice.py)",
    "cta": "lời kêu gọi", "endcard": "khung kết", "legal": "dòng pháp lý",
    "intro": "đoạn mở chung", "outro": "đoạn kết chung", "naming": "quy tắc đặt tên file",
}
TIERS = ("default", "brand", "project", "video")


def slug_ok(s):
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", s or ""))


def projects_root():
    return os.path.join(C.HOME, "projects")


def project_dir(slug):
    return os.path.join(projects_root(), slug)


def project_file(slug):
    return os.path.join(project_dir(slug), "project.json")


def load_project(slug):
    p = project_file(slug)
    if not os.path.exists(p):
        C.die(f"không thấy dự án {slug} ({p}) – tạo bằng project.py new {slug} --brand <thương hiệu>")
    return C.load_json(p)


def detect_project(work):
    """Thư mục video → slug dự án (projects/<p>/videos/<v>/ hoặc project.link.json), không có thì None."""
    if not work:
        return None
    w = os.path.abspath(work)
    root = os.path.abspath(projects_root()) + os.sep
    if w.startswith(root):
        parts = w[len(root):].split(os.sep)
        if len(parts) >= 3 and parts[1] == "videos" and os.path.exists(project_file(parts[0])):
            return parts[0]
    lk = os.path.join(w, LINK)
    if os.path.exists(lk):
        return C.load_json(lk).get("project")
    # plan.json ở thư mục con của video (vd vi/plan.json, en/plan.json)
    parent = os.path.dirname(w)
    if parent != w and os.path.exists(os.path.join(parent, LINK)):
        return C.load_json(os.path.join(parent, LINK)).get("project")
    if parent.startswith(root):
        return detect_project(parent) if parent != w else None
    return None


def brand_slug_of(ref):
    """'brands/<slug>/brand.json' | slug → slug."""
    if not ref:
        return None
    m = re.search(r"brands/([^/]+)/brand(?:\.[a-z]{2}|\.draft)?\.json$", ref.replace(os.sep, "/"))
    return m.group(1) if m else (ref if "/" not in ref else None)


def _brand(slug, lang):
    from cutkit.core import brand as B
    if not slug:
        return {}
    p = B.brand_file(slug)
    if not os.path.exists(p):
        return {}
    # a separate brand.<lang>.json (sample brands, or files written from variants) wins over brand.json for that language
    lp = os.path.join(os.path.dirname(p), f"brand.{lang}.json") if lang and lang != "vi" else None
    if lp and os.path.exists(lp):
        return B.load(lp, lang)
    return B.load(p, lang)


def _plan_values(plan):
    """Giá trị mà chính video (plan.json) đã ghi."""
    if not plan:
        return {}
    lk = plan.get("look") or {}
    dr = plan.get("_draft") or {}
    loc = plan.get("locale") or ""
    ends = [o for o in plan.get("overlays") or [] if o.get("type") in ("endcard", "brandcard")]
    v = {"brand": brand_slug_of(plan.get("brand")), "template": plan.get("template"), "mode": plan.get("style"),
         "style": lk.get("style"), "typography": lk.get("typography"),
         "lang": loc.split("-")[0] if loc else None, "platform": dr.get("platform"), "duration": plan.get("duration"),
         "captions": (plan.get("prefs") or {}).get("captions"), "music": (plan.get("prefs") or {}).get("music"),
         "cta": next(((o.get("props") or {}).get("cta") for o in ends if (o.get("props") or {}).get("cta")), None),
         "endcard": next(((o.get("props") or {}).get("look") for o in ends if (o.get("props") or {}).get("look")), None)}
    for k in list(v):          # chỗ trống ‹…› của bản nháp không phải là giá trị của video
        if isinstance(v[k], str) and "‹" in v[k]:
            v[k] = None
    sc = plan.get("script") or {}
    v["scriptStyle"], v["delivery"] = sc.get("style"), sc.get("delivery")
    vo = (plan.get("prefs") or {}).get("voice") or {}
    if vo.get("voiceId"):
        v["voice"] = vo["voiceId"]
    if vo.get("speed"):
        v["voiceSpeed"] = vo["speed"]
    return v


def resolve(plan=None, work=None, project=None, lang=None, brand=None):
    """Kế thừa thương hiệu → dự án → video. → {"project", "brandSlug", "values": {khóa: {"value", "source", "chain"}}}.
    `brand` (slug) ép thương hiệu khi không có dự án (vd brainstorm --brand)."""
    pslug = project or detect_project(work)
    proj = load_project(pslug) if pslug else {}
    vid = _plan_values(plan)
    pd = proj.get("defaults") or {}
    given_lang = lang
    lang = lang or vid.get("lang") or proj.get("lang") or "vi"
    bslug = vid.get("brand") or brand or proj.get("brand")
    b = _brand(bslug, lang) if bslug else {}
    bv = (b.get("voice") or {}).get(lang) or {}
    pv = (pd.get("voice") or {}).get(lang) or {}
    bsc = b.get("script") or {}
    psc = pd.get("script") or proj.get("script") or {}
    tiers = {
        "default": {"lang": "vi"},
        "brand": {"style": b.get("style"), "typography": b.get("typography"), "captions": (b.get("captions") or {}).get("style"),
                  "music": (b.get("music") or {}).get("mood"), "voice": bv.get("voiceId"), "voiceSpeed": bv.get("speed"),
                  "scriptStyle": bsc.get("style"), "delivery": bsc.get("delivery"),
                  "cta": b.get("cta"), "endcard": (b.get("endcard") or {}).get("look"), "legal": b.get("legal"),
                  "template": (b.get("defaults") or {}).get("template"), "mode": (b.get("defaults") or {}).get("mode")},
        "project": {"brand": proj.get("brand"), "lang": proj.get("lang"),
                    "platform": pd.get("platform") or (proj.get("platforms") or [None])[0], "duration": pd.get("duration"),
                    "template": pd.get("template"), "mode": pd.get("mode"), "style": pd.get("style"), "typography": pd.get("typography"),
                    "captions": pd.get("captions"), "music": pd.get("music"), "voice": pv.get("voiceId"), "voiceSpeed": pv.get("speed"),
                    "scriptStyle": psc.get("style"), "delivery": psc.get("delivery"),
                    "cta": pd.get("cta"), "endcard": pd.get("endcard"), "legal": pd.get("legal"),
                    "intro": proj.get("intro"), "outro": proj.get("outro"), "naming": proj.get("naming")},
        "video": vid,
    }
    if brand and not proj:
        tiers["video"] = dict(vid, brand=vid.get("brand") or brand)
    if given_lang and not tiers["video"].get("lang"):
        tiers["video"] = dict(tiers["video"], lang=given_lang)     # --lang on the command line is a video-tier choice
    values = {}
    for k in KEYS:
        chain = [(t, tiers[t].get(k)) for t in TIERS if tiers[t].get(k) not in (None, "", [])]
        if chain:
            final = chain[-1][1]
            # video chép lại đúng giá trị kế thừa (vd brainstorm ghi look.style = brand.style) → nguồn là tầng gốc
            src = next(t for t, x in chain if x == final)
            values[k] = {"value": final, "source": src, "chain": chain}
    return {"project": pslug, "projectData": proj, "brandSlug": bslug, "brandData": b, "lang": lang, "values": values}


def get(res, key, default=None):
    v = res["values"].get(key)
    return v["value"] if v else default


def apply(plan, res):
    """Điền vào plan những thiết lập kế thừa mà video CHƯA ghi (không bao giờ đè giá trị của video). → (plan mới, [đã điền])."""
    out = json.loads(json.dumps(plan))
    filled = []
    vals = res["values"]

    def take(k):
        v = vals.get(k)
        return v if v and v["source"] in ("brand", "project") else None
    if not out.get("brand") and res.get("brandSlug"):
        from cutkit.core import brand as B
        out["brand"] = B.lang_brand_rel(res["brandSlug"], res["lang"])
        filled.append(("brand", out["brand"], vals.get("brand", {}).get("source", "project")))
    if res.get("project") and not out.get("project"):
        out["project"] = f"projects/{res['project']}/project.json"
    lk = out.setdefault("look", {})
    for k, field in (("style", "style"), ("typography", "typography")):
        v = take(k)
        if v and not lk.get(field):
            lk[field] = v["value"]
            filled.append((f"look.{field}", v["value"], v["source"]))
    if not lk:
        out.pop("look")
    for o in out.get("overlays") or []:
        if o.get("type") in ("endcard", "brandcard"):
            p = o.setdefault("props", {})
            v = take("cta")
            if v and v["source"] == "project" and not p.get("cta"):
                p["cta"] = v["value"]          # cta của thương hiệu: mẫu tự đọc brand.cta; chỉ điền khi dự án ghi đè
                filled.append(("endcard.cta", v["value"], "project"))
            v = take("endcard")
            if v and not p.get("look") and o["type"] == "endcard":
                p["look"] = v["value"]
                filled.append(("endcard.look", v["value"], v["source"]))
    return out, filled


def resolved_plan_path(plan_path, plan, res):
    """Có thiết lập kế thừa cần điền → ghi plan.resolved.json cạnh plan.json, trả về đường dẫn đó; không thì plan_path."""
    new, filled = apply(plan, res)
    if not filled:
        return plan_path, []
    new.setdefault("_resolved", {})["from"] = os.path.basename(plan_path)
    new["_resolved"]["filled"] = [{"key": k, "value": v, "source": s} for k, v, s in filled]
    out = os.path.join(os.path.dirname(plan_path), "plan.resolved.json")
    C.save_json(out, new)
    return out, filled


def table(res):
    rows = []
    for k, label in KEYS.items():
        v = res["values"].get(k)
        if not v:
            continue
        lost = [f"{t}: {x}" for t, x in v["chain"] if x != v["value"]]      # giá trị của tầng dưới bị ghi đè
        over = " ← ghi đè " + ", ".join(lost) if lost else ""
        rows.append(f"  {label:<28} {str(v['value'])[:48]:<48} [{v['source']}]{over}")
    return rows


# ---------------------------------------------------------------- CLI
def cmd_new(a):
    if not slug_ok(a.slug):
        C.die("slug dự án chỉ gồm chữ thường không dấu, số, gạch nối (vd khach-a-2026)")
    from cutkit.core import brand as B
    bp = B.brand_file(a.brand)
    if not os.path.exists(bp):
        C.die(f"không thấy thương hiệu {a.brand} – tạo trước bằng brand.py new/import")
    if os.path.exists(project_file(a.slug)) and not a.force:
        C.die(f"dự án {a.slug} đã có ({project_file(a.slug)}) – thêm --force để ghi đè")
    defaults = {k: v for k, v in {"template": a.template, "mode": a.mode, "style": a.style, "duration": a.duration,
                                  "cta": a.cta, "platform": (a.platform or [None])[0]}.items() if v}
    proj = {"schema": SCHEMA, "slug": a.slug, "name": a.name or a.slug, "brand": a.brand,
            "goal": a.goal or "", "audience": a.audience or "", "platforms": a.platform or [], "lang": a.lang,
            "langs": sorted(set([a.lang] + (a.also_lang or []))),
            "footage": [os.path.abspath(os.path.expanduser(f)) for f in a.footage or []],
            "intro": os.path.abspath(a.intro) if a.intro else None, "outro": os.path.abspath(a.outro) if a.outro else None,
            "defaults": defaults, "naming": a.naming, "videos": [],
            "created": datetime.date.today().isoformat()}
    if B.load(bp).get("status") == "draft" or bp.endswith("draft.json"):
        print(f"  ! thương hiệu {a.brand} còn là NHÁP – duyệt bằng brand.py approve {a.brand} trước khi dựng")
    os.makedirs(os.path.join(project_dir(a.slug), "videos"), exist_ok=True)
    C.save_json(project_file(a.slug), proj)
    print(f"đã tạo {project_file(a.slug)}\n  tiếp: project.py add-video {a.slug} <video-slug>")


def add_video(pslug, vslug, title=None, link=None):
    proj = load_project(pslug)
    if not slug_ok(vslug):
        C.die("slug video chỉ gồm chữ thường không dấu, số, gạch nối")
    if link:
        work = C.work_dir(link)
        os.makedirs(work, exist_ok=True)
        C.save_json(os.path.join(work, LINK), {"project": pslug, "video": vslug})
        rel = work
    else:
        work = os.path.join(project_dir(pslug), "videos", vslug)
        os.makedirs(work, exist_ok=True)
        rel = f"projects/{pslug}/videos/{vslug}"
    vids = [v for v in proj.get("videos", []) if v.get("slug") != vslug]
    vids.append({"slug": vslug, "title": title or vslug, "work": rel, "created": datetime.date.today().isoformat()})
    proj["videos"] = vids
    C.save_json(project_file(pslug), proj)
    return work


def cmd_add_video(a):
    work = add_video(a.project, a.video, a.title, a.link)
    proj = load_project(a.project)
    foot = (proj.get("footage") or [""])[0]
    print(f"thư mục video: {work}")
    print(f"  tiếp: ingest.py {foot or '<thư mục cảnh quay>'} --work {work}")
    print(f"        brainstorm.py \"<đề bài>\" --work {work} --out   (tự nhận dự án {a.project})")


def list_projects():
    out = []
    if os.path.isdir(projects_root()):
        for s in sorted(os.listdir(projects_root())):
            p = project_file(s)
            if os.path.exists(p):
                d = C.load_json(p)
                out.append({"slug": s, "name": d.get("name"), "brand": d.get("brand"), "platforms": d.get("platforms"),
                            "videos": len(d.get("videos") or []), "path": p})
    return out


def cmd_list(a):
    rows = list_projects()
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    for r in rows:
        print(f"{r['slug']:<24} {str(r['name'])[:28]:<28} brand {r['brand']:<18} {','.join(r['platforms'] or []) or '—':<22} {r['videos']} video")
    if not rows:
        print(f"chưa có dự án nào trong {projects_root()} – project.py new <slug> --brand <thương hiệu>")


def cmd_show(a):
    proj = load_project(a.project)
    plan = None
    if a.video:
        v = next((x for x in proj.get("videos", []) if x["slug"] == a.video), None)
        if not v:
            C.die(f"dự án {a.project} không có video {a.video}")
        w = C.work_dir(v["work"])
        for name in ("plan.json", "plan.draft.json"):
            if os.path.exists(os.path.join(w, name)):
                plan = C.load_json(os.path.join(w, name))
                break
    res = resolve(plan, None, a.project, a.lang)
    if a.json:
        print(json.dumps({"project": proj, "resolved": {k: {"value": v["value"], "source": v["source"]} for k, v in res["values"].items()}},
                         ensure_ascii=False, indent=1))
        return
    print(f"Dự án {proj['slug']} – {proj.get('name')}  (thương hiệu {proj.get('brand')})")
    for k in ("goal", "audience"):
        if proj.get(k):
            print(f"  {k}: {proj[k]}")
    print(f"  nền tảng: {', '.join(proj.get('platforms') or []) or '—'} · ngôn ngữ: {', '.join(proj.get('langs') or [proj.get('lang', 'vi')])}")
    if proj.get("footage"):
        print(f"  cảnh quay: {'; '.join(proj['footage'])}")
    print("  Thiết lập (giá trị [tầng nguồn] ← tầng bị ghi đè):")
    for r in table(res):
        print(r)
    print(f"  Video ({len(proj.get('videos') or [])}):")
    for v in proj.get("videos") or []:
        print(f"    {v['slug']:<20} {v.get('title', '')[:30]:<30} {v['work']}")


def main():
    ap = argparse.ArgumentParser(description="Dự án của khách (Brand → Project → Video)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new")
    s.add_argument("slug")
    s.add_argument("--brand", required=True, help="slug thương hiệu (brands/<slug>)")
    s.add_argument("--name")
    s.add_argument("--goal")
    s.add_argument("--audience")
    s.add_argument("--platform", action="append", help="id trong data/platforms.csv (lặp lại được; cái đầu là mặc định)")
    s.add_argument("--lang", choices=["vi", "en"], default="vi")
    s.add_argument("--also-lang", action="append", choices=["vi", "en"])
    s.add_argument("--footage", action="append", help="thư mục cảnh quay chung (lặp lại được)")
    s.add_argument("--intro")
    s.add_argument("--outro")
    s.add_argument("--template")
    s.add_argument("--mode", choices=["chac-chan", "nang-luong", "sang-trong"])
    s.add_argument("--style", help="id phong cách trong data/styles.csv (ghi đè brand.style)")
    s.add_argument("--duration", type=float)
    s.add_argument("--cta", help="lời kêu gọi riêng của dự án (ghi đè brand.cta)")
    s.add_argument("--naming", default="{project}-{video}-{lang}", help="mẫu tên file xuất")
    s.add_argument("--force", action="store_true")
    s = sub.add_parser("list")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("add-video")
    s.add_argument("project")
    s.add_argument("video")
    s.add_argument("--title")
    s.add_argument("--link", help="liên kết thư mục work/<x> có sẵn thay vì tạo projects/<p>/videos/<v>")
    s = sub.add_parser("show")
    s.add_argument("project")
    s.add_argument("--video")
    s.add_argument("--lang", choices=["vi", "en"])
    s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    {"new": cmd_new, "list": cmd_list, "add-video": cmd_add_video, "show": cmd_show}[a.cmd](a)


if __name__ == "__main__":
    main()
