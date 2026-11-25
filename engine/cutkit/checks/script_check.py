"""script_check – kiểm kịch bản lời dẫn trước khi đọc giọng (SCR-02, SCR-03, SCR-05, SCR-06, SCR-07): câu mở, sáo ngữ, câu dài,
liệt kê, kịch bản mỏng (không chi tiết cụ thể, ít thông tin), nhãn trend trong lời Việt.

Checks a narration script the way a listener hears it – not as a presentation. Diacritics-insensitive (kbcore.fold),
Vietnamese and English. Phrase list: data/script-cliches.csv (domain `cliches`); a small built-in list is used when
the CSV is missing.

Usage:
  .venv/bin/python -I scripts/script_check.py work/<slug>/script.txt [--lang vi|en] [--brand brands/<b>/brand.json]
                                              [--duration 15] [--style <script-style id>] [--json]
  .venv/bin/python -I scripts/script_check.py --text "Tiệm X có hàng mới về!" --brand-name "Tiệm X"

script.txt: the voice.py format (`## s1` headings, one spoken line per section) or plain text. Sentences are joined
across sections and split on . ! ? … so a list broken over two sections is still one sentence.
validate.py runs the same checks on plan.json (audio.voice[].text, else words).

Levels: ✗ error = must rewrite before voicing (greeting / brand-name / «xin giới thiệu» opener, error-level phrases);
! warning = rewrite unless the user asked for it (clichés, long sentences, noun lists, weak hook, no re-hook, generic CTA,
SCR-07: no concrete detail, trend labels like «POV / chill / vibe» in a Vietnamese script unless plan.script.allowTrendWords,
too little information per second).
Exit code 1 when there is an error.
"""
import argparse
import io
import json
import os
import re
import sys

from cutkit.kb import kbcore as K  # noqa: E402
from cutkit.kb import genres as GN  # noqa: E402

if __name__ == "__main__" and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# ear limits (SCR-03): Vietnamese counts syllables (space-separated), English counts words
MAX_UNITS = {"vi": 16, "en": 14}
HOOK_UNITS = {"vi": 10, "en": 8}          # ≈ 2–2.5 s at 4 syllables/s (vi) or ~3 words/s (en)
HOOK_SECONDS = 2.5                         # first sentence must be heard by here when timings are known
REHOOK_MIN_S = 25                          # shorts at/over this length need a mid-video re-hook (SCR-05)
LIST_ITEM_MAX = 5                          # a list item of ≤ 5 units is a "noun" item, not a clause

# built-in fallback when data/script-cliches.csv is missing (same columns, minimal)
BUILTIN = [
    {"id": "greet-xin-chao", "lang": "vi", "kind": "greeting", "level": "error",
     "match": "xin chào;chào các bạn;chào mọi người;chào cả nhà;hello cả nhà", "better_vi": "Bắt đầu bằng điều người xem thấy hoặc muốn.",
     "better_en": "Open on what the viewer sees or wants."},
    {"id": "pres-xin-gioi-thieu", "lang": "vi", "kind": "presentation", "level": "error",
     "match": "xin giới thiệu;xin trân trọng giới thiệu;hôm nay chúng tôi", "better_vi": "Cho xem luôn thứ đó.",
     "better_en": "Just show the thing."},
    {"id": "greet-hello", "lang": "en", "kind": "greeting", "level": "error",
     "match": "hi everyone;hello everyone;hey guys;welcome to", "better_vi": "", "better_en": "Open on the most interesting frame."},
    {"id": "pres-proud", "lang": "en", "kind": "presentation", "level": "error",
     "match": "we are proud to present;we are pleased to introduce;introducing", "better_vi": "", "better_en": "Show it, don't announce it."},
    {"id": "cliche-uy-tin", "lang": "vi", "kind": "cliche", "level": "warn",
     "match": "uy tín;chất lượng hàng đầu;hàng đầu;chuyên nghiệp;tận tâm;giải pháp tối ưu;mang đến trải nghiệm;đẳng cấp",
     "better_vi": "Nói một chi tiết cụ thể mà hình chứng minh được.", "better_en": ""},
    {"id": "cliche-en", "lang": "en", "kind": "cliche", "level": "warn",
     "match": "world-class;leading provider;one-stop;cutting-edge;state-of-the-art;unparalleled;elevate your",
     "better_vi": "", "better_en": "Name one concrete detail the footage proves."},
    {"id": "cta-generic-vi", "lang": "vi", "kind": "generic-cta", "level": "warn",
     "match": "liên hệ ngay;ghé ngay hôm nay;đừng bỏ lỡ;mua ngay;đặt ngay;nhanh tay", "better_vi": "Nói rõ làm gì, ở đâu, khi nào.",
     "better_en": ""},
    {"id": "cta-generic-en", "lang": "en", "kind": "generic-cta", "level": "warn",
     "match": "contact us today;visit us today;don't miss out;buy now;book now;order now", "better_vi": "",
     "better_en": "Say exactly what to do, where and when."},
]

