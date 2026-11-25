"""demo_assets – thương hiệu mẫu trung tính + cảnh quay mẫu dựng bằng máy (RULES #7: demo không cắt từ video khách).

  brands/_demo/        brand.json + logo.png (tiếng Việt), brand.en.json + logo.en.png (tiếng Anh, RULES #8),
                       logo-mark.png, fonts/ (Be Vietnam Pro). Chữ lấy từ catalog/demo-text.json (brand.*).
                       Bảng màu trung tính (VIS-08: không dùng màu của khách hàng nào).
  brands/_demo-<ngành>/ thương hiệu mẫu theo ngành (SAMPLE_BRANDS): bảng màu + phông theo phong cách của ngành trong
                       data/styles.csv, logo tự vẽ, liên hệ giả; brand.json có "industries"/"style"/"typography" để
                       brainstorm.py tự chọn. Phông (OFL) đặt sẵn trong brands/<slug>/fonts/. `--brands-only` chỉ sinh phần này.
  demo-assets/         a/b/c/o _v.mp4 (1080x1920) và _h.mp4 (1920x1080), 8 s, 30 fps, -g 30, không tiếng
                       bản tiếng Anh: <x>_v_en.mp4 / <x>_h_en.mp4 (nhãn "SCENE A"… thay "CẢNH A"…; nhãn: scene.*)
                       a = CẢNH A xanh lạnh · b = CẢNH B cát ấm · c = CẢNH C xanh rêu · o = VẬT THỂ (khối hộp để chỉ vào)
                       m = CHUYỂN ĐỘNG (khối hộp chạy ngang qua lại – để thấy dừng hình)
  demo-assets/objects.json   tọa độ vật thể trong clip o (để callout / level / dim trỏ vào)

Dùng trong scripts/demo.py (tự gọi khi thiếu); chạy riêng: .venv/bin/python -I scripts/demo_assets.py [--force]
Chỉ dùng ffmpeg (gradients, noise, vignette, overlay) + Pillow để vẽ lớp chữ/hình. Không mạng, không dữ liệu khách.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

from cutkit.core import dvcommon as C  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

BRAND = os.path.join(C.ROOT, "brands", "_demo")
ASSETS = os.path.join(C.ROOT, "demo-assets")
FONT_SRC = os.path.join(C.ROOT, "brands", "_demo", "fonts")   # Be Vietnam Pro (OFL)
BLACK = "BeVietnamPro-Black.ttf"
XBOLD = "BeVietnamPro-ExtraBold.ttf"
MED = "BeVietnamPro-Medium.ttf"
DUR, FPS = 8.0, 30
LANGS = ("vi", "en")
TEXT = C.load_json(os.path.join(C.ROOT, "catalog", "demo-text.json"))


def clip_path(key, tag, lang="vi"):
    """Cảnh mẫu theo ngôn ngữ nhãn: vi = <key>_<tag>.mp4 (gốc), en = <key>_<tag>_en.mp4."""
    return os.path.join(ASSETS, f"{key}_{tag}.mp4" if lang == "vi" else f"{key}_{tag}_{lang}.mp4")


def brand_files(lang):
    return ("brand.json", "logo.png") if lang == "vi" else (f"brand.{lang}.json", f"logo.{lang}.png")

# Thương hiệu MẪU (VIS-08): bảng màu trung tính, không lấy màu của bất kỳ khách hàng nào. Mỗi ngành có thể có một
# thương hiệu mẫu riêng (brands/_demo-<ngành>) với bảng màu + phông theo phong cách của ngành trong data/styles.csv.
SAMPLE_BRANDS = {
    "_demo": {
        "colors": {"primary": "#3a5a78", "secondary": "#64748b", "ink": "#ffffff", "paper": "#f5f5f3", "dark": "#14181d", "textDark": "#1c2228"},
        "fonts": {"display": "BeVietnamPro-Black.ttf", "displayBold": "BeVietnamPro-ExtraBold.ttf", "body": "BeVietnamPro-Medium.ttf"},
        "mark": "bars", "wordmarkFont": "BeVietnamPro-Black.ttf", "text": None,   # chữ: catalog/demo-text.json (brand.*)
    },
    "_demo-realestate": {
        # real-estate-premium (styles.csv): ngà/than + MỘT màu dự án (đồng ánh nâu) – phông cormorant-montserrat (typography.csv)
        "industries": ["real-estate"], "style": "real-estate-premium", "typography": "cormorant-montserrat",
        "colors": {"primary": "#7a5b3a", "secondary": "#a89279", "ink": "#fbf8f2", "paper": "#f3eee6", "dark": "#1d1c1a", "textDark": "#24211d"},
        "fonts": {"display": "CormorantGaramond[wght].ttf", "displayBold": "CormorantGaramond[wght].ttf", "body": "Montserrat[wght].ttf",
                  "bodyBold": "Montserrat[wght].ttf"},
        "mark": "arch", "wordmarkFont": "CormorantGaramond[wght].ttf", "wordmarkWeight": 600,
        "text": {
            "vi": {"brand.name": "Aurelle Residences", "brand.wordmark": ["AURELLE ", "RESIDENCES"], "brand.company": "AURELLE RESIDENCES|BỘ SƯU TẬP CĂN HỘ",
                   "brand.address": "Số 12 Đường Linden", "brand.phone": "0900 000 000", "brand.email": "lienhe@vidu.vn",
                   "brand.cta": "ĐẶT LỊCH THAM QUAN", "brand.contactLabels": ["ĐỊA CHỈ", "HOTLINE", "EMAIL"], "brand.tagline": "Không gian sống tinh tế"},
            "en": {"brand.name": "Aurelle Residences", "brand.wordmark": ["AURELLE ", "RESIDENCES"], "brand.company": "AURELLE RESIDENCES|RESIDENCE COLLECTION",
                   "brand.address": "12 Linden Lane", "brand.phone": "0900 000 000", "brand.email": "hello@example.com",
                   "brand.cta": "BOOK A VIEWING", "brand.contactLabels": ["ADDRESS", "PHONE", "EMAIL"], "brand.tagline": "Quietly refined living"},
        },
    },
    "_demo-sales": {
        # promo-retail-offer (styles.csv): bán lẻ sôi động – mâm xôi/hồng đậm + tím than + vàng nắng (không cam/xanh của khách
        # nào); phông anton-inter-impact (typography.csv, OFL, đủ dấu tiếng Việt). Khung kết cta nền tối → cần logo nền tối.
        "industries": ["sales", "retail", "promo"], "style": "promo-retail-offer", "typography": "anton-inter-impact",
        "colors": {"primary": "#d10f5a", "secondary": "#ffd23f", "ink": "#ffffff", "paper": "#fff4e6", "dark": "#1c0b33", "textDark": "#1c0b33"},
        "fonts": {"display": "Anton-Regular.ttf", "displayBold": "Anton-Regular.ttf", "body": "Inter[opsz,wght].ttf",
                  "bodyBold": "Inter[opsz,wght].ttf"},
        "mark": "bag", "wordmarkFont": "Anton-Regular.ttf", "onDark": True,
        "text": {
            "vi": {"brand.name": "Tiệm Lollo", "brand.wordmark": ["TIỆM ", "LOLLO"], "brand.company": "TIỆM LOLLO|BÁNH KẸO & TẠP HÓA",
                   "brand.address": "Số 8 Đường Lollo", "brand.phone": "0900 000 000", "brand.email": "lienhe@vidu.vn",
                   "brand.cta": "GHÉ TIỆM NGAY", "brand.contactLabels": ["ĐỊA CHỈ", "HOTLINE", "EMAIL"], "brand.tagline": "Hàng mới mỗi tuần"},
            "en": {"brand.name": "Lollo Mart", "brand.wordmark": ["LOLLO ", "MART"], "brand.company": "LOLLO MART|SWEETS & GROCERY",
                   "brand.address": "8 Lollo Street", "brand.phone": "0900 000 000", "brand.email": "hello@example.com",
                   "brand.cta": "VISIT THE SHOP", "brand.contactLabels": ["ADDRESS", "PHONE", "EMAIL"], "brand.tagline": "New in every week"},
        },
    },
}


def rgb(hx):
    hx = hx.lstrip("#")
    return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))


def font(name, size, bdir=None, weight=None):
    f = ImageFont.truetype(os.path.join(bdir or BRAND, "fonts", name), size)
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except Exception:   # phông tĩnh
            pass
    return f


def hexs(c):
    return "#%02x%02x%02x" % c


# ---------------------------------------------------------------- thương hiệu mẫu
def mark(size, primary=(58, 90, 120), second=(28, 34, 40), kind="bars"):
    """Biểu tượng trung tính, tự vẽ (không giống logo nào).
    bars: ba thanh ngang so le (thương hiệu mẫu chung) · arch: khung vòm cửa nét mảnh + bậc thềm (bất động sản) ·
    bag: túi mua sắm khối đặc, quai nét đậm, một vạch chéo màu phụ (bán hàng)."""
    S = size * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = S / 10
    if kind == "bag":
        w = int(u * 0.62)
        d.arc([3.3 * u, 0.9 * u, 6.7 * u, 4.5 * u], 180, 360, fill=second + (255,), width=w)
        d.line([(3.3 * u + w / 2, 2.7 * u), (3.3 * u + w / 2, 3.6 * u)], fill=second + (255,), width=w)
        d.line([(6.7 * u - w / 2, 2.7 * u), (6.7 * u - w / 2, 3.6 * u)], fill=second + (255,), width=w)
        d.polygon([(1.9 * u, 3.4 * u), (8.1 * u, 3.4 * u), (8.7 * u, 9.2 * u), (1.3 * u, 9.2 * u)], fill=primary + (255,))
        d.polygon([(1.55 * u, 6.9 * u), (8.3 * u, 5.5 * u), (8.4 * u, 6.5 * u), (1.45 * u, 7.9 * u)], fill=second + (255,))
    elif kind == "arch":
        w = int(u * 0.42)
        d.arc([2.6 * u, 1.2 * u, 7.4 * u, 6.0 * u], 180, 360, fill=primary + (255,), width=w)
        d.line([(2.6 * u + w / 2, 3.6 * u), (2.6 * u + w / 2, 8.4 * u)], fill=primary + (255,), width=w)
        d.line([(7.4 * u - w / 2, 3.6 * u), (7.4 * u - w / 2, 8.4 * u)], fill=primary + (255,), width=w)
        d.rectangle([1.6 * u, 8.4 * u, 8.4 * u, 8.4 * u + w], fill=primary + (255,))
        d.line([(5.0 * u, 4.6 * u), (5.0 * u, 8.4 * u)], fill=second + (255,), width=max(2, w // 2))
    else:
        for k, (x0, x1) in enumerate(((1.4, 8.6), (2.6, 8.6), (3.8, 8.6))):
            y = (2.2 + k * 2.2) * u
            d.rectangle([x0 * u, y, x1 * u, y + 1.4 * u], fill=(primary if k != 1 else second) + (255,))
    return im.resize((size, size), Image.LANCZOS)


def make_logo(path, wordmark, primary=(58, 90, 120), second=(28, 34, 40), kind="bars", bdir=None, wfont=None, weight=None):
    """Logo chồng: biểu tượng trên, chữ dưới; wordmark = [phần màu tối, phần màu chính] (vd. "THƯƠNG HIỆU " + "MẪU")."""
    m = mark(300, primary, second, kind)
    f1 = font(wfont or BLACK, 92, bdir, weight)
    pre, acc = wordmark
    t1 = pre + acc
    # đo theo hộp thật (có dấu) để không cắt dấu tiếng Việt
    b1 = f1.getbbox(t1)
    w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
    W = max(w1, 300) + 40
    gap1 = 70
    H = 300 + gap1 + h1 + 20
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(m, ((W - 300) // 2, 0))
    d = ImageDraw.Draw(im)
    y1 = 300 + gap1
    x = (W - w1) // 2 - b1[0]
    d.text((x, y1 - b1[1]), pre, font=f1, fill=second + (255,))
    d.text((x + f1.getlength(pre), y1 - b1[1]), acc, font=f1, fill=primary + (255,))
    im = im.crop(im.getbbox())
    pad = 12
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    out.alpha_composite(im, (pad, pad))
    out.save(path)


def make_brand(force=False, only=None):
    """Sinh brands/_demo (+ các thương hiệu mẫu theo ngành) từ SAMPLE_BRANDS. Phông phải có sẵn trong brands/<slug>/fonts/."""
    for slug, spec in SAMPLE_BRANDS.items():
        if only and slug not in only:
            continue
        bdir = os.path.join(C.ROOT, "brands", slug)
        os.makedirs(os.path.join(bdir, "fonts"), exist_ok=True)
        for f in set(spec["fonts"].values()):
            if not os.path.exists(os.path.join(bdir, "fonts", f)):
                src = os.path.join(FONT_SRC, f)
                if not os.path.exists(src):
                    C.die(f"thiếu phông {f} cho {slug} (đặt vào brands/{slug}/fonts/)")
                shutil.copy2(src, os.path.join(bdir, "fonts", f))
        col = spec["colors"]
        prim, second = rgb(col["primary"]), rgb(col["textDark"])
        lmark = os.path.join(bdir, "logo-mark.png")
        if force or not os.path.exists(lmark):
            mark(300, prim, second, spec["mark"]).save(lmark)
        for lang in LANGS:
            t = (spec["text"] or {}).get(lang) or TEXT[lang]
            bj, lg = brand_files(lang)
            logo = os.path.join(bdir, lg)
            if force or not os.path.exists(logo):
                make_logo(logo, t["brand.wordmark"], prim, second, spec["mark"], bdir, spec.get("wordmarkFont"), spec.get("wordmarkWeight"))
            dark_logo = None
            if spec.get("onDark"):
                # bản logo cho nền tối (khung kết cta nền colors.dark): phần chữ/quai màu chữ sáng thay cho màu chữ tối
                dark_logo = lg.replace("logo", "logo-on-dark")
                if force or not os.path.exists(os.path.join(bdir, dark_logo)):
                    make_logo(os.path.join(bdir, dark_logo), t["brand.wordmark"], prim, rgb(col["ink"]), spec["mark"], bdir,
                              spec.get("wordmarkFont"), spec.get("wordmarkWeight"))
            b = {
                "name": t["brand.name"],
                "_note": ("Thương hiệu HƯ CẤU cho demo (catalog, video theo ngành) – tên tự đặt, mọi thông tin là giả; không dùng cho video thật (DAT-04)."
                          if lang == "vi" else "FICTIONAL brand for demos (catalog, industry videos) – invented name, every detail is fake; never use it in a real video (DAT-04)."),
                "colors": dict(col),
                "fonts": {k: f"fonts/{v}" for k, v in spec["fonts"].items()},
                "logo": lg,
                "logoMark": "logo-mark.png",
                **({"logos": {"onDark": dark_logo}} if dark_logo else {}),
                "contact": {"company": t["brand.company"], "address": t["brand.address"], "phone": t["brand.phone"], "email": t["brand.email"]},
                "contactLabels": t["brand.contactLabels"],
                "cta": t["brand.cta"],
            }
            if t.get("brand.tagline"):
                b["tagline"] = t["brand.tagline"]
            for k in ("industries", "style", "typography"):
                if spec.get(k):
                    b[k] = spec[k]
            C.save_json(os.path.join(bdir, bj), b)


# ---------------------------------------------------------------- cảnh quay mẫu
SCENES = {
    # key: (nhãn – thay theo ngôn ngữ bằng scene.<key> trong demo-text.json, chữ lớn, màu gradient c0..c2, màu chữ/lưới, kiểu lớp hình)
    "a": ("CẢNH A", "A", ("071a2f", "123d5f", "0a2741"), (210, 232, 255), "grid"),
    "b": ("CẢNH B", "B", ("5c3720", "a87a52", "754a2f"), (255, 236, 210), "stripes"),
    "c": ("CẢNH C", "C", ("0a231f", "1c463b", "0f2e28"), (214, 245, 232), "rings"),
    "o": ("VẬT THỂ", "", ("161b22", "2e3742", "1b2129"), (230, 236, 244), "object"),
    "m": ("CHUYỂN ĐỘNG", "", ("161b22", "2e3742", "1b2129"), (230, 236, 244), "moving"),   # khối hộp chạy qua lại (dừng hình)
}


def object_geom(W, H):
    """Khối hộp đồng trục: tâm mặt trên + kích thước, tính theo khung. Trả về dict lưu vào objects.json."""
    land = W > H
    cx = W * (0.5 if not land else 0.5)
    s = (H * 0.17) if not land else (H * 0.23)        # cạnh khối
    floor = H * (0.60 if not land else 0.70)            # chân khối
    top = floor - s * 1.55
    return {"cx": round(cx), "floor": round(floor), "top": round(top), "size": round(s),
            "left": round(cx - s), "right": round(cx + s),
            "target": [round(cx), round(top + s * 0.75)]}


def layer_object(W, H, ink):
    g = object_geom(W, H)
    cx, s, floor = g["cx"], g["size"], g["floor"]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # bóng mềm trên sàn
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - s * 1.5, floor - s * 0.2, cx + s * 1.5, floor + s * 0.32], fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s * 0.18)))
    d = ImageDraw.Draw(im)
    hgt = s * 1.05
    ty = floor - hgt - s * 0.5        # đỉnh của hình thoi mặt trên
    top = [(cx, ty), (cx + s, ty + s * 0.5), (cx, ty + s), (cx - s, ty + s * 0.5)]
    left = [(cx - s, ty + s * 0.5), (cx, ty + s), (cx, ty + s + hgt), (cx - s, ty + s * 0.5 + hgt)]
    right = [(cx, ty + s), (cx + s, ty + s * 0.5), (cx + s, ty + s * 0.5 + hgt), (cx, ty + s + hgt)]
    d.polygon(top, fill=(246, 190, 140, 255))
    d.polygon(left, fill=(226, 120, 52, 255))
    d.polygon(right, fill=(168, 80, 30, 255))
    # vạch sáng mảnh ở cạnh trước
    d.line([(cx, ty + s), (cx, ty + s + hgt)], fill=(255, 220, 190, 160), width=max(2, int(s * 0.015)))
    return im


def layer_bg_shapes(W, H, kind, ink, tile):
    """Lớp hình nền chuyển động (to hơn khung `tile` px để trượt lặp)."""
    im = Image.new("RGBA", (W + 2 * tile, H + 2 * tile), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if kind == "grid":
        for x in range(0, im.width, tile):
            d.line([(x, 0), (x, im.height)], fill=ink + (26,), width=2)
        for y in range(0, im.height, tile):
            d.line([(0, y), (im.width, y)], fill=ink + (26,), width=2)
        for x in range(0, im.width, tile):
            for y in range(0, im.height, tile):
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=ink + (60,))
    elif kind == "stripes":
        for k in range(-im.height, im.width, tile):
            d.polygon([(k, 0), (k + tile // 2, 0), (k + tile // 2 + im.height, im.height), (k + im.height, im.height)], fill=ink + (14,))
    elif kind == "rings":
        cx, cy = im.width * 0.62, im.height * 0.42
        for r in range(tile, int(max(im.width, im.height) * 1.2), tile):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ink + (22,), width=3)
    elif kind in ("object", "moving"):
        # sàn phối cảnh: các đường hội tụ về tâm + vạch ngang thưa
        g = object_geom(W, H)
        hy = g["floor"] - g["size"] * 0.9 + tile
        vx = W / 2 + tile
        for k in range(-12, 13):
            d.line([(vx, hy), (vx + k * W * 0.22, im.height)], fill=ink + (18,), width=2)
        y, step = hy + 30, 26
        while y < im.height:
            d.line([(0, y), (im.width, y)], fill=ink + (16,), width=2)
            step *= 1.32
            y += step
    return im


def layer_letter(W, H, letter, label, ink):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    land = W > H
    if letter:
        f = font(BLACK, int((H * 0.62) if land else (W * 0.95)))
        b = f.getbbox(letter)
        x = (W - (b[2] - b[0])) / 2 - b[0] + (W * 0.22 if land else 0)
        y = (H - (b[3] - b[1])) / 2 - b[1] - (0 if land else H * 0.04)
        d.text((x, y), letter, font=f, fill=ink + (17,))
    # nhãn cảnh phải đọc được trên ảnh thu nhỏ (chuyển cảnh phải thấy rõ CẢNH A → CẢNH B), nhưng nằm ngoài vùng chữ:
    # dọc: giữa, dưới vùng an toàn (y 0.86H > 1330) · ngang: góc phải dưới (phụ đề ở giữa đáy)
    fl = font(XBOLD, int(H * 0.03) if not land else int(H * 0.036))
    spaced = " ".join(label)       # giãn chữ thủ công – giữ nguyên dấu
    b = fl.getbbox(spaced)
    if land:
        lx, ly = W * 0.95 - b[2], H * 0.90 - b[3]
    else:
        lx, ly = (W - (b[2] - b[0])) / 2 - b[0], H * 0.86
    d.text((lx, ly), spaced, font=fl, fill=ink + (215,))
    return im


def layer_glow(W, H, ink):
    R = int(max(W, H) * 0.55)
    im = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([R * 0.3, R * 0.3, R * 1.7, R * 1.7], fill=ink + (22,))
    return im.filter(ImageFilter.GaussianBlur(R * 0.28))


def make_clip(key, W, H, out, tmp, lang="vi"):
    label, letter, cols, ink, kind = SCENES[key]
    label = TEXT[lang].get(f"scene.{key}", label)
    tile = 120 if kind != "stripes" else 160
    p = {}
    for name, im in (("shapes", layer_bg_shapes(W, H, kind, ink, tile)), ("letter", layer_letter(W, H, letter, label, ink)),
                     ("glow", layer_glow(W, H, (255, 255, 255) if kind != "object" else (255, 214, 170)))):
        p[name] = os.path.join(tmp, f"{key}_{W}_{lang}_{name}.png")
        im.save(p[name])
    inputs = ["-f", "lavfi", "-i",
              f"gradients=s={W}x{H}:r={FPS}:d={DUR}:c0=0x{cols[0]}:c1=0x{cols[1]}:c2=0x{cols[2]}:nb_colors=3:"
              f"x0=0:y0=0:x1={W}:y1={H}:speed=0.004:type=linear:seed=7",
              "-loop", "1", "-framerate", str(FPS), "-i", p["shapes"],
              "-loop", "1", "-framerate", str(FPS), "-i", p["glow"],
              "-loop", "1", "-framerate", str(FPS), "-i", p["letter"]]
    gw = layer_glow(W, H, ink).width
    if kind in ("object", "moving"):
        p["obj"] = os.path.join(tmp, f"{key}_{W}_obj.png")
        layer_object(W, H, ink).save(p["obj"])
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", p["obj"]]
        # sàn đứng yên (máy quay tĩnh), quầng sáng rọi nhẹ, khối hộp nhấp nhô 6 px
        # (moving: khối chạy ngang ±18 % khung, đổi chiều rõ – để thấy dừng hình)
        objx = "x=0:y='-6*sin(t*1.1)'" if kind == "object" else f"x='{W * 0.18:.0f}*sin(t*1.6)':y=0"
        fc = (f"[0]format=rgba[bg];"
              f"[bg][2]overlay=x='{W / 2 - gw / 2:.0f}+40*sin(t*0.6)':y='{H * 0.42 - gw / 2:.0f}'[g];"
              f"[g][1]overlay=x=-{tile}:y=-{tile}[s];"
              f"[s][4]overlay={objx}[o];"
              f"[o][3]overlay=0:0[l];")
    else:
        drift = {"grid": ("-mod(t*18\\,{T})", "-mod(t*10\\,{T})"), "stripes": ("-mod(t*22\\,{T})", "-{T}"),
                 "rings": ("-{T}+30*sin(t*0.5)", "-{T}+40*cos(t*0.4)")}[kind]
        sx, sy = (e.format(T=tile) for e in drift)
        fc = (f"[0]format=rgba[bg];"
              f"[bg][2]overlay=x='{W * 0.25 - gw / 2:.0f}+{W * 0.5:.0f}*t/{DUR}':y='{H * 0.3 - gw / 2:.0f}+{H * 0.15:.0f}*sin(t*0.4)'[g];"
              f"[g][1]overlay=x='{sx}':y='{sy}'[s];"
              f"[s][3]overlay=x=0:y='{H * 0.012:.0f}-{H * 0.004:.1f}*t'[l];")
    fc += "[l]format=yuv420p,noise=alls=3:allf=t,vignette=angle=PI/4.5[v]"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]",
           "-t", str(DUR), "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-g", str(FPS),
           "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", out]
    C.run(cmd)


def make_footage(force=False):
    os.makedirs(ASSETS, exist_ok=True)
    objs = {}
    with tempfile.TemporaryDirectory() as tmp:
        for key in SCENES:
            for tag, (W, H) in (("v", (1080, 1920)), ("h", (1920, 1080))):
                for lang in LANGS:
                    out = clip_path(key, tag, lang)
                    if force or not os.path.exists(out):
                        C.info(f"  cảnh mẫu {os.path.basename(out)}")
                        make_clip(key, W, H, out, tmp, lang)
                if key == "o":
                    objs[tag] = object_geom(W, H)
    C.save_json(os.path.join(ASSETS, "objects.json"), {"_note": "tọa độ khối hộp trong o_v.mp4 / o_h.mp4 (px khung)", **objs})


def ensure(force=False, brands_only=False):
    make_brand(force)
    if not brands_only:
        make_footage(force)


def main():
    ap = argparse.ArgumentParser(description="Tạo thương hiệu mẫu + cảnh quay mẫu cho demo thành phần")
    ap.add_argument("--force", action="store_true", help="dựng lại dù đã có")
    ap.add_argument("--brands-only", action="store_true", help="chỉ sinh thương hiệu mẫu (brands/_demo*)")
    a = ap.parse_args()
    ensure(a.force, a.brands_only)
    C.info(f"xong: {BRAND}, {ASSETS}")


if __name__ == "__main__":
    main()
