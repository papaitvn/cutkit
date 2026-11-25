"""review – cổng duyệt hình ảnh trước khi giao (QA-02): đo trên THÀNH PHẨM xem video có «sống» và «đầy khung» như các
video tham chiếu hay không, và xuất bảng khung hình để người/agent duyệt bằng mắt theo docs/quality/REVIEW.md.

Vì sao có file này: validate.py/qa.py chỉ bắt lỗi kỹ thuật (tương phản, âm lượng, khung đen). Một video có thể qua hết mà vẫn
nhạt: ảnh nhỏ nằm giữa nền mờ, 40 giây không có gì đổi, mở đầu đứng im. Các số đo dưới đây lấy ngưỡng từ video tham chiếu
(video dựng tay đã được duyệt + video người dùng gửi làm mẫu), không phải từ cảm tính.

  .venv/bin/python -I scripts/review.py measure <video> [--json]
  .venv/bin/python -I scripts/review.py sheet   <video> [--every 3] [--until 30] [--out sheet.jpg]
  .venv/bin/python -I scripts/review.py profile <tên> <video…> [--note "…"]      # lập ngưỡng từ video tham chiếu
  .venv/bin/python -I scripts/review.py check   <video> [--profile <tên>]        # so với ngưỡng; exit 1 nếu rớt
  .venv/bin/python -I scripts/review.py profiles                                 # liệt kê bộ ngưỡng

Số đo (lấy mẫu 4 khung/giây, ảnh xám thu nhỏ; chia ô 20×20 px):
  mush        tỉ lệ diện tích là «nền mờ» (ít chi tiết nhưng không phẳng: nền blur, bokeh) – trung vị theo thời gian. Thấp = đầy khung.
  detail      tỉ lệ diện tích có chi tiết sắc nét – trung vị.
  mush_time   phần thời lượng mà hơn 40% khung là nền mờ.
  motion      mức đổi hình giữa hai khung liền nhau (trung vị, thang 0–255) – chuyển động máy/hiệu ứng liên tục.
  changes10   số «sự kiện đổi hình» (cắt, chuyển cảnh, thẻ chữ / phụ đề / hình vẽ vào–ra, đo theo từng ô 6×6) mỗi 10 giây.
  static_max  đoạn dài nhất (giây) không có sự kiện đổi hình nào.
  hook_changes số sự kiện đổi hình trong 3 giây đầu;  hook_motion mức đổi hình trung bình 3 giây đầu.
  first_sound giây đầu tiên có tiếng (> −35 dB).
"""
import argparse, json, math, os, subprocess, sys

import numpy as np

from cutkit import app as _app  # noqa: E402

ROOT = _app.ROOT
PROFILES = os.path.join(ROOT, "data", "quality-profiles.json")
FPS = 4
BLOCK = 20
# hướng tốt của từng số đo: +1 = càng cao càng tốt, −1 = càng thấp càng tốt
DIRECTION = {"mush": -1, "detail": +1, "mush_time": -1, "motion": +1, "changes10": +1, "static_max": -1,
             "hook_changes": +1, "hook_motion": +1, "first_sound": -1}
LABEL_VI = {
    "mush": "nền mờ chiếm khung (trung vị)", "detail": "diện tích có chi tiết", "mush_time": "thời lượng bị nền mờ lấn",
    "motion": "chuyển động liên tục", "changes10": "sự kiện đổi hình mỗi 10 giây", "static_max": "đoạn đứng hình dài nhất (giây)",
    "hook_changes": "sự kiện đổi hình trong 3 giây đầu", "hook_motion": "chuyển động 3 giây đầu", "first_sound": "giây đầu tiên có tiếng",
}
ADVICE_VI = {
    "mush": "ảnh/cảnh đang nằm nhỏ giữa nền mờ – cắt đầy khung và lia qua ảnh, hoặc dùng bố cục ghép/khối màu thương hiệu",
    "detail": "khung hình trống – phóng cảnh lớn hơn, thêm lớp đồ họa hoặc bố cục ghép",
    "mush_time": "quá nhiều thời lượng dùng nền mờ – chỉ dùng như ngoại lệ ngắn",
    "motion": "cảnh gần như đứng im – tăng hành trình chuyển động máy (8–12%), thêm vệt sáng/hạt/parallax",
    "changes10": "quá ít thay đổi – thêm cắt theo nhịp, chuyển cảnh, đồ họa theo từng câu (VIS-11)",
    "static_max": "có đoạn dài không đổi gì – chèn cú cắt, đổi khung hoặc đồ họa ở giữa",
    "hook_changes": "3 giây đầu không có gì xảy ra – cần mở đầu thiết kế: chuỗi cắt nhanh + tiêu đề động (VIS-11)",
    "hook_motion": "3 giây đầu quá tĩnh – mở bằng chuyển động mạnh nhất của video",
    "first_sound": "đầu video im lặng – tiếng/nhạc phải vào ngay khung đầu",
}


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, **kw)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
             "-of", "json", path], text=True)
    if r.returncode != 0:
        sys.exit(f"✗ không đọc được video: {path}\n{r.stderr[-300:]}")
    d = json.loads(r.stdout)
    st = d["streams"][0]
    return int(st["width"]), int(st["height"]), float(d["format"]["duration"])


