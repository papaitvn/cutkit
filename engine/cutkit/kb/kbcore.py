"""kbcore – lõi tra cứu kho kiến thức cutkit (data/*.csv + RULES.md): gập dấu tiếng Việt, BM25, đoán miền.

Search/brainstorm engine core for the Cutkit knowledge base. Pure Python stdlib.
Cutkit knowledge engine: one CSV per domain, BM25 over text columns,
keyword-based domain auto-detection. Re-implemented here (no code copied), plus:
  • Vietnamese accent folding (NFD, strip marks, đ→d) on both corpus and query → "dong be tong" ≈ "đổ bê tông";
  • adjacent-syllable bigrams (Vietnamese words are multi-syllable), so phrase matches rank higher;
  • field weights (name/keywords/keywords_vi count more than free text); `sources`/`confidence` are not indexed;
  • `rules` domain parsed live from RULES.md.

Used by scripts/search.py, scripts/brainstorm.py and scripts/build_data.py. Data dir can be overridden with the
env var CUTKIT_DATA (and RULES.md with CUTKIT_RULES) – tests point them at tests/fixtures/.
"""
import csv
import difflib
import json
import math
import os
import re
import unicodedata
from collections import defaultdict

from cutkit import app as _app  # noqa: E402

ROOT = _app.ROOT
SCRIPTS = _app.SCRIPTS
CREDIT = "Cutkit knowledge base (data/*.csv, sources in data/SOURCES.md)"

# ---------------------------------------------------------------- domains
DOMAINS = {
    "video-types": {"file": "video-types.csv",
                    "show": ["category", "goal", "audience", "platforms", "aspect", "duration_s", "shot_len_s", "pace",
                             "template", "mode", "story_structure", "hook_types", "caption_style", "music_mood",
                             "voice", "do", "avoid"]},
    "platforms": {"file": "platforms.csv",
                  "show": ["aspect", "resolution", "max_duration_s", "ideal_duration_s", "safe_zone", "caption_notes",
                           "loudness_target", "notes"]},
    "story": {"file": "story-structures.csv", "show": ["goal", "beats", "best_for", "notes"]},
    "hooks": {"file": "hooks.csv",
              "show": ["type", "formula_en", "formula_vi", "example_en", "example_vi", "visual", "best_for", "avoid"]},
    "transitions": {"file": "transitions.csv",
                    "show": ["type", "motivation", "duration", "when", "avoid", "cutkit", "engines"]},
    "camera": {"file": "camera-moves.csv", "show": ["type", "effect", "speed", "when", "avoid", "cutkit"]},
    "captions": {"file": "captions.csv",
                 "show": ["kind", "words_per_group", "max_chars_per_line", "lines", "reading_speed", "timing",
                          "position", "contrast", "emphasis", "vietnamese_notes", "best_for"]},
    "music": {"file": "music.csv",
              "show": ["kind", "bpm_range", "energy", "instruments", "best_for", "mix", "free_sources", "avoid"]},
    "style": {"file": "styles.csv",
              "show": ["category", "mood", "color_grade", "palette_logic", "typography", "text_treatment",
                       "motion_personality", "transitions", "camera", "caption_style", "music_mood", "pace",
                       "best_for", "avoid", "implemented_by", "references", "rule_conflicts"]},
    "template": {"file": "templates.csv",
                 "show": ["engine", "location", "readiness", "formats", "styles", "best_for", "supports", "missing",
                          "inputs_needed", "license", "setup", "notes"]},
    "typography": {"file": "typography.csv",
                   "show": ["display_font", "body_font", "mono_font", "vietnamese_support", "weights", "mood",
                            "best_for_styles", "caption_ok", "license", "source", "notes"]},
    "components": {"file": "components.csv",
                   "show": ["source", "group", "plan_type", "plan_value", "templates", "modes", "fit", "use",
                            "description", "video_types", "moods", "roles", "avoid", "read"]},
    "script": {"file": "script-styles.csv",
               "show": ["voice", "pov", "tone", "when_to_use", "sentence_rules_vi", "sentence_rules_en", "structures", "hook_types", "cta_style",
                        "example_vi", "example_en", "best_for", "avoid"]},
    "cliches": {"file": "script-cliches.csv",
                "show": ["lang", "kind", "level", "match", "why", "better_vi", "better_en"]},
    "refs": {"file": "reference-patterns.csv",
             "show": ["industry", "format", "strength", "narration_mode", "speaker", "register_vi", "hook_type",
                      "hook_pattern", "beats", "turn", "facts_density", "reason_to_act", "cta_style", "pace",
                      "edit_rhythm", "captions", "text_callouts", "effects", "sound", "end_card", "why_it_works",
                      "why_it_works_vi", "avoid", "user_note"]},
    "rules": {"file": None, "show": ["kind", "num", "date", "feedback", "rule", "check", "section"]},
}
DOMAIN_ALIASES = {"styles": "style", "templates": "template", "fonts": "typography", "font": "typography",
                  "story-structures": "story", "camera-moves": "camera", "video-type": "video-types",
                  "types": "video-types", "platform": "platforms", "hook": "hooks", "transition": "transitions",
                  "caption": "captions", "component": "components", "rule": "rules", "luat": "rules",
                  "script-styles": "script", "script-style": "script", "scripts": "script", "narration": "script",
                  "cliche": "cliches", "script-cliches": "cliches", "sao-ngu": "cliches",
                  "ref": "refs", "references": "refs", "reference": "refs", "reference-patterns": "refs",
                  "tham-khao": "refs"}

