"""still_fx – ảnh tĩnh → cảnh quay có sự sống (VIS-11, «ảnh tĩnh không được trông như ảnh dán»).

Một ảnh (thường là ảnh ngang 3:2) thành một file mp4 phủ KÍN khung (không dải nhòe trên/dưới), với:
  • máy quay thật: tâm khung + độ phóng đi từ `from` tới `to` (lia ngang qua nhóm người, đẩy vào, kéo ra) – biên độ
    lớn (6–12 % khung), dốc êm (ease in-out, hoặc "out");
  • 2.5D (`cut` = ảnh tách nền RGBA cùng kích thước, vd `hyperframes remove-background a.png -o a_cut.png`): người/vật
    ở tiền cảnh trôi nhanh hơn và lớn dần hơn hậu cảnh (`par`), hậu cảnh được vá chỗ người đứng (lấp bằng màu xung quanh)
    và hơi mờ sâu trường ảnh (`bgBlur`) → ảnh có chiều sâu;
  • ánh sáng: vệt sáng quét chéo (`sweep`), chớp sáng (`flash`), tia lửa/kim tuyến (`sparks` – vd pháo điện lạnh ở lễ
    khánh thành, phát từ các điểm `emit` trong ảnh), quầng sáng nhẹ (`glow`);
  • bố cục phủ khung cho ảnh ngang trong khung dọc: `layout` "cover" (mặc định), "stack" (2–3 ảnh xếp dải, khe mảnh màu
    thương hiệu – mỗi dải có máy quay riêng), "panel" (ảnh ở phần trên, khối màu thương hiệu phía dưới để đặt chữ lớn).
Dải chân trang in sẵn trong ảnh (logo/hotline) cắt bằng `cropBottom` ("auto" = dò như ingest --still-crop-bottom auto).
Không ngẫu nhiên thật: hạt dùng seed cố định → dựng lại ra y hệt.

Đặc tả (JSON – một cảnh hoặc danh sách cảnh, đường dẫn tương đối với --work):
{
  "out": "shots/a.mp4", "dur": 5.0, "w": 1080, "h": 1920, "fps": 30,
  "src": "src/13.png", "cut": "cut/13.png", "cropBottom": "auto",
  "from": {"cx": 0.30, "cy": 0.55, "z": 1.00}, "to": {"cx": 0.62, "cy": 0.52, "z": 1.10},   // cx, cy: điểm ảnh (tỉ lệ) ở tâm khung
  "ease": "inout" | "out" | "linear", "par": 0.35, "bgBlur": 3,
  "sweep": {"at": 0.8, "dur": 1.4, "angle": 24, "amount": 0.22},
  "flash": [{"at": 1.2, "amount": 0.9, "dur": 0.35}],
  "sparks": {"emit": [[0.1, 0.62], [0.9, 0.62]], "rate": 70, "spread": 0.35, "speed": 0.55, "life": 0.9, "color": "#ffe7a3"},
  "glow": 0.25, "blur": 0,                                              // blur: làm mờ cả ảnh (nền trừu tượng sau chữ)
  "layout": "stack", "gutter": 10, "gutterColor": "#c8a45a",
  "panes": [ {"src": …, "cut": …, "from": …, "to": …, "par": …}, … ],   // layout stack: 2–3 dải ngang (dọc) / cột (ngang)
  "panel": {"top": 0.62, "color": "#0e3b26", "line": "#c8a45a"}         // layout panel: ảnh chiếm [0, top·H], khối màu bên dưới
}
Chạy:  .venv/bin/python -I scripts/still_fx.py --work work/<slug> spec.json   (spec có thể là danh sách)
"""
import argparse
import json
import math
import os
import subprocess
import sys

from cutkit.core import dvcommon as C  # noqa: E402

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:  # pragma: no cover
    C.die("still_fx cần Pillow + numpy (.venv)")


