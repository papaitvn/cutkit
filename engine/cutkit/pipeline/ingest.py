"""ingest – nhận một thư mục cảnh quay, ghi work/<slug>/ingest/clips.json cho agent xem và điền "desc".

Làm gì:
  • liệt kê file video (mov/mp4/m4v/…), đọc ffprobe: kích thước hiển thị (đã tính xoay), hướng, fps, thời lượng,
    có tiếng không + độ lớn trung bình (dB);
  • tìm mốc chuyển cảnh (ffmpeg scene filter);
  • 3 ảnh nhỏ mỗi clip + tờ ảnh tổng hợp (≤15 clip/tờ, mỗi ô ghi mã clip + giây) để agent nhìn;
  • --grid: ảnh lưới tọa độ (khung đã cắt đúng định dạng, rộng 1080 px) để chọn điểm cho callout/level/dim;
  • clip có tiếng nói thật (heuristic độ lớn) → ElevenLabs Speech-to-Text (scribe_v1, tiếng Việt) → mốc từng chữ.
Có bộ nhớ đệm: chạy lại chỉ làm phần còn thiếu, giữ nguyên "desc" agent đã điền.

Ví dụ:
  .venv/bin/python -I scripts/ingest.py ~/Videos/footage --work work/my-video --grid --no-stt
"""
import argparse
import json
import math
import os
import re
import sys
import urllib.request
import uuid

from cutkit.core import dvcommon as C  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402


def font(size):
    for p in [os.path.join(C.ROOT, "brands", "_demo", "fonts", "BeVietnamPro-ExtraBold.ttf")]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def clip_id(name, used):
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", os.path.splitext(name)[0]).strip("_") or "clip"
    cid, k = base, 2
    while cid in used:
        cid, k = f"{base}_{k}", k + 1
    used.add(cid)
    return cid


def probe(path):
    d = C.ffprobe(path)
    v = next((s for s in d["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in d["streams"] if s.get("codec_type") == "audio"), None)
    if not v:
        return None
    w, h = int(v.get("width", 0)), int(v.get("height", 0))
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(round(float(sd["rotation"])))
    if not rot and v.get("tags", {}).get("rotate"):
        rot = int(v["tags"]["rotate"])
    rot %= 360
    dw, dh = (h, w) if rot in (90, 270) else (w, h)
    num, den = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "30/1").split("/")
    fps = round(float(num) / float(den), 3) if float(den) else 30.0
    dur = float(d["format"].get("duration") or v.get("duration") or 0)
    return {"w": w, "h": h, "rotation": rot, "displayW": dw, "displayH": dh,
            "orientation": "portrait" if dh > dw else "landscape" if dw > dh else "square",
            "fps": fps, "duration": round(dur, 3), "hasAudio": bool(a), "codec": v.get("codec_name")}


def loudness(path):
    r = C.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"], check=False)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r.stderr or "")
    mx = re.search(r"max_volume:\s*(-?[\d.]+) dB", r.stderr or "")
    return (float(m.group(1)) if m else None, float(mx.group(1)) if mx else None)


def scene_cuts(path, thr):
    r = C.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an", "-vf",
               f"scale=160:-2,select='gt(scene,{thr})',showinfo", "-f", "null", "-"], check=False)
    return [round(float(x), 3) for x in re.findall(r"pts_time:([\d.]+)", r.stderr or "")]


def grab(path, t, out, width=None, crop=None):
    vf = []
    if crop:
        W, H = crop
        vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}")
    elif width:
        vf.append(f"scale={width}:-2")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1"]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    C.run(cmd + ["-q:v", "3", out])


