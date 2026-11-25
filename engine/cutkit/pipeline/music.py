"""music – nhạc nền theo lựa chọn «Nhạc nền» của người dùng (STO-06), tạo bằng ElevenLabs Music (music_v1).

  PY scripts/music.py --work work/<slug> --mood gentle --seconds 92            # → work/<slug>/music/gentle.mp3 (bản đầy đủ)
  PY scripts/music.py --work work/<slug> --mood cinematic --seconds 12 --out previews/options/music-cinematic.mp3

mood: cinematic (điện ảnh, có cao trào) | gentle (nhẹ nhàng, piano + dây, không trống mạnh). Nhạc chỉ có nhạc cụ, đứng dưới giọng
đọc. Khóa ElevenLabs đọc từ .env.local và KHÔNG BAO GIỜ được in ra. Bản dùng cho khách cần gói ElevenLabs trả phí (data/music.csv).
"""
import argparse, json, os, sys, urllib.error, urllib.request

from cutkit.core import dvcommon as C   # noqa: E402

NEG = ["vocals", "singing", "choir lyrics", "rap", "EDM drop", "dubstep", "distorted guitar", "lo-fi vinyl crackle"]
MOODS = {
    "cinematic": {
        "global": ["cinematic uplifting orchestral score", "96 BPM", "D major", "warm strings, piano, french horns",
                   "timpani accents", "glockenspiel sparkle", "instrumental", "leaves room for a narrator"],
        "sections": [("Opening hits", 0.08, ["three cinematic impact hits on the beat", "cymbal swell", "majestic"]),
                     ("Theme", 0.42, ["warm hopeful piano melody over sustained strings", "gentle pulse", "under a narrator"]),
                     ("Lift", 0.35, ["fuller strings and horns", "soft cinematic drums", "proud and grand, still under a narrator"]),
                     ("Finale", 0.15, ["one triumphant chord on the downbeat", "warm resolve that rings out"])]},
    "gentle": {
        "global": ["gentle elegant instrumental", "72 BPM", "F major", "soft felt piano", "warm sustained strings", "light harp",
                   "no drums", "calm and graceful", "instrumental", "leaves room for a narrator"],
        "sections": [("Intro", 0.12, ["soft piano motif", "quiet strings fade in"]),
                     ("Theme", 0.5, ["graceful piano melody over warm strings", "very light movement", "under a narrator"]),
                     ("Warm", 0.26, ["strings open up slightly", "harp arpeggio", "still calm"]),
                     ("Ending", 0.12, ["gentle resolve", "last chord rings out softly"])]},
}


def composition(mood, seconds):
    m = MOODS[mood]
    total = max(10_000, int(round(seconds * 1000)))
    parts = m["sections"]
    if total < 3000 * len(parts):                     # bản ngắn (nghe thử): giữ phần chủ đề + kết, mỗi phần ≥ 3 giây
        parts = [parts[1], parts[-1]]
    share_sum = sum(x[1] for x in parts)
    secs, used = [], 0
    for i, (name, share, styles) in enumerate(parts):
        left = len(parts) - i - 1
        d = total - used if not left else min(total - used - 3000 * left, max(3000, int(total * share / share_sum)))
        used += d
        secs.append({"section_name": name, "positive_local_styles": styles, "negative_local_styles": ["silence", "abrupt cut"],
                     "duration_ms": d, "lines": []})
    return {"positive_global_styles": m["global"], "negative_global_styles": NEG, "sections": secs}


def generate(out, mood, seconds):
    if mood not in MOODS:
        C.die(f"mood «{mood}» không có ({', '.join(MOODS)})")
    key = C.read_env_key()
    if not key:
        C.die("chưa có khóa ElevenLabs trong .env.local – thêm trong Cutkit Studio › Cài đặt")
    plan = composition(mood, seconds)
    body = json.dumps({"composition_plan": plan, "model_id": "music_v1", "respect_sections_durations": True}).encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_192", data=body, method="POST",
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        C.die(f"ElevenLabs Music trả lỗi {e.code}: {e.read()[:300].decode('utf-8', 'replace')}")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    with open(out + ".plan.json", "w", encoding="utf-8") as f:
        json.dump({"mood": mood, "seconds": seconds, "composition_plan": plan}, f, ensure_ascii=False, indent=1)
    return out


def ensure(work, mood, seconds, out=None):
    """File nhạc cho mood (tạo nếu chưa có hoặc ngắn hơn cần) → đường dẫn."""
    out = out or os.path.join(work, "music", f"{mood}.mp3")
    out = out if os.path.isabs(out) else os.path.join(work, out)
    if os.path.exists(out) and (C.media_duration(out) or 0) >= seconds - 0.5:
        return out
    return generate(out, mood, seconds)


def main():
    ap = argparse.ArgumentParser(description="Nhạc nền theo lựa chọn của người dùng (ElevenLabs Music)")
    ap.add_argument("--work", required=True)
    ap.add_argument("--mood", required=True, choices=sorted(MOODS))
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--out", help="mặc định music/<mood>.mp3 trong thư mục video")
    a = ap.parse_args()
    work = os.path.abspath(a.work)
    print("✓", ensure(work, a.mood, a.seconds, a.out))


if __name__ == "__main__":
    main()
