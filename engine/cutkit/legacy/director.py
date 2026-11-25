"""director – effect director for brainstorm.py (VIS-10): chọn hiệu ứng của CHÍNH Cutkit cho bản nháp phim Remotion
(doc-concrete-short / brand-film-wide) – từ vựng chuyển cảnh, chuyển động máy, lớp chữ và nhấn mạnh của Cutkit.

For every beat it picks a transition into the beat (and between its shots), a camera move per shot, a text/overlay effect
and an emphasis device from the template's own vocabulary:
  • Cutkit's own transitions (cut … punch) and camera moves (in/out/still/punch),
  • Cutkit's own overlays and their looks (hook slam/build, title lockup, lower rule/kicker, stat count/wheel, word …),
  • any catalog component that carries a `director` block for the template.

How it picks (deterministic, seeded by the video slug so different videos explore different parts of the library):
  score = role match (beat role → director roles) + energy fit (style energy; signature beats punchy) + style/fit
          + novelty (unused in the film / last 30 s) + small seeded jitter − share penalty
  constraints (VIS-10): no single transition or move on > 60 % of the shots, never the same transition / move / overlay
  effect 3 times in a row, ≥ 1 non-cut transition per 30 s, ≤ 2 light transitions per film,
  hf-chroma only in nang-luong, energy-3 transitions only at signature beats when the style asks for restraint.
  Signature beats: hook (first beat), turn (problem / re-hook beat, else the middle beat), payoff (result beat, else the
  last beat before the CTA) – each gets the strongest fitting transition, a punchier move and an emphasis device.
  Default energy: construction / real-estate / industrial = medium (2), punchy (3) at signature beats; luxury styles and
  sang-trong mode = 1 with signature 2 (restraint). AUD-02: at most 2 sound accents per film, only on visible actions.

API:  direct(res, plan, lang) → list of per-beat effect rows; mutates plan (shots, overlays, plan["_draft"]["effects"]).
      render_md(rows, lang, summary) → Markdown section for storyboard.md.
"""
import hashlib
import json
import math
import os
import re

from cutkit.core import dvcommon as C

ROOT = C.ROOT

# ---------------------------------------------------------------- Cutkit's own vocabulary
# key → (kind, energy 1-3, roles, extra)  extra: light (light budget), modes (allowed HyperFrames modes), within (ok inside a beat)
OWN_TRANS = {
    "cut": (1, ["any"], {"within": True}),
    "wipe": (2, ["list", "turn"], {}),
    "dip": (1, ["cta", "payoff"], {}),
    "whip": (3, ["hook", "turn", "list"], {"sfx": True}),
    "leak": (2, ["payoff", "hook"], {"light": True}),
    "flash": (3, ["hook", "turn"], {"light": True}),
    "blur": (1, ["list", "any"], {"within": True}),
    "block": (2, ["list", "turn"], {}),
    "punch": (3, ["hook", "emphasis", "turn"], {}),
    "hf-whip-pan": (3, ["turn", "hook", "list"], {"sfx": True}),
    "hf-dir-wipe": (2, ["list", "turn"], {}),
    "hf-zoom": (3, ["hook", "turn", "payoff"], {}),
    "hf-light-leak": (2, ["payoff", "hook"], {"light": True}),
    "hf-chroma": (3, ["turn", "hook"], {"modes": ["nang-luong"]}),
    "ck-luma-key": (2, ["payoff", "location"], {}),
    "ck-mist-reveal": (1, ["payoff", "location", "cta"], {}),
    "ck-rack-focus": (1, ["list", "cred", "any"], {"within": True}),
    "ck-anamorphic-flare": (3, ["hook", "payoff"], {"light": True}),
    "ck-glass-sweep": (2, ["list", "location"], {}),
    "ck-foreground-pass": (2, ["turn", "list"], {}),
    "ck-vignette-iris": (2, ["turn", "cta"], {}),
    "ck-match-cut": (1, ["list", "any"], {"within": True}),
    "ck-parallax-slide": (2, ["list", "turn"], {}),
}
# camera: key → (energy, roles, plan fields)
OWN_MOVES = {
    "in": (1, ["any"], {"move": "in"}),
    "out": (1, ["payoff", "location", "cta"], {"move": "out"}),
    "still": (1, ["cred", "any"], {"move": "still"}),
    "punch": (3, ["hook", "emphasis", "turn"], {"move": "punch"}),
    "push-left": (2, ["list", "location"], {"move": "hf-push", "push": {"zoom": 0.08, "x": -46, "pan": 3, "tilt": 1}}),
    "push-right": (2, ["list", "location"], {"move": "hf-push", "push": {"zoom": 0.08, "x": 46, "pan": -3, "tilt": 1}}),
    "tilt-up": (2, ["payoff", "hook", "location"], {"move": "hf-push", "push": {"zoom": 0.06, "y": -60, "tilt": 4}}),
    "push-in-hold": (2, ["turn", "emphasis", "stat"], {"move": "hf-push", "push": {"zoom": 0.12, "y": -20}}),
    "drift": (1, ["cred", "list", "any"], {"move": "hf-push", "push": {"zoom": 0.04, "x": 24, "pan": -1.5, "tilt": 0}}),
    "handheld": (2, ["cred", "turn", "list"], {"move": "still", "shake": True}),
}
# own overlays: key → (energy, roles, overlay type, props)
OWN_OVERLAYS = {
    "hook-slam": (3, ["hook"], "hook", {"look": "slam"}),
    "hook-build": (2, ["hook"], "hook", {"look": "build"}),
    "title-lockup": (2, ["list", "turn"], "title", {"look": "lockup"}),
    "title": (2, ["list"], "title", {}),
    "lower-rule": (1, ["cred", "location"], "lower", {"look": "rule"}),
    "lower-kicker": (1, ["cred", "location"], "lower", {"look": "kicker"}),
    "stat-count": (2, ["stat", "payoff"], "stat", {"look": "count"}),
    "stat-wheel": (3, ["stat", "payoff"], "stat", {"look": "wheel"}),
    "word": (2, ["payoff", "turn", "emphasis"], "word", {}),
    "checklist": (2, ["list"], "checklist", {}),
    "tags": (2, ["list"], "tags", {}),
    # designed title blocks (ck-type: eyebrow → large text → sub line; looks cinema / block / news) and the route map
    "type-cinema": (2, ["hook", "payoff", "turn", "list"], "ck-type", {"look": "cinema"}),
    "type-block": (3, ["hook", "turn", "list", "emphasis"], "ck-type", {"look": "block"}),
    "type-news": (2, ["hook", "list", "location"], "ck-type", {"look": "news"}),
    "route-line": (2, ["location"], "route-line", {}),
    "endcard-cta": (2, ["cta"], "endcard", {"look": "cta"}),
    "endcard-brand": (1, ["cta"], "endcard", {"look": "brand"}),
}
# emphasis devices that modify the shot instead of adding text
OWN_EMPHASIS = {"punch-in": (3, ["emphasis", "hook", "turn", "payoff"]), "handheld": (2, ["emphasis", "turn"]),
                "freeze": (2, ["emphasis", "payoff", "stat"])}

