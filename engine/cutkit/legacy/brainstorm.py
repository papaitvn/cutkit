"""brainstorm – từ một câu mô tả (brief) + cảnh quay đã quét → đề xuất cả video và storyboard để người dùng duyệt.

Usage:
  .venv/bin/python -I scripts/brainstorm.py "<brief>" [--work work/<slug>] [--platform tiktok] [--duration 45]
                                            [--lang vi|en] [--template T] [--mode M] [--brand <slug>] [--out] [--json]

What it does :
  1. Infers the video type from the brief (+ clip `desc` and transcripts from work/<slug>/ingest/clips.json).
  2. Picks platform, aspect/format, duration, template + mode, story structure, 2–3 hook options, caption style and
     music mood – each with a "why" line and runner-up alternatives.
  3. Storyboard: expands the structure's beats into timed beats over the target duration. Per beat: purpose,
     a narration *slot* (template text, never invented facts), the best matching real clips (BM25 on desc,
     transcript and tags against the beat purpose; each clip used once; beats without matching footage are
     flagged), camera move + transition (from the CSVs, restricted to what the template supports) and the
     components/overlays to use.
  4. Adds relevant RULES.md rules and the avoid lists as warnings.
  5. --out (needs --work): writes <work>/storyboard.md (for the user to approve) and <work>/plan.draft.json
     (PLAN_SCHEMA: shots with clip + in, sections, overlays with ‹placeholder› text; no voice/words yet), then
     checks the draft with validate.py rules (no file checks).

Works with whatever rows exist in data/*.csv: missing tables fall back to Cutkit's built-in defaults
(5-step story from SKILL.md, doc-concrete-short, push-in moves, wipe at section changes).
All output is a recommendation – it never overrides the user or RULES.md.

Cutkit knowledge engine – see scripts/kbcore.py.
"""
import argparse
import io
import json
import os
import re
import sys

from cutkit.kb import kbcore as K  # noqa: E402
from cutkit.kb import genres as GN  # noqa: E402
from cutkit.core import dvcommon as C  # noqa: E402

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ROOT = K.ROOT
TEMPLATE_ENGINE = {"doc-concrete-short": "remotion", "look-hf": "hyperframes"}
MODES = ("chac-chan", "nang-luong", "sang-trong")
MOVES = {"in", "out", "punch", "still", "auto"}
TRANS_ALL = {"cut", "wipe", "dip", "whip", "leak", "flash", "blur", "block", "punch"}
TRANS_BY_TEMPLATE = {"doc-concrete-short": TRANS_ALL - {"block"}, "look-hf": TRANS_ALL}
OVERLAYS_BY_TEMPLATE = {
    "doc-concrete-short": {"hook", "title", "callout", "checklist", "stat", "word", "lower", "freeze", "endcard",
                           "tags"},
    "look-hf": {"hook", "title", "callout", "checklist", "stat", "word", "lower", "endcard"},   # ideas only – the agent writes film.json
}
COMPONENT_TO_TRANS = {"punchcut": "punch"}
LIGHT_FX = {"leak", "flash"}
PH = "‹{}›"       # placeholder wrapper: text the agent/user must fill in

# Beat roles: classify a beat by its id (then purpose) → clip-query expansion + default treatment.
ROLE_ID_WORDS = [
    ("hook", ["hook", "open", "opening", "opener", "tease", "teaser", "mo", "mo dau", "cau mo", "intro hook"]),
    ("cta", ["cta", "call to action", "keu goi", "lien he", "contact", "endcard", "end card", "outro",
             "subscribe"]),
    ("result", ["result", "results", "payoff", "reveal", "after", "transformation", "callback", "climax", "finale",
                "summary", "ket qua", "tong ket", "resolution", "outcome", "benefit", "recap", "verdict"]),
    ("problem", ["problem", "pain", "before", "challenge", "conflict", "van de", "truoc", "agitate"]),
    ("cred", ["credibility", "cred", "authority", "trust", "proof", "uy tin", "intro", "introduce", "who", "context",
              "setup", "boi canh", "gioi thieu", "social proof", "about", "evidence"]),
]
# Purpose text is only a fallback and must be specific ("the main work in action" is not a CTA).
ROLE_PURPOSE_WORDS = [
    ("hook", ["stop the scroll", "scroll stop", "cau mo", "giu nguoi xem"]),
    ("cta", ["call to action", "keu goi", "lien he", "contact us"]),
    ("problem", ["problem", "pain point", "van de"]),
    ("cred", ["credibility", "uy tin", "who is doing"]),
]
# Extra words per role for the camera / transition queries (CSV keywords are English).
ROLE_CAMERA = {"hook": "reveal wide dramatic establishing", "cred": "people focus subject", "point": "detail focus subject",
               "problem": "detail tension", "result": "reveal context wide result finished", "cta": "hold"}
ROLE_TRANS = {"hook": "", "cred": "same idea continuity", "point": "new section chapter step change",
              "problem": "contrast", "result": "pause breath before the result payoff time jump",
              "cta": "end pause"}
ROLE_QUERY = {
    "hook": "toàn cảnh drone trên cao wide aerial dramatic ấn tượng hành động action hoàn thiện kết quả result",
    "cred": "kỹ sư đội ngũ người quản lý nói trước camera team engineer manager văn phòng office công ty giới thiệu",
    "point": "cận cảnh thi công làm việc quy trình kiểm tra công nhân thiết bị close-up work process detail",
    "problem": "vấn đề lỗi hư hỏng nứt khó khăn problem damage crack",
    "result": "hoàn thiện kết quả toàn cảnh đẹp hoàng hôn finished completed result final wide",
    "cta": "logo biển hiệu cổng văn phòng office sign brand",
}
ROLE_LABEL = {
    "vi": {"hook": "Mở đầu", "cred": "Uy tín / bối cảnh", "point": "Ý chính", "problem": "Vấn đề",
           "result": "Kết quả", "cta": "Kêu gọi"},
    "en": {"hook": "Hook", "cred": "Credibility / context", "point": "Main point", "problem": "Problem",
           "result": "Result", "cta": "Call to action"},
}
DEFAULT_MOVE = {"hook": "in", "cred": "in", "point": "in", "problem": "in", "result": "out", "cta": "in"}
DEFAULT_TRANS = {"hook": "cut", "cred": "cut", "point": "wipe", "problem": "cut", "result": "dip", "cta": "dip"}
# ≈ narration pace for the word budget. VO-04: ~4 syllables/s (vi). The user's reference shorts speak 4.3–5.4 syl/s for
# 86–95% of the runtime (SCR-07, docs/scripting/real-estate-references.md); the old 3.0 × 0.8 budget (2.4 syl/s) made thin scripts.
WORDS_PER_S = {"vi": 4.0, "en": 2.6}
BUDGET_FILL = 0.85                       # share of each beat filled with speech (breaths, cuts, the end card)

DEFAULT_STORY = {"id": "cutkit-five-step", "name": "Cutkit five-step", "name_vi": "Khung 5 bước cutkit",
                 "beats": "hook:7:stop the scroll – strongest image and one line (≤3 s);"
                          "credibility:13:one line of credibility – who is doing this;"
                          "points:50:each idea one shot – only what the footage proves;"
                          "result:18:the result calls back the opening line;cta:12:call to action",
                 "_builtin": True}
# SCR-01: when data/script-styles.csv is missing – a spoken, one-viewer narration (never a feature-list presentation)
DEFAULT_SCRIPT_STYLE = {"id": "talk-to-one-friend", "name": "Talking to one friend", "name_vi": "Kể cho một người bạn",
                        "voice": "vo", "pov": "second-person", "tone": "warm, plain, spoken",
                        "sentence_rules": "≤ 12 syllables per sentence; one idea per line; no lists of 3+ nouns",
                        "hook_types": "", "cta_style": "one specific next step (where/when) said like advice",
                        "avoid": "presentation phrases; brand name as the first words; greetings", "_builtin": True}
SHEET_COLS = (("beats_15", 15), ("beats_30", 30), ("beats_60", 60))   # timed beat sheets in story-structures.csv
REHOOK_IDS = {"rehook", "re-hook", "turn", "twist", "but", "reveal", "catch", "switch", "but-then"}
DEFAULT_TYPE = {"id": "generic-narrated", "name": "Narrated short from footage", "name_vi": "Video lời dẫn từ cảnh quay",
                "template": "doc-concrete-short", "pace": "medium", "voice": "ai_narration", "_builtin": True}

L = {
    "vi": {
        "title": "Storyboard đề xuất", "draft_note": "Bản nháp do máy đề xuất để anh/chị duyệt. Chưa có lời đọc thật: "
        "chữ trong ‹…› là chỗ trống sẽ viết sau, chỉ nói điều cảnh quay chứng minh được.",
        "brief": "Yêu cầu", "summary": "Tóm tắt lựa chọn", "choice": "Hạng mục", "pick": "Đề xuất", "why": "Vì sao",
        "alts": "Phương án khác", "vtype": "Loại video", "platform": "Nền tảng", "format": "Khung hình",
        "duration": "Thời lượng", "template": "Mẫu dựng", "story": "Cấu trúc câu chuyện", "captions": "Phụ đề",
        "music": "Nhạc", "hooks": "Chọn một câu mở đầu", "formula": "Công thức", "example": "Ví dụ",
        "visual": "Hình 0–2 s", "timeline": "Dòng thời gian", "beats": "Từng đoạn", "purpose": "Mục đích",
        "narration": "Lời gợi ý", "words": "chữ", "footage": "Cảnh quay", "move": "Máy quay", "trans": "Chuyển cảnh",
        "comps": "Chữ / thành phần", "optional": "Tùy chọn thêm", "no_footage": "Chưa có cảnh phù hợp – cần quay thêm "
        "hoặc chọn tay", "weak": "khớp yếu – nên xem lại", "warnings": "Lưu ý & luật phải theo",
        "approve": "Cần anh/chị xác nhận", "time": "Thời gian", "beat": "Đoạn", "clips": "Cảnh",
        "none": "—", "no_work": "Chưa có thư mục cảnh quay (--work) – chưa chọn cảnh.", "endcard": "khung kết (logo, "
        "hotline, địa chỉ lấy từ thương hiệu)", "real_voice": "dùng lời thật trong clip", "from_clip": "dựa trên cảnh",
        "say_about": "Nói về", "mode": "chế độ", "approve_items": [
            "Loại video, nền tảng và thời lượng có đúng ý không?", "Cách video nói (kiểu kịch bản, có/không lời dẫn) đã hợp chưa?",
            "Chọn 1 trong các câu mở đầu ở trên (hoặc đưa câu khác).",
            "Thứ tự các đoạn và cảnh quay đã hợp lý chưa? Đoạn nào thiếu cảnh?",
            "Số liệu, tên người, chức danh: anh/chị cung cấp (máy không tự bịa).",
            "Đồng ý thì agent sẽ viết lời dẫn, rồi cho nghe thử giọng."],
        "files": "Tệp", "src_rules": "RULES.md", "chosen_by_user": "anh/chị chỉ định",
        "style": "Phong cách / Style", "style_short": "Phong cách", "typo": "Phông chữ", "grade": "Màu hình",
        "palette": "Màu thương hiệu", "text_t": "Cách đặt chữ", "motion": "Chuyển động", "pace": "Nhịp",
        "refs": "Tham khảo", "built": "Dựng bằng", "status": {"ready": "✅ dựng được ngay",
        "adaptable": "🟡 chỉ chuyển thể được (chưa có mẫu sẵn)", "not-yet": "⛔ chưa làm được"},
        "closest": "Gần nhất đã sẵn", "style_lists": "Chuyển cảnh / máy quay của phong cách", "g_rules": "Luật (RULES.md)",
        "g_avoid": "Cần tránh", "g_tech": "Kỹ thuật (nền tảng, phụ đề, âm thanh)", "g_data": "Dữ liệu & cảnh quay",
        "no_style": "Chưa có data/styles.csv – chọn theo loại video.", "star": "★ = do phong cách chọn",
    },
    "en": {
        "title": "Proposed storyboard", "draft_note": "Machine-proposed draft for your approval. No narration yet: "
        "text in ‹…› is a slot to be written later, saying only what the footage proves.",
        "brief": "Brief", "summary": "Choices at a glance", "choice": "Item", "pick": "Proposal", "why": "Why",
        "alts": "Alternatives", "vtype": "Video type", "platform": "Platform", "format": "Frame", "duration": "Length",
        "template": "Template", "story": "Story structure", "captions": "Captions", "music": "Music",
        "hooks": "Pick one opening hook", "formula": "Formula", "example": "Example", "visual": "Frames 0–2 s",
        "timeline": "Timeline", "beats": "Beat by beat", "purpose": "Purpose", "narration": "Suggested line",
        "words": "words", "footage": "Footage", "move": "Camera", "trans": "Transition", "comps": "Text / components",
        "optional": "Optional extra", "no_footage": "No matching footage – shoot more or pick by hand",
        "weak": "weak match – please check", "warnings": "Notes & rules to follow", "approve": "Please confirm",
        "time": "Time", "beat": "Beat", "clips": "Clips", "none": "—",
        "no_work": "No footage folder (--work) given – clips not chosen yet.",
        "endcard": "end card (logo, hotline, address from the brand)", "real_voice": "use the real speech in clip",
        "from_clip": "based on shot", "say_about": "About", "mode": "mode", "approve_items": [
            "Are the video type, platform and length right?", "Is the way the video talks (script style, voice-over or not) right?",
            "Pick one of the hooks above (or give your own).",
            "Is the beat order and footage right? Which beats lack footage?",
            "Numbers, names, job titles: you provide them (nothing is invented).",
            "Once approved the agent writes the narration and plays a voice sample."],
        "files": "Files", "src_rules": "RULES.md", "chosen_by_user": "you specified",
        "style": "Phong cách / Style", "style_short": "Style", "typo": "Typography", "grade": "Colour grade",
        "palette": "Brand colours", "text_t": "Text treatment", "motion": "Motion", "pace": "Pace",
        "refs": "References", "built": "Built with", "status": {"ready": "✅ ready to build",
        "adaptable": "🟡 adaptable only (no ready template)", "not-yet": "⛔ not possible yet"},
        "closest": "Closest ready style", "style_lists": "Style's transitions / camera", "g_rules": "Rules (RULES.md)",
        "g_avoid": "Avoid", "g_tech": "Technical (platform, captions, audio)", "g_data": "Data & footage",
        "no_style": "No data/styles.csv yet – choices follow the video type.", "star": "★ = picked by the style",
    },
}


# ------------------------------------------------------------------ helpers
def pick_name(row, lang):
    if not row:
        return ""
    if lang == "vi":
        return row.get("name_vi") or row.get("name") or row.get("id", "")
    return row.get("name") or row.get("name_vi") or row.get("id", "")


def col(row, base, lang):
    """Language-specific column (formula_vi / formula_en …) with fallback to the other language."""
    order = [f"{base}_{lang}", f"{base}_{'en' if lang == 'vi' else 'vi'}", base]
    for k in order:
        if row.get(k):
            return row[k]
    return ""


def terms(matched, n=6):
    """Readable matched terms: bigrams ('do be' + 'be tong' → 'do be tong') first, then leftover unigrams."""
    if not matched:
        return ""
    bi = [t.split("_") for t in matched if "_" in t]
    phrases = []
    for a, b in bi:          # chain adjacent bigrams into phrases
        for ph in phrases:
            if ph[-1] == a:
                ph.append(b)
                break
        else:
            phrases.append([a, b])
    covered = {w for ph in phrases for w in ph}
    out = [" ".join(ph) for ph in phrases] + [t for t in matched if "_" not in t and t not in covered]
    return ", ".join(out[:n])


def fmt_t(t):
    m, s = divmod(max(0.0, t), 60)
    return f"{int(m)}:{s:04.1f}"


# Ids that mean "the ending / ask" only when they are the LAST beat (STAR's "action" mid-video is the work itself).
LAST_CTA_IDS = {"action", "direct", "invite", "signoff", "sign off", "close", "thanks", "outro", "exit", "forward"}


def classify_beats(beats):
    """Role per beat, position-aware: a short unclassified first beat is the hook; a closing id last is the CTA."""
    roles = [classify_beat(b["id"], b["purpose"]) for b in beats]
    if beats and roles[0] == "point" and (beats[0]["pct"] or 100) <= 15 and len(beats) > 2:
        roles[0] = "hook"
    if len(beats) > 1 and roles[-1] != "cta":
        fid = " ".join(re.findall(r"[a-z]+", K.fold(beats[-1]["id"])))
        if fid in LAST_CTA_IDS:
            roles[-1] = "cta"
    return roles


def classify_beat(beat_id, purpose):
    fid = " " + " ".join(re.findall(r"[a-z]+", K.fold(beat_id))) + " "
    for role, ws in ROLE_ID_WORDS:
        if any(f" {w} " in fid for w in ws):
            return role
    fp = " " + " ".join(re.findall(r"[a-z]+", K.fold(purpose))) + " "
    for role, ws in ROLE_PURPOSE_WORDS:
        if any(f" {w} " in fp for w in ws):
            return role
    return "point"