def small_size(w, h, long_side=320):
    s = long_side / max(w, h)
    sw, sh = int(round(w * s / BLOCK)) * BLOCK, int(round(h * s / BLOCK)) * BLOCK
    return max(BLOCK, sw), max(BLOCK, sh)


def frames(path, fps=FPS):
    """→ (ndarray [n, h, w] uint8 xám, fps)."""
    w, h, _ = probe(path)
    sw, sh = small_size(w, h)
    r = run(["ffmpeg", "-v", "error", "-threads", "2", "-i", path, "-vf", f"fps={fps},scale={sw}:{sh},format=gray",
             "-f", "rawvideo", "-"])
    if r.returncode != 0 or not r.stdout:
        sys.exit(f"✗ ffmpeg không giải mã được {path}: {r.stderr.decode('utf-8', 'replace')[-300:]}")
    n = len(r.stdout) // (sw * sh)
    return np.frombuffer(r.stdout[: n * sw * sh], dtype=np.uint8).reshape(n, sh, sw), fps


def block_classes(fr):
    """Mỗi ô 20×20 → 'detail' (có nét), 'flat' (phẳng – khối màu thiết kế), 'mush' (mờ: không nét, không phẳng).
    Trả (detail_share, mush_share) theo từng khung."""
    f = fr.astype(np.float32)
    n, h, w = f.shape
    gx = np.abs(np.diff(f, axis=2))[:, :, : w - w % BLOCK or None]
    gy = np.abs(np.diff(f, axis=1))[:, : h - h % BLOCK or None, :]
    by, bx = h // BLOCK, w // BLOCK

    # gradient trung bình mỗi ô (dùng phần giao của hai bản đồ)
    gxp = np.pad(gx, ((0, 0), (0, 0), (0, w - gx.shape[2])), mode="edge")[:, : by * BLOCK, : bx * BLOCK]
    gyp = np.pad(gy, ((0, 0), (0, h - gy.shape[1]), (0, 0)), mode="edge")[:, : by * BLOCK, : bx * BLOCK]
    grad = (gxp + gyp).reshape(n, by, BLOCK, bx, BLOCK).mean(axis=(2, 4))
    blk = f[:, : by * BLOCK, : bx * BLOCK].reshape(n, by, BLOCK, bx, BLOCK)
    std = blk.std(axis=(2, 4))
    detail = grad > 5.0
    flat = (~detail) & (std < 2.2)
    # Khối màu thiết kế có hạt phim/viền tối vẫn là «phẳng»: nếu toàn bộ vùng ít chi tiết của khung có độ sáng gần như
    # đồng đều (các ô chênh nhau ít) thì đó là tấm nền màu, không phải ảnh bị làm mờ (ảnh mờ đổi sáng tối theo vùng).
    means = blk.mean(axis=(2, 4))
    low = ~detail
    for i in range(n):
        if low[i].sum() >= 6 and float(means[i][low[i]].std()) < 7.0:
            flat[i] = low[i]
    mush = low & (~flat)
    tot = by * bx
    return detail.reshape(n, -1).sum(1) / tot, mush.reshape(n, -1).sum(1) / tot


EV_FPS = 10          # change detection reads its own small grey frames: cuts are one-step spikes at 10 fps, slow pans are not
EV_GRID = 6          # 6 × 6 blocks: a caption, label or drawn card changes a few blocks while the rest of the picture stays