# signals that a first line hooks (SCR-02) / a middle line re-hooks (SCR-05) – folded, word-bounded
HOOK_SIGNALS = {
    "vi": ["ban", "minh", "nhin", "nhin xem", "doan", "thu", "neu", "tai sao", "vi sao", "bao nhieu", "the nao",
           "dung", "khong phai", "chua", "dau tien", "pov", "gio sang", "gio toi", "giay", "cai nay", "day la",
           "khoan", "bi mat", "sai lam", "ngo", "that ra", "ai cung", "co ai"],
    "en": ["you", "your", "look", "watch", "guess", "imagine", "why", "how", "don't", "stop", "never", "pov",
           "here's", "wait", "secret", "mistake", "nobody", "what if", "ever"],
}
REHOOK_SIGNALS = {
    "vi": ["nhung", "khoan", "that ra", "con nua", "bi mat", "doan", "tai sao", "vi sao", "hoa ra", "bat ngo",
           "quan trong nhat", "cuoi cung", "chua het", "de y", "luu y", "the ma", "vay ma"],
    "en": ["but", "wait", "here's", "turns out", "the catch", "why", "secret", "and then", "plot twist", "notice",
           "the best part", "except", "until"],
}
# a closing line that asks for something (action) and how specific it is (where / when / how)
CTA_ACTION = {
    "vi": ["ghe", "den", "dat", "goi", "nhan", "inbox", "binh luan", "luu", "theo doi", "mua", "xem", "dang ky",
           "lien he", "hoi", "thu", "chon", "ghim", "chia se", "tag", "ru"],
    "en": ["visit", "come", "book", "call", "message", "dm", "comment", "save", "follow", "buy", "order", "shop",
           "sign up", "register", "try", "tag", "share", "ask", "drop by", "pop in", "grab"],
}
CTA_SPECIFIC = {
    "vi": ["tai", "o", "so", "duong", "truoc", "link", "binh luan", "nhan", "inbox", "luu", "hotline", "ghim", "gio",
           "chu nhat", "cuoi tuan", "zalo", "bio", "ben duoi", "trong tuan", "thu bay"],
    "en": ["at", "before", "until", "link", "comment", "dm", "message", "save", "pm", "am", "saturday", "sunday",
           "weekend", "street", "bio", "below", "this week"],
}
# SCR-07 – substance. Trend labels that make Vietnamese narration sound translated (folded, word-bounded).
TREND_WORDS_VI = ["pov", "chill", "vibe", "vibes", "flex", "slay", "healing", "aesthetic", "must try", "must-try",
                  "real quick", "iconic", "best seller", "hot trend", "trendy", "check var"]
# a concrete detail: a digit, a counted unit, a price/time/place word with a number word before it, or a proper noun
NUM_WORDS = {"vi": ["hai", "ba", "bon", "nam", "sau", "bay", "tam", "chin", "muoi", "tram", "nghin", "ngan", "trieu",
                    "ty", "ti", "ruoi", "nua"],
             "en": ["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "twelve", "twenty",
                    "hundred", "thousand", "million", "half", "dozen"]}
UNIT_WORDS = {"vi": ["gio", "phut", "giay", "km", "met", "m2", "tang", "phong", "trieu", "ty", "nghin", "dong", "tuan",
                     "thang", "ngay", "nam", "can", "lo", "so", "duong", "phuong", "quan"],
              "en": ["minutes", "hours", "days", "weeks", "months", "years", "floors", "rooms", "km", "miles", "dollars",
                     "percent", "street", "am", "pm"]}
