"""preview – bước «mẫu trước, chọn rồi mới dựng» (STO-05).

Trước khi dựng video đầy đủ, Cutkit làm các MẪU NGẮN 5–10 giây để người dùng chọn: vài giọng đọc cùng một câu, và 2–3
phong cách dựng của đoạn mở đầu. Mọi lựa chọn nằm trong một file `previews/options.json` (giao diện sau này đọc đúng
file này), người dùng chọn xong thì ghi vào `choices.json`. `render.py` từ chối dựng bản đầy đủ khi chưa có choices.json.

  PY scripts/preview.py voices script.txt --work work/<slug> [--voices id1,id2,…] [--gender female] [--delivery plain]
        → 1 câu đầu × N giọng (voice.py --audition) → previews/options.json «voices»
  PY scripts/preview.py cut --plan work/<slug>/plan.json --seconds 9 --out work/<slug>/previews/A/plan.json
        → lấy N giây đầu của một plan (bản nháp hoặc bản đủ) làm plan mẫu
  PY scripts/preview.py make --work work/<slug> --id A --label "Trang trọng – điện ảnh" [--desc "…"]
        → kiểm tra + dựng previews/A/plan.json (≤ 12 s) → previews/A/preview.mp4 + poster.jpg → options.json «looks»
  PY scripts/preview.py add --work work/<slug> --id A --label "…" --video previews/A/preview.mp4   # mẫu dựng sẵn bằng cách khác
  PY scripts/preview.py options --work work/<slug> --render   # nhóm lựa chọn hiệu ứng HỢP VỚI VIDEO NÀY (ảnh tĩnh / cảnh quay /
        người nói / con số / địa điểm – data/preview-options.json) + clip xem trước 3 giây cho từng lựa chọn, dựng từ ảnh của video
  PY scripts/preview.py show --work work/<slug>            # in bảng lựa chọn (đường dẫn file để mở/nghe)
  PY scripts/preview.py choose --work work/<slug> --look A --voice <voice_id> [--by "người dùng"] [--note "…"]
  PY scripts/preview.py status --work work/<slug>          # exit 0 khi đã chọn đủ giọng + phong cách
  PY scripts/preview.py skip --work work/<slug> --reason "…"   # CHỈ khi chính người dùng nói không cần xem mẫu

options.json (đường dẫn tính từ thư mục video):
  {"version":1, "voices":[{"id","name","sample","sentence"}], "looks":[{"id","label","description","style","mode",
   "fonts","palette","effects":[…],"video","poster","seconds"}], "updated":"…"}
choices.json: {"look":"A","voice":"<id>","by":"…","at":"…","note":"…"}
"""
import argparse, copy, datetime, json, os, re, subprocess, sys

from cutkit.core import dvcommon as C   # noqa: E402

ROOT = C.ROOT
MAX_PREVIEW = 12.0


