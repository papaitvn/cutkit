"""brand – thương hiệu khách (tầng 1 của Brand → Project → Video): tạo, nhập, kiểm, xem thử, liệt kê.

Thương hiệu nằm ở `$CUTKIT_HOME/brands/<slug>/` (không bao giờ trong thư mục cutkit – DAT-02):
  brand.draft.json   bản NHÁP do `new`/`import` ghi – chờ người dùng duyệt (không dùng để dựng)
  brand.json         bản đã duyệt (`approve`) – schema 2, tương thích ngược với brand.json cũ (v1)
  brand.<lang>.json  sinh tự động từ `variants.<lang>` khi duyệt (mẫu dựng đọc file này cho video tiếng Anh)
  import-report.md   bằng chứng của từng giá trị nhập được (lấy từ đâu) + câu hỏi cần hỏi người dùng
  logo*.png, fonts/  tài sản; card/ = ảnh/video xem thử

Lệnh:
  brand.py new <slug>                         in bộ câu hỏi trắc nghiệm (Markdown; --json cho agent) – hỏi từng bước
  brand.py new <slug> --answers answers.json  ghi brand.draft.json từ câu trả lời (--merge: gộp vào nháp của `import`)
  brand.py import <slug> [--logo logo.png] [--url https://… | trang.html] [--pdf guideline.pdf] [--name "…"] [--fonts DIR]
                                              trích màu (k-means trên logo, CSS), phông (CSS/PDF), liên hệ (HTML/PDF) → NHÁP
  brand.py check <slug> [--json]              VIS-07 tương phản các cặp chữ/nền, phông có đủ dấu tiếng Việt (VIS-05),
                                              logo (trong suốt, kích thước, tương phản), trường bắt buộc, id trong data/*.csv
  brand.py card <slug> [--video] [--lang vi]  ảnh thẻ thương hiệu (Pillow, không dựng); --video: video thẻ 7 s bằng doc-concrete-short
                                              (MỘT lần dựng, nice -n 15, --workers 2 – SYS-01)
  brand.py approve <slug>                     nháp → brand.json (chỉ khi check không còn ✗ và không còn chữ ‹…›)
  brand.py list [--json]

Không bao giờ bịa (DAT-01): mọi liên hệ/tên/khẩu hiệu chỉ lấy từ nguồn người dùng đưa (logo, web, PDF, câu trả lời).
Màu đo từ điểm ảnh/CSS là sự thật đo được; VAI TRÒ màu (primary, dark…) chỉ là ĐỀ XUẤT – ghi rõ nguồn trong `sources`.
Thiếu thì để chữ ‹…› và hỏi người dùng.
"""
import argparse
import csv
import html as htmlmod
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request

from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.pipeline import contrast as CT  # noqa: E402

SCHEMA = 2
PH = "‹{}›"
UA = "cutkit-brand-import/1.0"
MAX_BYTES = 2_000_000
ROLES = ("primary", "secondary", "ink", "paper", "dark", "textDark")
DEFAULT_FONT_DIR = os.path.join(C.ROOT, "brands", "_demo", "fonts")
DEFAULT_FONTS = {"display": "BeVietnamPro-Black.ttf", "displayBold": "BeVietnamPro-ExtraBold.ttf", "body": "BeVietnamPro-Medium.ttf"}
DEFAULT_VOICE = {"vi": {"voiceId": "3VnrjnYrskPMDsapTr8X", "name": "Tùng Đặng", "speed": 1.0},
                 "en": {"voiceId": "JBFqnCBsd6RMkjVDRZzb", "name": "George (ElevenLabs premade)", "speed": 1.0}}
# cặp chữ/nền mà các mẫu thật sự dùng (VIS-07): bắt buộc = ✗ khi < 4,5:1; nhấn = chỉ cảnh báo (mẫu tự thay bằng màu chữ)
TEXT_PAIRS = [("ink", "dark", True, "chữ sáng trên nền tối (khung kết cta, lớp nền tối)"),
              ("textDark", "paper", True, "chữ tối trên nền giấy (khung kết brand, lớp nền sáng)"),
              ("ink", "primary", False, "chữ sáng trên khối màu chính"),
              ("primary", "paper", False, "màu chính làm chữ trên nền giấy"),
              ("primary", "dark", False, "màu chính làm chữ trên nền tối")]
GENERIC_FONTS = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-sans-serif", "ui-serif",
                 "ui-monospace", "-apple-system", "blinkmacsystemfont", "inherit", "initial", "unset", "emoji", "math",
                 "segoe ui", "helvetica neue", "arial", "helvetica", "roboto", "apple color emoji", "segoe ui emoji",
                 "segoe ui symbol", "noto color emoji", "times new roman", "times", "courier new", "georgia", "verdana"}
SOCIAL = ("facebook.com", "zalo.me", "youtube.com", "tiktok.com", "linkedin.com", "instagram.com", "x.com", "twitter.com")

# ---------------------------------------------------------------- Vietnamese glyph coverage (VIS-05)
_VI_BASE = "aăâeêioôơuưy"
_TONES = ("", "̀", "́", "̉", "̃", "̣")
VI_CHARS = sorted({unicodedata.normalize("NFC", b + t) for b in _VI_BASE + _VI_BASE.upper() for t in _TONES} | {"đ", "Đ"})


def _sfnt(data):
    """Bảng của font TrueType/OpenType (hoặc font đầu của .ttc) → {tag: (offset, length)}."""
    off = 0
    tag = data[:4]
    if tag == b"ttcf":
        off = struct.unpack(">I", data[12:16])[0]
    elif tag in (b"wOFF", b"wOF2"):
        raise ValueError("WOFF/WOFF2 chưa đọc được – cần file .ttf/.otf")
    elif tag not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        raise ValueError("không phải file phông TrueType/OpenType")
    n = struct.unpack(">H", data[off + 4:off + 6])[0]
    tables = {}
    for i in range(n):
        rec = off + 12 + 16 * i
        t, _cs, o, ln = struct.unpack(">4sIII", data[rec:rec + 16])
        tables[t] = (o, ln)
    return tables


def font_codepoints(path):
    """Tập mã Unicode có glyph (bảng cmap định dạng 4 và 12)."""
    with open(path, "rb") as fh:
        data = fh.read()
    tables = _sfnt(data)
    if b"cmap" not in tables:
        raise ValueError("phông không có bảng cmap")
    o = tables[b"cmap"][0]
    n = struct.unpack(">H", data[o + 2:o + 4])[0]
    cps = set()
    for i in range(n):
        _pid, _eid, so = struct.unpack(">HHI", data[o + 4 + 8 * i:o + 12 + 8 * i])
        so += o
        fmt = struct.unpack(">H", data[so:so + 2])[0]
        if fmt == 4:
            seg2 = struct.unpack(">H", data[so + 6:so + 8])[0]
            seg = seg2 // 2
            ends = struct.unpack(f">{seg}H", data[so + 14:so + 14 + seg2])
            starts = struct.unpack(f">{seg}H", data[so + 16 + seg2:so + 16 + 2 * seg2])
            deltas = struct.unpack(f">{seg}h", data[so + 16 + 2 * seg2:so + 16 + 3 * seg2])
            ro_pos = so + 16 + 3 * seg2
            ros = struct.unpack(f">{seg}H", data[ro_pos:ro_pos + seg2])
            for k in range(seg):
                s, e = starts[k], ends[k]
                if s == 0xFFFF:
                    continue
                for c in range(s, min(e, 0xFFFE) + 1):
                    if ros[k] == 0:
                        g = (c + deltas[k]) & 0xFFFF
                    else:
                        addr = ro_pos + 2 * k + ros[k] + 2 * (c - s)
                        if addr + 2 > len(data):
                            continue
                        g = struct.unpack(">H", data[addr:addr + 2])[0]
                        g = (g + deltas[k]) & 0xFFFF if g else 0
                    if g:
                        cps.add(c)
        elif fmt == 12:
            ng = struct.unpack(">I", data[so + 12:so + 16])[0]
            for k in range(ng):
                s, e, g0 = struct.unpack(">III", data[so + 16 + 12 * k:so + 28 + 12 * k])
                cps.update(c for c in range(s, e + 1) if g0 + (c - s))
    return cps


def font_family(path):
    """Tên họ phông (bảng name: nameID 16, rồi 1)."""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        tables = _sfnt(data)
        o = tables[b"name"][0]
        _fmt, cnt, so = struct.unpack(">HHH", data[o:o + 6])
        names = {}
        for i in range(cnt):
            pid, _eid, _lid, nid, ln, off = struct.unpack(">HHHHHH", data[o + 6 + 12 * i:o + 18 + 12 * i])
            if nid not in (1, 16):
                continue
            raw = data[o + so + off:o + so + off + ln]
            s = raw.decode("utf-16-be", "ignore") if pid in (0, 3) else raw.decode("latin-1", "ignore")
            names.setdefault(nid, s)
        return names.get(16) or names.get(1) or ""
    except Exception:
        return ""


def vi_coverage(path):
    """→ {"ok": bool, "missing": [ký tự], "family": str, "error": str|None}."""
    try:
        cps = font_codepoints(path)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "missing": [], "family": "", "error": str(e)}
    miss = [ch for ch in VI_CHARS if ord(ch) not in cps]
    return {"ok": not miss, "missing": miss, "family": font_family(path), "error": None}


# ---------------------------------------------------------------- colour helpers
def hexn(h):
    """'#ABC' / 'abc123' → '#aabbcc' hoặc None."""
    h = str(h or "").strip().lstrip("#").lower()
    if len(h) == 3 and re.fullmatch(r"[0-9a-f]{3}", h):
        h = "".join(c * 2 for c in h)
    return "#" + h if re.fullmatch(r"[0-9a-f]{6}", h) else None


def rgb_hex(rgb):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, round(float(v))))) for v in rgb[:3])


def lum(h):
    return CT.lum_hex(h)


def cr(a, b):
    return CT.ratio(lum(a), lum(b))


def hsv(h):
    r, g, b = (v / 255 for v in CT.hex_rgb(h))
    mx, mn = max(r, g, b), min(r, g, b)
    s = 0 if mx == 0 else (mx - mn) / mx
    if mx == mn:
        hue = 0.0
    elif mx == r:
        hue = (60 * ((g - b) / (mx - mn)) + 360) % 360
    elif mx == g:
        hue = 60 * ((b - r) / (mx - mn)) + 120
    else:
        hue = 60 * ((r - g) / (mx - mn)) + 240
    return hue, s, mx


def chroma(h):
    r, g, b = CT.hex_rgb(h)
    return (max(r, g, b) - min(r, g, b)) / 255


def shade(h, factor):
    """factor < 1 tối hơn (nhân), > 1 sáng hơn (trộn với trắng)."""
    r, g, b = CT.hex_rgb(h)
    if factor <= 1:
        return rgb_hex((r * factor, g * factor, b * factor))
    t = min(1.0, factor - 1)
    return rgb_hex((r + (255 - r) * t, g + (255 - g) * t, b + (255 - b) * t))


def darken_to(h, target_ratio, against):
    """Làm tối dần màu h tới khi đạt tỉ lệ với màu `against` (dùng để sửa dark/textDark)."""
    f = 1.0
    c = h
    while cr(c, against) < target_ratio and f > 0.02:
        f *= 0.85
        c = shade(h, f)
    return c


