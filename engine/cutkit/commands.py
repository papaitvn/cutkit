"""One function per verb. The CLI prints what these return; the MCP server returns the same dict as the tool result.

Every result has `ok` and `say` (one short Vietnamese line for the agent to pass on in its own words). A step that the
rebuild plan has not delivered yet answers `{ok: false, notYet: true, say: …}` – it never pretends.
Image results are always absolute file paths (`images`).
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import unicodedata

from . import __version__, jobs, kit, workflow


def not_yet(what, when="Day 2–3", **extra):
    return {"ok": False, "notYet": True, "say": f"Chưa làm được: {what} (dự kiến {when}).", **extra}


# ---------------------------------------------------------------- doctor / setup
def _ver(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return None


def _chrome():
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if os.path.exists(c):
            return c
    for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(c):
            return shutil.which(c)
    return None


def doctor():
    checks = []

    def add(cid, label, ok, detail="", fix="", required=True):
        checks.append({"id": cid, "label": label, "ok": bool(ok), "required": required, "detail": detail or "",
                       "fix": "" if ok else fix})

    from . import app
    if app.COMPILED:                     # compiled bundle: Python and its libraries are inside the binary
        def _imp(m):
            try:
                __import__(m)
                return True
            except ImportError:
                return False
        add("venv", "Môi trường Python của Cutkit", True, f"bản biên dịch ({sys.executable})")
        add("python-libs", "Thư viện Python (numpy, Pillow)", _imp("numpy") and _imp("PIL"), "", "Cài lại Cutkit.")
        mcp_ok = _imp("mcp")
    else:
        venv = os.path.exists(os.path.join(kit.KIT, ".venv"))
        add("venv", "Môi trường Python của Cutkit", venv, kit.python(), "Chạy «cutkit setup --run».")
        mods = subprocess.run([kit.python(), "-I", "-c", "import numpy, PIL"], capture_output=True).returncode == 0
        add("python-libs", "Thư viện Python (numpy, Pillow)", mods, "", "Chạy «cutkit setup --run».")
        mcp_ok = subprocess.run([kit.python(), "-I", "-c", "import mcp"], capture_output=True).returncode == 0
    add("mcp", "Gói MCP (cho «cutkit mcp»)", True, "bộ MCP chính thức" if mcp_ok else "dùng bộ MCP dựng sẵn trong Cutkit")
    node = _ver(["node", "--version"])
    major = int(re.sub(r"\D", "", node.split(".")[0]) or 0) if node else 0
    add("node", "Node.js 22 trở lên", major >= 22, node or "chưa cài", "Cài Node.js 22 (nodejs.org) rồi kiểm lại.")
    hf = os.path.exists(os.path.join(kit.KIT, "node_modules", ".bin", "hyperframes"))
    add("hyperframes", "Bộ dựng HyperFrames", hf, "", "Chạy «cutkit setup --run» (cài gói Node của Cutkit).")
    for tool in ("ffmpeg", "ffprobe"):
        p = shutil.which(tool)
        add(tool, tool, p, p or "chưa cài", "Cài ffmpeg (macOS: brew install ffmpeg) rồi kiểm lại.")
    ch = _chrome()
    add("chrome", "Google Chrome", ch, ch or "chưa thấy", "Cài Google Chrome rồi kiểm lại.")
    home = kit.home()
    add("home", "Thư mục làm việc", True, home + ("" if os.path.isdir(home) else " (sẽ được tạo khi làm video đầu tiên)"))
    add("elevenlabs", "Khóa ElevenLabs (đọc lời dẫn)", workflow._has_key(), "",
        f"Tự dán khóa vào {os.path.join(home, '.env.local')} dạng ELEVENLABS_API_KEY=… – không gửi khóa trong khung chat.",
        required=False)
    bad = [c for c in checks if not c["ok"] and c["required"]]
    soft = [c for c in checks if not c["ok"] and not c["required"]]
    say = ("Máy đã sẵn sàng." if not bad else "Còn thiếu: " + ", ".join(c["label"] for c in bad) + ".") + (
        " Chưa có: " + ", ".join(c["label"] for c in soft) + " – vẫn làm thử được, cần khi đọc lời dẫn thật." if soft else "")
    return {"ok": not bad, "say": say, "version": __version__, "kit": kit.KIT, "home": home, "checks": checks}


def setup(run=False):
    d = doctor()
    missing = [c["id"] for c in d["checks"] if not c["ok"] and c["id"] in ("venv", "python-libs", "hyperframes")]
    if not missing or not run:
        d["say"] = d["say"] + ("" if not missing else " Chạy «cutkit setup --run» để cài phần còn thiếu.")
        return d
    if os.name != "posix":
        return not_yet("cài tự động trên Windows", "Day 4–5", checks=d["checks"])
    r = subprocess.run(["bash", os.path.join(kit.SCRIPTS, "setup.sh")], cwd=kit.KIT, capture_output=True, text=True)
    d2 = doctor()
    d2["setupExit"] = r.returncode
    d2["setupTail"] = (r.stdout + r.stderr).strip().splitlines()[-12:]
    return d2


# ---------------------------------------------------------------- styles
def _looks():
    from .styles import look as LK
    return LK


def _look_card(lk):
    d = lk["_dir"]
    sheet = os.path.join(d, "posters", "_sheet.jpg")
    reel = os.path.join(d, "posters", "_reel.mp4")
    return {"id": lk["id"], "name": lk.get("name_vi"), "tagline": lk.get("tagline_vi"), "energy": lk.get("energy"),
            "scenes": len(lk.get("scenes") or []), "industries": lk.get("industries") or [],
            "sheet": sheet if os.path.exists(sheet) else None, "reel": reel if os.path.exists(reel) else None}


def styles(action="list", brief=None, id=None, work=None, industry=None):
    LK = _looks()
    if action == "list":
        cards = [_look_card(lk) for lk in LK.all_looks()]
        return {"ok": True, "say": f"Có {len(cards)} phong cách.", "styles": cards, "images": [c["sheet"] for c in cards if c["sheet"]]}
    if action == "pick":
        if not brief:
            return {"ok": False, "say": "Cần đề bài để chọn phong cách."}
        r = LK.pick(brief, industry=industry)
        if not r:
            return {"ok": False, "say": "Chưa có phong cách nào trên máy."}
        by_id = {lk["id"]: lk for lk in LK.all_looks()}
        ids = [r["main"], *r.get("alternates", [])]
        cards = [_look_card(by_id[i]) for i in ids if i in by_id]
        sure = (r.get("why") or {}).get("confident")
        say = ("Ba phong cách cho đề bài này – cho người dùng xem ba tờ ảnh mẫu rồi để họ chọn."
               if sure else "Đề bài chưa khớp rõ ngành nào – cho người dùng xem ba tờ ảnh mẫu và để họ chọn, đừng chọn thay.")
        return {"ok": True, "say": say, "main": r["main"], "why": r.get("why"), "styles": cards,
                "images": [c["sheet"] for c in cards if c["sheet"]]}
    if action == "show":
        if not id:
            return {"ok": False, "say": "Cần mã phong cách."}
        code, out, err = kit.run_script("look", "show", id, timeout=60)
        if code:
            return {"ok": False, "say": (err.strip().splitlines() or ["Không thấy phong cách này."])[-1].removeprefix("LỖI: ")}
        lk = next((x for x in LK.all_looks() if x["id"] == id), None)
        card = _look_card(lk) if lk else {}
        posters = sorted(glob.glob(os.path.join(lk["_dir"], "posters", "*.jpg"))) if lk else []
        return {"ok": True, "say": f"Bảng cảnh của phong cách «{card.get('name') or id}».", "style": card, "table": out,
                "images": posters}
    if action == "choose":
        w = kit.work_path(work)
        if not w or not os.path.isdir(w):
            return {"ok": False, "say": "Không thấy thư mục video."}
        from .styles import lookpath as LP
        if not id or not LP.look_dir(id):
            return {"ok": False, "say": f"Không có phong cách «{id}» trên máy."}
        p = os.path.join(w, "choices.json")
        ch = kit.jload(p, {}) or {}
        ch.update(look=id, by="người dùng", at=kit.now())
        kit.jsave(p, ch)
        return {"ok": True, "say": f"Đã ghi phong cách «{id}» cho video này.", "next": workflow.next_step(w)}
    return {"ok": False, "say": f"Không rõ việc «{action}» (dùng list, pick, show hoặc choose)."}


# ---------------------------------------------------------------- new / brief / approve
def _slugify(name):
    s = unicodedata.normalize("NFD", str(name).replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:50].strip("-") or "video"


def _write_brief(w, text=None, platform=None, duration=None, lang=None):
    if text is not None and str(text).strip():
        with open(os.path.join(w, "brief.txt"), "w", encoding="utf-8") as f:
            f.write(str(text).strip() + "\n")
    p = os.path.join(w, "brief.json")
    b = kit.jload(p, {}) or {}
    for k, v in (("platform", platform), ("duration", duration), ("lang", lang)):
        if v not in (None, ""):
            b[k] = v
    if b:
        kit.jsave(p, b)


def new(name, brief=None, footage=None, brand=None, project=None, platform=None, duration=None, lang=None):
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:80]
    if not name:
        return {"ok": False, "say": "Hãy đặt tên cho video."}
    if footage:
        footage = os.path.abspath(os.path.expanduser(footage))
        if not os.path.isdir(footage):
            return {"ok": False, "say": f"Không thấy thư mục cảnh quay: {footage}"}
    slug = _slugify(name).lstrip("_") or "video"
    if project:
        code, out, err = kit.run_script("project", "add-video", project, slug, "--title", name, timeout=60)
        if code:
            return {"ok": False, "say": (err.strip().splitlines() or ["Không thêm được video vào dự án."])[-1].removeprefix("LỖI: ")}
        m = re.search(r"^thư mục video: (.+)$", out, re.M)
        w = m.group(1).strip() if m else os.path.join(kit.home(), "projects", project, "videos", slug)
    else:
        base, i = os.path.join(kit.home(), "work"), 2
        w = os.path.join(base, slug)
        while os.path.exists(w):
            w, i = os.path.join(base, f"{slug}-{i}"), i + 1
    os.makedirs(w, exist_ok=True)
    meta = kit.jload(os.path.join(w, "studio.json"), {}) or {}
    meta.update({"name": name, "brand": brand or meta.get("brand"), "created": meta.get("created") or kit.now()})
    if project:
        meta["project"] = project
    if footage:
        meta["footage"] = footage
    kit.jsave(os.path.join(w, "studio.json"), meta)
    _write_brief(w, brief, platform, duration, lang)
    return {"ok": True, "say": f"Đã tạo video «{name}».", "work": w, "next": workflow.next_step(w)}


def brief(work, text=None, platform=None, duration=None, lang=None):
    w = kit.work_path(work)
    if not w or not os.path.isdir(w):
        return {"ok": False, "say": "Không thấy thư mục video."}
    if not (text or platform or duration or lang):
        return {"ok": True, "say": "Đề bài hiện tại.", "brief": kit.read_text(os.path.join(w, "brief.txt")).strip(),
                "meta": kit.jload(os.path.join(w, "brief.json"), {})}
    _write_brief(w, text, platform, duration, lang)
    return {"ok": True, "say": "Đã ghi đề bài.", "next": workflow.next_step(w)}


def approve(work, what="script", by="người dùng"):
    w = kit.work_path(work)
    if not w or not os.path.isdir(w):
        return {"ok": False, "say": "Không thấy thư mục video."}
    if what != "script":
        return not_yet("duyệt bản cuối từ dòng lệnh – hiện duyệt trong Studio", "Day 2–3")
    sha = kit.script_sha(w)
    if not sha:
        return {"ok": False, "say": "Chưa có kịch bản để duyệt."}
    p = os.path.join(w, "approvals.json")
    a = kit.jload(p, {}) or {}
    a["script"] = {"by": by, "at": kit.now(), "sha": sha}
    kit.jsave(p, a)
    return {"ok": True, "say": "Đã ghi lần duyệt kịch bản. Sửa kịch bản sau lúc này thì phải duyệt lại.", "next": workflow.next_step(w)}


# ---------------------------------------------------------------- ingest / render / check / job
def _work_or_fail(work):
    w = kit.work_path(work)
    return (w, None) if w and os.path.isdir(w) else (None, {"ok": False, "say": "Không thấy thư mục video."})


def ingest(work, footage=None, stills=False, grid=False, wait=False):
    w, bad = _work_or_fail(work)
    if bad:
        return bad
    meta = kit.jload(os.path.join(w, "studio.json"), {}) or {}
    src = os.path.abspath(os.path.expanduser(footage)) if footage else meta.get("footage")
    if not src or not os.path.isdir(src):
        return {"ok": False, "say": "Cần thư mục cảnh quay (thêm --footage <thư mục>)."}
    if footage:
        meta["footage"] = src
        kit.jsave(os.path.join(w, "studio.json"), meta)
    b = jobs.busy(w)
    if b:
        return {"ok": False, "say": "Video này đang có một việc chạy – chờ xong rồi quét.", "job": b}
    args = [src, "--work", w] + (["--stills"] if stills else []) + (["--grid"] if grid else [])
    cmd = kit.low_priority(kit.script_cmd("ingest", *args))
    if wait:
        code = subprocess.call(cmd, cwd=kit.KIT, env=kit.child_env())
        return {"ok": code == 0, "say": "Đã quét xong cảnh quay." if code == 0 else "Quét cảnh quay bị lỗi.",
                "next": workflow.next_step(w)}
    j = jobs.start(w, "ingest", [cmd], "Quét cảnh quay")
    return {"ok": True, "say": "Đang quét cảnh quay (chạy nền). Hỏi lại bằng «cutkit job» sau ít phút.", "job": _job_view(j)}


def _plan(w):
    p = os.path.join(w, "plan.json")
    return p if os.path.exists(p) else None


def render(work, quality=None, check_only=False, wait=False):
    w, bad = _work_or_fail(work)
    if bad:
        return bad
    plan = _plan(w)
    if not plan:
        return {"ok": False, "say": "Chưa có plan.json – chưa dựng được.", "next": workflow.next_step(w)}
    b = jobs.busy(w)
    if b:
        return {"ok": False, "say": "Video này đang có một việc chạy – chờ xong rồi dựng.", "job": b}
    from .core import dvcommon as C
    if C.render_busy():
        return {"ok": False, "say": "Máy đang dựng một video khác – mỗi lúc chỉ một bản dựng. Chờ xong rồi dựng tiếp.", "busy": True}
    args = [plan, "--workers", "2"] + (["--quality", quality] if quality else []) + (["--check-only"] if check_only else [])
    cmd = kit.low_priority(kit.script_cmd("render", *args))
    if wait:
        code = subprocess.call(cmd, cwd=kit.KIT, env=kit.child_env())
        return {"ok": code == 0, "say": "Đã dựng xong." if code == 0 else "Dựng bị lỗi – xem lỗi ở trên.", "next": workflow.next_step(w)}
    j = jobs.start(w, "render", [cmd], "Kiểm bản dựng" if check_only else "Dựng bản đầy đủ")
    return {"ok": True, "say": "Đã bắt đầu dựng (chạy nền). Hỏi tiến độ bằng «cutkit job».", "job": _job_view(j)}


def _job_view(j):
    return {k: j.get(k) for k in ("id", "kind", "label", "state", "startedAt", "endedAt", "exitCode", "log", "tail") if j.get(k) is not None}


def job(work):
    w, bad = _work_or_fail(work)
    if bad:
        return bad
    j = jobs.latest(w)
    st = jobs.step_status(w)
    if not j and not st:
        return {"ok": True, "say": "Video này chưa có việc nào chạy.", "job": None}
    view = _job_view(j) if j else None
    state = (j or {}).get("state")
    pct = (st or {}).get("percent") if (st or {}).get("state") == "running" else None
    if state == "running" or (st and st["state"] == "running"):
        label = (st or {}).get("label") if st and st["state"] == "running" else (j or {}).get("label")
        say = f"Đang chạy «{label}»" + (f" – {round(pct)}%" if isinstance(pct, (int, float)) else "") + "."
    elif state == "done" or (not j and st and st["state"] == "done"):
        say = "Việc gần nhất đã xong."
    else:
        say = "Việc gần nhất bị lỗi hoặc bị dừng giữa chừng – xem «tail» và log."
    out = {"ok": True, "say": say, "job": view, "step": st}
    if st and st.get("output") and os.path.exists(str(st["output"])):
        out["output"] = st["output"]
    return out


def _json_out(text):
    import json
    s = text.strip()
    i = s.find("{")
    try:
        return json.loads(s[i:]) if i >= 0 else None
    except ValueError:
        return None


def check(work, review=False):
    w, bad = _work_or_fail(work)
    if bad:
        return bad
    plan = _plan(w)
    if not plan:
        return {"ok": False, "say": "Chưa có plan.json để kiểm.", "next": workflow.next_step(w)}
    res = {"ok": True, "checks": {}, "images": []}
    code, out, err = kit.run_script("validate", plan, "--json", timeout=90)
    res["checks"]["validate"] = {"exit": code, "result": _json_out(out), "stderr": err.strip()[-800:] or None}
    if os.path.exists(os.path.join(w, "film.json")) or (kit.jload(plan, {}) or {}).get("template") == "look-hf":
        code2, out2, err2 = kit.run_script("film_check", plan, "--json", timeout=90)
        res["checks"]["film"] = {"exit": code2, "result": _json_out(out2), "stderr": err2.strip()[-800:] or None}
    failed = [k for k, v in res["checks"].items() if v["exit"] != 0]
    res["ok"] = not failed
    res["say"] = "Kế hoạch dựng qua kiểm tra." if not failed else "Có lỗi cần sửa ở: " + ", ".join(
        {"validate": "plan.json", "film": "film.json"}[k] for k in failed) + "."
    if review:
        vids = workflow._renders(w)
        if not vids:
            res["review"] = {"ok": False, "say": "Chưa có bản dựng để duyệt hình."}
        else:
            main = [v for v in vids if os.path.basename(os.path.dirname(v)) == "render"]
            vid = (main or vids)[-1]
            sheet = os.path.join(os.path.dirname(vid), "review", "sheet.jpg")       # review.py check writes it next to the film
            cmds = [kit.low_priority(kit.script_cmd("review", "check", vid, "--json"))]
            j = jobs.start(w, "review", cmds, "Duyệt hình bản dựng", ok_codes=(0, 1))     # exit 1 = some measure failed: a finding
            res["review"] = {"ok": True, "say": "Đang duyệt hình (chạy nền). Xong thì đọc kết quả trong job_status và tự mở tờ khung hình để nhìn.",
                             "job": _job_view(j), "video": vid, "sheet": sheet}
            res["images"] = [p for p in (sheet,) if os.path.exists(p)]
    return res


# ---------------------------------------------------------------- revise
def revise(work, note=None, at=None, version=None):
    w, bad = _work_or_fail(work)
    if bad:
        return bad
    p = os.path.join(w, "notes.json")
    notes = kit.jload(p, []) or []
    if note:
        nid = "n" + kit.now().replace("-", "").replace(":", "").replace("T", "")[2:] + f"{len(notes):02d}"
        try:
            t = float(at) if at not in (None, "") else None
        except ValueError:
            return {"ok": False, "say": "Mốc thời gian phải là số giây, ví dụ 12.5."}
        notes.append({"id": nid, "t": t, "version": version, "text": str(note).strip(), "at": kit.now(), "done": False, "reply": ""})
        kit.jsave(p, notes)
    open_ = [n for n in notes if isinstance(n, dict) and not n.get("done")]
    res = {"ok": True, "notes": open_,
           "say": (f"Còn {len(open_)} ghi chú chưa xử lý. Sửa đúng chỗ người dùng nói trong film.json, chạy «cutkit check» rồi dựng lại; "
                   "mỗi góp ý mới thành một luật trong RULES.md.") if open_ else "Không còn ghi chú nào chưa xử lý.",
           "guide": os.path.join(kit.KIT, "looks", "README.md"), "rules": ["LOOK-06"]}
    res["auto"] = not_yet("tự áp ghi chú vào film.json – hiện trợ lý sửa tay theo ghi chú", "Day 2–3")
    return res


# ---------------------------------------------------------------- voices / samples (STO-05: samples first)
def voices(work, gender=None, voice_ids=None):
    """Same sentence in a few voices (preview.py voices) – a background job; the files land in voice/audition/."""
    w, bad = _work_or_fail(work)
    if bad:
        return bad
    script = os.path.join(w, "script.txt")
    if not kit.read_text(script, 200).strip():
        return {"ok": False, "say": "Chưa có kịch bản (script.txt) để đọc thử."}
    if not workflow._has_key():
        return {"ok": False, "say": "Cần khóa ElevenLabs để đọc thử. Nhờ người dùng tự dán khóa vào tệp .env.local – không hỏi khóa trong khung chat."}
    args = ["voices", script, "--work", w] + (["--gender", gender] if gender else []) + (["--voices", voice_ids] if voice_ids else [])
    j = jobs.start(w, "voices", [kit.script_cmd("preview", *args)], "Đọc thử vài giọng")
    return {"ok": True, "say": "Đang đọc thử vài giọng (chạy nền). Xong thì cho người dùng nghe các tệp trong voice/audition/.",
            "job": _job_view(j), "folder": os.path.join(w, "voice", "audition")}


def sample(work, id="A", label=None, seconds=9.0, plan=None):
    """A 5–10 s opening in the chosen style (preview.py cut + make) – a background render, one at a time on the machine."""
    w, bad = _work_or_fail(work)
    if bad:
        return bad
    src = plan or _plan(w)
    if not src or not os.path.exists(src):
        return {"ok": False, "say": "Chưa có plan.json để cắt một đoạn mẫu.", "next": workflow.next_step(w)}
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", str(id)):
        return {"ok": False, "say": "Mã mẫu chỉ gồm chữ, số, gạch nối (vd A, B)."}
    if jobs.busy(w):
        return {"ok": False, "say": "Video này đang có một việc chạy – chờ xong rồi làm mẫu."}
    from .core import dvcommon as C
    if C.render_busy():
        return {"ok": False, "say": "Máy đang dựng một video khác – mỗi lúc chỉ một bản dựng. Chờ xong rồi làm mẫu.", "busy": True}
    out = os.path.join(w, "previews", id, "plan.json")
    cmds = [kit.script_cmd("preview", "cut", "--plan", src, "--seconds", seconds, "--out", out),
            kit.low_priority(kit.script_cmd("preview", "make", "--work", w, "--id", id, "--label", label or id))]
    j = jobs.start(w, "sample", cmds, f"Làm mẫu {id}")
    return {"ok": True, "say": f"Đang làm đoạn mẫu {id} dài khoảng {seconds:g} giây (chạy nền). Hỏi tiến độ bằng «cutkit job».",
            "job": _job_view(j), "folder": os.path.join(w, "previews", id)}


def rule_add(note):
    return not_yet("biến góp ý thành bản nháp luật – hiện trợ lý tự ghi vào RULES.md theo SKILL.md", "sau ra mắt", note=note)


# ---------------------------------------------------------------- status / next
def _videos():
    home = kit.home()
    out = []
    for pat in (os.path.join(home, "work", "*"), os.path.join(home, "projects", "*", "videos", "*")):
        for d in sorted(glob.glob(pat)):
            if os.path.isdir(d) and not os.path.basename(d).startswith("."):
                meta = kit.jload(os.path.join(d, "studio.json"), {}) or {}
                out.append({"work": d, "name": meta.get("name") or os.path.basename(d)})
    return out


def status():
    """Machine check + edition + the videos in $CUTKIT_HOME (plan § 3.4 `cutkit_status`). Licence: Studio adds it (ext.py)."""
    d = doctor()
    vids = _videos()
    for v in vids[:30]:
        n = workflow.next_step(v["work"])
        v.update(state=n.get("state"), who=n.get("who"))
    from . import ext
    d.update(edition=ext.edition(), videos=vids, licence=ext.licence_state())
    d["say"] = d["say"] + (f" Có {len(vids)} video." if vids else " Chưa có video nào.")
    return d


def next_(work):
    return workflow.next_step(work)