def abs_files(obj, work, skip=("edit",)):
    """Recursively make relative strings that name an existing file under `work` absolute (in place; returns obj)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip:
                continue
            if isinstance(v, str):
                obj[k] = _abs_if_file(v, work)
            else:
                abs_files(v, work, skip)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            obj[i] = _abs_if_file(v, work) if isinstance(v, str) else abs_files(v, work, skip)
    return obj


def _abs_if_file(v, work):
    if not v or os.path.isabs(v) or "\n" in v or len(v) > 400 or "/" not in v and "." not in v:
        return v
    p = os.path.join(work, v)
    return os.path.abspath(p) if os.path.isfile(p) else v


def jload(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def opt_path(work):
    return os.path.join(work, "previews", "options.json")


def load_options(work):
    return jload(opt_path(work), {"version": 1, "voices": [], "looks": []})


def mini_thumb(video, out, seconds=6.0):
    """Khung dọc tí hon không tiếng (108×192, hiện 54×96) cho thẻ mẫu phong cách / cách mở đầu."""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-t", f"{seconds}", "-vf",
                        "scale=108:192:force_original_aspect_ratio=increase,crop=108:192,fps=15", "-an", "-c:v", "libx264", "-crf", "30",
                        "-preset", "veryfast", "-threads", "2", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=False)
    return out if r.returncode == 0 and os.path.exists(out) else None


def sample_thumbs(work, o):
    """Gắn `thumb` cho mẫu phong cách (looks[].video) và cách mở đầu (hooks[].sample); làm lại khi clip mẫu mới hơn."""
    for kind, key in (("looks", "video"), ("hooks", "sample")):
        for x in o.get(kind) or []:
            v = x.get(key)
            src = os.path.join(work, v) if v else None
            if not (src and os.path.exists(src) and src.lower().endswith(".mp4")):
                continue
            dst = os.path.join(work, "previews", "thumbs", f"{kind[:-1]}-{x['id']}.mp4")
            if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
                mini_thumb(src, dst)
            if os.path.exists(dst):
                x["thumb"] = rel(work, dst)
                thumb_poster(work, x, dst, at=2.5)


def save_options(work, o):
    os.makedirs(os.path.join(work, "previews"), exist_ok=True)
    sample_thumbs(work, o)
    o["updated"] = now()
    with open(opt_path(work), "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def rel(work, p):
    return os.path.relpath(os.path.abspath(p), os.path.abspath(work))


def cut_plan(plan, seconds):
    """N giây đầu của một plan: cảnh/overlay/phụ đề/từ bắt đầu trước N được giữ và cắt ngắn ở N; âm thanh giữ nguyên file
    (bản dựng dừng ở plan.duration)."""
    n = float(seconds)
    p = copy.deepcopy(plan)
    p["duration"] = round(min(n, float(plan.get("duration") or n)), 2)
    p["slug"] = f"{plan.get('slug', 'video')}-preview"

    def clip(items):
        out = []
        for x in items or []:
            st = x.get("start")
            if not isinstance(st, (int, float)) or st >= n - 0.2:
                continue
            if isinstance(x.get("dur"), (int, float)) and st + x["dur"] > n:
                x = dict(x, dur=round(n - st, 2))
            out.append(x)
        return out

    p["shots"] = clip(p.get("shots"))
    # thẻ chữ chỉ kịp hiện < 1,5 s trước khi mẫu hết → bỏ (chữ đang vào dở, đè nhau – thấy ở một mẫu thử)
    p["overlays"] = [o for o in clip(p.get("overlays")) if o.get("type") != "endcard"
                     and not (o.get("type") not in ("hf-grain", "grain", "ck-tag", "frame") and float(o.get("start", 0)) > n - 1.5)]
    p["sections"] = clip(p.get("sections"))
    # phụ đề: chỉ giữ cụm nói XONG trước N (cụm dở dang lệch lời đọc); từ: đúng các từ của các cụm đó
    if isinstance(p.get("captionGroups"), list):
        p["captionGroups"] = [g for g in p["captionGroups"] if float(g.get("e", g.get("end", 0)) or 0) <= n - 0.05]
    if isinstance(p.get("words"), list):
        last = max([float(g.get("e", 0)) for g in p.get("captionGroups") or []] or [n - 0.1])
        p["words"] = [w for w in p["words"] if float(w.get("e", w.get("s", 0)) or 0) <= last + 0.01]
    au = p.get("audio") or {}
    for k in ("voice", "sfx"):
        if isinstance(au.get(k), list):
            au[k] = [x for x in au[k] if float(x.get("start", 0) or 0) < n - 0.2]
    for x in au.get("voice") or []:                 # lời dẫn dừng ở N (không quá thời lượng mẫu)
        x["dur"] = round(min(float(x.get("dur") or n), n - float(x.get("start", 0) or 0)), 2)
    if isinstance(au.get("music"), dict):
        au["music"] = dict(au["music"], fadeOut=1.0)
    p["_preview"] = {"of": plan.get("slug"), "seconds": p["duration"]}
    return p


def poster(video, out, at=1.5):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", video, "-frames:v", "1", "-q:v", "3", out], check=False)
    return out if os.path.exists(out) else None


def duration(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()), 2)
    except ValueError:
        return None


def look_meta(plan):
    look = plan.get("look") or {}
    eff = sorted({o.get("_effect") or (o.get("props") or {}).get("id") or o.get("type") for o in plan.get("overlays") or []}
                 | {s.get("transitionIn") for s in plan.get("shots") or [] if (s.get("transitionIn") or "cut") != "cut"})
    return {"style": look.get("style"), "mode": plan.get("style"), "fonts": look.get("typography") or look.get("fonts"),
            "palette": look.get("palette") or look.get("colors"), "effects": [e for e in eff if e]}


def put_look(work, entry):
    o = load_options(work)
    o["looks"] = [x for x in o["looks"] if x.get("id") != entry["id"]] + [entry]
    o["looks"].sort(key=lambda x: str(x.get("id")))
    save_options(work, o)
    return o


def cmd_make(a):
    work = os.path.abspath(a.work)
    pdir = os.path.join(work, "previews", a.id)
    pp = os.path.join(pdir, "plan.json")
    if not os.path.exists(pp):
        C.die(f"chưa có {rel(work, pp)} – tạo bằng: preview.py cut --plan <plan> --seconds 9 --out {rel(work, pp)}")
    plan = C.load_json(pp)
    if float(plan.get("duration") or 0) > MAX_PREVIEW:
        C.die(f"mẫu dài {plan.get('duration')} s > {MAX_PREVIEW:g} s – mẫu chỉ 5–10 giây (STO-05)")
    cmd = ["nice", "-n", "15", *C.step_cmd("render", pp, "--workers", "2", "--quality", a.quality)]
    C.info("  dựng mẫu: cutkit step render " + " ".join(cmd[cmd.index("render") + 1:]))
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        C.die(f"dựng mẫu {a.id} thất bại (render.py exit {r.returncode})")
    vids = sorted((os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(pdir, "render")) for f in fs
                   if f.endswith(".mp4") and "noBGM" not in f), key=os.path.getmtime)
    if not vids:
        C.die("không thấy file mp4 sau khi dựng")
    out = os.path.join(pdir, "preview.mp4")
    os.replace(vids[-1], out) if os.path.abspath(vids[-1]) != out else None
    entry = {"id": a.id, "label": a.label, "description": a.desc or "", **look_meta(plan), "video": rel(work, out),
             "poster": rel(work, poster(out, os.path.join(pdir, "poster.jpg")) or out), "seconds": duration(out)}
    put_look(work, entry)
    print(f"✓ mẫu {a.id}: {out}")


def cmd_add(a):
    work = os.path.abspath(a.work)
    v = a.video if os.path.isabs(a.video) else os.path.join(work, a.video)
    if not os.path.exists(v):
        C.die(f"không thấy {v}")
    d = duration(v)
    if d and d > MAX_PREVIEW:
        C.die(f"mẫu dài {d} s > {MAX_PREVIEW:g} s – mẫu chỉ 5–10 giây (STO-05)")
    pj = os.path.join(os.path.dirname(v), "plan.json")
    meta = look_meta(C.load_json(pj)) if os.path.exists(pj) else {}
    ps = os.path.join(os.path.dirname(v), "poster.jpg")
    entry = {"id": a.id, "label": a.label, "description": a.desc or "", **meta, "video": rel(work, v),
             "poster": rel(work, ps if os.path.exists(ps) else (poster(v, ps) or v)), "seconds": d}
    put_look(work, entry)
    print(f"✓ thêm mẫu {a.id} vào {rel(work, opt_path(work))}")


def cmd_voices(a):
    work = os.path.abspath(a.work)
    cmd = C.step_cmd("voice", a.script, "--work", work, "--audition", "--audition-sentences", "1", "--delivery", a.delivery)
    if a.voices:
        cmd += ["--voices", a.voices]
    if a.gender:
        cmd += ["--gender", a.gender]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        C.die("voice.py --audition thất bại:\n" + (r.stdout + r.stderr)[-600:])
    voices = []
    for m in re.finditer(r"^\s*\d+\.\s+(.+?)\s+\((\w+)\)\s+→\s+(\S+\.mp3)\s*$", r.stdout, re.M):
        name, vid, path = m.group(1), m.group(2), m.group(3)
        voices.append({"id": vid, "name": name if name != vid else vid, "sample": rel(work, path)})
    if not voices:
        C.die("không đọc được danh sách giọng thử từ voice.py:\n" + r.stdout[-400:])
    o = load_options(work)
    o["voices"] = voices
    save_options(work, o)
    for v in voices:
        print(f"  giọng {v['id']}  {v['name']}  → {os.path.join(work, v['sample'])}")
    print(f"✓ {len(voices)} giọng thử → {opt_path(work)}  (người dùng nghe và chọn – VO-06)")


def cmd_show(a):
    work = os.path.abspath(a.work)
    o = load_options(work)
    ch = jload(os.path.join(work, "choices.json"), {})
    print(f"# Mẫu để chọn – {os.path.basename(work)}\n\n## Giọng đọc ({len(o['voices'])})")
    for v in o["voices"]:
        print(f"- {'✔' if ch.get('voice') == v['id'] else ' '} {v['id']} · {v.get('name', '')} · {os.path.join(work, v['sample'])}")
    print(f"\n## Phong cách dựng ({len(o['looks'])})")
    for x in o["looks"]:
        print(f"- {'✔' if ch.get('look') == x['id'] else ' '} {x['id']} · {x.get('label', '')} · {x.get('seconds')} s · {os.path.join(work, x['video'])}")
        if x.get("description"):
            print(f"    {x['description']}")
    print("\nChọn: preview.py choose --work … --look <id> --voice <id>" if not (ch.get("look") and ch.get("voice")) else
          f"\nĐã chọn: phong cách {ch['look']} · giọng {ch['voice']} ({ch.get('by', '')}, {ch.get('at', '')})")


def cmd_choose(a):
    work = os.path.abspath(a.work)
    o = load_options(work)
    ch = jload(os.path.join(work, "choices.json"), {})
    if a.look:
        if a.look not in {x["id"] for x in o["looks"]}:
            C.die(f"không có mẫu phong cách «{a.look}» trong options.json ({', '.join(x['id'] for x in o['looks']) or 'chưa có mẫu nào'})")
        ch["look"] = a.look
    if a.voice:
        ch["voice"] = a.voice
    ch.update(by=a.by, at=now())
    if a.note:
        ch["note"] = a.note
    with open(os.path.join(work, "choices.json"), "w", encoding="utf-8") as f:
        json.dump(ch, f, ensure_ascii=False, indent=1)
    look = next((x for x in o.get("looks") or [] if x.get("id") == a.look), {}) if a.look else {}
    C.taste_event("pick", work, by=a.by, look=a.look, label=look.get("label"), voice=a.voice,
                  options=[x.get("label") or x.get("id") for x in o.get("looks") or []] if a.look else None)
    print(f"✓ đã ghi lựa chọn: phong cách {ch.get('look', '—')} · giọng {ch.get('voice', '—')} → {os.path.join(work, 'choices.json')}")


# ---------------------------------------------------------------- lựa chọn hiệu ứng theo từng video + clip xem trước
# con số đáng hiện lên màn hình = số lượng có đơn vị (không tính ngày tháng, «tuyến số 1», năm)
QUANTITY = (r"\d[\d.,]*\s*(%|phần trăm|triệu|tỷ|nghìn|ngàn|m2|m²|ha\b|km\b|tầng|căn|người|khách|dự án|năm kinh nghiệm|lần|"
            r"sản phẩm|đơn|percent|million|billion|thousand|sqm|floors|units|people|customers|projects)|"
            r"\b(trăm|nghìn|ngàn|triệu|tỷ)\s+(người|căn|khách|đồng|m2|mét)")


def video_traits(work):
    """Đặc điểm của video quyết định nhóm lựa chọn nào xuất hiện (data/preview-options.json → when)."""
    clips = jload(os.path.join(work, "ingest", "clips.json"), {"clips": []}).get("clips", [])
    text = ""
    for f in ("script.txt", "brief.txt"):
        fp = os.path.join(work, f)
        if os.path.exists(fp):
            text += " " + open(fp, encoding="utf-8", errors="replace").read()
    low = text.lower()
    tr = {"any"}
    if any(c.get("still") for c in clips):
        tr.add("stills")
    if any(not c.get("still") for c in clips):
        tr.add("footage")
    if any(c.get("speech") for c in clips):
        tr.add("speech")
    if text.strip() or os.path.isdir(os.path.join(work, "voice")):
        tr.add("voice")
    if re.search(QUANTITY, low):
        tr.add("numbers")
    if re.search(r"\bga\b|tuyến|metro|đường|quận|phường|thành phố|km\b|địa chỉ|station|street|route|district", low):
        tr.add("location")
    return tr


def stills_of(work):
    """Ảnh gốc của video (mỗi ảnh một lần), theo thứ tự ingest."""
    out, seen = [], set()
    for c in jload(os.path.join(work, "ingest", "clips.json"), {"clips": []}).get("clips", []):
        src = ((c.get("still") or {}).get("key") or {}).get("src")
        if src and src not in seen and os.path.exists(src):
            seen.add(src)
            out.append((c["id"].split("_")[0], src))
    return out


def still_preview_spec(group, opt, stills, work, colors):
    """Đặc tả still_fx (3 giây, 540×960) cho một lựa chọn của nhóm xem trước kiểu `still` – dùng chính ảnh của video."""
    cid, src = stills[0]
    base = {"dur": 3.2, "w": 540, "h": 960, "fps": 24, "src": src, "cropBottom": "auto", "moveDur": 3.0, "ease": "inout",
            "from": {"cx": 0.42, "cy": 0.5, "z": 1.04}, "to": {"cx": 0.58, "cy": 0.5, "z": 1.12}}
    if group == "subjectPop":
        if opt != "off":
            from cutkit.pipeline import cut as CUT   # noqa: E402
            c = CUT.still_cutout(work, cid, src)
            if not c:
                return None
            base.update(cut=c, par=0.35 if opt == "on" else 0.18, bgBlur=2.5 if opt == "on" else 1.0)
    elif group == "photoLayout":
        if opt == "stack":
            panes = [{"src": s, "from": {"cx": 0.45, "cy": 0.5, "z": 1.0}, "to": {"cx": 0.55, "cy": 0.5, "z": 1.08}} for _, s in stills[:3]]
            if len(panes) < 2:
                return None
            base.update(layout="stack", panes=panes, gutter=6, gutterColor=colors.get("secondary", "#c8a45a"))
        elif opt == "panel":
            base.update(layout="panel", panel={"top": 0.62, "color": colors.get("dark", "#14181d"), "line": colors.get("secondary", "#c8a45a")})
    elif group == "photoLight":
        if opt == "sweep":
            base["sweep"] = {"at": 0.5, "dur": 1.4, "angle": 24, "amount": 0.3}
        elif opt == "sparks":
            base["sparks"] = {"emit": [[0.15, 0.95], [0.5, 0.97], [0.85, 0.95]], "rate": 70, "speed": 0.6, "spread": 0.3, "life": 1.0, "color": "#ffe9b0"}
    return base


# ---------------------------------------------------------------- xem trước bằng một đoạn của chính plan này (STO-06)
PLAN_PREVIEW_SECONDS = {"textCards": 4.0, "captions": 4.0, "statStyle": 4.0, "locationStyle": 4.0, "energy": 6.0, "music": 8.0}
KEEP_SPANNING = ("hf-grain", "grain", "ck-tag", "frame", "watermark")


def _abs_srcs(x, work):
    """Mọi khóa «src» tương đối trong plan → đường dẫn tuyệt đối (plan xem trước nằm ở thư mục khác)."""
    if isinstance(x, dict):
        for k, v in x.items():
            if k == "src" and isinstance(v, str) and not os.path.isabs(v) and os.path.exists(os.path.join(work, v)):
                x[k] = os.path.abspath(os.path.join(work, v))
            else:
                _abs_srcs(v, work)
    elif isinstance(x, list):
        for v in x:
            _abs_srcs(v, work)
    return x


def plan_window(plan, work, t0, seconds, out_dir):
    """Đoạn [t0, t0+seconds] của plan thành một plan ngắn bắt đầu từ 0: cảnh cắt đúng điểm vào (srcIn), overlay/phụ đề/hiệu ứng
    âm thanh dời thời gian, lời đọc cắt ra file riêng, nhạc bắt đầu đúng chỗ (offset)."""
    t0, t1 = round(float(t0), 3), round(float(t0) + float(seconds), 3)
    p = _abs_srcs(copy.deepcopy(plan), work)
    p["duration"] = round(float(seconds), 2)
    p["slug"] = f"{plan.get('slug', 'video')}-opt"
    shots = []
    for s in p.get("shots") or []:
        st, en = float(s["start"]), float(s["start"]) + float(s["dur"])
        if en <= t0 + 0.05 or st >= t1 - 0.05:
            continue
        s = dict(s)
        if st < t0:
            s["srcIn"] = round(float(s.get("srcIn", 0) or 0) + (t0 - st), 3)
            s["transitionIn"] = "cut"
            st = t0
        s["start"] = round(st - t0, 3)
        s["dur"] = round(min(en, t1) - st, 3)
        shots.append(s)
    if shots:
        shots[0]["transitionIn"] = "cut"
    p["shots"] = shots
    ovs = []
    for o in p.get("overlays") or []:
        st, en = float(o["start"]), float(o["start"]) + float(o["dur"])
        if o.get("type") == "endcard" or en <= t0 + 0.05 or st >= t1 - 0.3:
            continue
        if st < t0 - 0.01 and o.get("type") not in KEEP_SPANNING:
            continue
        o = dict(o, start=round(max(0.0, st - t0), 3), dur=round(min(en, t1) - max(st, t0), 3))
        pr = o.get("props") or {}
        for k in ("at", "drawAt", "zoomAt", "wipeAt"):
            if isinstance(pr.get(k), (int, float)):
                pr[k] = round(max(0.0, pr[k] - t0), 3)
            elif isinstance(pr.get(k), list):
                pr[k] = [round(max(0.0, x - t0), 3) for x in pr[k] if isinstance(x, (int, float))]
        if isinstance(pr.get("items"), list):
            pr["items"] = [dict(it, at=round(max(0.0, it["at"] - t0), 3)) if isinstance(it, dict) and isinstance(it.get("at"), (int, float)) else it
                           for it in pr["items"]]
        if isinstance(pr.get("hideCaptions"), list):
            pr["hideCaptions"] = [round(x - t0, 3) for x in pr["hideCaptions"]]
        ovs.append(o)
    p["overlays"] = ovs
    words = p.get("words") or []
    keep = [i for i, w in enumerate(words) if t0 <= float(w.get("s", 0)) < t1 - 0.15]
    remap = {i: k for k, i in enumerate(keep)}
    p["words"] = [dict(words[i], s=round(words[i]["s"] - t0, 3), e=round(min(words[i]["e"], t1) - t0, 3)) for i in keep]
    groups = []
    for g in p.get("captionGroups") or []:
        a, b = (g.get("i") or [None, None])[:2]
        if a in remap and (b - 1) in remap and float(g["e"]) <= t1 + 0.05:
            groups.append(dict(g, s=round(g["s"] - t0, 3), e=round(min(g["e"], t1) - t0, 3), i=[remap[a], remap[b - 1] + 1]))
    p["captionGroups"] = groups
    p["sections"] = [dict(x, start=round(max(0.0, x["start"] - t0), 3)) for x in p.get("sections") or []
                     if isinstance(x.get("start"), (int, float)) and t0 - 0.01 <= x["start"] < t1 - 0.3]
    au = p.get("audio") or {}
    vo = []
    for k, v in enumerate(au.get("voice") or []):
        src = v["src"]
        vst = float(v["start"])
        vdur = C.media_duration(src) or float(v.get("dur") or 0)
        if vst + vdur <= t0 or vst >= t1:
            continue
        cut_from = max(0.0, t0 - vst)
        out = os.path.join(out_dir, f"voice{k}_{t0:.2f}.wav")
        if not os.path.exists(out):
            os.makedirs(out_dir, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cut_from:.3f}", "-t", f"{t1 - max(vst, t0):.3f}", "-i", src,
                            "-ar", "48000", out], check=True)
        vo.append({"src": out, "start": round(max(0.0, vst - t0), 3), "dur": round(min(t1, vst + vdur) - max(vst, t0), 3)})
    au["voice"] = vo
    au["sfx"] = [dict(x, start=round(float(x["start"]) - t0, 3)) for x in au.get("sfx") or [] if t0 <= float(x.get("start", 0)) < t1 - 0.2]
    if isinstance(au.get("music"), dict):
        au["music"] = dict(au["music"], offset=round(float(au["music"].get("offset", 0) or 0) + t0, 3), fadeOut=0.8)
    p["audio"] = au
    p["_preview"] = {"of": plan.get("slug"), "seconds": p["duration"], "window": [t0, t1]}
    return p


def preview_t0(plan, gid, seconds):
    """Đoạn của video thể hiện rõ nhất nhóm lựa chọn này."""
    from cutkit.legacy import choices_apply as CA   # noqa: E402
    D = float(plan.get("duration") or 0)
    last = max(0.0, D - seconds - 1.0)
    clamp = lambda t: round(min(last, max(0.0, t)), 2)   # noqa: E731
    ovs = plan.get("overlays") or []
    if gid == "statStyle":
        st = [o for o in ovs if o.get("type") == "stat"]
        return clamp(float(st[0]["start"]) - 0.4) if st else None
    if gid == "locationStyle":
        lo = [o for o in ovs if o.get("type") in CA.LOC_TYPES and float(o["start"]) >= CA.OPENING]
        return clamp(float(lo[0]["start"]) - 0.4) if lo else None
    if gid == "textCards":
        cs = CA._cards(plan)
        return clamp(float(cs[0]["start"]) - 0.4) if cs else None
    if gid in ("captions", "music"):
        # phụ đề đứng một mình: chỗ có lời mà không có chữ đồ họa toàn khung (hideCaptions) chen vào
        hide = [(float(o["start"]), float(o["start"]) + float(o["dur"])) for o in ovs if (o.get("props") or {}).get("hideCaptions")]
        for g in plan.get("captionGroups") or []:
            t = float(g["s"]) - 0.2
            if t < CA.OPENING or t > last:
                continue
            if not any(a < t + seconds and b > t for a, b in hide):
                return clamp(t)
        gs = [g for g in plan.get("captionGroups") or [] if float(g["s"]) >= CA.OPENING]
        return clamp(float(gs[0]["s"]) - 0.2) if gs else None
    if gid == "energy":
        # đoạn mà các mức khác nhau NHIỀU NHẤT (chuyển cảnh / máy quay / nhịp chữ đổi) – không thì đoạn nhiều cảnh nhất
        variants = [CA.apply(plan, {"energy": v}, None)[0] for v in ("rich", "calm")]

        def sig(pl, t):
            sh = [(s["id"], s.get("transitionIn"), s.get("move"), bool(s.get("shake"))) for s in pl.get("shots") or []
                  if t <= float(s["start"]) < t + seconds - 1.0]          # thay đổi phải còn ≥ 1 giây để thấy
            tx = [(o.get("start"), (o.get("props") or {}).get("pace")) for o in pl.get("overlays") or []
                  if o.get("type") == "ck-type" and t <= float(o["start"]) < t + seconds]
            return sh, tx
        starts = [float(s["start"]) for s in plan.get("shots") or [] if CA.OPENING <= float(s["start"]) <= last]
        best, bn = None, (-1, -1)
        for t in starts:
            base = sig(plan, t)
            ds = [sum(1 for a, b in zip(base[0], sig(v, t)[0]) if a != b) for v in variants]
            n = (sum(1 for d in ds if d), sum(ds), len(base[0]))          # ưu tiên đoạn mà MỌI mức đều khác
            if n > bn:
                best, bn = t, n
        return clamp(best) if best is not None else None
    return None


def render_plan_preview(work, p, name, quality="draft"):
    """Dựng một plan xem trước (≤ 12 s) → previews/options/<name>.mp4 (đè file cũ)."""
    out_dir = os.path.join(work, "previews", "options")
    wdir = os.path.join(out_dir, "_win", name)
    os.makedirs(wdir, exist_ok=True)
    pp = os.path.join(wdir, "plan.json")
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=1)
    cmd = ["nice", "-n", "15", *C.step_cmd("render", pp, "--workers", "2", "--quality", quality)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        C.info(f"  ! xem trước {name} không dựng được: {(r.stdout + r.stderr).strip().splitlines()[-1:] or ['?']}")
        with open(os.path.join(wdir, "render.log"), "w", encoding="utf-8") as f:
            f.write(r.stdout + r.stderr)
        return None
    vids = sorted((os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(wdir, "render")) for f in fs
                   if f.endswith(".mp4") and "noBGM" not in f), key=os.path.getmtime)
    nob = sorted((os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(wdir, "render")) for f in fs if f.endswith("_noBGM.mp4")),
                 key=os.path.getmtime)
    if not vids:
        return None
    dst = os.path.join(out_dir, f"{name}.mp4")
    os.replace(vids[-1], dst)
    if nob:
        os.replace(nob[-1], os.path.join(wdir, "noBGM.mp4"))
    for d in os.listdir(wdir):                          # thư mục dựng tạm (trang hình, khung) – không giữ
        if d.startswith("hf-") and os.path.isdir(os.path.join(wdir, d)):
            subprocess.run(["rm", "-rf", os.path.join(wdir, d)], check=False)
    return dst


def music_previews(work, plan, group, out_dir, force=False):
    """Nhóm «Nhạc nền»: dựng MỘT đoạn 8 giây (lời đọc, không nhạc), rồi trộn từng kiểu nhạc vào bằng đúng bước trộn của
    render.py – {id lựa chọn: file}."""
    from cutkit.legacy import choices_apply as CA   # noqa: E402
    from cutkit.pipeline import render as R
    sec = PLAN_PREVIEW_SECONDS["music"]
    t0 = preview_t0(plan, "music", sec)
    if t0 is None:
        return {}
    got = {}
    base_name = "music-off"
    base = os.path.join(out_dir, f"{base_name}.mp4")
    if force or not os.path.exists(base):
        w = plan_window(plan, work, t0, sec, os.path.join(out_dir, "_win", "audio"))
        w, _ = CA.apply(w, {"music": "off"}, work)
        if not render_plan_preview(work, w, base_name):
            return {}
    got["off"] = base
    from cutkit.pipeline import music as MU   # noqa: E402
    for op in group["options"]:
        if op["id"] == "off":
            continue
        dst = os.path.join(out_dir, f"music-{op['id']}.mp4")
        if os.path.exists(dst) and not force:
            got[op["id"]] = dst
            continue
        m = (plan.get("audio") or {}).get("music") or {}
        if op["id"] == "cinematic" and m.get("src") and m.get("mood") in (None, "cinematic"):
            src, offset = C.resolve(work, m["src"]), float(m.get("offset", 0) or 0) + t0      # nhạc điện ảnh đang có của video
        else:
            full = os.path.join(work, CA.MUSIC_FILES.get(op["id"], f"music/{op['id']}.mp3"))
            if os.path.exists(full):
                src, offset = full, t0
            else:
                src, offset = MU.ensure(work, op["id"], sec + 2, os.path.join(out_dir, "_win", "audio", f"bed-{op['id']}.mp3")), 0.0
        w = plan_window(plan, work, t0, sec, os.path.join(out_dir, "_win", "audio"))
        w["audio"]["music"] = {"src": src, "offset": offset, "volume": float(m.get("volume", 0.4)), "duckUnderVoice": True, "fadeOut": 0.8}
        bed = os.path.join(out_dir, "_win", "audio", f"bed-{op['id']}.wav")
        R.music_bed(w, work, bed)
        R.mix(base, bed, dst)
        got[op["id"]] = dst
    return got


def footage_preview(work, opt, out):
    """Nhóm «Phóng vào người nói»: 3,5 giây của cảnh có người nói – bật = cắt phóng gần ở giây 1,5 (đúng kiểu move «punch»)."""
    clips = [c for c in jload(os.path.join(work, "ingest", "clips.json"), {"clips": []}).get("clips", []) if c.get("speech") and c.get("path")]
    if not clips:
        return None
    c = clips[0]
    ss = float((c.get("speech") or [{}])[0].get("s", 0) if isinstance(c.get("speech"), list) else 0)
    zoom = "scale=iw*1.3:ih*1.3,crop=iw/1.3:ih/1.3" if opt == "on" else None
    base = "scale=540:960:force_original_aspect_ratio=increase,crop=540:960"
    fc = (f"[0:v]split[a][b];[a]trim=0:1.5,setpts=PTS-STARTPTS,{base}[a1];[b]trim=1.5:3.5,setpts=PTS-STARTPTS,{zoom},{base}[b1];"
          f"[a1][b1]concat=n=2:v=1:a=0[v]") if zoom else f"[0:v]trim=0:3.5,setpts=PTS-STARTPTS,{base}[v]"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.2f}", "-t", "3.5", "-i", c["path"], "-filter_complex", fc,
                        "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "24", "-preset", "veryfast", "-threads", "2", "-c:a", "aac",
                        "-shortest", out], check=False)
    return out if r.returncode == 0 and os.path.exists(out) else None


# ---------------------------------------------------------------- khung nhỏ cho từng lựa chọn (STO-06)
THUMB_W, THUMB_H = 240, 136            # hiện ở 120×68 trên trang (ảnh gấp đôi cho màn hình nét)


def _gray_frames(video, n=8, w=90, h=160):
    """n khung xám nhỏ rải đều trong clip → mảng (n, h, w)."""
    import numpy as np
    d = duration(video) or 3.0
    out = []
    for k in range(n):
        t = d * (k + 0.5) / n
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", f"scale={w}:{h}",
                            "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
        if len(r.stdout) == w * h:
            out.append(np.frombuffer(r.stdout, dtype=np.uint8).reshape(h, w).astype("float32"))
    return np.stack(out) if out else None


def effect_band(videos):
    """Vùng (y0, y1 theo tỉ lệ chiều cao) mà các lựa chọn của một nhóm khác nhau nhiều nhất – để khung nhỏ chỉ đúng hiệu ứng.
    Khác nhau khắp khung (vd mức hiệu ứng) → None (lấy cả khung)."""
    import numpy as np
    fr = [f for f in (_gray_frames(v) for v in videos) if f is not None]
    if len(fr) < 2:
        return None
    n = min(len(f) for f in fr)
    st = np.stack([f[:n] for f in fr])                 # (opt, t, h, w)
    diff = st.std(axis=0).mean(axis=(0, 2))            # theo từng hàng
    if diff.sum() <= 1e-6:
        return None
    H = len(diff)
    win = max(20, int(H * 0.32))                       # khung ngang ~16:9 trên ảnh dọc ≈ 0,32 chiều cao
    cs = np.concatenate([[0], np.cumsum(diff)])
    sums = cs[win:] - cs[:-win]
    i = int(sums.argmax())
    if sums[i] < 0.45 * diff.sum():                   # khác nhau rải khắp khung
        return None
    return round(i / H, 3), round((i + win) / H, 3)


def make_thumb(video, out, band=None, seconds=3.5):
    """Clip tí hon không tiếng (240×136) cắt đúng dải hiệu ứng, hoặc cả khung thu nhỏ khi band = None."""
    if band:
        y0, y1 = band
        vf = f"crop=iw:ih*{y1 - y0:.3f}:0:ih*{y0:.3f},scale={THUMB_W}:{THUMB_H}:force_original_aspect_ratio=increase,crop={THUMB_W}:{THUMB_H}"
    else:
        vf = f"scale=-2:{THUMB_H},pad={THUMB_W}:{THUMB_H}:(ow-iw)/2:0:color=0x15171a"     # đổi cả khung → cả khung dọc thu nhỏ
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-t", f"{seconds}", "-vf", vf + ",fps=15", "-an", "-c:v", "libx264",
                        "-crf", "30", "-preset", "veryfast", "-threads", "2", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=False)
    return out if r.returncode == 0 and os.path.exists(out) else None


def make_wave(src, out, color="#e8693c"):
    """Nhóm nhạc: hình sóng âm của riêng phần nhạc (không có nhạc → đường phẳng)."""
    if src:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex",
               f"aformat=channel_layouts=mono,showwavespic=s={THUMB_W}x{THUMB_H}:colors={color}:scale=sqrt", "-frames:v", "1", out]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black@0.0:s={THUMB_W}x{THUMB_H}", "-vf",
               f"drawbox=x=0:y={THUMB_H // 2 - 1}:w={THUMB_W}:h=2:color={color}:t=fill", "-frames:v", "1", out]
    r = subprocess.run(cmd, check=False)
    return out if r.returncode == 0 and os.path.exists(out) else None


def thumb_poster(work, x, video, at=None):
    """Ảnh tĩnh cho khung nhỏ (trang không tự chạy hàng chục clip cùng lúc – chỉ chạy khi rê chuột)."""
    jpg = os.path.splitext(video)[0] + ".jpg"
    if not os.path.exists(jpg) or os.path.getmtime(jpg) < os.path.getmtime(video):
        d = duration(video) or 3.0
        poster(video, jpg, at if at is not None else round(d * 0.6, 2))
    if os.path.exists(jpg):
        x["thumbPoster"] = rel(work, jpg)


def group_thumbs(work, e, force=False):
    """Gắn `thumb` (khung nhỏ) cho mọi lựa chọn có clip xem trước của một nhóm."""
    tdir = os.path.join(work, "previews", "options", "thumbs")
    os.makedirs(tdir, exist_ok=True)
    opts = [x for x in e["options"] if x.get("preview")]
    if not opts:
        return
    if e.get("sound"):
        for x in opts:
            dst = os.path.join(tdir, f"{e['id']}-{x['id']}.png")
            if force or not os.path.exists(dst):
                bed = os.path.join(work, "previews", "options", "_win", "audio", f"bed-{x['id']}.wav")
                make_wave(bed if os.path.exists(bed) else (None if x["id"] == "off" else os.path.join(work, x["preview"])), dst)
            if os.path.exists(dst):
                x["thumb"] = rel(work, dst)
        return
    vids = [os.path.join(work, x["preview"]) for x in opts]
    need = force or any(not os.path.exists(os.path.join(tdir, f"{e['id']}-{x['id']}.mp4")) for x in opts)
    band = effect_band(vids) if need else None
    for x, v in zip(opts, vids):
        dst = os.path.join(tdir, f"{e['id']}-{x['id']}.mp4")
        if need:
            make_thumb(v, dst, band)
        if os.path.exists(dst):
            x["thumb"] = rel(work, dst)
            thumb_poster(work, x, dst)
    if need:
        e["thumbBand"] = band


def cmd_options(a):
    """Ghi nhóm lựa chọn hợp với video này vào options.json (`effects`) và dựng clip xem trước cho từng lựa chọn (STO-06):
    still = từ ảnh của video (still_fx); plan = một đoạn của chính plan.json đi qua đúng phép biến đổi mà bản dựng dùng
    (choices_apply); music = một đoạn lời đọc trộn từng kiểu nhạc; footage = cảnh có người nói. Có plan.json thì nhóm nào không
    đổi được gì trong plan này bị ẩn."""
    from cutkit.legacy import choices_apply as CA   # noqa: E402
    work = os.path.abspath(a.work)
    spec = jload(os.path.join(ROOT, "data", "preview-options.json"), {"groups": []})
    tr = video_traits(work)
    o = load_options(work)
    old = {e["id"]: e for e in o.get("effects") or []}
    brand = jload(os.path.join(work, "brand", "brand.json"), {})
    colors = brand.get("colors") or {}
    stills = stills_of(work)
    out_dir = os.path.join(work, "previews", "options")
    plan_fp = os.path.join(work, a.plan or "plan.json")
    plan = jload(plan_fp, None) if os.path.exists(plan_fp) else None
    only = set(filter(None, (a.only or "").split(",")))
    groups, hidden = [], []
    for g in spec["groups"]:
        if plan and g["id"] in CA.APPLIERS:            # có plan: plan quyết định nhóm này có đổi được gì không
            if not CA.relevant(plan, g["id"]):
                hidden.append(g["label"])
                continue
        elif not (set(g["when"]) & tr):
            continue
        e = {k: g[k] for k in ("id", "label", "help", "default", "consumer") if k in g}
        if g["id"] == "textCards" and plan and CA.card_look(plan):
            e["default"] = CA.card_look(plan)             # mặc định = kiểu đang có trong kế hoạch dựng của video này
        e["options"] = []
        kind = g.get("preview")
        if kind == "music":
            e["sound"] = True
        todo = a.render and (not only or g["id"] in only)
        made = {}
        if todo and kind == "music" and plan:
            made = music_previews(work, plan, g, out_dir, force=a.force)
        for op in g["options"]:
            x = {"id": op["id"], "label": op["label"]}
            if op.get("note"):
                x["note"] = op["note"]
            prev = next((y.get("preview") for y in (old.get(g["id"]) or {}).get("options", []) if y["id"] == op["id"]), None)
            dst = os.path.join(out_dir, f"{g['id']}-{op['id']}.mp4") if kind != "music" else made.get(op["id"]) or os.path.join(out_dir, f"music-{op['id']}.mp4")
            fresh = a.force or not os.path.exists(dst)
            if todo and fresh and kind == "still" and stills:
                sp = still_preview_spec(g["id"], op["id"], stills, work, colors)
                if sp:
                    from cutkit.pipeline import still_fx as SFX   # noqa: E402
                    os.makedirs(out_dir, exist_ok=True)
                    SFX.render(work, sp, dst)
            elif todo and fresh and kind == "plan" and plan:
                sec = PLAN_PREVIEW_SECONDS.get(g["id"], 4.0)
                t0 = preview_t0(plan, g["id"], sec)
                if t0 is not None:
                    # cùng phép biến đổi với bản dựng, áp lên CẢ plan rồi mới cắt đoạn (giống hệt đoạn đó trong bản đầy đủ)
                    full, _ = CA.apply(plan, {g["id"]: op["id"]}, work)
                    w = plan_window(full, work, t0, sec, os.path.join(out_dir, "_win", "audio"))
                    if render_plan_preview(work, w, f"{g['id']}-{op['id']}"):
                        C.info(f"  xem trước {g['id']} · {op['id']} → {rel(work, dst)}")
            elif todo and fresh and kind == "footage":
                os.makedirs(out_dir, exist_ok=True)
                footage_preview(work, op["id"], dst)
            if os.path.exists(dst):
                x["preview"] = rel(work, dst)
            elif prev and os.path.exists(os.path.join(work, prev)):
                x["preview"] = prev
            e["options"].append(x)
        group_thumbs(work, e, force=bool(todo and a.force) or (todo and kind in ("plan", "music", "still")))
        groups.append(e)
    o["effects"] = groups
    o["traits"] = sorted(tr - {"any"})
    save_options(work, o)
    n_prev = sum(1 for e in groups for x in e["options"] if x.get("preview"))
    print(f"✓ {len(groups)} nhóm lựa chọn cho video này ({', '.join(o['traits']) or 'chung'}), {n_prev} clip xem trước → {opt_path(work)}")
    if hidden:
        print(f"  · ẩn vì không đổi được gì trong plan này: {', '.join(hidden)}")
    for e in groups:
        miss = [x["label"] for x in e["options"] if not x.get("preview")]
        if miss:
            print(f"  · {e['label']}: chưa có xem trước cho {', '.join(miss)}")


def choices_state(work):
    """→ (ok, lý do). Dùng trong render.py / validate.py (STO-05)."""
    ch = jload(os.path.join(work, "choices.json"), None)
    if not ch:
        return False, "chưa có choices.json – người dùng chưa chọn mẫu giọng đọc và phong cách (preview.py voices / make / choose)"
    if ch.get("skipped"):
        return True, f"người dùng bỏ qua bước mẫu: {ch['skipped']}"
    miss = [n for k, n in (("look", "phong cách dựng"), ("voice", "giọng đọc")) if not ch.get(k)]
    if miss:
        return False, "người dùng chưa chọn " + " và ".join(miss)
    return True, f"phong cách {ch['look']} · giọng {ch['voice']}"


def main():
    ap = argparse.ArgumentParser(description="Mẫu ngắn để người dùng chọn giọng đọc + phong cách trước khi dựng (STO-05)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("voices"); p.add_argument("script"); p.add_argument("--work", required=True); p.add_argument("--voices")
    p.add_argument("--gender"); p.add_argument("--delivery", default="plain")
    p = sub.add_parser("cut"); p.add_argument("--plan", required=True); p.add_argument("--seconds", type=float, default=9.0)
    p.add_argument("--out", required=True)
    p = sub.add_parser("make"); p.add_argument("--work", required=True); p.add_argument("--id", required=True)
    p.add_argument("--label", required=True); p.add_argument("--desc"); p.add_argument("--quality", default="looks")
    p = sub.add_parser("add"); p.add_argument("--work", required=True); p.add_argument("--id", required=True)
    p.add_argument("--label", required=True); p.add_argument("--desc"); p.add_argument("--video", required=True)
    p = sub.add_parser("show"); p.add_argument("--work", required=True)
    p = sub.add_parser("choose"); p.add_argument("--work", required=True); p.add_argument("--look"); p.add_argument("--voice")
    p.add_argument("--by", default="người dùng"); p.add_argument("--note")
    p = sub.add_parser("status"); p.add_argument("--work", required=True)
    p = sub.add_parser("options"); p.add_argument("--work", required=True); p.add_argument("--render", action="store_true")
    p.add_argument("--force", action="store_true"); p.add_argument("--only", help="chỉ dựng xem trước cho các nhóm này (phẩy)")
    p.add_argument("--plan", help="plan dùng để dựng xem trước (mặc định plan.json của video)")
    p = sub.add_parser("skip"); p.add_argument("--work", required=True); p.add_argument("--reason", required=True)
    p.add_argument("--by", default="người dùng")
    a = ap.parse_args()
    if a.cmd == "cut":
        plan = C.load_json(a.plan)
        if not 4 <= a.seconds <= MAX_PREVIEW:
            C.die(f"mẫu dài 5–10 giây (cho phép 4–{MAX_PREVIEW:g}), không phải {a.seconds:g}")
        out = cut_plan(plan, a.seconds)
        src_work = os.path.dirname(C.plan_file(a.plan))
        if out.get("template") == "look-hf":      # LOOK-01: cut the film sheet too → sibling film.<id>.json (sources absolute)
            try:
                from cutkit.styles import filmplan as FP   # noqa: E402
            except ImportError:
                C.die("plan dùng mẫu look-hf (dựng theo phong cách) nhưng bản Cutkit này không có phần phong cách")
            film, look, _ = FP.load(plan, src_work)
            if film is None:
                C.die(f"look-hf: chưa có bảng phim {FP.film_path(plan, src_work)}")
            tag = os.path.basename(os.path.dirname(os.path.abspath(a.out))) or "preview"
            name = f"film.{tag}.json"
            C.save_json(os.path.join(os.path.dirname(os.path.abspath(a.out)), name),
                        FP.cut(film, float(out["duration"]), out.get("words") or [], src_work))
            out["film"] = name
        for x in (out.get("audio") or {}).get("voice") or []:     # lời dẫn dài hơn mẫu → cắt file (mờ dần 0,3 s ở cuối)
            f = C.resolve(src_work, x.get("src") or "")
            keep = round(float(out["duration"]) - float(x.get("start", 0) or 0), 2)
            if not os.path.exists(f) or (C.media_duration(f) or 0) <= keep + 0.05:
                continue
            stem, ext = os.path.splitext(x["src"])
            short = f"{stem}.cut{keep:g}{ext}"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-t", str(keep), "-af", f"afade=t=out:st={max(0, keep - 0.3):.2f}:d=0.3",
                            C.resolve(src_work, short)], check=True)
            x["src"], x["dur"] = short, keep
        if os.path.abspath(os.path.dirname(os.path.abspath(a.out))) != os.path.abspath(src_work):
            abs_files(out, src_work)      # paths in a plan resolve from ITS folder: voice/music/media → absolute
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print(f"✓ plan mẫu {out['duration']} s: {len(out.get('shots') or [])} cảnh, {len(out.get('overlays') or [])} overlay → {a.out}")
    elif a.cmd == "skip":           # chỉ khi CHÍNH NGƯỜI DÙNG nói không cần xem mẫu
        work = os.path.abspath(a.work)
        ch = jload(os.path.join(work, "choices.json"), {})
        ch.update(skipped=a.reason, by=a.by, at=now())
        with open(os.path.join(work, "choices.json"), "w", encoding="utf-8") as f:
            json.dump(ch, f, ensure_ascii=False, indent=1)
        print(f"✓ ghi nhận người dùng bỏ qua bước mẫu: {a.reason}")
    elif a.cmd == "status":
        ok, why = choices_state(os.path.abspath(a.work))
        print(("✓ " if ok else "✗ ") + why)
        sys.exit(0 if ok else 1)
    else:
        {"voices": cmd_voices, "make": cmd_make, "add": cmd_add, "show": cmd_show, "choose": cmd_choose, "options": cmd_options}[a.cmd](a)


if __name__ == "__main__":
    main()
