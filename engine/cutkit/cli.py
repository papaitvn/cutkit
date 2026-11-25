"""`cutkit` – one command over the Cutkit engine. Every sub-command takes --json (the agent reads JSON; a person reads
the short Vietnamese line). `cutkit mcp` serves the same verbs to agents over stdio.

  cutkit doctor | setup [--run]          check the machine (setup --run installs what is missing)
  cutkit styles [list|pick|show|choose]  styles: list, three for a brief, one style's scene table, record the user's pick
  cutkit new "<name>" [--brief …]        new video folder in $CUTKIT_HOME
  cutkit brief <video> "<text>"          write or read the brief
  cutkit ingest <video> [--footage DIR]  scan footage (background job)
  cutkit next <video>                    the stepper: where the video stands and the one next step
  cutkit approve <video> script          record the user's approval of script.txt
  cutkit check <video> [--review]        validate plan.json + film.json; --review starts the picture review (QA-02)
  cutkit render <video>                  full render in the background (one at a time on the machine)
  cutkit status                          machine check + every video and its next step
  cutkit voices <video>                  the same sentence in a few voices (background job)
  cutkit sample <video> [--id A]         a 5–10 s opening in the chosen style (background render)
  cutkit job <video>                     progress of the latest background job
  cutkit revise <video> [--note …]       add or list the user's notes for the next round
  cutkit mcp                             stdio MCP server
  cutkit step <name> …                   one pipeline step (what used to be scripts/<name>.py)
"""
import argparse
import json
import sys

from . import __version__, commands as K