def contact_sheets(clips, ing, per=15, cols=3):
    tw = 170
    fnt, fsm = font(26), font(20)
    sheets = []
    for k in range(0, len(clips), per):
        group = clips[k:k + per]
        ims = []
        for c in group:
            th = [Image.open(os.path.join(ing, p)).convert("RGB") for p in c["thumbs"] if os.path.exists(os.path.join(ing, p))]
            th = [im.resize((tw, max(1, round(im.height * tw / im.width)))) for im in th]
            ims.append(th)
        thh = max([im.height for th in ims for im in th] + [100])
        tile_w, tile_h = tw * 3 + 2 * 6 + 20, thh + 64
        rows = math.ceil(len(group) / cols)
        sheet = Image.new("RGB", (cols * tile_w + 20, rows * tile_h + 20), (24, 24, 28))
        dr = ImageDraw.Draw(sheet)
        for i, (c, th) in enumerate(zip(group, ims)):
            x0, y0 = 20 + (i % cols) * tile_w, 20 + (i // cols) * tile_h
            dr.text((x0, y0), c["id"], fill=(255, 190, 60), font=fnt)
            dr.text((x0 + 6 + dr.textlength(c["id"], font=fnt) + 10, y0 + 5), f"{c['duration']:.1f}s", fill=(230, 230, 230), font=fsm)
            for j, im in enumerate(th):
                xx = x0 + j * (tw + 6)
                sheet.paste(im, (xx, y0 + 38))
                ts = c["thumbTimes"][j]
                dr.rectangle([xx, y0 + 38, xx + 62, y0 + 62], fill=(0, 0, 0))
                dr.text((xx + 4, y0 + 40), f"{ts:.1f}s", fill=(255, 255, 255), font=fsm)
        name = f"sheet_{k // per + 1:02d}.jpg"
        sheet.save(os.path.join(ing, name), quality=85)
        sheets.append(name)
    return sheets


def grid_image(src_jpg, out, step=60):
    im = Image.open(src_jpg).convert("RGB")
    W, H = im.size
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    fs = font(22)
    for x in range(0, W + 1, step):
        major = x % (step * 4) == 0
        dr.line([(x, 0), (x, H)], fill=(255, 255, 255, 150 if major else 60), width=2 if major else 1)
        if x % (step * 2) == 0:
            dr.text((x + 3, 4), str(x), fill=(255, 230, 0, 255), font=fs)
    for y in range(0, H + 1, step):
        major = y % (step * 4) == 0
        dr.line([(0, y), (W, y)], fill=(255, 255, 255, 150 if major else 60), width=2 if major else 1)
        if y % (step * 2) == 0:
            dr.text((4, y + 2), str(y), fill=(0, 255, 255, 255), font=fs)
    if H > W:   # vùng an toàn dọc
        for y in (168, 1330):
            dr.line([(0, y), (W, y)], fill=(255, 60, 60, 220), width=3)
    Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB").save(out, quality=88)


def stt(path, out_json, key, lang):
    """ElevenLabs Speech-to-Text. Gửi tiếng đã tách (mp3 mono) để nhẹ."""
    tmp = out_json + ".mp3"
    C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "22050", "-b:a", "64k", tmp])
    with open(tmp, "rb") as f:
        audio = f.read()
    os.remove(tmp)
    bnd = "----dv" + uuid.uuid4().hex
    parts = []
    fields = [("model_id", "scribe_v1"), ("timestamps_granularity", "word"), ("tag_audio_events", "false")]
    if lang and lang != "auto":          # "auto"/None → ElevenLabs tự nhận ngôn ngữ (learn_ref.py)
        fields.insert(1, ("language_code", lang))
    for k, v in fields:
        parts.append(f"--{bnd}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{bnd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.mp3\"\r\nContent-Type: audio/mpeg\r\n\r\n".encode())
    body = b"".join(parts) + audio + f"\r\n--{bnd}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, method="POST",
                                 headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={bnd}"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            d = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        C.die(f"ElevenLabs STT lỗi {e.code}: {e.read().decode('utf-8', 'replace')[:400]}")
    words = [{"w": C.nfc(x["text"]), "s": round(x["start"], 3), "e": round(x["end"], 3)}
             for x in d.get("words", []) if x.get("type") == "word"]
    C.save_json(out_json, {"text": C.nfc(d.get("text", "")), "language": d.get("language_code"), "words": words})


# ---- ảnh tĩnh (ảnh sự kiện, ảnh công trình) → clip tĩnh đúng khung, để mọi bước sau dùng như cảnh quay ----------------
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".heic"}