BEAT_ROLES = {"hook": ["hook"], "cred": ["cred", "location"], "point": ["list", "stat", "location", "emphasis"],
              "problem": ["turn", "emphasis"], "result": ["payoff", "stat"], "cta": ["cta"]}
LIGHT = {k for k, v in OWN_TRANS.items() if v[2].get("light")}
TEMPLATE_OF_ENGINE = {"remotion": "doc-concrete-short"}
L = {
    "vi": {"title": "Kế hoạch hiệu ứng (VIS-10)", "beat": "Nhịp", "role": "Vai", "energy": "Năng lượng", "trans": "Chuyển cảnh vào",
           "within": "Chuyển cảnh trong nhịp", "moves": "Máy quay (từng cảnh)", "text": "Chữ / overlay", "emph": "Nhấn", "why": "Vì sao",
           "sig": "điểm nhấn", "pool": "Thư viện xét chọn", "budget": "Ngân sách đa dạng", "none": "—",
           "note": "Bộ chọn hiệu ứng xét toàn bộ hiệu ứng của Cutkit mà mẫu dựng chạy được, theo vai nhịp, "
                   "kiểu kịch bản, năng lượng của phong cách và thương hiệu. Chữ ‹…› là chỗ trống phải điền sau khi duyệt."},
    "en": {"title": "Effect plan (VIS-10)", "beat": "Beat", "role": "Role", "energy": "Energy", "trans": "Transition in",
           "within": "Within-beat transitions", "moves": "Camera (per shot)", "text": "Text / overlay", "emph": "Emphasis", "why": "Why",
           "sig": "signature", "pool": "Library considered", "budget": "Variety budget", "none": "—",
           "note": "The effect director weighs every Cutkit effect the template can run by beat role, "
                   "script style, the style's energy and the brand. ‹…› are blanks to fill after approval."},
}