def parse_beats(s):
    beats = []
    for part in K.split_list(s):
        m = re.match(r"^\s*([^:()]+?)\s*[:(]\s*(\d+(?:[.,]\d+)?)\s*%?\s*\)?\s*[:\-–]?\s*(.*)$", part)
        if m:
            beats.append({"id": m.group(1).strip(), "pct": float(m.group(2).replace(",", ".")),
                          "purpose": m.group(3).strip()})
        else:
            bid, _, purpose = part.partition(":")
            beats.append({"id": bid.strip(), "pct": None, "purpose": purpose.strip()})
    if not beats:
        return []
    known = [b["pct"] for b in beats if b["pct"]]
    fill = (100 - sum(known)) / max(1, len([b for b in beats if not b["pct"]])) if len(known) < len(beats) else 0
    for b in beats:
        b["pct"] = b["pct"] or max(5.0, fill or 100 / len(beats))
    tot = sum(b["pct"] for b in beats)
    for b in beats:
        b["pct"] = b["pct"] * 100 / tot
    return beats


def parse_timed_beats(s):
    """'hook@0-2:purpose;turn@2-6:…' (seconds) → beats with pct (same shape as parse_beats) + t0/t1 of the sheet."""
    out = []
    for part in K.split_list(s):
        m = re.match(r"^\s*([^@:]+?)\s*@\s*(\d+(?:[.,]\d+)?)\s*[-–]\s*(\d+(?:[.,]\d+)?)\s*s?\s*:?\s*(.*)$", part)
        if not m:
            continue
        t0, t1 = float(m.group(2).replace(",", ".")), float(m.group(3).replace(",", "."))
        if t1 > t0:
            out.append({"id": m.group(1).strip(), "t0": t0, "t1": t1, "purpose": m.group(4).strip()})
    tot = sum(b["t1"] - b["t0"] for b in out)
    for b in out:
        b["pct"] = (b["t1"] - b["t0"]) * 100 / tot
    return out


def pick_sheet(row, D):
    """Nearest timed beat sheet (beats_15/30/60) for duration D → (column, beats) or (None, [])."""
    best = None
    for colname, n in SHEET_COLS:
        b = parse_timed_beats((row or {}).get(colname, ""))
        if b and (best is None or abs(D - n) < abs(D - best[2])):
            best = (colname, b, n)
    return (best[0], best[1]) if best else (None, [])


_TAIL = {"vi": {"cho", "của", "và", "được", "những", "các", "một", "là", "với", "ở", "tại", "thì", "mà"},
         "en": {"the", "a", "an", "of", "for", "to", "and", "with", "in", "on", "at", "is", "your"}}


def short_text(line, lang, n=5):
    """On-screen version of a spoken hook: ≤ n words, never ending on a function word (CAP-01)."""
    ws = re.sub(r"[.!?…,:;“”«»\"]", "", line or "").split()[:n]
    while len(ws) > 1 and ws[-1].lower() in _TAIL[lang]:
        ws.pop()
    return " ".join(ws).upper()


def fmt_style_voice(v, lang):
    names = {"vi": {"vo": "lời dẫn", "text-only": "chỉ chữ + nhạc/âm thật (không lời dẫn)", "dialogue": "hội thoại",
                    "on-camera": "người nói trước máy", "mixed": "người thật + lời dẫn"},
             "en": {"vo": "voice-over", "text-only": "on-screen text + music/natural sound (no voice-over)",
                    "dialogue": "dialogue", "on-camera": "on-camera speaker", "mixed": "real speech + voice-over"}}
    return names[lang].get(v, v or "")


def mid(rng, default):
    if not rng:
        return default
    return (rng[0] + rng[1]) / 2


def first_number(s):
    r = K.parse_range(s)
    return r[0] if r else None


def brief_duration(brief):
    f = K.fold(brief)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(phut|min|minute|minutes|p)\b", f)
    if m:
        return float(m.group(1).replace(",", ".")) * 60
    m = re.search(r"(\d+)\s*(s|giay|sec|secs|second|seconds)\b", f)
    if m:
        return float(m.group(1))
    return None


def phrase_in(text_folded, phrase):
    p = " ".join(re.findall(r"[a-z0-9]+", K.fold(phrase)))
    return bool(p) and f" {p} " in text_folded