# Columns that are never indexed (URLs, provenance, file paths) and per-column weights.
NO_INDEX = {"sources", "confidence", "level", "source_url", "channel", "views", "duration_s", "preview", "poster", "read", "license", "free_sources", "source", "location"}
FIELD_WEIGHT = {"id": 2, "name": 3, "name_vi": 3, "keywords": 3, "keywords_vi": 3, "type": 2, "category": 2,
                "kind": 1, "plan_value": 2, "group": 2, "rule": 2, "feedback": 1}

# Phrases (already accent-folded) that route a query to a domain, weighted by word count .
DOMAIN_HINTS = {
    "video-types": ["video type", "loai video", "the loai", "genre", "category", "kieu video", "dang video",
                    "company profile", "gioi thieu cong ty", "testimonial", "recruitment", "tuyen dung",
                    "product demo", "explainer", "event recap", "su kien", "tutorial", "how to", "huong dan",
                    "real estate", "bat dong san"],
    "platforms": ["platform", "nen tang", "tiktok", "reels", "instagram", "shorts", "youtube", "facebook",
                  "linkedin", "zalo", "website hero", "aspect ratio", "ty le khung", "safe zone", "vung an toan",
                  "resolution", "do phan giai", "max duration", "thoi luong toi da", "trade show"],
    "story": ["story", "structure", "story structure", "cau truc", "cau chuyen", "beats", "beat", "narrative",
              "cot truyen", "kich ban", "script", "aida", "pas", "problem solution", "before after",
              "three act", "3 hoi", "storytelling", "ke chuyen"],
    "hooks": ["hook", "hooks", "cau mo", "mo dau", "opening line", "first 3 seconds", "3 giay dau",
              "scroll stop", "giu nguoi xem", "cau dau", "thumb stop", "attention"],
    "transitions": ["transition", "transitions", "chuyen canh", "cut", "cat canh", "whip", "wipe", "dip",
                    "flash", "light leak", "leak", "blur", "j cut", "l cut", "match cut", "jump cut",
                    "cross dissolve", "dissolve", "smash cut", "editing grammar"],
    "camera": ["camera", "camera move", "may quay", "chuyen dong may", "push in", "day may", "pull out",
               "lui may", "lia may", "zoom", "pan", "tilt", "dolly", "ken burns", "punch in", "parallax", "drone",
               "gimbal", "handheld", "orbit", "truck", "pedestal", "crane"],
    "captions": ["caption", "captions", "subtitle", "subtitles", "phu de", "chu chay", "reading speed",
                 "toc do doc", "cps", "wpm", "karaoke", "text style", "on screen text",
                 "chu tren man hinh", "line break", "ngat dong", "ngat cum", "caption style"],
    "music": ["music", "nhac", "nhac nen", "bgm", "sfx", "sound effect", "hieu ung am thanh", "bpm",
              "mood", "tam trang", "loudness", "lufs", "ducking", "whoosh", "am thanh", "mix", "beat drop",
              "soundtrack", "royalty free", "ban quyen nhac"],
    "style": ["style", "styles", "phong cach", "look", "visual style", "color grade", "colour grade", "grading",
              "chinh mau", "tone mau", "mood board", "aesthetic", "tham my", "cinematic look", "phong cach hinh anh",
              "gu", "motion personality"],
    "template": ["template", "templates", "mau dung", "mau video", "readiness", "remotion", "hyperframes",
                 "doc concrete short", "brand film wide", "look hf", "scene system", "engine", "bo dung"],
    "typography": ["typography", "font", "fonts", "phong chu", "kieu chu", "font pairing", "display font",
                   "body font", "typeface", "be vietnam pro", "google fonts", "font tieng viet", "dau tieng viet",
                   "diacritics"],
    "components": ["component", "components", "thanh phan", "overlay", "callout", "checklist", "stat",
                   "so lieu", "endcard", "end card", "khung ket", "lower third", "ten nguoi noi", "card",
                   "the motion", "tags", "chong nhan",
                   "khau hieu", "slogan", "freeze", "dung hinh", "frame", "khung nhan dien"],
    "script": ["script style", "kieu kich ban", "kieu loi dan", "giong ke", "ngoi ke", "loi ke", "narration",
               "narration mode", "voice over", "voiceover", "loi dan", "pov", "goc nhin", "xung ho", "tone of voice",
               "giong van", "asmr", "text only", "chi chu", "khong loi dan", "mini skit", "tieu pham", "dialogue",
               "hoi thoai", "testimonial voice", "loi khach", "ke chuyen co nut that", "talking to one friend"],
    "cliches": ["cliche", "cliches", "sao ngu", "tu sao rong", "sao rong", "banned phrase", "van mau", "cau sao",
                "presentation phrase", "uy tin chat luong", "hang dau", "giai phap toi uu", "mang den trai nghiem",
                "buzzword", "buzzwords", "corporate speak"],
    "refs": ["reference video", "reference videos", "video tham khao", "mau tham khao", "tham khao", "reference pattern",
             "video mau", "video nguoi dung thich", "learn from", "hoc tu video", "video hay"],
    "rules": ["rule", "rules", "luat", "so luat", "quy tac", "quy dinh", "cam", "forbidden", "khong duoc",
              "gop y", "feedback", "user note", "loi che", "nguoi dung che"],
}
_CONTEXT_DOMAINS = {"video-types", "platforms"}
_TIEBREAK = ["rules", "style", "video-types", "script", "refs", "story", "hooks", "cliches", "platforms", "typography", "captions", "music",
             "transitions", "camera", "template", "components"]