# ---------------------------------------------------------------- logo
def logo_info(path):
    """Kích thước, có trong suốt không, độ sáng trung bình phần có hình, nền đặc (nếu không trong suốt)."""
    from PIL import Image
    import numpy as np
    im = Image.open(path)
    w, h = im.size
    rgba = np.asarray(im.convert("RGBA")).astype(float)
    alpha = rgba[..., 3]
    transparent = bool((alpha < 10).mean() > 0.02)
    bg = None
    if not transparent:
        border = np.concatenate([rgba[0, :, :3], rgba[-1, :, :3], rgba[:, 0, :3], rgba[:, -1, :3]])
        med = np.median(border, axis=0)
        if (np.abs(border - med).max(axis=1) < 24).mean() > 0.9:
            bg = rgb_hex(med)
    opaque = rgba[alpha >= 200][:, :3]
    if bg is not None and len(opaque):
        opaque = opaque[np.abs(opaque - np.array(CT.hex_rgb(bg))).max(axis=1) > 30]
    mean_l = float(CT.lum_rgb(opaque).mean()) if len(opaque) else None
    # độ sáng phân vị 10 / 90 (logo hai màu: phần tối + phần sáng)
    lq = (float(np.percentile(CT.lum_rgb(opaque), 10)), float(np.percentile(CT.lum_rgb(opaque), 90))) if len(opaque) else None
    return {"w": w, "h": h, "transparent": transparent, "bg": bg, "lum": mean_l, "lumQ": lq, "mode": im.mode,
            "format": im.format}


def kmeans(px, k, iters=25, seed=0):
    import numpy as np
    rng = np.random.default_rng(seed)
    k = min(k, len(px))
    cent = [px[rng.integers(len(px))]]
    for _ in range(1, k):                 # k-means++ (cố định seed → kết quả lặp lại được)
        d = np.min(((px[:, None, :] - np.array(cent)[None]) ** 2).sum(-1), axis=1)
        if d.sum() == 0:
            break
        cent.append(px[rng.choice(len(px), p=d / d.sum())])
    cent = np.array(cent, dtype=float)
    for _ in range(iters):
        lab = np.argmin(((px[:, None, :] - cent[None]) ** 2).sum(-1), axis=1)
        new = np.array([px[lab == j].mean(0) if (lab == j).any() else cent[j] for j in range(len(cent))])
        if np.allclose(new, cent, atol=0.5):
            break
        cent = new
    lab = np.argmin(((px[:, None, :] - cent[None]) ** 2).sum(-1), axis=1)
    return cent, np.bincount(lab, minlength=len(cent)) / len(px)


def logo_palette(path, k=6):
    """Màu chủ đạo của logo (k-means trên điểm ảnh không trong suốt, bỏ nền đặc) → [{hex, share}] giảm dần."""
    from PIL import Image
    import numpy as np
    im = Image.open(path).convert("RGBA")
    im.thumbnail((160, 160))
    a = np.asarray(im).reshape(-1, 4).astype(float)
    info = logo_info(path)
    px = a[a[:, 3] >= 200][:, :3]
    if info["bg"]:
        px = px[np.abs(px - np.array(CT.hex_rgb(info["bg"]))).max(axis=1) > 30]
    if len(px) < 20:
        return []
    cent, share = kmeans(px, k)
    out = []
    for c, s in sorted(zip(cent, share), key=lambda x: -x[1]):
        if s < 0.01:
            continue
        hx = rgb_hex(c)
        dup = next((o for o in out if sum(abs(a1 - b1) for a1, b1 in zip(CT.hex_rgb(o["hex"]), CT.hex_rgb(hx))) < 36), None)
        if dup:
            dup["share"] = round(dup["share"] + float(s), 3)
        else:
            out.append({"hex": hx, "share": round(float(s), 3)})
    return out


def make_mono_logo(src, dst, color="#ffffff"):
    """Bản logo một màu (giữ kênh alpha) – để đặt trên nền tối. Chỉ dùng được khi logo gốc trong suốt."""
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    r, g, b = CT.hex_rgb(color)
    out = Image.new("RGBA", im.size, (r, g, b, 0))
    out.putalpha(im.getchannel("A"))
    out.save(dst)


# ---------------------------------------------------------------- fetching (web page / local file)
def read_source(src, base=None, limit=MAX_BYTES):
    """URL http(s) / file:// / đường dẫn cục bộ → (bytes, url thật). Không tải quá `limit` byte."""
    if base and not re.match(r"^[a-z]+://", src) and not os.path.isabs(src):
        src = urllib.parse.urljoin(base, src)
    if src.startswith("file://"):
        src = urllib.parse.unquote(urllib.parse.urlparse(src).path)
    if not re.match(r"^https?://", src):
        p = os.path.abspath(os.path.expanduser(src))
        with open(p, "rb") as f:
            return f.read(limit), "file://" + p
    req = urllib.request.Request(src, headers={"User-Agent": UA, "Accept": "text/html,text/css,*/*;q=0.5"})
    with urllib.request.urlopen(req, timeout=20) as r:   # noqa: S310 (người dùng đưa URL)
        return r.read(limit), r.geturl()


def _decode(b):
    for enc in ("utf-8", "latin-1"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("utf-8", "ignore")


# ---------------------------------------------------------------- CSS / HTML extraction
COLOR_RE = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b|rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})(?:[\s,/]+([\d.]+%?))?\s*\)")
DECL_RE = re.compile(r"([-\w]+)\s*:\s*([^;{}]+)")
ROLE_HINTS = [("primary", ("primary", "brand", "main", "chinh", "accent-1")), ("secondary", ("secondary", "accent", "phu", "highlight")),
              ("dark", ("dark", "black", "toi", "footer-bg", "night")), ("textDark", ("text", "body-color", "foreground", "fg", "heading")),
              ("paper", ("background", "bg", "light", "paper", "surface", "nen", "white"))]


def role_hint(name):
    n = (name or "").lower()
    for role, keys in ROLE_HINTS:
        if any(k in n for k in keys):
            return role
    return None


def css_colors(css, src):
    """Mọi màu trong CSS kèm thuộc tính → {hex: {"score", "names": [...], "props": set, "src"}}."""
    out = {}
    for prop, val in DECL_RE.findall(css):
        prop = prop.strip().lower()
        for m in COLOR_RE.finditer(val):
            if m.group(0).startswith("#"):
                hx = hexn(m.group(0))
            else:
                if m.group(4) not in (None, "1", "100%") and _alpha(m.group(4)) < 0.6:
                    continue
                hx = rgb_hex((int(m.group(1)), int(m.group(2)), int(m.group(3))))
            if not hx:
                continue
            w = 1.5 if prop.startswith("background") else 1.0 if prop in ("color", "fill") else 0.5
            if prop.startswith("--"):
                w = 2.0
            e = out.setdefault(hx, {"score": 0.0, "names": [], "props": set(), "src": src})
            e["score"] += w
            e["props"].add(prop)
            if prop.startswith("--") and prop not in e["names"]:
                e["names"].append(prop)
    return out


def _alpha(s):
    try:
        return float(s[:-1]) / 100 if s.endswith("%") else float(s)
    except ValueError:
        return 1.0


def css_fonts(css):
    """font-family + @font-face → {tên họ: số lần}."""
    out = {}
    for m in re.finditer(r"font-family\s*:\s*([^;{}]+)", css, re.I):
        first = m.group(1).split(",")[0].strip().strip("'\"").strip()
        if not first or first.lower() in GENERIC_FONTS or first.lower().startswith("var("):
            continue
        out[first] = out.get(first, 0) + (3 if "@font-face" in css[max(0, m.start() - 200):m.start()] else 1)
    for m in re.finditer(r"--[-\w]*font[-\w]*\s*:\s*([^;{}]+)", css, re.I):
        first = m.group(1).split(",")[0].strip().strip("'\"").strip()
        if first and first.lower() not in GENERIC_FONTS and not first.lower().startswith("var("):
            out[first] = out.get(first, 0) + 2
    return out


def google_font_families(htm):
    fams = []
    for m in re.finditer(r"fonts\.googleapis\.com/css2?\?([^\"'>\s]+)", htm):
        q = urllib.parse.parse_qs(htmlmod.unescape(m.group(1)))
        for f in q.get("family", []):
            name = f.split(":")[0].replace("+", " ").strip()
            if name and name not in fams:
                fams.append(name)
    return fams