# ------------------------------------------------------------------ engine
class Brainstorm:
    def __init__(self, kb, brief, work=None, platform=None, duration=None, lang="vi", template=None, mode=None,
                 brand=None, style=None, captions=None, music=None, why=None, typography=None, script_style=None,
                 template_inherited=False):
        self.kb, self.brief, self.lang = kb, brief.strip(), lang
        self.template_inherited = template_inherited
        self.work = work
        # style/captions/music: kế thừa từ thương hiệu/dự án (project.resolve) – vẫn chỉ là đề xuất, người dùng đổi được
        self.opt = {"platform": platform, "duration": duration, "template": template, "mode": mode, "brand": brand,
                    "style": style, "captions": captions, "music": music, "typography": typography,
                    "script_style": script_style}
        if template_inherited and template == "look-hf":
            self.opt["template"] = None     # mặc định của dự án không phải lựa chọn của người dùng
        self.why = why or {}
        self.T = L[lang]
        self.warnings = []          # (text, source)
        self.clips, self.clip_index = [], None
        if work:
            cj = os.path.join(work, "ingest", "clips.json")
            if os.path.exists(cj):
                with open(cj, encoding="utf-8") as f:
                    self.clips = [c for c in json.load(f).get("clips", []) if c.get("id")]
            else:
                self.warn(f"không thấy {os.path.relpath(cj, ROOT) if cj.startswith(ROOT) else cj} – chạy ingest.py "
                          f"trước" if lang == "vi" else f"missing {cj} – run ingest.py first", "brainstorm")
        self.bf = " " + " ".join(re.findall(r"[a-z0-9]+", K.fold(self.brief))) + " "

    def warn(self, text, src=""):
        if text and all(text != w[0] for w in self.warnings):
            self.warnings.append((text, src))

    # -- context text from footage
    def clip_text(self, c):
        parts = [c.get("desc", ""), c.get("transcriptText", ""), " ".join(c.get("tags", []) or []),
                 c.get("note", "")]
        return " ".join(p for p in parts if p)

    def context_query(self):
        q = K.query_weights(self.brief, 1.0)
        if self.clips:
            K.query_weights(" ".join(self.clip_text(c) for c in self.clips), 0.35, q)
        return q

    # -- 1. video type
    def choose_type(self):
        rows = self.kb.rows("video-types")
        if not rows:
            self.warn("data/video-types.csv chưa có – dùng loại mặc định" if self.lang == "vi"
                      else "data/video-types.csv missing – using the default type", "brainstorm")
            return {"row": DEFAULT_TYPE, "why": "default", "alts": []}
        hits = self.kb.rank("video-types", self.context_query(), n=0)
        hits = self.fit_format(hits)[:4]
        if not hits:
            return {"row": rows[0], "why": "no keyword match – first row" if self.lang == "en"
                    else "không khớp từ nào – lấy dòng đầu", "alts": [pick_name(r, self.lang) for r in rows[1:3]]}
        sc, row, m = hits[0]
        bm = [t for t in m if t in K.query_weights(self.brief)]
        why = (f"khớp: {terms(bm or m)}" if self.lang == "vi" else f"matched: {terms(bm or m)}")
        if self.clips and len(bm) < len(m):
            why += f" (+ mô tả cảnh quay)" if self.lang == "vi" else " (+ clip descriptions)"
        return {"row": row, "score": sc, "why": why,
                "alts": [f"{pick_name(r, self.lang)} ({s:.1f})" for s, r, _ in hits[1:3]]}

    def wanted_shape(self):
        """Khung + thời lượng người dùng nói rõ (brief / --platform / --duration) → ("v"|"h"|None, giây|None)."""
        bf = self.bf
        v = any(phrase_in(bf, x) for x in ("9:16", "9 16", "doc", "vertical", "reels", "tiktok", "shorts", "short", "story"))
        h = any(phrase_in(bf, x) for x in ("16:9", "16 9", "ngang", "landscape", "horizontal", "widescreen"))
        plat = K.fold(self.opt.get("platform") or "")
        if plat in ("tiktok", "reels", "instagram-reels", "youtube-shorts", "shorts", "facebook-reels"):
            v = True
        shape = "v" if v and not h else ("h" if h and not v else None)
        return shape, (float(self.opt["duration"]) if self.opt.get("duration") else brief_duration(self.brief))

    def fit_format(self, hits):
        """Xếp lại loại video: loại có khung trái với khung người dùng nói rõ (dọc/ngang) hoặc thời lượng lệch xa
        bị hạ điểm – tránh chọn «phim dài 16:9» cho một short 15 s dọc chỉ vì trùng từ khóa."""
        shape, dur = self.wanted_shape()
        out = []
        for sc, row, m in hits:
            k = 1.0
            asp = (row.get("aspect") or "").replace(" ", "")
            if shape == "v" and asp.startswith("16:9") or shape == "h" and asp.startswith("9:16"):
                k *= 0.45
            rng = K.parse_range(row.get("duration_s"))
            if dur and rng and not (rng[0] * 0.5 <= dur <= rng[1] * 1.5):
                k *= 0.85                    # thời lượng người dùng đổi được – chỉ là tín hiệu phụ
            # Cụm từ khóa (≥ 2 tiếng) của loại video xuất hiện NGUYÊN CỤM trong đề bài là tín hiệu mạnh nhất: «lễ khánh
            # thành» phải ra loại lễ/sự kiện, không để các từ rời trong mô tả cảnh quay («chúc mừng», «hoa») kéo sang loại khác.
            hit = sum(1 for kw in K.split_list(row.get("keywords_vi", "")) + K.split_list(row.get("keywords", ""))
                      if len(kw.split()) >= 2 and phrase_in(self.bf, kw))
            if hit:
                k *= 1.5 + 0.15 * min(hit - 1, 2)
            out.append((sc * k, row, m))
        out.sort(key=lambda x: -x[0])
        return out

    # -- 2. platform, format, duration
    def choose_platform(self, vt):
        rows = self.kb.rows("platforms")
        listed = K.split_list(vt.get("platforms", ""))
        chosen, why = None, ""
        if self.opt["platform"]:
            chosen = self.kb.get("platforms", self.opt["platform"]) or (
                self.kb.rank("platforms", self.opt["platform"], n=1) or [(0, None, [])])[0][1]
            why = self.T["chosen_by_user"]
            if not chosen:
                chosen = {"id": self.opt["platform"], "name": self.opt["platform"], "name_vi": self.opt["platform"]}
        if not chosen:
            # brief mentions: names/ids score by phrase length, keywords a bit less; ties → video type's order
            order = {K.fold(p): i for i, p in enumerate(listed)}
            best = []
            for ri, r in enumerate(rows):
                brand = K.fold(r.get("id", "")).split("-")[0]
                sc = 4.0 if brand and len(brand) > 2 and phrase_in(self.bf, brand) else 0.0
                m = 0.0
                for n in (r.get("id", "").replace("-", " "), r.get("name", ""), r.get("name_vi", "")):
                    if n and phrase_in(self.bf, n):
                        m = max(m, 2.0 * len(n.split()))
                for kw in K.split_list(r.get("keywords", "")) + K.split_list(r.get("keywords_vi", "")):
                    if len(K.fold(kw)) > 3 and not re.search(r"\d", kw) and phrase_in(self.bf, kw):
                        m = max(m, 0.5 * len(kw.split()))
                sc += m
                if sc:
                    best.append((-sc, order.get(K.fold(r.get("id", "")), 99), ri, r))
            if best:
                best.sort(key=lambda x: x[:3])
                chosen, why = best[0][3], ("brief nhắc tới" if self.lang == "vi" else "named in the brief")
        if not chosen and listed:
            r = self.kb.get("platforms", listed[0])
            chosen = r or {"id": listed[0], "name": listed[0], "name_vi": listed[0]}
            why = (f"nền tảng chính của «{pick_name(vt, self.lang)}»" if self.lang == "vi"
                   else f"main platform for “{pick_name(vt, self.lang)}”")
        if not chosen:
            chosen = self.kb.get("platforms", "tiktok") or {"id": "tiktok", "name": "TikTok", "name_vi": "TikTok",
                                                           "aspect": "9:16"}
            why = "mặc định" if self.lang == "vi" else "default"
        alts = [pick_name(self.kb.get("platforms", p) or {"name": p, "name_vi": p}, self.lang)
                for p in listed if K.fold(p) != K.fold(chosen.get("id", ""))][:3]
        return {"row": chosen, "why": why, "alts": alts}

    def choose_format(self, plat, vt):
        aspect = K.ratio(plat.get("aspect", "")) or K.ratio(vt.get("aspect", ""))
        why = f"{pick_name(plat, self.lang)}: {aspect}" if aspect else ""
        if not aspect:
            orient = [c.get("orientation") for c in self.clips]
            aspect = "16:9" if orient and orient.count("landscape") > len(orient) / 2 else "9:16"
            why = "theo hướng đa số cảnh quay" if self.lang == "vi" else "majority clip orientation"
        a = aspect.replace(" ", "")
        if a in ("16:9", "1.78:1"):
            w, h = 1920, 1080
        else:
            w, h = 1080, 1920
            if a not in ("9:16",):
                self.warn((f"khung {aspect} chưa có mẫu hỗ trợ – dùng 1080x1920 rồi cắt lại khi xuất"
                           if self.lang == "vi" else f"{aspect} is not supported by the templates – using 1080x1920"),
                          "templates")
        return {"aspect": aspect, "w": w, "h": h, "why": why}

    def choose_duration(self, plat, vt, fmt):
        tr = K.parse_range(vt.get("duration_s"))
        prs = K.parse_ranges(plat.get("ideal_duration_s"))
        # several ranges ("9-15 for ads; 20-60 organic") → the one overlapping the video type most, else the widest
        if tr and prs:
            prs.sort(key=lambda r: -(min(r[1], tr[1]) - max(r[0], tr[0])))
        elif prs:
            prs.sort(key=lambda r: -(r[1] - r[0]))
        pr = prs[0] if prs else None
        mx = first_number(plat.get("max_duration_s"))
        bd = brief_duration(self.brief)
        if self.opt["duration"]:
            d, why = float(self.opt["duration"]), self.T["chosen_by_user"]
        elif bd:
            d, why = bd, ("brief ghi rõ" if self.lang == "vi" else "stated in the brief")
        elif tr and pr and max(tr[0], pr[0]) <= min(tr[1], pr[1]):
            lo, hi = max(tr[0], pr[0]), min(tr[1], pr[1])
            d = (lo + hi) / 2
            why = (f"giao của loại video ({tr[0]:g}–{tr[1]:g} s) và nền tảng ({pr[0]:g}–{pr[1]:g} s)" if self.lang == "vi"
                   else f"overlap of video type ({tr[0]:g}–{tr[1]:g} s) and platform ({pr[0]:g}–{pr[1]:g} s)")
        elif tr:
            d = mid(tr, 45)
            why = (f"loại video thường {tr[0]:g}–{tr[1]:g} s" if self.lang == "vi"
                   else f"video type usually {tr[0]:g}–{tr[1]:g} s")
        elif pr:
            d = mid(pr, 45)
            why = f"{pick_name(plat, self.lang)}: {pr[0]:g}–{pr[1]:g} s"
        else:
            d = 45.0 if fmt["h"] > fmt["w"] else 120.0
            why = "mặc định" if self.lang == "vi" else "default"
        if mx and d > mx:
            d = mx
            why += f" (tối đa {mx:g} s)" if self.lang == "vi" else f" (max {mx:g} s)"
        d = max(8.0, round(d / 5) * 5 if d >= 20 else round(d))
        alts = []
        for r in (tr, pr):
            if r and r[0] != r[1]:
                alts += [f"{r[0]:g} s", f"{r[1]:g} s"]
        return {"seconds": float(d), "why": why, "alts": list(dict.fromkeys(a for a in alts if a != f"{d:g} s"))[:3]}

    # -- 2b. STYLE first (the "look")
    def _template_target(self, trow):
        """templates.csv row → (local cutkit template or None, mode or None)."""
        if not trow:
            return None, None
        local = trow.get("id") if trow.get("id") in TEMPLATE_ENGINE else None
        m = re.search(r"templates/([\w-]+)", trow.get("location", ""))
        if not local and m and m.group(1) in TEMPLATE_ENGINE:
            local = m.group(1)
        mode = None
        mm = re.search(r"style\s+([a-z-]+)", K.fold(trow.get("location", "")))
        if mm and mm.group(1) in MODES + ("ban-ve",):
            mode = mm.group(1)
        for md in MODES + ("ban-ve",):
            if not mode and K.fold(trow.get("id", "")).endswith("-" + md):
                mode = md
        if local and not os.path.isdir(os.path.join(ROOT, "templates", local)):
            local = None
        return local, mode

    def style_impl(self, style):
        """How a style can be built here → {status: ready|adaptable|not-yet, template, mode, refs}."""
        refs = []
        for ref in K.split_list(style.get("implemented_by", "")):
            if K.fold(ref).strip(" .") in ("not yet", "none", "chua co", "-", "n/a", ""):
                continue
            base, _, mode = ref.partition("/")
            base, mode = base.strip(), (mode.strip() or None)
            trow = self.kb.get("template", base) or (self.kb.get("template", f"{base}-{mode}") if mode else None)
            local, tmode = self._template_target(trow)
            if not local and base in TEMPLATE_ENGINE and os.path.isdir(os.path.join(ROOT, "templates", base)):
                local = base
            mode = mode or tmode
            readiness = K.fold((trow or {}).get("readiness", "")).strip() or ("ready" if local else "")
            ext = None if (trow or local) else self.kb.get("components", base)
            refs.append({"ref": ref, "template": local, "mode": mode if mode in MODES + ("ban-ve",) else None,
                         "row": trow, "readiness": readiness or ("adaptable" if ext else "unknown"), "ext": ext})
        sid = K.fold(style.get("id", ""))
        for trow in self.kb.rows("template"):        # templates.csv rows that list this style
            if sid and sid in {K.fold(x) for x in K.split_list(trow.get("styles", ""))} and \
                    all(r["row"] is not trow for r in refs):
                local, tmode = self._template_target(trow)
                refs.append({"ref": trow["id"], "template": local, "mode": tmode, "row": trow, "ext": None,
                             "readiness": K.fold(trow.get("readiness", "")).strip() or "unknown"})
        ready = [r for r in refs if r["template"] and r["readiness"] == "ready" and r["mode"] != "ban-ve"]
        if ready:
            return {"status": "ready", "template": ready[0]["template"], "mode": ready[0]["mode"], "refs": refs}
        if any(r["readiness"] in ("ready", "adaptable") or r["ext"] or r["template"] for r in refs):
            return {"status": "adaptable", "template": None, "mode": None, "refs": refs}
        return {"status": "not-yet", "template": None, "mode": None, "refs": refs}

    def choose_style(self, vt, plat):
        rows = self.kb.rows("style")
        if not rows:
            return {"row": None, "why": "data/styles.csv " + ("chưa có" if self.lang == "vi" else "missing"),
                    "alts": [], "alt_rows": [], "impl": None, "ready_alt": None, "ready_alt_impl": None}
        q = K.query_weights(self.brief, 1.0)
        K.query_weights(" ".join([vt.get("category", ""), vt.get("id", "").replace("-", " "), vt.get("name", ""),
                                  vt.get("pace", "")]), 0.6, q)
        K.query_weights(" ".join([plat.get("id", "").replace("-", " "), plat.get("name", "")]), 0.3, q)
        cat = {K.fold(vt.get("category", "")), K.fold(vt.get("id", ""))} - {""}
        base = {id(r): (sc, m) for sc, r, m in self.kb.rank("style", q, n=0)}
        scored = []
        for r in rows:
            sc, m = base.get(id(r), (0.0, []))
            fit = bool({K.fold(x) for x in K.split_list(r.get("best_for", ""))} & cat)
            if sc or fit:
                scored.append((sc * (1.6 if fit else 1.0) + (1.0 if fit else 0.0), r, m, fit))
        scored.sort(key=lambda x: -x[0])
        row, why = None, ""
        if self.opt.get("style"):          # thương hiệu / dự án / --style (Brand → Project → Video)
            row = self.kb.get("style", self.opt["style"])
            if row:
                why = self.why.get("style") or self.T["chosen_by_user"]
            else:
                self.warn(f"phong cách «{self.opt['style']}» không có trong styles.csv – tự chọn" if self.lang == "vi"
                          else f"style “{self.opt['style']}” not in styles.csv – choosing automatically", "brand/project")
        for r in rows if not row else []:  # the brief names a style explicitly
            if any(phrase_in(self.bf, n) for n in (r.get("name", ""), r.get("name_vi", ""),
                                                    r.get("id", "").replace("-", " ")) if n and len(n) > 3):
                row, why = r, ("brief nhắc tới" if self.lang == "vi" else "named in the brief")
                break
        if not row and scored:
            sc, row, m, fit = scored[0]
            bits = []
            if m:
                bits.append(("khớp: " if self.lang == "vi" else "matched: ") + terms(m))
            if fit:
                bits.append((f"hợp với loại «{pick_name(vt, self.lang)}»" if self.lang == "vi"
                             else f"best for “{pick_name(vt, self.lang)}”"))
            why = "; ".join(bits)
        if not row:
            row, why = rows[0], ("dòng đầu (không khớp từ nào)" if self.lang == "vi" else "first row (no match)")
        impl = self.style_impl(row)
        alts = [r for _, r, _, _ in scored if r is not row][:2]
        ready_alt = None
        if impl["status"] != "ready":
            pool = [r for _, r, _, _ in scored if r is not row] + [r for r in rows if r is not row]
            for r in pool:
                if self.style_impl(r)["status"] == "ready":
                    ready_alt = r
                    break
            if ready_alt is not None and ready_alt not in alts:
                alts = [ready_alt] + alts[:1]
        def alt_label(r):
            rc = re.findall(r"\d+", r.get("rule_conflicts", ""))
            st = self.style_impl(r)["status"]
            tag = [] if st == "ready" else [st]
            tag += [f"RULES #{n}" for n in rc]
            return pick_name(r, self.lang) + (f" ({', '.join(tag)})" if tag else "")
        return {"row": row, "why": why, "alts": [alt_label(r) for r in alts], "alt_rows": alts,
                "impl": impl, "ready_alt": ready_alt,
                "ready_alt_impl": self.style_impl(ready_alt) if ready_alt is not None else None}

    def choose_typography(self, style):
        rows = self.kb.rows("typography")
        if not rows:
            return {"row": None, "why": "data/typography.csv " + ("chưa có" if self.lang == "vi" else "missing"),
                    "alts": []}
        st = style or {}
        row, why = None, ""
        if self.opt.get("typography") and self.kb.get("typography", self.opt["typography"]):
            # phông của thương hiệu/dự án (brand.typography) – phông thật vẫn lấy từ brand.json
            forced = self.kb.get("typography", self.opt["typography"])
            return {"row": forced, "why": self.why.get("typography") or self.T["chosen_by_user"], "alts": []}
        ref = K.split_list(st.get("typography", ""))
        if ref:
            row = self.kb.get("typography", ref[0])
            if row:
                why = f"{'phông của phong cách' if self.lang == 'vi' else 'pairing of style'} «{pick_name(st, self.lang)}»"
        q = K.query_weights(" ".join([st.get("id", "").replace("-", " "), st.get("mood", ""), st.get("category", ""),
                                      st.get("text_treatment", "")]), 1.0)
        K.query_weights(self.brief, 0.3, q)
        sid = K.fold(st.get("id", ""))

        def full_vi(r):
            v = K.fold(r.get("vietnamese_support", ""))
            return not v or v.startswith("full")
        hits = self.kb.rank("typography", q, n=0, where=full_vi)
        hits.sort(key=lambda h: -(h[0] * (2 if sid and sid in {K.fold(x) for x in
                                                               K.split_list(h[1].get("best_for_styles", ""))} else 1)))
        if not row and hits:
            row, why = hits[0][1], f"{'khớp' if self.lang == 'vi' else 'matched'}: {terms(hits[0][2])}"
        if not row:
            pool = [r for r in rows if full_vi(r)] or rows
            row, why = pool[0], ("dòng đầu có đủ dấu tiếng Việt" if self.lang == "vi"
                                 else "first pairing with full Vietnamese support")
        if not full_vi(row):
            self.warn((f"Phông «{pick_name(row, self.lang)}» chỉ hỗ trợ một phần dấu tiếng Việt – kiểm tra chữ in hoa có dấu"
                       if self.lang == "vi" else f"“{pick_name(row, self.lang)}” has partial Vietnamese support – "
                       f"check uppercase diacritics"), "typography.csv")
        if K.fold(row.get("caption_ok", "")).startswith("no"):
            self.warn((f"Phông «{pick_name(row, self.lang)}» không hợp làm phụ đề ({row['caption_ok']}) – dùng phông body"
                       if self.lang == "vi" else f"“{pick_name(row, self.lang)}” is not caption-safe ({row['caption_ok']})"),
                      "typography.csv")
        return {"row": row, "why": why, "alts": [pick_name(r, self.lang) for _, r, _ in hits if r is not row][:2]}

    def style_warnings(self, sc):
        st = sc.get("row")
        if not st:
            return
        name = pick_name(st, self.lang)
        impl = sc["impl"]
        if impl["status"] != "ready":
            refs = ", ".join(r["ref"] for r in impl["refs"]) or "—"
            alt = sc.get("ready_alt")
            alt_s = ""
            if alt is not None:
                ai = sc["ready_alt_impl"]
                alt_s = (f" Gần nhất đã sẵn: «{pick_name(alt, self.lang)}» ({ai['template']}"
                         f"{'/' + ai['mode'] if ai.get('mode') else ''})." if self.lang == "vi" else
                         f" Closest ready style: “{pick_name(alt, self.lang)}” ({ai['template']}"
                         f"{'/' + ai['mode'] if ai.get('mode') else ''}).")
            if impl["status"] == "adaptable":
                msg = (f"Phong cách «{name}» CHƯA có mẫu dựng sẵn – chỉ chuyển thể được từ {refs} (tốn thêm công)."
                       if self.lang == "vi" else f"Style “{name}” has NO ready template – it can only be adapted from "
                       f"{refs} (extra work).")
            else:
                msg = (f"Phong cách «{name}» chưa làm được bằng công cụ hiện có (not yet)." if self.lang == "vi"
                       else f"Style “{name}” cannot be built with the current tools yet (not yet).")
            self.warn(msg + alt_s, "styles.csv")
        if st.get("avoid"):
            self.warn(f"{'Phong cách' if self.lang == 'vi' else 'Style'} «{name}» – "
                      f"{'tránh' if self.lang == 'vi' else 'avoid'}: {st['avoid']}", "styles.csv")
        rules = {r.get("num"): r for r in self.kb.rows("rules") if r.get("num")}
        for n in dict.fromkeys(re.findall(r"\d+", st.get("rule_conflicts", ""))):
            r = rules.get(n)
            txt = K._short(r["rule"], 160) if r else ""
            self.warn((f"Phong cách «{name}» dễ chạm RULES #{n}" if self.lang == "vi"
                       else f"Style “{name}” risks RULES #{n}") + (f": {txt}" if txt else ""), "styles.csv · RULES.md")

    # -- 3. template + mode
    def choose_template(self, vt, sc=None, fmt=None):
        tpl = self.opt["template"]
        why = self.T["chosen_by_user"] if tpl else ""
        style_mode = None
        asked = bool(tpl)
        if not tpl:
            for t in TEMPLATE_ENGINE:
                if phrase_in(self.bf, t) or phrase_in(self.bf, TEMPLATE_ENGINE[t]):
                    tpl, why = t, ("brief nhắc tới" if self.lang == "vi" else "named in the brief")
                    asked = True
        if not tpl and sc and sc.get("row"):
            impl, src = sc["impl"], sc["row"]
            if impl["status"] != "ready" and sc.get("ready_alt") is not None:
                impl, src = sc["ready_alt_impl"], sc["ready_alt"]
            if impl and impl["status"] == "ready":
                tpl, style_mode = impl["template"], impl["mode"]
                # phong cách dựng được bằng nhiều chế độ (vd promo-retail-offer: chac-chan; nang-luong) → chế độ của loại
                # video thắng nếu nằm trong số đó, thay vì luôn lấy chế độ ghi đầu tiên
                vt_mode = (vt.get("mode") or "").strip()
                if vt_mode and vt_mode != style_mode and any(
                        r["template"] == tpl and r["mode"] == vt_mode and r["readiness"] == "ready" for r in impl["refs"]):
                    style_mode = vt_mode
                why = (f"mẫu dựng của phong cách «{pick_name(src, self.lang)}»" if self.lang == "vi"
                       else f"template implementing style “{pick_name(src, self.lang)}”")
                tr = self.kb.get("template", tpl)
                if tr and tr.get("readiness"):
                    why += f" (readiness: {tr['readiness']})"
        if not tpl and vt.get("template"):
            tpl = vt["template"].strip()
            why = (f"mẫu hợp với «{pick_name(vt, self.lang)}»" if self.lang == "vi"
                   else f"template listed for “{pick_name(vt, self.lang)}”")
        if not tpl or tpl not in TEMPLATE_ENGINE or not os.path.isdir(os.path.join(ROOT, "templates", tpl)):
            if tpl:
                self.warn(f"mẫu «{tpl}» không có trong templates/ – dùng doc-concrete-short" if self.lang == "vi"
                          else f"template “{tpl}” not in templates/ – using doc-concrete-short", "templates")
            tpl = "doc-concrete-short"
            why = why or ("mặc định – gu tài liệu điện ảnh (RULES #6)" if self.lang == "vi"
                          else "default – cinematic documentary taste (RULES #6)")
        # LOOK-01: video dọc dựng theo PHONG CÁCH của ngành (looks/<id>/ → film.json → look-hf); video ngang dài: Remotion
        vertical = bool(fmt and fmt.get("h", 0) > fmt.get("w", 0))
        if (not asked and vertical and tpl == "doc-concrete-short" and os.path.isdir(os.path.join(ROOT, "looks"))
                and os.path.isdir(os.path.join(ROOT, "templates", "look-hf"))):
            tpl = "look-hf"
            why = ("video dọc dựng theo phong cách của ngành (LOOK-01)" if self.lang == "vi"
                   else "vertical film built in the industry look (LOOK-01)")
        mode = None
        other = [t for t in TEMPLATE_ENGINE if t != tpl]
        alts = other
        return {"template": tpl, "engine": TEMPLATE_ENGINE[tpl], "mode": mode, "why": why, "alts": alts[:3]}

    # -- 4. story (STO-04: per format – the script style's structures first, timed beat sheet for the length)
    def choose_story(self, vt, sstyle=None, D=None):
        rows = self.kb.rows("story")
        ref = vt.get("story_structure", "")
        row, why = None, ""
        style_refs = K.split_list((sstyle or {}).get("structures", ""))
        vt_refs = K.split_list(ref) or ([ref] if ref else [])
        if style_refs and not (vt_refs and vt_refs[0] in style_refs):
            row = self.kb.get("story", style_refs[0])
            if row:
                why = (f"cấu trúc của kiểu kịch bản «{pick_name(sstyle, self.lang)}»" if self.lang == "vi"
                       else f"structure of the script style “{pick_name(sstyle, self.lang)}”")
        if not row and vt_refs:
            row = self.kb.get("story", vt_refs[0])
            if row:
                why = (f"cấu trúc gợi ý cho «{pick_name(vt, self.lang)}»" if self.lang == "vi"
                       else f"structure listed for “{pick_name(vt, self.lang)}”")
        q = K.query_weights(self.brief, 1.0)
        K.query_weights(" ".join([vt.get("category", ""), vt.get("goal", ""), vt.get("id", "")]), 0.8, q)
        hits = self.kb.rank("story", q, n=4) if rows else []
        if not row and hits:
            row, why = hits[0][1], ((f"khớp: {terms(hits[0][2])}") if self.lang == "vi"
                                    else f"matched: {terms(hits[0][2])}")
        if not row:
            row = DEFAULT_STORY
            why = ("khung mặc định của cutkit (chưa có data/story-structures.csv)" if self.lang == "vi"
                   else "Cutkit's fallback frame (no data/story-structures.csv)")
        sheet, beats = pick_sheet(row, D) if D else (None, [])
        if sheet:
            why += (f"; bảng nhịp {sheet.split('_')[1]} s" if self.lang == "vi" else f"; {sheet.split('_')[1]} s beat sheet")
        else:
            beats = parse_beats(row.get("beats", "")) or parse_beats(DEFAULT_STORY["beats"])
        extra = [self.kb.get("story", x) for x in (style_refs[1:] + vt_refs) if x]
        alts = []
        for r in [x for x in extra if x] + [r for _, r, _ in hits]:
            nm = pick_name(r, self.lang)
            if r is not row and nm not in alts:
                alts.append(nm)
        return {"row": row, "beats": beats, "why": why, "alts": alts[:3], "sheet": sheet}

    # -- 4b. script style (SCR-01): narration mode, point of view, tone – chosen per video type / industry
    def recipe(self, vt):
        """catalog/industries.json recipe for this video type → (industry id, recipe dict) or (None, {})."""
        if not hasattr(self, "_recipes"):
            self._recipes = {}
            try:
                with open(os.path.join(ROOT, "catalog", "industries.json"), encoding="utf-8") as f:
                    for ind in json.load(f).get("industries", []):
                        for r in ind.get("recipes", []):
                            self._recipes.setdefault(r.get("type"), (ind["id"], r))
            except (OSError, ValueError):
                pass
        return self._recipes.get(vt.get("id"), (None, {}))

    def industry(self, vt):
        ind, _ = self.recipe(vt)
        return ind or vt.get("category", "")

    def choose_genre(self, vt, sstyle_c, look_id=None):
        """SCR-09: thể loại (data/genres.csv) quyết định giọng văn – từ khoá đề bài > phong cách > loại video; kiểu kịch
        bản lấy theo thể loại (trừ khi người dùng ép --script-style). Không bao giờ mặc định kể chuyện."""
        g = GN.choose(self.brief, look_id, vt.get("id"), (sstyle_c.get("row") or {}).get("id"),
                      ddir=getattr(self.kb, "data_dir", None))
        if not g:
            return None, sstyle_c
        cur = sstyle_c.get("row") or {}
        want = GN.style_for(g, cur.get("id"), cur.get("voice"))
        r = self.kb.get("script", want) if want else None
        if r and not self.opt.get("script_style") and r is not sstyle_c.get("row"):
            old = pick_name(sstyle_c.get("row") or {}, self.lang)
            sstyle_c = {"row": r, "why": (f"thể loại «{g['row'].get('name_vi')}» ({g['why']})" if self.lang == "vi"
                                           else f"genre “{g['row'].get('name')}” ({g['why']})"),
                        "alts": ([old] if old else []) + [a for a in sstyle_c.get("alts", []) if a != old][:2]}
        return g, sstyle_c

    def choose_script_style(self, vt):
        rows = self.kb.rows("script")
        lang = self.lang
        if not rows:
            return {"row": DEFAULT_SCRIPT_STYLE, "why": ("mặc định (chưa có data/script-styles.csv)" if lang == "vi"
                                                         else "default (no data/script-styles.csv)"), "alts": []}
        forced = self.opt.get("script_style")
        if forced:
            r = self.kb.get("script", forced)
            if r:
                return {"row": r, "why": self.why.get("scriptStyle") or L[lang]["chosen_by_user"], "alts": []}
            self.warn((f"không có kiểu kịch bản «{forced}» trong data/script-styles.csv" if lang == "vi"
                       else f"script style “{forced}” not in data/script-styles.csv"), "brainstorm")
        _, rec = self.recipe(vt)
        listed, why = [], ""
        for ref in K.split_list(rec.get("script_style", "")) if isinstance(rec.get("script_style"), str) else \
                (rec.get("script_style") or []):
            r = self.kb.get("script", ref)
            if r and r not in listed:
                listed.append(r)
        if listed:
            why = (f"kiểu kịch bản của công thức ngành «{self.industry(vt)}»" if lang == "vi"
                   else f"script style of the “{self.industry(vt)}” industry recipe")
        for ref in K.split_list(vt.get("script_style", "")):
            r = self.kb.get("script", ref)
            if r and r not in listed:
                listed.append(r)
                if not why:
                    why = (f"kiểu kịch bản gợi ý cho «{pick_name(vt, lang)}»" if lang == "vi"
                           else f"script style listed for “{pick_name(vt, lang)}”")
        q = K.query_weights(self.brief, 1.0)
        K.query_weights(" ".join([vt.get("category", ""), vt.get("id", ""), self.industry(vt)]), 0.7, q)
        hits = self.kb.rank("script", q, n=5)
        # an explicit cue in the brief ("POV", "không lời dẫn", "review", "tiểu phẩm"…) beats the default
        if hits and listed and hits[0][1] not in listed and hits[0][0] > 2.5 * (dict((id(r), s) for s, r, _ in hits)
                                                                                .get(id(listed[0]), 0.01)):
            cue = [t for t in hits[0][2] if t in K.query_weights(self.brief)]
            if cue:
                listed.insert(0, hits[0][1])
                why = (f"đề bài nhắc: {terms(cue)}" if lang == "vi" else f"brief asks for: {terms(cue)}")
        if not listed and hits:
            listed = [hits[0][1]]
            why = f"{'khớp' if lang == 'vi' else 'matched'}: {terms(hits[0][2])}"
        if not listed:
            listed = [self.kb.get("script", DEFAULT_SCRIPT_STYLE["id"]) or rows[0]]
            why = "mặc định" if lang == "vi" else "default"
        row = listed[0]
        alts = []
        for r in listed[1:] + [r for _, r, _ in hits]:
            nm = pick_name(r, lang)
            if r is not row and nm not in alts:
                alts.append(nm)
        if vt.get("voice") == "own_speech" and row.get("voice") == "vo":
            self.warn(("loại video này dùng giọng thật trong clip – kiểu kịch bản chỉ định hướng lời nói/chữ, "
                       "không đặt giọng AI lên người đang nói (VO-03)") if lang == "vi" else
                      "this video type uses the real speech – the script style guides wording only; never put AI voice "
                      "over a person speaking (VO-03)", "script-styles.csv")
        return {"row": row, "why": why, "alts": alts[:3]}

    # -- 5. hooks (SCR-02): 3 options of different types, each verbal + visual + on-screen text; anti-patterns never offered
    def choose_hooks(self, vt, n=3, sstyle=None):
        rows = [r for r in self.kb.rows("hooks") if K.fold(r.get("anti_pattern", "")) not in ("yes", "x", "1", "true")]
        if not rows:
            return {"options": [], "why": "data/hooks.csv chưa có" if self.lang == "vi" else "data/hooks.csv missing"}
        lang = self.lang
        ind = K.fold(self.industry(vt))
        style_refs = {K.fold(x) for x in K.split_list((sstyle or {}).get("hook_types", ""))}
        vt_refs = [K.fold(x) for x in K.split_list(vt.get("hook_types", ""))]
        q = K.query_weights(self.brief, 1.0)
        K.query_weights(vt.get("category", "") + " " + vt.get("id", "") + " " + self.industry(vt), 0.6, q)
        bm = {id(r): (s_, m) for s_, r, m in self.kb.rank("hooks", q, n=0)}
        top = max([v[0] for v in bm.values()] + [1.0])

        def score(r):
            keys = {K.fold(r.get("id", "")), K.fold(r.get("type", ""))}
            inds = {K.fold(x) for x in K.split_list(r.get("industries", ""))}
            sc = bm.get(id(r), (0, []))[0] / top          # 0–1 brief match
            if ind and ind in inds:
                sc += 2.0                                  # written for this industry
            if keys & style_refs:
                sc += 1.5                                  # fits the script style
            if keys & set(vt_refs):
                sc += 1.0 + 0.2 * (len(vt_refs) - vt_refs.index(next(iter(keys & set(vt_refs)))))
            return sc
        ranked = sorted(rows, key=lambda r: -score(r))
        opts, types = [], set()
        for r in ranked:                                   # one per hook type first (variety), then fill
            if len(opts) >= n:
                break
            t = K.fold(r.get("type", "")) or r.get("id")
            if t not in types and score(r) > 0:
                opts.append(r)
                types.add(t)
        for r in ranked:
            if len(opts) >= min(n, len(rows)):
                break
            if r not in opts:
                opts.append(r)
        out = []
        for r in opts[:n]:
            keys = {K.fold(r.get("id", "")), K.fold(r.get("type", ""))}
            bits = []
            if ind and ind in {K.fold(x) for x in K.split_list(r.get("industries", ""))}:
                bits.append(f"viết cho ngành {self.industry(vt)}" if lang == "vi" else f"written for {self.industry(vt)}")
            if keys & style_refs:
                bits.append(f"hợp kiểu «{pick_name(sstyle, lang)}»" if lang == "vi" else f"fits “{pick_name(sstyle, lang)}”")
            if keys & set(vt_refs):
                bits.append(f"hợp với «{pick_name(vt, lang)}»" if lang == "vi" else f"listed for “{pick_name(vt, lang)}”")
            m = bm.get(id(r), (0, []))[1]
            if m:
                bits.append(f"{'khớp' if lang == 'vi' else 'matched'}: {terms(m, 4)}")
            if r.get("avoid"):
                self.warn(f"{'Câu mở' if lang == 'vi' else 'Hook'} «{pick_name(r, lang)}»: "
                          f"{'tránh' if lang == 'vi' else 'avoid'} {r['avoid']}", "hooks.csv")
            verbal = col(r, "example", lang)
            text = col(r, "on_screen", lang) or short_text(verbal, lang)
            out.append({"row": r, "why": "; ".join(bits) or ("dự phòng" if lang == "vi" else "fallback"),
                        "verbal": verbal, "visual": r.get("visual", ""), "text": text})
        return {"options": out}

    # -- 5a. reference patterns the user liked (SCR-07, data/reference-patterns.csv via learn_ref.py)
    def choose_refs(self, vt, sstyle, D, n=3):
        """1–3 learned reference patterns: same industry first, then format (short/long), script style, brief words."""
        rows = self.kb.rows("refs")
        if not rows:
            return []
        ind = K.fold(self.industry(vt))
        fmt = "long" if D > 90 else "short"
        sid = K.fold((sstyle or {}).get("id", ""))
        q = K.query_weights(self.brief, 1.0)
        K.query_weights(" ".join([vt.get("category", ""), vt.get("id", "")]), 0.5, q)
        bm = {id(r): sc for sc, r, _ in self.kb.rank("refs", q, n=0)}
        top = max(list(bm.values()) + [1.0])
        strength = {"strong": 0.6, "medium": 0.2, "weak": -0.8}
        scored = []
        for r in rows:
            same_ind = ind and K.fold(r.get("industry", "")) == ind
            sc = (3.0 if same_ind else 0.0) + bm.get(id(r), 0.0) / top
            if K.fold(r.get("format", "")) == fmt:
                sc += 1.0
            if sid and sid in {K.fold(x) for x in K.split_list(r.get("script_style", ""))}:
                sc += 1.0
            sc += strength.get(K.fold(r.get("strength", "")), 0.0)
            if same_ind or bm.get(id(r), 0) > 0:
                scored.append((sc, r, same_ind))
        if any(x[2] for x in scored):            # the industry has its own references → only those
            scored = [x for x in scored if x[2]]
        scored = [(sc, r) for sc, r, _ in scored]
        scored.sort(key=lambda x: -x[0])
        return [r for sc, r in scored[:n] if sc > 0.5]

    # -- 5b. script brief (SCR-01..06): mode, POV, beat sheet, retention beats, CTA, words to avoid
    def script_brief(self, sstyle, story, beats, hooks, vt, plat, D):
        lang = self.lang
        st = sstyle or {}
        voice = st.get("voice", "vo")
        reten = []
        if hooks:
            has_payoff = any(b["role"] == "result" for b in beats)
            reten.append({"t": 0.0, "what": (("câu mở mở một vòng tò mò – trả lời ở đoạn kết quả" if has_payoff else
                                               "câu mở mở một vòng tò mò – trả lời trước khung kết") if lang == "vi" else
                                              ("the hook opens a loop – close it in the payoff" if has_payoff else
                                               "the hook opens a loop – close it before the end card"))})
        has_rehook = False
        for b in beats:
            fid = K.fold(b["label"]).replace(" ", "-")
            if fid in REHOOK_IDS or b["role"] == "problem":
                has_rehook = True
                reten.append({"t": b["start"], "what": (f"câu kéo lại ({b['label']}): «nhưng…», câu hỏi, điều bất ngờ"
                                                         if lang == "vi" else f"re-hook ({b['label']}): “but…”, a question, a surprise")})
            if b["role"] == "result":
                reten.append({"t": b["start"], "what": ("trả lời câu mở (đóng vòng)" if lang == "vi"
                                                         else "pay off the hook (close the loop)")})
        if D >= 20 and not has_rehook:
            t = round(D * 0.45, 1)
            reten.append({"t": t, "what": ("thêm một câu kéo lại giữa video (SCR-05)" if lang == "vi"
                                           else "add a mid-video re-hook (SCR-05)")})
        reten.append({"t": None, "what": ("điều mới trên hình mỗi 2–3 s (cảnh, chữ, góc máy)" if lang == "vi"
                                          else "something new on screen every 2–3 s (shot, text, angle)")})
        reten.sort(key=lambda x: (x["t"] is None, x["t"] or 0))
        # words to avoid: brand bans come later (main); top clichés of this language
        avoid = []
        for r in self.kb.rows("cliches"):
            if (r.get("lang") or "vi") in (lang, "any") and r.get("kind") in ("cliche", "presentation", "greeting",
                                                                                "hype", "spec-dump"):
                first = K.split_list(r.get("match", ""))[:1]
                if first and first[0] not in avoid:
                    avoid.append(first[0])
        if not avoid:
            avoid = (["xin chào", "xin giới thiệu", "uy tín – chất lượng", "hàng đầu", "giải pháp tối ưu",
                      "mang đến trải nghiệm"] if lang == "vi" else
                     ["hi everyone", "we are proud to present", "world-class", "leading provider", "one-stop solution"])
        cta = st.get("cta_style", "")
        # SCR-06: paid ad / sales goal → direct (what, where, when); organic post → one native ask (save/comment/DM)
        sell = any(phrase_in(self.bf, w) for w in ("quang cao", "chay ads", "ads", "ad", "khuyen mai", "uu dai", "giam gia",
                                                   "sale", "promo", "ban hang", "offer", "discount", "dat lich", "booking"))
        sell = sell or vt.get("category") in ("promo", "retail", "real-estate", "fnb", "hospitality", "education")
        cta_note = ((("trực tiếp: làm gì, ở đâu, khi nào (nói + chữ trên khung kết)" if sell else
                      "tự nhiên: một lời mời lưu / bình luận / nhắn tin") if lang == "vi" else
                     ("direct: what, where, when (spoken + on the end card)" if sell else
                      "native: one ask to save / comment / DM")))
        wpm = WORDS_PER_S[lang]
        sheet = [{"id": b["id"], "label": b["label"], "role": b["role"], "start": b["start"], "end": b["end"],
                  "purpose": b["purpose"], "words": 0 if voice == "text-only" else b.get("word_budget", 0)}
                 for b in beats]
        return {"style": st.get("id"), "name": pick_name(st, lang), "voice": voice, "pov": st.get("pov", ""),
                "tone": st.get("tone", ""), "sentence_rules": col(st, "sentence_rules", lang),
                "example": col(st, "example", lang), "avoid_style": st.get("avoid", ""),
                "hooks": [{"id": h["row"].get("id"), "verbal": h["verbal"], "visual": h["visual"], "text": h["text"]}
                          for h in hooks],
                "beat_sheet": sheet, "sheet": story.get("sheet"), "retention": reten,
                "cta": {"style": cta, "mode": cta_note, "brand": ""}, "avoid_words": avoid[:14],
                "refs": [{k: r.get(k, "") for k in ("id", "industry", "format", "strength", "narration_mode", "speaker",
                                                     "register_vi", "hook_type", "hook_pattern", "beats", "turn",
                                                     "facts_density", "reason_to_act", "cta_style", "pace", "edit_rhythm",
                                                     "captions", "text_callouts", "effects", "why_it_works",
                                                     "why_it_works_vi", "avoid")}
                         for r in self.choose_refs(vt, st, D)],
                "budget_total": 0 if voice == "text-only" else int(D * wpm * BUDGET_FILL),
                "steps": ([
                    "Chọn 1 trong 3 câu mở (lời + hình + chữ)", "Viết theo bảng nhịp, mỗi câu một ý, ≤ 12–16 âm tiết",
                    "Đọc to và bấm giờ (≈ 4 âm tiết/s)", "Chạy script_check.py, sửa hết ✗ và các ! hợp lý"]
                    if lang == "vi" else [
                    "Pick 1 of the 3 hooks (verbal + visual + text)", "Write to the beat sheet, one idea per sentence, ≤ 12 words",
                    "Read aloud and time it (≈ 2.5 words/s)", "Run script_check.py, fix every ✗ and the fair !"])}

    # -- 6. captions + music
    def _pick_kind(self, domain, ref, kind_ok, q, label):
        rows = self.kb.rows(domain)
        if not rows:
            return {"row": None, "why": f"data/{K.DOMAINS[domain]['file']} " + ("chưa có" if self.lang == "vi"
                                                                                else "missing"), "alts": []}
        row, why = None, ""
        if ref:
            row = self.kb.get(domain, K.split_list(ref)[0] if K.split_list(ref) else ref)
            if row:
                why = f"{'gợi ý cho' if self.lang == 'vi' else 'listed for'} «{label}»"
        hits = self.kb.rank(domain, q, n=0, where=kind_ok)
        if not row and hits:
            row, why = hits[0][1], f"{'khớp' if self.lang == 'vi' else 'matched'}: {terms(hits[0][2])}"
        if not row:
            pool = [r for r in rows if kind_ok(r)] or rows
            row, why = pool[0], ("dòng đầu (không khớp từ nào)" if self.lang == "vi" else "first row (no match)")
        alts = [pick_name(r, self.lang) for _, r, _ in hits if r is not row][:2]
        return {"row": row, "why": why, "alts": alts}

    def choose_captions(self, vt, plat, fmt, style=None):
        q = K.query_weights(self.brief, 0.6)
        K.query_weights(" ".join([vt.get("category", ""), vt.get("pace", ""), plat.get("id", ""),
                                  "short vertical" if fmt["h"] > fmt["w"] else "long form horizontal"]), 1.0, q)
        st = style or {}
        src = st if st.get("caption_style") else vt
        forced = self.opt.get("captions") if self.kb.get("captions", self.opt.get("captions") or "") else None
        res = self._pick_kind("captions", forced or src.get("caption_style", ""),
                              lambda r: K.fold(r.get("kind", "style")) in ("style", ""), q, pick_name(src, self.lang))
        if forced:
            res["why"] = self.why.get("captions") or res["why"]
        rules = [r for r in self.kb.rows("captions") if K.fold(r.get("kind", "")) == "rule"]
        res["rules"] = rules
        return res

    def choose_music(self, vt, tpl, style=None):
        q = K.query_weights(self.brief, 0.8)
        K.query_weights(" ".join([vt.get("category", ""), vt.get("pace", ""), tpl.get("mode") or "",
                                  "documentary cinematic" if tpl["template"] == "doc-concrete-short" else ""]), 1.0, q)
        st = style or {}
        src = st if st.get("music_mood") else vt
        if st.get("mood"):
            K.query_weights(st["mood"], 0.8, q)
        forced = self.opt.get("music") if self.kb.get("music", self.opt.get("music") or "") else None
        res = self._pick_kind("music", forced or src.get("music_mood", ""),
                              lambda r: K.fold(r.get("kind", "mood")) in ("mood", "genre", ""), q,
                              pick_name(src, self.lang))
        if forced:
            res["why"] = self.why.get("music") or res["why"]
        res["mix"] = [r for r in self.kb.rows("music") if K.fold(r.get("kind", "")) not in ("mood", "genre", "")]
        return res

    # -- 7. storyboard
    def shot_len(self, vt, fmt):
        r = K.parse_range(vt.get("shot_len_s"))
        if r:
            return max(0.8, min(5.0, mid(r, 2.0)))
        return 2.0 if fmt["h"] > fmt["w"] else 3.0

    def build_beats(self, story, D, sl):
        out, t = [], 0.0
        beats = story["beats"]
        roles = classify_beats(beats)
        for i, b in enumerate(beats):
            dur = D * b["pct"] / 100
            start, end = round(t, 2), round(D if i == len(beats) - 1 else t + dur, 2)
            t += dur
            role = roles[i]
            out.append({"id": K.slugify(b["id"], 20), "label": b["id"], "purpose": b["purpose"], "role": role,
                        "start": start, "end": end, "dur": round(end - start, 2), "pct": round(b["pct"], 1)})
        # hook ≤3.5 s keeps the first beat tight (SKILL: câu mở ≤3 s); give the rest to the next beat
        if len(out) > 1 and out[0]["role"] == "hook" and out[0]["dur"] > 4.0:
            out[0]["end"] = out[1]["start"] = round(min(out[0]["dur"], 3.5), 2)
        if len(out) > 2 and out[0]["role"] == "hook" and out[0]["end"] - out[0]["start"] < 2.0:
            out[0]["end"] = out[1]["start"] = round(min(2.5, (out[1]["end"] + out[0]["start"]) / 2), 2)
        if out and out[-1]["role"] == "cta" and out[-1]["dur"] < 3.0 and len(out) > 1:
            s = round(max(out[-2]["start"] + 1.0, D - 3.0), 2)
            out[-2]["end"] = out[-1]["start"] = s
        for b in out:
            b["dur"] = round(b["end"] - b["start"], 2)
            b["has_endcard"] = b["role"] == "cta" and b is out[-1]
            b["slots"] = 0 if b["has_endcard"] else max(1, int(round(b["dur"] / sl)))
        return out

    def _clip_index(self):
        if self.clip_index is None:
            docs = []
            for c in self.clips:
                d = K.tokens(c.get("desc", "")) * 3 + K.tokens(c.get("transcriptText", "")) + \
                    K.tokens(" ".join(c.get("tags", []) or [])) * 2 + K.tokens(c.get("note", ""))
                docs.append(d)
            self.clip_index = K.BM25(docs)
        return self.clip_index

    def assign_clips(self, beats, hooks, vt):
        """Global greedy: best (beat, clip) pairs first, each clip once, each beat up to its slots."""
        if not self.clips:
            return
        idx = self._clip_index()
        brief_q = K.query_weights(self.brief, 0.5)
        pairs = []
        for bi, b in enumerate(beats):
            if not b["slots"]:
                continue
            q = K.query_weights(ROLE_QUERY.get(b["role"], ""), 1.0)
            K.query_weights(f"{b['label']} {b['purpose']}", 1.0, q)
            if b["role"] == "hook" and hooks:
                K.query_weights(hooks[0]["row"].get("visual", ""), 0.8, q)
            for ci, c in enumerate(self.clips):
                own = idx.score_one(ci, q)
                ctx = idx.score_one(ci, brief_q)
                if own <= 0 and ctx <= 0:
                    continue
                score = own + ctx
                if c.get("duration", 0) and c["duration"] < b["dur"] / b["slots"]:
                    score *= 0.8
                if vt.get("voice") in ("own_speech", "mixed") and c.get("speech") and b["role"] in ("cred", "point",
                                                                                                     "result"):
                    score *= 1.3
                pairs.append((score, own, bi, ci))
        pairs.sort(key=lambda p: -p[0])
        used, fill = set(), {i: [] for i in range(len(beats))}
        for score, own, bi, ci in pairs:
            if ci in used or len(fill[bi]) >= beats[bi]["slots"]:
                continue
            used.add(ci)
            fill[bi].append({"clip": self.clips[ci], "score": round(score, 2), "weak": own <= 0, "idx": ci})
        # consecutive "point" beats tell a process: keep footage in shooting (ingest) order across them
        pts = [i for i, b in enumerate(beats) if b["role"] == "point"]
        pool = sorted((m for i in pts for m in fill[i]), key=lambda m: m["idx"])
        # spread them in proportion to each beat's slots, at least one each while clips last
        tot = sum(beats[i]["slots"] for i in pts) or 1
        want = {i: min(beats[i]["slots"], max(1 if len(pool) >= len(pts) else 0,
                                              int(round(len(pool) * beats[i]["slots"] / tot)))) for i in pts}
        while sum(want.values()) > len(pool):
            j = max(pts, key=lambda i: want[i])
            want[j] -= 1
        for i in sorted(pts, key=lambda i: -beats[i]["slots"]):
            while sum(want.values()) < len(pool) and want[i] < beats[i]["slots"]:
                want[i] += 1
        k = 0
        for i in pts:
            fill[i] = pool[k:k + want[i]]
            k += want[i]
        for i, b in enumerate(beats):
            b["matches"] = sorted(fill[i], key=lambda m: m["idx"]) if b["role"] == "point" else fill[i]
        self.unused_clips = [c for ci, c in enumerate(self.clips) if ci not in used]

    def _rank_plan_values(self, domain, q, valid, parse, prefer=()):
        """Rank CSV rows whose `cutkit` value maps to a valid plan value → [(value, row, score)].
        Rows listed by the chosen style (`prefer`) score ×2.5 and are kept as fallback even without a match."""
        pref = {id(r) for r in prefer}
        out, seen = [], set()
        for s, r, m in self.kb.rank(domain, q, n=0):
            v = parse(r)
            if v and v in valid:
                out.append((v, r, s * (2.5 if id(r) in pref else 1.0)))
                seen.add(id(r))
        for r in prefer:
            v = parse(r)
            if id(r) not in seen and v and v in valid:
                out.append((v, r, 0.01))
        out.sort(key=lambda x: -x[2])
        return out

    def style_rows(self, style, field, domain):
        rows = []
        for ref in K.split_list((style or {}).get(field, "")):
            r = self.kb.get(domain, ref)
            if r is not None and r not in rows:
                rows.append(r)
        return rows

    @staticmethod
    def _parse_move(row):
        for item in K.split_list(row.get("cutkit", "")):
            t = K.fold(item).strip()
            t = t[5:] if t.startswith("move:") else t
            if t in MOVES:
                return t
        ident = K.fold(" ".join([row.get("id", ""), row.get("name", ""), row.get("type", "")]))
        if re.search(r"\b(locked|static|still|tripod)\b", ident):
            return "still"
        return None

    @staticmethod
    def _parse_trans(row):
        for item in K.split_list(row.get("cutkit", "")):
            t = K.fold(item).strip()
            t = t[13:] if t.startswith("transitionin:") else t
            t = COMPONENT_TO_TRANS.get(t, t)
            if t in TRANS_ALL:
                return t
        # a plain hard/straight cut needs no component: it is transitionIn "cut"
        ident = K.fold(" ".join([row.get("id", ""), row.get("name", "")]))
        if re.search(r"\b(hard|straight|plain|standard)[ -]cut\b|^cut$", ident):
            return "cut"
        return None

    def choose_moves_transitions(self, beats, vt, tpl, music, style=None):
        valid_t = TRANS_BY_TEMPLATE[tpl["template"]]
        pref_t = self.style_rows(style, "transitions", "transitions")
        pref_m = self.style_rows(style, "camera", "camera")
        mood = " ".join(x for x in [vt.get("pace", ""), tpl.get("mode") or "", (music.get("row") or {}).get("id", ""),
                                    "calm documentary" if tpl["template"] == "doc-concrete-short" else ""] if x)
        light_used = 0
        doc = tpl["template"] == "doc-concrete-short"
        fast = K.fold(vt.get("pace", "")) == "fast"
        for i, b in enumerate(beats):
            q = K.query_weights(f"{b['label']} {b['purpose']} {ROLE_LABEL['en'][b['role']]}", 1.0)
            K.query_weights(mood, 0.4, q)
            # camera
            cq = K.query_weights(ROLE_CAMERA.get(b["role"], ""), 1.0, dict(q))
            moves = self._rank_plan_values("camera", cq, MOVES, self._parse_move, pref_m)
            if doc:   # RULES #6: documentary default – no punch/jump outside the hook
                moves = [m for m in moves if m[0] != "punch" or (b["role"] == "hook" and fast)]
            if moves:
                b["moves"] = [moves[0][0]] + [m[0] for m in moves[1:2] if m[0] != moves[0][0]]
                b["move_row"] = moves[0][1]
                b["move_why"] = (f"camera-moves.csv: {pick_name(moves[0][1], self.lang)}"
                                 + (" ★" if any(moves[0][1] is r for r in pref_m) else ""))
            else:
                b["moves"] = [DEFAULT_MOVE[b["role"]]]
                b["move_row"] = None
                b["move_why"] = "mặc định" if self.lang == "vi" else "default"
            # transition into the beat
            if i == 0:
                b["trans"], b["trans_row"], b["trans_why"] = "cut", None, (
                    "cảnh đầu tiên" if self.lang == "vi" else "first shot")
                continue
            if b["has_endcard"]:
                b["trans"], b["trans_row"], b["trans_why"] = "dip", None, (
                    "khung kết tự chuyển vào bằng về đen" if self.lang == "vi" else "end card enters with a dip")
                continue
            tq = K.query_weights(ROLE_TRANS.get(b["role"], ""), 1.0, dict(q))
            ts = self._rank_plan_values("transitions", tq, valid_t, self._parse_trans, pref_t)
            pick = None
            for v, r, s in ts:
                if v in LIGHT_FX and light_used >= 2:
                    continue
                pick = (v, r)
                break
            if pick:
                b["trans"], b["trans_row"] = pick
                b["trans_why"] = (f"transitions.csv: {pick_name(pick[1], self.lang)}"
                                  + (" ★" if any(pick[1] is r for r in pref_t) else ""))
            else:
                b["trans"], b["trans_row"] = DEFAULT_TRANS[b["role"]], None
                b["trans_why"] = "mặc định" if self.lang == "vi" else "default"
            if b["trans"] not in valid_t:
                b["trans"] = "cut"
            if b["trans"] in LIGHT_FX:
                light_used += 1
            for r in (b.get("trans_row"), b.get("move_row")):
                if r and r.get("avoid"):
                    self.warn(f"{pick_name(r, self.lang)}: {'tránh' if self.lang == 'vi' else 'avoid'} {r['avoid']}",
                              "transitions.csv" if r is b.get("trans_row") else "camera-moves.csv")

    def choose_components(self, beats, vt, tpl):
        ov_ok = OVERLAYS_BY_TEMPLATE[tpl["template"]]
        n_points = len([b for b in beats if b["role"] == "point"])
        for b in beats:
            q = K.query_weights(f"{b['label']} {b['purpose']} {ROLE_LABEL['en'][b['role']]} "
                                f"{ROLE_LABEL['vi'][b['role']]}", 1.0)
            K.query_weights(f"{vt.get('category', '')} {vt.get('id', '')}", 0.4, q)

            def own_ok(r):
                return (r.get("source") == "cutkit" and r.get("plan_type") == "overlay"
                        and r.get("plan_value") in ov_ok and "RULES #4" not in r.get("avoid", "")
                        and (b["role"] in K.split_list(r.get("roles", "")) or "any" in K.split_list(r.get("roles", ""))))
            hits = self.kb.rank("components", q, n=0, where=own_ok)
            sugg = []
            base = {"hook": "hook", "cta": "endcard", "result": "word"}.get(b["role"])
            if b["role"] == "point" and n_points >= 2:
                base = "title"
            if b["role"] == "cred" and vt.get("voice") in ("own_speech", "mixed"):
                base = "lower"
            if base and base in ov_ok:
                sugg.append(base)
            for s, r, m in hits:
                if r["plan_value"] not in sugg and r["plan_value"] not in ("hook", "endcard"):
                    sugg.append(r["plan_value"])
                if len(sugg) >= 3:
                    break
            b["overlays"] = [base] if base and base in ov_ok else []
            b["components"] = sugg
            comp_rows = {r["plan_value"]: r for r in self.kb.rows("components") if r.get("source") == "cutkit"}
            b["component_rows"] = [comp_rows[k] for k in sugg if k in comp_rows]

    def narration(self, b, hooks, sstyle=None):
        T = self.T
        lang = self.lang
        text_only = (sstyle or {}).get("voice") == "text-only"
        if b["role"] == "hook" and hooks:
            h = hooks[0]
            if text_only:
                return PH.format((f"chữ trên hình: “{h['text']}”" if lang == "vi" else f"on-screen text: “{h['text']}”"))
            ex = h.get("verbal") or col(h["row"], "formula", lang)
            if ex:
                return PH.format(ex) + (" – mẫu câu mở 1; viết lại bằng điều cảnh quay chứng minh được"
                                        if lang == "vi" else " – hook 1 model; rewrite with what the footage proves")
        about = b["purpose"] or ROLE_LABEL[lang][b["role"]]
        descs = [m["clip"].get("desc", "") for m in b.get("matches", []) if m["clip"].get("desc")]
        if text_only:
            line = PH.format((f"chữ trên hình (≤ 6 chữ): {about}" if lang == "vi" else f"on-screen text (≤ 6 words): {about}"))
        else:
            pov = (sstyle or {}).get("pov", "")
            lead = {"vi": {"first-person": "ngôi «mình» kể", "second-person": "nói với «bạn»", "customer": "lời khách",
                           "character": "lời nhân vật", "expert": "người trong nghề giải thích"},
                    "en": {"first-person": "first person “I/we” tells", "second-person": "talk to “you”",
                           "customer": "customer's words", "character": "character line", "expert": "expert explains"}}
            lp = lead[lang].get(pov)
            line = PH.format(f"{lp + ' – ' if lp else ''}{T['say_about']}: {about}")
        if descs:
            line += f" – {T['from_clip']}: “{descs[0]}”"
        for m in b.get("matches", []):
            if m["clip"].get("transcriptText"):
                line += f" · ({T['real_voice']} {m['clip']['id']}: “{K._short(m['clip']['transcriptText'], 80)}”)"
                break
        return line

    # -- 8. rules + warnings
    def collect_rules(self, ctx_words):
        rows = self.kb.rows("rules")
        if not rows:
            return []
        q = K.query_weights(ctx_words, 1.0)
        K.query_weights(self.brief, 0.3, q)
        live = lambda r: "huy" not in K.fold(r.get("level", "")).split()   # noqa: E731 – cancelled rules (*Hủy*) never shown
        hits = self.kb.rank("rules", q, n=7, where=live)
        chosen = [r for _, r, _ in hits]
        for r in rows:          # the script rules always apply to a narrated/texted video (SCR-01..03)
            if r.get("id") in ("SCR-01", "SCR-02", "SCR-03") and r not in chosen:
                chosen.append(r)
        for r in rows:          # never drop "no invented facts"
            if "bia" in K.fold(r.get("name", "")) and r not in chosen:
                chosen.insert(0, r)
        return chosen[:10]

    # -- run all
    def run(self):
        T = self.T
        vt_c = self.choose_type()
        vt = vt_c["row"]
        plat_c = self.choose_platform(vt)
        plat = plat_c["row"]
        fmt = self.choose_format(plat, vt)
        dur_c = self.choose_duration(plat, vt, fmt)
        style_c = self.choose_style(vt, plat)
        style = style_c.get("row")
        self.style_warnings(style_c)
        tpl = self.choose_template(vt, style_c, fmt)
        typo = self.choose_typography(style)
        D = dur_c["seconds"]
        sstyle_c = self.choose_script_style(vt)
        genre_c, sstyle_c = self.choose_genre(vt, sstyle_c)   # SCR-09: thể loại → kiểu kịch bản + cách đọc
        sstyle = sstyle_c["row"]
        story = self.choose_story(vt, sstyle, D)
        hooks = self.choose_hooks(vt, sstyle=sstyle)
        caps = self.choose_captions(vt, plat, fmt, style)
        music = self.choose_music(vt, tpl, style)
        sl = self.shot_len(vt, fmt)
        beats = self.build_beats(story, D, sl)
        self.unused_clips = list(self.clips)
        self.assign_clips(beats, hooks["options"], vt)
        self.choose_moves_transitions(beats, vt, tpl, music, style)
        self.choose_components(beats, vt, tpl)
        for b in beats:
            b["narration"] = self.narration(b, hooks["options"], sstyle)
            b["word_budget"] = 0 if sstyle.get("voice") == "text-only" else \
                int(b["dur"] * WORDS_PER_S[self.lang] * BUDGET_FILL)
        script = self.script_brief(sstyle, story, beats, hooks["options"], vt, plat, D)
        if genre_c:
            script["genre"] = genre_brief(genre_c)
        # warnings
        for k, src in (("avoid", "video-types.csv"),):
            if vt.get(k):
                self.warn(f"«{pick_name(vt, self.lang)}» – {'tránh' if self.lang == 'vi' else 'avoid'}: {vt[k]}", src)
        if vt.get("do"):
            self.warn(f"«{pick_name(vt, self.lang)}» – {'nên' if self.lang == 'vi' else 'do'}: {vt['do']}",
                      "video-types.csv")
        for r in [music.get("row")] + music.get("mix", []):
            if r and (r.get("mix") or r.get("avoid")):
                txt = "; ".join(x for x in (r.get("mix"), (("tránh " if self.lang == "vi" else "avoid ") + r["avoid"])
                                            if r.get("avoid") else "") if x)
                self.warn(f"{T['music']} – {pick_name(r, self.lang)}: {txt}", "music.csv")
        for r in caps.get("rules", [])[:4]:
            txt = r.get("timing") or r.get("contrast") or r.get("vietnamese_notes") or ""
            self.warn(f"{T['captions']} – {pick_name(r, self.lang)}{': ' + txt if txt else ''}", "captions.csv")
        if plat.get("safe_zone"):
            self.warn(f"{pick_name(plat, self.lang)} – safe zone: {plat['safe_zone']}", "platforms.csv")
        if plat.get("caption_notes"):
            self.warn(f"{pick_name(plat, self.lang)} – {T['captions'].lower()}: {plat['caption_notes']}",
                      "platforms.csv")
        if plat.get("loudness_target"):
            self.warn(f"{pick_name(plat, self.lang)} – loudness: {plat['loudness_target']}", "platforms.csv")
        if self.clips:
            nodesc = [c["id"] for c in self.clips if not c.get("desc")]
            if nodesc:
                self.warn((f"{len(nodesc)}/{len(self.clips)} clip chưa có «desc» ({', '.join(nodesc[:6])}"
                           f"{'…' if len(nodesc) > 6 else ''}) – xem contact sheet và điền desc rồi chạy lại để chọn cảnh "
                           f"chính xác" if self.lang == "vi" else
                           f"{len(nodesc)}/{len(self.clips)} clips have no “desc” ({', '.join(nodesc[:6])}) – fill them "
                           f"from the contact sheets and re-run"), "clips.json")
            gaps = [b for b in beats if b["slots"] and not b.get("matches")]
            if gaps:
                self.warn((f"đoạn chưa có cảnh phù hợp: {', '.join(b['label'] for b in gaps)}" if self.lang == "vi"
                           else f"beats without matching footage: {', '.join(b['label'] for b in gaps)}"), "storyboard")
        ctx = " ".join([tpl["template"], tpl.get("mode") or "", "phụ đề caption nhạc music câu chuyện story kịch bản",
                        (style or {}).get("name", ""), (style or {}).get("text_treatment", ""),
                        "lời dẫn AI voice" if vt.get("voice", "ai_narration") != "own_speech" else "người nói",
                        "dọc vùng an toàn" if fmt["h"] > fmt["w"] else "ngang",
                        " ".join(b["trans"] for b in beats)])
        rules = self.collect_rules(ctx)
        return {"brief": self.brief, "lang": self.lang, "video_type": vt_c, "platform": plat_c, "format": fmt,
                "duration": dur_c, "style": style_c, "typography": typo, "template": tpl, "story": story, "hooks": hooks, "captions": caps,
                "script_style": sstyle_c, "script": script, "genre": genre_c,
                "music": music, "shot_len": sl, "beats": beats, "rules": rules, "warnings": self.warnings,
                "unused_clips": [c["id"] for c in getattr(self, "unused_clips", [])], "has_work": bool(self.work),
                "n_clips": len(self.clips)}