# ---------------------------------------------------------------- text
_STOP = {
    # en – only words that are NOT also Vietnamese syllables once accents are folded
    # (be→bê, to→tô, an→an toàn, in→in ấn, on→ổn, at→át, it→ít, do→đổ … stay searchable)
    "the", "and", "or", "of", "for", "with", "is", "are", "by", "this", "that", "from", "into", "vs", "per", "its",
    "was", "were", "your", "you", "we", "our",
    # vi (folded) – function words whose folded form does not collide with a content syllable
    # (not "thi"→thi công, "de"→phụ đề, "nen"→nhạc nền, "cua"→cửa, "da"→đá, "ve"→bản vẽ, "dang"→đăng, "cung"→cung)
    "va", "la", "cac", "nhung", "mot", "nhu", "ma", "voi", "cho", "khi", "duoc", "nay", "se", "bi", "hay", "rat",
}


def fold(s):
    """Lower-case + strip Vietnamese (and any Latin) diacritics: 'Đổ bê tông' → 'do be tong'."""
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.replace("đ", "d").replace("Đ", "D")
    return unicodedata.normalize("NFC", s).lower()


def words(s):
    """Folded alphanumeric words, stopwords removed (single letters dropped, digits kept)."""
    return [w for w in re.findall(r"[a-z0-9]+", fold(s)) if (len(w) >= 2 or w.isdigit()) and w not in _STOP]