PHONE_RE = re.compile(r"(?<![\w+])(?:\+?84|0)(?:[\s.\-]?\d){8,10}(?!\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def strip_tags(htm):
    t = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", htm)
    t = re.sub(r"(?s)<!--.*?-->", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|address|tr|section|footer)>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = htmlmod.unescape(t)
    return "\n".join(re.sub(r"[ \t ]+", " ", ln).strip() for ln in t.splitlines() if ln.strip())


def text_contacts(text, src):
    """Điện thoại + email trong văn bản (chỉ những gì CÓ trong nguồn)."""
    facts = []
    for m in PHONE_RE.finditer(text):
        facts.append({"field": "contact.phone", "value": re.sub(r"\s+", " ", m.group(0)).strip(), "src": src})
    for m in EMAIL_RE.finditer(text):
        v = m.group(0).rstrip(".")
        if not re.search(r"\.(png|jpe?g|gif|svg|webp)$", v, re.I):
            facts.append({"field": "contact.email", "value": v, "src": src})
    return facts


def jsonld_facts(htm, src):
    facts = []
    for m in re.finditer(r'(?is)<script[^>]+application/ld\+json[^>]*>(.*?)</script>', htm):
        try:
            d = json.loads(m.group(1).strip())
        except ValueError:
            continue
        items = d if isinstance(d, list) else (d.get("@graph") if isinstance(d, dict) and d.get("@graph") else [d])
        for it in items:
            if not isinstance(it, dict):
                continue
            if it.get("name"):
                facts.append({"field": "name", "value": str(it["name"]), "src": src + " (JSON-LD)"})
            for k, f in (("telephone", "contact.phone"), ("email", "contact.email"), ("url", "contact.web")):
                if it.get(k):
                    facts.append({"field": f, "value": str(it[k]).replace("mailto:", ""), "src": src + " (JSON-LD)"})
            a = it.get("address")
            if isinstance(a, dict):
                parts = [a.get(x) for x in ("streetAddress", "addressLocality", "addressRegion", "addressCountry") if isinstance(a.get(x), str)]
                if parts:
                    facts.append({"field": "contact.address", "value": ", ".join(parts), "src": src + " (JSON-LD)"})
            elif isinstance(a, str):
                facts.append({"field": "contact.address", "value": a, "src": src + " (JSON-LD)"})
            for s in it.get("sameAs") or []:
                facts.append({"field": "social", "value": s, "src": src + " (JSON-LD)"})
            if it.get("slogan"):
                facts.append({"field": "tagline", "value": str(it["slogan"]), "src": src + " (JSON-LD)"})
    return facts


def html_extract(url, max_css=6):
    """Trang web (URL hoặc file .html cục bộ) → {"colors", "fonts", "facts", "logoCandidates", "pages"}."""
    raw, real = read_source(url)
    htm = _decode(raw)
    css_parts = [(m.group(1), real + " <style>") for m in re.finditer(r"(?is)<style[^>]*>(.*?)</style>", htm)]
    css_parts += [(f"x{{{m.group(1)}}}", real + " style=") for m in re.finditer(r'style\s*=\s*"([^"]+)"', htm)]
    links = re.findall(r'(?is)<link[^>]+>', htm)
    hrefs = []
    for ln in links:
        if re.search(r'rel\s*=\s*["\']?[^"\'>]*stylesheet', ln, re.I):
            m = re.search(r'href\s*=\s*["\']([^"\']+)', ln)
            if m and "fonts.googleapis.com" not in m.group(1):
                hrefs.append(htmlmod.unescape(m.group(1)))
    errors = []
    for h in hrefs[:max_css]:
        try:
            b, u = read_source(h, real, 1_000_000)
            css_parts.append((_decode(b), u))
        except Exception as e:  # noqa: BLE001
            errors.append(f"không đọc được CSS {h}: {e}")
    colors, fonts = {}, {}
    for css, src in css_parts:
        for hx, e in css_colors(css, src).items():
            t = colors.setdefault(hx, {"score": 0.0, "names": [], "props": set(), "src": src})
            t["score"] += e["score"]
            t["names"] += [n for n in e["names"] if n not in t["names"]]
            t["props"] |= e["props"]
        for f, n in css_fonts(css).items():
            fonts[f] = fonts.get(f, 0) + n
    for f in google_font_families(htm):
        fonts[f] = fonts.get(f, 0) + 5
    facts = []
    m = re.search(r'(?is)<meta[^>]+name=["\']theme-color["\'][^>]*content=["\']([^"\']+)', htm)
    if m and hexn(m.group(1)):
        hx = hexn(m.group(1))
        colors.setdefault(hx, {"score": 0.0, "names": [], "props": set(), "src": real})["score"] += 4
        colors[hx]["names"].append("meta theme-color")
    m = re.search(r'(?is)<meta[^>]+property=["\']og:site_name["\'][^>]*content=["\']([^"\']+)', htm)
    if m:
        facts.append({"field": "name", "value": htmlmod.unescape(m.group(1)).strip(), "src": real + " (og:site_name)"})
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", htm)
    if m and m.group(1).strip():
        facts.append({"field": "name?", "value": htmlmod.unescape(re.sub(r"\s+", " ", m.group(1))).strip(), "src": real + " (<title>)"})
    facts += jsonld_facts(htm, real)
    for href in re.findall(r'href\s*=\s*["\'](tel:|mailto:)([^"\']+)', htm, re.I):
        kind, val = href[0].lower(), urllib.parse.unquote(href[1]).split("?")[0].strip()
        facts.append({"field": "contact.phone" if kind == "tel:" else "contact.email", "value": val, "src": real + f" ({kind} link)"})
    for href in re.findall(r'href\s*=\s*["\'](https?://[^"\']+)', htm, re.I):
        if any(s in href for s in SOCIAL):
            facts.append({"field": "social", "value": href, "src": real})
    for a in re.findall(r"(?is)<address[^>]*>(.*?)</address>", htm):
        t = " ".join(strip_tags(a).split())
        if t:
            facts.append({"field": "contact.address", "value": t[:200], "src": real + " (<address>)"})
    text = strip_tags(htm)
    facts += text_contacts(text, real + " (văn bản trang)")
    if re.match(r"^https?://", real):
        facts.append({"field": "contact.web", "value": urllib.parse.urlparse(real).netloc, "src": real})
    logos = []
    for tag in re.findall(r"(?is)<img[^>]+>", htm):
        if re.search(r"logo", tag, re.I):
            m = re.search(r'src\s*=\s*["\']([^"\']+)', tag)
            if m:
                logos.append(urllib.parse.urljoin(real, htmlmod.unescape(m.group(1))))
    return {"colors": colors, "fonts": fonts, "facts": facts, "logoCandidates": logos, "pages": [real], "errors": errors}


# ---------------------------------------------------------------- PDF extraction
def pdf_extract(path, max_pages=60):
    """Brand guideline PDF → {"text", "colors", "fonts", "facts", "notes"} (pypdf; dự phòng: pdftotext)."""
    texts, content_colors, base_fonts, err = [], {}, {}, None
    try:
        import pypdf
        rd = pypdf.PdfReader(path)
        for pg in rd.pages[:max_pages]:
            try:
                texts.append(pg.extract_text() or "")
            except Exception as e:  # noqa: BLE001
                texts.append("")
                err = f"trích chữ lỗi: {e}"
            try:
                res = pg.get("/Resources") or {}
                res = res.get_object() if hasattr(res, "get_object") else res
                fd = res.get("/Font") or {}
                fd = fd.get_object() if hasattr(fd, "get_object") else fd
                for _k, ref in fd.items():
                    fo = ref.get_object()
                    bf = str(fo.get("/BaseFont", "")).lstrip("/")
                    if bf:
                        bf = re.sub(r"^[A-Z]{6}\+", "", bf)
                        base_fonts[bf] = base_fonts.get(bf, 0) + 1
            except Exception:  # noqa: BLE001
                pass
            try:
                cs = pg.get_contents()
                data = cs.get_data().decode("latin-1") if cs is not None else ""
                for m in re.finditer(r"(?<![\d.])(\d*\.?\d+)\s+(\d*\.?\d+)\s+(\d*\.?\d+)\s+(rg|RG)\b", data):
                    rgb = [float(m.group(i)) for i in (1, 2, 3)]
                    if all(0 <= v <= 1 for v in rgb):
                        hx = rgb_hex([v * 255 for v in rgb])
                        content_colors[hx] = content_colors.get(hx, 0) + 1
            except Exception:  # noqa: BLE001
                pass
    except ImportError:
        if shutil.which("pdftotext"):
            r = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True)
            texts = [r.stdout]
        else:
            raise SystemExit("LỖI: cần thư viện pypdf (bash scripts/setup.sh) hoặc lệnh pdftotext để đọc PDF")
    text = unicodedata.normalize("NFC", "\n".join(texts))
    src = f"pdf:{os.path.basename(path)}"
    colors = {}
    for ln in text.splitlines():
        for m in re.finditer(r"#([0-9A-Fa-f]{6})\b|\bHEX\s*:?\s*([0-9A-Fa-f]{6})\b", ln):
            hx = hexn(m.group(1) or m.group(2))
            e = colors.setdefault(hx, {"score": 0.0, "names": [], "props": set(), "src": src})
            e["score"] += 5
            e["names"].append(ln.strip()[:80])
        for m in re.finditer(r"\bRGB\s*:?\s*(\d{1,3})[\s,/]+(\d{1,3})[\s,/]+(\d{1,3})", ln, re.I):
            hx = rgb_hex([int(m.group(i)) for i in (1, 2, 3)])
            e = colors.setdefault(hx, {"score": 0.0, "names": [], "props": set(), "src": src})
            e["score"] += 5
            e["names"].append(ln.strip()[:80])
        for m in re.finditer(r"\bCMYK\s*:?\s*(\d{1,3})[\s,/%]+(\d{1,3})[\s,/%]+(\d{1,3})[\s,/%]+(\d{1,3})", ln, re.I):
            c, mg, y, k = (int(m.group(i)) / 100 for i in (1, 2, 3, 4))
            hx = rgb_hex([255 * (1 - c) * (1 - k), 255 * (1 - mg) * (1 - k), 255 * (1 - y) * (1 - k)])
            e = colors.setdefault(hx, {"score": 0.0, "names": [], "props": set(), "src": src + " (CMYK→RGB, xấp xỉ)"})
            e["score"] += 3
            e["names"].append(ln.strip()[:80])
    for hx, n in content_colors.items():
        e = colors.setdefault(hx, {"score": 0.0, "names": [], "props": set(), "src": src + " (màu vẽ trong trang)"})
        e["score"] += min(n, 5) * 0.5
    fonts = {}
    for bf, n in base_fonts.items():
        fam = split_font_name(bf)
        if fam.lower() not in GENERIC_FONTS:
            fonts[fam] = fonts.get(fam, 0) + n
    for ln in text.splitlines():
        m = re.search(r"(?i)(?:typeface|font|phông|kiểu chữ|font chữ)\s*(?:chính|phụ|primary|secondary|display|body|heading|tiêu đề|nội dung)?\s*[:\-–]\s*([A-Z][\w\s]{2,40})", ln)
        if m:
            fam = m.group(1).strip().split("  ")[0]
            fam = re.split(r"\s+(?:Regular|Bold|Medium|Light|Black|Semibold|SemiBold|ExtraBold|\d)", fam)[0].strip()
            if fam:
                fonts[fam] = fonts.get(fam, 0) + 5
    facts = text_contacts(text, src)
    notes = {"tone": [], "banned": [], "pantone": []}
    for ln in text.splitlines():
        low = ln.lower()
        if re.search(r"tone of voice|giọng văn|giọng điệu|văn phong", low):
            notes["tone"].append(ln.strip()[:200])
        if re.search(r"\b(do not|don't|never|avoid)\b|không (được )?(dùng|sử dụng|nói)|tránh dùng|cấm", low):
            notes["banned"].append(ln.strip()[:200])
        if "pantone" in low:
            notes["pantone"].append(ln.strip()[:120])
    return {"text": text, "colors": colors, "fonts": fonts, "facts": facts, "notes": notes, "error": err, "pages": len(texts)}


def split_font_name(bf):
    """'BeVietnamPro-Bold' → 'Be Vietnam Pro'; 'Montserrat-SemiBold' → 'Montserrat'."""
    fam = bf.split("-")[0].split(",")[0]
    fam = re.sub(r"(MT|PS)$", "", fam)
    fam = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", fam)
    return fam.strip()


# ---------------------------------------------------------------- knowledge base lookups
def csv_rows(name):
    p = os.path.join(C.ROOT, "data", name)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fold(s):
    s = unicodedata.normalize("NFD", str(s or "").lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]+", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def typography_matches(families):
    """Họ phông → các dòng typography.csv có họ đó (display hoặc body) và có hỗ trợ tiếng Việt đầy đủ."""
    out = []
    fams = {fold(f) for f in families}
    for r in csv_rows("typography.csv"):
        names = {fold(r.get("display_font")), fold(r.get("body_font"))}
        if names & fams:
            out.append({"id": r["id"], "display": r.get("display_font"), "body": r.get("body_font"),
                        "vietnamese": (r.get("vietnamese_support") or "").split("–")[0].strip(), "url": r.get("source", "")})
    return out


def bundled_fonts(extra_dirs=()):
    """Phông .ttf/.otf có sẵn trên máy mà cutkit được phép dùng: phông OFL đi kèm cutkit (brands/_demo*/fonts) + thư mục
    người dùng đưa (--fonts). → {fold(họ): [đường dẫn]}."""
    dirs = [os.path.join(C.ROOT, "brands", d, "fonts") for d in os.listdir(os.path.join(C.ROOT, "brands")) if d.startswith("_demo")]
    dirs += list(extra_dirs)
    out = {}
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.lower().endswith((".ttf", ".otf")):
                p = os.path.join(d, f)
                fam = font_family(p) or split_font_name(os.path.splitext(f)[0])
                out.setdefault(fold(fam), []).append(p)
    return out


def pick_weight_files(files):
    """Danh sách file của một họ → {display, displayBold, body, bodyBold?} theo tên file (Black/ExtraBold/Bold/Medium/Regular)."""
    def rank(f, words):
        b = os.path.basename(f).lower()
        for i, w in enumerate(words):
            if w in b:
                return i
        return len(words)
    var = [f for f in files if "[" in os.path.basename(f)]
    if var:
        return {"display": var[0], "displayBold": var[0], "body": var[0], "bodyBold": var[0]}
    heavy = sorted(files, key=lambda f: rank(f, ["black", "heavy", "extrabold", "bold"]))
    bold = sorted(files, key=lambda f: rank(f, ["extrabold", "bold", "semibold", "black"]))
    body = sorted(files, key=lambda f: rank(f, ["medium", "regular", "book", "light"]))
    return {"display": heavy[0], "displayBold": bold[0], "body": body[0]}


# ---------------------------------------------------------------- brand paths / load / save
def brand_dir(slug, for_write=False):
    h = os.path.join(C.BRANDS, slug)
    if for_write or os.path.isdir(h):
        return h
    r = os.path.join(C.ROOT, "brands", slug)
    return r if os.path.isdir(r) else h