def genre_brief(g):
    """SCR-09: the genre's writing rules for the storyboard script brief."""
    r = g.get("row") or {}
    return {"id": g["id"], "name": r.get("name"), "name_vi": r.get("name_vi"), "why": g.get("why", ""),
            "source": g.get("source"), "delivery": g.get("delivery"), "script_style": g.get("script_style"),
            "hook_rule": r.get("hook_rule", ""), "must_have": r.get("must_have", ""), "banned": r.get("banned", ""),
            "cta_rule": r.get("cta_rule", ""), "beats": r.get("beats", ""), "example": r.get("example_vi_30s", "")}


def apply_genre(res, plan, a, look_id, lang, ddir=None):
    """SCR-09: chọn lại thể loại khi đã biết phong cách (look.json › voice.genre); ghi plan.script.genre/style/delivery và in."""
    sc = plan.get("script")
    if sc is None or res.get("genre") is None:
        return
    g = GN.choose(a.brief, look_id, (res["video_type"].get("row") or {}).get("id"), sc.get("style"),
                  ddir=ddir) if look_id else res["genre"]
    if not g:
        return
    res["genre"] = g
    sc["genre"] = g["id"]
    if not getattr(a, "script_style", None) and g.get("script_style"):
        sc["style"] = GN.style_for(g, sc.get("style"), sc.get("voice"))
    if g.get("delivery") and not res.get("script_delivery"):
        sc["delivery"] = g["delivery"]
    if res.get("script"):
        res["script"]["genre"] = genre_brief(g)
    msg = ((f"thể loại: {g['row'].get('name_vi')} ({g['id']}) – {g['why']} · kiểu kịch bản: {sc.get('style')} · "
            f"cách đọc: {sc.get('delivery')}") if lang == "vi" else
           (f"genre: {g['row'].get('name')} ({g['id']}) – {g['why']} · script style: {sc.get('style')} · "
            f"delivery: {sc.get('delivery')}"))
    print(msg, file=sys.stderr if getattr(a, "json", False) else sys.stdout)


