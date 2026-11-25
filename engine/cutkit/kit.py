"""Paths and helpers shared by the `cutkit` command and `cutkit mcp`.

The engine only wraps the public scripts in `scripts/`. It must never import Studio code (scripts/studio.py, ui.py,
agent.py, trial.py, taste.py) or anything under `pro/` – the Free export carries this package as it is (open core).
"""
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys

from . import app

KIT = app.ROOT                      # $CUTKIT_APP – see app.py
SCRIPTS = app.SCRIPTS


def home():
    """$CUTKIT_HOME (default ~/Cutkit) – read on every call so tests and the MCP server see the current value."""
    return os.path.abspath(os.path.expanduser(os.environ.get("CUTKIT_HOME") or "~/Cutkit"))


python = app.python


def script_cmd(name, *args):
    """A step as a child process: `cutkit step <name> …` (never `python scripts/<name>.py`)."""
    return app.step_cmd(name, *args)


def low_priority(cmd):
    """Long machine work runs politely (SYS-01). Windows: no `nice` – Day 4–5 replaces this with a priority class."""
    if os.name == "posix" and shutil.which("nice"):
        return ["nice", "-n", "15", *cmd]
    return list(cmd)


def run_script(name, *args, timeout=120, cwd=None):
    """Run one script and capture its output. Never raises on a non-zero exit – callers report it."""
    try:
        r = subprocess.run(script_cmd(name, *args), capture_output=True, text=True, timeout=timeout, cwd=cwd or KIT,
                           env=child_env())
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        return 124, e.stdout or "", f"quá {timeout} giây – dừng lại"


def child_env():
    env = dict(os.environ)
    env.setdefault("CUTKIT_HOME", home())
    env["CUTKIT_APP"] = KIT
    return env


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def jload(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def jsave(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def read_text(path, limit=400_000):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def script_sha(work):
    """Same fingerprint as scripts/versions.script_sha – an approval dies when script.txt changes after it."""
    p = os.path.join(work, "script.txt")
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:16]


def work_path(arg):
    """A video folder from an absolute path, a path relative to the current folder, `work/<slug>`,
    `projects/<p>/videos/<v>` or a bare slug (→ $CUTKIT_HOME/work/<slug>)."""
    if not arg:
        return None
    arg = os.path.expanduser(str(arg))
    if os.path.isabs(arg):
        return os.path.normpath(arg)
    cand = os.path.abspath(arg)
    if os.path.isdir(cand):
        return cand
    rels = [arg] if arg.startswith(("work/", "projects/")) else [os.path.join("work", arg), arg]
    for rel in rels:
        for base in (home(), KIT):          # the kit's own work/ holds demo videos (same order as dvcommon.home_path)
            if os.path.isdir(os.path.join(base, rel)):
                return os.path.join(base, rel)
    return os.path.join(home(), rels[0])


def proc_alive(pid):
    try:
        pid = int(pid)
        os.kill(pid, 0)
    except (OSError, ValueError, TypeError):
        return False
    if os.name != "posix":
        return True
    st = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(st) and "Z" not in st
