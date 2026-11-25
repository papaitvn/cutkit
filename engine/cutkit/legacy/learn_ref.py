"""learn_ref – học từ video tham khảo người dùng thích (SCR-07): cách nói, cấu trúc, nhịp dựng → mẫu trừu tượng trong kho.

Learn from reference videos the user likes (TikTok / Reels / Shorts / YouTube or a local file): extract how they talk
and how they are cut, let an agent abstract the pattern, and store ONLY the pattern (paraphrased, no line longer than
~8 words, no media) in data/reference-patterns.csv so brainstorm.py can show it when Cutkit writes a new script.
The media and analysis stay local in $CUTKIT_HOME/refs/<id>/ (never inside the kit, never committed).
Process + copyright rule: docs/scripting/REFERENCES.md.

Commands:
  add <url-or-file> [--industry ID] [--note "why the user likes it"] [--id ID] [--symlink]
        URL → yt-dlp (best ≤1080p mp4 + info JSON trimmed to meta.json). Local file → hard link (else copy).
        Never downloads anything unless an explicit URL is given.
  analyze <id> [--lang auto|vi|en] [--no-stt] [--scene 0.3]
        transcript with word timestamps (ElevenLabs scribe_v1 – same helper as ingest.py; key from .env.local),
        shot cuts (ffmpeg scene detection), contact sheets (first 3 s every 0.5 s, one frame per shot, detail + end),
        audio facts (speech rate, pauses, music bed estimate, loud transients at cuts) → refs/<id>/analysis.json + sheet_*.jpg
  notes <id>      compact Markdown for an agent (timed transcript, shot lengths, first 3 s) + the template to fill;
                  also writes refs/<id>/pattern.template.json (numbers pre-filled)
  save <id> --pattern pattern.json   validate (required fields, no verbatim runs ≥ 9 words, no phone/email) and
                  append/replace the row in data/reference-patterns.csv
  list            refs and whether analyzed / saved

Examples:
  .venv/bin/python -I scripts/learn_ref.py add ~/Downloads/clip.mp4 --industry real-estate --note "giọng môi giới thật"
  .venv/bin/python -I scripts/learn_ref.py analyze clip --lang vi
  .venv/bin/python -I scripts/learn_ref.py notes clip
  .venv/bin/python -I scripts/learn_ref.py save clip --pattern pattern.json
"""
import argparse
import csv
import glob
import hashlib
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.kb import kbcore as K  # noqa: E402

if __name__ == "__main__" and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

VIDEO_EXT = C.VIDEO_EXT
NICE = ["nice", "-n", "15"] if shutil.which("nice") else []
FIELDS = ["id", "name", "name_vi", "industry", "format", "platform", "source_url", "channel", "views", "duration_s",
          "strength", "script_style", "narration_mode", "speaker", "register_vi", "hook_type", "hook_pattern", "beats",
          "turn", "facts_density", "reason_to_act", "cta_style", "pace", "shot_len", "edit_rhythm", "captions",
          "text_callouts", "effects", "sound", "end_card", "why_it_works", "why_it_works_vi", "avoid", "user_note",
          "keywords", "keywords_vi", "sources", "confidence"]
REQUIRED = ["industry", "format", "narration_mode", "speaker", "register_vi", "hook_type", "hook_pattern", "beats",
            "turn", "facts_density", "reason_to_act", "cta_style", "pace", "why_it_works"]
ENUMS = {"format": {"short", "long"},
         "narration_mode": {"vo", "on-camera", "mixed", "text-only", "dialogue"},
         "strength": {"strong", "medium", "weak", ""}}
TEXT_FIELDS = [f for f in FIELDS if f not in ("id", "industry", "format", "platform", "source_url", "channel", "views",
                                                "duration_s", "sources", "confidence", "keywords", "keywords_vi")]
VERBATIM_N = 9                      # a run of ≥ 9 words identical to the transcript = a copied line (limit ~8)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.\-]?\d){8,10}(?!\d)")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


# ------------------------------------------------------------------ paths
def refs_dir():
    """$CUTKIT_HOME/refs (read at call time; never inside the kit unless CUTKIT_HOME points there – /refs/ is gitignored)."""
    home = os.environ.get("CUTKIT_HOME")
    home = os.path.abspath(os.path.expanduser(home)) if home else C.HOME
    return os.path.join(home, "refs")


def ref_dir(rid):
    d = os.path.join(refs_dir(), rid)
    if not os.path.isdir(d):
        C.die(f"không có tham khảo «{rid}» trong {refs_dir()} (xem: learn_ref.py list)")
    return d


def data_csv():
    return os.path.join(os.environ.get("CUTKIT_DATA") or os.path.join(C.ROOT, "data"), "reference-patterns.csv")


def is_url(s):
    return bool(re.match(r"^https?://", str(s or ""), re.I))


def make_id(text, extra=""):
    base = K.slugify(text, 36)
    h = hashlib.sha1((text + extra).encode("utf-8")).hexdigest()[:4]
    return f"{base}-{h}"


def video_file(d):
    for f in sorted(os.listdir(d)):
        if f.startswith("video.") and os.path.splitext(f)[1].lower() in VIDEO_EXT:
            return os.path.join(d, f)
    return None


# ------------------------------------------------------------------ add
def ytdlp_bin():
    return os.environ.get("CUTKIT_YTDLP") or shutil.which("yt-dlp") or "/opt/homebrew/bin/yt-dlp"


def ytdlp_cmd(url, out_dir):
    """yt-dlp: best ≤1080p mp4 (+ m4a), merged to mp4, plus the info JSON. Only ever called with an explicit URL."""
    return [ytdlp_bin(), "--no-playlist", "--no-progress",
            "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/bv*[height<=1080]+ba/b[height<=1080]/b",
            "--merge-output-format", "mp4", "--write-info-json", "-o", os.path.join(out_dir, "video.%(ext)s"), url]


def trim_info(info, url):
    keep = {"title": info.get("title"), "channel": info.get("channel") or info.get("uploader"),
            "uploader": info.get("uploader"), "views": info.get("view_count"), "likes": info.get("like_count"),
            "comments": info.get("comment_count"), "duration": info.get("duration"),
            "upload_date": info.get("upload_date"), "platform": info.get("extractor_key") or info.get("extractor"),
            "webpage_url": info.get("webpage_url") or url, "description": (info.get("description") or "")[:600],
            "width": info.get("width"), "height": info.get("height")}
    return {k: v for k, v in keep.items() if v not in (None, "")}


def probe_meta(path):
    try:
        pr = C.ffprobe(path)
    except SystemExit:
        return {}
    v = next((s for s in pr.get("streams", []) if s.get("codec_type") == "video"), {})
    w, h = v.get("width"), v.get("height")
    rot = str((v.get("tags") or {}).get("rotate", "")) or ""
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = str(sd["rotation"])
    if rot.lstrip("-") in ("90", "270") and w and h:
        w, h = h, w
    return {"duration": round(float(pr.get("format", {}).get("duration") or 0), 2), "width": w, "height": h,
            "has_audio": any(s.get("codec_type") == "audio" for s in pr.get("streams", []))}