# ------------------------------------------------------------------ plan draft
def shot_in(clip, dur):
    cd = float(clip.get("duration") or 0)
    if cd <= 0:
        return 0.0
    spare = cd - dur
    if spare <= 0:
        return 0.0
    return round(min(max(0.3, spare / 3), spare), 2)


def make_plan(res, slug, brand):
    fmt, tpl, D = res["format"], res["template"], res["duration"]["seconds"]
    lang = res["lang"]
    plan = {"version": 1, "slug": slug, "engine": tpl["engine"], "template": tpl["template"],
            "format": {"w": fmt["w"], "h": fmt["h"], "fps": 30}, "duration": D, "brand": brand,
            "audio": {"voice": [], "music": None, "sfx": []}, "words": [], "captionGroups": [],
            "sections": [], "shots": [], "overlays": []}
    if tpl.get("mode"):
        plan["style"] = tpl["mode"]
    srow = res["style"].get("row") or {}
    if srow.get("id"):
        # VIS-08: mẫu đọc phong cách từ dòng styles.csv này (màu hình, biến thể tiêu đề/nhãn/khung kết, phụ đề, phông)
        plan["look"] = {"style": srow["id"], "typography": (res["typography"].get("row") or {}).get("id")}
    sc_ = res.get("script") or {}
    if sc_.get("style"):
        # SCR-01: kiểu kịch bản đi theo plan – validate.py/script_check.py đọc để kiểm lời dẫn
        plan["script"] = {"style": sc_["style"], "voice": sc_.get("voice"), "pov": sc_.get("pov")}
        if res.get("script_delivery"):
            plan["script"]["delivery"] = res["script_delivery"]      # kế thừa từ thương hiệu/dự án → voice.py đọc
        if (res.get("genre") or {}).get("id"):
            # SCR-09: thể loại → script_check kiểm theo thể loại; cách đọc theo thể loại (trừ khi thương hiệu/dự án đã định)
            plan["script"]["genre"] = res["genre"]["id"]
            if res["genre"].get("delivery") and not res.get("script_delivery"):
                plan["script"]["delivery"] = res["genre"]["delivery"]
    sid = 0
    n_title = 0
    for bi, b in enumerate(res["beats"]):
        plan["sections"].append({"id": b["id"], "num": f"{'Part' if lang == 'en' else 'Phần'} {bi + 1}", "title": PH.format(b["label"].upper()),
                                 "sub": PH.format(K._short(b["purpose"], 40)), "start": b["start"], "end": b["end"]})
        if b["slots"]:
            matches = b.get("matches", [])
            n = max(1, len(matches)) if matches else 1
            # fewer clips than slots → longer shots; no clips → one MISSING placeholder shot
            edges = [round(b["start"] + (b["end"] - b["start"]) * k / n, 2) for k in range(n + 1)]
            for k in range(n):
                sid += 1
                st, du = edges[k], round(edges[k + 1] - edges[k], 2)
                m = matches[k] if k < len(matches) else None
                move = b["moves"][k % len(b["moves"])]
                shot = {"id": f"s{sid:02d}", "clip": m["clip"]["id"] if m else f"MISSING-{b['id']}",
                        "in": shot_in(m["clip"], du) if m else 0.0, "start": st, "dur": du, "move": move,
                        "transitionIn": b["trans"] if k == 0 else "cut",
                        "keepAudio": bool(m and m["clip"].get("speech") and res["video_type"]["row"].get("voice")
                                          in ("own_speech", "mixed")),
                        "note": (m["clip"].get("desc") or m["clip"]["id"]) if m else
                        ("THIẾU CẢNH – " if lang == "vi" else "NO FOOTAGE – ") + b["purpose"]}
                plan["shots"].append(shot)
        for ov in b["overlays"]:
            if ov == "hook":
                plan["overlays"].append({"type": "hook", "start": b["start"], "dur": round(max(3.0, min(b["dur"], 4.0),
                                                                                               ) if D > 6 else b["dur"], 2),
                                         "props": {"lines": [PH.format("CÂU MỞ" if lang == "vi" else "HOOK LINE 1"),
                                                             "*" + PH.format("NHẤN" if lang == "vi" else "EMPHASIS") + "*"]}})
            elif ov == "title":
                n_title += 1
                plan["overlays"].append({"type": "title", "start": round(b["start"] + 0.05, 2),
                                         "dur": round(min(2.6, b["dur"] - 0.1), 2),
                                         "props": {"num": f"{'Part' if lang == 'en' else 'Phần'} {n_title}", "text": PH.format(b["label"].upper()),
                                                   "sub": PH.format("DÒNG PHỤ" if lang == "vi" else "SUBLINE")}})
            elif ov == "word":
                d = round(min(4.5, b["dur"]), 2)
                plan["overlays"].append({"type": "word", "start": b["start"], "dur": d,
                                         "props": {"lines": [{"text": PH.format("KHẨU HIỆU" if lang == "vi" else "KEY LINE"),
                                                              "sub": PH.format("dòng phụ" if lang == "vi" else "subline"),
                                                              "at": round(b["start"] + min(0.5, d / 3), 2)}]}})
            elif ov == "lower":
                plan["overlays"].append({"type": "lower", "start": round(b["start"] + 0.3, 2),
                                         "dur": round(min(3.0, b["dur"] - 0.3), 2),
                                         "props": {"name": PH.format("TÊN THẬT" if lang == "vi" else "REAL NAME"),
                                                   "role": PH.format("CHỨC DANH THẬT" if lang == "vi" else "REAL ROLE")}})
            elif ov == "endcard":
                ecp = {"cta": PH.format("LỜI KÊU GỌI" if lang == "vi" else "CALL TO ACTION"), "transitionIn": "dip"}
                if (res.get("inherited") or {}).get("cta"):
                    ecp.pop("cta")      # lời kêu gọi của thương hiệu/dự án (render.py điền cta của dự án, mẫu đọc brand.cta)
                plan["overlays"].append({"type": "endcard", "start": b["start"], "dur": round(D - b["start"], 2), "props": ecp})
    if tpl["template"] == "look-hf":
        # LOOK-01: the agent writes film.json in the chosen look; the beat sheet's shot matches and card ideas stay as notes
        plan["film"] = "film.json"
        plan["_ideas"] = {"shots": plan["shots"], "overlays": [{"type": o["type"], "start": o["start"], "dur": o["dur"]}
                                                               for o in plan["overlays"]]}
        plan["shots"], plan["overlays"] = [], []
    if res.get("project"):
        plan["project"] = f"projects/{res['project']}/project.json"
    inh = res.get("inherited") or {}
    if inh.get("voice") or inh.get("voiceSpeed"):
        # giọng đọc kế thừa (voice.py tự đọc khi không có --voice-id)
        plan["prefs"] = {"voice": {k2: inh[k]["value"] for k, k2 in (("voice", "voiceId"), ("voiceSpeed", "speed")) if inh.get(k)}}
    plan["_draft"] = {
        "generatedBy": "scripts/brainstorm.py", "status": "draft – needs approval, narration, words, captions",
        "brief": res["brief"], "videoType": res["video_type"]["row"].get("id"),
        "platform": res["platform"]["row"].get("id"), "story": res["story"]["row"].get("id"),
        "style": (res["style"].get("row") or {}).get("id"),
        "styleStatus": (res["style"].get("impl") or {}).get("status"),
        "typography": (res["typography"].get("row") or {}).get("id"),
        "hooks": [h["row"].get("id") for h in res["hooks"]["options"]],
        "captionStyle": (res["captions"].get("row") or {}).get("id"),
        "musicMood": (res["music"].get("row") or {}).get("id"),
        "beats": [{"id": b["id"], "role": b["role"], "start": b["start"], "end": b["end"], "purpose": b["purpose"],
                   "narrationSlot": b["narration"], "components": b["components"],
                   "noFootage": bool(b["slots"] and not b.get("matches"))} for b in res["beats"]],
        "placeholders": "‹…› = text to write after approval; never invent numbers, names or titles",
    }
    if sc_:
        plan["_draft"]["script"] = {k: sc_.get(k) for k in ("style", "voice", "pov", "tone", "sentence_rules", "hooks",
                                                              "beat_sheet", "retention", "cta", "avoid_words",
                                                              "budget_total")}
    if inh:
        plan["_draft"]["inherited"] = inh
    if not res.get("no_effects") and plan.get("template") != "look-hf":
        # Remotion: effect plan per beat from Cutkit's own vocabulary (scripts/director.py) – look films are written by the agent
        from cutkit.legacy import director as DIR   # noqa: E402
        eff_rows, eff_sum = DIR.direct(res, plan, lang)
        res["effects"] = {"rows": eff_rows, "summary": eff_sum}
    return plan