def brand_file(slug, prefer_draft=False):
    d = brand_dir(slug)
    for name in (("brand.draft.json", "brand.json") if prefer_draft else ("brand.json", "brand.draft.json")):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return os.path.join(d, "brand.json")


def deep_merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def upgrade(b):
    """brand.json v1 → dạng v2 (trong bộ nhớ; giữ mọi khóa v1 mà mẫu dựng đang đọc)."""
    b = dict(b)
    if b.get("schema") == SCHEMA:
        return b
    b["schema"] = SCHEMA
    b.setdefault("status", "approved")       # brand.json cũ = đã dùng thật
    lg = {}
    if b.get("logo"):
        lg["primary"] = b["logo"]
    if b.get("logoMark"):
        lg["mark"] = b["logoMark"]
    b.setdefault("logos", lg)
    b.setdefault("palette", [{"hex": v, "role": k} for k, v in (b.get("colors") or {}).items()])
    return b


def load(path_or_slug, lang=None):
    """brand.json (đường dẫn hoặc slug) → dict v2, đã áp `variants.<lang>` nếu có."""
    p = path_or_slug if path_or_slug.endswith(".json") else brand_file(path_or_slug)
    b = upgrade(C.load_json(p))
    if lang and lang != "vi" and (b.get("variants") or {}).get(lang):
        b = deep_merge(b, b["variants"][lang])
    return b


def lang_brand_rel(slug, lang):
    """Đường dẫn plan.brand (tương đối HOME/gốc) cho ngôn ngữ: brand.<lang>.json nếu có, không thì brand.json."""
    d = brand_dir(slug)
    if lang and lang != "vi" and os.path.exists(os.path.join(d, f"brand.{lang}.json")):
        return f"brands/{slug}/brand.{lang}.json"
    return f"brands/{slug}/brand.json"


def write_lang_files(bdir, b):
    """variants.<lang> → brand.<lang>.json (bản đã gộp, mẫu dựng đọc trực tiếp)."""
    out = []
    for lang, ov in (b.get("variants") or {}).items():
        m = deep_merge({k: v for k, v in b.items() if k != "variants"}, ov)
        m["_generated"] = f"sinh từ brand.json variants.{lang} bởi scripts/brand.py – sửa brand.json rồi chạy lại approve"
        p = os.path.join(bdir, f"brand.{lang}.json")
        C.save_json(p, m)
        out.append(p)
    return out


def list_brands():
    seen, out = set(), []
    for base, kind in ((C.BRANDS, "client"), (os.path.join(C.ROOT, "brands"), "sample")):
        if not os.path.isdir(base):
            continue
        for slug in sorted(os.listdir(base)):
            d = os.path.join(base, slug)
            if slug in seen or not os.path.isdir(d):
                continue
            if kind == "sample" and not slug.startswith("_demo"):
                continue      # thương hiệu khách cũ nằm nhầm trong cutkit: không liệt kê, không đọc (DAT-02)
            files = [f for f in ("brand.json", "brand.draft.json") if os.path.exists(os.path.join(d, f))]
            if not files:
                continue
            seen.add(slug)
            b = upgrade(C.load_json(os.path.join(d, files[0]), {}))
            out.append({"slug": slug, "kind": kind, "name": b.get("name", ""), "schema": C.load_json(os.path.join(d, files[0])).get("schema", 1),
                        "status": "draft" if files[0] == "brand.draft.json" else b.get("status", "approved"),
                        "style": b.get("style", ""), "langs": ["vi"] + sorted(set(list((b.get("variants") or {}).keys()) +
                                                                                  [f[6:-5] for f in os.listdir(d) if re.match(r"brand\.[a-z]{2}\.json$", f)])),
                        "path": d})
    return out


# ---------------------------------------------------------------- palette proposal
def propose_colors(cands):
    """Ứng viên màu [{hex, score, names, src}] → vai trò đề xuất {role: (hex, nguồn)} + ghi chú điều chỉnh."""
    notes = []
    cands = [c for c in cands if c.get("hex")]
    chrom = [c for c in cands if chroma(c["hex"]) > 0.18 and 0.02 < lum(c["hex"]) < 0.8]
    picked = {}

    def by_hint(role):
        for c in sorted(cands, key=lambda c: -c["score"]):
            if any(role_hint(n) == role for n in c.get("names", [])):
                return c
        return None
    p = by_hint("primary") if by_hint("primary") and by_hint("primary") in chrom else None
    p = p or (sorted(chrom, key=lambda c: -c["score"])[0] if chrom else None)
    if p:
        picked["primary"] = (p["hex"], p["src"] + (f" ({', '.join(p['names'][:2])})" if p.get("names") else ""))
    sec = by_hint("secondary")
    if not sec or (p and sec["hex"] == p["hex"]):
        sec = None
        for c in sorted(cands, key=lambda c: -c["score"]):
            if p and c["hex"] == p["hex"]:
                continue
            if 0.02 < lum(c["hex"]) < 0.85 and (not p or abs(hsv(c["hex"])[0] - hsv(p["hex"])[0]) > 20 or chroma(c["hex"]) < 0.12):
                sec = c
                break
    if sec:
        picked["secondary"] = (sec["hex"], sec["src"])
    darks = sorted([c for c in cands if lum(c["hex"]) < 0.03], key=lambda c: (-c["score"]))
    if darks:
        picked["dark"] = (darks[0]["hex"], darks[0]["src"])
    elif p:
        picked["dark"] = (darken_to(shade(p["hex"], 0.25), 15, "#ffffff"), "suy ra: màu chính làm tối (đề xuất)")
    lights = sorted([c for c in cands if lum(c["hex"]) > 0.85], key=lambda c: -c["score"])
    if lights:
        picked["paper"] = (lights[0]["hex"], lights[0]["src"])
    texts = sorted([c for c in cands if lum(c["hex"]) < 0.06 and chroma(c["hex"]) < 0.2], key=lambda c: -c["score"])
    if texts:
        picked["textDark"] = (texts[0]["hex"], texts[0]["src"])
    defaults = {"primary": "#3a5a78", "secondary": "#64748b", "ink": "#ffffff", "paper": "#f5f5f3", "dark": "#14181d", "textDark": "#1c2228"}
    for r in ROLES:
        if r not in picked:
            picked[r] = (defaults[r], "mặc định trung tính của cutkit (chưa có trong nguồn)")
    # VIS-07: các cặp bắt buộc phải đạt ≥ 4,5:1 – nếu không, làm tối dark/textDark (ghi lại)
    for fg, bg in (("ink", "dark"), ("textDark", "paper")):
        if cr(picked[fg][0], picked[bg][0]) < CT.TARGET:
            role = bg if fg == "ink" else fg
            old = picked[role][0]
            other = picked[fg][0] if role == bg else picked[bg][0]
            new = darken_to(old, CT.TARGET, other)
            picked[role] = (new, picked[role][1] + f"; làm tối từ {old} để {fg}/{bg} ≥ 4,5:1 (VIS-07)")
            notes.append(f"{role}: {old} → {new} để đạt tương phản {fg}/{bg}")
    return picked, notes


# ---------------------------------------------------------------- draft builders
def empty_brand(slug, name=None):
    return {
        "schema": SCHEMA, "slug": slug, "status": "draft",
        "name": name or PH.format("TÊN THƯƠNG HIỆU"),
        "colors": {}, "palette": [], "fonts": {}, "fontFamilies": {},
        "logo": None, "logoMark": None, "logos": {},
        "style": None, "typography": None, "industries": [],
        "voice": {"vi": dict(DEFAULT_VOICE["vi"])},
        "music": {"mood": None}, "captions": {"style": None},
        "tone": {"summary": "", "notes": []},
        "wording": {"prefer": [], "banned": [], "bannedClaims": []},
        "contact": {}, "contactLabels": ["ĐỊA CHỈ", "HOTLINE", "EMAIL"],
        "cta": PH.format("LỜI KÊU GỌI"), "tagline": "",
        "endcard": {"look": "brand", "showContact": True},
        "legal": "",
        "variants": {},
        "sources": {},
    }


def set_fonts(b, bdir, families, extra_dirs=(), report=None):
    """Chọn file phông cho brand: họ tìm thấy trong nguồn + có file trên máy (phông OFL của cutkit / --fonts) + đủ dấu
    tiếng Việt → chép vào brands/<slug>/fonts/. Không thấy file → dùng Be Vietnam Pro (mặc định) và ghi lý do."""
    report = report if report is not None else []
    avail = bundled_fonts(extra_dirs)
    os.makedirs(os.path.join(bdir, "fonts"), exist_ok=True)
    chosen = []
    for fam in families:
        files = avail.get(fold(fam))
        if not files:
            report.append(f"phông «{fam}»: chưa có file .ttf/.otf trên máy – xin file của khách (bản có dấu tiếng Việt) "
                          f"hoặc chọn phông tương đương trong data/typography.csv")
            continue
        okf = [f for f in files if vi_coverage(f)["ok"]]
        if not okf:
            miss = vi_coverage(files[0])["missing"]
            report.append(f"phông «{fam}»: THIẾU dấu tiếng Việt ({''.join(miss[:12])}…) – không dùng (VIS-05)")
            continue
        chosen.append((fam, okf))
        if len(chosen) == 2:
            break
    fonts, fams = {}, {}
    if chosen:
        disp = pick_weight_files(chosen[0][1])
        fonts.update({k: v for k, v in disp.items() if k in ("display", "displayBold")})
        fams["display"] = chosen[0][0]
        body_src = pick_weight_files(chosen[1][1]) if len(chosen) > 1 else disp
        fonts["body"] = body_src["body"]
        if len(chosen) > 1 and body_src.get("bodyBold"):
            fonts["bodyBold"] = body_src["bodyBold"]
        fams["body"] = chosen[1][0] if len(chosen) > 1 else chosen[0][0]
        src = "phông tìm thấy trong nguồn + có file trên máy, đủ dấu tiếng Việt"
    else:
        fonts = {k: os.path.join(DEFAULT_FONT_DIR, v) for k, v in DEFAULT_FONTS.items()}
        fams = {"display": "Be Vietnam Pro", "body": "Be Vietnam Pro"}
        src = "mặc định Be Vietnam Pro (chưa có phông khách dùng được)"
    rel = {}
    for k, p in fonts.items():
        dst = os.path.join(bdir, "fonts", os.path.basename(p))
        if os.path.abspath(p) != os.path.abspath(dst):
            shutil.copy2(p, dst)
            lic = [f for f in os.listdir(os.path.dirname(p)) if re.match(r"(OFL|LICENSE)", f, re.I)]
            for lf in lic:
                if not os.path.exists(os.path.join(bdir, "fonts", lf)):
                    shutil.copy2(os.path.join(os.path.dirname(p), lf), os.path.join(bdir, "fonts", lf))
        rel[k] = "fonts/" + os.path.basename(p)
    b["fonts"], b["fontFamilies"] = rel, fams
    b["sources"]["fonts"] = src
    return report


def add_fact(facts_by_field, f):
    lst = facts_by_field.setdefault(f["field"], [])
    norm = re.sub(r"\W+", "", f["value"].lower())
    if not any(re.sub(r"\W+", "", x["value"].lower()) == norm for x in lst):
        lst.append(f)


def short_src(s):
    """'file:///…/style.css <style>' → 'style.css <style>' (báo cáo dễ đọc; URL web giữ nguyên)."""
    return re.sub(r"file://\S*/", "", str(s))


