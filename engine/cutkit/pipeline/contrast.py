"""contrast – đo tương phản chữ/nền theo WCAG 2.x (VIS-07, CAP-04), dùng chung cho mẫu dựng và qa.py.

Hai việc:
  1. Lúc DỰNG (templates/*/build.py): đo độ sáng các điểm ảnh của CẢNH QUAY nằm sau hộp chữ (lấy từ file cảnh đã cắt,
     tại các mốc chữ hiện) rồi chọn tông chữ (sáng/tối) + độ đậm lớp nền cục bộ (scrim) nhỏ nhất để chữ đạt ≥ 4,5:1
     ngay cả ở điểm ảnh xấu nhất (phân vị 98/2), và cho biết màu nhấn có được dùng cho chữ hay không.
  2. Lúc KIỂM (qa.py --contrast): đo trên KHUNG HÌNH THÀNH PHẨM. Trong mỗi hộp chữ đã ghi (contrast.json do build.py
     xuất), điểm ảnh chữ = điểm ảnh gần màu chữ đã biết; nền ngay sau chữ = vành 3–10 px quanh nét chữ (bỏ 0–2 px khử răng
     cưa). Tương phản = độ sáng màu chữ so với phân vị xấu nhất (95/5) của vành nền. Vùng trùng màu chữ nhưng dày hơn
     nét chữ là NỀN (tường trắng…) và nếu chạm chữ thì bị tính vào vành → chữ chìm vào nền sẽ không đạt.

Độ sáng tương đối & tỉ lệ tương phản: https://www.w3.org/TR/WCAG22/#dfn-relative-luminance (ngưỡng 4,5:1 cho chữ thường).
"""
import json
import subprocess

import numpy as np

AA = 4.5          # WCAG AA, chữ thường (VIS-07 áp dụng cho MỌI chữ, kể cả chữ lớn)
TARGET = 5.0      # biên an toàn khi CHỌN lớp nền lúc dựng (nén video, khử răng cưa, máy quay trôi)
SCRIM_MAX = 0.92