def tokens(s):
    """Unigrams + adjacent bigrams ('be_tong'), computed per text chunk (split on ; | , . newline)."""
    out = []
    for chunk in re.split(r"[;|,.\n:/()\[\]]+", fold(s)):
        ws = words(chunk)
        out.extend(ws)
        out.extend(f"{a}_{b}" for a, b in zip(ws, ws[1:]))
    return out


def split_list(s):
    """'a; b | c' → ['a','b','c'] (also accepts commas when no ; or | present)."""
    s = str(s or "").strip()
    if not s:
        return []
    parts = re.split(r"[;|]", s) if re.search(r"[;|]", s) else s.split(",")
    return [p.strip() for p in parts if p.strip()]


def parse_range(s, default=None):
    """'30-60' / '30–60 s' / '45' / '≤60' → (lo, hi) floats; None if no number."""
    nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", str(s or ""))]
    if not nums:
        return default
    return (nums[0], nums[1]) if len(nums) > 1 else (nums[0], nums[0])


def parse_ranges(s):
    """All ranges in a free-text field: '9-15 for ads; 20-60 organic' → [(9,15),(20,60)]."""
    out = []
    for part in re.split(r"[;|]", str(s or "")):
        r = parse_range(part)
        if r:
            out.append(r)
    return out