# function words / fillers that carry no information (folded) – the rest count as content
FUNCTION_WORDS = {
    "vi": set("thi la ma nha nhe a oi ha nhi thoi roi cung da dang se co khong duoc cua cho va voi nhung nen cai nay "
              "do kia day minh ban em anh chi chung toi ta nguoi ay vay the nao gi lam qua rat that luon con nua de "
              "o tai ra vao len xuong di den lai het moi mot nhu khi neu vi bi hay hoac".split()),
    "en": set("the a an and or but so to of in on at for with is are was were be been it this that these those you "
              "your i we our my me they them he she his her its just really very so then there here what how".split()),
}
INFO_MIN_PER_S = {"vi": 1.3, "en": 0.9}    # content syllables (vi) / content words (en) per second of runtime

LIST_JOIN = {"vi": r"\s+(?:và|với|cùng|hay|hoặc)\s+", "en": r"\s+(?:and|or|plus)\s+"}


def ftext(s):
    """folded words joined by single spaces with leading/trailing space – for word-bounded `in` checks."""
    return " " + " ".join(re.findall(r"[a-z0-9']+", K.fold(s))) + " "


def has_phrase(ft, phrase):
    p = ftext(phrase)
    return p.strip() != "" and p in ft


def units(s, lang):
    """syllables (vi) / words (en) as heard: '20%' counts as 3 (hai mươi phần trăm) / 2 (twenty percent)."""
    toks = re.findall(r"[\w%'’]+", str(s))
    n = 0
    for t in toks:
        if re.fullmatch(r"\d+%", t):
            n += 3 if lang == "vi" else 2
        elif re.fullmatch(r"\d{3,}", t):
            n += 3
        else:
            n += 1
    return n


def parse_script(text):
    """voice.py script.txt (## sN sections) or plain text → list of spoken lines (headings/comments removed)."""
    lines = []
    for ln in str(text or "").splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or s.startswith("//") or s.startswith("<!--"):
            continue
        s = re.sub(r"\[[^\]]*\]", "", s).strip()    # ElevenLabs v3 audio tags [whispers] are not spoken words
        if s:
            lines.append(s)
    return lines


def sentences(lines):
    """Join lines and split into sentences on . ! ? … (keep the terminator)."""
    txt = " ".join(lines)
    parts = re.findall(r"[^.!?…]+[.!?…]*", txt)
    return [p.strip() for p in parts if p.strip() and re.search(r"\w", p)]


def load_phrases(kb=None, lang="vi"):
    rows = []
    try:
        rows = (kb or K.KB()).rows("cliches")
    except Exception:          # noqa: BLE001 – fall back to the built-in list
        rows = []
    rows = rows or BUILTIN
    return [r for r in rows if (r.get("lang") or "any") in (lang, "any", "both")]


def brand_names(brand):
    """brand.json dict(s) → names to watch for at the opening ('Tiệm Lollo', 'Lollo Mart', company first line)."""
    out = []
    for b in brand if isinstance(brand, list) else [brand]:
        if not isinstance(b, dict):
            continue
        for v in (b.get("name"), (b.get("contact") or {}).get("company", "").split("|")[0]):
            v = (v or "").strip()
            if v and K.fold(v) not in [K.fold(x) for x in out]:
                out.append(v)
    return out


def concrete_details(sents, lang, brands=()):
    """SCR-07 (1): concrete details the viewer can remember – digits, counted units, proper nouns (brand excluded)."""
    found = []
    bfold = [ftext(b).strip() for b in brands if ftext(b).strip()]
    for s in sents:
        txt = s
        for b in brands:
            txt = re.sub(re.escape(b), " ", txt, flags=re.I)
        ft = ftext(txt)
        for b in bfold:
            ft = ft.replace(f" {b} ", " ")
        if re.search(r"\d", txt):
            found.append(re.search(r"\d[\d.,]*\s*\S*", txt).group(0).strip())
            continue
        toks = ft.split()
        for i, t in enumerate(toks[:-1]):
            if t in NUM_WORDS[lang] and (toks[i + 1] in UNIT_WORDS[lang] or lang == "en"):
                found.append(f"{t} {toks[i + 1]}")
                break
        else:
            raw = re.findall(r"[\w’']+", txt)
            for j, w in enumerate(raw[1:], 1):
                if w[:1].isupper() and not w.isupper() and w not in ("I",) and not re.search(r"[.!?…]\s*$", " ".join(raw[:j])):
                    found.append(w)
                    break
    return found


