"""critic – independent critic for a rendered film (WP5.2). The composer never grades its own film: a separate session receives only
sampled frames, the narration and the rubric, and returns findings with timestamps; the composer fixes and re-renders at most twice.

  PY scripts/critic.py pack <video.mp4> --plan <plan.json>      → <render dir>/critic/round-<n>/ (frames, narration.txt, avoid.txt,
                                                                   rubric.md, prompt.md); refuses a third round (cap 2 fix rounds)
  PY scripts/critic.py run <pack dir>                           → findings.json (a fresh `claude -p` with Read on the pack only;
                                                                   never under unittest)
  PY scripts/critic.py show <pack dir>

Frames: every 0.5 s in the first 3 s (the hook decides the scroll), then one every
3 s; at most 24. The rubric comes from the resolver (pro/data/review-rubric.md → data/defaults/).
"""
import argparse
import json
import os
import subprocess
import sys

from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.kb import kbcore as K  # noqa: E402

MAX_ROUNDS = 3          # round 1 = first critique, rounds 2–3 = after at most two fixes
MAX_FRAMES = 24


def sample_times(plan, work, dur):
    ts = [round(x * 0.5, 2) for x in range(7)]
    t = 3.0
    while t < dur:
        ts.append(round(t + 1.5, 2))
        t += 3.0
    ts = sorted({min(t, max(0.0, dur - 0.1)) for t in ts})
    if len(ts) > MAX_FRAMES:                                   # keep the dense opening, thin the body evenly
        head = [t for t in ts if t < 3.0]
        body = [t for t in ts if t >= 3.0]
        step = len(body) / (MAX_FRAMES - len(head))
        ts = head + [body[int(i * step)] for i in range(MAX_FRAMES - len(head))]
    return ts


def pack(video, plan_path, out=None):
    plan, work = C.plan_paths(plan_path)
    base = out or os.path.join(os.path.dirname(os.path.abspath(video)), "critic")
    os.makedirs(base, exist_ok=True)
    rounds = sorted(int(d.split("-")[1]) for d in os.listdir(base) if d.startswith("round-") and d.split("-")[1].isdigit())
    n = (rounds[-1] + 1) if rounds else 1
    if n > MAX_ROUNDS:
        C.die(f"đã chấm {MAX_ROUNDS} vòng (1 lần đầu + 2 lần sửa) – dừng sửa, đưa người dùng xem với các điểm còn lại")
    d = os.path.join(base, f"round-{n}")
    os.makedirs(d)
    dur = C.media_duration(video) or float(plan.get("duration") or 0)
    for t in sample_times(plan, work, dur):
        subprocess.run(["nice", "-n", "15", "ffmpeg", "-v", "error", "-y", "-threads", "2", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                        "-vf", "scale=540:-2", "-q:v", "3", os.path.join(d, f"frame-{t:06.2f}s.jpg")], check=False)
    words = " ".join(str(w.get("w", "")) for w in plan.get("words") or [])
    if not words and os.path.exists(os.path.join(work, "script.txt")):
        words = open(os.path.join(work, "script.txt"), encoding="utf-8").read()
    open(os.path.join(d, "narration.txt"), "w", encoding="utf-8").write(words.strip() + "\n")
    es = C.load_json(os.path.join(work, "edit-system.json"), {}) or {}
    avoid = (es.get("system") or {}).get("anti_patterns") or []
    open(os.path.join(d, "avoid.txt"), "w", encoding="utf-8").write("\n".join(f"- {a}" for a in avoid) + "\n" if avoid else "- (không có hệ dựng)\n")
    rp, tier = K.knowledge_path("data/review-rubric.md")
    rubric = open(rp, encoding="utf-8").read() if rp else "Chấm cấu trúc, hình khớp lời, nhất quán, nhịp. Trả JSON findings."
    open(os.path.join(d, "rubric.md"), "w", encoding="utf-8").write(rubric)
    prompt = (f"Bạn là người chấm phim độc lập. Trong thư mục này có {len([f for f in os.listdir(d) if f.startswith('frame-')])} khung "
              f"hình (tên tệp = giây), narration.txt (lời đọc), avoid.txt (điều cần tránh của hệ dựng) và rubric.md. Mở xem TỪNG khung "
              f"hình, đọc lời và điều cần tránh, rồi chấm đúng theo rubric.md. Phim dài {dur:.1f} s, vòng chấm {n}. Chỉ trả JSON như "
              f"rubric yêu cầu, không viết gì khác.")
    open(os.path.join(d, "prompt.md"), "w", encoding="utf-8").write(prompt + "\n")
    C.save_json(os.path.join(d, "meta.json"), {"video": os.path.abspath(video), "plan": os.path.abspath(plan_path), "round": n,
                                               "duration": dur, "rubric": tier})
    return d


def run(d):
    if "unittest" in sys.modules:
        C.die("critic.run không chạy trong bài kiểm tra (không gọi Claude)")
    prompt = open(os.path.join(d, "prompt.md"), encoding="utf-8").read()
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "text", "--tools", "Read", "--allowedTools", f"Read({d}/**)",
                        "--setting-sources", "project", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}'],
                       cwd=d, capture_output=True, text=True, timeout=900)
    txt = r.stdout.strip()
    try:
        doc = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
    except ValueError:
        doc = {"error": "người chấm không trả JSON", "raw": txt[-2000:]}
    C.save_json(os.path.join(d, "findings.json"), doc)
    return doc


def show(d):
    doc = C.load_json(os.path.join(d, "findings.json"), {}) or {}
    if doc.get("error"):
        print("✗", doc["error"])
        return doc
    print("Điểm:", ", ".join(f"{k} {v}/5" for k, v in (doc.get("scores") or {}).items()), "·", doc.get("verdict"))
    for f in sorted(doc.get("findings") or [], key=lambda x: float(x.get("t") or 0)):
        print(f"  {float(f.get('t') or 0):5.1f}s [{f.get('severity')}] {f.get('part')}: {f.get('problem')} → {f.get('fix')}")
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack"); p.add_argument("video"); p.add_argument("--plan", required=True); p.add_argument("--out")
    p = sub.add_parser("run"); p.add_argument("dir")
    p = sub.add_parser("show"); p.add_argument("dir")
    a = ap.parse_args()
    if a.cmd == "pack":
        print("✓ gói cho người chấm:", pack(a.video, a.plan, a.out))
    elif a.cmd == "run":
        run(a.dir)
        show(a.dir)
    else:
        show(a.dir)


if __name__ == "__main__":
    main()
