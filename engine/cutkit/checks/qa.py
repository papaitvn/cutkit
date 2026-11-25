"""Tự kiểm tra video thành phẩm trước khi giao.

Dùng:  .venv/bin/python -I scripts/qa.py <video.mp4> --plan plan.json [--stt]
Ra:    <thư mục video>/qa/ : strip_cuts_XX.jpg (5 khung mỗi bên mọi cú cắt), first_2_5s.jpg, report.md
Kiểm:
  - âm lượng tích hợp (mục tiêu −16…−13 LUFS) và true peak (≤ −1,0 dBTP)
  - độ dài video khớp plan.duration (±0,1 s)
  - khung đen bất thường (độ sáng trung bình < 6) ngoài các đường nối "dip"
  - --stt: chép lời lại thành phẩm bằng ElevenLabs và so với plan.words (chữ bị mất / sai); --lang vi|en|auto chọn
    language_code của STT (auto: plan.locale, rồi voice/manifest.json, mặc định vi)
  - --contrast (mặc định bật khi mẫu đã xuất contrast.json): VIS-07 đo trên KHUNG THÀNH PHẨM từng khối chữ
    (tiêu đề, nhãn, phụ đề…) lúc chữ đã hiện đủ: tương phản màu chữ ↔ vành nền 3–10 px quanh nét chữ (scripts/contrast.py),
    phải ≥ 4,5:1; xuất qa/contrast_sheet.jpg (ảnh cắt mọi khối chữ kèm số đo) để NHÌN lại.
Agent PHẢI mở các ảnh strip để nhìn, script chỉ đo được những gì đo được.
"""
import argparse, json, os, re, subprocess, sys
from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.pipeline import contrast as CT  # noqa: E402