def band_bottom(img, max_frac=0.16):
    """Chiều cao (px) dải chân trang đặc màu in sẵn ở đáy ảnh (logo/liên hệ của khách) – 0 nếu không thấy.
    Lấy màu trung vị của hàng gần đáy làm màu dải, đi ngược lên khi trung vị từng hàng còn gần màu đó."""
    im = img.convert("RGB")
    W, H = im.size
    step = max(1, W // 160)

    def med(y):
        px = [im.getpixel((x, y)) for x in range(0, W, step)]
        return tuple(sorted(c[i] for c in px)[len(px) // 2] for i in range(3))

    def near(c, r):      # cùng sắc độ (tỉ lệ R:G:B) – dải in sẵn thường có chuyển sáng tối bên trong
        sc, sr = sum(c) or 1, sum(r) or 1
        return sum(abs(c[i] / sc - r[i] / sr) for i in range(3)) < 0.2 and sc > 60

    ref = med(int(H - max(3, H * 0.012)))
    if max(ref) - min(ref) < 25:            # dải xám/trắng/đen: không phải dải màu nhận diện → không tự cắt
        return 0
    y, miss, top = H - 1, 0, H
    while y > H * (1 - max_frac):
        c = med(y)
        if near(c, ref):
            top, miss = y, 0
        else:
            miss += 1
            if miss > max(4, H // 200):
                break
        y -= 1
    h = H - top
    return int(h + H * 0.004) if h > H * 0.03 else 0


def parse_fit_map(s):
    """'17=cover@0.45,0.5;12=blur;12=cover@0.5,0.55' → {"17": [("cover", (0.45, 0.5))], "12": [("blur", None), ...]}"""
    out = {}
    for item in filter(None, (x.strip() for x in (s or "").split(";"))):
        name, _, spec = item.partition("=")
        mode, _, foc = spec.strip().partition("@")
        f = tuple(float(v) for v in foc.split(",")) if foc else None
        out.setdefault(name.strip(), []).append((mode.strip() or "auto", f))
    return out


def still_clip(src, out, W, H, mode, focus, dur, crop_bottom, fps=30):
    """Ảnh → mp4 tĩnh W×H. mode: cover (lấp khung, cắt theo focus [x,y] 0–1), blur (cả ảnh, nền là chính ảnh đó
    phóng to + nhòe + tối – không cắt người ở mép), auto (blur khi tỉ lệ ảnh lệch khung > 20 %, ngược lại cover)."""
    img = Image.open(src)
    iw, ih = img.size
    cb = band_bottom(img) if crop_bottom == "auto" else int(ih * float(crop_bottom or 0))
    ih2 = ih - cb
    if mode == "auto":
        mode = "blur" if abs((iw / ih2) / (W / H) - 1) > 0.2 else "cover"
    fx, fy = (focus or (0.5, 0.5))[:2] if focus and len(focus) >= 2 else ((focus or (0.5,))[0], 0.5)
    pre = f"crop={iw}:{ih2}:0:0"
    if mode == "cover":
        fc = (f"[0:v]{pre},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H}:'(iw-{W})*{fx}':'(ih-{H})*{fy}',setsar=1,format=yuv420p[v]")
    else:   # blur
        fc = (f"[0:v]{pre},split[a][b];"
              f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=42,"
              f"eq=brightness=-0.27:saturation=0.75[bg];"
              f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p[v]")
    C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-framerate", str(fps), "-t", f"{dur}",
           "-i", src, "-filter_complex", fc, "-map", "[v]", "-r", str(fps), "-c:v", "libx264", "-preset", "medium",
           "-crf", "15", "-g", str(fps), "-threads", "2", "-pix_fmt", "yuv420p", out])
    return {"mode": mode, "cropBottom": cb, "focus": [fx, fy]}


def main():
    ap = argparse.ArgumentParser(description="Nhận thư mục cảnh quay → work/<slug>/ingest/clips.json (+ ảnh nhỏ, tờ tổng hợp, lưới, phiên âm).")
    ap.add_argument("folder", help="thư mục chứa cảnh quay gốc (không sao chép, chỉ tham chiếu)")
    ap.add_argument("--work", required=True, help="thư mục làm việc, vd work/<slug>")
    ap.add_argument("--grid", action="store_true", help="tạo ảnh lưới tọa độ cho mọi clip (giữa clip)")
    ap.add_argument("--grid-at", default="", help='ảnh lưới ở mốc cụ thể: "IMG_1743@2.5,IMG_1750@1"')
    ap.add_argument("--format", default="1080x1920", help="khung đích để cắt ảnh lưới (mặc định 1080x1920; ngang: 1920x1080)")
    ap.add_argument("--scene", type=float, default=0.3, help="ngưỡng scene filter (0.3)")
    ap.add_argument("--speech-db", type=float, default=-38.0, help="mean_volume trên ngưỡng này coi là có tiếng nói (mặc định -38 dB)")
    ap.add_argument("--no-stt", action="store_true", help="bỏ qua phiên âm ElevenLabs")
    ap.add_argument("--lang", default="vie", help="language_code cho STT (vie)")
    ap.add_argument("--recursive", action="store_true", help="tìm cả thư mục con")
    ap.add_argument("--stills", action="store_true",
                    help="nhận cả ảnh tĩnh (png/jpg/webp…): mỗi ảnh thành clip tĩnh đúng khung --format ở ingest/stills/")
    ap.add_argument("--still-dur", type=float, default=12.0, help="độ dài clip tĩnh (giây, mặc định 12)")
    ap.add_argument("--still-fit", default="auto", choices=("auto", "blur", "cover"),
                    help="cách đặt ảnh vào khung: blur = cả ảnh trên nền nhòe của chính ảnh (không cắt người), "
                         "cover = lấp khung; auto = blur khi tỉ lệ lệch khung > 20%%")
    ap.add_argument("--still-fit-map", default="",
                    help='ghi đè từng ảnh, nhiều bản cho một ảnh: "17=cover@0.45,0.5;12=blur;12=cover@0.3" '
                         "(@x,y = tâm cắt 0–1); bản thứ 2 trở đi có mã <ảnh>_2, _3…")
    ap.add_argument("--still-crop-bottom", default="0",
                    help='cắt đáy ảnh: tỉ lệ (0.09) hoặc "auto" = tự tìm dải chân trang đặc màu in sẵn (logo/liên hệ)')
    a = ap.parse_args()

    folder = os.path.abspath(a.folder)
    if not os.path.isdir(folder):
        C.die(f"không thấy thư mục {folder}")
    work = C.work_dir(a.work)
    ing = os.path.join(work, "ingest")
    for sub in ("thumbs", "stt", "grid"):
        os.makedirs(os.path.join(ing, sub), exist_ok=True)
    out_path = os.path.join(ing, "clips.json")
    old = {c["path"]: c for c in C.load_json(out_path, {"clips": []}).get("clips", [])}

    files = []
    for dp, dns, fns in os.walk(folder):
        dns.sort()
        for fn in sorted(fns):
            ext = os.path.splitext(fn)[1].lower()
            if (ext in C.VIDEO_EXT or (a.stills and ext in IMAGE_EXT)) and not fn.startswith("."):
                files.append(os.path.join(dp, fn))
        if not a.recursive:
            break
    if a.stills:
        W0, H0 = (int(x) for x in a.format.lower().split("x"))
        fmap, sd = parse_fit_map(a.still_fit_map), os.path.join(ing, "stills")
        os.makedirs(sd, exist_ok=True)
        conv = []
        for p in files:
            if os.path.splitext(p)[1].lower() not in IMAGE_EXT:
                conv.append(p)
                continue
            base = os.path.splitext(os.path.basename(p))[0]
            for k, (mode, foc) in enumerate(fmap.get(base) or [(a.still_fit, None)]):
                cid = base if k == 0 else f"{base}_{k + 1}"
                out = os.path.join(sd, f"{cid}.mp4")
                meta_p = out + ".json"
                key = {"src": p, "sig": f"{os.path.getsize(p)}:{int(os.path.getmtime(p))}", "mode": mode, "focus": foc,
                       "dur": a.still_dur, "crop": a.still_crop_bottom, "fmt": a.format}
                old_meta = C.load_json(meta_p, {})
                if not os.path.exists(out) or old_meta.get("key") != json.loads(json.dumps(key)):
                    info = still_clip(p, out, W0, H0, mode, foc, a.still_dur, a.still_crop_bottom)
                    C.save_json(meta_p, {"key": key, **info})
                    C.info(f"  ảnh {os.path.basename(p)} → stills/{cid}.mp4 ({info['mode']}, cắt đáy {info['cropBottom']} px)")
                conv.append(out)
        files = conv
    if not files:
        C.die(f"không có file video trong {folder}")
    C.info(f"{len(files)} clip trong {folder}")

    used, clips, key = set(), [], None
    for i, p in enumerate(files):
        st = os.stat(p)
        sig = f"{st.st_size}:{int(st.st_mtime)}"
        prev = old.get(p)
        if prev and prev.get("sig") == sig:
            c = prev
            used.add(c["id"])
        else:
            m = probe(p)
            if not m:
                C.info(f"  bỏ qua (không có hình): {p}")
                continue
            rel = os.path.basename(p) if os.path.dirname(p) == os.path.join(ing, "stills") else os.path.relpath(p, folder)
            c = {"id": clip_id(rel.replace(os.sep, "_"), used), "path": p, "sig": sig, **m}
            if rel == os.path.basename(p) and os.path.exists(p + ".json"):
                c["still"] = C.load_json(p + ".json")
            c["meanDb"], c["maxDb"] = loudness(p) if m["hasAudio"] else (None, None)
            c["sceneCuts"] = scene_cuts(p, a.scene)
            c["desc"] = prev.get("desc", "") if prev else ""
            C.info(f"  [{i + 1}/{len(files)}] {c['id']}: {c['displayW']}x{c['displayH']} {c['fps']}fps {c['duration']}s"
                   f" tiếng={c['meanDb']} cắt={len(c['sceneCuts'])}")
        c.setdefault("desc", "")
        c["speech"] = bool(c.get("hasAudio") and c.get("meanDb") is not None and c["meanDb"] > a.speech_db)
        # ảnh nhỏ
        d = c["duration"]
        c["thumbTimes"] = [round(d * f, 2) for f in (0.15, 0.5, 0.85)]
        c["thumbs"] = []
        for j, t in enumerate(c["thumbTimes"]):
            rel = f"thumbs/{c['id']}_{j + 1}.jpg"
            if not os.path.exists(os.path.join(ing, rel)):
                grab(p, t, os.path.join(ing, rel), width=360)
            c["thumbs"].append(rel)
        # phiên âm
        if c["speech"] and not a.no_stt:
            sj = os.path.join(ing, "stt", f"{c['id']}.json")
            if not os.path.exists(sj):
                key = key or C.read_env_key()
                C.info(f"  phiên âm {c['id']} (ElevenLabs scribe_v1)…")
                stt(p, sj, key, a.lang)
            c["transcript"] = f"stt/{c['id']}.json"
            c["transcriptText"] = C.load_json(sj).get("text", "")
        clips.append(c)

    # lưới tọa độ
    W, H = (int(x) for x in a.format.lower().split("x"))
    want = {}
    if a.grid:
        want.update({c["id"]: [round(c["duration"] / 2, 2)] for c in clips})
    for item in filter(None, a.grid_at.split(",")):
        cid, _, t = item.partition("@")
        want.setdefault(cid.strip(), []).append(float(t or 0))
    byid = {c["id"]: c for c in clips}
    for cid, ts in want.items():
        if cid not in byid:
            C.info(f"  --grid-at: không có clip {cid}")
            continue
        for t in ts:
            rel = f"grid/{cid}@{t:g}.jpg"
            if not os.path.exists(os.path.join(ing, rel)):
                raw = os.path.join(ing, rel + ".raw.jpg")
                grab(byid[cid]["path"], t, raw, crop=(W, H))
                grid_image(raw, os.path.join(ing, rel))
                os.remove(raw)
            byid[cid].setdefault("grids", [])
            if rel not in byid[cid]["grids"]:
                byid[cid]["grids"].append(rel)

    sheets = contact_sheets(clips, ing)
    data = {"version": 1, "source": folder, "format": a.format, "clips": clips, "sheets": sheets,
            "note": "Điền 'desc' cho từng clip (mô tả ngắn nội dung) sau khi xem các tờ sheet_*.jpg."}
    C.save_json(out_path, data)
    n_sp = sum(1 for c in clips if c["speech"])
    C.info(f"xong: {out_path}\n  {len(clips)} clip, {n_sp} clip có tiếng nói, tờ tổng hợp: {', '.join(sheets)}")


if __name__ == "__main__":
    main()