def _h(*parts):
    return int(hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


# ---------------------------------------------------------------- library
def library(template, mode, components=None):
    """Every runnable effect of this template → {transitions, camera, overlays, emphasis}: dicts with key, source, energy,
    roles, fit, styles, apply (how it lands in the plan)."""
    comps = components if components is not None else C.load_json(os.path.join(ROOT, "catalog", "components.json"), {}).get("components", [])
    lib = {"transition": [], "camera": [], "overlay": [], "emphasis": []}
    for k in ("cut", "wipe", "dip", "whip", "leak", "flash", "blur", "punch"):
        e, roles, x = OWN_TRANS[k]
        lib["transition"].append({"key": k, "source": "cutkit", "energy": e, "roles": roles, "fit": "high", **x,
                                  "apply": {"transitionIn": k}})
    for k in ("in", "out", "still", "punch"):
        e, roles, fields = OWN_MOVES[k]
        lib["camera"].append({"key": k, "source": "cutkit", "energy": e, "roles": roles, "fit": "high", "apply": fields})
    for k in ("hook-slam", "title", "lower-rule", "stat-count", "word", "checklist", "tags", "endcard-cta"):
        e, roles, typ, props = OWN_OVERLAYS[k]
        lib["overlay"].append({"key": k, "source": "cutkit", "energy": e, "roles": roles, "fit": "high",
                               "apply": {"type": typ, "props": {x: y for x, y in props.items() if x != "look"}}})
    for c in comps:
        d = c.get("director")
        if not d:
            continue
        run = c.get("runnable")
        ok = run.get(template) if isinstance(run, dict) else (bool(run) and (c.get("template") in (None, template)))
        if not ok:
            continue
        prm = c.get("params")
        if isinstance(prm, dict) and any(s.get("type") == "image" for s in prm.get("slots") or []):
            continue                    # cần ảnh mà bộ chọn không đưa ảnh vào → khung ảnh trống xám trên phim
        kind = d.get("kind", "overlay")
        roles = list(d.get("roles") or ["emphasis"])
        item = {"key": c["key"], "source": c.get("origin", {}).get("repo", "catalog") if isinstance(c.get("origin"), dict) else "catalog",
                "energy": int(d.get("energy") or 2), "roles": roles,
                "fit": d.get("fit") or c.get("fit") or ("medium" if d.get("tier") == "tier1" else "high"),
                "vtypes": list(c.get("video_types") or []),
                "styles": list(c.get("styles") or []) + list(d.get("styleFit") or []), "tier": d.get("tier"),
                "family": d.get("family"), "comp": c}
        if kind == "transition":
            item["apply"] = usage_shot(c, "transitionIn")
            lib["transition"].append(item)
        elif kind == "camera":
            item["apply"] = usage_shot(c, "move")
            lib["camera"].append(item)
        else:
            item["apply"] = usage_overlay(c)
            lib["overlay"].append(item)
            if "emphasis" in roles:
                lib["emphasis"].append(dict(item, apply=dict(item["apply"], asEmphasis=True)))
    return lib


def _ph(v, lang):
    """$<key> demo text keys → ‹…› placeholders (the agent writes the real words after approval)."""
    if isinstance(v, str) and v.startswith("$"):
        name = v[1:].split(".", 1)[-1].split(".")[0]
        return f"‹{name.upper() if lang == 'vi' else name.upper()}›"
    if isinstance(v, dict):
        return {k: _ph(x, lang) for k, x in v.items()}
    if isinstance(v, list):
        return [_ph(x, lang) for x in v]
    return v


def usage_shot(c, field):
    plan = ((c.get("usage") or {}).get("plan") or {})
    for s in plan.get("shots", []):
        if s.get(field) == c["key"]:
            return {k: v for k, v in s.items() if k not in ("id", "start", "dur", "src")}
    return {field: c["key"]}


def usage_overlay(c):
    u = c.get("usage") or {}
    if u.get("overlay"):
        return dict(u["overlay"])
    plan = u.get("plan") or {}
    if plan.get("overlays"):
        o = dict(plan["overlays"][0])
        return {"type": o["type"], "props": o.get("props", {}), "dur": o.get("dur")}
    frag = (c.get("fragment") or {}).get("overlays") or []
    if frag:
        return {"type": frag[0]["type"], "props": frag[0].get("props", {})}
    return {"type": c["key"], "props": {}}


# ---------------------------------------------------------------- energy
def energy_profile(res):
    style = (res.get("style") or {}).get("row") or {}
    vt = (res.get("video_type") or {}).get("row") or {}
    mode = (res.get("template") or {}).get("mode") or ""
    blob = " ".join([style.get("id", ""), style.get("category", ""), vt.get("id", ""), vt.get("category", "")]).lower()
    restraint = style.get("category") == "luxury" or mode == "sang-trong" or "luxury" in blob
    if re.search(r"construct|real-estate|real estate|industrial|engineering|xay dung|bat dong san|technical", blob):
        base, sig = 2, 3                      # VIS-10 default: medium, punchy at hook / turn / payoff
    elif mode == "nang-luong" or re.search(r"social|kinetic|promo|energetic|event", blob):
        base, sig = 3, 3
    else:
        base, sig = 2, 3
    tempo = "normal"
    if restraint:
        # VIS-11: gentle / luxury = slower and finer, NOT fewer effects. Density, emphasis and the designed opening stay;
        # only the punchy (energy 3) devices are held back and everything runs ~25 % longer.
        base, sig, tempo = 2, 2, "slow"
    sstyle = str((res.get("script") or {}).get("style") or "").lower()
    formal = bool(re.search(r"event|ceremony|corporate|company|profile|inaugur|greeting|real-estate|construct|industrial|"
                            r"documentary|recap|handover|leadership|brand-film|report", blob)) or sstyle in ("corporate-statement", "news-first")
    social = not formal and (mode == "nang-luong" or bool(re.search(r"social|promo|ugc|tiktok|retail|sale|offer|review|talking", blob))
                             or sstyle in ("talk-to-one-friend", "pov-first-person", "customer-voice", "mini-skit", "offer"))
    # opening kind (VIS-11): social ads open on the footage with a hook line; everything else (event, corporate, real
    # estate, construction, documentary…) opens with a designed cold open + title card
    return {"base": base, "sig": sig, "restraint": restraint, "mode": mode, "tempo": tempo, "blob": blob,
            "opening": "hook" if social else "title",
            "tags": set(re.findall(r"[a-z-]+", blob)) | ({mode} if mode else set())}


def signature_beats(beats):
    if not beats:
        return {}
    sig = {beats[0]["id"]: "hook"}
    body = [b for b in beats if b["role"] not in ("hook", "cta")]
    turn = next((b for b in body if b["role"] == "problem" or K_fold(b["id"]) in REHOOK), None)
    if not turn and len(body) >= 3:
        turn = body[len(body) // 2]
    if turn:
        sig.setdefault(turn["id"], "turn")
    pay = next((b for b in reversed(body) if b["role"] == "result"), None) or (body[-1] if body else None)
    if pay:
        sig.setdefault(pay["id"], "payoff")
    return sig


REHOOK = {"rehook", "re-hook", "turn", "twist", "but", "reveal", "catch", "switch", "but-then"}


def K_fold(s):
    return re.sub(r"[^a-z-]", "", str(s).lower())


# ---------------------------------------------------------------- scoring
class Picker:
    def __init__(self, seed, n_total):
        self.seed, self.n = seed, max(1, n_total)
        self.used, self.seq = {}, []

    def score(self, it, roles, target, prof, i, t, recent_keys, extra=0.0):
        r = 0.0
        ir = set(it["roles"])
        if ir & set(roles):
            r += 3.0
        elif "any" in ir:
            r += 1.2
        r += 2.0 * (1 - abs(it["energy"] - target) / 2.0)
        fit = {"high": 1.5, "medium": 0.2, "low": -2.5}.get(it.get("fit"), 0)
        r += fit
        st = set(it.get("styles") or [])
        if st & prof["tags"]:
            r += 0.8
        if any(v and v in prof.get("blob", "") for v in it.get("vtypes") or []):
            r += 0.8
        if it["key"] not in self.used:
            r += 1.0
        elif it["key"] not in recent_keys:
            r += 0.3
        r -= 2.5 * self.used.get(it["key"], 0) / self.n
        r += 0.9 * _h(self.seed, it["key"], i)
        return r + extra

    def take(self, key, t):
        self.used[key] = self.used.get(key, 0) + 1
        self.seq.append((key, t))

    def allowed(self, key, cap=0.6):
        if len(self.seq) >= 2 and self.seq[-1][0] == key and self.seq[-2][0] == key:
            return False
        return self.used.get(key, 0) + 1 <= max(1, int(cap * self.n))

    def recent(self, t, win=30.0):
        return {k for k, tt in self.seq if t - tt < win}


# ---------------------------------------------------------------- density (VIS-11)
SLOT_MAX = 7.0          # one text / graphic effect per ≤ 7 s of narration → never more than ~10 s without one
GRAPHIC_SKIP = ("freeze", "hf-captions", "captions", "grain", "hf-grain", "frame", "watermark", "ck-tag")   # ck-tag: nhãn góc cố định


def beat_slots(b):
    """A beat is cut into slots of ≤ SLOT_MAX seconds; every slot gets its own text / graphic effect. (Before: one effect
    per beat – a 44 s beat carried a single effect, so a 99 s film had 5.)"""
    span = float(b["end"]) - float(b["start"])
    n = 1 if b["role"] == "cta" else max(1, math.ceil(span / SLOT_MAX - 1e-6))
    step = span / n
    return [(round(b["start"] + i * step, 2), round(b["start"] + (i + 1) * step, 2)) for i in range(n)]


def graphic_events(plan):
    """Start times of every text / graphic overlay (captions, freeze frames and film grain are not graphics)."""
    return sorted(float(o.get("start", 0)) for o in plan.get("overlays") or []
                  if o.get("type") not in GRAPHIC_SKIP and isinstance(o.get("start"), (int, float)))


def density_summary(plan):
    ev = graphic_events(plan)
    dur = float(plan.get("duration") or (ev[-1] if ev else 0))
    pts = [0.0] + ev
    has_end = any(o.get("type") == "endcard" for o in plan.get("overlays") or [])
    if not has_end:
        pts.append(dur)
    gap, at = 0.0, (0.0, 0.0)
    for a, b in zip(pts, pts[1:]):
        if b - a > gap:
            gap, at = b - a, (a, b)
    return {"events": len(ev), "maxGap": round(gap, 2), "gapAt": [round(at[0], 2), round(at[1], 2)],
            "perMinute": round(len(ev) / dur * 60, 1) if dur else 0}


def opening_devices(plan, window=5.0):
    """VIS-11: the devices a viewer sees/hears in the first seconds → list of names (≥ 3 required)."""
    shots = sorted((s for s in plan.get("shots") or [] if isinstance(s.get("start"), (int, float))), key=lambda s: s["start"])
    ovs = [o for o in plan.get("overlays") or [] if o.get("type") not in GRAPHIC_SKIP and isinstance(o.get("start"), (int, float))]
    dev = []
    if sum(1 for s in shots if s["start"] <= 2.5) >= 3:
        dev.append("rapid-cuts")
    if any(0 < s["start"] <= window and (s.get("transitionIn") or "cut") != "cut" for s in shots):
        dev.append("transition")
    if any(s["start"] < window and ((s.get("move") or "auto") not in ("in", "out", "still", "auto") or s.get("shake")) for s in shots):
        dev.append("camera")
    early = [o for o in ovs if o["start"] <= 3.5]
    if early:
        dev.append("title")
    if len([o for o in ovs if o["start"] <= window]) >= 2:
        dev.append("second-graphic")
    if any(isinstance(x.get("start"), (int, float)) and x["start"] <= 3.0 for x in ((plan.get("audio") or {}).get("sfx") or [])):
        dev.append("sound")
    return dev


def split_long_shots(plan, prof):
    """STO-03 / VIS-11: no shot stays longer than ~4 s (5 s when gentle). A longer shot – typically one photo or clip
    stretched over a whole sentence group – is cut into parts that show a different framing of the same source
    (`crop` for stills and wide clips, a later in-point for footage), so the picture changes with the narration."""
    limit = 5.0 if prof["tempo"] == "slow" else 4.0
    crops = [[50, 50], [22, 45], [78, 52], [50, 30], [36, 60], [64, 40]]
    out, n_split = [], 0
    for s in sorted(plan.get("shots", []), key=lambda x: float(x["start"])):
        dur = float(s["dur"])
        if dur <= limit + 0.4 or s.get("keepAudio") or s.get("_opening"):
            out.append(s)
            continue
        n = math.ceil(dur / (limit - 0.8))
        part = dur / n
        seed = int(_h(plan.get("slug", ""), s["id"]) * len(crops))
        for i in range(n):
            p = dict(s)
            p["id"] = s["id"] if i == 0 else f"{s['id']}{chr(97 + i)}"
            p["start"] = round(float(s["start"]) + i * part, 2)
            p["dur"] = round(part, 2)
            if i:
                p.pop("src", None)
                p["crop"] = crops[(seed + i) % len(crops)]
                if isinstance(s.get("in"), (int, float)):
                    p["in"] = round(float(s["in"]) + i * part, 2)
                p["_split"] = s["id"]
            out.append(p)
        n_split += 1
    plan["shots"] = out
    return n_split


def design_opening(plan, prof, lang):
    """VIS-11 cold open: three flash cuts taken from later shots, then the first shot enters through a light transition
    with a strong move, and the title / hook lands right after the flashes. Returns (lead seconds, first main shot id)."""
    shots = sorted(plan.get("shots", []), key=lambda s: float(s["start"]))
    if len(shots) < 4 or any(s.get("_opening") for s in shots):
        return 0.0, None
    each = min(0.45 if prof["tempo"] == "slow" else 0.3, round((float(shots[0]["dur"]) - 0.6) / 3, 2))
    if each < 0.2:
        return 0.0, None
    lead = round(each * 3, 2)
    first = shots[0]
    picks = [shots[min(len(shots) - 1, max(1, round((len(shots) - 1) * f)))] for f in (0.3, 0.55, 0.85)]
    flashes = []
    for i, src in enumerate(picks):
        fl = {"id": f"open{i + 1}", **({"clip": src["clip"]} if src.get("clip") else {"src": src.get("src")}),
              "start": round(float(first["start"]) + i * each, 2), "dur": each,
              "transitionIn": "cut", "keepAudio": False,
              # VIS-10: không lặp một chuyển động 3 lần liền – tiết chế thì vào / ra xen kẽ, còn lại nảy / vào
              "move": ("out" if i % 2 else "in") if prof["restraint"] else ("in" if i % 2 else "punch"),
              "_opening": True}
        if isinstance(src.get("in"), (int, float)):
            fl["in"] = round(float(src["in"]) + min(0.4, float(src["dur"]) * 0.3), 2)
        flashes.append(fl)
    first["start"] = round(float(first["start"]) + lead, 2)
    first["dur"] = round(float(first["dur"]) - lead, 2)
    first["_openingMain"] = True
    plan["shots"] = flashes + [s for s in plan["shots"]]
    return lead, first["id"]


# ---------------------------------------------------------------- main entry
def direct(res, plan, lang="vi"):
    tpl = plan.get("template") or (res.get("template") or {}).get("template") or "doc-concrete-short"
    mode = plan.get("style") or (res.get("template") or {}).get("mode") or "chac-chan"
    lib = library(tpl, mode)
    prof = energy_profile(res)
    beats = res["beats"]
    sig = signature_beats(beats)
    n_split = split_long_shots(plan, prof)
    open_lead, open_main = design_opening(plan, prof, lang)
    shots = sorted(plan.get("shots", []), key=lambda s: float(s["start"]))
    seed = plan.get("slug", "cutkit")
    n_slots = sum(len(beat_slots(b)) for b in beats)
    tp, cp, op = Picker(seed + ":t", len(shots)), Picker(seed + ":c", len(shots)), Picker(seed + ":o", max(4, n_slots))
    light = 0
    sfx = 0
    tier1_last = -99.0
    src_used = {}
    rows = []
    # the overlays brainstorm already placed (hook / endcard / lower / title / word) – the director sets their look or
    # replaces them; new effects are appended
    base_ovs = plan.get("overlays", [])
    for bi, b in enumerate(beats):
        s_role = sig.get(b["id"])
        roles = list(BEAT_ROLES.get(b["role"], ["list"])) + ([s_role] if s_role and s_role not in ("hook",) else [])
        target = prof["sig"] if s_role else prof["base"]
        bshots = [s for s in shots if b["start"] - 1e-3 <= float(s["start"]) < b["end"] - 1e-3]
        row = {"beat": b["id"], "label": b.get("label", b["id"]), "role": b["role"], "signature": s_role, "energy": target,
               "start": b["start"], "end": b["end"], "shots": [], "why": []}
        # ---- transitions + camera per shot
        for k, s in enumerate(bshots):
            t = float(s["start"])
            first = k == 0
            if s.get("_opening"):                   # cold-open flash cut (design_opening): fixed cut + its own move
                tp.take("cut", t)
                cp.take(s["move"], t)
                row["shots"].append({"id": s["id"], "transitionIn": "cut", "tSource": "cutkit", "move": s["move"], "mSource": "cutkit"})
                continue
            if s.get("_openingMain"):               # first real shot: enters through light, with a move that travels
                tk = "leak" if prof["restraint"] else "flash"
                mk = "tilt-up" if prof["restraint"] else "push-in-hold"
                tr = next((x for x in lib["transition"] if x["key"] == tk), None) or next(x for x in lib["transition"] if x["key"] == "cut")
                mv = (next((x for x in lib["camera"] if x["key"] == mk), None)              # Remotion templates: 4 basic moves
                      or next(x for x in lib["camera"] if x["key"] == ("out" if prof["restraint"] else "punch")))
                tk, mk = tr["key"], mv["key"]
                tp.take(tk, t); cp.take(mk, t); light += 1
                apply_shot(s, tr, mv, lang)
                s["sfxHint"] = "3 impact hits on the flash cuts + a riser into the title (opening accent, AUD-02)"
                row["shots"].append({"id": s["id"], "transitionIn": tk, "tSource": "cutkit", "move": mk, "mSource": "cutkit"})
                row["why"].append("mở đầu thiết kế (VIS-11)" if lang == "vi" else "designed opening (VIS-11)")
                continue
            # transition
            if bi == 0 and k == 0:
                tr = {"key": "cut", "apply": {"transitionIn": "cut"}, "source": "cutkit"}
                why = "cảnh đầu" if lang == "vi" else "first shot"
            elif b.get("has_endcard") and first:
                tr = {"key": "dip", "apply": {"transitionIn": "dip"}, "source": "cutkit"}
                why = "khung kết" if lang == "vi" else "end card"
            else:
                t_target = target if first else max(1, target - 1)
                t_roles = roles if first else ["any", "list"]
                cands = []
                recent = tp.recent(t)
                for it in lib["transition"]:
                    if not tp.allowed(it["key"]):
                        continue
                    if it.get("light") and light >= 2:
                        continue
                    if not first and it["energy"] >= 3:
                        continue
                    if prof["restraint"] and it["energy"] >= 3 and not s_role:
                        continue
                    if it["key"] in ("block",) and mode == "sang-trong":
                        continue
                    prev = next((x for x in reversed(shots) if float(x["start"]) < t), None)
                    if prev and float(prev["dur"]) < 0.9 and it["key"] not in ("cut", "punch", "whip", "flash"):
                        continue          # window would be clamped below the effect's readable length
                    extra = 0.0
                    if not first and it.get("within"):
                        extra += 1.0
                    if it["key"] == "cut":
                        extra += 0.6 if not first else -0.6     # cuts are fine inside a beat, weaker at a beat change
                    if not any(x != "cut" for x, tt in tp.seq if t - tt < 30) and it["key"] != "cut" and t > 8:
                        extra += 1.5                              # ≥ 1 non-cut transition per 30 s
                    cands.append((tp.score(it, t_roles, t_target, prof, k + 100 * bi, t, recent, extra), it))
                cands.sort(key=lambda x: -x[0])
                tr = cands[0][1] if cands else {"key": "cut", "apply": {"transitionIn": "cut"}, "source": "cutkit"}
                hit = "/".join(r for r in tr.get("roles", []) if r in t_roles) or ("đa dạng" if lang == "vi" else "variety")
                why = f"{tr.get('source')}: {hit}"
            tp.take(tr["key"], t)
            if tr["key"] in LIGHT:
                light += 1
            # camera move
            recent = cp.recent(t)
            c_target = target if (first and s_role) else max(1, target - (0 if first else 1))
            cands = []
            for it in lib["camera"]:
                if not cp.allowed(it["key"]):
                    continue
                if prof["restraint"] and it["energy"] >= 3 and not (s_role and first):
                    continue
                if it["key"] == "punch" and not (s_role and first) and target < 3:
                    continue
                extra = 0.4 if (first and s_role and it["energy"] >= 2) else 0.0
                cands.append((cp.score(it, roles, c_target, prof, k + 100 * bi, t, recent, extra), it))
            cands.sort(key=lambda x: -x[0])
            mv = cands[0][1] if cands else {"key": "in", "apply": {"move": "in"}, "source": "cutkit"}
            cp.take(mv["key"], t)
            apply_shot(s, tr, mv, lang)
            if tr.get("sfx") and s_role and sfx < 2:
                s["sfxHint"] = "soft whoosh peaking 1 frame after the move (AUD-02)"
                sfx += 1
            row["shots"].append({"id": s["id"], "transitionIn": tr["key"], "tSource": tr.get("source"), "move": mv["key"],
                                 "mSource": mv.get("source")})
            if first:
                row["why"].append(f"{'vào' if lang == 'vi' else 'in'}: {why}")
        # ---- text / graphic effects: one per slot of ≤ SLOT_MAX seconds (VIS-11), not one per beat
        own_here = [o for o in base_ovs if abs(float(o.get("start", -9)) - b["start"]) < 0.4 and o["type"] in
                    ("hook", "endcard", "lower", "title", "word")]
        slots = beat_slots(b)
        row["texts"] = []
        for si, (s0, s1) in enumerate(slots):
            sb = dict(b, start=s0, end=s1)
            t = s0
            recent = op.recent(t)
            placed = sum(src_used.values())
            opener = b["role"] == "hook" and si == 0
            slot_roles = roles if si == 0 else [r for r in roles if r != "hook"] + ["emphasis", "list"]
            cands = []
            for it in lib["overlay"]:
                if not op.allowed(it["key"], cap=0.34):
                    continue
                typ = it["apply"].get("type")
                if b["role"] == "cta" and typ != "endcard":
                    continue
                if b["role"] != "cta" and typ == "endcard":
                    continue
                if typ == "hook" and not opener:
                    continue                        # the hook overlay only opens the film
                numeric = typ == "stat" or "stat" in it["roles"] or re.search(r"-stat-|countdown|counter|timer|number|gauge|readout|odometer|percent|pie-|meter", it["key"])
                if numeric and not res.get("has_numbers"):
                    continue                        # DAT-01: no real number in the brief → never a placeholder figure
                if it["key"] == "route-line" and not re.search(r"metro|tuyến|route|line|đường|road|ga |station|map|bản đồ", str(res.get("brief") or "") + " " + prof.get("blob", ""), re.I):
                    continue                        # a route map needs a route in the brief
                if "lower-third" in it["key"] and b["role"] != "cred":
                    continue                        # name straps need a real person (DAT-01) – only where one is introduced
                extra = 0.0
                if it.get("tier") == "tier1":       # takes the whole frame
                    title_open = opener and prof["opening"] == "title"
                    section = si == 0 and b["role"] not in ("hook", "cta") and (b["end"] - b["start"]) >= 6.0
                    if opener and not title_open:
                        continue                    # social hook opens on the footage (SCR-02 visual hook)
                    if title_open and not re.search(r"section|title|hook|intro|open|lockup|reveal|headline", it["key"]):
                        continue                    # the opening card is a title, not a list / quote / chart
                    if not title_open and (t - tier1_last < 20 or not (s_role in ("payoff", "turn") or section or not b.get("matches"))):
                        continue                    # takeovers hide the footage: ≤ 1 per 20 s, at a section start / turn / payoff
                    extra += 0.9 if title_open else -0.3
                if it["source"] == "cutkit" and (b["role"] == "cta" or (opener and prof["opening"] == "hook")):
                    extra += 0.8                    # own hook / end card carry the brand rules (VIS-07 tone, contact)
                if placed >= 2:                     # every library source keeps competing
                    extra += 1.5 * (1.0 / 3 - src_used.get(it["source"], 0) / placed)
                cands.append((op.score(it, slot_roles, target, prof, bi * 10 + si, t, recent, extra), it))
            cands.sort(key=lambda x: -x[0])
            ov = cands[0][1] if cands else None
            if not ov:
                continue
            op.take(ov["key"], t)
            src_used[ov["source"]] = src_used.get(ov["source"], 0) + 1
            if ov.get("tier") == "tier1":
                tier1_last = t
            row["texts"].append({"key": ov["key"], "source": ov["source"], "type": ov["apply"].get("type"), "at": s0})
            place_overlay(plan, sb, ov, own_here if si == 0 else [], lang, tempo=prof["tempo"],
                          lead=open_lead if opener else 0.0)
        row["text"] = row["texts"][0] if row["texts"] else None
        b0 = dict(b, end=slots[0][1])               # the emphasis device lives in the first slot, after its text
        # ---- emphasis (signature beats always; other beats when the energy budget allows)
        emph = None
        if s_role or (prof["base"] >= 2 and bi % 2 == 1 and b["role"] not in ("cta",)):
            e_target = prof["sig"] if s_role else prof["base"]
            cands = []
            for it in lib["emphasis"]:
                if row["text"] and it["key"] == row["text"]["key"]:
                    continue
                if not op.allowed(it["key"], cap=0.34):
                    continue
                if prof["restraint"] and it["energy"] >= 3:
                    continue
                if it.get("tier") == "tier1":
                    continue
                if it["source"] != "cutkit" and (b["end"] - b["start"]) < 5.0:
                    continue                    # short beat: the text effect owns the screen – emphasis acts on the shot
                if it["key"] == "freeze" and not bshots:
                    continue
                if bshots and ((it["key"] == "punch-in" and bshots[0].get("move") == "punch") or
                               (it["key"] == "handheld" and bshots[0].get("shake"))):
                    continue
                cands.append((op.score(it, ["emphasis"] + roles, e_target, prof, bi + 50, t, recent), it))
            cands.sort(key=lambda x: -x[0])
            text_end = max([float(o["start"]) + float(o["dur"]) for o in plan["overlays"]
                            if o.get("_effect") and b0["start"] - 0.01 <= float(o["start"]) < b0["end"]] or [b0["start"]])
            for _, it in cands:
                if place_emphasis(plan, b0 if len(slots) > 1 and it.get("source") != "cutkit" else b, bshots, it, lang, text_end):
                    emph = it
                    op.take(it["key"], t)
                    break
        row["emphasis"] = {"key": emph["key"], "source": emph["source"]} if emph else None
        rows.append(row)
    by_id = {s["id"]: s for s in shots}
    for r in rows:                      # emphasis may have changed a move → the table shows the final shot values
        for x in r["shots"]:
            sh = by_id.get(x["id"]) or {}
            x["transitionIn"] = sh.get("transitionIn", x["transitionIn"])
            mk = move_key(sh) if sh else x["move"]
            x["move"] = mk.replace("hf-push:", "")
    summary = variety_summary(plan)
    summary["density"] = density_summary(plan)
    summary["opening"] = {"kind": prof["opening"], "lead": open_lead, "devices": opening_devices(plan)}
    summary["sourcesUsed"] = dict(src_used)
    summary["longShotsSplit"] = n_split
    summary["pool"] = {k: len(v) for k, v in lib.items()}
    summary["poolBySource"] = {k: _count_sources(v) for k, v in lib.items()}
    plan.setdefault("_draft", {})["effects"] = {"rows": rows, "summary": summary, "energy": {k: v for k, v in prof.items() if k != "tags"},
                                                "doc": "scripts/director.py (VIS-10) – effect plan per beat; ‹…› = fill after approval"}
    return rows, summary


def _count_sources(items):
    out = {}
    for it in items:
        out[it["source"]] = out.get(it["source"], 0) + 1
    return out


def apply_shot(s, tr, mv, lang):
    ap = dict(tr.get("apply") or {"transitionIn": tr["key"]})
    s["transitionIn"] = ap.pop("transitionIn", tr["key"])
    for k, v in ap.items():
        s[k] = _ph(v, lang)
    if s["transitionIn"].startswith("ck-"):
        s.setdefault("ck", {})
    if s["transitionIn"].startswith("hf-") and "dir" not in s:
        s["dir"] = ["left", "up", "right", "down"][int(_h(s["id"]) * 4) % 4] if s["transitionIn"] != "hf-zoom" else "left"
    ap = dict(mv.get("apply") or {"move": mv["key"]})
    s["move"] = ap.pop("move", mv["key"])
    for k in ("push", "shake", "sx"):
        s.pop(k, None) if k not in ap else None
    for k, v in ap.items():
        s[k] = _ph(v, lang)
    if isinstance(s.get("push"), dict):
        s["push"] = dict(s["push"], at=round(float(s["start"]) + min(0.3, float(s["dur"]) * 0.2), 2), preset=mv["key"])


SLOT_PH = {"vi": "‹{}›", "en": "‹{}›"}


def place_overlay(plan, b, ov, own_here, lang, tempo="normal", lead=0.0):
    ap = ov["apply"]
    typ = ap.get("type")
    props = dict(ap.get("props") or {})
    for o in own_here:
        if o["type"] == typ:                       # same family already placed by brainstorm → set its look only
            o.setdefault("props", {}).update({k: v for k, v in props.items() if k == "look"})
            o["_effect"] = ov["key"]
            if lead and float(o.get("start", 0)) < lead - 0.1:
                o["start"] = round(lead - 0.1, 2)
            return
    start = round(max(b["start"] + (0.15 if b["start"] > 0 else 0.1), lead - 0.1 if lead else 0), 2)
    want = float(ap.get("dur") or 3.6) * (1.25 if tempo == "slow" else 1.0)      # VIS-11: gentle = slower, not fewer
    dur = round(max(1.6, min(want, b["end"] - start - 0.15)), 2)
    if typ in ("hook",):
        props = dict(props, lines=[SLOT_PH[lang].format("CÂU MỞ" if lang == "vi" else "HOOK LINE")])
    elif typ == "title":
        props = dict(props, text=SLOT_PH[lang].format(b.get("label", "").upper() or "TIÊU ĐỀ"))
    elif typ == "lower":
        props = dict(props, name=SLOT_PH[lang].format("TÊN THẬT" if lang == "vi" else "REAL NAME"),
                     role=SLOT_PH[lang].format("CHỨC DANH" if lang == "vi" else "ROLE"))
    elif typ == "stat":
        props = dict(props, value=0, label=SLOT_PH[lang].format("SỐ LIỆU THẬT" if lang == "vi" else "REAL FIGURE"), placeholder=True)
    elif typ == "word":
        props = dict(props, lines=[{"text": SLOT_PH[lang].format("CÂU CHỐT" if lang == "vi" else "KEY LINE"), "at": round(start + 0.3, 2)}])
    elif typ == "ck-type":
        props = dict(props, eyebrow=SLOT_PH[lang].format("NHÃN NHỎ" if lang == "vi" else "EYEBROW"),
                     text=SLOT_PH[lang].format(b.get("label", "").upper() or ("CHỮ CHÍNH" if lang == "vi" else "HEADLINE")),
                     sub=SLOT_PH[lang].format("DÒNG PHỤ" if lang == "vi" else "SUB LINE"))
    elif typ == "route-line":
        props = dict(props, title=SLOT_PH[lang].format("TÊN TUYẾN" if lang == "vi" else "ROUTE"), to=SLOT_PH[lang].format("ĐIỂM CUỐI" if lang == "vi" else "END"),
                     hiLabel=SLOT_PH[lang].format("ĐIỂM NHẤN" if lang == "vi" else "HIGHLIGHT"), **{"from": SLOT_PH[lang].format("ĐIỂM ĐẦU" if lang == "vi" else "START")})
    elif typ in ("checklist", "tags"):
        props = dict(props, items=[{"text": SLOT_PH[lang].format(f"Ý {i + 1}" if lang == "vi" else f"ITEM {i + 1}"),
                                    "at": round(start + 0.4 + 0.5 * i, 2)} for i in range(3)])
    else:
        props = _ph(props, lang)
    # replace the brainstorm default of the same slot (hook/title/word) when the director picked another family
    for o in own_here:
        if o["type"] in ("title", "word") or (o["type"] == "hook" and typ != "hook" and ov["source"] != "cutkit"):
            if o in plan["overlays"]:
                plan["overlays"].remove(o)
    plan["overlays"].append({"type": typ, "start": start, "dur": dur, "props": props, "_effect": ov["key"]})


def place_emphasis(plan, b, bshots, emph, lang, text_end=None):
    k = emph["key"]
    key_shot = bshots[0] if bshots else None
    if k == "punch-in" and key_shot:
        key_shot["move"] = "punch"
        key_shot.pop("push", None)
        return True
    if k == "handheld" and key_shot:
        key_shot["shake"] = True
        if key_shot.get("move") in ("in", "out", "auto"):
            key_shot["move"] = "still"
        return True
    if k == "freeze" and key_shot:
        at = round(float(key_shot["start"]) + min(1.0, float(key_shot["dur"]) * 0.5), 2)
        plan["overlays"].append({"type": "freeze", "start": at, "dur": round(min(1.2, b["end"] - at), 2),
                                 "props": {"shot": key_shot["id"]}, "_effect": "freeze"})
        return True
    if emph.get("source") == "cutkit":
        return False                    # shot device without a shot
    ap = emph["apply"]
    start = round(max(text_end + 0.3 if text_end else 0, min(b["end"] - 1.8, b["start"] + max(0.6, (b["end"] - b["start"]) * 0.45))), 2)
    if start > b["end"] - 1.4:
        return False
    dur = round(max(1.4, min(2.6, b["end"] - start - 0.1)), 2)
    if start <= b["start"]:
        return False
    plan["overlays"].append({"type": ap.get("type", k), "start": start, "dur": dur, "props": _ph(ap.get("props") or {}, lang), "_effect": k})
    return True


# ---------------------------------------------------------------- VIS-10 numbers (shared with validate.py)
def move_key(s):
    """Camera identity for VIS-10: hf-push presets (push.preset) and handheld shake count as their own moves."""
    mv = s.get("move", "auto") or "auto"
    if mv == "hf-push" and isinstance(s.get("push"), dict) and s["push"].get("preset"):
        mv = f"hf-push:{s['push']['preset']}"
    if s.get("shake"):
        mv += "+handheld"
    return mv


def variety_summary(plan):
    shots = sorted(plan.get("shots", []), key=lambda s: float(s.get("start", 0)))
    n = max(1, len(shots))
    tr = [s.get("transitionIn", "cut") or "cut" for s in shots[1:]] if len(shots) > 1 else []
    mv = [move_key(s) for s in shots]

    def share(xs):
        if not xs:
            return {}
        out = {}
        for x in xs:
            out[x] = out.get(x, 0) + 1
        return {k: round(v / len(xs), 3) for k, v in sorted(out.items(), key=lambda kv: -kv[1])}

    def max_run(xs):
        best, cur, prev = 0, 0, None
        for x in xs:
            cur = cur + 1 if x == prev else 1
            prev = x
            best = max(best, cur)
        return best
    return {"shots": n, "transitionShare": share(tr), "moveShare": share(mv), "maxRunTransition": max_run(tr),
            "maxRunMove": max_run(mv), "distinctTransitions": len(set(tr)), "distinctMoves": len(set(mv)),
            "effects": sorted({o.get("_effect") for o in plan.get("overlays", []) if o.get("_effect")})}


# ---------------------------------------------------------------- markdown
def render_md(rows, summary, lang="vi"):
    T = L.get(lang, L["vi"])
    o = [f"## {T['title']}", "", f"> {T['note']}", "",
         f"| {T['beat']} | {T['role']} | {T['energy']} | {T['trans']} | {T['within']} | {T['moves']} | {T['text']} | {T['emph']} |",
         "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        sh = r["shots"]
        tin = f"`{sh[0]['transitionIn']}` ({sh[0]['tSource']})" if sh else T["none"]
        within = ", ".join(f"`{x['transitionIn']}`" for x in sh[1:]) or T["none"]
        moves = ", ".join(f"`{x['move']}`" for x in sh) or T["none"]
        text = ", ".join(f"`{x['key']}` ({x['source']}, {x['at']:g}s)" for x in r.get("texts") or ([r["text"]] if r.get("text") else [])) or T["none"]
        emph = f"`{r['emphasis']['key']}` ({r['emphasis']['source']})" if r.get("emphasis") else T["none"]
        role = r["role"] + (f" · **{T['sig']}: {r['signature']}**" if r.get("signature") else "")
        o.append(f"| {r['label']} ({r['start']:g}–{r['end']:g} s) | {role} | {'●' * r['energy']} | {tin} | {within} | {moves} | {text} | {emph} |")
    ts, ms = summary.get("transitionShare", {}), summary.get("moveShare", {})
    top_t = next(iter(ts.items()), ("—", 0))
    top_m = next(iter(ms.items()), ("—", 0))
    pool = summary.get("pool", {})
    by = summary.get("poolBySource", {})
    o += ["", f"**{T['budget']}:** {summary['shots']} {'cảnh' if lang == 'vi' else 'shots'} · "
              f"{summary['distinctTransitions']} {'kiểu chuyển cảnh' if lang == 'vi' else 'transition types'} "
              f"({'nhiều nhất' if lang == 'vi' else 'top'} `{top_t[0]}` {top_t[1] * 100:.0f}% ≤ 60%) · "
              f"{summary['distinctMoves']} {'kiểu máy quay' if lang == 'vi' else 'camera moves'} "
              f"(`{top_m[0]}` {top_m[1] * 100:.0f}%) · {'lặp liên tiếp tối đa' if lang == 'vi' else 'longest repeat'} "
              f"{summary['maxRunTransition']}/{summary['maxRunMove']}",
          (f"**{'Mật độ (VIS-11)' if lang == 'vi' else 'Density (VIS-11)'}:** {summary['density']['events']} "
           f"{'hiệu ứng chữ/đồ họa' if lang == 'vi' else 'text/graphic effects'} · "
           f"{'khoảng trống dài nhất' if lang == 'vi' else 'longest gap'} {summary['density']['maxGap']:g}s (≤ 10s) · "
           f"{'mở đầu' if lang == 'vi' else 'opening'}: {', '.join(summary['opening']['devices']) or '—'} (≥ 3) · "
           f"{'nguồn' if lang == 'vi' else 'sources'}: {', '.join(f'{k} {v}' for k, v in summary.get('sourcesUsed', {}).items())}"
           ) if summary.get("density") else "",
          f"**{T['pool']}:** " + " · ".join(f"{k} {v} ({', '.join(f'{s} {n}' for s, n in by.get(k, {}).items())})" for k, v in pool.items()), ""]
    return o