def add_brand_to_script(res, brand_rel, lang, tiers=None):
    """Brand CTA, brand name (never the first words – SCR-02) and brand bans (DAT-03) into the script brief."""
    sc = res.get("script")
    if not sc:
        return
    try:
        b = C.load_json(C.brand_path(brand_rel))
    except Exception:          # noqa: BLE001 – no brand file: nothing to add
        return
    inh = (tiers or {}).get("values", {})
    sc["cta"]["brand"] = (inh.get("cta") or {}).get("value") or b.get("cta", "")
    srow = (res.get("script_style") or {}).get("row") or {}
    if b.get("name"):
        sc["brand_name"] = b["name"]
    if b.get("name") and str(srow.get("brand_first") or "").lower() == "allowed":
        res["warnings"].append(((f"kiểu «{srow.get('id')}» cho phép mở/kết bằng tên «{b['name']}» (tuyên bố doanh nghiệp)"
                                 if lang == "vi" else f"style “{srow.get('id')}” allows opening/closing with “{b['name']}” "
                                                      f"(corporate statement)"), "script"))
    elif b.get("name"):
        res["warnings"].append(((f"không mở bằng tên «{b['name']}» – để tên trên hình/biển hiệu hoặc ở cuối (SCR-02)"
                                 if lang == "vi" else f"do not open with the name “{b['name']}” – let the sign/logo show it "
                                                      f"or say it near the end (SCR-02)"), "script"))
    ban = (b.get("wording") or {}).get("banned", []) + (b.get("wording") or {}).get("bannedClaims", [])
    for w in ban:
        if w not in sc["avoid_words"]:
            sc["avoid_words"].append(w)


def P_brand_rel(slug, lang):
    """brands/<slug>/brand.<lang>.json nếu có (thương hiệu v2 sinh từ variants), không thì brand.json."""
    for base in (C.HOME, ROOT):
        if lang != "vi" and os.path.exists(os.path.join(base, "brands", slug, f"brand.{lang}.json")):
            return f"brands/{slug}/brand.{lang}.json"
    return f"brands/{slug}/brand.json"


def sample_brand(res, lang="vi"):
    """Thương hiệu mẫu trong brands/_demo-*/ khớp phong cách (brand.style) hoặc ngành (brand.industries ∋ category/
    mã loại video) → (slug, đường dẫn brand.json theo ngôn ngữ) hoặc None."""
    style = (res["style"].get("row") or {}).get("id", "")
    vt = res["video_type"]["row"]
    keys = {K.fold(vt.get("category", "")), K.fold(vt.get("id", ""))} | {K.fold(x) for x in K.split_list(vt.get("id", "").replace("-", ";"))}
    best = None
    for base in (C.HOME, ROOT):
        bdir = os.path.join(base, "brands")
        if not os.path.isdir(bdir):
            continue
        for slug in sorted(os.listdir(bdir)):
            if not slug.startswith("_demo-"):
                continue
            bj = os.path.join(bdir, slug, "brand.json")
            if not os.path.exists(bj):
                continue
            b = C.load_json(bj, {})
            sc = 2 if style and b.get("style") == style else 0
            inds = {K.fold(x) for x in b.get("industries", [])}
            if inds & keys or any(K.fold(vt.get("id", "")).startswith(i) for i in inds):
                sc += 1
            if sc and (not best or sc > best[0]):
                rel = f"brands/{slug}/brand.{lang}.json" if lang != "vi" and os.path.exists(os.path.join(bdir, slug, f"brand.{lang}.json")) \
                    else f"brands/{slug}/brand.json"
                best = (sc, slug, rel)
    return (best[1], best[2]) if best else None