def parser():
    ap = argparse.ArgumentParser(prog="cutkit", description="Cutkit – dựng video tiếng Việt từ cảnh quay.")
    ap.add_argument("--version", action="version", version=f"cutkit {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="<lệnh>")

    def add(name, help_, aliases=()):
        p = sub.add_parser(name, help=help_, aliases=list(aliases))
        p.add_argument("--json", action="store_true", help="in kết quả dạng JSON")
        return p

    add("doctor", "kiểm máy: Python, Node, ffmpeg, Chrome, HyperFrames, khóa ElevenLabs")
    p = add("setup", "kiểm máy; --run cài phần còn thiếu")
    p.add_argument("--run", action="store_true")
    p = add("styles", "phong cách: list | pick <đề bài> | show <mã> | choose <video> <mã>")
    p.add_argument("action", nargs="?", default="list", choices=["list", "pick", "show", "choose"])
    p.add_argument("rest", nargs="*")
    p.add_argument("--industry")
    p = add("new", "tạo video mới")
    p.add_argument("name")
    p.add_argument("--brief")
    p.add_argument("--footage")
    p.add_argument("--brand")
    p.add_argument("--project")
    p.add_argument("--platform")
    p.add_argument("--duration", type=int)
    p.add_argument("--lang")
    p = add("brief", "ghi hoặc xem đề bài")
    p.add_argument("work")
    p.add_argument("text", nargs="?")
    p.add_argument("--platform")
    p.add_argument("--duration", type=int)
    p.add_argument("--lang")
    p = add("ingest", "quét cảnh quay (chạy nền)")
    p.add_argument("work")
    p.add_argument("--footage")
    p.add_argument("--stills", action="store_true")
    p.add_argument("--grid", action="store_true")
    p.add_argument("--wait", action="store_true", help="chạy ngay, chờ xong")
    p = add("next", "bước tiếp theo của một video")
    p.add_argument("work")
    p = add("approve", "ghi lần duyệt của người dùng")
    p.add_argument("work")
    p.add_argument("what", nargs="?", default="script", choices=["script", "final"])
    p = add("check", "kiểm plan.json + film.json; --review duyệt hình bản dựng")
    p.add_argument("work")
    p.add_argument("--review", action="store_true")
    p = add("render", "dựng bản đầy đủ (chạy nền)")
    p.add_argument("work")
    p.add_argument("--quality", choices=["draft", "looks", "delivery"])
    p.add_argument("--check-only", action="store_true")
    p.add_argument("--wait", action="store_true", help="chạy ngay, chờ xong")
    add("status", "kiểm máy + các video đang có và bước của từng video")
    p = add("voices", "đọc thử một câu bằng vài giọng (chạy nền)")
    p.add_argument("work")
    p.add_argument("--gender", choices=["female", "male"])
    p.add_argument("--voices", help="mã giọng, cách nhau bằng dấu phẩy")
    p = add("sample", "đoạn mẫu 5–10 giây theo phong cách (chạy nền)")
    p.add_argument("work")
    p.add_argument("--id", default="A")
    p.add_argument("--label")
    p.add_argument("--seconds", type=float, default=9.0)
    p = add("job", "tiến độ việc chạy nền gần nhất")
    p.add_argument("work")
    p = add("revise", "thêm hoặc xem ghi chú sửa của người dùng")
    p.add_argument("work")
    p.add_argument("--note")
    p.add_argument("--at", help="mốc giây trong bản dựng")
    p.add_argument("--version")
    sub.add_parser("mcp", help="máy chủ MCP qua stdio (cho Claude Code, Codex, Antigravity)")
    sub.add_parser("step", help="chạy một bước riêng: cutkit step <bước> … (cutkit step --list)")
    p = sub.add_parser("_job")      # internal: body of a background job
    p.add_argument("file")
    return ap


def dispatch(a):
    c = a.cmd
    if c == "doctor":
        return K.doctor()
    if c == "setup":
        return K.setup(run=a.run)
    if c == "styles":
        r = a.rest
        if a.action == "pick":
            return K.styles("pick", brief=" ".join(r), industry=a.industry)
        if a.action == "show":
            return K.styles("show", id=r[0] if r else None)
        if a.action == "choose":
            return K.styles("choose", work=r[0] if r else None, id=r[1] if len(r) > 1 else None)
        return K.styles("list")
    if c == "new":
        return K.new(a.name, brief=a.brief, footage=a.footage, brand=a.brand, project=a.project, platform=a.platform,
                     duration=a.duration, lang=a.lang)
    if c == "brief":
        return K.brief(a.work, a.text, platform=a.platform, duration=a.duration, lang=a.lang)
    if c == "ingest":
        return K.ingest(a.work, footage=a.footage, stills=a.stills, grid=a.grid, wait=a.wait)
    if c == "next":
        return K.next_(a.work)
    if c == "approve":
        return K.approve(a.work, a.what)
    if c == "check":
        return K.check(a.work, review=a.review)
    if c == "render":
        return K.render(a.work, quality=a.quality, check_only=a.check_only, wait=a.wait)
    if c == "job":
        return K.job(a.work)
    if c == "status":
        return K.status()
    if c == "voices":
        return K.voices(a.work, gender=a.gender, voice_ids=a.voices)
    if c == "sample":
        return K.sample(a.work, id=a.id, label=a.label, seconds=a.seconds)
    if c == "revise":
        return K.revise(a.work, note=a.note, at=a.at, version=a.version)
    raise SystemExit(f"không rõ lệnh {c}")


def human(res):
    """Short reading for a person: the Vietnamese line, then the few things worth seeing."""
    lines = [res.get("say") or ""]
    if res.get("state"):
        lines[0] = f"[{res['state']}] " + lines[0]
    for d in res.get("do") or []:
        lines.append("  → " + (d.get("cli") or d.get("script") or ""))
    for q in res.get("ask") or []:
        lines.append(f"  ? {q['question']} " + " / ".join(q["options"]))
    for c in res.get("checks") or []:
        if isinstance(c, dict) and "label" in c:
            lines.append(f"  {'✓' if c['ok'] else '✗'} {c['label']}" + (f" – {c['detail']}" if c.get("detail") else "")
                         + (f"  ({c['fix']})" if c.get("fix") else ""))
    for s in res.get("styles") or []:
        lines.append(f"  {s['id']:<16} {s.get('name') or ''}" + (f"  {s['sheet']}" if s.get("sheet") else ""))
    if res.get("table"):
        lines.append(res["table"].rstrip())
    for im in (res.get("images") or [])[:12] if not res.get("styles") else []:
        lines.append(f"  ảnh: {im}")
    for v in res.get("videos") or []:
        lines.append(f"  video: {v}")
    if res.get("work") and res.get("state") is None:
        lines.append(f"  thư mục: {res['work']}")
    return "\n".join(l for l in lines if l is not None)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["step"]:                 # `cutkit step <name> …` – one pipeline step with its own arguments
        from . import app
        if len(argv) < 2 or argv[1] in ("-h", "--help", "--list"):
            print("cutkit step <bước> [đối số…] – các bước:\n  " + "\n  ".join(f"{n:<14} {m}" for n, m in sorted(app.MODULE.items())))
            return 0
        return app.run_step(argv[1], argv[2:])
    from . import ext
    ext.load()
    if argv[:1] and argv[0] in ext.CLI:      # a command added by an add-on (Studio: studio, licence, update)
        res = ext.CLI[argv[0]][1](argv[1:])
        json.dump(res, sys.stdout, ensure_ascii=False, indent=1) if "--json" in argv else print(human(res))
        return 0 if res.get("ok") else 1
    a = parser().parse_args(argv)
    if a.cmd == "mcp":
        from . import mcp_server
        return mcp_server.main()
    if a.cmd == "_job":
        from . import jobs
        return jobs.run(a.file)
    res = dispatch(a)
    if getattr(a, "json", False):
        json.dump(res, sys.stdout, ensure_ascii=False, indent=1)
        sys.stdout.write("\n")
    else:
        print(human(res))
    return 0 if res.get("ok") else (3 if res.get("notYet") else 1)
