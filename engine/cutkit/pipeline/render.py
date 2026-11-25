"""render – dựng video từ plan.json theo `engine`.

  engine "hyperframes": templates/<template>/build.py → `hyperframes check --json` (phải ok) → `hyperframes render`
                        → render/<slug>_noBGM.mp4 (lời + hiệu ứng tiếng) → trộn nhạc nền bằng ffmpeg → render/<slug>.mp4
  engine "remotion"   : `node templates/<template>/render.mjs <plan.json> <out.mp4>` (hợp đồng của mẫu Remotion)

Nhạc nền (audio.music): bỏ `offset` giây đầu (phách rơi đúng 0), âm lượng `volume`, hạ xuống 45% dưới lời dẫn nếu
duckUnderVoice, mờ dần `fadeOut` giây cuối. Kết quả: work/<slug>/render/<slug>.mp4 (+ <slug>_noBGM.mp4 nếu có nhạc).

Ví dụ:
  .venv/bin/python -I scripts/render.py work/dc/plan.json
  .venv/bin/python -I scripts/render.py work/dc/plan.json --check-only
  .venv/bin/python -I scripts/render.py projects/khach-a/videos/v1/plan.json   # kế thừa thương hiệu → dự án → video

Kế thừa: thiết lập của thương hiệu/dự án mà plan chưa ghi (brand, look.style, look.typography, style, endcard.look,
endcard.cta của dự án) được điền vào plan.resolved.json cạnh plan.json rồi dựng từ file đó; plan.json không bị sửa.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.checks import validate as VAL  # noqa: E402

HF_BIN = os.path.join(C.ROOT, "node_modules", ".bin", "hyperframes")
DUCK = 0.45


def music_bed(plan, work, out_wav):
    """Nhạc nền đã cắt offset, đủ thời lượng, hạ dưới lời dẫn, mờ cuối → wav stereo 48 kHz."""
    m = plan["audio"]["music"]
    D = float(plan["duration"])
    src = C.resolve(work, m["src"])
    vol = float(m.get("volume", 0.3))
    fade = float(m.get("fadeOut", 1.5))
    af = [f"atrim=start={float(m.get('offset', 0)):.3f}", "asetpts=PTS-STARTPTS", "aresample=48000", "aformat=channel_layouts=stereo",
          f"apad=whole_dur={D:.3f}", f"atrim=end={D:.3f}"]
    if m.get("duckUnderVoice"):
        spans = []
        for v in plan["audio"].get("voice") or []:
            s = float(v["start"])
            e = s + C.media_duration(C.resolve(work, v["src"]))
            spans.append((s, e))
        if spans:
            # 1 khi không có lời, DUCK khi có lời; dốc 0.25 s hai đầu
            terms = "+".join(f"clip(min((t-{s - 0.25:.3f})/0.25,({e + 0.25:.3f}-t)/0.25),0,1)" for s, e in spans)
            af.append(f"volume='1-{1 - DUCK:.3f}*min(1,{terms})':eval=frame")
    af.append(f"volume={vol:.3f}")
    if fade > 0:
        af.append(f"afade=t=out:st={max(0, D - fade):.3f}:d={fade:.3f}")
    C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-af", ",".join(af), "-c:a", "pcm_s16le", out_wav])


def mix(nobgm, bed, out):
    has_a = any(s.get("codec_type") == "audio" for s in C.ffprobe(nobgm)["streams"])
    if has_a:
        fc = "[0:a]aresample=48000[a0];[a0][1:a]amix=inputs=2:normalize=0:duration=first[a]"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", nobgm, "-i", bed, "-filter_complex", fc,
               "-map", "0:v", "-map", "[a]"]
    else:
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", nobgm, "-i", bed, "-map", "0:v", "-map", "1:a", "-shortest"]
    C.run(cmd + ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])


def loudness_fix(path, target=-14.0, tol=0.7):
    """AUD-01: đưa file cuối về −14 LUFS (±tol) bằng một mức tăng/giảm cố định + giới hạn đỉnh −1,5 dBTP (chỉ đổi tiếng)."""
    import re
    out = subprocess.run(["ffmpeg", "-nostats", "-threads", "2", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", out)
    if not m:
        return None
    I = float(m[-1])
    if abs(I - target) <= tol:
        return I
    tmp = path + ".loud.mp4"
    C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-threads", "2", "-y", "-i", path, "-map", "0:v", "-map", "0:a",
           "-c:v", "copy", "-af", f"volume={target - I:.2f}dB,alimiter=limit=0.84:level=false", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", tmp])
    os.replace(tmp, path)
    C.info(f"  âm lượng {I:.1f} → {target:.0f} LUFS (AUD-01)")
    return I


def hf_check(hf, report):
    r = subprocess.run([HF_BIN, "check", "--json", hf], cwd=hf, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        d = json.loads(r.stdout[r.stdout.index("{"):])
    except ValueError:
        C.die(f"hyperframes check không trả JSON:\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    os.makedirs(os.path.dirname(report), exist_ok=True)
    with open(report, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    probs = []
    for sec in ("lint", "runtime", "layout", "motion", "contrast", "craft", "audio"):
        for x in (d.get(sec) or {}).get("findings", []) if isinstance(d.get(sec), dict) else []:
            if x.get("severity") in ("error", "warning"):
                probs.append(f"[{sec}/{x.get('severity')}] {x.get('code')}: {x.get('selector', '')} {x.get('message', '')[:140]}")
    return d.get("ok", False), probs


HF_LABEL = {"compile": "Đang biên dịch trang hình", "extract_video": "Đang trích khung từ cảnh quay", "process_audio": "Đang xử lý âm thanh",
            "start_browsers": "Đang khởi động trình duyệt dựng", "capture": "Đang chụp từng khung hình", "encode": "Đang nén video",
            "mux": "Đang ghép hình và tiếng", "finalize": "Đang hoàn tất file"}


def run_with_progress(cmd, cwd, work, total_frames, plan_path, t0):
    """Chạy `hyperframes render` và đọc tiến độ THẬT từ các dòng máy-đọc của nó:
        @hf-progress {"code": "capture", "done": 88, "total": 354, "pct": 36}
    → status.json (bước, số khung, phần trăm) mỗi khi đổi, không quá ~3 lần/giây. Phần dựng hình chiếm 12–92 % của cả lần
    chạy (trước đó: kiểm tra kế hoạch + ghép trang + check; sau đó: trộn nhạc, cân âm lượng). Bản HyperFrames không in
    @hf-progress thì chỉ báo số giây đã chạy (percent = None) – không đoán từ các cặp số «n/N» khác trong nhật ký."""
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    buf, last_w, last_key = b"", 0.0, None
    cur = {"pct": None, "code": None, "done": None, "total": None}
    C.status(work, "render", label="Đang dựng hình", percent=12, plan=plan_path, frames=total_frames, frame=0)

    def publish(force=False):
        nonlocal last_w, last_key
        key = (cur["code"], cur["pct"], cur["done"])
        if not force and (key == last_key or time.time() - last_w < 0.3):
            return
        last_w, last_key = time.time(), key
        C.status(work, "render", label=HF_LABEL.get(cur["code"], "Đang dựng hình"),
                 percent=None if cur["pct"] is None else 12 + 80 * cur["pct"] / 100.0, plan=plan_path, step=cur["code"],
                 frame=cur["done"] if cur["code"] == "capture" else None,
                 frames=(cur["total"] if cur["code"] == "capture" else None) or total_frames, elapsed=round(time.time() - t0, 1))

    while True:
        chunk = p.stdout.read1(4096) if hasattr(p.stdout, "read1") else p.stdout.read(4096)
        if not chunk:
            break
        buf += chunk
        parts = buf.replace(b"\r", b"\n").split(b"\n")
        buf = parts.pop()
        for raw in parts:
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                continue
            if line.startswith("@hf-progress"):
                try:
                    d = json.loads(line[len("@hf-progress"):])
                except ValueError:
                    continue
                if isinstance(d.get("pct"), (int, float)):
                    cur["pct"] = max(cur["pct"] or 0.0, min(100.0, float(d["pct"])))      # không bao giờ lùi
                cur["code"] = d.get("code") or cur["code"]
                cur["done"], cur["total"] = d.get("done"), d.get("total")
                publish()
            elif not (line.startswith(("[initSession", "[BrowserManager", "[INFO]")) or "█" in line or "░" in line):
                print(line, flush=True)                 # cảnh báo/lỗi thật vẫn vào nhật ký; thanh tiến độ và dòng dò vết thì không
        if time.time() - last_w >= 1.0:                 # nhịp tim: «elapsed» vẫn chạy khi bước hiện tại im lặng
            publish(force=True)
    return p.wait()


ENGINE_BUILDERS = {"look-hf": "cutkit.styles.lookhf_build"}


def render_hf(plan, plan_path, work, a):
    tdir = os.path.join(C.ROOT, "templates", plan["template"])
    bpath = os.path.join(tdir, "build.py")
    if plan["template"] not in ENGINE_BUILDERS and not os.path.exists(bpath):
        C.die(f"mẫu {plan['template']} không có build.py (engine hyperframes cần templates/<mẫu>/build.py)")
    if not os.path.exists(HF_BIN):
        C.die(f"chưa cài hyperframes: chạy `npm install` trong {C.ROOT}")
    t_all = time.time()
    if plan["template"] in ENGINE_BUILDERS:                      # builders that live in the engine (compiled with it)
        mod = importlib.import_module(ENGINE_BUILDERS[plan["template"]])
    else:
        spec = importlib.util.spec_from_file_location("tpl_build", bpath)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    t0 = time.time()
    C.status(work, "build", label="Đang ghép kế hoạch dựng thành trang hình", percent=2, plan=plan_path)
    hf, warns = mod.build(plan_path, None, a.style)
    if not os.path.abspath(hf).startswith(os.path.abspath(work) + os.sep):
        # sealed style: the page lives in a private temp folder; HyperFrames' own file history must not keep copies either
        os.environ["HYPERFRAMES_HISTORY_ROOT"] = os.path.join(os.path.dirname(hf), "hf-history")
        cj = os.path.join(hf, "contrast.json")        # text-box measures (no style code) – qa.py --contrast reads them in the video
        if os.path.exists(cj):
            keep = os.path.join(work, "hf" if plan.get("slug", "") == os.path.basename(os.path.normpath(work)) else f"hf-{plan.get('slug')}")
            os.makedirs(keep, exist_ok=True)
            shutil.copy2(cj, os.path.join(keep, "contrast.json"))
    for w in warns:
        C.info(f"  CẢNH BÁO dựng: {w}")
    C.info(f"[1/3] dựng xong {hf} ({time.time() - t0:.1f}s)")
    report = os.path.join(work, "render", f"check_{plan['slug']}.json")
    C.status(work, "check", label="Đang kiểm tra khung hình, chữ và tương phản", percent=6, plan=plan_path)
    ok, probs = hf_check(hf, report)
    for p in probs[:30]:
        C.info(f"  {p}")
    if not ok:
        C.die(f"hyperframes check KHÔNG ok – xem {report}")
    C.info(f"[2/3] hyperframes check: ok ({len(probs)} cảnh báo)")
    if a.check_only:
        C.status(work, "check", "done", label="Kiểm tra xong (không dựng)", percent=100, plan=plan_path)
        return
    rdir = os.path.join(work, "render")
    os.makedirs(rdir, exist_ok=True)
    slug = plan["slug"]
    has_music = bool((plan.get("audio") or {}).get("music"))
    final = os.path.join(rdir, f"{slug}.mp4")
    first = os.path.join(rdir, f"{slug}_noBGM.mp4") if has_music else final
    t0 = time.time()
    cmd = [HF_BIN, "render", "--output", first, "--fps", str(int(round(plan["format"].get("fps", 30)))), "--quality", a.quality]
    if a.workers:
        cmd += ["--workers", a.workers]
    if a.browser_gpu == "off":      # GPU của máy bị treo (Chrome khởi động lại liên tục, kẹt ở session_init) → SwiftShader
        cmd += ["--no-browser-gpu"]
    elif a.browser_gpu == "on":
        cmd += ["--browser-gpu"]
    total = max(1, int(round(float(plan.get("duration") or 0) * float(plan["format"].get("fps", 30)))))
    rc = run_with_progress(cmd + [hf], hf, work, total, plan_path, t0)
    if rc != 0 or not os.path.exists(first):
        C.die("hyperframes render thất bại")
    C.info(f"[3/3] render {os.path.basename(first)} ({time.time() - t0:.0f}s)")
    C.status(work, "mix", label="Đang trộn nhạc và cân âm lượng", percent=94, plan=plan_path)
    if has_music:
        bed = os.path.join(rdir, f"{slug}_music.wav")
        music_bed(plan, work, bed)
        mix(first, bed, final)
        os.remove(bed)
        C.info(f"  trộn nhạc → {final}")
    loudness_fix(final)
    if not plan.get("_preview") and float(plan.get("duration") or 0) > 12.0:      # STO-09: giữ lại từng bản (Tiến trình phiên bản)
        try:
            from cutkit.core import versions as VS   # noqa: E402 – engine module (Studio imports it too)
            n = VS.archive_version(work, final, choices=C.load_json(os.path.join(work, "choices.json"), {})
                                   if os.path.exists(os.path.join(work, "choices.json")) else {},
                                   notes=(plan.get("_applied") or {}).get("notes"))
            C.info(f"  lưu thành Bản {n} → versions/v{n}.mp4")
        except Exception as e:      # noqa: BLE001 – lưu phiên bản hỏng không làm hỏng bản dựng
            C.info(f"  ! chưa lưu được phiên bản: {e}")
    C.status(work, "render", "done", label="Đã dựng xong", percent=100, plan=plan_path, output=final,
             seconds=round(time.time() - t_all, 1))
    C.info(f"xong: {final}")


def main():
    ap = argparse.ArgumentParser(description="Dựng video từ plan.json theo engine (hyperframes | remotion)")
    ap.add_argument("plan", help="plan.json")
    ap.add_argument("--check-only", action="store_true", help="hyperframes: chỉ dựng + check, không render")
    ap.add_argument("--no-validate", action="store_true", help="bỏ qua validate.py")
    ap.add_argument("--style", help="hyperframes: ghi đè plan.style")
    ap.add_argument("--quality", default="looks", help="hyperframes: draft | looks | delivery (mặc định looks)")
    ap.add_argument("--workers", default="2", help="hyperframes: số worker (mặc định 2 – RULES #10)")
    ap.add_argument("--browser-gpu", choices=["auto", "on", "off"], default="auto",
                    help="hyperframes: GPU cho Chrome khi chụp khung (off = phần mềm, chậm hơn nhưng không kẹt khi GPU treo)")
    ap.add_argument("--project", help="slug dự án (mặc định: tự nhận từ thư mục video / plan.project)")
    a = ap.parse_args()

    plan_path = C.plan_file(a.plan)
    plan, work = C.plan_paths(plan_path)
    # Brand → Project → Video: điền thiết lập kế thừa mà video chưa ghi → plan.resolved.json (plan.json giữ nguyên)
    from cutkit.core import project as P   # noqa: E402
    proj = a.project or (plan["project"].split("/")[1] if str(plan.get("project", "")).startswith("projects/") else None)
    res = P.resolve(plan, work, proj)
    if res["values"]:
        plan_path, filled = P.resolved_plan_path(plan_path, plan, res)
        if filled:
            plan = C.load_json(plan_path)
            C.info("  kế thừa: " + "; ".join(f"{k} = {v} [{src}]" for k, v, src in filled) + f" → {os.path.basename(plan_path)}")
    # STO-05: mẫu trước, chọn rồi mới dựng – bản đầy đủ chỉ dựng khi người dùng đã chọn mẫu giọng đọc + phong cách.
    # Miễn: mẫu ngắn (≤ 12 s), demo thành phần và phim ví dụ của thư viện (slug bắt đầu bằng "_demo"), --check-only.
    if (not a.check_only and float(plan.get("duration") or 0) > 12.0 and not plan.get("_preview")
            and not str(plan.get("slug", "")).startswith("_demo")):
        from cutkit.pipeline import preview as PV   # noqa: E402
        ok, why = PV.choices_state(work)
        if not ok:
            C.die("STO-05: " + why + ".\n  Làm mẫu 5–10 giây cho người dùng chọn trước (preview.py voices / cut / make / show), "
                  "ghi lựa chọn bằng preview.py choose; chỉ khi chính người dùng nói bỏ qua mới dùng preview.py skip --reason.")
        C.info(f"  mẫu đã chọn (STO-05): {why}")
        # ONB-08: kịch bản phải là bản người dùng dán (hoặc bản mới mà chính người dùng đã duyệt)
        from cutkit.core import versions as VS_   # noqa: E402
        ok, why = VS_.script_guard(work)
        if not ok:
            C.die("ONB-08: " + why + ".")
        # STO-11: người dùng xem và chốt «Kế hoạch dựng» (mở đầu, hiệu ứng, khung kết) trước khi quay – cả chế độ tự động
        from cutkit.core import buildplan as BP   # noqa: E402
        ok, why = BP.gate(work)
        if not ok:
            C.die("STO-11: " + why + ".")
        C.info(f"  {why} (STO-11)")
        # STO-06: lựa chọn hiệu ứng của người dùng (choices.json → effects) áp vào plan → plan.applied.json (plan.json giữ nguyên)
        from cutkit.legacy import choices_apply as CA   # noqa: E402
        plan_path, notes = CA.applied_plan_path(plan_path, plan, work)
        if notes:
            plan = C.load_json(plan_path)
            C.info("  lựa chọn của người dùng: " + "; ".join(notes) + f" → {os.path.basename(plan_path)}")
    global STATUS_WORK, RENDER_LOCK
    STATUS_WORK = work
    # SYS-01: mỗi lúc MỘT lần quay trên cả máy – phiên phụ / trợ lý / Studio chạy song song thì xếp hàng ở đây
    import fcntl
    RENDER_LOCK = open(os.path.join(C.HOME, ".render.lock"), "w")
    try:
        fcntl.flock(RENDER_LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        C.status(work, "validate", label="Đang chờ lượt quay (máy đang quay video khác)", percent=0, plan=plan_path)
        C.info("  máy đang quay video khác – chờ lượt (SYS-01)…")
        fcntl.flock(RENDER_LOCK, fcntl.LOCK_EX)
    C.status(work, "validate", label="Đang kiểm tra kế hoạch dựng", percent=0, plan=plan_path)
    if not a.no_validate:
        v = VAL.check(plan, work, VAL.V())
        for m in v.warnings:
            C.info(f"  ! {m}")
        if v.errors:
            for m in v.errors:
                C.info(f"  ✗ {m}")
            C.die(f"plan không hợp lệ ({len(v.errors)} lỗi) – sửa rồi chạy lại (hoặc --no-validate)")
    eng = plan.get("engine")
    if eng == "hyperframes":
        render_hf(plan, plan_path, work, a)
    elif eng == "remotion":
        mjs = os.path.join(C.ROOT, "templates", plan.get("template", ""), "render.mjs")
        if not os.path.exists(mjs):
            C.die(f"mẫu Remotion chưa có {mjs} (hợp đồng: node templates/<mẫu>/render.mjs <plan.json> <out.mp4>)")
        out = os.path.join(work, "render", f"{plan['slug']}.mp4")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        t0 = time.time()
        C.status(work, "render", label="Đang dựng hình", percent=None, plan=plan_path)
        r = subprocess.run(["node", mjs, plan_path, out], cwd=os.path.dirname(mjs))
        if r.returncode != 0:
            C.die(f"render Remotion thất bại (mã {r.returncode})")
        C.status(work, "render", "done", label="Đã dựng xong", percent=100, plan=plan_path, output=out, seconds=round(time.time() - t0, 1))
        C.info(f"xong: {out}")
    else:
        C.die(f"engine «{eng}» không hỗ trợ")


STATUS_WORK = None
RENDER_LOCK = None


def cli():
    """Entry point (`cutkit step render …` and the scripts/render.py shim): a failing step marks status.json «failed»."""
    try:
        main()
    except SystemExit as e:
        if e.code not in (0, None) and STATUS_WORK:      # một bước die() → Studio thấy «lỗi» ngay, kèm lý do
            C.status(STATUS_WORK, "render", "failed", label="Dựng bị lỗi", error=(C.LAST_ERROR or "")[:400])
        raise
    except KeyboardInterrupt:
        if STATUS_WORK:
            C.status(STATUS_WORK, "render", "failed", label="Đã dừng dựng", error="bị dừng giữa chừng")
        raise


if __name__ == "__main__":
    cli()