def validate_plan(plan, work):
    from cutkit.checks import validate as VAL   # noqa: E402 (scripts/validate.py)
    v = VAL.check(plan, work, VAL.V(), check_files=False)
    return v.errors, v.warnings


# ------------------------------------------------------------------ markdown
def md_escape(s):
    return str(s or "").replace("|", "\\|").replace("\n", " ")


def thumb(work, clip, md_dir):
    if not work:
        return ""
    th = clip.get("thumbs") or []
    if not th:
        return ""
    rel = th[len(th) // 2]
    p = os.path.join(work, "ingest", rel)
    if not os.path.exists(p):
        return ""
    return f'<img src="{os.path.relpath(p, md_dir)}" width="96" alt="{clip["id"]}">'


def render_md(res, work=None, md_dir=None, plan_check=None):
    T, lang = L[res["lang"]], res["lang"]
    md_dir = md_dir or work or os.getcwd()
    vt, plat, fmt, dur, tpl = (res["video_type"], res["platform"], res["format"], res["duration"], res["template"])
    o = [f"# {T['title']}", "", f"> {T['draft_note']}", "", f"**{T['brief']}:** {res['brief']}", ""]
    o += style_block(res, T, lang)
    # summary table
    o += [f"## {T['summary']}", "", f"| {T['choice']} | {T['pick']} | {T['why']} | {T['alts']} |", "|---|---|---|---|"]

    def row(label, pick, why, alts):
        o.append(f"| {label} | **{md_escape(pick)}** | {md_escape(why)} | {md_escape(', '.join(alts) or T['none'])} |")
    sc = res.get("style") or {}
    if sc.get("row"):
        row(T["style_short"], pick_name(sc["row"], lang), sc["why"], sc["alts"])
    row(T["vtype"], pick_name(vt["row"], lang), vt["why"], vt["alts"])
    row(T["platform"], pick_name(plat["row"], lang), plat["why"], plat["alts"])
    row(T["format"], f"{fmt['aspect'] or '?'} · {fmt['w']}×{fmt['h']}", fmt["why"], [])
    row(T["duration"], f"{dur['seconds']:g} s", dur["why"], dur["alts"])
    row(T["template"], tpl["template"] + (f" · {T['mode']} {tpl['mode']}" if tpl.get("mode") else ""), tpl["why"],
        tpl["alts"])
    ty = res.get("typography") or {}
    if ty.get("row"):
        tr_ = ty["row"]
        fonts = " + ".join(x for x in (tr_.get("display_font"), tr_.get("body_font")) if x)
        row(T["typo"], pick_name(tr_, lang) + (f" ({fonts})" if fonts else ""), ty["why"], ty["alts"])
    st = res["story"]
    beats_s = " → ".join(ROLE_LABEL[lang][b["role"]] if b["label"] in ("", None) else b["label"] for b in res["beats"])
    row(T["story"], f"{pick_name(st['row'], lang)} ({beats_s})", st["why"], st["alts"])
    c = res["captions"]
    cr = c.get("row") or {}
    wpg = cr.get("words_per_group", "")
    wpg = (f"{wpg} {T['words']}/cụm" if lang == "vi" else f"{wpg} words/group") if wpg and len(wpg) <= 12 else ""
    cdesc = ", ".join(x for x in (wpg, K._short(cr.get("position", ""), 50) if cr.get("position") else "") if x)
    row(T["captions"], pick_name(cr, lang) + (f" ({cdesc})" if cdesc else "") if cr else T["none"], c["why"],
        c.get("alts", []))
    m = res["music"]
    mr = m.get("row") or {}
    bpm = mr.get("bpm_range", "")
    bpm = f"{K._short(bpm, 24)} BPM" if bpm and len(bpm) <= 24 else ""
    mdesc = ", ".join(x for x in (bpm, K._short(mr.get("instruments", ""), 50) if mr.get("instruments") else "") if x)
    row(T["music"], pick_name(mr, lang) + (f" ({mdesc})" if mdesc else "") if mr else T["none"], m["why"],
        m.get("alts", []))
    o.append("")
    if res.get("inherited"):
        # Brand → Project → Video: thiết lập lấy từ tầng trên (video ghi đè sau cùng trong plan.json)
        tier = {"brand": "thương hiệu" if lang == "vi" else "brand", "project": "dự án" if lang == "vi" else "project",
                "video": "video", "default": "mặc định" if lang == "vi" else "default"}
        o += [f"### {'Kế thừa' if lang == 'vi' else 'Inherited'}" + (f" ({'dự án' if lang == 'vi' else 'project'} {res['project']})" if res.get("project") else ""),
              "", f"| {'Thiết lập' if lang == 'vi' else 'Setting'} | {'Giá trị' if lang == 'vi' else 'Value'} | {'Từ' if lang == 'vi' else 'From'} |",
              "|---|---|---|"]
        for k, v in res["inherited"].items():
            o.append(f"| {k} | {md_escape(str(v['value']))} | {tier.get(v['source'], v['source'])} |")
        o.append("")
    o += script_block(res, T, lang)
    # hooks (SCR-02: verbal + visual + on-screen text)
    hk = res["hooks"]["options"]
    if hk:
        o += [f"## {T['hooks']}", ""]
        for i, h in enumerate(hk, 1):
            r = h["row"]
            o.append(f"{i}. **{pick_name(r, lang)}** – {T['formula']}: “{col(r, 'formula', lang)}”")
            if h.get("verbal"):
                o.append(f"   - {'Lời' if lang == 'vi' else 'Verbal'}: “{h['verbal']}”")
            if h.get("visual"):
                o.append(f"   - {T['visual']}: {h['visual']}")
            if h.get("text"):
                o.append(f"   - {'Chữ trên hình' if lang == 'vi' else 'On-screen text'}: «{h['text']}»")
            o.append(f"   - {T['why']}: {h['why']}")
        o.append("")
    # timeline table
    o += [f"## {T['timeline']}", "", f"| # | {T['time']} | {T['beat']} | {T['clips']} | {T['move']} | {T['trans']} | "
          f"{T['comps']} |", "|---|---|---|---|---|---|---|"]
    for i, b in enumerate(res["beats"], 1):
        if b["has_endcard"]:
            clips = T["endcard"]
        elif not res["has_work"]:
            clips = T["none"]
        elif b.get("matches"):
            clips = ", ".join(mm["clip"]["id"] + ("?" if mm["weak"] else "") for mm in b["matches"])
        else:
            clips = "⚠ " + T["no_footage"]
        o.append(f"| {i} | {fmt_t(b['start'])}–{fmt_t(b['end'])} | {md_escape(b['label'])} "
                 f"({ROLE_LABEL[lang][b['role']]}) | {md_escape(clips)} | "
                 f"{'—' if b['has_endcard'] else ' / '.join(b['moves'])} | {b['trans']} | "
                 f"{', '.join(b['components']) or T['none']} |")
    o.append("")
    # beat by beat
    o += [f"## {T['beats']}", ""]
    if not res["has_work"]:
        o += [f"_{T['no_work']}_", ""]
    for i, b in enumerate(res["beats"], 1):
        o.append(f"### {i} · {b['label']} — {ROLE_LABEL[lang][b['role']]} ({fmt_t(b['start'])}–{fmt_t(b['end'])}, "
                 f"{b['dur']:g} s)")
        o.append(f"- **{T['purpose']}:** {b['purpose'] or T['none']}")
        o.append(f"- **{T['narration']}:** {b['narration']} _(≈{b['word_budget']} {T['words']})_")
        if b["has_endcard"]:
            o.append(f"- **{T['footage']}:** {T['endcard']}")
        elif res["has_work"]:
            if b.get("matches"):
                o.append(f"- **{T['footage']}:**")
                for mm in b["matches"]:
                    cl = mm["clip"]
                    img = thumb(work, cl, md_dir)
                    flag = f" _({T['weak']})_" if mm["weak"] else ""
                    o.append(f"  - {img + ' ' if img else ''}`{cl['id']}` ({cl.get('duration', 0):g} s) – "
                             f"{cl.get('desc') or '—'}{flag}")
                if len(b["matches"]) < b["slots"]:
                    o.append(f"  - ⚠ {b['slots'] - len(b['matches'])} × {T['no_footage'].lower()}")
            else:
                o.append(f"- **{T['footage']}:** ⚠ **{T['no_footage']}**")
        if not b["has_endcard"]:
            o.append(f"- **{T['move']}:** {' / '.join(b['moves'])} ({b['move_why']}) · **{T['trans']}:** "
                     f"{b['trans']} ({b['trans_why']})")
        if b["component_rows"]:
            names = [f"{pick_name(r, lang)} (`{r['plan_value']}`" + (f" – {K._short(r['avoid'], 60)}"
                                                                    if r.get("avoid") else "") + ")"
                     for r in b["component_rows"]]
            o.append(f"- **{T['comps']}:** {', '.join(names)}")
        o.append("")
    # warnings + rules
    o += [f"## {T['warnings']}", ""]
    if res["rules"]:
        o += [f"**{T['g_rules']}**", ""]
        for r in res["rules"]:
            label = T["src_rules"] + (f" #{r['num']}" if r.get("num") else "")
            o.append(f"- 📏 **{label}** – {K._short(r.get('rule', ''), 220)}")
        o.append("")
    groups = {"avoid": [], "tech": [], "data": []}
    for text, src in res["warnings"]:
        g = ("tech" if src in ("platforms.csv", "music.csv", "captions.csv", "typography.csv", "templates")
             else "data" if src in ("brainstorm", "clips.json", "storyboard") else "avoid")
        groups[g].append((text, src))
    for g, key in (("avoid", "g_avoid"), ("tech", "g_tech"), ("data", "g_data")):
        if not groups[g] and not (g == "data" and plan_check is not None):
            continue
        o += [f"**{T[key]}**", ""]
        for text, src in groups[g]:
            o.append(f"- ⚠ {text}" + (f" _({src})_" if src else ""))
        if g != "data":
            o.append("")
    if plan_check is not None:
        errs, warns = plan_check
        o.append(f"- 🧪 plan.draft.json: validate.py --no-files → {len(errs)} "
                 f"{'lỗi' if lang == 'vi' else 'errors'}, {len(warns)} {'cảnh báo' if lang == 'vi' else 'warnings'}")
        for e in errs:
            o.append(f"  - ✗ {e}")
    o.append("")
    o += [f"## {T['approve']}", ""] + [f"- [ ] {x}" for x in T["approve_items"]] + [""]
    o.append(f"<sub>{K.CREDIT}. " + ("Đề xuất chỉ để tham khảo – không bao giờ đè lên ý người dùng hay RULES.md."
                                     if lang == "vi" else "Recommendations only – never override the user or RULES.md.")
             + "</sub>")
    return "\n".join(o) + "\n"


def script_block(res, T, lang):
    """SCR-01..06: the script brief – how this video talks (or doesn't), before any line is written."""
    sc = res.get("script") or {}
    if not sc:
        return []
    vi = lang == "vi"
    ss = res.get("script_style") or {}
    o = [f"## {'Kịch bản – cách video nói' if vi else 'Script brief – how this video talks'}", ""]
    o.append(f"**{sc.get('name')}** (`{sc.get('style')}`) — {fmt_style_voice(sc.get('voice'), lang)}"
             + (f" · {'ngôi' if vi else 'POV'}: {sc['pov']}" if sc.get("pov") else ""))
    o.append("")
    o.append(f"- **{T['why']}:** {ss.get('why') or T['none']}" + (f" · {T['alts']}: {', '.join(ss['alts'])}" if ss.get("alts") else ""))
    gb = sc.get("genre") or {}
    if gb.get("id"):   # SCR-09
        o.append(f"- **{'Thể loại' if vi else 'Genre'}:** {gb.get('name_vi') if vi else gb.get('name')} (`{gb['id']}`) – "
                 f"{gb.get('why', '')} · {'cách đọc' if vi else 'delivery'}: `{gb.get('delivery', '')}`")
        for k, lab in (("hook_rule", "Câu mở" if vi else "Hook"), ("must_have", "Phải có" if vi else "Must have"),
                       ("banned", "Cấm" if vi else "Banned"), ("cta_rule", "Kêu gọi" if vi else "CTA")):
            if gb.get(k):
                o.append(f"  - **{lab}:** {gb[k]}")
    if sc.get("tone"):
        o.append(f"- **{'Giọng' if vi else 'Tone'}:** {sc['tone']}")
    if sc.get("sentence_rules"):
        o.append(f"- **{'Câu' if vi else 'Sentences'}:** {sc['sentence_rules']}")
    if sc.get("example"):
        o.append(f"- **{'Nghe như' if vi else 'Sounds like'}:** “{sc['example']}”")
    if sc.get("voice") == "text-only":
        o.append(f"- **{'Lời dẫn' if vi else 'Voice-over'}:** " + ("không – chữ trên hình + nhạc/âm thật (SCR-04); "
                                                                   "plan để audio.voice trống" if vi else
                                                                   "none – on-screen text + music/natural sound (SCR-04)"))
    else:
        o.append(f"- **{'Ngân sách chữ' if vi else 'Word budget'}:** ≈{sc.get('budget_total', 0)} "
                 f"{'âm tiết' if vi else 'words'} " + ("(đọc to + bấm giờ trước khi đọc giọng)" if vi else
                                                       "(read aloud and time it before voicing)"))
    o.append("")
    o += [f"**{'Bảng nhịp' if vi else 'Beat sheet'}**" + (f" ({sc['sheet'].split('_')[1]} s)" if sc.get("sheet") else ""), "",
          f"| {T['time']} | {T['beat']} | {T['purpose']} | {'Chữ' if vi else 'Words'} |", "|---|---|---|---|"]
    for b in sc.get("beat_sheet", []):
        o.append(f"| {fmt_t(b['start'])}–{fmt_t(b['end'])} | {md_escape(b['label'])} | {md_escape(b['purpose'])} | "
                 f"{b['words'] or '—'} |")
    o.append("")
    o += [f"**{'Giữ người xem' if vi else 'Retention beats'}**", ""]
    for r in sc.get("retention", []):
        o.append(f"- {fmt_t(r['t']) if r['t'] is not None else ('suốt video' if vi else 'throughout')} – {r['what']}")
    cta = sc.get("cta") or {}
    o += ["", f"- **{'Kêu gọi' if vi else 'CTA'}:** {cta.get('style') or T['none']} · {cta.get('mode', '')}"
          + (f" · {'thương hiệu' if vi else 'brand'}: «{cta['brand']}»" if cta.get("brand") else "")]
    if sc.get("avoid_words"):
        o.append(f"- **{'Không dùng' if vi else 'Avoid'}:** " + ", ".join(f"«{w}»" for w in sc["avoid_words"]))
    if sc.get("avoid_style"):
        o.append(f"- **{'Tránh' if vi else 'Avoid'}:** {sc['avoid_style']}")
    o.append(f"- **{'Các bước' if vi else 'Steps'}:** " + " → ".join(sc.get("steps", [])))
    o += [""] + refs_block(sc.get("refs") or [], vi)
    return o + [""]


def refs_block(refs, vi):
    """SCR-07: learned reference patterns (data/reference-patterns.csv) – follow their pacing, register, turn, density."""
    o = [f"**{'Học từ video tham khảo (SCR-07)' if vi else 'Learn from references (SCR-07)'}**", ""]
    if not refs:
        o.append("- " + ("Chưa có video tham khảo cho ngành/định dạng này – xin người dùng 1–3 link video họ thích, rồi "
                         "`learn_ref.py add <link> --industry <ngành>` → `analyze` → `notes` → `save` "
                         "(docs/scripting/REFERENCES.md)." if vi else
                         "No reference patterns for this industry/format yet – ask the user for 1–3 videos they like, then "
                         "`learn_ref.py add <link> --industry <id>` → `analyze` → `notes` → `save` (docs/scripting/REFERENCES.md)."))
        return o
    o.append("- " + ("Viết theo nhịp, xưng hô, bước ngoặt và mật độ thông tin của các mẫu này – học cách nói, KHÔNG chép "
                     "câu chữ của video gốc." if vi else
                     "Follow these patterns' pacing, register, turn and fact density – learn how they talk, never copy "
                     "their lines."))
    for r in refs:
        why = (r.get("why_it_works_vi") if vi else "") or r.get("why_it_works", "")
        o.append(f"- `{r['id']}` ({r.get('format', '')}{', ' + r['strength'] if r.get('strength') else ''}) – "
                 f"{r.get('narration_mode', '')}, {r.get('speaker', '')}; "
                 f"{'xưng hô' if vi else 'register'}: {r.get('register_vi', '')}")
        for label_vi, label_en, k in (("Câu mở", "Hook", "hook_pattern"), ("Nhịp", "Beats", "beats"),
                                      ("Bước ngoặt", "Turn", "turn"), ("Thông tin", "Facts", "facts_density"),
                                      ("Lý do hành động", "Reason to act", "reason_to_act"), ("Kêu gọi", "CTA", "cta_style"),
                                      ("Tốc độ", "Pace", "pace"), ("Dựng", "Edit", "edit_rhythm"),
                                      ("Phụ đề", "Captions", "captions"), ("Chữ chú thích", "Callouts", "text_callouts")):
            if r.get(k):
                o.append(f"  - {label_vi if vi else label_en}: {md_escape(K._short(r[k], 220))}")
        if why:
            o.append(f"  - {'Vì sao hiệu quả' if vi else 'Why it works'}: {md_escape(K._short(why, 220))}")
        if r.get("avoid"):
            o.append(f"  - {'Tránh' if vi else 'Avoid'}: {md_escape(K._short(r['avoid'], 160))}")
    return o


def style_block(res, T, lang):
    sc = res.get("style") or {}
    st = sc.get("row")
    o = [f"## {T['style']}", ""]
    if not st:
        return o + [f"_{T['no_style']}_", ""]
    impl = sc.get("impl") or {}
    head = f"**{pick_name(st, lang)}**"
    other = st.get("name") if lang == "vi" else st.get("name_vi")
    if other and other != pick_name(st, lang):
        head += f" ({other})"
    meta = " · ".join(x for x in (st.get("category"), st.get("mood")) if x)
    o.append(head + (f" · {meta}" if meta else "") + f" — {T['status'].get(impl.get('status'), '')}")
    o.append("")
    o.append(f"- **{T['why']}:** {sc.get('why') or T['none']}")
    for key, field in (("grade", "color_grade"), ("palette", "palette_logic"), ("text_t", "text_treatment"),
                       ("motion", "motion_personality"), ("pace", "pace"), ("refs", "references")):
        if st.get(field):
            o.append(f"- **{T[key]}:** {st[field]}")
    ty = (res.get("typography") or {}).get("row")
    if ty:
        fonts = " + ".join(x for x in (ty.get("display_font"), ty.get("body_font")) if x)
        o.append(f"- **{T['typo']}:** {pick_name(ty, lang)}" + (f" – {fonts}" if fonts else ""))
    lists = " · ".join(x for x in (st.get("transitions"), st.get("camera")) if x)
    if lists:
        o.append(f"- **{T['style_lists']}:** {lists} _({T['star']})_")
    tpl = res["template"]
    built = tpl["template"] + (f"/{tpl['mode']}" if tpl.get("mode") else "")
    o.append(f"- **{T['built']}:** {built}" + (f" _(implemented_by: {st['implemented_by']})_"
                                                if st.get("implemented_by") else ""))
    if impl.get("status") != "ready":
        alt = sc.get("ready_alt")
        if alt is not None:
            ai = sc.get("ready_alt_impl") or {}
            o.append(f"- ⚠ **{T['closest']}:** {pick_name(alt, lang)} ({ai.get('template')}"
                     f"{'/' + ai['mode'] if ai.get('mode') else ''})")
    if sc.get("alts"):
        o.append(f"- **{T['alts']}:** {', '.join(sc['alts'])}")
    return o + [""]


def to_jsonable(res):
    def clean(x):
        if isinstance(x, dict):
            return {k: clean(v) for k, v in x.items() if k not in ("component_rows", "idx", "alt_rows")}
        if isinstance(x, (list, tuple)):
            return [clean(v) for v in x]
        return x
    out = clean(res)
    for b in out["beats"]:
        b["matches"] = [{"clip": m["clip"]["id"], "desc": m["clip"].get("desc", ""), "score": m["score"],
                         "weak": m["weak"]} for m in b.get("matches", [])]
    return out


# ------------------------------------------------------------------ CLI
def variant_lines(LK, look_pick, vi):
    """Dòng biến thể cho kịch bản phân cảnh: biến thể đề bài trúng (nếu có) kèm cảnh mở + hiệu ứng mặc định, và các biến thể khác của
    phong cách chính để người dùng xem cùng (variants-plan Phần A)."""
    main = look_pick["looks"][look_pick["main"]]
    vs = LK.look_variants(main)
    if not vs:
        return []
    out = []
    vid = look_pick.get("variant")
    if vid:
        v = next(x for x in vs if x["variant"] == vid)
        pf, fxd = v.get("prefer") or {}, v.get("fx_defaults") or {}
        out.append(("  - Biến thể hợp hơn: " if vi else "  - Better variant: ") + f"`{main['id']}/{vid}` **{v['name_vi']}** – {v.get('tagline_vi', '')}"
                   + (f" · vì: {', '.join(look_pick['why'].get('variant') or [])}" if vi else f" · because: {', '.join(look_pick['why'].get('variant') or [])}"))
        out.append(("    film.json ghi `\"variant\": \"" if vi else "    film.json: `\"variant\": \"") + vid + "\"`"
                   + ((f"; mở bằng cảnh `{pf['open']}`" if vi else f"; open on `{pf['open']}`") if pf.get("open") else "")
                   + ((f"; hiệu ứng mặc định tự áp: {', '.join(f'{k}={LK.LP.fx_req(x)[0]}' for k, x in fxd.items())}" if vi
                       else f"; default effects apply: {', '.join(f'{k}={LK.LP.fx_req(x)[0]}' for k, x in fxd.items())}") if fxd else ""))
    others = [x for x in vs if x["variant"] != vid]
    if others:
        out.append(("  - Bộ áo khác của phong cách này: " if vi else "  - Other dresses of this look: ")
                   + " · ".join(f"`{main['id']}/{x['variant']}` {x['variant_name_vi']} ({x.get('axis', '')})" for x in others))
    return out


def main():
    ap = argparse.ArgumentParser(description="Brainstorm + storyboard từ brief và cảnh quay (đề xuất để duyệt)")
    ap.add_argument("brief", help="mô tả ngắn video cần làm (tiếng Việt hoặc tiếng Anh)")
    ap.add_argument("--work", help="thư mục làm việc work/<slug> (đọc ingest/clips.json; nơi ghi khi --out)")
    ap.add_argument("--platform", help="nền tảng (id trong platforms.csv, vd tiktok)")
    ap.add_argument("--duration", type=float, help="thời lượng mong muốn (giây)")
    ap.add_argument("--lang", choices=["vi", "en"], help="ngôn ngữ storyboard (mặc định theo dự án, không có thì vi)")
    ap.add_argument("--template", choices=list(TEMPLATE_ENGINE), help="ép mẫu dựng")
    ap.add_argument("--brand", help="slug thương hiệu trong brands/ (mặc định: của dự án; không có dự án → thương hiệu MẪU theo ngành)")
    ap.add_argument("--project", help="slug dự án (projects/<slug>) – kế thừa thương hiệu → dự án → video; tự nhận khi --work nằm trong dự án")
    ap.add_argument("--style", help="ép phong cách (id trong data/styles.csv) – mặc định theo thương hiệu/dự án nếu có")
    ap.add_argument("--script-style", help="ép kiểu kịch bản (id trong data/script-styles.csv, vd pov-first-person, text-only-music)")
    ap.add_argument("--out", action="store_true", help="ghi <work>/storyboard.md + <work>/plan.draft.json")
    ap.add_argument("--out-name", help="ghi storyboard.<tên>.md + plan.<tên>.json thay vì storyboard.md + plan.draft.json (không đè bản cũ)")
    ap.add_argument("--no-effects", action="store_true", help="phim Remotion: bỏ bộ chọn hiệu ứng (scripts/director.py) – chỉ để so sánh")
    ap.add_argument("--json", action="store_true", help="in kết quả JSON thay vì Markdown")
    ap.add_argument("--data", help="thư mục data khác (dùng cho test)")
    ap.add_argument("--rules", help="RULES.md khác (dùng cho test)")
    a = ap.parse_args()
    if a.out and not a.work:
        ap.error("--out cần --work work/<slug>")
    work = None
    if a.work:
        work = C.work_dir(a.work)
    from cutkit.core import project as P   # noqa: E402 (scripts/project.py – Brand → Project → Video)
    pslug = a.project or P.detect_project(work)
    if a.project and work is None:
        ap.error("--project cần --work (project.py add-video <dự án> <video> tạo thư mục video)")
    tiers = P.resolve(None, work, pslug, a.lang, a.brand) if (pslug or a.brand) else None
    lang = a.lang or (tiers["lang"] if tiers else "vi")
    a.lang = lang
    inh = (tiers or {}).get("values", {})

    def inherited(k, given=None):
        """Giá trị người dùng ghi trên dòng lệnh > dự án > thương hiệu."""
        if given not in (None, ""):
            return given
        v = inh.get(k)
        return v["value"] if v and v["source"] in ("brand", "project") else None
    brand_slug = a.brand or (tiers or {}).get("brandSlug") or "_demo"
    brand = P_brand_rel(brand_slug, lang)
    if not os.path.exists(C.brand_path(brand)):
        ap.error(f"không thấy {brand}")
    tier_label = {"brand": f"thương hiệu {brand_slug}" if lang == "vi" else f"brand {brand_slug}",
                  "project": f"dự án {pslug}" if lang == "vi" else f"project {pslug}"}
    why = {k: (f"kế thừa từ {tier_label[v['source']]}" if lang == "vi" else f"inherited from {tier_label[v['source']]}")
           for k, v in inh.items() if v["source"] in tier_label}
    kb = K.KB(a.data, a.rules)
    bs = Brainstorm(kb, a.brief, work, inherited("platform", a.platform), inherited("duration", a.duration), lang,
                    inherited("template", a.template), None, brand_slug,
                    style=inherited("style", a.style), captions=inherited("captions"), music=inherited("music"), why=why,
                    typography=inherited("typography"), script_style=inherited("scriptStyle", a.script_style),
                    template_inherited=not a.template and bool(inherited("template")))
    res = bs.run()
    if not a.brand and not (tiers or {}).get("brandSlug"):
        # VIS-08: chưa có thương hiệu khách → dùng thương hiệu MẪU của đúng ngành/phong cách (brands/_demo-<ngành>)
        # thay vì thương hiệu mẫu chung, để bản nháp không mang bảng màu/phông của video khác.
        sb = sample_brand(res, lang)
        if sb:
            brand_slug, brand = sb
            res["brand"] = {"slug": brand_slug, "why": "sample brand for this style/industry"}
    if brand_slug.startswith("_demo"):
        bs.warn(f"plan.draft.json dùng thương hiệu MẪU (brands/{brand_slug}) – đổi «brand» sang thương hiệu thật trước khi dựng"
                if lang == "vi" else f"plan.draft.json uses the SAMPLE brand brands/{brand_slug} – set “brand” to the real client first",
                "brainstorm")
        res["warnings"] = bs.warnings
    if tiers:
        bd = tiers.get("brandData") or {}
        if bd.get("status") == "draft":
            bs.warn(f"thương hiệu {brand_slug} còn là NHÁP – duyệt (brand.py approve) trước khi dựng" if lang == "vi"
                    else f"brand {brand_slug} is still a DRAFT – approve it (brand.py approve) before rendering", "brand")
        tone = (bd.get("tone") or {}).get("summary")
        if tone:
            bs.warn(("giọng văn của thương hiệu: " if lang == "vi" else "brand tone of voice: ") + tone, "brand")
        ban = (bd.get("wording") or {}).get("banned", []) + (bd.get("wording") or {}).get("bannedClaims", [])
        if ban:
            bs.warn(("không dùng trong lời/chữ: " if lang == "vi" else "never use in narration/on-screen text: ") + "; ".join(ban), "brand")
        if bd.get("legal"):
            bs.warn(("dòng pháp lý phải có trong video: " if lang == "vi" else "legal line required: ") + bd["legal"], "brand")
        for k in ("intro", "outro"):
            if inh.get(k):
                bs.warn((f"đoạn {'mở' if k == 'intro' else 'kết'} chung của dự án: {inh[k]['value']} (ghép tay – chưa tự ghép)"
                         if lang == "vi" else f"project {k}: {inh[k]['value']} (add manually – not auto-spliced yet)"), "project")
        res["warnings"] = bs.warnings
        res["inherited"] = {k: {"value": v["value"], "source": v["source"]} for k, v in inh.items()}
        res["project"] = pslug
    if (inh.get("delivery") or {}).get("source") in ("brand", "project"):
        res["script_delivery"] = inh["delivery"]["value"]
    add_brand_to_script(res, brand, lang, tiers)
    slug = os.path.basename(os.path.normpath(work)) if work else K.slugify(a.brief, 30)
    res["no_effects"] = a.no_effects
    plan = make_plan(res, slug, brand)
    look_pick = None
    if plan.get("template") == "look-hf":
        # LOOK-01: video dọc dựng theo PHONG CÁCH của ngành (looks/<id>/ → film.json → look-hf)
        try:
            from cutkit.styles import look as LK   # noqa: E402 (scripts/look.py)
        except ImportError:
            LK = None
        look_pick = LK and LK.pick(a.brief + " " + " ".join(str((res.get(k) or {}).get("id") or "") for k in ("video_type", "style")), None, 2)
        if look_pick:
            plan["lookPick"] = {k: look_pick[k] for k in ("main", "why", "alternates")}
            if look_pick.get("variant"):          # biến thể thắng chỉ khi đề bài trúng từ khoá riêng của nó (look.py pick_variant)
                plan["lookPick"]["variant"] = look_pick["variant"]
            res["template"] = dict(res["template"], template="look-hf", mode=None)
    apply_genre(res, plan, a, (plan.get("lookPick") or {}).get("main"), lang, getattr(bs.kb, "data_dir", None))
    check = validate_plan(plan, work or ROOT)
    if a.json:
        out = to_jsonable(res)
        out["plan_draft"] = plan
        out["plan_check"] = {"errors": check[0], "warnings": check[1]}
        print(json.dumps(out, ensure_ascii=False, indent=2))
    md = render_md(res, work, work, check)
    if plan.get("template") == "look-hf" and look_pick:
        vi = lang == "vi"
        L = look_pick["looks"]
        row = lambda i: (f"`{i}` **{L[i]['name_vi']}** – {L[i].get('tagline_vi', '')} · ảnh mẫu: `looks/{i}/posters/_sheet.jpg`")  # noqa: E731
        md = md.rstrip("\n") + "\n\n" + "\n".join([
            "## " + ("Dựng – theo phong cách của ngành (LOOK-01)" if vi else "Edit – by industry look (LOOK-01)"),
            ("Phần «Phong cách» ở trên chỉ còn là gợi ý nhịp; hình ảnh của phim do PHONG CÁCH quyết." if vi
             else "The style section above is pacing advice only; the film's visuals come from the LOOK."),
            ("- Phong cách đề xuất: " if vi else "- Proposed look: ") + row(look_pick["main"])
            + ("" if look_pick["why"]["confident"] else (" _(đề bài không khớp rõ ngành nào – để người dùng chọn bằng mắt)_" if vi else " _(no clear industry match – let the user pick by eye)_")),
        ] + variant_lines(LK, look_pick, vi) + [("- Khác hẳn: " if vi else "- Clearly different: ") + row(i) for i in look_pick["alternates"]] + [
            ("1. Cho người dùng XEM ba tờ ảnh mẫu rồi chọn (STO-05); `look.py show <id>` in bảng cảnh của phong cách đã chọn." if vi
             else "1. Show the user the three poster sheets and let them pick (STO-05); `look.py show <id>` prints the chosen look's scene table."),
            ("2. Sau khi có giọng + mốc từng chữ: viết `film.json` (looks/README.md) – mỗi câu một cảnh, đổi kiểu cảnh liên tục, câu không có "
             "cảnh hợp thì viết cảnh riêng; `film_check.py`, snapshot 10–14 khung và NHÌN." if vi else
             "2. After voice + word timings: write `film.json` (looks/README.md) – one scene per sentence, keep changing scene kinds, write a "
             "custom scene where none fits; run `film_check.py`, snapshot 10–14 frames and LOOK."),
            ("Các cảnh và thẻ gợi ý theo nhịp ở trên nằm trong `plan._ideas` – chỉ là gợi ý." if vi
             else "The beat sheet's shot matches and card ideas are kept in `plan._ideas` – suggestions only.")]) + "\n"
    if res.get("effects"):
        from cutkit.legacy import director as DIR   # noqa: E402
        md = md.rstrip("\n") + "\n\n" + "\n".join(DIR.render_md(res["effects"]["rows"], res["effects"]["summary"], lang)) + "\n"
    if a.out:
        os.makedirs(work, exist_ok=True)
        sb_name, plan_name = (f"storyboard.{a.out_name}.md", f"plan.{a.out_name}.json") if a.out_name else ("storyboard.md", "plan.draft.json")
        with open(os.path.join(work, sb_name), "w", encoding="utf-8") as f:
            f.write(md)
        with open(os.path.join(work, plan_name), "w", encoding="utf-8") as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)
            f.write("\n")
        if not a.json:
            rel = os.path.relpath(work, C.HOME) if work.startswith(C.HOME + os.sep) else work
            print(f"đã ghi {rel}/{sb_name} và {rel}/{plan_name} "
                  f"(validate --no-files: {len(check[0])} lỗi, {len(check[1])} cảnh báo)")
            print(f"  {pick_name(res['video_type']['row'], a.lang)} · {pick_name(res['platform']['row'], a.lang)} · "
                  f"{res['duration']['seconds']:g} s · {res['template']['template']}"
                  f"{' · ' + res['template']['mode'] if res['template'].get('mode') else ''} · "
                  f"{len(res['beats'])} đoạn · {len(plan['shots'])} cảnh")
    elif not a.json:
        print(md)
    sys.exit(1 if check[0] else 0)


if __name__ == "__main__":
    main()