def event_frames(path, fps=EV_FPS, long_side=144):
    w, h, _ = probe(path)
    s = long_side / max(w, h)
    sw, sh = max(EV_GRID, int(w * s) // EV_GRID * EV_GRID), max(EV_GRID, int(h * s) // EV_GRID * EV_GRID)
    r = run(["ffmpeg", "-v", "error", "-threads", "2", "-i", path, "-an", "-vf", f"fps={fps},scale={sw}:{sh},format=gray",
             "-f", "rawvideo", "-"])
    n = len(r.stdout or b"") // (sw * sh)
    return np.frombuffer(r.stdout[: n * sw * sh], dtype=np.uint8).reshape(n, sh, sw).astype(np.float32) / 255.0


def change_events(f, fps=EV_FPS, win=1.0, k=4.0, cut_frac=0.5, block_abs=0.05, gap=3):
    """Frame indices of «visible change» events: a block of the 6 × 6 grid jumps above its OWN motion over the last/next second
    (k × local median) – a cut (≥ half the blocks), a caption / label / drawn card coming in or going out (one block is enough).
    A burst of changing frames (an animation, a whip) is one event; events are ≥ 0.4 s apart. The old whole-frame test missed
    cuts and cards on moving footage (3 of 9 planned changes in a 10 s sample) – each block now has its own baseline."""
    n = len(f)
    if n < 3:
        return []
    G = EV_GRID
    h, w = f.shape[1] // G * G, f.shape[2] // G * G
    b = np.abs(np.diff(f[:, :h, :w], axis=0)).reshape(n - 1, G, h // G, G, w // G).mean(axis=(2, 4)).reshape(n - 1, -1)
    W = int(fps * win)
    flag = np.zeros(n - 1, dtype=bool)
    score = np.zeros(n - 1)
    for i in range(n - 1):
        idx = [j for j in range(max(0, i - W), min(n - 1, i + W + 1)) if abs(j - i) > 1]
        base = np.median(b[idx], axis=0) if idx else np.zeros(b.shape[1])
        sp = b[i] > np.maximum(0.03, k * base + 0.01)
        score[i] = sp.mean()
        flag[i] = score[i] >= cut_frac or bool((sp & (b[i] > block_abs)).any())
    out, last = [], -99
    for i in range(n - 1):
        if not flag[i]:
            continue
        cut = score[i] >= cut_frac and (i == 0 or score[i] >= score[i - 1])
        if (i - last > gap or cut) and (not out or (i - out[-1]) / fps >= 0.4):
            out.append(i)
        last = i
    return [i + 1 for i in out]


def first_sound(path, limit=6.0):
    r = run(["ffmpeg", "-v", "error", "-t", str(limit), "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"])
    if r.returncode != 0 or len(r.stdout) < 1600:
        return None
    a = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    win = 400   # 50 ms
    k = len(a) // win
    rms = np.sqrt((a[: k * win].reshape(k, win) ** 2).mean(1) + 1e-12)
    idx = np.where(20 * np.log10(rms) > -35.0)[0]
    return round(float(idx[0]) * 0.05, 2) if len(idx) else float(limit)


def measure(path):
    w, h, dur = probe(path)
    fr, fps = frames(path)
    detail, mush = block_classes(fr)
    diff = np.abs(fr[1:].astype(np.int16) - fr[:-1].astype(np.int16)).mean(axis=(1, 2)) if len(fr) > 1 else np.array([])
    ev = change_events(event_frames(path))
    times = [round(i / EV_FPS, 2) for i in ev]
    gaps = np.diff([0.0] + times + [dur]) if times else np.array([dur])
    k3 = int(3 * fps)
    out = {
        "file": os.path.basename(path), "width": w, "height": h, "duration": round(dur, 2),
        "mush": round(float(np.median(mush)), 3), "detail": round(float(np.median(detail)), 3),
        "mush_time": round(float((mush > 0.4).mean()), 3),
        "motion": round(float(np.median(diff)), 2) if len(diff) else 0.0,
        "changes10": round(len(ev) / max(dur, 0.1) * 10, 2),
        "static_max": round(float(gaps.max()), 1),
        "hook_changes": int(sum(1 for t in times if t <= 3.0)),
        "hook_motion": round(float(diff[:k3].mean()), 2) if len(diff) else 0.0,
        "first_sound": first_sound(path),
        "change_times": times,
    }
    return out


def sheet(path, every=3.0, until=None, out=None, cols=10, cell_w=216):
    from PIL import Image, ImageDraw
    w, h, dur = probe(path)
    end = min(dur, until) if until else dur
    ch = int(round(cell_w * h / w / 2)) * 2
    r = run(["ffmpeg", "-v", "error", "-threads", "2", "-t", str(end), "-i", path, "-vf",
             f"fps=1/{every},scale={cell_w}:{ch}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    n = len(r.stdout) // (cell_w * ch * 3)
    if n == 0:
        sys.exit("✗ không trích được khung hình")
    arr = np.frombuffer(r.stdout[: n * cell_w * ch * 3], dtype=np.uint8).reshape(n, ch, cell_w, 3)
    rows = math.ceil(n / cols)
    img = Image.new("RGB", (cols * cell_w, rows * (ch + 16)), (18, 18, 20))
    dr = ImageDraw.Draw(img)
    for i in range(n):
        x, y = (i % cols) * cell_w, (i // cols) * (ch + 16)
        img.paste(Image.fromarray(arr[i]), (x, y + 16))
        dr.text((x + 4, y + 2), f"{i * every + every / 2:.1f}s", fill=(230, 230, 230))
    out = out or os.path.join(os.path.dirname(os.path.abspath(path)), "review", "sheet.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out, quality=88)
    return out


def pro_profiles_path():
    """Per-industry profiles learned from references are craft knowledge → pro/data/quality-profiles.json (open core)."""
    from cutkit.kb import kbcore as KB   # noqa: E402
    pd = KB.pro_dir()
    return os.path.join(pd, "data", "quality-profiles.json") if pd else None


def load_profiles(path=None):
    """Public profiles (data/) merged with pro profiles (pro/data/) when present; pro wins on a name clash."""
    def rd(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None
    if path:
        return rd(path) or {"profiles": {}}
    base = rd(PROFILES) or {"_doc": "Ngưỡng duyệt hình ảnh (scripts/review.py, QA-02) lập từ video tham chiếu. Không chứa tên/đường dẫn "
                                    "tư liệu khách – chỉ số đo.", "profiles": {}}
    pp = pro_profiles_path()
    pro = rd(pp) if pp else None
    if pro:
        base = dict(base, profiles=dict(base.get("profiles") or {}, **(pro.get("profiles") or {})))
    return base


def make_profile(name, paths, note="", industry=None):
    ms = [measure(p) for p in paths]
    prof = {"note": note, "n": len(ms), "orientation": "vertical" if ms[0]["height"] > ms[0]["width"] else "landscape",
            "refs": [{k: m[k] for k in DIRECTION if m.get(k) is not None} | {"duration": m["duration"]} for m in ms],
            "threshold": {}}
    for k, d in DIRECTION.items():
        vals = sorted(m[k] for m in ms if m.get(k) is not None)
        if not vals:
            continue
        # ngưỡng = mức của nhóm tham chiếu YẾU nhất còn chấp nhận được (phân vị 25 theo hướng xấu), nới 10%
        q = float(np.percentile(vals, 25 if d > 0 else 75))
        thr = q * (0.9 if d > 0 else 1.1) if q else q
        if k == "first_sound":
            thr = max(thr, 0.5)          # tiếng vào trong nửa giây đầu là đạt (video tham chiếu thường vào ngay khung đầu)
        if k == "static_max":
            thr = 10.0                   # VIS-10: không quá 10 giây không đổi gì – luật thắng điểm yếu của video tham chiếu
        prof["threshold"][k] = round(thr, 3)
    target = pro_profiles_path() if (industry or "").strip() else PROFILES   # industry profiles are learned → pro/
    if industry:
        prof["industry"] = industry
    data = load_profiles(target) if target else load_profiles()
    data.setdefault("profiles", {})[name] = prof
    os.makedirs(os.path.dirname(target or PROFILES), exist_ok=True)
    with open(target or PROFILES, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return prof, ms


def pick_profile(data, name, m, industry=None):
    ps = data.get("profiles", {})
    if name:
        if name not in ps:
            sys.exit(f"✗ không có bộ ngưỡng «{name}» – xem: review.py profiles")
        return name, ps[name]
    ori = "vertical" if m["height"] > m["width"] else "landscape"
    if industry:                                  # the video's industry profile first (edit-system.json next to the render)
        for k, p in ps.items():
            if p.get("industry") == industry and p.get("orientation") == ori:
                return k, p
    for k, p in ps.items():
        if p.get("orientation") == ori and not p.get("industry"):
            return k, p
    return None, None


def check(m, prof):
    fails, passes = [], []
    for k, thr in prof["threshold"].items():
        v = m.get(k)
        if v is None:
            continue
        d = DIRECTION[k]
        ok = v >= thr if d > 0 else v <= thr
        (passes if ok else fails).append((k, v, thr))
    return fails, passes


def report(m, name, prof, fails, passes, sheet_path):
    L = [f"# Duyệt hình ảnh (QA-02) – {m['file']}", "",
         f"- Thời lượng {m['duration']} s · {m['width']}×{m['height']} · bộ ngưỡng «{name}» ({prof['n']} video tham chiếu)",
         f"- Bảng khung hình để duyệt bằng mắt: {sheet_path}", ""]
    L.append("| Số đo | Video | Ngưỡng | Kết quả |")
    L.append("|---|---|---|---|")
    for k, v, thr in fails + passes:
        sign = "≥" if DIRECTION[k] > 0 else "≤"
        okk = (k, v, thr) in passes
        L.append(f"| {LABEL_VI[k]} | {v} | {sign} {thr} | {'✓' if okk else '✗'} |")
    if fails:
        L += ["", "## Cần sửa trước khi giao"]
        L += [f"- **{LABEL_VI[k]}** = {v} (cần {'≥' if DIRECTION[k] > 0 else '≤'} {thr}): {ADVICE_VI[k]}" for k, v, thr in fails]
    L += ["", "## Duyệt bằng mắt (bắt buộc – xem docs/quality/REVIEW.md)",
          "Mở bảng khung hình và trả lời từng câu trong REVIEW.md; số đo đạt KHÔNG thay cho bước này."]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Cổng duyệt hình ảnh trước khi giao (QA-02)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("measure"); a.add_argument("video"); a.add_argument("--json", action="store_true")
    a = sub.add_parser("sheet"); a.add_argument("video"); a.add_argument("--every", type=float, default=3.0)
    a.add_argument("--until", type=float); a.add_argument("--out")
    a = sub.add_parser("profile"); a.add_argument("name"); a.add_argument("videos", nargs="+"); a.add_argument("--note", default="")
    a.add_argument("--industry", help="slug ngành TikTok – bộ ngưỡng theo ngành, lưu vào thư mục kiến thức riêng")
    a = sub.add_parser("check"); a.add_argument("video"); a.add_argument("--profile"); a.add_argument("--json", action="store_true")
    sub.add_parser("profiles")
    args = ap.parse_args()

    if args.cmd == "measure":
        m = measure(args.video)
        if args.json:
            print(json.dumps(m, ensure_ascii=False))
        else:
            for k in DIRECTION:
                print(f"{LABEL_VI[k]:<40} {m.get(k)}")
            print("đổi hình tại (s):", " ".join(str(t) for t in m["change_times"][:60]))
    elif args.cmd == "sheet":
        print(sheet(args.video, args.every, args.until, args.out))
    elif args.cmd == "profile":
        prof, ms = make_profile(args.name, args.videos, args.note, args.industry)
        print(f"✓ bộ ngưỡng «{args.name}» từ {prof['n']} video{' (ngành ' + args.industry + ', thư mục kiến thức riêng)' if args.industry else ''}")
        for k, v in prof["threshold"].items():
            print(f"  {LABEL_VI[k]:<40} {'≥' if DIRECTION[k] > 0 else '≤'} {v}")
    elif args.cmd == "profiles":
        for k, p in load_profiles().get("profiles", {}).items():
            print(f"{k}: {p['n']} video · {p.get('orientation')} · {p.get('note', '')}")
    elif args.cmd == "check":
        m = measure(args.video)
        ind = None
        for d in (os.path.dirname(os.path.abspath(args.video)), os.path.dirname(os.path.dirname(os.path.abspath(args.video)))):
            es = os.path.join(d, "edit-system.json")
            if os.path.exists(es):
                ind = ((json.load(open(es, encoding="utf-8")).get("system")) or {}).get("industry")
                break
        name, prof = pick_profile(load_profiles(), args.profile, m, ind)
        if not prof:
            sys.exit("✗ chưa có bộ ngưỡng nào cho khổ video này – lập bằng: review.py profile <tên> <video tham chiếu…>")
        fails, passes = check(m, prof)
        sp = sheet(args.video)
        rp = os.path.join(os.path.dirname(sp), "review.md")
        with open(rp, "w", encoding="utf-8") as f:
            f.write(report(m, name, prof, fails, passes, sp))
        if args.json:
            print(json.dumps({"metrics": m, "profile": name, "fails": [f[0] for f in fails], "sheet": sp, "report": rp},
                             ensure_ascii=False))
        else:
            for k, v, thr in fails:
                print(f"✗ {LABEL_VI[k]}: {v} (cần {'≥' if DIRECTION[k] > 0 else '≤'} {thr}) – {ADVICE_VI[k]}")
            for k, v, thr in passes:
                print(f"✓ {LABEL_VI[k]}: {v}")
            print(f"bảng khung hình: {sp}\nbáo cáo: {rp}")
            print("→ DUYỆT BẰNG MẮT theo docs/quality/REVIEW.md trước khi giao (QA-02)")
        sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
