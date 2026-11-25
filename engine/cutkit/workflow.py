"""The stepper (plan § 3.3): read a video folder, answer where the video stands and the ONE next step.

Pure file reading – no network, no rendering, no Studio import. A later artifact counts as proof that the earlier
gates were passed (a folder with plan.json has had its footage, brief and style), the same way Studio's
video_status() reads old folders.

Answer shape (also the MCP `cutkit_next` result):
  {ok, work, video, state, who, say, do: [{tool, args, cli}|{script}], ask: [{question, options}], images: [paths],
   rules: [ids], guide: path|None, done: [step ids], facts: {...}}
Day 2–3: `guide` comes from the knowledge provider (Free: engine/guides/, Studio: the server).
"""
import glob
import os

from . import jobs, kit

ORDER = ["footage", "ingest", "describe", "brief", "style", "script", "approve_script", "voice_pick", "voice", "timing",
         "film", "render", "review", "revise", "done"]

VIDEO_EXT = {".mov", ".mp4", ".m4v", ".avi", ".mkv", ".mts", ".m2ts", ".3gp", ".webm"}


def _mtime(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return 0.0


def _renders(work):
    outs = [p for p in glob.glob(os.path.join(work, "render", "*.mp4")) if not p.endswith("_noBGM.mp4")]
    outs += glob.glob(os.path.join(work, "versions", "v*.mp4"))
    return sorted(outs, key=_mtime)


def _has_key():
    """ElevenLabs key present (same places as dvcommon.read_env_key) – never read out, never asked in chat."""
    for p in (os.path.join(kit.KIT, ".env.local"), os.path.join(kit.home(), ".env.local")):
        for line in kit.read_text(p, 20000).splitlines():
            line = line.strip().removeprefix("export ")
            if line.startswith("ELEVENLABS_API_KEY=") and line.split("=", 1)[1].strip().strip("'\""):
                return True
    return bool(os.environ.get("ELEVENLABS_API_KEY"))


def _storyboard_brief(work):
    """brainstorm.py writes the brief into storyboard.md as «**Yêu cầu:** …»."""
    import re
    m = re.search(r"^\*\*(?:Yêu cầu|Brief):\*\*\s*(.+)$", kit.read_text(os.path.join(work, "storyboard.md"), 6000), re.M)
    return m.group(1).strip() if m else ""


def facts(work):
    j = lambda rel, d=None: kit.jload(os.path.join(work, rel), d)   # noqa: E731
    studio = j("studio.json", {}) or {}
    clips_doc = j(os.path.join("ingest", "clips.json"), {}) or {}
    clips = clips_doc.get("clips") if isinstance(clips_doc, dict) else []
    clips = clips if isinstance(clips, list) else []
    plan = j("plan.json", None)
    plan = plan if isinstance(plan, dict) else None
    choices = j("choices.json", {}) or {}
    appr = j("approvals.json", {}) or {}
    s_ok = isinstance(appr.get("script"), dict) and appr["script"].get("sha") == kit.script_sha(work)
    notes = j("notes.json", []) or []
    open_notes = [n for n in notes if isinstance(n, dict) and not n.get("done")]
    film = os.path.exists(os.path.join(work, "film.json"))
    renders = _renders(work)
    last_render = _mtime(renders[-1]) if renders else 0.0
    plan_t = max(_mtime(os.path.join(work, "plan.json")), _mtime(os.path.join(work, "film.json")))
    footage_dir = studio.get("footage")
    return {
        "name": studio.get("name") or os.path.basename(work),
        "footageDir": footage_dir if footage_dir and os.path.isdir(footage_dir) else None,
        "clips": len(clips),
        "clipsNoDesc": sum(1 for c in clips if isinstance(c, dict) and not str(c.get("desc") or "").strip()),
        "sheets": sorted(glob.glob(os.path.join(work, "ingest", "sheet_*.jpg"))),
        "brief": kit.read_text(os.path.join(work, "brief.txt"), 4000).strip() or _storyboard_brief(work),
        "storyboard": os.path.exists(os.path.join(work, "storyboard.md")),
        "script": bool(kit.read_text(os.path.join(work, "script.txt"), 400).strip()),
        "scriptApproved": s_ok or bool(studio.get("trial")),
        "look": choices.get("look") or (plan or {}).get("look"),
        "voiceChoice": choices.get("voice"),
        "samplesSkipped": bool(choices.get("skipped")),
        "voiceTake": bool(glob.glob(os.path.join(work, "voice", "manifest.json")) or glob.glob(os.path.join(work, "voice", "take*.mp3"))),
        "timeline": os.path.exists(os.path.join(work, "timeline.json")),
        "plan": plan is not None,
        "template": (plan or {}).get("template"),
        "film": film,
        "renders": renders,
        "renderFresh": bool(renders) and last_render >= plan_t,
        "finalApproved": (appr.get("final") or {}).get("version") if isinstance(appr.get("final"), dict) else None,
        "openNotes": open_notes,
        "elevenlabsKey": _has_key(),
    }


def _q(question, options):
    return {"question": question, "options": options}


def _do(tool, cli, **args):
    return {"tool": tool, "args": args, "cli": cli}


def next_step(work_arg):
    work = kit.work_path(work_arg)
    if not work or not os.path.isdir(work):
        return {"ok": False, "work": work, "state": "missing", "who": "agent",
                "say": "Chưa có thư mục video này. Tạo video mới bằng «cutkit new» trước.",
                "do": [_do("cutkit_start", 'cutkit new "<tên video>" --brief "<đề bài>"', name="<tên video>")],
                "ask": [], "images": [], "rules": [], "guide": None, "done": [], "facts": {}}
    f = facts(work)
    q = lambda s: '"' + s + '"'   # noqa: E731
    w = work
    out = {"ok": True, "work": w, "video": os.path.basename(w), "do": [], "ask": [], "images": [], "rules": [], "guide": None}

    # running or broken work comes first – the machine's turn, or a fix
    b = jobs.busy(w)
    if b:
        pct = b.get("percent")
        label = b.get("label") or b.get("kind") or b.get("stage") or "một bước"
        out.update(state="wait", who="machine", say=f"Máy đang chạy «{label}»"
                   + (f" – {round(pct)}%" if isinstance(pct, (int, float)) else "") + ". Chờ xong rồi hỏi bước tiếp.",
                   do=[_do("job_status", f"cutkit job {q(w)}", work=w)])
        return _finish(out, f, "wait")
    failed = _fresh_failure(w, f)
    if failed:
        why = (failed.get("error") or " ".join((failed.get("tail") or [])[-2:]) or "").strip()[:300]
        out.update(state="fix", who="agent",
                   say=f"Lần chạy gần nhất («{failed.get('label') or failed.get('kind') or failed.get('stage')}») bị lỗi"
                       + (f": {why}" if why else "") + ". Xem lỗi, sửa rồi chạy lại.",
                   do=[_do("job_status", f"cutkit job {q(w)}", work=w)])
        return _finish(out, f, "fix")

    has_plan = f["plan"]
    if not f["clips"] and not has_plan:
        if f["footageDir"]:
            out.update(state="ingest", who="agent", say="Đã có thư mục cảnh quay – quét để có ảnh xem nhanh và lời nói trong từng clip.",
                       do=[_do("footage_scan", f"cutkit ingest {q(w)}", work=w)])
            return _finish(out, f, "ingest")
        out.update(state="footage", who="user", say="Cần cảnh quay: xin người dùng thư mục video hoặc ảnh cho video này.",
                   ask=[_q("Cảnh quay của video này ở đâu?", ["Chọn một thư mục trên máy", "Dán link Google Drive công khai",
                                                              "Chưa có, để sau"])],
                   do=[_do("footage_scan", f"cutkit ingest {q(w)} --footage <thư mục>", work=w, footage="<thư mục>")])
        return _finish(out, f, "footage")
    if f["clipsNoDesc"] and not has_plan:
        out.update(state="describe", who="agent",
                   say=f"Mở từng tờ ảnh xem nhanh rồi viết một dòng mô tả cho {f['clipsNoDesc']} cảnh còn trống (trường «desc» trong ingest/clips.json).",
                   images=f["sheets"])
        return _finish(out, f, "describe")
    if not (f["brief"] or f["script"] or f["storyboard"] or has_plan):
        out.update(state="brief", who="user", say="Cần đề bài: hỏi người dùng video nói về gì, cho ai xem và đăng ở đâu.",
                   ask=[_q("Video này đăng ở đâu?", ["TikTok", "Facebook Reels", "YouTube Shorts", "Nhiều nơi"]),
                        _q("Video dài khoảng bao lâu?", ["15 giây", "30 giây", "45 giây", "60 giây"])],
                   do=[_do("brief_set", f"cutkit brief {q(w)} \"<đề bài>\"", work=w, text="<đề bài>")])
        return _finish(out, f, "brief")
    past_style = f["look"] or f["samplesSkipped"] or f["film"] or has_plan
    if not past_style:
        brief = f["brief"][:300] or "<đề bài>"
        out.update(state="style", who="user",
                   say="Đưa ba phong cách hợp đề bài, cho người dùng xem ba tờ ảnh mẫu rồi để họ tự chọn.",
                   do=[_do("style_pick", f"cutkit styles pick {q(brief)}", brief=brief),
                       _do("style_choose", f"cutkit styles choose {q(w)} <mã phong cách>", work=w, id="<mã phong cách>")],
                   rules=["LOOK-01", "STO-05", "STO-13"])
        return _finish(out, f, "style")
    if not (f["script"] or has_plan):
        out.update(state="script", who="agent",
                   say="Viết kịch bản theo đề bài (đúng kiểu kịch bản, có chi tiết cụ thể và một lý do để hành động), lưu vào script.txt rồi kiểm.",
                   do=[{"cli": f"cutkit step script_check {q(os.path.join(w, 'script.txt'))} --lang vi"}],
                   rules=["SCR-01", "SCR-02", "SCR-03", "SCR-05", "SCR-06", "SCR-07", "DAT-01"],
                   guide=os.path.join(kit.KIT, "docs", "scripting", "GUIDE.md"))
        return _finish(out, f, "script")
    past_voice = f["voiceTake"] or f["timeline"] or has_plan
    if f["script"] and not f["scriptApproved"] and not past_voice:
        out.update(state="approve_script", who="user",
                   say="Cho người dùng đọc kịch bản. Khi họ đồng ý thì ghi lại lần duyệt.",
                   ask=[_q("Kịch bản này được chưa?", ["Được, dùng bản này", "Sửa vài chỗ", "Viết lại theo hướng khác"])],
                   do=[_do("script_approve", f"cutkit approve {q(w)} script", work=w, what="script")],
                   images=[os.path.join(w, "script.txt")])
        return _finish(out, f, "approve_script")
    if not (f["voiceChoice"] or f["samplesSkipped"] or past_voice):
        out.update(state="voice_pick", who="user",
                   say="Cho người dùng nghe cùng một câu bằng vài giọng đọc rồi để họ chọn giọng.",
                   do=[_do("voice_audition", f"cutkit voices {q(w)}", work=w),
                       {"cli": f"cutkit step preview choose --work {q(w)} --voice <mã giọng>"}],
                   rules=["VO-01", "VO-06", "STO-05"])
        return _finish(out, f, "voice_pick")
    if not past_voice:
        if not f["elevenlabsKey"]:
            out.update(state="voice", who="user",
                       say="Cần khóa ElevenLabs để đọc lời dẫn. Nhờ người dùng tự dán khóa vào tệp .env.local – không hỏi khóa trong khung chat.")
            return _finish(out, f, "voice")
        out.update(state="voice", who="agent", say="Đọc lời dẫn một lượt liền bằng giọng đã chọn.",
                   do=[{"cli": f"cutkit step voice {q(os.path.join(w, 'script.txt'))} --work {q(w)}"}],
                   rules=["VO-01", "VO-02", "VO-05"])
        return _finish(out, f, "voice")
    if not (f["timeline"] or has_plan):
        out.update(state="timing", who="agent", say="Đặt lời đọc lên trục thời gian để có mốc từng chữ.",
                   do=[{"cli": f"cutkit step words --work {q(w)}"}])
        return _finish(out, f, "timing")
    if not has_plan or (f["template"] == "look-hf" and not f["film"]):
        look = f["look"] or "<mã phong cách>"
        out.update(state="film", who="agent",
                   say="Viết bảng phim film.json theo phong cách đã chọn: mỗi câu một cảnh, chọn cảnh theo vai câu và theo ảnh; rồi plan.json với mẫu look-hf.",
                   do=[_do("style_show", f"cutkit styles show {look}", id=look),
                       _do("film_check", f"cutkit check {q(w)}", work=w)],
                   rules=["LOOK-02", "LOOK-03", "LOOK-05", "LOOK-06", "VIS-10", "VIS-11"],
                   guide=os.path.join(kit.KIT, "looks", "README.md"))
        return _finish(out, f, "film")
    if not f["renderFresh"]:
        out.update(state="render", who="agent",
                   say="Kiểm bảng phim rồi dựng bản đầy đủ (chạy nền, mỗi lúc chỉ một bản dựng trên máy).",
                   do=[_do("film_check", f"cutkit check {q(w)}", work=w), _do("render_start", f"cutkit render {q(w)}", work=w)],
                   rules=["SYS-01", "STO-11"])
        return _finish(out, f, "render")
    if f["openNotes"]:
        out.update(state="revise", who="agent",
                   say=f"Người dùng còn {len(f['openNotes'])} ghi chú chưa xử lý – sửa đúng chỗ họ nói rồi dựng lại.",
                   do=[_do("revise_note", f"cutkit revise {q(w)}", work=w)])
        return _finish(out, f, "revise")
    if f["finalApproved"]:
        out.update(state="done", who=None, say=f"Video đã được duyệt bản «{f['finalApproved']}». Xong.")
        return _finish(out, f, "done")
    out.update(state="review", who="agent",
               say="Đã có bản dựng. Chạy cổng duyệt hình, tự mở các tờ khung hình để nhìn, rồi mới đưa người dùng xem.",
               do=[_do("review_run", f"cutkit check {q(w)} --review", work=w)],
               videos=[f["renders"][-1]], images=sorted(glob.glob(os.path.join(w, "review", "*.jpg")) + glob.glob(os.path.join(w, "render", "review", "*.jpg"))),
               rules=["QA-01", "QA-02", "QA-03"])
    return _finish(out, f, "review")


def _ts(iso):
    import datetime
    try:
        return datetime.datetime.fromisoformat(str(iso)).timestamp()
    except ValueError:
        return 0.0


def _fresh_failure(work, f):
    """The latest failed/interrupted job or step – unless something newer (a render, a plan) shows it was dealt with."""
    newest = max([_mtime(p) for p in f["renders"]] + [_mtime(os.path.join(work, "plan.json")), _mtime(os.path.join(work, "film.json"))])
    cands = []
    j = jobs.latest(work)
    if j and j.get("state") in ("failed", "interrupted"):
        cands.append((_ts(j.get("endedAt") or j.get("startedAt")), j))
    s = jobs.step_status(work)
    if s and s["state"] in ("failed", "interrupted"):
        cands.append((_ts(s.get("updatedAt")), s))
    cands = [c for c in cands if c[0] > newest]
    return max(cands, key=lambda c: c[0])[1] if cands else None


def _finish(out, f, state):
    i = ORDER.index(state) if state in ORDER else 0
    out["done"] = ORDER[:i] if state in ORDER else []
    out["facts"] = {k: v for k, v in f.items() if k not in ("openNotes",)} | {"openNotes": len(f["openNotes"])}
    out.setdefault("who", None)
    from . import ext
    g = ext.guide(state, out["facts"])          # Studio: the server's guide for this industry and style
    if g:
        out["guideText"] = g
    return out
