"""voice – đọc lời dẫn bằng ElevenLabs (eleven_v3 + language_code theo --lang, mặc định "vi") kèm mốc từng ký tự.

VO-05: mặc định đọc **một lượt liền** cả kịch bản (một "take"), giọng theo kiểu kịch bản (kể chuyện cho kiểu kể/tư vấn),
để ngữ điệu chạy liền từ câu này sang câu kia. Chỉ tách nhiều take khi kịch bản vượt giới hạn ký tự của API, và chỉ tách
ở ranh giới đoạn (dòng trống). Mốc từng chữ lấy từ endpoint with-timestamps → mốc từng phần (s1, s2…) suy ra từ chữ, nên
phụ đề và cú cắt vẫn khớp từng câu.

Kịch bản: mỗi đoạn (cách nhau bằng dòng trống) là một phần; có thể đặt tiêu đề "## s1" trước đoạn để tự đặt mã. Ngắt
nghỉ do dấu câu điều khiển (dấu phẩy, «…», gạch ngang, xuống đoạn). Có thể chèn thẻ diễn xuất của eleven_v3 trong ngoặc
vuông, vd «[softly]», «[pause]» – thẻ không bị đọc thành tiếng và bị bỏ khỏi chữ/phụ đề.

Ra (mặc định, --mode take): voice/take1.mp3 + take1.json (characters + mốc giây) + voice/manifest.json (mode "take":
takes[] + sections[] có c0/c1 = vị trí ký tự, t0/t1 = giây trong take).
--mode lines (chỉ khi cần): mỗi phần một file sN.mp3 như bản cũ, có gửi previous_text/next_text để nối giọng.
--only s3: đọc lại MỘT phần hỏng; ở chế độ take, phần mới được ghép vào đúng chỗ trong take (khoảng nghỉ giữ nguyên),
mốc chữ phía sau dời theo – không đọc lại cả bài.

BẮT BUỘC language_code (VO-01): thiếu nó giọng đọc tiếng Việt bị lơ lớ như tiếng Trung. --lang vi|en đặt language_code
và giọng mặc định của ngôn ngữ đó (vi: Tùng Đặng – nam, trầm; en: George – nam, ấm, giọng kể chuyện, giọng có sẵn của ElevenLabs).

Ví dụ:
  .venv/bin/python -I scripts/voice.py kich_ban.txt --work work/dc --sample      # nghe thử câu đầu trước
  .venv/bin/python -I scripts/voice.py kich_ban.txt --work work/dc --audition    # 2 câu đầu × 3 giọng → voice/audition/
  .venv/bin/python -I scripts/voice.py kich_ban.txt --work work/dc               # một lượt liền cả bài (bỏ qua nếu đã có)
  .venv/bin/python -I scripts/voice.py kich_ban.txt --work work/dc --only s4     # đọc lại riêng câu s4, ghép vào take
  .venv/bin/python -I scripts/voice.py kich_ban_en.txt --work work/dc-en --lang en  # tiếng Anh (giọng mặc định George)
  .venv/bin/python -I scripts/voice.py --list-voices --gender female [--lang en]
"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

from cutkit.core import dvcommon as C  # noqa: E402

API = "https://api.elevenlabs.io/v1"
MODEL = "eleven_v3"
MAX_CHARS = 4500                                  # eleven_v3: 5 000 ký tự/yêu cầu – chừa biên
DEFAULT_VOICE = "3VnrjnYrskPMDsapTr8X"          # tiếng Việt: Tùng Đặng
LANGS = {"vi": {"code": "vi", "voice": DEFAULT_VOICE, "name": "Tùng Đặng"},
         "en": {"code": "en", "voice": "JBFqnCBsd6RMkjVDRZzb", "name": "George (ElevenLabs premade)"}}
PARA_SEP = "\n"                                   # ranh giới đoạn trong một take: một dòng mới = nghỉ tự nhiên (~0,6 s); "\n\n" nghỉ quá dài (~1–1,5 s)

# Cách đọc theo kiểu kịch bản (VO-05). Thẻ đặt ở đầu mỗi take; eleven_v3 không đọc thẻ thành tiếng (đã thử với vi:
# STT không nghe thấy chữ nào của thẻ). stability 0.5 = "Natural" (0.0 Creative dễ lệch chữ, 1.0 Robust đều đều, cứng).
DELIVERY = {
    "storytelling": {"tag": "[warm, storytelling tone]", "stability": 0.5},
    "plain": {"tag": "", "stability": 0.5},
    "lively": {"tag": "[upbeat, conversational]", "stability": 0.5},
    # kịch bản doanh nghiệp trang trọng (corporate-statement, kịch bản khách duyệt): giọng phát thanh viên chắc, đều nhịp,
    # tự tin – không kể chuyện, không thân mật
    "corporate": {"tag": "[formal, confident corporate announcer, measured pace]", "stability": 0.5},
    # Cách đọc mặc định theo phong cách (look.json › voice.delivery) – chủ dự án 2026-11-27: «mỗi phong cách phải có
    # default để cutkit gen đúng phong cách voice»; căn hộ = giới thiệu, điện máy = review, Tết = bản tin – không kể chuyện.
    "presenter": {"tag": "[energetic, clear, upbeat presenter, brisk pace]", "stability": 0.5, "speed": 1.1},
    "review": {"tag": "[fast, crisp tech reviewer, confident and clear]", "stability": 0.5, "speed": 1.1},
    "news": {"tag": "[news anchor, clear and brisk, neutral tone]", "stability": 0.5, "speed": 1.05},
    "hype": {"tag": "[excited, energetic promo voice, fast]", "stability": 0.5, "speed": 1.12},
    "explainer": {"tag": "[clear, friendly explainer, steady pace]", "stability": 0.5},
    "gentle": {"tag": "[soft, gentle, warm]", "stability": 0.5, "speed": 0.95},
}
STYLE_DELIVERY = {   # data/script-styles.csv id → cách đọc; kiểu không có ở đây: storytelling (lời dẫn kể chuyện)
    "listicle": "lively", "offer-straight": "lively", "challenge-test": "lively",
    "news-first": "plain", "expert-explainer": "plain", "corporate-statement": "corporate",
}
STORY_WORDS = ("story", "narrat", "calm", "warm", "conversational", "inspir", "truyền cảm", "kể chuyện", "trầm", "ấm")
# Nối giọng giữa các yêu cầu (previous_text/next_text): API eleven_v3 trả 400 unsupported_model (thử 2026-11-17) – nên
# với v3, sửa một câu dựa vào cùng giọng/thẻ/cài đặt + ghép đúng vào khoảng lặng cũ. Model nào từ chối thì nhớ lại.
_NO_CONTEXT = set()
TAG_RE = re.compile(r"\[[^\]]*\]")


def save_bytes(path, data):
    with open(path, "wb") as f:
        f.write(data)


# ---------------------------------------------------------------- kịch bản
def clean_text(t):
    """Bỏ thẻ diễn xuất [..] → chữ dùng cho phụ đề / so khớp STT."""
    return re.sub(r"\s{2,}", " ", TAG_RE.sub(" ", t)).strip()


def parse_script(path):
    with open(path, encoding="utf-8") as f:
        text = C.nfc(f.read())
    secs, cur_id, buf = [], None, []

    def flush():
        nonlocal buf, cur_id
        t = " ".join(x.strip() for x in buf if x.strip()).strip()
        if t:
            secs.append({"id": cur_id or f"s{len(secs) + 1}", "text": clean_text(t), "spoken": t})
        buf, cur_id = [], None

    for line in text.splitlines():
        m = re.match(r"^\s*##\s*(\S+)", line)
        if m:
            flush()
            cur_id = m.group(1)
        elif not line.strip():
            if buf:
                flush()
        elif not line.lstrip().startswith("#"):
            buf.append(line)
    flush()
    ids = [s["id"] for s in secs]
    if len(set(ids)) != len(ids):
        C.die(f"mã phần bị trùng: {ids}")
    return secs


def split_takes(secs, tag="", max_chars=MAX_CHARS):
    """Gom các phần thành ít take nhất có thể (≤ max_chars ký tự), chỉ tách ở ranh giới đoạn."""
    takes, cur, n = [], [], 0
    for s in secs:
        add = len(s["spoken"]) + len(PARA_SEP)
        if len(s["spoken"]) + len(tag) + 1 > max_chars:
            C.die(f"phần {s['id']} dài {len(s['spoken'])} ký tự – quá giới hạn {max_chars} của một yêu cầu; chia đoạn ra")
        if cur and n + add > max_chars:
            takes.append(cur)
            cur, n = [], 0
        if not cur:
            n = len(tag) + 1 if tag else 0
        cur.append(s)
        n += add
    if cur:
        takes.append(cur)
    return takes


def take_text(secs, tag=""):
    """Ghép chữ của một take + vị trí ký tự [c0, c1) của từng phần trong chữ đó."""
    out, spans = (tag + " ") if tag else "", []
    for i, s in enumerate(secs):
        if i:
            out += PARA_SEP
        spans.append((s["id"], len(out), len(out) + len(s["spoken"])))
        out += s["spoken"]
    return out, spans


def words_in_range(al, c0, c1, offset=0.0):
    """Chữ (mốc giây) của đoạn ký tự [c0, c1) trong alignment; ký tự trong thẻ [..] coi như khoảng trắng."""
    chars, depth = [], 0
    for ch in al["characters"][c0:c1]:
        if ch == "[":
            depth += 1
        chars.append(" " if depth else ch)
        if ch == "]" and depth:
            depth -= 1
    sub = {"characters": chars, "character_start_times_seconds": al["character_start_times_seconds"][c0:c1],
           "character_end_times_seconds": al["character_end_times_seconds"][c0:c1]}
    return C.words_from_alignment(sub, offset)


def refine_words(words, samples, sr=44100, offset=0.0, rel_db=30.0, hop=0.01):
    """Mốc chữ của eleven_v3 dồn khoảng lặng trước một chữ vào chính chữ đó (vd sau dấu chấm, chữ đầu câu «bắt đầu» sớm
    0,3–0,7 s). Dời đầu chữ tới khung tiếng đầu tiên và cuối chữ về khung tiếng cuối cùng (ngưỡng: mức lời p90 − rel_db),
    chỉ thu hẹp trong [s, e], giữ ≥ 60 ms – để phụ đề và cú cắt rơi đúng lúc tiếng thật bắt đầu."""
    import numpy as np
    n = int(hop * sr)
    if len(samples) < n * 4 or not words:
        return words
    fr = samples[:len(samples) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    thr = np.percentile(db, 90) - rel_db
    on = db > thr
    voiced = on[:-1] & on[1:]                      # 2 khung liền (20 ms) trên ngưỡng
    out = []
    for w in words:
        s, e = w["s"] - offset, w["e"] - offset
        i0, i1 = max(0, int(s / hop)), min(len(voiced), int(np.ceil(e / hop)))
        idx = np.nonzero(voiced[i0:i1])[0]
        w = dict(w)
        if len(idx):
            ns, ne = (i0 + idx[0]) * hop, (i0 + idx[-1] + 2) * hop
            ns, ne = max(s, ns), min(e, ne)
            if ne - ns >= 0.06:
                w["s"], w["e"] = round(ns + offset, 3), round(ne + offset, 3)
        out.append(w)
    return out


def first_sentences(t, n=1):
    parts = re.findall(r".+?[.!?…](?=\s|$)|.+$", t.strip())
    return " ".join(p.strip() for p in parts[:n]) if parts else t


# ---------------------------------------------------------------- API
def api(method, path, key, body=None, query=None, raise_http=False):
    url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")[:500]
        if raise_http:
            raise RuntimeError(f"{e.code}: {msg}")
        C.die(f"ElevenLabs {method} {path} lỗi {e.code}: {msg}")


def tts(text, voice_id, key, a, previous_text=None, next_text=None):
    """Một yêu cầu with-timestamps → (mp3 bytes, alignment theo chữ gốc). previous/next_text giúp nối giọng; nếu model
    từ chối hai trường này thì đọc lại không có chúng."""
    body = {"text": text, "model_id": MODEL, "language_code": LANGS[a.lang]["code"],
            "voice_settings": {"stability": a.stability, "similarity_boost": a.similarity}}
    if a.speed != 1.0:
        body["voice_settings"]["speed"] = a.speed
    if a.seed is not None:
        body["seed"] = a.seed
    ctx = {k: v for k, v in (("previous_text", previous_text), ("next_text", next_text)) if v}
    path, q = f"/text-to-speech/{voice_id}/with-timestamps", {"output_format": "mp3_44100_192"}
    if ctx and MODEL not in _NO_CONTEXT:
        try:
            d = api("POST", path, key, {**body, **ctx}, q, raise_http=True)
        except RuntimeError as e:
            _NO_CONTEXT.add(MODEL)
            C.info(f"  ({MODEL} không nhận previous_text/next_text – {str(e)[:60]}…; đọc không kèm ngữ cảnh)")
            d = api("POST", path, key, body, q)
    else:
        d = api("POST", path, key, body, q)
    al = d.get("alignment") or d.get("normalized_alignment")
    if not al:
        C.die("ElevenLabs không trả mốc thời gian (alignment)")
    return base64.b64decode(d["audio_base64"]), {k: al[k] for k in ("characters", "character_start_times_seconds", "character_end_times_seconds")}


def list_voices(key, a):
    q = {"language": LANGS[a.lang]["code"], "page_size": 50}
    if a.gender:
        q["gender"] = a.gender
    d = api("GET", "/shared-voices", key, query=q)
    vs = d.get("voices", [])
    if not vs:
        print("không có giọng nào khớp")
    for v in vs:
        print(f"{v.get('voice_id')}  {v.get('name', '')[:28]:28}  {v.get('gender', ''):7} {v.get('age', ''):12} "
              f"{v.get('accent', '') or '':14} {(v.get('description') or '').replace(chr(10), ' ')[:70]}")


def pick_audition_voices(key, lang, current, n=2):
    """Giọng trong thư viện của tài khoản (/v1/voices) cùng ngôn ngữ, xếp giọng hợp kể chuyện lên trước. Không chọn hộ
    người dùng – chỉ đưa ứng viên để nghe."""
    d = api("GET", "/voices", key)
    cands = []
    for v in d.get("voices", []):
        lab = v.get("labels") or {}
        # ngôn ngữ gốc của giọng (labels.language); verified_languages chỉ là các ngôn ngữ giọng ĐỌC ĐƯỢC – không dùng để lọc
        own = lab.get("language") or ((v.get("verified_languages") or [{}])[0].get("language"))
        if v.get("voice_id") == current or own != LANGS[lang]["code"]:
            continue
        desc = " ".join(str(x) for x in (v.get("name"), v.get("description"), lab.get("use_case"), lab.get("descriptive"))).lower()
        score = sum(w in desc for w in STORY_WORDS) + (1 if v.get("category") in ("professional", "premade") else 0)
        cands.append((-score, v.get("name", ""), v["voice_id"]))
    return [(vid, name) for _, name, vid in sorted(cands)[:n]]


# ---------------------------------------------------------------- âm thanh (ghép khi sửa một câu)
def pcm(path, sr=44100):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                       stdout=subprocess.PIPE, check=True)
    return np.frombuffer(r.stdout, dtype="<f4").copy()


def write_mp3(samples, path, sr=44100):
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-c:a", "libmp3lame", "-b:a", "192k", path], input=samples.astype("<f4").tobytes(), check=True)
    return p


def splice(take_audio, new_audio, L, R, pre, post, ns, ne, sr=44100):
    """take[0:L] + lặng(pre) + new[ns:ne] + lặng(post) + take[R:] (giây), mép cắt làm mềm 8 ms (cắt nằm trong khoảng lặng)."""
    import numpy as np
    f = int(0.008 * sr)

    def fade(x):
        x = x.copy()
        k = min(f, len(x) // 2)
        if k:
            x[:k] *= np.linspace(0, 1, k)
            x[-k:] *= np.linspace(1, 0, k)
        return x
    a, b = take_audio[:int(L * sr)], take_audio[int(R * sr):]
    mid = fade(new_audio[int(ns * sr):int(ne * sr)])
    z = lambda s: np.zeros(max(0, int(round(s * sr))), dtype="float32")   # noqa: E731
    return np.concatenate([a, z(pre), mid, z(post), b]).astype("float32")


# ---------------------------------------------------------------- chế độ
def settings_hash(a, extra):
    return hashlib.sha1(f"{a.voice_id}|{a.lang}|{a.stability}|{a.similarity}|{a.speed}|{extra}".encode()).hexdigest()[:12]


def section_times(al, spans, offset=0.0):
    out = {}
    for sid, c0, c1 in spans:
        ws = words_in_range(al, c0, c1)
        if not ws:
            C.die(f"phần {sid}: không có chữ nào trong alignment")
        out[sid] = {"c0": c0, "c1": c1, "t0": ws[0]["s"], "t1": ws[-1]["e"]}
    return out


def run_take(secs, vdir, key, a, only):
    man_path = os.path.join(vdir, "manifest.json")
    man = C.load_json(man_path, {})
    old_takes = {t["id"]: t for t in man.get("takes", [])} if man.get("mode") == "take" else {}
    groups = split_takes(secs, a.tag)
    takes, sections = [], []
    for ti, grp in enumerate(groups, 1):
        tid = f"take{ti}"
        text, spans = take_text(grp, a.tag)
        h = settings_hash(a, text)
        mp3, js = os.path.join(vdir, f"{tid}.mp3"), os.path.join(vdir, f"{tid}.json")
        ot = old_takes.get(tid, {})
        have = os.path.exists(mp3) and os.path.exists(js)
        prev_txt = clean_text(" ".join(s["spoken"] for s in groups[ti - 2])) if ti > 1 else None
        next_txt = clean_text(" ".join(s["spoken"] for s in groups[ti])) if ti < len(groups) else None
        repaired = list(ot.get("repaired", []))
        fix = [s for s in grp if s["id"] in only]
        if fix and have and ot:
            text, spans, h = repair_take(grp, fix, ot, mp3, js, vdir, key, a)
            repaired = sorted(set(repaired) | {s["id"] for s in fix})
        elif have and ot.get("hash") == h and not a.force:
            C.info(f"  {tid}: đã có (bỏ qua) – {', '.join(s['id'] for s in grp)}")
        else:
            if fix:
                C.info(f"  {tid}: chưa có take để ghép – đọc cả take")
            C.info(f"  {tid}: đọc một lượt {len(text)} ký tự ({', '.join(s['id'] for s in grp)}), cách đọc {a.delivery}…")
            audio, al = tts(text, a.voice_id, key, a, prev_txt, next_txt)
            save_bytes(mp3, audio)
            C.save_json(js, al)
            repaired = []
            orig = os.path.join(vdir, f"{tid}.orig.mp3")
            if os.path.exists(orig):
                os.remove(orig)
        al = C.load_json(js)
        st = section_times(al, spans)
        takes.append({"id": tid, "src": f"voice/{tid}.mp3", "align": f"voice/{tid}.json", "dur": round(C.media_duration(mp3), 3),
                      "text": text, "hash": h, "sections": [s["id"] for s in grp], "repaired": repaired})
        for s in grp:
            sections.append({"id": s["id"], "text": s["text"], "take": tid, **st[s["id"]]})
    out = {"model": MODEL, "language_code": LANGS[a.lang]["code"], "voiceId": a.voice_id, "mode": "take",
           "delivery": a.delivery, "tag": a.tag,
           "settings": {"stability": a.stability, "similarity_boost": a.similarity, "speed": a.speed},
           "takes": takes, "sections": sections}
    C.save_json(man_path, out)
    C.info(f"xong: {len(takes)} take liền, {len(sections)} phần, tổng {sum(t['dur'] for t in takes):.2f}s → {man_path}\n"
           f"  tiếp: scripts/words.py --work {a.work}")
    return out


def repair_take(grp, fix, ot, mp3, js, vdir, key, a):
    """Đọc lại từng phần hỏng (có previous_text/next_text) và ghép vào đúng chỗ trong take; trả (text, spans, hash) mới."""
    al = C.load_json(js)
    old_spans = {s["id"]: s for s in C.load_json(os.path.join(vdir, "manifest.json"), {}).get("sections", [])
                 if s.get("take") == ot["id"]}
    orig = os.path.join(vdir, f"{ot['id']}.orig.mp3")
    if not os.path.exists(orig):
        shutil.copyfile(mp3, orig)
    audio = pcm(mp3)
    chars = list(al["characters"])
    cs, ce = list(al["character_start_times_seconds"]), list(al["character_end_times_seconds"])
    ids = [s["id"] for s in grp]
    for s in sorted(fix, key=lambda x: -ids.index(x["id"])):          # từ cuối lên: vị trí phía trước không đổi
        o = old_spans.get(s["id"])
        if not o:
            C.die(f"manifest không có vị trí của {s['id']} – đọc lại cả take (--force)")
        i = ids.index(s["id"])
        prev = old_spans.get(ids[i - 1]) if i else None
        nxt = old_spans.get(ids[i + 1]) if i + 1 < len(ids) else None
        dur = len(audio) / 44100
        L = (prev["t1"] + o["t0"]) / 2 if prev else max(0.0, o["t0"] - 0.05)
        R = (o["t1"] + nxt["t0"]) / 2 if nxt else dur
        before = clean_text(" ".join(x["spoken"] for x in grp[:i])) or None
        after = clean_text(" ".join(x["spoken"] for x in grp[i + 1:])) or None
        spoken = ((a.tag + " ") if (a.tag and not i) else "") + s["spoken"]
        C.info(f"  {ot['id']}: đọc lại riêng {s['id']} (kèm ngữ cảnh câu trước/sau), ghép vào {L:.2f}–{R:.2f}s…")
        new_mp3, nal = tts(spoken, a.voice_id, key, a, before, after)
        tmp = os.path.join(vdir, f".{s['id']}.repair.mp3")
        save_bytes(tmp, new_mp3)
        new = pcm(tmp)
        os.remove(tmp)
        off = len(spoken) - len(s["spoken"])
        nws = words_in_range(nal, off, len(spoken))
        ns, ne = max(0.0, nws[0]["s"] - 0.03), min(len(new) / 44100, nws[-1]["e"] + 0.08)
        pre, post = max(0.0, (o["t0"] - L) - 0.03), max(0.0, (R - o["t1"]) - 0.08)
        audio = splice(audio, new, L, R, pre, post, ns, ne)
        shift_new = L + pre - ns
        delta = (L + pre + (ne - ns) + post) - R
        c0, c1 = o["c0"], o["c1"]
        if s["id"] == ids[0] and a.tag:          # thẻ đầu take thuộc về phần đầu
            c0 = 0
        rep_chars = list(nal["characters"])
        rep_s = [t + shift_new for t in nal["character_start_times_seconds"]]
        rep_e = [t + shift_new for t in nal["character_end_times_seconds"]]
        chars = chars[:c0] + rep_chars + chars[c1:]
        cs = cs[:c0] + rep_s + [t + delta for t in cs[c1:]]
        ce = ce[:c0] + rep_e + [t + delta for t in ce[c1:]]
    write_mp3(audio, mp3)
    C.save_json(js, {"characters": chars, "character_start_times_seconds": [round(x, 4) for x in cs],
                     "character_end_times_seconds": [round(x, 4) for x in ce]})
    text, spans = take_text(grp, a.tag)
    if "".join(chars) != text:
        C.die("ghép xong nhưng chữ trong alignment không khớp kịch bản – đọc lại cả take (--force)")
    return text, spans, settings_hash(a, text)


def run_lines(secs, vdir, key, a, only):
    """Chế độ cũ (chỉ dùng khi cần): mỗi phần một file; có previous_text/next_text để ngữ điệu nối nhau hơn."""
    man_path = os.path.join(vdir, "manifest.json")
    man = C.load_json(man_path, {"sections": []})
    old = {s["id"]: s for s in man.get("sections", [])} if man.get("mode", "lines") == "lines" else {}
    out = []
    for i, s in enumerate(secs):
        h = settings_hash(a, s["spoken"])
        mp3, js = os.path.join(vdir, f"{s['id']}.mp3"), os.path.join(vdir, f"{s['id']}.json")
        cached = old.get(s["id"], {}).get("hash") == h and os.path.exists(mp3) and os.path.exists(js)
        if cached and not a.force and (not only or s["id"] not in only):
            C.info(f"  {s['id']}: đã có (bỏ qua)")
        elif only and s["id"] not in only and os.path.exists(mp3):
            C.info(f"  {s['id']}: giữ bản cũ")
        else:
            C.info(f"  {s['id']}: đọc {len(s['spoken'])} ký tự…")
            prev_t = clean_text(" ".join(x["spoken"] for x in secs[:i])[-400:]) or None
            next_t = clean_text(" ".join(x["spoken"] for x in secs[i + 1:])[:400]) or None
            spoken = ((a.tag + " ") if a.tag else "") + s["spoken"]
            audio, al = tts(spoken, a.voice_id, key, a, prev_t, next_t)
            if a.tag:   # bỏ thẻ khỏi alignment để words.py chỉ thấy chữ thật
                n = len(a.tag) + 1
                al = {k: v[n:] for k, v in al.items()}
            save_bytes(mp3, audio)
            C.save_json(js, al)
        out.append({"id": s["id"], "text": s["text"], "src": f"voice/{s['id']}.mp3", "align": f"voice/{s['id']}.json",
                    "dur": round(C.media_duration(mp3), 3), "hash": h, "voiceId": a.voice_id})
    C.save_json(man_path, {"model": MODEL, "language_code": LANGS[a.lang]["code"], "voiceId": a.voice_id, "mode": "lines",
                           "delivery": a.delivery, "tag": a.tag, "sections": out})
    C.info(f"xong (từng câu – VO-05: chỉ dùng khi thật cần): {len(out)} phần, tổng {sum(x['dur'] for x in out):.2f}s → {man_path}")
    return out


def ascii_fold(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", C.nfc(t).replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in t if not unicodedata.combining(c)).lower().encode("ascii", "ignore").decode()


def run_audition(secs, vdir, key, a, voices):
    """2 câu đầu × vài giọng → voice/audition/*.mp3 + README.md để người dùng nghe và chọn (agent không chọn hộ)."""
    adir = os.path.join(vdir, "audition")
    os.makedirs(adir, exist_ok=True)
    text = first_sentences(" ".join(s["spoken"] for s in secs), a.audition_sentences)
    spoken = ((a.tag + " ") if a.tag else "") + text
    rows = []
    for k, (vid, name) in enumerate(voices, 1):
        a2 = argparse.Namespace(**{**vars(a), "voice_id": vid})
        audio, al = tts(spoken, vid, key, a2)
        slug = re.sub(r"[^a-z0-9]+", "-", ascii_fold(name)).strip("-")[:30] or vid[:8]
        p = os.path.join(adir, f"{k}-{slug}.mp3")
        save_bytes(p, audio)
        rows.append((k, name, vid, os.path.basename(p), round(C.media_duration(p), 2)))
        C.info(f"  {k}. {name} ({vid}) → {p}")
    with open(os.path.join(adir, "README.md"), "w", encoding="utf-8") as f:
        f.write(f"# Nghe thử giọng\n\nCâu: {clean_text(text)}\n\nCách đọc: {a.delivery} · {MODEL} · language_code "
                f"{LANGS[a.lang]['code']} · stability {a.stability}\n\n| # | Giọng | voice_id | File | Giây |\n|---|---|---|---|---|\n")
        for k, name, vid, fn, d in rows:
            f.write(f"| {k} | {name} | `{vid}` | {fn} | {d} |\n")
        f.write("\nChọn giọng rồi đọc cả bài: `voice.py … --voice-id <voice_id>` (hoặc ghi vào brand.voice.<lang>).\n")
    return rows


def look_delivery(work, plan):
    """Cách đọc mặc định của phong cách mà phim dùng (film.json › look → looks/<id>/look.json › voice.delivery)."""
    try:
        film = C.load_json(os.path.join(work, plan.get("film") or "film.json"))
        lid = film.get("look")
        if not lid:
            return None
        from cutkit.styles import lookpath as LP
        lk = LP.load(lid, film.get("variant")) if film.get("variant") else None   # biến thể có thể đổi cách đọc
        lj = os.path.join(LP.look_dir(lid) or os.path.join(LP.PUBLIC, lid), "look.json")
        v = ((lk or C.load_json(lj)).get("voice") or {}).get("delivery")
        return v if v in DELIVERY else None
    except Exception:
        return None


def resolve_delivery(a, work, inherited=None):
    """--delivery > plan.script.delivery > cách đọc mặc định của phong cách (look.json › voice.delivery) >
    plan.script.style > dự án/thương hiệu > storytelling.
    `inherited` = project.resolve(...)["values"] (Brand → Project → Video)."""
    if a.delivery != "auto":
        return a.delivery
    for name in ("plan.json", "plan.draft.json"):
        p = os.path.join(work, name)
        if os.path.exists(p):
            plan = C.load_json(p)
            sc = plan.get("script") or {}
            if sc.get("delivery") in DELIVERY:
                return sc["delivery"]
            ld = look_delivery(work, plan) if plan.get("template") == "look-hf" else None
            if ld:
                return ld
            if sc.get("style") in STYLE_DELIVERY:
                return STYLE_DELIVERY[sc["style"]]
            if sc.get("style"):
                return "storytelling"
            break
    inh = inherited or {}
    d = (inh.get("delivery") or {}).get("value")
    if d in DELIVERY:
        return d
    st = (inh.get("scriptStyle") or {}).get("value")
    if st:
        return STYLE_DELIVERY.get(st, "storytelling")
    return "storytelling"


def main():
    ap = argparse.ArgumentParser(description="Đọc lời dẫn (ElevenLabs eleven_v3 + language_code) – mặc định một lượt liền (VO-05).")
    ap.add_argument("--lang", choices=sorted(LANGS), default="vi", help="ngôn ngữ lời dẫn → language_code + giọng mặc định (mặc định vi)")
    ap.add_argument("script", nargs="?", help="file kịch bản .txt (mỗi đoạn một phần, có thể có '## s1')")
    ap.add_argument("--work", help="thư mục làm việc work/<slug>")
    ap.add_argument("--voice-id", default=None, help="mã giọng (mặc định theo --lang: " +
                    ", ".join(f"{k}={v['voice']} {v['name']}" for k, v in LANGS.items()) + ")")
    ap.add_argument("--mode", choices=("take", "lines"), default="take",
                    help="take (mặc định): một lượt liền cả bài; lines: mỗi phần một lượt (chỉ khi thật cần – VO-05)")
    ap.add_argument("--delivery", choices=("auto",) + tuple(DELIVERY), default="auto",
                    help="cách đọc; auto = theo plan.script.style (kể chuyện cho kiểu kể/tư vấn/hậu trường)")
    ap.add_argument("--tag", default=None, help="thẻ diễn xuất eleven_v3 đặt đầu take, vd \"[calm, documentary narration]\" ('' = không thẻ)")
    ap.add_argument("--max-chars", type=int, default=MAX_CHARS, help=f"giới hạn ký tự một take (mặc định {MAX_CHARS})")
    ap.add_argument("--sample", action="store_true", help="chỉ đọc câu đầu tiên → voice/sample.mp3 để duyệt giọng")
    ap.add_argument("--audition", action="store_true", help="2 câu đầu × 3 giọng → voice/audition/ để người dùng nghe chọn")
    ap.add_argument("--voices", default="", help="danh sách voice_id cho --audition (mặc định: giọng hiện tại + 2 giọng hợp kể chuyện trong thư viện)")
    ap.add_argument("--audition-sentences", type=int, default=2)
    ap.add_argument("--only", default="", help="đọc lại riêng các phần này, vd s2,s5 (take: ghép vào chỗ cũ)")
    ap.add_argument("--force", action="store_true", help="đọc lại kể cả phần/take đã có")
    ap.add_argument("--stability", type=float, default=None, help="eleven_v3 chỉ nhận 0.0 / 0.5 / 1.0 (mặc định theo cách đọc: 0.5 Natural)")
    ap.add_argument("--similarity", type=float, default=0.75)
    ap.add_argument("--speed", type=float, default=None, help="tốc độ đọc (mặc định: của thương hiệu/dự án, không có thì 1.0)")
    ap.add_argument("--project", help="slug dự án – lấy giọng + tốc độ của thương hiệu/dự án (tự nhận theo --work)")
    ap.add_argument("--seed", type=int, default=None, help="seed cố định để đọc lại giống nhau hơn")
    ap.add_argument("--list-voices", action="store_true", help="liệt kê giọng chia sẻ của ngôn ngữ --lang")
    ap.add_argument("--gender", default="", help="lọc giọng: male | female")
    a = ap.parse_args()
    inherited = {}
    if a.work:
        # Brand → Project → Video: giọng/tốc độ (brand.voice.<lang> / defaults.voice.<lang>) và cách đọc (script.delivery /
        # script.style) của thương hiệu hoặc dự án
        from cutkit.core import project as P   # noqa: E402
        w = C.work_dir(a.work)
        pj = os.path.join(w, "plan.json")
        pl = C.load_json(pj) if os.path.exists(pj) else None
        if pl is None and os.path.exists(os.path.join(w, "plan.draft.json")):
            pl = C.load_json(os.path.join(w, "plan.draft.json"))
        res = P.resolve(pl, w, a.project, a.lang)
        inherited = {k: v for k, v in res["values"].items() if v["source"] in ("brand", "project")}
        for key, attr in (("voice", "voice_id"), ("voiceSpeed", "speed")):
            v = res["values"].get(key)
            if getattr(a, attr) in (None, "") and v:
                setattr(a, attr, float(v["value"]) if key == "voiceSpeed" else v["value"])
                C.info(f"  {key} = {v['value']} (kế thừa từ {v['source']})")
    a.voice_id = a.voice_id or LANGS[a.lang]["voice"]
    # a.speed stays None here when neither the flag nor brand/project set it – the delivery preset decides below

    if a.list_voices:
        list_voices(C.read_env_key(), a)
        return
    if not a.script or not a.work:
        ap.error("cần file kịch bản và --work (hoặc --list-voices)")
    secs = parse_script(a.script)
    if not secs:
        C.die("kịch bản rỗng")
    work = C.work_dir(a.work)
    a.delivery = resolve_delivery(a, work, inherited)
    preset = DELIVERY[a.delivery]
    a.tag = preset["tag"] if a.tag is None else a.tag.strip()
    a.stability = preset["stability"] if a.stability is None else a.stability
    a.speed = preset.get("speed", 1.0) if a.speed is None else a.speed
    if a.stability not in (0.0, 0.5, 1.0):
        C.die("eleven_v3 chỉ nhận stability 0.0 / 0.5 / 1.0")
    vdir = os.path.join(work, "voice")
    os.makedirs(vdir, exist_ok=True)
    key = C.read_env_key()
    C.info(f"  cách đọc: {a.delivery} · thẻ {a.tag or '—'} · stability {a.stability} · giọng {a.voice_id}")

    if a.audition:
        ids = [x.strip() for x in a.voices.split(",") if x.strip()]
        voices = [(v, v) for v in ids] if ids else \
            [(a.voice_id, LANGS[a.lang]["name"] if a.voice_id == LANGS[a.lang]["voice"] else a.voice_id)] + \
            pick_audition_voices(key, a.lang, a.voice_id)
        run_audition(secs, vdir, key, a, voices)
        return
    if a.sample:
        t = first_sentences(secs[0]["spoken"])
        spoken = ((a.tag + " ") if a.tag else "") + t
        audio, al = tts(spoken, a.voice_id, key, a)
        save_bytes(os.path.join(vdir, "sample.mp3"), audio)
        C.save_json(os.path.join(vdir, "sample.json"), al)
        C.info(f"đã đọc thử: {os.path.join(vdir, 'sample.mp3')}\n  câu: {clean_text(t)}\n  giọng: {a.voice_id} – nghe và duyệt trước khi đọc toàn bộ")
        return
    only = set(filter(None, a.only.split(",")))
    unknown = only - {s["id"] for s in secs}
    if unknown:
        C.die(f"--only: không có phần {sorted(unknown)}")
    if a.mode == "lines":
        run_lines(secs, vdir, key, a, only)
    else:
        run_take(secs, vdir, key, a, only)


if __name__ == "__main__":
    main()