def import_brand(slug, logo=None, url=None, pdf=None, name=None, font_dirs=(), out_dir=None, industry=None):
    """Nhập từ logo/web/PDF → (brand nháp, báo cáo Markdown). Ghi vào brands/<slug>/brand.draft.json + import-report.md."""
    bdir = out_dir or brand_dir(slug, for_write=True)
    os.makedirs(bdir, exist_ok=True)
    b = empty_brand(slug, name)
    if name:
        b["sources"]["name"] = "người dùng nhập (--name)"
    rep = [f"# Nhập thương hiệu «{slug}» – BẢN NHÁP chờ duyệt", "",
           "> Mọi giá trị dưới đây lấy từ nguồn người dùng đưa (cột Nguồn). Vai trò màu là ĐỀ XUẤT. "
           "Không có trong nguồn = để trống/‹…› – hỏi người dùng, không tự điền (DAT-01).", ""]
    cands, facts, families, notes, issues = {}, {}, {}, {"tone": [], "banned": [], "pantone": []}, []

    def add_colors(d, bonus=1.0):
        for hx, e in d.items():
            c = cands.setdefault(hx, {"hex": hx, "score": 0.0, "names": [], "src": "", "srcs": []})
            c["score"] += e["score"] * bonus
            c["names"] += [n for n in e.get("names", []) if n not in c["names"]]
            if short_src(e["src"]) not in c["srcs"]:
                c["srcs"].append(short_src(e["src"]))
            c["src"] = " + ".join(c["srcs"][:3])

    # --- 1. logo
    if logo:
        if not os.path.exists(logo):
            C.die(f"không thấy logo {logo}")
        ext = os.path.splitext(logo)[1].lower()
        if ext == ".svg":
            issues.append("logo .svg: chưa đọc được màu từ SVG – xuất PNG nền trong suốt (≥ 1000 px) rồi chạy lại")
            shutil.copy2(logo, os.path.join(bdir, "logo.source.svg"))
        else:
            from PIL import Image
            im = Image.open(logo)
            dst = os.path.join(bdir, "logo.png")
            if os.path.abspath(logo) != os.path.abspath(dst):
                im.convert("RGBA").save(dst)
            b["logo"] = "logo.png"
            b["logos"]["primary"] = "logo.png"
            info = logo_info(dst)
            pal = logo_palette(dst)
            for c in pal:
                add_colors({c["hex"]: {"score": 10 * c["share"], "names": [f"logo {round(c['share'] * 100)}%"], "src": "logo (k-means điểm ảnh)"}}, 1.0)
            rep += ["## Logo", "", f"- {os.path.basename(logo)} → logo.png · {info['w']}×{info['h']} px · "
                    + ("nền trong suốt" if info["transparent"] else "KHÔNG trong suốt" + (f" (nền {info['bg']})" if info["bg"] else "")),
                    "- màu đo được (k-means): " + ", ".join(f"`{c['hex']}` {round(c['share'] * 100)}%" for c in pal), ""]
            if info["transparent"]:
                make_mono_logo(dst, os.path.join(bdir, "logo-on-dark.png"), "#ffffff")
                b["logos"]["onDark"] = "logo-on-dark.png"
                b["sources"]["logos.onDark"] = "sinh tự động: logo một màu trắng (giữ alpha) – ĐỀ XUẤT, khách duyệt"
            else:
                issues.append("logo không trong suốt – xin bản PNG nền trong suốt (khung kết nền tối sẽ hiện ô nền)")
    # --- 2. web
    site = None
    if url:
        try:
            site = html_extract(url)
        except Exception as e:  # noqa: BLE001
            issues.append(f"không đọc được trang {url}: {e}")
        if site:
            add_colors({hx: e for hx, e in site["colors"].items()}, 1.0)
            for f, n in site["fonts"].items():
                families[f] = families.get(f, 0) + n
            for f in site["facts"]:
                add_fact(facts, f)
            issues += site["errors"]
            if not logo and site["logoCandidates"]:
                rep += [f"- logo trên trang (chưa tải – đưa file vào --logo nếu đúng): {site['logoCandidates'][0]}", ""]
    # --- 3. PDF
    if pdf:
        if not os.path.exists(pdf):
            C.die(f"không thấy PDF {pdf}")
        g = pdf_extract(pdf)
        add_colors(g["colors"], 1.5)          # hướng dẫn thương hiệu ghi mã màu = nguồn mạnh nhất
        for f, n in g["fonts"].items():
            families[f] = families.get(f, 0) + n * 2
        for f in g["facts"]:
            add_fact(facts, f)
        for k in notes:
            notes[k] += g["notes"][k]
        if g.get("error"):
            issues.append(g["error"])
        rep += ["## PDF", "", f"- {os.path.basename(pdf)}: {g['pages']} trang, {len(g['text'])} ký tự chữ", ""]
    # --- màu
    picked, cnotes = propose_colors(list(cands.values()))
    b["colors"] = {r: picked[r][0] for r in ROLES}
    b["palette"] = [{"hex": c["hex"], "score": round(c["score"], 2), "src": c["src"], "names": c["names"][:3],
                     "role": next((r for r in ROLES if picked[r][0] == c["hex"]), None)}
                    for c in sorted(cands.values(), key=lambda c: -c["score"])[:12]]
    for r in ROLES:
        b["sources"][f"colors.{r}"] = picked[r][1]
    rep += ["## Màu (đề xuất vai trò)", "", "| Vai trò | Màu | Nguồn |", "|---|---|---|"]
    rep += [f"| {r} | `{picked[r][0]}` | {picked[r][1]} |" for r in ROLES]
    rep += [""] + [f"- điều chỉnh: {n}" for n in cnotes] + [""]
    if b["palette"]:
        rep += ["Ứng viên khác: " + (", ".join(f"`{c['hex']}`" for c in b["palette"] if not c["role"]) or "—"), ""]
    # --- phông
    fam_sorted = [f for f, _ in sorted(families.items(), key=lambda x: -x[1])]
    freport = set_fonts(b, bdir, fam_sorted, font_dirs)
    tm = typography_matches(fam_sorted)
    if tm:
        b["typography"] = tm[0]["id"]
        b["sources"]["typography"] = f"họ phông «{tm[0]['display']}/{tm[0]['body']}» khớp data/typography.csv"
    rep += ["## Phông", "", "- tìm thấy trong nguồn: " + (", ".join(f"{f} ({families[f]})" for f in fam_sorted[:8]) or "—"),
            f"- dùng: {b['fontFamilies'].get('display')} / {b['fontFamilies'].get('body')} – {b['sources']['fonts']}"]
    rep += [f"- {x}" for x in freport]
    if tm:
        rep.append("- khớp data/typography.csv: " + ", ".join(f"`{t['id']}` ({t['vietnamese']})" for t in tm[:3]))
    rep.append("")
    # --- tên, liên hệ (chỉ sự thật có trong nguồn)
    if not name:
        nm = (facts.get("name") or [None])[0]
        if nm:
            b["name"] = nm["value"]
            b["sources"]["name"] = nm["src"]
    contact = {}
    for field in ("contact.phone", "contact.email", "contact.address", "contact.web"):
        lst = facts.get(field) or []
        if lst:
            key = field.split(".")[1]
            contact[key] = lst[0]["value"]
            b["sources"][field] = short_src(lst[0]["src"])
    if contact:
        b["contact"] = contact
        nm = b["name"] if not b["name"].startswith("‹") else ""
        if nm:
            b["contact"]["company"] = nm.upper()
            b["sources"]["contact.company"] = b["sources"].get("name", "")
    tg = (facts.get("tagline") or [None])[0]
    if tg:
        b["tagline"] = tg["value"]
        b["sources"]["tagline"] = tg["src"]
    soc = [f["value"] for f in facts.get("social", [])]
    if soc:
        b["contact"]["social"] = soc[:6]
    if industry:
        b["industries"] = [industry]
    rep += ["## Tên & liên hệ (chỉ những gì CÓ trong nguồn)", "", "| Trường | Giá trị | Nguồn |", "|---|---|---|"]
    for field, lst in sorted(facts.items()):
        for f in lst[:4]:
            rep.append(f"| {field} | {f['value']} | {short_src(f['src'])} |")
    if not facts:
        rep.append("| — | (không tìm thấy) | — |")
    rep.append("")
    if notes["tone"] or notes["banned"] or notes["pantone"]:
        rep += ["## Ghi chú từ PDF (chưa đưa vào brand – hỏi người dùng)", ""]
        rep += [f"- giọng văn: {x}" for x in notes["tone"][:5]]
        rep += [f"- có thể là từ/cách nói cần tránh: {x}" for x in notes["banned"][:8]]
        rep += [f"- Pantone: {x}" for x in notes["pantone"][:5]]
        rep.append("")
        b["_importNotes"] = notes
    # --- câu hỏi còn lại
    qs = []
    if b["name"].startswith("‹"):
        qs.append("Tên thương hiệu viết chính xác là gì?")
    for k in ("phone", "email", "address"):
        if not b["contact"].get(k):
            qs.append(f"Liên hệ – {k}: khách có muốn hiện trên khung kết không? Giá trị chính xác?")
    qs += ["Duyệt vai trò màu ở bảng trên (màu chính / phụ / nền tối / nền giấy)?",
           "Lời kêu gọi (CTA) trên khung kết?", "Giọng văn (trang trọng / thân thiện / năng động / sang trọng)? Từ ngữ cấm?",
           "Phong cách hình (data/styles.csv) – chạy `brand.py new <slug>` để có lựa chọn trắc nghiệm.",
           "Giọng đọc mặc định: Tùng Đặng (nam, trầm) – giữ hay đổi?"]
    rep += ["## Cần hỏi người dùng (một câu trắc nghiệm gộp)", ""] + [f"{i + 1}. {q}" for i, q in enumerate(qs)] + [""]
    if issues:
        rep += ["## Vấn đề", ""] + [f"- {x}" for x in issues] + [""]
    rep += ["Tiếp: sửa `brand.draft.json` theo câu trả lời → `brand.py check <slug>` → `brand.py card <slug>` → "
            "`brand.py approve <slug>`.", ""]
    C.save_json(os.path.join(bdir, "brand.draft.json"), b)
    with open(os.path.join(bdir, "import-report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep))
    return b, "\n".join(rep)


# ---------------------------------------------------------------- Q&A (no documents)
PRESET_PALETTES = {   # bảng màu trung tính tự đặt (không lấy từ khách nào – VIS-08)
    "navy-trust": {"label": "Xanh than – tin cậy", "primary": "#1f4e79", "secondary": "#64748b", "dark": "#111827", "paper": "#f5f5f3"},
    "bronze-premium": {"label": "Đồng ấm – sang trọng", "primary": "#7a5b3a", "secondary": "#a89279", "dark": "#1d1c1a", "paper": "#f3eee6"},
    "green-fresh": {"label": "Xanh lá – tươi, tự nhiên", "primary": "#2f7d4f", "secondary": "#8aa38f", "dark": "#13201a", "paper": "#f4f6f2"},
    "orange-energy": {"label": "Cam đất – năng động", "primary": "#b4471c", "secondary": "#57534e", "dark": "#1c1917", "paper": "#faf7f2"},
}
TONES = {"formal": "Trang trọng, đáng tin – câu ngắn, số liệu thật, không phóng đại",
         "friendly": "Thân thiện, gần gũi – xưng hô «bạn», câu nói thường ngày",
         "energetic": "Năng động, trẻ trung – động từ mạnh, nhịp nhanh, ít tính từ",
         "luxury": "Sang trọng, tiết chế – ít chữ, nhiều khoảng lặng, không khuyến mãi ồn ào"}
CTAS = ["LIÊN HỆ NGAY", "ĐẶT LỊCH TƯ VẤN", "ĐĂNG KÝ NGAY", "NHẮN TIN ĐỂ ĐƯỢC TƯ VẤN"]


def qa_spec(slug, industry=None):
    """Bộ câu hỏi từng bước (trắc nghiệm) cho agent hỏi khi khách KHÔNG có tài liệu. Agent ghi câu trả lời vào answers.json."""
    inds = C.load_json(os.path.join(C.ROOT, "catalog", "industries.json"), {"industries": []})["industries"]
    styles = csv_rows("styles.csv")

    def style_opts(ind):
        rec = [r.get("style") for i in inds if i["id"] == ind for r in i["recipes"] if r.get("style")]
        pool = [s for s in styles if s["id"] in rec] + [s for s in styles if ind and ind in (s.get("best_for") or "").split(";")
                                                         and s["id"] not in rec]
        pool = pool or [s for s in styles if s["id"] in ("cinematic-documentary", "corporate-solid", "luxury-calm", "social-energetic")]
        return [{"value": s["id"], "label": s.get("name_vi") or s["name"], "hint": s.get("mood", "")} for s in pool[:4]]
    typo = [r for r in csv_rows("typography.csv") if (r.get("vietnamese_support") or "").startswith("full")]
    have = set(bundled_fonts().keys())
    music = [r for r in csv_rows("music.csv") if r.get("kind") == "mood"]
    caps = [r for r in csv_rows("captions.csv") if r.get("kind") == "style"]
    q = [
        {"id": "name", "ask": "Tên thương hiệu viết chính xác (có dấu)?", "type": "text", "required": True},
        {"id": "industry", "ask": "Ngành của khách?", "type": "choice",
         "options": [{"value": i["id"], "label": i["name"]["vi"]} for i in inds] + [{"value": "", "label": "Khác"}]},
        {"id": "style", "ask": "Phong cách hình mặc định cho mọi video của khách?", "type": "choice", "dependsOn": "industry",
         "options": style_opts(industry) if industry else "brand.py new <slug> --industry <id> để có lựa chọn theo ngành",
         "extra": [{"value": "", "label": "Để Cutkit chọn theo từng đề bài"}]},
        {"id": "logo", "ask": "Khách có file logo không? (PNG nền trong suốt tốt nhất)", "type": "choice",
         "options": [{"value": "file", "label": "Có – gửi file (rồi chạy brand.py import --logo)"},
                     {"value": "none", "label": "Chưa có – khung kết chỉ dùng tên chữ"}]},
        {"id": "palette", "ask": "Màu thương hiệu?", "type": "choice",
         "options": [{"value": "logo", "label": "Lấy từ logo"}, {"value": "hex", "label": "Khách có mã màu (nhập #hex)"}] +
                    [{"value": f"preset:{k}", "label": v["label"], "hint": v["primary"]} for k, v in PRESET_PALETTES.items()]},
        {"id": "typography", "ask": "Phông chữ (đều có đủ dấu tiếng Việt)?", "type": "choice",
         "options": [{"value": r["id"], "label": f"{r['display_font']} + {r['body_font']}",
                      "hint": ("có sẵn" if fold(r["display_font"]) in have and fold(r["body_font"]) in have else "cần tải file từ Google Fonts")}
                     for r in typo[:6]] + [{"value": "custom", "label": "Phông riêng của khách (gửi file .ttf/.otf)"}]},
        {"id": "voice", "ask": "Giọng đọc tiếng Việt mặc định?", "type": "choice",
         "options": [{"value": DEFAULT_VOICE["vi"]["voiceId"], "label": "Tùng Đặng – nam, trầm (mặc định)"},
                     {"value": "other", "label": "Nghe thử giọng khác (voice.py --list-voices)"}]},
        {"id": "voiceSpeed", "ask": "Tốc độ đọc?", "type": "choice",
         "options": [{"value": 0.95, "label": "Chậm rãi"}, {"value": 1.0, "label": "Bình thường"}, {"value": 1.08, "label": "Nhanh"}]},
        {"id": "music", "ask": "Không khí nhạc nền mặc định?", "type": "choice",
         "options": [{"value": r["id"], "label": r.get("name_vi") or r["name"]} for r in music[:6]]},
        {"id": "captions", "ask": "Kiểu phụ đề?", "type": "choice",
         "options": [{"value": r["id"], "label": r.get("name_vi") or r["name"]} for r in caps[:6]]},
        {"id": "tone", "ask": "Giọng văn của lời dẫn?", "type": "choice",
         "options": [{"value": k, "label": v} for k, v in TONES.items()] + [{"value": "custom", "label": "Khác (mô tả)"}]},
        {"id": "banned", "ask": "Có từ/cam kết nào KHÔNG được nói (vd «rẻ nhất», «số 1», «cam kết 100%»)?", "type": "list", "required": False},
        {"id": "contact", "ask": "Liên hệ hiện trên khung kết – chỉ ghi đúng những gì khách đưa (không tự điền)", "type": "object",
         "fields": ["company", "phone", "email", "address", "web"], "required": False},
        {"id": "cta", "ask": "Lời kêu gọi mặc định?", "type": "choice", "options": [{"value": c, "label": c} for c in CTAS] +
         [{"value": "custom", "label": "Khác (nhập)"}]},
        {"id": "endcard", "ask": "Khung kết?", "type": "choice",
         "options": [{"value": "brand", "label": "Nền sáng, tên thương hiệu lớn"}, {"value": "cta", "label": "Nền tối, lời kêu gọi + số điện thoại"}]},
        {"id": "legal", "ask": "Dòng pháp lý bắt buộc (nếu có, vd số giấy phép)?", "type": "text", "required": False},
        {"id": "en", "ask": "Có làm video tiếng Anh cho khách này không?", "type": "choice",
         "options": [{"value": "no", "label": "Không"}, {"value": "yes", "label": "Có – hỏi thêm tên/CTA/khẩu hiệu tiếng Anh"}],
         "followUp": ["en.name", "en.cta", "en.tagline"]},
    ]
    return {"slug": slug, "how": "Hỏi lần lượt (AskUserQuestion / danh sách đánh số), tối đa 4 câu mỗi lượt; ghi câu trả lời vào "
                                  "answers.json {id: value}; rồi `brand.py new <slug> --answers answers.json`. "
                                  "Không tự trả lời thay khách (DAT-01).", "questions": q}


def qa_markdown(spec):
    o = [f"# Tạo thương hiệu «{spec['slug']}» – hỏi từng bước", "", spec["how"], ""]
    for i, q in enumerate(spec["questions"], 1):
        o.append(f"**{i}. {q['ask']}**" + ("" if q.get("required", True) else " _(không bắt buộc)_") + f"  `{q['id']}`")
        opts = q.get("options")
        if isinstance(opts, list):
            for k, op in enumerate(opts + q.get("extra", []), 1):
                o.append(f"   {k}) {op['label']}" + (f" – {op['hint']}" if op.get("hint") else "") + (f"  `{op['value']}`" if op.get("value") not in (None, "") else ""))
        elif isinstance(opts, str):
            o.append(f"   ({opts})")
        o.append("")
    return "\n".join(o)


MERGE_KEYS = ("name", "industry", "style", "voice", "voiceSpeed", "music", "captions", "tone", "toneNotes", "banned", "bannedClaims",
              "contact", "cta", "tagline", "endcard", "legal", "enVariant")


def merge_answers(b, ans):
    """Câu trả lời Q&A → ghi lên một bản nháp có sẵn (vd sau `import`): chỉ những khóa người dùng đã trả lời."""
    tmp = brand_from_answers(b.get("slug", "tmp"), {k: v for k, v in ans.items() if k in MERGE_KEYS}, dry=True)
    b = dict(b)
    for k in ans:
        if k not in MERGE_KEYS:
            continue
        if k in ("voice", "voiceSpeed"):
            b["voice"] = deep_merge(b.get("voice") or {}, tmp["voice"])
        elif k in ("tone", "toneNotes"):
            b["tone"] = tmp["tone"]
        elif k in ("banned", "bannedClaims"):
            b["wording"] = deep_merge(b.get("wording") or {}, {k: tmp["wording"][k]})
        elif k == "contact":
            b["contact"] = dict(b.get("contact") or {}, **tmp["contact"])
        elif k == "industry":
            b["industries"] = tmp["industries"]
        elif k == "music":
            b["music"] = tmp["music"]
        elif k == "captions":
            b["captions"] = tmp["captions"]
        elif k == "endcard":
            b["endcard"] = tmp["endcard"]
        elif k == "enVariant":
            b["variants"] = deep_merge(b.get("variants") or {}, tmp["variants"])
        else:
            b[k] = tmp[k]
        b.setdefault("sources", {})[k] = "câu trả lời của người dùng (Q&A)"
    return b


def brand_from_answers(slug, ans, out_dir=None, dry=False):
    bdir = out_dir or brand_dir(slug, for_write=True)
    if not dry:
        os.makedirs(bdir, exist_ok=True)
    b = empty_brand(slug, ans.get("name"))
    b["sources"] = {k: "câu trả lời của người dùng (Q&A)" for k in ans}
    if ans.get("industry"):
        b["industries"] = [ans["industry"]]
    if ans.get("style"):
        b["style"] = ans["style"]
    pal = ans.get("palette") or "preset:navy-trust"
    colors = {}
    if isinstance(pal, dict):
        colors = {k: hexn(v) for k, v in pal.items() if hexn(v)}
    elif str(pal).startswith("preset:"):
        pr = PRESET_PALETTES.get(pal.split(":", 1)[1]) or PRESET_PALETTES["navy-trust"]
        colors = {k: v for k, v in pr.items() if k != "label"}
        b["sources"]["colors"] = f"bảng màu mẫu {pal} (khách chọn)"
    cands = [{"hex": v, "score": 10 - i, "names": [f"--{k}"], "src": "câu trả lời"} for i, (k, v) in enumerate(colors.items())]
    if pal == "logo" and ans.get("logo") and os.path.exists(ans["logo"]):
        cands = [{"hex": c["hex"], "score": 10 * c["share"], "names": [], "src": "logo (k-means điểm ảnh)"} for c in logo_palette(ans["logo"])]
        b["sources"]["colors"] = "đo từ logo (k-means) – vai trò là đề xuất"
    picked, _ = propose_colors(cands)
    b["colors"] = {r: colors.get(r) or picked[r][0] for r in ROLES}
    for fg, bg in (("ink", "dark"), ("textDark", "paper")):
        if cr(b["colors"][fg], b["colors"][bg]) < CT.TARGET:
            role = bg if fg == "ink" else fg
            b["colors"][role] = darken_to(b["colors"][role], CT.TARGET, b["colors"][fg if role == bg else bg])
    b["palette"] = [{"hex": v, "role": k} for k, v in b["colors"].items()]
    fams = []
    if ans.get("typography") and ans["typography"] != "custom":
        row = next((r for r in csv_rows("typography.csv") if r["id"] == ans["typography"]), None)
        if row:
            b["typography"] = row["id"]
            fams = [row["display_font"], row["body_font"]]
    if not dry:
        rep = set_fonts(b, bdir, fams, ans.get("fontDirs") or ())
        if rep:
            b["_fontNotes"] = rep
    v = ans.get("voice")
    if v and v != "other":
        b["voice"]["vi"] = {"voiceId": v, "name": ans.get("voiceName", ""), "speed": float(ans.get("voiceSpeed") or 1.0)}
    elif ans.get("voiceSpeed"):
        b["voice"]["vi"]["speed"] = float(ans["voiceSpeed"])
    b["music"]["mood"] = ans.get("music")
    b["captions"]["style"] = ans.get("captions")
    t = ans.get("tone")
    b["tone"] = {"summary": TONES.get(t, t or ""), "notes": ans.get("toneNotes") or []}
    b["wording"]["banned"] = list(ans.get("banned") or [])
    b["wording"]["bannedClaims"] = list(ans.get("bannedClaims") or [])
    b["contact"] = {k: v for k, v in (ans.get("contact") or {}).items() if v}
    if ans.get("cta"):
        b["cta"] = ans["cta"]
    if ans.get("tagline"):
        b["tagline"] = ans["tagline"]
    if ans.get("endcard") in ("brand", "cta"):
        b["endcard"]["look"] = ans["endcard"]
    b["legal"] = ans.get("legal") or ""
    en = ans.get("enVariant") or {}
    if en:
        b["variants"]["en"] = {k: v for k, v in {"name": en.get("name"), "cta": en.get("cta"), "tagline": en.get("tagline"),
                                                 "contactLabels": ["ADDRESS", "PHONE", "EMAIL"],
                                                 "voice": {"en": dict(DEFAULT_VOICE["en"])}}.items() if v}
    if dry:
        return b
    if ans.get("logo") and os.path.exists(ans["logo"]):
        from PIL import Image
        Image.open(ans["logo"]).convert("RGBA").save(os.path.join(bdir, "logo.png"))
        b["logo"] = "logo.png"
        b["logos"]["primary"] = "logo.png"
        if logo_info(os.path.join(bdir, "logo.png"))["transparent"]:
            make_mono_logo(os.path.join(bdir, "logo.png"), os.path.join(bdir, "logo-on-dark.png"))
            b["logos"]["onDark"] = "logo-on-dark.png"
    C.save_json(os.path.join(bdir, "brand.draft.json"), b)
    return b


# ---------------------------------------------------------------- check
def check_brand(b, bdir, strict=False):
    """→ {"errors": [...], "warnings": [...], "pairs": [...], "fonts": {...}, "logo": {...}}.
    strict = brand sắp duyệt/dùng thật: chữ ‹…› còn sót là lỗi."""
    E, W = [], []
    b = upgrade(b)
    for k in ("name", "colors", "fonts", "cta"):
        if not b.get(k):
            E.append(f"thiếu «{k}»")
    col = b.get("colors") or {}
    for r in ROLES:
        if r not in col:
            (E if r in ("ink", "paper", "dark", "textDark", "primary") else W).append(f"colors thiếu «{r}»")
        elif not hexn(col[r]):
            E.append(f"colors.{r} «{col[r]}» không phải mã #rrggbb")
    pairs = []
    for fg, bg, must, what in TEXT_PAIRS:
        if hexn(col.get(fg)) and hexn(col.get(bg)):
            r = round(cr(col[fg], col[bg]), 2)
            ok = r >= CT.AA
            pairs.append({"fg": fg, "bg": bg, "ratio": r, "ok": ok, "required": must, "what": what})
            if not ok:
                (E if must else W).append(f"VIS-07: {fg} {col[fg]} trên {bg} {col[bg]} = {r}:1 < 4,5:1 ({what})"
                                          + ("" if must else " – mẫu sẽ thay bằng màu chữ"))
    fonts = {}
    for k, p in (b.get("fonts") or {}).items():
        fp = os.path.join(bdir, p)
        if not os.path.exists(fp):
            E.append(f"phông {k}: không thấy file {p}")
            continue
        cov = vi_coverage(fp)
        fonts[k] = {"file": p, "family": cov["family"], "ok": cov["ok"], "missing": "".join(cov["missing"][:20]), "error": cov["error"]}
        if cov["error"]:
            E.append(f"phông {k} ({p}): {cov['error']}")
        elif not cov["ok"]:
            E.append(f"VIS-05: phông {k} ({cov['family'] or p}) thiếu {len(cov['missing'])} chữ tiếng Việt: {''.join(cov['missing'][:16])}")
    for k in ("display", "body"):
        if k not in (b.get("fonts") or {}):
            E.append(f"fonts thiếu «{k}»")
    logo = {}
    lp = b.get("logo")
    if not lp:
        W.append("chưa có logo – khung kết chỉ hiện tên chữ")
    elif not os.path.exists(os.path.join(bdir, lp)):
        E.append(f"logo không tồn tại ({lp})")
    else:
        try:
            li = logo_info(os.path.join(bdir, lp))
        except Exception as e:  # noqa: BLE001
            E.append(f"logo {lp} không mở được: {e}")
            li = None
        if li:
            logo = {k: li[k] for k in ("w", "h", "transparent", "bg")}
            if not li["transparent"]:
                W.append(f"logo {lp} không có nền trong suốt – trên nền tối/giấy sẽ hiện ô nền")
            if max(li["w"], li["h"]) < 600:
                W.append(f"logo {lp} nhỏ ({li['w']}×{li['h']} px) – nên ≥ 1000 px cạnh dài để nét trên 1080p")
            if li["lumQ"] and hexn(col.get("paper")) and hexn(col.get("dark")):
                lo, hi = li["lumQ"]
                on_paper = CT.ratio(lo, lum(col["paper"]))
                on_dark = CT.ratio(hi, lum(col["dark"]))
                logo.update({"onPaper": round(on_paper, 2), "onDark": round(on_dark, 2)})
                if on_paper < 3:
                    W.append(f"logo mờ trên nền giấy {col['paper']} ({on_paper:.1f}:1 < 3:1) – dùng khung kết nền tối hoặc logos.onLight")
                if on_dark < 3 and not (b.get("logos") or {}).get("onDark"):
                    W.append(f"logo mờ trên nền tối {col['dark']} ({on_dark:.1f}:1 < 3:1) – cần logos.onDark (bản sáng)")
    for key, p in (b.get("logos") or {}).items():
        if p and not os.path.exists(os.path.join(bdir, p)):
            E.append(f"logos.{key}: không thấy file {p}")
    ids = {"style": ("styles.csv", b.get("style")), "typography": ("typography.csv", b.get("typography")),
           "music.mood": ("music.csv", (b.get("music") or {}).get("mood")), "captions.style": ("captions.csv", (b.get("captions") or {}).get("style"))}
    for k, (f, v) in ids.items():
        if v and v not in {r["id"] for r in csv_rows(f)}:
            W.append(f"{k} «{v}» không có trong data/{f}")
    sc = b.get("script") or {}
    if sc.get("style") and sc["style"] not in {r["id"] for r in csv_rows("script-styles.csv")}:
        W.append(f"script.style «{sc['style']}» không có trong data/script-styles.csv")
    if sc.get("delivery"):
        from cutkit.pipeline import voice as VO   # noqa: E402 (cách đọc của voice.py)
        if sc["delivery"] not in VO.DELIVERY:
            W.append(f"script.delivery «{sc['delivery']}» không phải cách đọc của voice.py ({', '.join(VO.DELIVERY)})")
    for lang, v in (b.get("voice") or {}).items():
        vid = (v or {}).get("voiceId", "")
        if vid and not re.fullmatch(r"[A-Za-z0-9]{16,32}", vid):
            W.append(f"voice.{lang}.voiceId «{vid}» không giống mã giọng ElevenLabs")
        sp = (v or {}).get("speed")
        if sp is not None and not 0.7 <= float(sp) <= 1.2:
            W.append(f"voice.{lang}.speed {sp} ngoài 0.7–1.2 (ElevenLabs)")
    ph = [p for p, t in _strings(b) if "‹" in t]
    if ph:
        (E if strict else W).append("còn chỗ trống ‹…›: " + ", ".join(ph[:8]))
    ct = b.get("contact") or {}
    if not any(ct.get(k) for k in ("phone", "email", "address", "web")):
        W.append("chưa có liên hệ – khung kết sẽ không có số điện thoại/email (chỉ thêm khi khách đưa)")
    banned = [w for w in (b.get("wording") or {}).get("banned", []) if w]
    for p, t in _strings({k: b.get(k) for k in ("cta", "tagline", "name")}):
        for w in banned:
            if fold(w) and fold(w) in fold(t):
                E.append(f"{p} «{t}» chứa từ cấm «{w}» của chính thương hiệu")
    if (b.get("endcard") or {}).get("look") not in (None, "brand", "cta"):
        W.append("endcard.look phải là brand | cta")
    if b.get("status") == "draft":
        W.append("bản NHÁP – chưa dùng để dựng; duyệt bằng `brand.py approve`")
    return {"errors": E, "warnings": W, "pairs": pairs, "fonts": fonts, "logo": logo}


def _strings(x, path=""):
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, dict):
        for k, v in x.items():
            if not str(k).startswith("_") and k != "sources":
                yield from _strings(v, f"{path}.{k}" if path else k)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _strings(v, f"{path}[{i}]")


def print_check(slug, res, path):
    print(f"Thương hiệu {slug} – {path}")
    print("  Tương phản chữ/nền (VIS-07):")
    for p in res["pairs"]:
        print(f"    {'✓' if p['ok'] else ('✗' if p['required'] else '!')} {p['fg']:>8} / {p['bg']:<8} {p['ratio']:>5}:1  {p['what']}")
    print("  Phông (VIS-05, đủ dấu tiếng Việt):")
    for k, f in res["fonts"].items():
        print(f"    {'✓' if f['ok'] else '✗'} {k:<11} {f['family'] or f['file']}" + (f"  thiếu: {f['missing']}" if f["missing"] else ""))
    if res["logo"]:
        lg = res["logo"]
        print(f"  Logo: {lg.get('w')}×{lg.get('h')} px · {'trong suốt' if lg.get('transparent') else 'không trong suốt'}"
              + (f" · trên giấy {lg['onPaper']}:1 · trên nền tối {lg['onDark']}:1" if "onPaper" in lg else ""))
    for m in res["errors"]:
        print(f"  ✗ {m}")
    for m in res["warnings"]:
        print(f"  ! {m}")
    print(f"{'ĐẠT' if not res['errors'] else 'CHƯA ĐẠT'}: {len(res['errors'])} lỗi, {len(res['warnings'])} cảnh báo")


# ---------------------------------------------------------------- card (review the look)
def card_still(b, bdir, out_png, lang="vi"):
    """Ảnh thẻ thương hiệu 1080×1350: logo trên nền giấy + nền tối, bảng màu kèm tỉ lệ tương phản, mẫu chữ có dấu."""
    from PIL import Image, ImageDraw, ImageFont
    col = b["colors"]
    W, H = 1080, 1350
    im = Image.new("RGB", (W, H), CT.hex_rgb(col["paper"]))
    d = ImageDraw.Draw(im)

    def fnt(key, size):
        p = os.path.join(bdir, (b.get("fonts") or {}).get(key, ""))
        try:
            f = ImageFont.truetype(p, size)
            if "[" in p:
                try:
                    f.set_variation_by_axes([800 if key.startswith("display") else 500])
                except Exception:  # noqa: BLE001
                    pass
            return f
        except Exception:  # noqa: BLE001
            return ImageFont.truetype(os.path.join(DEFAULT_FONT_DIR, DEFAULT_FONTS["body"]), size)
    d.rectangle([0, 675, W, H], fill=CT.hex_rgb(col["dark"]))

    def paste_logo(path, box):
        if not path or not os.path.exists(path):
            return False
        lg = Image.open(path).convert("RGBA")
        lg.thumbnail((box[2] - box[0], box[3] - box[1]))
        x = box[0] + (box[2] - box[0] - lg.width) // 2
        y = box[1] + (box[3] - box[1] - lg.height) // 2
        im.paste(lg, (x, y), lg)
        return True
    lp = os.path.join(bdir, b["logo"]) if b.get("logo") else None
    if not paste_logo(lp, (290, 60, 790, 300)):
        d.text((W // 2, 180), b.get("name", ""), font=fnt("display", 72), fill=CT.hex_rgb(col["textDark"]), anchor="mm")
    sample = "ĐẶT LỊCH THAM QUAN – Ấn tượng, Ổn định, Ưu đãi" if lang == "vi" else "BOOK A VIEWING – Quietly refined"
    d.text((W // 2, 360), b.get("name", ""), font=fnt("display", 64), fill=CT.hex_rgb(col["textDark"]), anchor="mm")
    d.text((W // 2, 440), (b.get("tagline") or sample)[:48], font=fnt("body", 34), fill=CT.hex_rgb(col["textDark"]), anchor="mm")
    sw = [r for r in ROLES if hexn(col.get(r))]
    cw = (W - 120) // len(sw)
    for i, r in enumerate(sw):
        x0 = 60 + i * cw
        d.rectangle([x0, 500, x0 + cw - 12, 600], fill=CT.hex_rgb(col[r]), outline=CT.hex_rgb(col["textDark"]), width=1)
        d.text((x0, 612), f"{r}", font=fnt("body", 20), fill=CT.hex_rgb(col["textDark"]))
        d.text((x0, 638), col[r], font=fnt("body", 20), fill=CT.hex_rgb(col["textDark"]))
    on_dark = (b.get("logos") or {}).get("onDark")
    if not paste_logo(os.path.join(bdir, on_dark) if on_dark else lp, (290, 720, 790, 920)):
        pass
    d.text((W // 2, 990), (b.get("cta") or "").upper()[:30], font=fnt("display", 60), fill=CT.hex_rgb(col["ink"]), anchor="mm")
    ct = b.get("contact") or {}
    line = "  ·  ".join(x for x in (ct.get("phone"), ct.get("email"), ct.get("web")) if x)
    d.text((W // 2, 1070), line[:60], font=fnt("body", 32), fill=CT.hex_rgb(col["ink"]), anchor="mm")
    d.text((W // 2, 1150), "ẮẰẲẴẶ ẤẦẨẪẬ ỐỒỔỖỘ ỚỜỞỠỢ ỨỪỬỮỰ Đđ", font=fnt("body", 34), fill=CT.hex_rgb(col["ink"]), anchor="mm")
    pr = [p for p in check_brand(b, bdir)["pairs"]]
    txt = "  ".join(f"{p['fg']}/{p['bg']} {p['ratio']}:1{'' if p['ok'] else ' ✗'}" for p in pr[:3])
    d.text((W // 2, 1260), txt, font=fnt("body", 22), fill=CT.hex_rgb(col["ink"]), anchor="mm")
    if b.get("legal"):
        d.text((W // 2, 1310), b["legal"][:80], font=fnt("body", 20), fill=CT.hex_rgb(col["ink"]), anchor="mm")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png)
    return out_png


def card_plan(slug, b, brand_rel, lang="vi"):
    """plan.json 7 s (Remotion doc-concrete-short): cảnh mẫu trung tính + tiêu đề (tên, khẩu hiệu) + khung kết của thương hiệu."""
    clip = os.path.join(C.ROOT, "demo-assets", "b_v.mp4" if lang == "vi" else "b_v_en.mp4")
    look = (b.get("endcard") or {}).get("look") or "brand"
    plan = {"version": 1, "slug": f"{slug}-card-{lang}", "engine": "remotion", "template": "doc-concrete-short",
            "format": {"w": 1080, "h": 1920, "fps": 30}, "duration": 7.0, "brand": brand_rel, "locale": "vi-VN" if lang == "vi" else "en-US",
            "audio": {"voice": [], "music": None, "sfx": []}, "words": [], "captionGroups": [], "sections": [],
            "shots": [{"id": "s1", "src": clip, "start": 0.0, "dur": 3.2, "move": "in", "transitionIn": "cut", "note": "cảnh mẫu trung tính"}],
            "overlays": [{"type": "title", "start": 0.3, "dur": 2.6,
                          "props": {"look": "lockup", "num": "", "text": b.get("name", ""), "sub": (b.get("tagline") or "")[:40], "y": 760}},
                         {"type": "endcard", "start": 3.2, "dur": 3.8, "props": {"look": look, "cta": b.get("cta", ""), "transitionIn": "dip"}}],
            "_card": {"generatedBy": "scripts/brand.py card", "brand": slug}}
    if b.get("style"):
        plan["look"] = {"style": b["style"], "typography": b.get("typography")}
    return plan


def card_video(slug, b, bfile, lang="vi", workers="2", dry=False):
    """Dựng video thẻ bằng render.py (MỘT lần dựng – SYS-01). dry: chỉ ghi plan.json. → đường dẫn mp4 (hoặc plan.json)."""
    bdir = os.path.dirname(bfile)
    work = os.path.join(bdir, "card", lang)
    os.makedirs(work, exist_ok=True)
    rel = os.path.relpath(bfile, C.HOME) if bfile.startswith(C.HOME + os.sep) else bfile
    plan = card_plan(slug, b, rel, lang)
    pp = os.path.join(work, "plan.json")
    C.save_json(pp, plan)
    if dry:
        return pp
    r = subprocess.run(["nice", "-n", "15", *C.step_cmd("render", pp)], timeout=1800)
    out = os.path.join(work, "render", f"{plan['slug']}.mp4")
    if r.returncode != 0 or not os.path.exists(out):
        C.die(f"dựng video thẻ thất bại (mã {r.returncode}) – xem {work}")
    return out


# ---------------------------------------------------------------- CLI
def cmd_list(a):
    rows = list_brands()
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    for r in rows:
        print(f"{r['slug']:<22} {r['kind']:<7} v{r['schema']} {r['status']:<9} {r['name'][:28]:<28} {r['style'] or '—':<24} {','.join(r['langs'])}")
    if not rows:
        print("chưa có thương hiệu nào – brand.py new <slug> hoặc brand.py import <slug> --logo … --url …")


def cmd_check(a):
    p = brand_file(a.slug, prefer_draft=a.draft or not os.path.exists(os.path.join(brand_dir(a.slug), "brand.json")))
    if not os.path.exists(p):
        C.die(f"không thấy thương hiệu {a.slug} ({p})")
    b = C.load_json(p)
    res = check_brand(b, os.path.dirname(p), strict=a.strict)
    if a.json:
        print(json.dumps(dict(res, path=p), ensure_ascii=False, indent=1))
    else:
        print_check(a.slug, res, p)
    sys.exit(1 if res["errors"] else 0)


def cmd_card(a):
    p = brand_file(a.slug, prefer_draft=True)
    if not os.path.exists(p):
        C.die(f"không thấy thương hiệu {a.slug}")
    b = load(p, a.lang)
    bdir = os.path.dirname(p)
    png = card_still(b, bdir, os.path.join(bdir, "card", f"card-{a.lang}.png"), a.lang)
    print(f"ảnh thẻ: {png}")
    if a.video or a.build_only:
        out = card_video(a.slug, b, p, a.lang, a.workers, dry=a.build_only)
        print(f"{'plan.json' if a.build_only else 'video thẻ'}: {out}")


def cmd_approve(a):
    d = brand_dir(a.slug)
    dp = os.path.join(d, "brand.draft.json")
    src = dp if os.path.exists(dp) else os.path.join(d, "brand.json")
    if not os.path.exists(src):
        C.die(f"không thấy {dp}")
    b = C.load_json(src)
    b["status"] = "approved"
    res = check_brand(b, d, strict=True)
    if res["errors"]:
        print_check(a.slug, res, src)
        C.die("chưa duyệt được – sửa hết ✗ (và mọi chữ ‹…›) trước")
    C.save_json(os.path.join(d, "brand.json"), b)
    if src == dp:
        os.replace(dp, os.path.join(d, "brand.draft.approved.json"))
    for f in write_lang_files(d, b):
        print(f"  sinh {f}")
    print(f"đã duyệt: {os.path.join(d, 'brand.json')}")


def main():
    ap = argparse.ArgumentParser(description="Thương hiệu khách (Brand → Project → Video): new, import, check, card, approve, list")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new", help="bộ câu hỏi trắc nghiệm (không có tài liệu) / ghi nháp từ câu trả lời")
    s.add_argument("slug")
    s.add_argument("--industry", help="id ngành (catalog/industries.json) để gợi ý phong cách")
    s.add_argument("--answers", help="answers.json → brand.draft.json")
    s.add_argument("--merge", action="store_true", help="gộp câu trả lời vào nháp có sẵn (sau import) thay vì tạo mới")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("import", help="logo + web + PDF → nháp (không bịa)")
    s.add_argument("slug")
    s.add_argument("--logo")
    s.add_argument("--url", help="trang web của khách (http/https) hoặc file .html cục bộ")
    s.add_argument("--pdf", help="brand guideline .pdf")
    s.add_argument("--name", help="tên thương hiệu chính xác (nếu người dùng đã nói)")
    s.add_argument("--industry")
    s.add_argument("--fonts", action="append", default=[], help="thư mục chứa file phông của khách (.ttf/.otf)")
    s = sub.add_parser("check", help="VIS-07 tương phản, VIS-05 dấu tiếng Việt, logo, trường bắt buộc")
    s.add_argument("slug")
    s.add_argument("--draft", action="store_true", help="kiểm bản nháp kể cả khi đã có brand.json")
    s.add_argument("--strict", action="store_true", help="chữ ‹…› còn sót = lỗi")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("card", help="ảnh thẻ (luôn) + video thẻ 7 s (--video, MỘT lần dựng)")
    s.add_argument("slug")
    s.add_argument("--lang", choices=["vi", "en"], default="vi")
    s.add_argument("--video", action="store_true", help="dựng video thẻ 7 s bằng doc-concrete-short (SYS-01: MỘT lần dựng)")
    s.add_argument("--build-only", action="store_true", help="chỉ ghi plan.json, không render")
    s.add_argument("--workers", default="2")
    s = sub.add_parser("approve", help="nháp → brand.json (+ brand.<lang>.json từ variants)")
    s.add_argument("slug")
    s = sub.add_parser("list")
    s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.cmd == "new":
        if a.answers and a.merge:
            dp = os.path.join(brand_dir(a.slug, True), "brand.draft.json")
            if not os.path.exists(dp):
                C.die(f"không có nháp để gộp ({dp}) – chạy import trước hoặc bỏ --merge")
            b = merge_answers(C.load_json(dp), C.load_json(a.answers))
            C.save_json(dp, b)
            print(f"đã gộp câu trả lời vào {dp} – tiếp: brand.py check {a.slug}")
            return b
        if a.answers:
            b = brand_from_answers(a.slug, C.load_json(a.answers))
            print(f"đã ghi nháp {os.path.join(brand_dir(a.slug, True), 'brand.draft.json')} – tiếp: brand.py check {a.slug}")
            return b
        spec = qa_spec(a.slug, a.industry)
        print(json.dumps(spec, ensure_ascii=False, indent=1) if a.json else qa_markdown(spec))
    elif a.cmd == "import":
        if not (a.logo or a.url or a.pdf):
            ap.error("cần ít nhất một nguồn: --logo, --url hoặc --pdf (không có tài liệu: brand.py new)")
        _b, rep = import_brand(a.slug, a.logo, a.url, a.pdf, a.name, a.fonts, industry=a.industry)
        print(rep)
        print(f"\nđã ghi {os.path.join(brand_dir(a.slug, True), 'brand.draft.json')} (NHÁP) + import-report.md")
    elif a.cmd == "check":
        cmd_check(a)
    elif a.cmd == "card":
        cmd_card(a)
    elif a.cmd == "approve":
        cmd_approve(a)
    elif a.cmd == "list":
        cmd_list(a)


if __name__ == "__main__":
    main()
