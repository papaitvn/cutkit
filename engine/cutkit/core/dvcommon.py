"""dvcommon – phần dùng chung cho mọi script cutkit (đường dẫn, ffprobe, khóa ElevenLabs, JSON).

Mọi script trong scripts/ chạy bằng `.venv/bin/python -I scripts/<x>.py`, nên mỗi script tự chèn
thư mục scripts/ vào sys.path rồi `import dvcommon`.
"""
import json
import os
import subprocess
import sys
import unicodedata

from cutkit import app as _app  # noqa: E402

ROOT = _app.ROOT                                      # gốc cutkit = $CUTKIT_APP (cutkit/app.py – không suy từ __file__)
SCRIPTS = _app.SCRIPTS                                # scripts/ chỉ còn lớp nối tương thích (shim)
# Không gian làm việc của người dùng (video + thương hiệu khách): $CUTKIT_HOME, mặc định ~/Cutkit
HOME = os.path.abspath(os.path.expanduser(os.environ.get("CUTKIT_HOME") or "~/Cutkit"))
WORK = os.path.join(HOME, "work")
BRANDS = os.path.join(HOME, "brands")
VIDEO_EXT = {".mov", ".mp4", ".m4v", ".avi", ".mkv", ".mts", ".m2ts", ".3gp", ".webm"}
DASHES = {"-", "–", "—", "--", "−"}
LAST_ERROR = None          # thông báo của lần die() gần nhất – để ghi vào status.json khi một bước thất bại


def die(msg, code=1):
    global LAST_ERROR
    LAST_ERROR = str(msg)
    print(f"LỖI: {msg}", file=sys.stderr)
    sys.exit(code)


def render_busy():
    """Có tiến trình DỰNG thật đang chạy trên máy không (SYS-01: mỗi lúc một bản dựng). Chỉ tính tiến trình mà chương
    trình chạy là python/node với đối số là render.py / hyperframes render / remotion render – không tính shell hay lệnh
    nào chỉ NHẮC tới các chữ đó (pgrep -f từng nhận nhầm chính lệnh kiểm tra là một bản dựng)."""
    import re
    import subprocess as _sp
    out = _sp.run(["ps", "-axo", "pid=,stat=,command="], capture_output=True, text=True).stdout
    hits = []
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s+(\S+)\s+(.*)", line)
        if not m or "Z" in m.group(2) or int(m.group(1)) == os.getpid():
            continue
        argv = m.group(3).split()
        if not argv:
            continue
        exe = os.path.basename(argv[0]).lower()
        if not re.match(r"(python[\d.]*|node|cutkit)$", exe):
            continue
        rest = " ".join(argv[1:])
        if re.search(r"(^|[\s/])render\.py(\s|$)", rest) or re.search(r"(^|\s)step\s+render(\s|$)", rest) or re.search(r"hyperframes\S*\s+render(\s|$)", rest) or re.search(r"remotion\S*\s+render(\s|$)", rest):
            hits.append(int(m.group(1)))
    return hits


_STATUS_LAST = {}