def info_rate(sents, lang, duration):
    """SCR-07: content units (syllables vi / words en minus function words) per second of runtime."""
    if not duration:
        return None
    n = 0
    for s in sents:
        for w in re.findall(r"[a-z0-9%']+", K.fold(s)):
            if w not in FUNCTION_WORDS[lang]:
                n += 1
    return n / float(duration)


def brand_first_allowed(style):
    """Kiểu kịch bản cho phép mở/kết bằng tên thương hiệu (cột `brand_first` = allowed, vd corporate-statement)."""
    return bool(style) and str(style.get("brand_first") or "").strip().lower() in ("allowed", "yes", "true", "1")


def check(lines, lang="vi", brands=(), duration=None, style=None, kb=None, first_end_s=None, allow_trend=False,
          approved=False, approved_by="", genre=None):
    """→ {"errors": [...], "warnings": [...], "infos": [...], "stats": {...}}. `lines` = spoken lines in order.

    approved=True (plan.script.approved – kịch bản khách đã duyệt, đọc nguyên văn – SCR-08): mọi lỗi/cảnh báo về CÁCH VIẾT
    (SCR-02/03/05/06/07: câu mở, tên thương hiệu, sáo ngữ, câu dài, liệt kê, kêu gọi…) thành thông tin – không ai được
    viết lại lời khách đã duyệt. Từ cấm của thương hiệu (DAT-03) do validate.py kiểm riêng, vẫn là lỗi."""
    res = _check(lines, lang, brands, duration, style, kb, first_end_s, allow_trend, genre)
    if approved:
        who = f" ({approved_by})" if approved_by else ""
        res["infos"] = [f"[kịch bản khách đã duyệt{who} – giữ nguyên văn] {m}" for m in res["errors"] + res["warnings"]] + res["infos"]
        res["errors"], res["warnings"] = [], []
        res["stats"]["approved"] = True
    return res


