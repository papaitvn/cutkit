"""Background jobs: long steps (ingest, render, review) never block a tool call (plan § 3.4 – no call over ~45 s).

A job is one file `<video>/.cutkit/jobs/<id>.json` plus its log next to it. `start()` launches a detached
`cutkit _job <file>` process that runs the job's commands one after another and writes the outcome back into the
file, so the CLI, the MCP server and Studio all see the same state without a socket. Steps that write
`status.json` themselves (render.py, cut.py) keep doing so; `status()` reports both.
"""
import glob
import os
import subprocess
import sys
import time

from . import kit


def job_dir(work):
    return os.path.join(work, ".cutkit", "jobs")


def start(work, kind, commands, label, ok_codes=(0,)):
    """commands: list of argv lists. ok_codes: exit codes that still count as success (a check that found problems
    exits 1 – that is a result, not a crash). → job dict (state «running»)."""
    os.makedirs(job_dir(work), exist_ok=True)
    t = time.time()                    # ms in the id: two jobs started in one second must still sort in order
    jid = time.strftime("%Y%m%d-%H%M%S", time.localtime(t)) + f"{int(t * 1000) % 1000:03d}-{kind}"
    path = os.path.join(job_dir(work), jid + ".json")
    log = os.path.join(job_dir(work), jid + ".log")
    job = {"id": jid, "kind": kind, "label": label, "work": work, "commands": commands, "log": log,
           "state": "running", "startedAt": kit.now(), "pid": None, "okCodes": list(ok_codes)}
    kit.jsave(path, job)
    with open(log, "ab") as out:
        p = subprocess.Popen(kit.app.cutkit_cmd("_job", path),
                             stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=kit.KIT,
                             env=kit.child_env(), start_new_session=True)
    job["pid"] = p.pid          # the runner writes its own pid into the file
    return job


def run(path):
    """Body of the detached runner (`cutkit _job <file>`)."""
    job = kit.jload(path, {})
    job.update(pid=os.getpid(), state="running")
    kit.jsave(path, job)
    code = 0
    for cmd in job.get("commands") or []:
        print("$ " + " ".join(cmd), flush=True)
        code = subprocess.call(cmd, cwd=kit.KIT, env=kit.child_env(), stdout=sys.stdout, stderr=sys.stdout)
        if code not in (job.get("okCodes") or [0]):
            break
    job = kit.jload(path, job)
    job.update(state="done" if code in (job.get("okCodes") or [0]) else "failed", exitCode=code, endedAt=kit.now(),
               tail=_tail(job.get("log")))
    kit.jsave(path, job)
    return code


def _tail(log, n=12):
    lines = [l.rstrip() for l in kit.read_text(log, 2_000_000).splitlines() if l.strip()]
    return lines[-n:]


def latest(work, kind=None):
    files = sorted(glob.glob(os.path.join(job_dir(work), "*.json")))
    for f in reversed(files):
        j = kit.jload(f, None)
        if isinstance(j, dict) and (kind is None or j.get("kind") == kind):
            if j.get("state") == "running" and (not kit.proc_alive(j["pid"]) if j.get("pid") else
                                                 time.time() - os.path.getmtime(f) > 120):   # runner never started
                j["state"] = "interrupted"
            if j.get("state") == "running":
                j["tail"] = _tail(j.get("log"), 6)
            return j
    return None


def step_status(work):
    """status.json written by the step itself (dvcommon.status), with a liveness check like Studio's."""
    st = kit.jload(os.path.join(work, "status.json"), None)
    if not isinstance(st, dict) or st.get("state") not in ("running", "done", "failed"):
        return None
    st = dict(st)
    if st["state"] == "running" and not kit.proc_alive(st.get("pid")):
        st["state"] = "interrupted"
    return st


def busy(work):
    """→ running job/step of this video, or None."""
    j = latest(work)
    if j and j.get("state") == "running":
        return {"source": "job", **j}
    s = step_status(work)
    if s and s["state"] == "running":
        return {"source": "status", **s}
    return None
