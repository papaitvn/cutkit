"""versions – engine side of two video-folder guards that render.py needs (open core: the engine never imports Studio).

  archive_version(work, final, …)  STO-09: keep every full render as versions/v<n>.mp4 (+ poster + choices at that time)
  version_files(work)              the kept versions, newest first
  script_guard(work)               ONB-08: script.txt must be the script the user pasted, or a newer one the user approved

Studio (private) imports these; the files they read (studio.json, approvals.json, versions/*.json) are plain files in the video
folder, so the engine works the same with or without Studio.
"""
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess

_DUR = {}


def jload(p, d):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _iso(ts):
    return datetime.datetime.fromtimestamp(ts).isoformat(timespec="seconds")


def video_seconds(path, mtime):
    """Length of a video file (s) – ffprobe, remembered by (path, mtime)."""
    k = (path, mtime)
    if k not in _DUR:
        try:
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True, timeout=10)
            _DUR[k] = round(float(r.stdout.strip()), 1)
        except (OSError, ValueError, subprocess.SubprocessError):
            _DUR[k] = None
    return _DUR[k]


def version_files(work):
    """versions/v<n>.json (newest first) → [{n, file, poster, at, seconds, choices, notes, from}]."""
    out = []
    for fp in glob.glob(os.path.join(work, "versions", "v*.json")):
        m = re.match(r"v(\d+)\.json$", os.path.basename(fp))
        v = jload(fp, None)
        if not (m and isinstance(v, dict)) or not os.path.isfile(os.path.join(work, v.get("file", "-"))):
            continue
        v["n"] = int(m.group(1))
        out.append(v)
    return sorted(out, key=lambda x: x["n"], reverse=True)


def file_sig(fp, chunk=1 << 20):
    """Content fingerprint (size + first MB + last MB) – recognises the same render without reading the whole file."""
    h = hashlib.sha1(str(os.path.getsize(fp)).encode())
    with open(fp, "rb") as f:
        h.update(f.read(chunk))
        f.seek(max(0, os.path.getsize(fp) - chunk))
        h.update(f.read(chunk))
    return h.hexdigest()[:20]


def archive_version(work, final, choices=None, notes=None, at=None):
    """Copy the render just made (render/<slug>.mp4 is overwritten next time) → versions/v<n>.mp4 + poster + choices at that
    time. On a Mac an APFS clone (cp -c) costs no space. Returns n."""
    vd = os.path.join(work, "versions")
    os.makedirs(vd, exist_ok=True)
    have = version_files(work)
    sig = file_sig(final)
    if have and have[0].get("sig") == sig:
        return have[0]["n"]                                   # already kept
    n = (have[0]["n"] + 1) if have else 1
    dst = os.path.join(vd, f"v{n}.mp4")
    if subprocess.run(["cp", "-c", final, dst], capture_output=True).returncode != 0:
        shutil.copy2(final, dst)
    poster = os.path.join(vd, f"v{n}.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2.0", "-i", dst, "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "4", poster],
                   check=False)
    meta = {"file": f"versions/v{n}.mp4", "poster": f"versions/v{n}.jpg" if os.path.exists(poster) else None,
            "at": at or _iso(os.path.getmtime(final)), "mtime": os.path.getmtime(final), "size": os.path.getsize(final),
            "seconds": video_seconds(dst, os.path.getmtime(dst)), "choices": choices or {}, "notes": notes or [], "sig": sig,
            "from": have[0]["n"] if have else None}
    with open(os.path.join(vd, f"v{n}.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return n


def script_sha(work):
    p = os.path.join(work, "script.txt")
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:16]


def user_script(work):
    """The script the user last pasted / edited (studio.json → userScript) or None."""
    return jload(os.path.join(work, "studio.json"), {}).get("userScript")


def script_guard(work):
    """ONB-08 → (ok, reason): the script in use must be the one the user pasted / edited last, or a version the user APPROVED."""
    us = user_script(work)
    if not us:
        return True, ""
    cur = script_sha(work)
    if cur == us.get("sha"):
        return True, "kịch bản đúng bản người dùng dán"
    ap = (jload(os.path.join(work, "approvals.json"), {}) or {}).get("script") or {}
    if ap.get("sha") == cur and "người dùng" in str(ap.get("by", "")) and str(ap.get("at", "")) >= str(us.get("at", "")):
        return True, "kịch bản khác bản dán nhưng người dùng đã duyệt bản này"
    return False, (f"script.txt KHÁC kịch bản người dùng dán lúc {us.get('at', '')[:16].replace('T', ' ')} (bản lưu: {us.get('file')}) "
                   "và người dùng chưa duyệt bản mới – khôi phục bản của người dùng hoặc xin người dùng duyệt")