def ratio(s, default=""):
    """First aspect ratio in a free-text field: '9:16 (recommended); 1:1 …' → '9:16'."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*[:x×]\s*(\d+(?:\.\d+)?)", str(s or ""))
    return f"{m.group(1)}:{m.group(2)}" if m else default


def slugify(s, maxlen=40):
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")[:maxlen].strip("-") or "x"


# ---------------------------------------------------------------- BM25
class BM25:
    """Okapi BM25 over pre-tokenised documents. score() takes {token: weight} so callers can mix query parts."""

    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = []
        df = defaultdict(int)
        for d in docs:
            c = defaultdict(int)
            for t in d:
                c[t] += 1
            self.tf.append(c)
            for t in c:
                df[t] += 1
        self.N = len(docs)
        self.len = [len(d) for d in docs]
        self.avgdl = (sum(self.len) / self.N) if self.N else 1.0
        self.avgdl = self.avgdl or 1.0
        self.idf = {t: math.log((self.N - n + 0.5) / (n + 0.5) + 1) for t, n in df.items()}

    def score_one(self, i, q):
        tf, dl, s = self.tf[i], self.len[i], 0.0
        for t, w in q.items():
            f = tf.get(t)
            if not f:
                continue
            s += w * self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
        return s

    def scores(self, q):
        return [self.score_one(i, q) for i in range(self.N)]

    def matched(self, i, q):
        return [t for t in q if t in self.tf[i]]


def query_weights(text, weight=1.0, into=None):
    q = into if into is not None else {}
    for t in tokens(text):
        q[t] = max(q.get(t, 0.0), weight)
    return q


# ---------------------------------------------------------------- RULES.md
def _split_md_row(line):
    """Split a markdown table row on '|' that are not inside `code`."""
    cells, cur, code = [], "", False
    for ch in line.strip().strip("|"):
        if ch == "`":
            code = not code
        if ch == "|" and cur.endswith("\\"):      # escaped pipe \| is literal text
            cur = cur[:-1] + "|"
            continue
        if ch == "|" and not code:
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
    cells.append(cur.strip())
    return cells


def parse_rules(path):
    """RULES.md → rows: user-feedback table rows (kind=user, id rule-<n>) and bullet rules (kind=base)."""
    rows = []
    if not path or not os.path.exists(path):
        return rows
    section = ""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for line in lines:
        s = line.strip()
        if s.startswith("#"):
            section = s.lstrip("#").strip()
            continue
        if s.startswith("|"):
            cells = _split_md_row(s)
            if cells and re.fullmatch(r"[A-Z]{2,4}-\d{2}", cells[0]):   # quy chuẩn mới: Mã | Quy định | Lý do | Kiểm tra | Mức
                if len(cells) == 4:                                    # public edition: Mã | Quy định | Kiểm tra | Mức
                    cells = [cells[0], cells[1], ""] + cells[2:]
                while len(cells) < 5:
                    cells.append("")
                code, rule, why, check, level = cells[:5]
                rows.append({"id": code, "name": _short(rule), "name_vi": _short(rule), "kind": "rule",
                             "num": code, "date": "", "feedback": why, "rule": rule, "check": check, "level": level,
                             "section": section, "keywords": "", "keywords_vi": "", "sources": "RULES.md",
                             "confidence": "high"})
                continue
            if not cells or not re.fullmatch(r"\d+", cells[0]):
                continue
            while len(cells) < 5:
                cells.append("")
            num, date, feedback, rule, check = cells[0], cells[1], cells[2], " | ".join(cells[3:-1]), cells[-1]
            rows.append({"id": f"rule-{num}", "name": _short(rule), "name_vi": _short(rule), "kind": "user",
                         "num": num, "date": date, "feedback": feedback, "rule": rule, "check": check,
                         "section": section, "keywords": "", "keywords_vi": "", "sources": "RULES.md",
                         "confidence": "high"})
            continue
        m = re.match(r"^[-*]\s+\*\*(.+?)\*\*\s*(\([^)]*\))?\s*:?\s*(.*)$", s)
        if m:
            title, src, rest = m.group(1).strip(), (m.group(2) or "").strip("() "), m.group(3).strip()
            rows.append({"id": f"base-{slugify(title, 30)}", "name": title, "name_vi": title, "kind": "base",
                         "num": "", "date": "", "feedback": src, "rule": f"{title}: {rest}", "check": "",
                         "section": section, "keywords": "", "keywords_vi": "", "sources": "RULES.md",
                         "confidence": "high"})
    seen = set()
    for r in rows:   # unique ids
        base, k = r["id"], 2
        while r["id"] in seen:
            r["id"] = f"{base}-{k}"
            k += 1
        seen.add(r["id"])
    return rows


def _short(s, n=70):
    s = re.sub(r"\s+", " ", re.sub(r"[`*]", "", str(s))).strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


# ---------------------------------------------------------------- knowledge base
class KB:
    """Loads domain tables lazily; each table gets its own BM25 index."""

    def __init__(self, data_dir=None, rules_path=None):
        self.data_dir = data_dir or os.environ.get("CUTKIT_DATA") or os.path.join(ROOT, "data")
        self.rules_path = rules_path or os.environ.get("CUTKIT_RULES") or os.path.join(ROOT, "RULES.md")
        self._rows, self._index = {}, {}

    # -- loading
    def path(self, domain):
        f = DOMAINS[domain]["file"]
        return os.path.join(self.data_dir, f) if f else self.rules_path

    def rows(self, domain):
        domain = canon_domain(domain)
        if domain not in self._rows:
            if domain == "rules":
                rows = parse_rules(self.rules_path)
            else:
                rows = load_csv(self.path(domain))
            self._rows[domain] = rows
        return self._rows[domain]

    def available(self):
        return [d for d in DOMAINS if self.rows(d)]

    def index(self, domain):
        domain = canon_domain(domain)
        if domain not in self._index:
            self._index[domain] = BM25([doc_tokens(r) for r in self.rows(domain)])
        return self._index[domain]

    # -- lookups
    def get(self, domain, ref):
        """Resolve an id / name / name_vi / type reference to a row (folded exact match), else None."""
        key = fold(ref).strip()
        if not key:
            return None
        rows = self.rows(domain)
        for col in ("id", "name", "name_vi", "type", "key"):
            for r in rows:
                if fold(r.get(col, "")).strip() == key:
                    return r
        sk = slugify(ref)
        for r in rows:
            if slugify(r.get("id", "")) == sk:
                return r
        return None

    def rank(self, domain, q, n=5, where=None):
        """[(score, row, matched_tokens)] best first; q is text or {token: weight}."""
        rows = self.rows(domain)
        if not rows:
            return []
        qw = query_weights(q) if isinstance(q, str) else q
        if not qw:
            return []
        idx = self.index(domain)
        out = []
        for i, sc in enumerate(idx.scores(qw)):
            if sc <= 0 or (where and not where(rows[i])):
                continue
            out.append((sc, rows[i], idx.matched(i, qw)))
        out.sort(key=lambda x: -x[0])
        return out[:n] if n else out

    def search(self, query, domain=None, n=5):
        """Public search: returns a dict (domain, auto_detected, runner_up, results…)."""
        auto = domain is None
        runner = None
        method = "explicit"
        if auto:
            domain, runner, method = self.detect_domain(query)
        domain = canon_domain(domain)
        rows = self.rows(domain)
        if auto and not rows:     # detected domain has no data yet → best covered domain that has data
            alt, _, _ = self.detect_domain(query, only_with_data=True)
            if alt != domain and self.rows(alt):
                method += f"; '{domain}' is empty → {alt}"
                runner, domain = domain, alt
                rows = self.rows(domain)
        res = {"query": query, "domain": domain, "auto_detected": auto, "runner_up": runner, "method": method,
               "file": os.path.relpath(self.path(domain), ROOT) if self.path(domain) else None,
               "rows_in_domain": len(rows), "results": []}
        if not rows:
            res["error"] = f"no data for domain '{domain}' (missing or empty {DOMAINS[domain]['file'] or 'RULES.md'})"
            return res
        exact = self.get(domain, query)
        hits = self.rank(domain, query, n=0)
        if exact is not None:
            hits = [(max([h[0] for h in hits] + [1.0]) + 1.0, exact, ["(exact id/name)"])] + \
                   [h for h in hits if h[1] is not exact]
        for sc, r, m in hits[:n]:
            res["results"].append({"score": round(sc, 3), "matched": [t for t in m if "_" not in t] or m,
                                   "row": r})
        res["count"] = len(res["results"])
        if not res["results"]:
            vocab = sorted({t for d in self.index(domain).tf for t in d if "_" not in t})
            sugg = []
            for w in words(query):
                sugg += difflib.get_close_matches(w, vocab, n=3, cutoff=0.75)
            res["suggestions"] = sorted(set(sugg))[:8]
        return res

    def detect_domain(self, query, only_with_data=False):
        """(domain, runner_up, method). Keyword phrases first; fallback: best BM25 coverage."""
        fq = " " + " ".join(re.findall(r"[a-z0-9]+", fold(query))) + " "
        scores = {}
        for d, phrases in DOMAIN_HINTS.items():
            if only_with_data and not self.rows(d):
                continue
            # context domains (what the video is / where it runs) weigh less than element domains, so
            # "hook for a tiktok testimonial" routes to hooks, not platforms/video-types.
            w = 1.0 if d in _CONTEXT_DOMAINS else 2.0
            scores[d] = sum(len(p.split()) * w for p in phrases if f" {p} " in fq)
            if d == "rules" and scores[d]:      # "rules about captions" is a rules question
                scores[d] += 5.0
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], _TIEBREAK.index(kv[0])))
        if ranked and ranked[0][1] > 0:
            runner = ranked[1][0] if len(ranked) > 1 and ranked[1][1] > 0 else None
            return ranked[0][0], runner, "keywords"
        # fallback: which table covers most of the query?
        qw = query_weights(query)
        uni = [t for t in qw if "_" not in t]
        best = []
        for d in DOMAINS:
            if not self.rows(d):
                continue
            hits = self.rank(d, qw, n=1)
            if hits:
                cov = len([t for t in hits[0][2] if "_" not in t]) / max(1, len(uni))
                best.append((cov, hits[0][0], d))
        if not best:
            return "video-types", None, "default"
        best.sort(key=lambda x: (-x[0], -x[1], _TIEBREAK.index(x[2])))
        return best[0][2], (best[1][2] if len(best) > 1 else None), "coverage"


# ---------------------------------------------------------------- open core: craft knowledge resolver
# Craft knowledge added by the edit-system plan (edit systems, sentence roles, edit guidelines, reference-derived style data,
# preference rules, critic rubric) lives in a private `pro/` folder; the public engine ships small generic defaults in
# `data/defaults/`. Every engine command must work with `pro/` absent. Resolution order for one file:
#   $CUTKIT_PRO/<rel>  (if CUTKIT_PRO is set; an empty value or "none" hides pro)  →  <kit>/pro/<rel>  →  data/defaults/<name>
DEFAULTS_DIR = os.path.join(ROOT, "data", "defaults")


def pro_dir():
    """The private knowledge folder in use, or None (engine runs on public defaults)."""
    env = os.environ.get("CUTKIT_PRO")
    if env is not None:
        env = env.strip()
        if not env or env.lower() == "none":
            return None
        return env if os.path.isdir(env) else None
    d = os.path.join(ROOT, "pro")
    return d if os.path.isdir(d) else None


def knowledge_path(rel):
    """→ (path, tier) for a knowledge file, e.g. knowledge_path("data/edit-systems.csv") → (…, "pro"|"defaults"|None).
    `rel` is relative to the pro folder; the public default is data/defaults/<basename>."""
    pd = pro_dir()
    if pd:
        p = os.path.join(pd, rel)
        if os.path.exists(p):
            return p, "pro"
    p = os.path.join(DEFAULTS_DIR, os.path.basename(rel))
    if os.path.exists(p):
        return p, "defaults"
    return None, None


def load_knowledge(rel, expect=None):
    """Rows of a knowledge CSV through the resolver → (rows, tier, path). `expect` = columns that must exist (asserted at load,
    a renamed column silently empties every lookup)."""
    p, tier = knowledge_path(rel)
    if not p:
        return [], None, None
    rows = load_csv(p)
    if expect:
        with open(p, encoding="utf-8-sig", newline="") as f:
            head = [h.strip() for h in next(csv.reader(f), [])]
        miss = [c for c in expect if c not in head]
        if miss:
            raise ValueError(f"{os.path.relpath(p, ROOT) if p.startswith(ROOT) else p}: missing columns {', '.join(miss)}")
    return rows, tier, p


def canon_domain(d):
    d = (d or "").strip().lower()
    d = DOMAIN_ALIASES.get(d, d)
    if d not in DOMAINS:
        raise ValueError(f"unknown domain '{d}' (choose: {', '.join(DOMAINS)})")
    return d


def doc_tokens(row):
    out = []
    for k, v in row.items():
        if k is None or not v or k in NO_INDEX or k.startswith("_"):
            continue
        t = tokens(v)
        out.extend(t * FIELD_WEIGHT.get(k, 1))
    return out


def load_csv(path):
    if not path or not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = []
        for r in csv.DictReader(f):
            r = {(k or "").strip(): (v if isinstance(v, str) else ";".join(v or [])).strip() for k, v in r.items()
                 if k is not None}
            if any(r.values()):
                rows.append(r)
    return rows


# ---------------------------------------------------------------- cây ngành TikTok (data/industries-tiktok.json)
def taxonomy():
    p = os.path.join(ROOT, "data", "industries-tiktok.json")
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"industries": [], "catalog_ids": {}}


def industry_names(tax):
    out = {}
    for t in tax.get("industries") or []:
        out[t["slug"]] = t["name"]
        for c in t.get("children") or []:
            out[t["slug"] + "/" + c["slug"]] = c["name"]
    return out


def norm_industry(s, tax):
    """tiktok slug | 'top/sub' | TikTok name | catalog/industries.json id → (top, sub)."""
    s = (s or "").strip()
    if not s:
        return None, None
    names = industry_names(tax)
    if s in tax.get("catalog_ids", {}):
        s = tax["catalog_ids"][s][0]
    key = slugify(s, 80)
    for slug, name in names.items():
        if s == slug or fold(s) == fold(name) or key == slugify(name, 80):
            s = slug
            break
    top, _, sub = s.partition("/")
    if top not in {t["slug"] for t in tax.get("industries") or []}:
        return None, None
    return top, (sub or None)