from PIL import Image, ImageDraw


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def loudness(path):
    out = sh(["ffmpeg", "-nostats", "-threads", "2", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", out)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", out)
    return (float(i[-1]) if i else None), (float(tp[-1]) if tp else None)


def frame(path, t, w=216):
    r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", "-ss", f"{max(0,t):.3f}", "-i", path, "-frames:v", "1",
                        "-vf", f"scale={w}:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    from io import BytesIO
    return Image.open(BytesIO(r.stdout)).convert("RGB") if r.stdout else None


def strip(path, times, out, label):
    ims = [frame(path, t) for t in times]
    ims = [i for i in ims if i]
    if not ims:
        return
    w, h = ims[0].size
    s = Image.new("RGB", (w * len(ims), h + 24), "black")
    d = ImageDraw.Draw(s)
    for k, (im, t) in enumerate(zip(ims, times)):
        s.paste(im, (k * w, 24)); d.text((k * w + 4, 4), f"{t:.2f}s", fill="yellow")
    d.text((s.width - 200, 4), label, fill="white")
    s.save(out, quality=85)


def brightness(im):
    g = im.convert("L").resize((16, 16))
    return sum(g.tobytes()) / 256


def stt_lang(lang, plan, work):
    """--lang → mã ISO 639-3 cho ElevenLabs STT (vie / eng)."""
    if lang == "auto":
        loc = str(plan.get("locale") or "")
        man = C.load_json(os.path.join(work, "voice", "manifest.json"), {})
        lang = "en" if loc.startswith("en") or man.get("language_code") == "en" else "vi"
    return {"vi": "vie", "en": "eng"}[lang]


VI_DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
EN_SMALL = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
            "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
EN_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
# spoken variants that mean the same number word (applied to BOTH sides, so the script and the transcript agree)
NUM_SYNONYMS = {"vi": {"tư": "bốn", "mốt": "một", "lăm": "năm", "ngàn": "nghìn", "lẻ": "linh"}, "en": {"oh": "zero"}}


def spoken_number(n, lang="vi"):
    """0 ≤ n < 1 000 000 → the words a narrator says for it (list). Used so «7» in the script matches «bảy» heard by STT."""
    if lang == "en":
        if n < 20:
            return [EN_SMALL[n]]
        if n < 100:
            return [EN_TENS[n // 10]] + ([EN_SMALL[n % 10]] if n % 10 else [])
        if n < 1000:
            return [EN_SMALL[n // 100], "hundred"] + (spoken_number(n % 100, lang) if n % 100 else [])
        return spoken_number(n // 1000, lang) + ["thousand"] + (spoken_number(n % 1000, lang) if n % 1000 else [])
    if n < 10:
        return [VI_DIGITS[n]]
    if n < 20:
        return ["mười"] + ([] if n == 10 else [VI_DIGITS[n % 10]])
    if n < 100:
        return [VI_DIGITS[n // 10], "mươi"] + ([] if n % 10 == 0 else [VI_DIGITS[n % 10]])
    if n < 1000:
        r = n % 100
        return [VI_DIGITS[n // 100], "trăm"] + ([] if r == 0 else (["linh", VI_DIGITS[r]] if r < 10 else spoken_number(r, lang)))
    return spoken_number(n // 1000, lang) + ["nghìn"] + (spoken_number(n % 1000, lang) if n % 1000 else [])


def stt_tokens(texts, lang="vi"):
    """Words (script or transcript) → comparable tokens: lower case, punctuation dropped, hyphenated words split,
    numerals spelled out (VO-02: a digit in the script and the same number spoken in words are the same word)."""
    syn = NUM_SYNONYMS.get(lang, {})
    out = []
    for t in texts:
        for part in re.split(r"[-–—/]", str(t).lower()):
            w = re.sub(r"[^\wÀ-ỹ']", "", part).replace("'", "")
            if not w:
                continue
            if w.isdigit() and len(w) <= 6:
                out += [syn.get(x, x) for x in spoken_number(int(w), lang)]
            else:
                out.append(syn.get(w, w))
    return out


def sound_key(tokens):
    """Loose spelling key of a run of words: no diacritics, no spaces, no doubled letters («Lollo» = «lô lô» = «lolo»)."""
    import unicodedata
    s = unicodedata.normalize("NFD", "".join(tokens).replace("đ", "d"))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"(.)\1+", r"\1", s)


def plain(tokens):
    """True when no word carries a diacritic (Latin letters only)."""
    import unicodedata
    return not any(unicodedata.combining(ch) or ch == "đ" for ch in unicodedata.normalize("NFD", "".join(tokens)))


def stt_compare(want_words, heard_words, lang="vi"):
    """→ (ratio, [«script» → «heard» for every difference]) after stt_tokens() on both sides.
    A replaced run counts as heard right when both sides have the same sound_key() and either the word count differs or
    neither side has diacritics: STT writes a foreign or invented name the way it sounds (Vietnamese «Lollo» → «lô lô»,
    English «Lollo» → «Lolo»), which is not a lost word."""
    import difflib
    want, heard = stt_tokens(want_words, lang), stt_tokens(heard_words, lang)
    sm = difflib.SequenceMatcher(a=want, b=heard, autojunk=False)
    fixed, changed = [], False
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        # only when the word count changes (a name heard as syllables, or syllables as one word) or neither side has
        # diacritics (a name spelled with one letter less: «Lollo» → «Lolo»); a 1:1 swap such as «ghé» → «ghe» is a wrong
        # tone and stays an error (VO-01)
        same = (op == "replace" and len(sound_key(want[i1:i2])) >= 3 and sound_key(want[i1:i2]) == sound_key(heard[j1:j2])
                and ((i2 - i1) != (j2 - j1) or (plain(want[i1:i2]) and plain(heard[j1:j2]))))
        fixed += want[i1:i2] if same else heard[j1:j2]
        changed |= same
    if changed:
        heard = fixed
        sm = difflib.SequenceMatcher(a=want, b=heard, autojunk=False)
    diff = [f"«{' '.join(want[i1:i2])}» → «{' '.join(heard[j1:j2])}»" for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
    return sm.ratio(), diff


def hf_dir(plan, work):
    slug = plan.get("slug") or os.path.basename(work)
    return os.path.join(work, "hf" if slug == os.path.basename(os.path.normpath(work)) else f"hf-{slug}")


def black_runs(video):
    """[(start, end)] đoạn gần như đen (≥ 1 khung) – ffmpeg blackdetect trên thành phẩm."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-threads", "2", "-i", video, "-an", "-vf",
                        "blackdetect=d=0.01:pix_th=0.10:pic_th=0.97", "-f", "null", "-"], capture_output=True, text=True)
    return [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]


def intended_dark(plan, b0, b1, fps=30):
    """Tối có chủ đích: chuyển cảnh dip (±0,6 s quanh cú cắt), khung kết / khối nền tối phủ khung, khoảng trống giữa
    các cảnh trong plan (nhịp đen của câu mở), phần cuối sau cảnh cuối."""
    pad = 1.5 / fps
    for sh in plan.get("shots", []):
        if sh.get("transitionIn") == "dip" and sh["start"] - 0.6 <= b0 and b1 <= sh["start"] + 0.6:
            return True
    for o in plan.get("overlays", []):
        if o.get("type") == "endcard":
            tin = (o.get("props") or {}).get("transitionIn", "dip")
            if o["start"] - (0.45 if tin == "dip" else 0) - pad <= b0 and b0 <= o["start"] + o["dur"]:
                return True
    mid = (b0 + b1) / 2
    covered = any(x["start"] <= mid < x["start"] + x["dur"] for x in plan.get("shots", []))
    return not covered


def contrast_check(video, plan, work, qa):
    """VIS-07: đo trên thành phẩm mọi khối chữ mà mẫu đã ghi hộp (contrast.json). Trả (số lỗi, dòng báo cáo)."""
    cj = os.path.join(hf_dir(plan, work), "contrast.json")
    if not os.path.exists(cj):
        return 0, ["- ℹ VIS-07: mẫu này chưa xuất contrast.json – tương phản chữ kiểm bằng MẮT trên ảnh chụp mọi khung có chữ (Duyệt)"]
    d = C.load_json(cj)
    W, H = int(d.get("fw", 1080)), int(d.get("fh", 1920))
    rows, tiles, bad = [], [], 0
    cache = {}
    for it in d.get("items", []):
        if not it.get("box"):
            rows.append(f"  - {it['id']} ({it['comp']}): nền riêng của khối, {it['pred']}:1 (tính theo màu thương hiệu)")
            if it["pred"] < CT.AA:
                bad += 1
            continue
        st, du = float(it["start"]), float(it["dur"])
        if it["comp"] in ("ml-captions", "hf-captions"):
            ts = [st + du * 0.5]
        else:            # lúc chữ đã hiện đủ: sau phần vào, trước phần ra
            a0, a1 = st + min(1.1, du * 0.5), st + du - min(0.5, du * 0.2)
            ts = sorted({round(a0, 2), round((a0 + a1) / 2, 2), round(max(a0, a1), 2)})
        worst = None
        for t in ts:
            key = round(t, 2)
            if key not in cache:
                cache[key] = CT.frame_rgb(video, t, W, H)
            img = cache[key]
            if img is None:
                continue
            m = CT.measure_text(img, it["box"], it["text"])
            if worst is None or (m.get("ratio") or 0) < (worst[1].get("ratio") or 0):
                worst = (t, m)
        if worst is None:
            continue
        t, m = worst
        ok = m.get("found") and m["ratio"] >= CT.AA
        bad += not ok
        rows.append(f"  - {'✓' if ok else '✗'} {it['id']} ({it['comp']}, {t:.2f}s, chữ {it['tone']}, nền phụ {it['scrim']}): "
                    f"{m.get('ratio')}:1 (dự kiến {it['pred']}:1){'' if m.get('found') else ' – ' + m.get('why', '')}")
        c = CT.crop(cache[round(t, 2)], it["box"])
        if c is not None:
            tiles.append((Image.fromarray(c), f"{it['id']} {t:.2f}s {m.get('ratio')}:1", ok))
    if tiles:
        tw = 360
        ims = [(im.resize((tw, max(1, int(im.height * tw / im.width)))), lab, ok) for im, lab, ok in tiles]
        cols = 3
        rh = [max(x[0].height for x in ims[i:i + cols]) + 26 for i in range(0, len(ims), cols)]
        sheet = Image.new("RGB", (cols * (tw + 8), sum(rh)), (30, 30, 30))
        dr = ImageDraw.Draw(sheet)
        y = 0
        for r, i in enumerate(range(0, len(ims), cols)):
            for k, (im, lab, ok) in enumerate(ims[i:i + cols]):
                x = k * (tw + 8)
                sheet.paste(im, (x, y + 24))
                dr.text((x + 4, y + 5), lab, fill=(120, 230, 120) if ok else (255, 90, 90))
            y += rh[r]
        sheet.save(os.path.join(qa, "contrast_sheet.jpg"), quality=88)
    head = f"- {'✓' if not bad else '✗'} Tương phản chữ VIS-07 (≥ 4,5:1, đo trên thành phẩm): {len(rows) - bad}/{len(rows)} khối đạt – ảnh: qa/contrast_sheet.jpg"
    return bad, [head] + rows


TYPE_FLOOR = 28   # px on a 1080-wide frame – what a phone can read (VIS-13; HyperFrames craft check `text_below_floor`)


def type_floor_check(video, plan):
    """VIS-13: reading text ≥ 28 px. render.py saves `hyperframes check` next to the render (check_<slug>.json); every
    `text_below_floor` finding there is reading text drawn too small (texture text is marked data-layout-ignore by the card)."""
    rp = os.path.join(os.path.dirname(os.path.abspath(video)), f"check_{plan.get('slug', '')}.json")
    if not os.path.exists(rp):
        return 0, ["- ℹ VIS-13: chưa có báo cáo hyperframes check cạnh bản quay – cỡ chữ chưa kiểm"]
    rep = json.load(open(rp, encoding="utf-8"))
    small = []

    def walk(x):
        if isinstance(x, dict):
            if x.get("code") == "text_below_floor":
                small.append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(rep.get("craft") or {})
    if not small:
        return 0, [f"- ✓ VIS-13: không có chữ đọc nhỏ hơn {TYPE_FLOOR} px"]
    lines = [f"- ✗ VIS-13: {len(small)} chữ nhỏ hơn {TYPE_FLOOR} px (điện thoại khó đọc):"]
    for x in small[:12]:
        src = os.path.basename(str(x.get("sourceFile") or ""))
        lines.append(f"    · «{str(x.get('text', ''))[:40]}» {x.get('fontPx')} px lúc {x.get('time')} s ({src}) – phóng to chữ hoặc đổi thẻ")
    return 1, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--plan", required=True); ap.add_argument("--stt", action="store_true")
    ap.add_argument("--lang", choices=["auto", "vi", "en"], default="auto", help="ngôn ngữ lời dẫn cho --stt (mặc định auto)")
    ap.add_argument("--no-contrast", action="store_true", help="bỏ đo tương phản chữ (VIS-07)")
    a = ap.parse_args()
    plan_path = C.plan_file(a.plan)
    plan = json.load(open(plan_path, encoding="utf-8"))
    work = os.path.dirname(plan_path)
    fps = plan.get("format", {}).get("fps", 30)
    if plan.get("template") == "look-hf" and not plan.get("shots") and getattr(a, "plan", None):
        # phim theo phong cách (LOOK-01): «cú cắt» = chỗ đổi cảnh trong film.json → vẫn xuất dải khung quanh từng chỗ đổi cảnh
        try:
            from cutkit.styles import filmplan as FP   # noqa: E402
            _pp = C.plan_file(a.plan) if hasattr(C, "plan_file") else a.plan
            _film, _look, _ = FP.load(plan, os.path.dirname(os.path.abspath(_pp)))
        except ImportError:
            _film, _look = None, None
        _df = ((_look or {}).get("transitions") or {}).get("default", "cut")
        plan["shots"] = [{"id": f"s{i + 1}", "start": float(x.get("start", 0)), "dur": float(x.get("dur", 0)),
                          "transitionIn": "cut" if (x.get("in") or (_df if i else "cut")) == "cut" else "dip"}
                         for i, x in enumerate(sorted((_film or {}).get("scenes") or [], key=lambda x: float(x.get("start", 0))))]
    qa = os.path.join(os.path.dirname(os.path.abspath(a.video)), "qa"); os.makedirs(qa, exist_ok=True)
    rep, bad = [], 0

    dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video]).stdout or 0)
    ok = abs(dur - float(plan.get("duration", dur))) <= 0.1
    bad += not ok; rep.append(f"- {'✓' if ok else '✗'} Độ dài {dur:.2f}s (plan {plan.get('duration')}s)")

    I, TP = loudness(a.video)
    ok = I is not None and -16.5 <= I <= -12.5
    bad += not ok; rep.append(f"- {'✓' if ok else '✗'} Âm lượng {I} LUFS (mục tiêu −16…−13)")
    ok = TP is not None and TP <= -1.0
    bad += not ok; rep.append(f"- {'✓' if ok else '✗'} True peak {TP} dBTP (≤ −1,0)")

    # dải khung quanh mọi cú cắt
    dips = {round(s["start"], 2) for s in plan.get("shots", []) if s.get("transitionIn") == "dip"}
    cuts = sorted({round(s["start"], 3) for s in plan.get("shots", []) if s["start"] > 0.05})
    blacks = []
    for k, c in enumerate(cuts):
        times = [c + (i - 5) / fps for i in range(10)]
        strip(a.video, times, os.path.join(qa, f"strip_cut_{k:02d}.jpg"), f"cut @{c:.2f}s")
        covered = lambda t: any(x["start"] <= t < x["start"] + x["dur"] for x in plan.get("shots", []))
        if round(c, 2) not in dips:
            for t in (c - 2 / fps, c + 2 / fps):
                if not covered(t):      # khoảng trống trong plan = đen cố ý (vd nhịp đen của hook)
                    continue
                im = frame(a.video, t, 64)
                if im and brightness(im) < 6:
                    blacks.append(t)
    # FTG-01: cả video, kể cả MỘT khung đen ngay đầu cảnh hay lớp chuyển cảnh làm tối cảnh trước (dải ±2 khung ở trên bỏ sót)
    for b0, b1 in black_runs(a.video):
        if not intended_dark(plan, b0, b1, fps):
            blacks.append(b0)
    blacks = sorted({round(t, 2) for t in blacks})
    bad += bool(blacks)
    rep.append(f"- {'✓' if not blacks else '✗'} Khung đen bất thường: {', '.join(f'{t:.2f}s' for t in blacks) or 'không'}")
    strip(a.video, [i * 0.25 for i in range(11)], os.path.join(qa, "first_2_5s.jpg"), "2,5 s đầu")
    rep.append(f"- ℹ Đã xuất {len(cuts)} dải cắt + first_2_5s.jpg trong {qa} – PHẢI mở xem.")

    if not a.no_contrast:
        n_bad, lines = contrast_check(a.video, plan, work, qa)
        bad += n_bad
        rep += lines

    n_bad, lines = type_floor_check(a.video, plan)
    bad += n_bad
    rep += lines

    if a.stt:
        from cutkit.core.dvcommon import read_env_key as elevenlabs_key  # noqa
        import urllib.request, uuid
        wav = os.path.join(qa, "audio.mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", wav])
        b = uuid.uuid4().hex
        body = (f"--{b}\r\nContent-Disposition: form-data; name=\"model_id\"\r\n\r\nscribe_v1\r\n"
                f"--{b}\r\nContent-Disposition: form-data; name=\"language_code\"\r\n\r\n{stt_lang(a.lang, plan, work)}\r\n"
                f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.mp3\"\r\nContent-Type: audio/mpeg\r\n\r\n").encode() \
               + open(wav, "rb").read() + f"\r\n--{b}--\r\n".encode()
        req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, method="POST",
                                     headers={"xi-api-key": elevenlabs_key(), "Content-Type": f"multipart/form-data; boundary={b}"})
        got = json.loads(urllib.request.urlopen(req, timeout=600).read())
        ratio, miss = stt_compare([w["w"] for w in plan.get("words", [])],
                                  [w["text"] for w in got.get("words", []) if w.get("type") == "word"],
                                  "en" if stt_lang(a.lang, plan, work) == "eng" else "vi")
        ok = ratio >= 0.9
        bad += not ok
        rep.append(f"- {'✓' if ok else '✗'} Chép lời lại khớp kịch bản {ratio:.0%}. Lệch: {'; '.join(miss[:12]) or 'không'}")

    open(os.path.join(qa, "report.md"), "w").write("# QA\n\n" + "\n".join(rep) + "\n")
    print("\n".join(rep)); print(f"\n{'ĐẠT' if not bad else f'CÓ {bad} LỖI'} – báo cáo: {qa}/report.md")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