def hex_rgb(h):
    h = str(h).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lin(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lum_rgb(arr):
    """Mảng ...x3 (0–255) → độ sáng tương đối WCAG."""
    a = _lin(arr)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def lum_hex(h):
    return float(lum_rgb(np.array(hex_rgb(h), dtype=np.float64)))


def ratio(l1, l2):
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def frame_rgb(path, t, w, h, threads=2):
    """Một khung RGB (h, w, 3) của video tại giây t (đã đổi cỡ về w×h)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-threads", str(threads), "-ss", f"{max(0.0, t):.3f}", "-i", path,
                        "-frames:v", "1", "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    if len(r.stdout) < w * h * 3:
        return None
    return np.frombuffer(r.stdout[:w * h * 3], dtype=np.uint8).reshape(h, w, 3)


def crop(img, box):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return None
    return img[y0:y1, x0:x1]


def bg_stats(lums):
    """Danh sách mảng độ sáng nền → (phân vị 2, 50, 98)."""
    a = np.concatenate([x.ravel() for x in lums if x is not None and x.size]) if lums else np.array([])
    if not a.size:
        return None
    return float(np.percentile(a, 2)), float(np.percentile(a, 50)), float(np.percentile(a, 98))


def lum_to_srgb(L):
    """Độ sáng tương đối → giá trị sRGB 0–1 của một màu xám cùng độ sáng (để trộn lớp nền như trình duyệt: trong sRGB)."""
    L = max(0.0, min(1.0, float(L)))
    return 12.92 * L if L <= 0.0031308 else 1.055 * L ** (1 / 2.4) - 0.055


def srgb_to_lum(v):
    v = max(0.0, min(1.0, float(v)))
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def over(L_bg, L_layer, a):
    """Độ sáng sau khi phủ lớp màu (độ sáng L_layer, độ đậm a) – trộn trong không gian sRGB như CSS."""
    return srgb_to_lum(lum_to_srgb(L_bg) * (1 - a) + lum_to_srgb(L_layer) * a)


def need_alpha(L_bg, L_layer, ok):
    """Độ đậm nhỏ nhất a ∈ [0, 1] để ok(over(L_bg, L_layer, a)) đúng (chia đôi); None nếu không đạt."""
    if ok(L_bg):
        return 0.0
    if not ok(over(L_bg, L_layer, 1.0)):
        return None
    lo, hi = 0.0, 1.0
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if ok(over(L_bg, L_layer, m)) else (m, hi)
    return hi


def plan_tone(stats, light, dark, paper, shade, accent=None, target=TARGET, force_tone=None):
    """Chọn tông chữ + lớp nền nhỏ nhất cho chữ đạt `target` trên nền có độ sáng (p2, p50, p98).

    light/dark: màu chữ sáng (ink) / tối (textDark); shade: màu lớp nền tối (dark); paper: màu lớp nền sáng.
    Lớp nền được trộn trong sRGB (như trình duyệt). Trả {tone, scrim, ratio, acc_ok, bg:[lo,hi] sau lớp nền}."""
    lo, _, hi = stats
    Li, Ld, Lp, Ls = lum_hex(light), lum_hex(dark), lum_hex(paper), lum_hex(shade)
    a_l = need_alpha(hi, Ls, lambda L: ratio(Li, L) >= target and ratio(Li, over(lo, Ls, 0)) >= 0)   # nền sáng nhất sau lớp tối
    a_d = need_alpha(lo, Lp, lambda L: ratio(Ld, L) >= target)                                      # nền tối nhất sau lớp sáng
    a_l = 1.0 if a_l is None else a_l
    a_d = 1.0 if a_d is None else a_d
    if force_tone:
        tone, a = force_tone, (a_l if force_tone == "light" else a_d)
    else:
        tone, a = ("light", a_l) if a_l <= a_d + 0.08 else ("dark", a_d)    # hơi ưu tiên chữ sáng (quen mắt, khớp phụ đề)
    if a > 0:
        a = a + 0.04
    a = float(min(SCRIM_MAX, max(0.0, a)))
    lay = Ls if tone == "light" else Lp
    lo2, hi2 = over(lo, lay, a), over(hi, lay, a)
    Lt = Li if tone == "light" else Ld
    r = min(ratio(Lt, lo2), ratio(Lt, hi2))
    acc_ok = None
    if accent:
        La = lum_hex(accent)
        acc_ok = min(ratio(La, lo2), ratio(La, hi2)) >= AA
    return {"tone": tone, "scrim": round(a, 3), "ratio": round(r, 2), "acc_ok": acc_ok, "bg": [round(lo2, 4), round(hi2, 4)],
            "need": {"light": round(a_l, 3), "dark": round(a_d, 3)}}


def components(m):
    """Gán nhãn mảng liền 8 hướng cho mặt nạ bool (không cần scipy) → mảng int, 0 = nền."""
    h, w = m.shape
    lab = np.zeros((h, w), np.int32)
    n = 0
    idx = np.flatnonzero(m)
    flat = lab.ravel()
    mf = m.ravel()
    for start in idx:
        if flat[start]:
            continue
        n += 1
        flat[start] = n
        stack = [start]
        while stack:
            p = stack.pop()
            y, x = divmod(p, w)
            for dy in (-1, 0, 1):
                yy = y + dy
                if yy < 0 or yy >= h:
                    continue
                for dx in (-1, 0, 1):
                    xx = x + dx
                    if 0 <= xx < w:
                        q = yy * w + xx
                        if mf[q] and not flat[q]:
                            flat[q] = n
                            stack.append(q)
    return lab


def measure_text(img, box, text_hex, tol=0.14):
    """Đo trên khung THÀNH PHẨM: tương phản giữa màu chữ đã biết và vành nền 4–14 px quanh nét chữ trong `box`.

    Trả {ratio, glyph_frac, ring_p95/p5, found} – found=False khi không tách được chữ khỏi nền."""
    M = 40     # đo trên hộp nới 40 px để nhận ra nền dày trùng màu chữ bị mép hộp cắt mỏng
    H, W = img.shape[:2]
    x0, y0 = max(0, int(box[0]) - M), max(0, int(box[1]) - M)
    c = crop(img, [x0, y0, box[2] + M, box[3] + M])
    if c is None or crop(img, box) is None:
        return {"found": False, "ratio": None, "why": "hộp ngoài khung"}
    inside = np.zeros(c.shape[:2], bool)
    inside[max(0, int(box[1]) - y0):max(0, int(box[3]) - y0), max(0, int(box[0]) - x0):max(0, int(box[2]) - x0)] = True
    L = lum_rgb(c.astype(np.float64))
    Lt = lum_hex(text_hex)
    rgb_t = np.array(hex_rgb(text_hex), dtype=np.float64)
    dist = np.sqrt(((c.astype(np.float64) - rgb_t) ** 2).sum(-1)) / 441.7
    match = dist <= tol

    def dilate(m, r):
        out = m.copy()
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dy * dy + dx * dx > r * r:
                    continue
                out |= np.roll(np.roll(m, dy, 0), dx, 1)
        return out

    def up(m):
        return np.kron(m, np.ones((2, 2), bool))[:match.shape[0], :match.shape[1]]
    # tách thành từng mảng liền (nửa độ phân giải): mảng chạm mép hộp nới, quá rộng hoặc quá lớn là NỀN trùng màu chữ
    # (tường trắng, cửa sổ…); mảng cỡ con chữ nằm trong hộp là NÉT CHỮ
    small = match[::2, ::2]
    lab = components(small)
    hs, ws = small.shape
    keep = np.zeros(lab.max() + 1, bool)
    for k in range(1, lab.max() + 1):
        ys, xs = np.nonzero(lab == k)
        if ys.min() == 0 or xs.min() == 0 or ys.max() == hs - 1 or xs.max() == ws - 1:
            continue
        if xs.max() - xs.min() > 0.35 * ws or ys.max() - ys.min() > 0.8 * hs or ys.size > 0.04 * hs * ws:
            continue
        if inside[::2, ::2][ys, xs].mean() < 0.7:      # mảng nằm chủ yếu ngoài hộp chữ → nền
            continue
        keep[k] = True
    glyph = up(keep[lab]) & match & inside
    frac = float(glyph[inside].mean())
    if frac < 0.004:
        return {"found": False, "ratio": None, "glyph_frac": round(frac, 4), "why": "không thấy nét chữ màu chữ"}
    # vành nền: 3–10 px quanh nét chữ (bỏ 0–2 px khử răng cưa); nền dày trùng màu chữ nằm trong vành vẫn được tính
    gs = glyph[::2, ::2]
    near, far = up(dilate(gs, 1)), up(dilate(gs, 5))
    ring = far & ~near & ~glyph
    if ring.sum() < 50:
        return {"found": False, "ratio": None, "glyph_frac": round(frac, 4), "why": "không đủ vành nền"}
    rl = L[ring]
    light_text = Lt > 0.4
    worst = float(np.percentile(rl, 95 if light_text else 5))
    r = ratio(Lt, worst)
    return {"found": True, "ratio": round(r, 2), "glyph_frac": round(frac, 4), "ring_worst": round(worst, 4)}


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