def _check(lines, lang="vi", brands=(), duration=None, style=None, kb=None, first_end_s=None, allow_trend=False,
           genre=None):
    errs, warns, infos = [], [], []
    sents = sentences(lines)
    if not sents:
        return {"errors": [], "warnings": [], "infos": [], "stats": {"sentences": 0}}
    # SCR-09: thể loại (data/genres.csv) – câu mở / phải có / cấm theo thể loại; câu mở đạt luật thể loại thì bỏ cảnh báo «chưa có móc»
    grow = GN.get(genre) if isinstance(genre, str) else genre
    gres = GN.check(sents, grow, lang) if grow else ([], [], [], False)
    phrases = load_phrases(kb, lang)
    first = sents[0]
    ff = ftext(first)
    last_ft = ftext(sents[-1])
    total_units = sum(units(s, lang) for s in sents)

    # --- phrases (clichés, presentation, greetings, hype, generic CTA)
    seen, generic_cta = set(), False
    for i, s in enumerate(sents):
        fs = ftext(s)
        for r in phrases:
            for p in K.split_list(r.get("match", "")):
                if not has_phrase(fs, p) or (r.get("id"), i) in seen:
                    continue
                kind, level = r.get("kind", "cliche"), r.get("level", "warn")
                if kind == "spec-dump" and (grow or {}).get("allow_specs") == "yes":
                    continue       # SCR-09: giới thiệu / review / bản tin / doanh nghiệp phải nói số (giá, diện tích, ngày)
                better = r.get("better_vi" if lang == "vi" else "better_en") or r.get("better_en") or r.get("better_vi") or ""
                if kind == "generic-cta":
                    if i != len(sents) - 1 or any(has_phrase(fs, x) for x in CTA_SPECIFIC[lang]) or re.search(r"\d", s):
                        continue
                    warns.append(f"SCR-06: lời kêu gọi chung chung «{p}» – {better or 'nói rõ làm gì, ở đâu, khi nào'}")
                    generic_cta = True
                elif kind == "greeting":
                    msg = f"SCR-02: chào hỏi «{p}» – {better or 'mở bằng điều người xem thấy hoặc muốn'}"
                    (errs if i == 0 else warns).append(msg)
                else:
                    tag = "SCR-02" if (kind == "presentation" and i == 0) else "SCR-03"
                    msg = f"{tag}: «{p}» ({kind}) trong câu {i + 1} – {better or 'nói điều cụ thể hình chứng minh được'}"
                    (errs if level == "error" else warns).append(msg)
                seen.add((r.get("id"), i))

    # --- brand name at the opening (SCR-02)
    bf_ok = brand_first_allowed(style)
    for name in brands:
        fn = ftext(name).strip()
        if not fn:
            continue
        if ff.strip().startswith(fn) and bf_ok:
            infos.append(f"SCR-02: câu mở bắt đầu bằng tên thương hiệu «{name}» – kiểu «{style.get('id')}» cho phép (tuyên bố doanh nghiệp)")
        elif ff.strip().startswith(fn):
            errs.append(f"SCR-02: câu mở bắt đầu bằng tên thương hiệu «{name}» – mở bằng sản phẩm/cảnh/điều người xem "
                        f"muốn; tên thương hiệu để giữa hoặc cuối (hoặc trên hình)")
        elif f" {fn} " in ff and not bf_ok:
            warns.append(f"SCR-02: tên thương hiệu «{name}» đã có trong câu mở – cân nhắc để hình/biển hiệu nói thay, "
                         f"dành câu mở cho điều người xem muốn")

    # --- hook within ~2 s (SCR-02)
    fu = units(first, lang)
    if first_end_s is not None and first_end_s > HOOK_SECONDS + 0.5:
        warns.append(f"SCR-02: câu mở kết thúc ở {first_end_s:.1f} s – câu mở phải nghe trọn trong ~{HOOK_SECONDS:g} s")
    elif fu > HOOK_UNITS[lang] + 2:
        warns.append(f"SCR-02: câu mở dài {fu} {'âm tiết' if lang == 'vi' else 'words'} (> {HOOK_UNITS[lang]}) – "
                     f"không nghe trọn trong 2 s; cắt ngắn hoặc tách đôi")
    if not (gres[3] or "?" in first or re.search(r"\d", first) or any(has_phrase(ff, x) for x in HOOK_SIGNALS[lang])):
        warns.append("SCR-02: câu mở chưa có móc (câu hỏi, con số, «bạn/mình», đối lập, lời mời nhìn, tình huống cụ thể) – "
                     "đọc như câu thông báo")

    # --- sentence length + noun lists (SCR-03)
    for i, s in enumerate(sents):
        u = units(s, lang)
        if u > MAX_UNITS[lang]:
            warns.append(f"SCR-03: câu {i + 1} dài {u} {'âm tiết' if lang == 'vi' else 'words'} (> {MAX_UNITS[lang]}) – "
                         f"tách thành câu ngắn, một ý một câu: «{K._short(s, 60)}»")
        items = [x for x in re.split(r"\s*[,;]\s*|" + LIST_JOIN[lang], s.strip(" .!?…")) if x.strip()]
        short_items = [x for x in items if units(x, lang) <= LIST_ITEM_MAX]
        if len(items) >= 3 and len(short_items) >= 3:
            warns.append(f"SCR-03: câu {i + 1} liệt kê {len(items)} thứ («{K._short(s, 60)}») – nghe như đọc danh mục; "
                         f"chọn một thứ và nói vì sao người xem muốn nó")
        specs = re.findall(r"\d+(?:[.,]\d+)?\s*(?:m2|m²|m|mm|cm|kg|tầng|phòng|km|ha|sqm|sq|ft|%)\b", s, flags=re.I)
        if len(specs) >= 3 and (grow or {}).get("allow_specs") != "yes":
            warns.append(f"SCR-03: câu {i + 1} đọc {len(specs)} thông số – để số trên hình, lời nói nói ý nghĩa của số")

    # --- hype / presentation voice
    bangs = sum(1 for s in sents if s.endswith("!"))
    if bangs >= 2 and bangs >= len(sents) / 2:
        warns.append(f"SCR-03: {bangs}/{len(sents)} câu kết bằng «!» – giọng rao hàng; nói như kể cho một người bạn")
    we = sum(ftext(s).count(" chung toi " if lang == "vi" else " we ") for s in sents)
    if we >= 2:
        warns.append(f"SCR-03: «{'chúng tôi' if lang == 'vi' else 'we'}» xuất hiện {we} lần – giọng thuyết trình; "
                     f"nói về người xem («bạn») hoặc kể bằng ngôi «mình»")

    # --- re-hook in long-ish shorts (SCR-05)
    if duration and duration >= REHOOK_MIN_S and len(sents) >= 4 and (grow or {}).get("rehook") != "no":
        acc, mids = 0, []
        for s in sents:
            u = units(s, lang)
            if 0.25 * total_units <= acc <= 0.8 * total_units:
                mids.append(s)
            acc += u
        if not any("?" in s or any(has_phrase(ftext(s), x) for x in REHOOK_SIGNALS[lang]) for s in mids):
            warns.append(f"SCR-05: video {duration:g} s chưa có câu kéo lại giữa video (câu hỏi, «nhưng», «khoan», "
                         f"điều bất ngờ) – thêm một câu ở khoảng {duration * 0.4:.0f}–{duration * 0.6:.0f} s")

    # --- style consistency
    if style and (style.get("voice") or "") == "text-only" and sents:
        warns.append(f"SCR-04: kiểu kịch bản «{style.get('id')}» là chỉ chữ + nhạc nhưng có lời dẫn – bỏ lời dẫn hoặc đổi kiểu")

    # --- SCR-07: substance – a concrete detail, natural Vietnamese (no trend labels), enough information
    details = concrete_details(sents, lang, brands)
    if len(sents) >= 3 and not details:
        warns.append("SCR-07: kịch bản không có chi tiết cụ thể nào (con số, tên riêng, giờ, giá, khoảng cách… do khách "
                     "cung cấp) – người xem không nhớ được gì; thêm một điều thật mà người xem chưa biết")
    if lang == "vi" and not allow_trend:
        used = []
        for s in sents:
            fs = ftext(s)
            used += [w for w in TREND_WORDS_VI if has_phrase(fs, w) and w not in used]
        if used:
            warns.append(f"SCR-07: nhãn trend tiếng Anh trong lời Việt ({', '.join('«' + w + '»' for w in used)}) – nghe "
                         f"gượng, như dịch; nói như người bán/người dùng thật (đặt plan.script.allowTrendWords khi kênh "
                         f"thật sự dùng các từ này)")
    rate = info_rate(sents, lang, duration)
    if rate is not None and duration >= 8 and rate < INFO_MIN_PER_S[lang]:
        warns.append(f"SCR-07: kịch bản mỏng – {rate:.1f} {'âm tiết' if lang == 'vi' else 'words'} có nghĩa/giây cho "
                     f"{duration:g} s (< {INFO_MIN_PER_S[lang]:g}); nói thêm lý do mua, điểm khác, chi tiết thật – "
                     f"không phải thêm chữ đệm")

    # --- CTA present?
    if len(sents) >= 3 and not generic_cta and "?" not in sents[-1] \
            and not any(has_phrase(last_ft, x) for x in CTA_ACTION[lang] + CTA_SPECIFIC[lang]):
        warns.append("SCR-06: câu cuối chưa nói người xem làm gì tiếp (ở đâu / khi nào / bình luận / lưu / nhắn) – "
                     "bỏ qua nếu khung kết đã ghi rõ")
    errs, warns, infos = errs + gres[0], warns + gres[1], infos + gres[2]
    return {"errors": errs, "warnings": warns, "infos": infos,
            "stats": {"sentences": len(sents), "units": total_units, "first_units": fu,
                      "genre": (grow or {}).get("id"),
                      "unit": "syllables" if lang == "vi" else "words", "details": details[:6],
                      "info_per_s": round(rate, 2) if rate is not None else None}}