def ease(kind, x):
    x = min(1.0, max(0.0, x))
    if kind == "linear":
        return x
    if kind == "out":
        return 1 - (1 - x) ** 3
    return x * x * (3 - 2 * x) if kind == "smooth" else (4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load_layers(work, src, cut, crop_bottom):
    """→ (ảnh nền RGB đã vá, ảnh tiền cảnh RGBA hoặc None), đã cắt dải chân trang."""
    img = Image.open(C.resolve(work, src)).convert("RGB")
    cb = 0
    if crop_bottom == "auto":
        try:
            from cutkit.pipeline import ingest
            cb = int(ingest.band_bottom(img))
        except Exception:  # noqa: BLE001
            cb = 0
    elif crop_bottom:
        cb = int(img.height * float(crop_bottom)) if float(crop_bottom) < 1 else int(crop_bottom)
    if cb:
        img = img.crop((0, 0, img.width, img.height - cb))
    fg = None
    if cut:
        fg = Image.open(C.resolve(work, cut)).convert("RGBA")
        if fg.size != (img.width, img.height + cb):
            fg = fg.resize((img.width, img.height + cb), Image.LANCZOS)
        fg = fg.crop((0, 0, img.width, img.height))
        img = clean_plate(img, fg.getchannel("A"))
    return img, fg


def clean_plate(img, alpha, grow=0.012):
    """Vá chỗ tiền cảnh trên hậu cảnh: lấp bằng màu xung quanh (chuẩn hóa tích chập) – khi tiền cảnh trôi lệch,
    phía sau không lộ «bóng ma» người thứ hai."""
    sw, sh = img.size
    k = 4
    small = img.resize((max(1, sw // k), max(1, sh // k)), Image.BILINEAR)
    m = alpha.resize(small.size, Image.BILINEAR).point(lambda v: 255 if v > 24 else 0)
    r = max(3, int(grow * sw / k)) | 1
    m = m.filter(ImageFilter.MaxFilter(r))
    a = np.asarray(small, dtype=np.float32)
    keep = 1.0 - np.asarray(m, dtype=np.float32)[..., None] / 255.0
    out = a.copy()
    for rad in (6, 14, 30, 60):
        num = np.asarray(Image.fromarray(np.uint8(np.clip(a * keep, 0, 255))).filter(ImageFilter.GaussianBlur(rad)), dtype=np.float32)
        den = np.asarray(Image.fromarray(np.uint8(np.clip(keep[..., 0] * 255, 0, 255))).filter(ImageFilter.GaussianBlur(rad)), dtype=np.float32)[..., None] / 255.0
        fill = num / np.maximum(den, 1e-3)
        ok = den > 0.02
        hole = (keep < 0.5) & ok
        out = np.where(hole, fill, out)
        keep = np.maximum(keep, ok.astype(np.float32) * (keep < 0.5))
    fill_big = Image.fromarray(np.uint8(np.clip(out, 0, 255))).resize((sw, sh), Image.BILINEAR)
    mask_big = m.resize((sw, sh), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    return Image.composite(fill_big, img, mask_big)


class Cam:
    """Máy quay trên một ảnh nguồn sw×sh vào ô pw×ph: cover-fit × z, tâm (cx, cy) theo tỉ lệ ảnh, luôn kẹp trong ảnh."""

    def __init__(self, sw, sh, pw, ph):
        self.sw, self.sh, self.pw, self.ph = sw, sh, pw, ph
        self.s0 = max(pw / sw, ph / sh)

    def at(self, cx, cy, z):
        S = self.s0 * max(1.0, z)
        hw, hh = self.pw / 2 / S, self.ph / 2 / S
        x = min(max(cx * self.sw, hw), self.sw - hw)
        y = min(max(cy * self.sh, hh), self.sh - hh)
        return x, y, S

    def affine(self, x, y, S):
        return (1 / S, 0, x - self.pw / 2 / S, 0, 1 / S, y - self.ph / 2 / S)

    def to_frame(self, px, py, x, y, S):
        return (px - x) * S + self.pw / 2, (py - y) * S + self.ph / 2


def lerp(a, b, e):
    return a + (b - a) * e


class Pane:
    def __init__(self, work, spec, pw, ph, total, base):
        self.spec = spec
        self.bg, self.fg = load_layers(work, spec["src"], spec.get("cut"), spec.get("cropBottom", base.get("cropBottom", 0)))
        if self.fg is not None and float(spec.get("bgBlur", base.get("bgBlur", 2.5))) > 0:
            self.bg = self.bg.filter(ImageFilter.GaussianBlur(float(spec.get("bgBlur", base.get("bgBlur", 2.5)))))
        if float(spec.get("blur", 0)) > 0:      # nền trừu tượng (vd sau tiêu đề toàn khung)
            self.bg = self.bg.filter(ImageFilter.GaussianBlur(float(spec["blur"])))
        self.cam = Cam(self.bg.width, self.bg.height, pw, ph)
        self.pw, self.ph, self.total = pw, ph, total
        f, t = spec.get("from") or {}, spec.get("to") or {}
        self.f = (float(f.get("cx", 0.5)), float(f.get("cy", 0.5)), float(f.get("z", 1.0)))
        self.t = (float(t.get("cx", self.f[0])), float(t.get("cy", self.f[1])), float(t.get("z", self.f[2] * 1.08)))
        self.ease = spec.get("ease", base.get("ease", "inout"))
        self.par = float(spec.get("par", base.get("par", 0.35 if self.fg is not None else 0.0)))
        self.move = float(spec.get("moveDur", base.get("moveDur", total)))

    def render(self, tsec):
        e = ease(self.ease, tsec / max(0.001, self.move))
        cx, cy, z = (lerp(a, b, e) for a, b in zip(self.f, self.t))
        x, y, S = self.cam.at(cx, cy, z)
        frame = self.bg.transform((self.pw, self.ph), Image.AFFINE, self.cam.affine(x, y, S), resample=Image.BICUBIC)
        if self.fg is not None:
            x0, y0, S0 = self.cam.at(*self.f)
            fx, fy = x + (x - x0) * self.par, y + (y - y0) * self.par
            fS = S * (1 + self.par * 0.25 * e)
            lay = self.fg.transform((self.pw, self.ph), Image.AFFINE, self.cam.affine(fx, fy, fS), resample=Image.BICUBIC)
            frame = frame.convert("RGBA")
            frame.alpha_composite(lay)
            frame = frame.convert("RGB")
        return frame, (x, y, S)


def sparks_layer(sp, tsec, pane, cam_state, size, seed=7):
    """Tia lửa phát từ các điểm emit (tỉ lệ ảnh nguồn) – bay lên, tỏa, rơi theo trọng lực, tắt dần; hạt xác định theo seed."""
    W, H = size
    lay = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = hex_rgb(sp.get("color", "#ffe7a3"))
    rate, life = float(sp.get("rate", 60)), float(sp.get("life", 0.9))
    spread, speed = float(sp.get("spread", 0.35)), float(sp.get("speed", 0.55)) * H
    g = speed * 1.6
    t0, t1 = float(sp.get("from", 0.0)), float(sp.get("until", 1e9))
    x, y, S = cam_state
    rng = np.random.default_rng(seed)
    n_tot = int(rate * max(0.0, min(tsec, t1) - t0)) + 1
    params = rng.random((max(1, int(rate * (min(pane.total, t1) - t0)) + 2), 4))
    for k, (px, py) in enumerate(sp.get("emit", [[0.5, 0.6]])):
        ex, ey = pane.cam.to_frame(px * pane.bg.width, py * pane.bg.height, x, y, S)
        for i in range(min(n_tot, len(params))):
            born = t0 + i / rate
            age = tsec - born
            if age < 0 or age > life:
                continue
            r = params[(i + k * 13) % len(params)]
            ang = -math.pi / 2 + (r[0] - 0.5) * 2 * spread * math.pi / 2
            v = speed * (0.6 + 0.6 * r[1])
            vx, vy = math.cos(ang) * v, math.sin(ang) * v
            px1, py1 = ex + vx * age, ey + vy * age + 0.5 * g * age * age
            px0, py0 = ex + vx * max(0, age - 0.05), ey + vy * max(0, age - 0.05) + 0.5 * g * max(0, age - 0.05) ** 2
            fade = (1 - age / life) ** 1.4 * (0.6 + 0.4 * r[2])
            c = tuple(int(255 * min(1, fade * (ch / 255) + fade * 0.15)) for ch in col)
            d.line([(px0, py0), (px1, py1)], fill=c, width=2 + int(r[3] * 2))
    soft = lay.filter(ImageFilter.GaussianBlur(5))
    return np.asarray(lay, dtype=np.float32) + 1.6 * np.asarray(soft, dtype=np.float32)


def sweep_add(sw, tsec, W, H):
    at, dur = float(sw.get("at", 0.6)), float(sw.get("dur", 1.4))
    p = (tsec - at) / dur
    if p < -0.05 or p > 1.05:
        return None
    ang = math.radians(float(sw.get("angle", 24)))
    yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    proj = xx * math.cos(ang) + yy * math.sin(ang)
    lo, hi = -0.35 * W, W * math.cos(ang) + H * math.sin(ang) + 0.35 * W
    c = lo + (hi - lo) * ease("inout", p)
    width = float(sw.get("width", 0.16)) * W
    band = np.exp(-((proj - c) / width) ** 2) * float(sw.get("amount", 0.22)) * 255
    small = Image.fromarray(np.uint8(np.clip(band, 0, 255)))
    big = np.asarray(small.resize((W, H), Image.BILINEAR), dtype=np.float32)
    tint = np.array(hex_rgb(sw.get("color", "#fff4dc")), dtype=np.float32) / 255.0
    return big[..., None] * tint


def flash_amount(fl, tsec):
    a = 0.0
    for f in fl or []:
        dt = tsec - float(f["at"])
        d = float(f.get("dur", 0.35))
        if -0.04 <= dt <= d:
            a = max(a, float(f.get("amount", 0.9)) * (1 - max(0.0, dt) / d) ** 2 if dt >= 0 else float(f.get("amount", 0.9)) * 0.5)
    return a


def layout_boxes(spec, W, H):
    lay = spec.get("layout", "cover")
    if lay == "stack":
        n = len(spec["panes"])
        G = int(spec.get("gutter", 10))
        if W > H:
            w = (W - G * (n - 1)) / n
            return [(round(i * (w + G)), 0, round(w), H) for i in range(n)]
        h = (H - G * (n - 1)) / n
        return [(0, round(i * (h + G)), W, round(h)) for i in range(n)]
    if lay == "panel":
        top = float((spec.get("panel") or {}).get("top", 0.62))
        return [(0, 0, W, round(H * top))]
    return [(0, 0, W, H)]


def render(work, spec, out_path=None, frames=None):
    W, H, fps = int(spec.get("w", 1080)), int(spec.get("h", 1920)), int(spec.get("fps", 30))
    total = float(spec["dur"])
    boxes = layout_boxes(spec, W, H)
    pane_specs = spec["panes"] if spec.get("layout") == "stack" else [spec]
    panes = [Pane(work, ps, bw, bh, total, spec) for ps, (_, _, bw, bh) in zip(pane_specs, boxes)]
    base = Image.new("RGB", (W, H), hex_rgb(spec.get("gutterColor", (spec.get("panel") or {}).get("color", "#000000"))))
    if spec.get("layout") == "panel":
        pc = hex_rgb((spec.get("panel") or {}).get("color", "#0e3b26"))
        top = boxes[0][3]
        grad = np.linspace(1.0, 0.72, H - top, dtype=np.float32)[:, None, None]
        arr = np.asarray(base, dtype=np.float32).copy()
        arr[top:] = np.array(pc, dtype=np.float32) * grad
        base = Image.fromarray(np.uint8(arr))
        if (spec.get("panel") or {}).get("line"):
            ImageDraw.Draw(base).rectangle([0, top, W, top + 5], fill=hex_rgb(spec["panel"]["line"]))
    n = int(round(total * fps))
    idx = range(n) if frames is None else frames
    out_path = out_path or C.resolve(work, spec["out"])
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    proc = None
    if frames is None:
        proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                                 "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-g", str(fps),
                                 "-threads", "2", "-movflags", "+faststart", out_path], stdin=subprocess.PIPE)
    shots = []
    for i in idx:
        tsec = i / fps
        fr = base.copy()
        states = []
        for p, (bx, by, bw, bh) in zip(panes, boxes):
            img, st = p.render(tsec)
            fr.paste(img, (bx, by))
            states.append(st)
        if spec.get("layout") == "panel" and (spec.get("panel") or {}).get("line"):
            ImageDraw.Draw(fr).rectangle([0, boxes[0][3], W, boxes[0][3] + 5], fill=hex_rgb(spec["panel"]["line"]))
        arr = np.asarray(fr, dtype=np.float32)
        if spec.get("glow"):
            hl = np.clip(arr - 170, 0, None) * 2.4
            arr = arr + float(spec["glow"]) * np.asarray(Image.fromarray(np.uint8(np.clip(hl, 0, 255))).filter(ImageFilter.GaussianBlur(18)), dtype=np.float32)
        if spec.get("sparks"):
            bx, by, bw, bh = boxes[0]
            sp = sparks_layer(spec["sparks"], tsec, panes[0], states[0], (bw, bh))
            arr[by:by + bh, bx:bx + bw] += sp
        if spec.get("sweep"):
            s = sweep_add(spec["sweep"], tsec, W, H)
            if s is not None:
                arr = arr + s
        fa = flash_amount(spec.get("flash"), tsec)
        if fa > 0:
            arr = arr + (255 - arr) * fa
        out = np.uint8(np.clip(arr, 0, 255))
        if proc:
            proc.stdin.write(out.tobytes())
        else:
            shots.append(Image.fromarray(out))
    if proc:
        proc.stdin.close()
        if proc.wait() != 0:
            C.die(f"ffmpeg lỗi khi ghi {out_path}")
        return out_path
    return shots


def main():
    ap = argparse.ArgumentParser(description="Ảnh tĩnh → cảnh mp4 phủ khung có máy quay, 2.5D, ánh sáng, tia lửa")
    ap.add_argument("spec", help="file JSON (một cảnh hoặc danh sách cảnh)")
    ap.add_argument("--work", required=True)
    ap.add_argument("--only", default="", help="chỉ dựng các out chứa chuỗi này (phẩy)")
    ap.add_argument("--still", default="", help="chỉ xuất ảnh kiểm tra tại các mốc giây (vd 0,2.5) → <out>_tN.jpg")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    work = C.work_dir(a.work)
    specs = C.load_json(a.spec)
    specs = specs if isinstance(specs, list) else [specs]
    only = [x for x in a.only.split(",") if x]
    for sp in specs:
        if only and not any(o in sp["out"] for o in only):
            continue
        out = C.resolve(work, sp["out"])
        if a.still:
            fps = int(sp.get("fps", 30))
            ts = [float(x) for x in a.still.split(",")]
            for t, im in zip(ts, render(work, sp, frames=[int(t * fps) for t in ts])):
                p = os.path.splitext(out)[0] + f"_t{t:g}.jpg"
                im.save(p, quality=88)
                C.info(f"  {p}")
            continue
        key = json.dumps(sp, sort_keys=True)
        stamp = out + ".spec.json"
        if not a.force and os.path.exists(out) and os.path.exists(stamp) and open(stamp, encoding="utf-8").read() == key:
            C.info(f"  {sp['out']}: không đổi – bỏ qua")
            continue
        render(work, sp)
        open(stamp, "w", encoding="utf-8").write(key)
        C.info(f"  {sp['out']}: {sp['dur']}s ({sp.get('layout', 'cover')})")


if __name__ == "__main__":
    main()