def status(work, stage, state="running", label=None, percent=None, **kw):
    """Trạng thái THẬT của bước đang chạy cho Cutkit Studio (ONB-01): ghi đè <work>/status.json (ghi nguyên tử) và thêm một
    dòng vào <work>/activity.jsonl mỗi khi bước/trạng thái/nhãn đổi (không thêm cho từng phần trăm).
    stage: ingest | voice | cut | stills | validate | build | check | render | mix | qa | review | preview …
    state: running | done | failed.  percent: 0–100 của TOÀN BỘ lần chạy (None = chưa biết)."""
    import json as _json, time as _time
    if not work or not os.path.isdir(work):
        return
    now = _time.strftime("%Y-%m-%dT%H:%M:%S")
    prev = _STATUS_LAST.get(work) or {}
    st = {"stage": stage, "state": state, "label": label or stage, "percent": None if percent is None else round(float(percent), 1),
          "pid": os.getpid(), "startedAt": prev.get("startedAt") or now, "stageStartedAt": prev.get("stageStartedAt") if prev.get("stage") == stage else now,
          "updatedAt": now, **kw}
    try:
        tmp = os.path.join(work, f".status.{os.getpid()}.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            _json.dump(st, f, ensure_ascii=False)
        os.replace(tmp, os.path.join(work, "status.json"))
        if (prev.get("stage"), prev.get("state"), prev.get("label")) != (stage, state, st["label"]):
            with open(os.path.join(work, "activity.jsonl"), "a", encoding="utf-8") as f:
                f.write(_json.dumps({"at": now, "who": "cutkit", "stage": stage, "state": state, "text": st["label"],
                                     **({"output": kw["output"]} if kw.get("output") else {}),
                                     **({"error": kw["error"]} if kw.get("error") else {})}, ensure_ascii=False) + "\n")
    except OSError:
        pass
    _STATUS_LAST[work] = st


def info(msg):
    print(msg, flush=True)


def load_json(path, default=None):
    if not os.path.exists(path):
        if default is not None:
            return default
        die(f"không thấy file {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def home_path(rel):
    """Đường dẫn tương đối kiểu 'work/<slug>' hay 'brands/<slug>/brand.json' → tuyệt đối.

    Thứ tự: $CUTKIT_HOME (mặc định ~/Cutkit) → gốc cutkit (brands/_demo đi kèm repo).
    Không thấy ở đâu thì trả về bản trong $CUTKIT_HOME (nơi sẽ tạo mới)."""
    rel = os.path.expanduser(rel)
    if os.path.isabs(rel):
        return rel
    for base in (HOME, ROOT):
        cand = os.path.join(base, rel)
        if os.path.exists(cand):
            return cand
    return os.path.join(HOME, rel)


def brand_path(rel, work=None):
    """plan["brand"] → brand.json tuyệt đối (CUTKIT_HOME, gốc cutkit, rồi thư mục chứa plan)."""
    if not rel:
        return None
    p = home_path(rel)
    if not os.path.exists(p) and work and not os.path.isabs(rel):
        alt = os.path.join(work, rel)
        if os.path.exists(alt):
            return alt
    return p


def taste_event(kind, work=None, by="người dùng", **fields):
    """Preference memory (WP4): append one event to $CUTKIT_HOME/taste/events.jsonl – never inside the kit. Kinds: pick (sample /
    voice chosen), swap (build-plan card changed: from → to), confirm (build plan), approve / reject (a version), note.
    Context (industry, brand, project, edit system) is read from the video folder. Machine choices (auto mode, tests) are tagged
    with `by` so distilling can ignore them. Never raises: a logging failure must not break a build."""
    import datetime
    import tempfile
    if os.environ.get("CUTKIT_TASTE") != "force" and ("unittest" in sys.modules or (work and os.path.realpath(work).startswith(
            os.path.realpath(tempfile.gettempdir())))):
        return None                                     # tests and throw-away folders never write the owner's taste log
    try:
        ev = {"at": datetime.datetime.now().isoformat(timespec="seconds"), "kind": kind, "by": by}
        if work:
            es = load_json(os.path.join(work, "edit-system.json"), {}) or {}
            sysd = es.get("system") or {}
            st = load_json(os.path.join(work, "studio.json"), {}) or {}
            ev.update(work=os.path.basename(os.path.normpath(work)), industry=sysd.get("industry"), system=sysd.get("row"),
                      family=(sysd.get("family") or {}).get("id"), brand=st.get("brand"), project=st.get("project"))
            if not ev.get("project"):
                parts = os.path.normpath(work).split(os.sep)
                if "projects" in parts and parts.index("projects") + 1 < len(parts):
                    ev["project"] = parts[parts.index("projects") + 1]
        ev.update({k: v for k, v in fields.items() if v is not None})
        d = os.path.join(HOME, "taste")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "events.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        return ev
    except Exception:  # noqa: BLE001
        return None


def work_dir(arg):
    """--work có thể là 'work/<slug>' (tính từ $CUTKIT_HOME hoặc thư mục hiện tại) hoặc đường dẫn tuyệt đối."""
    arg = os.path.expanduser(arg)
    if os.path.isabs(arg):
        return arg
    cand = os.path.abspath(arg)
    if os.path.isdir(cand) or arg.startswith("."):
        return cand
    return home_path(arg)


def step_cmd(name, *args):
    """argv that runs another Cutkit step as `cutkit step <name> …` (compiled binary or source tree) – never `python x.py`."""
    return _app.step_cmd(name, *args)


def run(cmd, check=True, capture=True):
    r = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE if capture else None, text=True)
    if check and r.returncode != 0:
        die(f"lệnh thất bại ({r.returncode}): {' '.join(map(str, cmd))[:300]}\n{(r.stderr or '')[-1500:]}")
    return r


def ffprobe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path])
    return json.loads(r.stdout)


def media_duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def nfc(s):
    return unicodedata.normalize("NFC", s)


PUNCT = ".,;:!?…\"“”'‘’()[]«»"


def norm_word(w):
    """So khớp chữ: NFC, chữ thường, bỏ dấu câu hai đầu."""
    return nfc(w).strip(PUNCT).lower()


def read_env_key(name="ELEVENLABS_API_KEY"):
    """Đọc khóa từ <gốc cutkit>/.env.local, rồi $CUTKIT_HOME/.env.local, rồi biến môi trường. Không bao giờ in khóa."""
    for p in (os.path.join(ROOT, ".env.local"), os.path.join(HOME, ".env.local")):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("export "):
                        line = line[7:]
                    if line.startswith(name + "="):
                        v = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if v:
                            return v
    v = os.environ.get(name)
    if v:
        return v
    die(f"thiếu {name} (đặt trong <gốc cutkit>/.env.local, $CUTKIT_HOME/.env.local hoặc biến môi trường)")


def words_from_alignment(d, offset=0.0):
    """Ghép mốc từng ký tự (ElevenLabs with-timestamps) thành chữ; bỏ token chỉ là gạch ngang."""
    out, cur, cs, pe = [], "", None, None
    for c, a, b in zip(d["characters"], d["character_start_times_seconds"], d["character_end_times_seconds"]):
        if c.isspace():
            if cur:
                out.append((cur, cs, pe))
                cur = ""
        else:
            if not cur:
                cs = a
            cur += c
            pe = b
    if cur:
        out.append((cur, cs, pe))
    return [{"w": nfc(w), "s": round(a + offset, 3), "e": round(b + offset, 3)} for w, a, b in out if w not in DASHES]


def plan_paths(plan_path):
    """Trả về (plan, work_dir) – mọi đường dẫn trong plan tính từ thư mục chứa plan.json."""
    plan_path = plan_file(plan_path)
    return load_json(plan_path), os.path.dirname(plan_path)


def plan_file(p):
    """Đường dẫn plan.json: tuyệt đối, tương đối với thư mục hiện tại nếu có, không thì tính từ $CUTKIT_HOME."""
    p = os.path.expanduser(p)
    if os.path.isabs(p):
        return p
    if os.path.exists(p):
        return os.path.abspath(p)
    return home_path(p)


def resolve(work, p):
    return p if os.path.isabs(p) else os.path.join(work, p)