def plan_lines(plan):
    """plan.json → (spoken lines, end time of the first sentence or None)."""
    voice = (plan.get("audio") or {}).get("voice") or []
    lines = [v.get("text", "") for v in voice if v.get("text")]
    words = plan.get("words") or []
    first_end = None
    if words:
        for w in words:
            if re.search(r"[.!?…]$", w.get("w", "")):
                first_end = w.get("e")
                break
        if not lines:
            lines = [" ".join(w.get("w", "") for w in words)]
    return lines, first_end


def check_plan(plan, brand=None, kb=None, lang=None):
    """validate.py hook: same checks on plan.json. Returns the check() dict (empty when the plan has no narration)."""
    lines, first_end = plan_lines(plan)
    if not lines:
        return {"errors": [], "warnings": [], "infos": [], "stats": {"sentences": 0}}
    lang = lang or plan.get("locale") or (plan.get("prefs") or {}).get("lang") or "vi"
    lang = "en" if str(lang).startswith("en") else "vi"
    sc = plan.get("script") or {}
    style = None
    if sc.get("style"):
        try:
            style = (kb or K.KB()).get("script", sc["style"])
        except Exception:      # noqa: BLE001
            style = None
        style = style or {"id": sc["style"], "voice": sc.get("voice", "")}
    res = check(lines, lang, brand_names(brand) if brand else [], plan.get("duration"), style, kb, first_end,
                allow_trend=bool(sc.get("allowTrendWords")), approved=bool(sc.get("approved")),
                approved_by=str(sc.get("approvedBy") or ""), genre=sc.get("genre") or None)
    if not sc.get("style"):
        res["warnings"].append("SCR-01: plan chưa ghi «script.style» (kiểu kịch bản) – chọn trong brainstorm.py "
                               "(data/script-styles.csv) để lời dẫn không thành bài thuyết trình")
    return res