def cmd_add(a):
    src = a.source
    os.makedirs(refs_dir(), exist_ok=True)
    if is_url(src):
        rid = a.id or make_id(re.sub(r"^https?://(www\.)?", "", src))
        d = os.path.join(refs_dir(), rid)
        os.makedirs(d, exist_ok=True)
        C.info(f"tải {src} → {d} (yt-dlp, ≤1080p)…")
        r = subprocess.run(NICE + ytdlp_cmd(src, d), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if r.returncode != 0:
            C.die(f"yt-dlp lỗi ({r.returncode}): {(r.stderr or '')[-800:]}")
        info = {}
        for f in os.listdir(d):
            if f.endswith(".info.json"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    info = json.load(fh)
                os.remove(os.path.join(d, f))       # the raw info JSON is huge (format lists); keep the trimmed meta
        meta = trim_info(info, src)
        meta["source"] = "url"
    else:
        path = os.path.abspath(os.path.expanduser(src))
        if not os.path.isfile(path):
            C.die(f"không thấy file {path} (cần URL http(s) hoặc file video có sẵn)")
        ext = os.path.splitext(path)[1].lower()
        if ext not in VIDEO_EXT:
            C.die(f"không phải file video ({ext})")
        stem = C.nfc(os.path.splitext(os.path.basename(path))[0])
        rid = a.id or make_id(stem)
        d = os.path.join(refs_dir(), rid)
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, "video" + ext)
        if os.path.lexists(dst):
            os.remove(dst)
        if a.symlink:
            os.symlink(path, dst)
        else:
            try:
                os.link(path, dst)
            except OSError:
                shutil.copy2(path, dst)
        meta = {"title": stem, "source": "file", "file_name": os.path.basename(path), "platform": "local"}
    vf = video_file(d)
    if not vf:
        C.die(f"không thấy video sau khi thêm vào {d}")
    pm = probe_meta(vf)
    for k, v in pm.items():
        meta.setdefault(k, v)
    meta.update({"id": rid, "industry": a.industry or meta.get("industry", ""), "user_note": a.note or ""})
    old = C.load_json(os.path.join(d, "meta.json"), {})
    for k in ("industry", "user_note"):
        if not meta.get(k) and old.get(k):
            meta[k] = old[k]
    C.save_json(os.path.join(d, "meta.json"), meta)
    C.info(f"✓ đã thêm «{rid}» ({meta.get('duration', '?')} s, {meta.get('width')}x{meta.get('height')}) → {d}")
    C.info(f"  tiếp: learn_ref.py analyze {rid}")
    return rid


# ------------------------------------------------------------------ analyze: shots
def ff(args, capture=True):
    return subprocess.run(NICE + ["ffmpeg", "-hide_banner", "-nostdin", "-threads", "2"] + args,
                          stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE if capture else None,
                          text=True)


def detect_cuts(video, threshold=0.3, min_gap=0.25):
    """ffmpeg scene detection on a downscaled stream → sorted cut times (s)."""
    r = ff(["-i", video, "-an", "-vf", f"scale=160:-2,select='gt(scene,{threshold})',showinfo", "-f", "null", "-"])
    times = sorted(float(m) for m in re.findall(r"pts_time:([0-9.]+)", r.stderr or ""))
    out = []
    for t in times:
        if t > min_gap and (not out or t - out[-1] >= min_gap):
            out.append(round(t, 3))
    return out


MEASURE_FPS = 8
MEASURE_W, MEASURE_H = 72, 128


def frames_gray(video, fps=MEASURE_FPS, w=MEASURE_W, h=MEASURE_H):
    """Decoded grey frames (n, h, w) float32 0–1 at a low rate – enough to see cuts, dissolves and text / overlay changes."""
    import numpy as np
    r = subprocess.run(NICE + ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-threads", "2", "-i", video, "-an",
                               "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    buf = np.frombuffer(r.stdout or b"", dtype=np.uint8)
    n = len(buf) // (w * h)
    return buf[: n * w * h].reshape(n, h, w).astype("float32") / 255.0


def measure_changes(video, fps=MEASURE_FPS):
    """Visible changes the old scene detector missed (WP4): hard cuts, dissolves (a middle frame ≈ the mix of its ends – a pan is
    not), and local changes (text, sticker, overlay appearing while the picture stays: one block changes, the frame does not).
    → {cuts, dissolves, overlays, changes (merged, ≥ 0.3 s apart), per-minute rates, median gap, longest still stretch}."""
    import numpy as np
    f = frames_gray(video, fps)
    n = len(f)
    if n < 3:
        return {}
    dur = n / fps
    g = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))                         # global change per step
    bh, bw = f.shape[1] // 8, f.shape[2] // 4                                 # 8 × 4 blocks
    blocks = np.abs(np.diff(f, axis=0))[:, : bh * 8, : bw * 4].reshape(n - 1, 8, bh, 4, bw).mean(axis=(2, 4))
    bmax = blocks.reshape(n - 1, -1).max(axis=1)
    med = np.array([np.median(g[max(0, i - 2 * fps): i + 2 * fps]) for i in range(n - 1)])
    t_of = lambda i: round((i + 1) / fps, 3)  # noqa: E731
    cuts = [i for i in range(n - 1) if g[i] > max(0.08, 4 * med[i]) and g[i] >= g[max(0, i - 1)] and g[i] >= g[min(n - 2, i + 1)]]
    cutset = set(cuts)
    dissolves, i = [], 0
    while i < n - 1:
        if i not in cutset and g[i] > max(0.005, 2.5 * med[i]):
            j = i
            while j + 1 < n - 1 and j + 1 not in cutset and g[j + 1] > max(0.003, 1.5 * med[i]):
                j += 1
            if j - i >= 2:                                                       # ≥ 3 steps ≈ 0.375 s
                a, b, m = f[i], f[j + 1], f[(i + j + 2) // 2]
                span = np.abs(a - b).mean()
                if span > 0.04 and np.abs(m - (a + b) / 2).mean() < 0.35 * span:
                    dissolves.append(i + (j - i) // 2)
            i = j + 1
        else:
            i += 1
    overlays = [i for i in range(n - 1) if i not in cutset and bmax[i] > 0.18 and g[i] < 0.05 and bmax[i] > 4 * max(g[i], 1e-3)
                and (i == 0 or bmax[i] >= bmax[i - 1])]
    def debounce(idx, gap):
        out = []
        for k in sorted(idx):
            if not out or (k - out[-1]) / fps >= gap:
                out.append(k)
        return out
    cuts, dissolves, overlays = debounce(cuts, 0.25), debounce(dissolves, 0.5), debounce(overlays, 0.5)
    changes = debounce(cuts + dissolves + overlays, 0.3)
    ts = [t_of(k) for k in changes]
    gaps = [b - a for a, b in zip([0.0] + ts, ts + [dur])]
    per_min = lambda x: round(60 * len(x) / dur, 1) if dur else 0.0  # noqa: E731
    return {"method": f"ffmpeg grey {MEASURE_W}x{MEASURE_H} @ {fps} fps; adaptive cut, mix-test dissolve, block overlay",
            "duration": round(dur, 2), "cuts": [t_of(k) for k in cuts], "dissolves": [t_of(k) for k in dissolves],
            "overlays": [t_of(k) for k in overlays], "changes": ts, "cuts_per_min": per_min(cuts), "changes_per_min": per_min(changes),
            "median_gap_s": round(statistics.median(gaps), 2) if gaps else None, "longest_still_s": round(max(gaps), 2) if gaps else None}


def cmd_measure(a):
    """Re-measure visible changes for one reference or all (`--all`) → analysis.json["measure_v2"] + style-card fields."""
    ids = sorted(os.path.basename(d) for d in glob.glob(os.path.join(refs_dir(), "*")) if os.path.isdir(d)
                 and os.path.exists(os.path.join(d, "style-card.json"))) if a.all else [a.id]
    for rid in ids:
        d = ref_dir(rid)
        v = video_file(d)
        if not v:
            print(f"  ! {rid}: không có video")
            continue
        m = measure_changes(v)
        ap_ = os.path.join(d, "analysis.json")
        an = C.load_json(ap_, {}) if os.path.exists(ap_) else {}
        an["measure_v2"] = m
        C.save_json(ap_, an)
        sp = os.path.join(d, "style-card.json")
        if os.path.exists(sp):
            sc = C.load_json(sp)
            sc.update(changes_per_min=m.get("changes_per_min"), median_change_gap_s=m.get("median_gap_s"),
                      longest_still_s=m.get("longest_still_s"), cuts_per_min_v2=m.get("cuts_per_min"),
                      dissolves=len(m.get("dissolves") or []), overlay_changes=len(m.get("overlays") or []))
            C.save_json(sp, sc)
        print(f"✓ {rid}: {m.get('changes_per_min')} thay đổi/phút (cắt {m.get('cuts_per_min')}/phút, tan {len(m.get('dissolves') or [])}, "
              f"lớp chữ {len(m.get('overlays') or [])}), khoảng giữa {m.get('median_gap_s')} s, đứng lâu nhất {m.get('longest_still_s')} s",
              flush=True)


def shots_from_cuts(cuts, duration):
    edges = [0.0] + [c for c in cuts if 0 < c < duration] + [duration]
    return [{"i": i + 1, "start": round(a, 2), "end": round(b, 2), "dur": round(b - a, 2)}
            for i, (a, b) in enumerate(zip(edges, edges[1:])) if b - a > 0.01]


def pct(vals, p):
    if not vals:
        return 0.0
    v = sorted(vals)
    k = (len(v) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def shot_stats(shots, duration):
    ds = [s["dur"] for s in shots]
    if not ds:
        return {}
    bins = [(0, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 1e9)]
    hist = {f"{a:g}-{b:g}s" if b < 1e9 else f">{a:g}s": sum(1 for d in ds if a <= d < b) for a, b in bins}
    return {"n": len(ds), "mean": round(statistics.mean(ds), 2), "median": round(statistics.median(ds), 2),
            "p10": round(pct(ds, 0.1), 2), "p90": round(pct(ds, 0.9), 2), "longest": round(max(ds), 2),
            "cuts_per_min": round(60 * max(0, len(ds) - 1) / duration, 1) if duration else 0, "hist": hist}


# ------------------------------------------------------------------ analyze: sheets
def font(size):
    for p in (os.path.join(C.ROOT, "brands", "_demo", "fonts", "BeVietnamPro-ExtraBold.ttf"),):
        if os.path.exists(p):
            from PIL import ImageFont
            return ImageFont.truetype(p, size)
    from PIL import ImageFont
    return ImageFont.load_default()


def grab(video, t, width, out):
    r = ff(["-y", "-loglevel", "error", "-ss", f"{max(0.0, t):.3f}", "-i", video, "-frames:v", "1",
            "-vf", f"scale={width}:-2", "-q:v", "3", out])
    return r.returncode == 0 and os.path.exists(out)


def contact_sheet(video, items, out, width=270, cols=5):
    """items = [(t, label)] → one tiled jpg with a label strip per tile. Returns out or None."""
    from PIL import Image, ImageDraw
    tmp = tempfile.mkdtemp(prefix="cutkit-ref-")
    tiles = []
    try:
        for k, (t, label) in enumerate(items):
            p = os.path.join(tmp, f"{k:04d}.jpg")
            if grab(video, t, width, p):
                tiles.append((Image.open(p).convert("RGB"), label))
        if not tiles:
            return None
        tw, th = tiles[0][0].size
        lab = 26
        cols = min(cols, len(tiles))
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows * (th + lab)), (16, 16, 16))
        dr = ImageDraw.Draw(sheet)
        fnt = font(17)
        for k, (im, label) in enumerate(tiles):
            x, y = (k % cols) * tw, (k // cols) * (th + lab)
            sheet.paste(im.resize((tw, th)), (x, y + lab))
            dr.text((x + 6, y + 3), label, fill=(255, 220, 0), font=fnt)
        sheet.save(out, quality=86)
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def make_sheets(video, d, shots, duration, per_sheet=20):
    for f in os.listdir(d):
        if f.startswith("sheet_") and f.endswith(".jpg"):
            os.remove(os.path.join(d, f))
    out = []
    first = [(t / 2, f"{t / 2:.1f}s") for t in range(0, 7) if t / 2 < duration]
    p = contact_sheet(video, first, os.path.join(d, "sheet_first3s.jpg"), width=300, cols=4)
    if p:
        out.append(os.path.basename(p))
    items = [(s["start"] + min(s["dur"] / 2, 0.6) if s["dur"] > 0.3 else s["start"] + s["dur"] / 2,
              f"#{s['i']} {s['start']:.1f}s ({s['dur']:.1f})") for s in shots]
    for k in range(0, len(items), per_sheet):
        name = f"sheet_shots_{k // per_sheet + 1:02d}.jpg"
        p = contact_sheet(video, items[k:k + per_sheet], os.path.join(d, name), width=216, cols=5)
        if p:
            out.append(name)
    det = [(duration * f, f"{duration * f:.1f}s") for f in (0.2, 0.4, 0.6, 0.8)]
    p = contact_sheet(video, det, os.path.join(d, "sheet_detail.jpg"), width=432, cols=4)
    if p:
        out.append(os.path.basename(p))
    end = [(max(0.0, duration - x), f"-{x:.1f}s") for x in (3.0, 2.0, 1.0, 0.25) if duration - x > 0]
    p = contact_sheet(video, end, os.path.join(d, "sheet_end.jpg"), width=300, cols=4)
    if p:
        out.append(os.path.basename(p))
    return out


# ------------------------------------------------------------------ analyze: audio
def rms_windows(video, win=0.25, sr=16000):
    """[(t, rms_db)] per `win` seconds (ffmpeg astats). Empty list when the file has no audio."""
    tmp = tempfile.mkdtemp(prefix="cutkit-rms-")
    out = os.path.join(tmp, "rms.txt")
    try:
        n = int(sr * win)
        ff(["-loglevel", "error", "-i", video, "-vn", "-af",
            f"aresample={sr},asetnsamples=n={n}:p=0,astats=metadata=1:reset=1,"
            f"ametadata=print:key=lavfi.astats.Overall.RMS_level:file={out}", "-f", "null", "-"])
        if not os.path.exists(out):
            return []
        res, t = [], None
        with open(out, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.search(r"pts_time:([0-9.]+)", line)
                if m:
                    t = float(m.group(1))
                    continue
                m = re.search(r"RMS_level=(-?[0-9.]+|-inf|inf|nan)", line)
                if m and t is not None:
                    v = m.group(1)
                    db = -120.0 if v in ("-inf", "nan", "inf") else max(-120.0, float(v))
                    res.append((round(t, 3), round(db, 1)))
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def syllables(text, lang):
    toks = re.findall(r"[\w%'’]+", str(text or ""))
    return len(toks)


def phrases(words, gap=0.5):
    """words [{w,s,e}] → phrases split on pauses ≥ gap or sentence punctuation."""
    out, cur = [], []
    for w in words:
        if cur and (w["s"] - cur[-1]["e"] >= gap or re.search(r"[.!?…]$", cur[-1]["w"])):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return [{"start": p[0]["s"], "end": p[-1]["e"], "text": " ".join(w["w"] for w in p)} for p in out]


def audio_facts(words, rms, cuts, duration, lang):
    facts = {}
    unit = "syllables" if lang != "en" else "words"
    if words:
        ph = phrases(words)
        speaking = sum(max(0.0, p["end"] - p["start"]) for p in ph)
        n = sum(syllables(w["w"], lang) for w in words)
        gaps = [(round(a["e"], 2), round(b["s"] - a["e"], 2)) for a, b in zip(words, words[1:]) if b["s"] - a["e"] >= 0.6]
        facts.update({"unit": unit, "units": n, "speaking_s": round(speaking, 1),
                      "speech_rate": round(n / speaking, 2) if speaking else 0,
                      "density_per_s": round(n / duration, 2) if duration else 0,
                      "speech_share": round(speaking / duration, 2) if duration else 0,
                      "first_word_s": round(words[0]["s"], 2), "last_word_s": round(words[-1]["e"], 2),
                      "pauses": [{"at": a, "len": g} for a, g in gaps][:40], "n_pauses": len(gaps)})
    if rms:
        lv = [db for _, db in rms]
        facts["rms_median_db"] = round(statistics.median(lv), 1)
        facts["silent_windows_share"] = round(sum(1 for x in lv if x < -50) / len(lv), 2)
        if words:
            def speaking_at(t, w=0.25):
                return any(x["s"] - 0.05 < t + w and x["e"] + 0.05 > t for x in words)
            sp = [db for t, db in rms if speaking_at(t)]
            gp = [db for t, db in rms if not speaking_at(t) and words[0]["s"] <= t <= words[-1]["e"]]
            if sp and len(gp) >= 3:
                vs, gs = statistics.median(sp), statistics.median(gp)
                facts["voice_db"] = round(vs, 1)
                facts["gap_db"] = round(gs, 1)
                facts["music_likely"] = gs > -45
                facts["music_below_voice_db"] = round(vs - gs, 1) if gs > -45 else None
                facts["music_basis"] = "level in speech gaps"
        if "music_likely" not in facts and lv:
            facts["music_likely"] = facts["silent_windows_share"] < 0.2
            facts["music_basis"] = "few silent windows (rough)"
        # loud transients right at a cut (whoosh / hit / riser) vs the local level
        hits = 0
        for c in cuts:
            near = [db for t, db in rms if abs(t - c) <= 0.25]
            local = [db for t, db in rms if 0.5 < abs(t - c) <= 2.0]
            if near and local and max(near) - statistics.median(local) >= 6:
                hits += 1
        facts["cut_transient_ratio"] = round(hits / len(cuts), 2) if cuts else 0
    return facts


# ------------------------------------------------------------------ analyze: STT
STT_LANG = {"vi": "vie", "en": "eng", "auto": "auto"}


def stt_words(video, out_json, lang):
    """ElevenLabs scribe via the ingest.py helper (same request, same key loading). Returns the saved dict."""
    from cutkit.pipeline import ingest
    key = C.read_env_key()
    ingest.stt(video, out_json, key, STT_LANG.get(lang, lang))
    return C.load_json(out_json, {})


def cmd_analyze(a):
    d = ref_dir(a.id)
    video = video_file(d)
    if not video:
        C.die(f"không thấy video trong {d}")
    meta = C.load_json(os.path.join(d, "meta.json"), {})
    pm = probe_meta(video)
    duration = pm.get("duration") or float(meta.get("duration") or 0)
    C.info(f"phân tích «{a.id}» ({duration:.1f} s)…")
    # (a) transcript
    tr_path = os.path.join(d, "transcript.json")
    tr = {}
    if not a.no_stt and pm.get("has_audio", True):
        if os.path.exists(tr_path) and not a.redo_stt:
            tr = C.load_json(tr_path, {})
            C.info("  lời: dùng transcript.json đã có (--redo-stt để chép lại)")
        else:
            C.info(f"  chép lời (ElevenLabs scribe_v1, ngôn ngữ {a.lang})…")
            tr = stt_words(video, tr_path, a.lang)
    words = tr.get("words", [])
    lang = a.lang if a.lang in ("vi", "en") else ("en" if str(tr.get("language", "")).startswith("en") else "vi")
    # (b) shots
    C.info("  tìm cú cắt (ffmpeg scene)…")
    cuts = detect_cuts(video, a.scene)
    shots = shots_from_cuts(cuts, duration)
    # (c) sheets
    C.info(f"  {len(shots)} cảnh → ảnh tổng hợp…")
    sheets = make_sheets(video, d, shots, duration)
    # (d) audio
    rms = rms_windows(video) if pm.get("has_audio", True) else []
    facts = audio_facts(words, rms, cuts, duration, lang)
    first3 = {"words": " ".join(w["w"] for w in words if w["s"] < 3.0),
              "first_word_s": words[0]["s"] if words else None,
              "cuts": [c for c in cuts if c < 3.0], "n_shots": len([s for s in shots if s["start"] < 3.0])}
    res = {"id": a.id, "lang": lang, "duration": duration, "width": pm.get("width"), "height": pm.get("height"),
           "meta": {k: meta.get(k) for k in ("title", "channel", "views", "likes", "platform", "upload_date",
                                             "webpage_url", "industry", "user_note") if meta.get(k) not in (None, "")},
           "transcript": {"language": tr.get("language"), "text": tr.get("text", ""), "words": words,
                          "phrases": phrases(words)},
           "shots": shots, "shot_stats": shot_stats(shots, duration), "first3s": first3, "audio": facts,
           "sheets": sheets, "scene_threshold": a.scene}
    C.save_json(os.path.join(d, "analysis.json"), res)
    C.info(f"✓ {os.path.join(d, 'analysis.json')} + {len(sheets)} ảnh ({', '.join(sheets[:3])}{'…' if len(sheets) > 3 else ''})")
    C.info(f"  tiếp: learn_ref.py notes {a.id}  (rồi MỞ XEM các sheet_*.jpg)")
    return res


# ------------------------------------------------------------------ notes
def auto_pace(an):
    st, au = an.get("shot_stats") or {}, an.get("audio") or {}
    bits = []
    if st:
        bits.append(f"{st.get('cuts_per_min', 0):g} cuts/min; median shot {st.get('median', 0):g} s "
                    f"(p10 {st.get('p10', 0):g}, p90 {st.get('p90', 0):g})")
    if au.get("speech_rate"):
        bits.append(f"{au['speech_rate']:g} {'syl' if au.get('unit') == 'syllables' else 'words'}/s while speaking; "
                    f"speech {int(100 * au.get('speech_share', 0))}% of runtime")
    return "; ".join(bits)


def template_for(an, meta):
    dur = an.get("duration") or 0
    vertical = (an.get("height") or 0) > (an.get("width") or 0)
    return {"id": an["id"], "industry": meta.get("industry", ""),
            "format": "short" if (vertical and dur <= 180) or dur <= 90 else "long",
            "platform": meta.get("platform", ""), "strength": "",
            "name": "", "name_vi": "", "script_style": "",
            "narration_mode": "vo | on-camera | mixed | text-only | dialogue",
            "speaker": "", "register_vi": "", "hook_type": "", "hook_pattern": "",
            "beats": ["hook@0-3: …", "…"], "turn": "", "facts_density": "low | medium | high (+ what kind)",
            "reason_to_act": "", "cta_style": "", "pace": auto_pace(an),
            "shot_len": f"median {(an.get('shot_stats') or {}).get('median', 0)} s", "edit_rhythm": "",
            "captions": "", "text_callouts": "", "effects": "", "sound": "", "end_card": "",
            "why_it_works": "", "why_it_works_vi": "", "avoid": "", "user_note": meta.get("user_note", ""),
            "keywords": "", "keywords_vi": ""}


def fmt_t(t):
    return f"{int(t // 60)}:{t % 60:04.1f}" if t >= 60 else f"{t:.1f}s"


def notes_md(an, meta):
    o = []
    st, au, f3 = an.get("shot_stats") or {}, an.get("audio") or {}, an.get("first3s") or {}
    m = an.get("meta") or {}
    o.append(f"# Reference {an['id']}")
    o.append("")
    o.append(f"- **Source:** {m.get('platform', '?')} · {m.get('channel', '—')} · views {m.get('views', '—')} · "
             f"likes {m.get('likes', '—')} · uploaded {m.get('upload_date', '—')}")
    o.append(f"- **Industry:** {m.get('industry') or '‹?›'} · **User note:** {m.get('user_note') or '—'}")
    o.append(f"- **Size:** {an.get('width')}x{an.get('height')} · {an.get('duration', 0):.1f} s · lang {an.get('lang')}")
    o.append("")
    o.append("## Pacing numbers")
    if st:
        o.append(f"- Shots: {st['n']} · {st['cuts_per_min']} cuts/min · median {st['median']} s · mean {st['mean']} s · "
                 f"p10 {st['p10']} · p90 {st['p90']} · longest {st['longest']} s")
        o.append("- Shot-length histogram: " + ", ".join(f"{k}: {v}" for k, v in st.get("hist", {}).items()))
    if au.get("speech_rate"):
        o.append(f"- Speech: {au['units']} {au['unit']} · {au['speech_rate']}/s while speaking · "
                 f"{au['density_per_s']}/s over the runtime · speech {int(100 * au['speech_share'])}% · "
                 f"first word at {au['first_word_s']} s · {au['n_pauses']} pauses ≥ 0.6 s")
    if "music_likely" in au:
        o.append(f"- Music bed: {'likely' if au['music_likely'] else 'unlikely'}"
                 + (f" (≈{au['music_below_voice_db']} dB under the voice)" if au.get("music_below_voice_db") else "")
                 + f" · loud transient at {int(100 * au.get('cut_transient_ratio', 0))}% of cuts (whoosh/hit?)")
    o.append("")
    o.append("## First 3 s")
    o.append(f"- Words heard: «{f3.get('words') or '—'}» (first word at {f3.get('first_word_s')})")
    o.append(f"- Cuts in 0–3 s: {', '.join(f'{c:.2f}' for c in f3.get('cuts', [])) or 'none'} · shots started: "
             f"{f3.get('n_shots', 0)}")
    o.append("- Look at `sheet_first3s.jpg`: what is on screen, who is on camera, on-screen text, framing.")
    o.append("")
    o.append("## Timed transcript (phrases; shot count per phrase)")
    shots = an.get("shots") or []
    for p in (an.get("transcript") or {}).get("phrases", []):
        n = len([s for s in shots if p["start"] - 0.05 <= s["start"] < p["end"]])
        o.append(f"- `{fmt_t(p['start'])}–{fmt_t(p['end'])}` [{n} cut{'s' if n != 1 else ''}] {p['text']}")
    if not (an.get("transcript") or {}).get("phrases"):
        o.append("- (no speech transcribed – text-only / music video, or STT skipped)")
    o.append("")
    o.append("## Shot list")
    o.append(" · ".join(f"#{s['i']} {s['start']:.1f}+{s['dur']:.1f}" for s in shots[:200]))
    o.append("")
    o.append("## Sheets (OPEN and LOOK at every one)")
    for s in an.get("sheets", []):
        o.append(f"- `{os.path.join(refs_dir(), an['id'], s)}`")
    o.append("")
    o.append("## Fill this (abstract the pattern – paraphrase, never copy a line longer than ~8 words)")
    o += ["1. **Hook 0–3 s** – words / picture / on-screen text; what loop does it open?",
          "2. **Narration mode & who speaks** – on-camera presenter, voice-over, mixed (talking head + B-roll), text-only",
          "3. **Xưng hô & register** – em–anh/chị, mình–bạn, tôi–quý vị…; casual / expert / salesy",
          "4. **Beats with timing** – `beat@start-end: purpose` (hook, context, proof, turn, offer, CTA…)",
          "5. **The turn** – the surprise / contrast / reveal and when it lands",
          "6. **Concrete facts** – how many and what kind (price, distance, legal status, payment terms, sizes)",
          "7. **Reason to act** – the benefit/emotion that makes the viewer want to buy/act now",
          "8. **CTA** – what, where, how it is said and shown",
          "9. **Pacing** – numbers above + how cuts follow the speech",
          "10. **Editing / effects** – shot-length rhythm, talking-head vs B-roll interleave, caption style (weight, "
          "colour, highlight words, position, per-word/phrase, emoji), text callouts (price, location, map/pin, "
          "arrows), punch-in zooms, transitions, SFX/whoosh, music level, logo/brand presence, end card",
          "11. **What makes it work** (and what is weak)",
          "",
          f"Template with the numbers pre-filled: `{os.path.join(refs_dir(), an['id'], 'pattern.template.json')}` → "
          f"copy to pattern.json, fill, then `learn_ref.py save {an['id']} --pattern pattern.json`."]
    return "\n".join(o) + "\n"


def cmd_notes(a):
    d = ref_dir(a.id)
    an = C.load_json(os.path.join(d, "analysis.json"), {})
    if not an:
        C.die(f"«{a.id}» chưa phân tích – chạy: learn_ref.py analyze {a.id}")
    meta = C.load_json(os.path.join(d, "meta.json"), {})
    C.save_json(os.path.join(d, "pattern.template.json"), template_for(an, meta))
    md = notes_md(an, meta)
    with open(os.path.join(d, "notes.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print(md)
    return md


# ------------------------------------------------------------------ save
def ngrams(tokens, n):
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def verbatim_runs(text, transcript_tokens_set, n=VERBATIM_N):
    toks = re.findall(r"[a-z0-9]+", K.fold(text))
    return [" ".join(g) for g in ngrams(toks, n) if g in transcript_tokens_set]


def as_text(v):
    if isinstance(v, list):
        return "; ".join(str(x).strip() for x in v if str(x).strip())
    if isinstance(v, dict):
        return "; ".join(f"{k}: {x}" for k, x in v.items())
    return "" if v is None else str(v).strip()


def validate_pattern(p, transcript_text="", known_industries=None):
    """→ (row dict, errors, warnings)."""
    errs, warns = [], []
    row = {k: as_text(p.get(k)) for k in FIELDS}
    for k in REQUIRED:
        v = row.get(k, "")
        if not v or "‹" in v or re.fullmatch(r"[.…\s|]*", v) or v.startswith("vo | on-camera") or v.startswith("low | medium"):
            errs.append(f"thiếu «{k}»")
    for k, allowed in ENUMS.items():
        v = row.get(k, "")
        if k == "strength" and not v:
            continue
        if v and v not in allowed:
            errs.append(f"«{k}» = «{v}» không hợp lệ (chọn: {', '.join(sorted(x for x in allowed if x))})")
    if not re.match(r"^(low|medium|high)\b", row.get("facts_density", "")):
        errs.append("«facts_density» phải bắt đầu bằng low / medium / high")
    if known_industries and row["industry"] and row["industry"] not in known_industries:
        warns.append(f"ngành «{row['industry']}» không có trong catalog/industries.json")
    tt = re.findall(r"[a-z0-9]+", K.fold(transcript_text))
    tset = ngrams(tt, VERBATIM_N) if len(tt) >= VERBATIM_N else set()
    for k in TEXT_FIELDS:
        v = row.get(k, "")
        if not v:
            continue
        runs = verbatim_runs(v, tset)
        if runs:
            errs.append(f"«{k}» chép nguyên văn ≥ {VERBATIM_N} chữ từ video («{runs[0]}…») – diễn giải lại thành mẫu")
        for q in re.findall(r"[«“\"]([^»”\"]+)[»”\"]", v):
            if len(q.split()) > 8:
                errs.append(f"«{k}» trích dẫn dài {len(q.split())} chữ («{K._short(q, 50)}») – tối đa ~8 chữ")
    for k in FIELDS:
        if k in ("source_url", "sources"):
            continue
        v = row.get(k, "")
        if PHONE_RE.search(v) or EMAIL_RE.search(v):
            errs.append(f"«{k}» chứa số điện thoại / email – không lưu thông tin liên hệ của người khác")
    return row, errs, warns


def industry_ids():
    try:
        with open(os.path.join(C.ROOT, "catalog", "industries.json"), encoding="utf-8") as f:
            return {i["id"] for i in json.load(f).get("industries", [])}
    except (OSError, ValueError, KeyError):
        return set()


def read_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_rows(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    os.replace(tmp, path)


def cmd_save(a):
    d = ref_dir(a.id)
    an = C.load_json(os.path.join(d, "analysis.json"), {})
    if not an:
        C.die(f"«{a.id}» chưa phân tích – chạy analyze trước")
    meta = C.load_json(os.path.join(d, "meta.json"), {})
    p = C.load_json(a.pattern)
    p = dict(p)
    p["id"] = an["id"]
    p.setdefault("industry", meta.get("industry", ""))
    p.setdefault("user_note", meta.get("user_note", ""))
    p["duration_s"] = p.get("duration_s") or round(an.get("duration") or 0)
    p["platform"] = p.get("platform") or meta.get("platform", "")
    p["views"] = p.get("views") or meta.get("views") or ""
    if not p.get("source_url"):
        p["source_url"] = meta.get("webpage_url") if meta.get("source") == "url" else f"local:{an['id']}"
    p["channel"] = p.get("channel") or (meta.get("channel") if meta.get("source") == "url" else "")
    p.setdefault("pace", auto_pace(an))
    p["sources"] = p.get("sources") or p["source_url"]
    p["confidence"] = p.get("confidence") or "medium"
    p["name"] = p.get("name") or f"{p.get('industry', '')} {p.get('hook_type', '')} reference".strip()
    p["name_vi"] = p.get("name_vi") or p["name"]
    row, errs, warns = validate_pattern(p, (an.get("transcript") or {}).get("text", ""), industry_ids())
    for w in warns:
        C.info(f"  ! {w}")
    if errs:
        for e in errs:
            print(f"  ✗ {e}", file=sys.stderr)
        C.die(f"mẫu chưa hợp lệ ({len(errs)} lỗi) – sửa {a.pattern} rồi lưu lại")
    path = data_csv()
    rows = [r for r in read_rows(path) if r.get("id") != row["id"]]
    rows.append(row)
    write_rows(path, rows)
    meta["saved"] = True
    C.save_json(os.path.join(d, "meta.json"), meta)
    C.info(f"✓ đã lưu mẫu «{row['id']}» vào {path} ({len(rows)} mẫu)")
    return row


# ------------------------------------------------------------------ list
def cmd_list(a):
    base = refs_dir()
    saved = {r.get("id") for r in read_rows(data_csv())}
    ids = sorted(x for x in os.listdir(base) if os.path.isdir(os.path.join(base, x))) if os.path.isdir(base) else []
    if not ids:
        print(f"(chưa có tham khảo nào trong {base}) – thêm: learn_ref.py add <url-hoặc-file> --industry <ngành>")
        return []
    print(f"| id | ngành | giây | phân tích | đã lưu mẫu |\n|---|---|---|---|---|")
    out = []
    for rid in ids:
        d = os.path.join(base, rid)
        meta = C.load_json(os.path.join(d, "meta.json"), {})
        an = os.path.exists(os.path.join(d, "analysis.json"))
        sv = rid in saved
        out.append({"id": rid, "analyzed": an, "saved": sv})
        print(f"| {rid} | {meta.get('industry') or '—'} | {meta.get('duration', '?')} | {'✓' if an else '—'} | "
              f"{'✓' if sv else '—'} |")
    return out


# ------------------------------------------------------------------ aggregate: references → proposed rule changes (WP4.3)
TEXT_KINDS = ("text-hook", "label", "kinetic-type", "stat", "list-build", "title", "quote", "caption-keyword", "sticker", "badge",
              "price", "offer", "lower-third")


def _round_half(x):
    return round(x * 2) / 2


def industry_refs(industry, sub=None):
    """Style cards (+ measure_v2, effects) of one TikTok industry slug from $CUTKIT_HOME/refs."""
    tax = K.taxonomy()
    top, sub2 = K.norm_industry(industry, tax)
    if not top:
        C.die(f"không nhận ra ngành «{industry}»")
    names = K.industry_names(tax)
    want, want_sub = names.get(top), names.get(f"{top}/{sub or sub2}") if (sub or sub2) else None
    out = []
    for sp in sorted(glob.glob(os.path.join(refs_dir(), "*", "style-card.json"))):
        sc = C.load_json(sp)
        if sc.get("tiktok_industry") != want or (want_sub and sc.get("tiktok_sub_industry") != want_sub):
            continue
        d = os.path.dirname(sp)
        an = C.load_json(os.path.join(d, "analysis.json"), {}) or {}
        ef = C.load_json(os.path.join(d, "effects.json"), {}) or {}
        out.append({"card": sc, "m": an.get("measure_v2") or {}, "fx": ef})
    return top, (sub or sub2), out


def ref_facts(r):
    sc, m, fx = r["card"], r["m"], r["fx"]
    devs = fx.get("devices") or []
    text_t = [d["t"] for d in devs if d.get("kind") in TEXT_KINDS or d.get("role") in ("hook", "stat", "list", "cta", "offer", "price")]
    dur = float(sc.get("duration_s") or m.get("duration") or 0) or 1.0
    big = [d for d in devs if d.get("kind") in TEXT_KINDS]
    keys = {}           # phong cách tự viết cảnh của mình
    return {"id": sc.get("id"), "rank": sc.get("ctr_rank"), "dur": dur, "gap": m.get("median_gap_s"), "cpm": m.get("changes_per_min"),
            "still": m.get("longest_still_s"), "first_text": min(text_t) if text_t else None, "text_per_30": 30 * len(big) / dur,
            "captions": bool((sc.get("captions") or {}).get("present")), "voice": "voice" in str(sc.get("voice") or "") or "speaker" in str(sc.get("voice") or ""),
            "kinds": sorted({d.get("kind") for d in devs if d.get("kind")}), "keys": keys,
            "end_card": any(d.get("kind") in ("end-card",) or (d.get("role") == "cta" and d["t"] > dur - 6) for d in devs),
            "dissolves": len(m.get("dissolves") or [])}


def propose(industry, sub=None, min_refs=3):
    from cutkit.kb import kbcore as KB   # noqa: E402
    import statistics as S
    top, sub, refs = industry_refs(industry, sub)
    facts = [ref_facts(r) for r in refs]
    n = len(facts)
    rows, _, _ = KB.load_knowledge("data/edit-systems.csv")
    rows = [x for x in rows if x.get("industry") == top]
    if sub:                                   # a sub-industry aggregate speaks for that sub-industry's rows only
        rows = [x for x in rows if x.get("sub_industry") == sub]
    else:                                     # the industry aggregate speaks for rows whose own sub-industry has too few references
        subs = {}
        for r in refs:
            subs[r["card"].get("tiktok_sub_industry")] = subs.get(r["card"].get("tiktok_sub_industry"), 0) + 1
        names = K.industry_names(K.taxonomy())
        rows = [x for x in rows if not x.get("sub_industry") or subs.get(names.get(f"{top}/{x['sub_industry']}"), 0) < min_refs]
    res = {"industry": top, "sub": sub, "refs": [f["id"] for f in facts], "n": n, "min_refs": min_refs, "proposals": [], "facts": facts}
    if n < min_refs:
        res["note"] = f"chỉ có {n} video tham chiếu (< {min_refs}) – là gợi ý, chưa thành luật"
        return res
    gaps = sorted(f["gap"] for f in facts if f["gap"])
    def add(field, proposed, agree, why, rows_=rows):
        for r in rows_:
            res["proposals"].append({"id": f"{r['id']}:{field}", "row": r["id"], "field": field, "current": r.get(field, ""),
                                     "proposed": proposed, "agree": f"{agree} / {n}", "why": why,
                                     "confidence": "medium" if agree >= min_refs else r.get("confidence")})
    if len(gaps) >= min_refs:
        med = S.median(gaps)
        lo, hi = _round_half(gaps[len(gaps) // 4]), _round_half(gaps[(3 * len(gaps)) // 4])
        cap = _round_half(2 * med)
        outl = [f["id"] for f in facts if f["gap"] and f["gap"] > cap]
        hi = min(hi, cap)
        add("shot_len_s", f"{max(1.0, lo):g}-{max(lo + 1, hi):g}", len(gaps),
            f"khoảng giữa hai thay đổi nhìn thấy (cắt / tan / chữ mới) đo lại: trung vị {med:.1f} s, tứ phân vị {lo:g}–{hi:g} s"
            + (f"; bỏ video quay liền: {', '.join(outl)}" if outl else ""))
    early = [f for f in facts if f["first_text"] is not None and f["first_text"] <= 3.0]
    if len(early) >= min_refs:
        add("opening_pattern", "chữ trên hình trong 3 s đầu", len(early), "số video có chữ trên hình trước giây thứ 3")
    tpm = sorted(f["text_per_30"] for f in facts)
    lo, hi = tpm[len(tpm) // 4], tpm[(3 * len(tpm)) // 4]
    add("big_text_budget", f"{max(1, round(lo))}-{max(round(lo) + 1, round(hi))} mỗi 30 s", n,
        f"số khối chữ lớn (câu mở, nhãn, số liệu, danh sách…) mỗi 30 s: tứ phân vị {lo:.1f}–{hi:.1f}")
    caps = sum(1 for f in facts if f["captions"])
    if caps >= min_refs or n - caps >= min_refs:
        add("caption_style", "có phụ đề chạy theo lời" if caps >= min_refs else "nhãn thay phụ đề (không phụ đề chạy suốt)",
            max(caps, n - caps), f"phụ đề chạy theo lời {caps}/{n}")
    from collections import Counter
    kc = Counter(k for f in facts for k in f["kinds"])
    common = [(k, c) for k, c in kc.most_common() if c >= min_refs]
    if common:
        keys = {}
        for f in facts:
            for k, v in f["keys"].items():
                keys.setdefault(k, v)
        add("must_have", "; ".join(f"{k} ({c}/{n}, " + (f"thẻ gần nhất: {keys[k]}" if keys.get(k) else "chưa có cảnh dựng sẵn") + ")"
                                    for k, c in common[:6]),
            common[0][1], "thủ pháp xuất hiện ở ≥ 3 video")
    ends = sum(1 for f in facts if f["end_card"])
    if ends >= min_refs:
        add("checklist_extra", f"khung kết / lời kêu gọi ở cuối ({ends}/{n} video có)", ends,
            "đếm khung kết hoặc thẻ kêu gọi trong 6 s cuối")
    longs = [f for f in facts if (f["still"] or 0) > 8]
    if len(longs) >= min_refs:
        add("anti_patterns", f"đứng hình > 8 s không thay đổi gì ({len(longs)}/{n} video – điểm yếu)", len(longs),
            "đoạn dài nhất không có thay đổi nhìn thấy (đo lại)")
    return res


def proposals_md(res):
    L = [f"# Đề xuất sửa luật ngành – {res['industry']}{' › ' + res['sub'] if res.get('sub') else ''}", "",
         f"Từ {res['n']} video tham chiếu TikTok (số đo lại: cắt, chuyển tan, chữ mới). Chỉ là ĐỀ XUẤT – người phụ trách duyệt rồi mới "
         f"ghi vào data/edit-systems.csv của thư mục kiến thức riêng; cần ≥ {res['min_refs']} video đồng ý.", ""]
    if res.get("note"):
        return "\n".join(L + [res["note"]]) + "\n"
    L += ["| Video | Hạng CTR | Dài | Thay đổi/phút | Khoảng giữa | Đứng lâu nhất | Chữ đầu tiên | Phụ đề |", "|---|---|---|---|---|---|---|---|"]
    for f in res["facts"]:
        ft = "—" if f["first_text"] is None else f"{f['first_text']:.1f} s"
        L.append(f"| `{f['id']}` | {f['rank']} | {f['dur']:.0f} s | {f['cpm']} | {f['gap']} s | {f['still']} s | {ft} | "
                 f"{'có' if f['captions'] else 'không'} |")
    L += ["", "| Dòng luật | Cột | Hiện tại | Đề xuất | Đồng ý | Vì sao |", "|---|---|---|---|---|---|"]
    for p in res["proposals"]:
        cur = (p["current"] or "—").replace("|", "/")
        L.append(f"| `{p['row']}` | {p['field']} | {cur[:70]} | **{p['proposed']}** | {p['agree']} | {p['why']} |")
    return "\n".join(L) + "\n"


def cmd_aggregate(a):
    from cutkit.kb import kbcore as KB   # noqa: E402
    res = propose(a.industry, a.sub, a.min)
    pd = KB.pro_dir()
    out = os.path.join(pd, "proposals") if pd else os.path.join(refs_dir(), "_proposals")
    os.makedirs(out, exist_ok=True)
    name = res["industry"] + (f"--{res['sub']}" if res.get("sub") else "")
    slim = dict(res, facts=[{k: f[k] for k in ("id", "rank", "dur", "gap", "cpm", "still", "first_text", "captions")} for f in res["facts"]])
    C.save_json(os.path.join(out, f"{name}.json"), slim)
    with open(os.path.join(out, f"{name}.md"), "w", encoding="utf-8") as f:
        f.write(proposals_md(res))
    print(f"✓ {res['n']} video, {len(res['proposals'])} đề xuất → {os.path.join(out, name + '.md')}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Học từ video tham khảo: add → analyze → notes → save (mẫu trừu tượng, "
                                             "không lưu lời gốc hay video vào kho)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add", help="thêm video (URL → yt-dlp; file → liên kết/sao chép) vào $CUTKIT_HOME/refs/<id>/")
    s.add_argument("source")
    s.add_argument("--industry", default="")
    s.add_argument("--note", default="", help="vì sao người dùng thích video này")
    s.add_argument("--id", default="", help="đặt id (mặc định: từ tên/URL)")
    s.add_argument("--symlink", action="store_true", help="file cục bộ: tạo symlink thay vì liên kết cứng/sao chép")
    s = sub.add_parser("analyze", help="chép lời + cú cắt + ảnh tổng hợp + số đo âm thanh → analysis.json")
    s.add_argument("id")
    s.add_argument("--lang", default="auto", choices=["auto", "vi", "en"])
    s.add_argument("--no-stt", action="store_true")
    s.add_argument("--redo-stt", action="store_true")
    s.add_argument("--scene", type=float, default=0.3)
    s = sub.add_parser("notes", help="tóm tắt Markdown + mẫu để điền")
    s.add_argument("id")
    s = sub.add_parser("save", help="kiểm + lưu mẫu trừu tượng vào data/reference-patterns.csv")
    s.add_argument("id")
    s.add_argument("--pattern", required=True)
    sub.add_parser("list", help="liệt kê tham khảo")
    s = sub.add_parser("measure", help="đo lại thay đổi nhìn thấy (cắt, chuyển tan, chữ / lớp phủ) → analysis.json measure_v2")
    s.add_argument("id", nargs="?", default="")
    s.add_argument("--all", action="store_true")
    s = sub.add_parser("aggregate", help="gom video tham chiếu cùng ngành → đề xuất sửa luật ngành (proposals/<ngành>.md trong thư mục kiến thức riêng)")
    s.add_argument("--industry", required=True); s.add_argument("--sub"); s.add_argument("--min", type=int, default=3)
    a = ap.parse_args(argv)
    if a.cmd == "add" and not a.id:
        a.id = ""
    if a.cmd in ("add",) and a.id:
        a.id = K.slugify(a.id, 48)
    return {"add": cmd_add, "analyze": cmd_analyze, "notes": cmd_notes, "save": cmd_save, "list": cmd_list, "measure": cmd_measure, "aggregate": cmd_aggregate}[a.cmd](a)


if __name__ == "__main__":
    main()