def main():
    ap = argparse.ArgumentParser(description="Kiểm kịch bản lời dẫn (câu mở, sáo ngữ, câu dài, liệt kê, kêu gọi)")
    ap.add_argument("script", nargs="?", help="script.txt (định dạng voice.py) hoặc văn bản thường")
    ap.add_argument("--text", help="kiểm trực tiếp một đoạn văn bản")
    ap.add_argument("--lang", choices=["vi", "en"], default="vi")
    ap.add_argument("--brand", help="brand.json (lấy tên thương hiệu để bắt lỗi mở bằng tên)")
    ap.add_argument("--brand-name", action="append", default=[], help="tên thương hiệu (lặp lại được)")
    ap.add_argument("--duration", type=float, help="thời lượng video (giây) – để kiểm câu kéo lại")
    ap.add_argument("--style", help="id kiểu kịch bản trong data/script-styles.csv")
    ap.add_argument("--genre", help="thể loại trong data/genres.csv (SCR-09), vd quang-cao-dich-vu, review, ban-tin")
    ap.add_argument("--allow-trend-words", action="store_true", help="kênh thật sự dùng «POV/chill/vibe…» (SCR-07)")
    ap.add_argument("--approved", action="store_true",
                    help="kịch bản khách đã duyệt (SCR-08): lỗi/cảnh báo cách viết chỉ là thông tin – giữ nguyên văn")
    ap.add_argument("--approved-by", default="", help="ai duyệt (ghi kèm thông tin)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.script and not a.text:
        ap.error("cần script.txt hoặc --text")
    text = a.text if a.text else open(a.script, encoding="utf-8").read()
    names = list(a.brand_name)
    if a.brand:
        with open(a.brand, encoding="utf-8") as f:
            names += brand_names(json.load(f))
    kb = K.KB()
    style = kb.get("script", a.style) if a.style else None
    res = check(parse_script(text), a.lang, names, a.duration, style, kb, allow_trend=a.allow_trend_words,
                approved=a.approved, approved_by=a.approved_by, genre=a.genre)
    if a.json:
        print(json.dumps({"ok": not res["errors"], **res}, ensure_ascii=False, indent=2))
    else:
        for m in res["errors"]:
            print(f"  ✗ {m}")
        for m in res["warnings"]:
            print(f"  ! {m}")
        for m in res.get("infos", []):
            print(f"  · {m}")
        st = res["stats"]
        print(f"{'ĐẠT' if not res['errors'] else 'CHƯA ĐẠT'}: {len(res['errors'])} lỗi, {len(res['warnings'])} cảnh báo – "
              f"{st.get('sentences', 0)} câu, {st.get('units', 0)} {st.get('unit', '')}"
              + (f" (≈{st['units'] / 4:.1f} s ở 4 âm tiết/s)" if a.lang == "vi" and st.get("units") else
                 f" (≈{st['units'] / 2.5:.1f} s at 2.5 words/s)" if st.get("units") else ""))
    sys.exit(1 if res["errors"] else 0)


if __name__ == "__main__":
    main()
