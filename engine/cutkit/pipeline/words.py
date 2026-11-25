"""words – đặt lời dẫn lên trục thời gian và dựng mốc chữ tuyệt đối → work/<slug>/timeline.json.

Lời đọc một lượt liền (voice.py mặc định, manifest mode "take" – VO-05): take đầu bắt đầu ở --lead giây, take sau (chỉ có
khi kịch bản quá dài) cách take trước --gap giây; mốc từng phần (s1, s2…) suy ra từ chữ đầu/cuối của phần trong take –
không chèn khoảng nghỉ, không dời từng phần (khoảng nghỉ là của chính giọng đọc). --starts chỉ nhận mã take ("take2=31.5").
timeline.json có `audioVoice` = danh sách file tiếng để chép thẳng vào plan.audio.voice (một mục mỗi take).

Chế độ cũ (mode "lines", mỗi phần một file): phần đầu ở --lead giây, mỗi phần sau cách phần trước --gap giây.
Có thể ép mốc bắt đầu từng phần bằng --starts "s2=3.8,s3=12.7" (vd để khớp chuyển phần với phách nhạc),
hoặc --snap-beats để đẩy mỗi phần tới phách gần nhất phía sau (đọc beats.json).
--breathe 0.7 (lời một lượt): khoảng lặng giữa hai đoạn (s1→s2…) ngắn hơn 0,7 s thì chèn thêm lặng vào CHÍNH file take
(→ voice/<take>.paced.mp3, vẫn một lượt liền – VO-05) để lời thong thả và có chỗ cho đồ họa/nhạc nhấn; mốc chữ dời theo.
Chữ chỉ là gạch ngang (–, -) bị bỏ. In ra mốc bắt đầu từng phần.

Ví dụ:
  .venv/bin/python -I scripts/words.py --work work/dc --gap 0.3 --lead 0.3
"""
import argparse
import os
import re
import sys

from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.pipeline import voice as V  # noqa: E402


def voice_sections(work):
    vdir = os.path.join(work, "voice")
    man = C.load_json(os.path.join(vdir, "manifest.json"), {"sections": []})
    secs = man.get("sections") or []
    if not secs:   # không có manifest: tự tìm voice/s*.json
        ids = sorted({m.group(1) for f in os.listdir(vdir) if (m := re.match(r"^(s\d+)\.json$", f))} if os.path.isdir(vdir) else [],
                     key=lambda x: int(x[1:]))
        for i in ids:
            mp3 = os.path.join(vdir, f"{i}.mp3")
            if not os.path.exists(mp3):
                C.die(f"thiếu {mp3}")
            secs.append({"id": i, "src": f"voice/{i}.mp3", "align": f"voice/{i}.json", "dur": round(C.media_duration(mp3), 3)})
    if not secs:
        C.die(f"không có lời dẫn trong {vdir} (chạy voice.py trước)")
    return secs


def breathe_plan(secs_local, min_gap):
    """secs_local: [(id, t0, t1)] theo giây trong take → [(cut_t, pad_s)] chèn lặng ở giữa khoảng nghỉ giữa hai đoạn."""
    out = []
    for (_, _, e0), (_, s1, _) in zip(secs_local, secs_local[1:]):
        gap = s1 - e0
        if gap < min_gap - 1e-3:
            out.append((round(e0 + max(gap, 0) / 2, 3), round(min_gap - max(gap, 0), 3)))
    return out


def shift_for(t, cuts):
    return t + sum(p for c, p in cuts if c <= t)


def write_paced(src, dst, cuts):
    """Chèn lặng vào một file tiếng ở các mốc cuts [(t, giây)] → dst (một file liền)."""
    import subprocess
    edges = [0.0] + [c for c, _ in cuts] + [None]
    parts, lbl = [], []
    for k in range(len(edges) - 1):
        a0, a1 = edges[k], edges[k + 1]
        trim = f"atrim=start={a0}" + (f":end={a1}" if a1 is not None else "")
        pad = f",apad=pad_dur={cuts[k][1]}" if k < len(cuts) else ""
        parts.append(f"[0:a]{trim},asetpts=PTS-STARTPTS{pad}[p{k}]")
        lbl.append(f"[p{k}]")
    fc = ";".join(parts) + ";" + "".join(lbl) + f"concat=n={len(lbl)}:v=0:a=1[o]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-i", src, "-filter_complex", fc, "-map", "[o]",
                    "-c:a", "libmp3lame", "-q:a", "2", dst], check=True)


def place_takes(work, man, lead, gap, forced, refine=True, breathe=0.0):
    """mode "take": → (sections, words, audioVoice, voiceEnd). breathe > 0: chèn lặng giữa các đoạn (xem docstring)."""
    t, secs, words, tracks = lead, [], [], []
    by_take = {}
    for s in man["sections"]:
        by_take.setdefault(s["take"], []).append(s)
    for tk in man["takes"]:
        start = forced.get(tk["id"], t)
        al = C.load_json(os.path.join(work, tk["align"]))
        samples = V.pcm(os.path.join(work, tk["src"])) if refine else None
        per = []
        for s in by_take.get(tk["id"], []):
            ws = V.words_in_range(al, s["c0"], s["c1"], start)
            if refine:
                ws = V.refine_words(ws, samples, offset=start)
            per.append((s, ws))
        src, dur, cuts = tk["src"], tk["dur"], []
        if breathe > 0 and len(per) > 1:
            cuts = breathe_plan([(s["id"], ws[0]["s"] - start, ws[-1]["e"] - start) for s, ws in per], breathe)
        if cuts:
            src = os.path.splitext(tk["src"])[0] + ".paced.mp3"
            write_paced(os.path.join(work, tk["src"]), os.path.join(work, src), cuts)
            dur = round(C.media_duration(os.path.join(work, src)), 3)
            C.info(f"  {tk['id']}: chèn {len(cuts)} khoảng lặng (+{sum(p for _, p in cuts):.2f}s) → {src}")
            for _, ws in per:
                for w in ws:
                    w["s"] = round(start + shift_for(w["s"] - start, cuts), 3)
                    w["e"] = round(start + shift_for(w["e"] - start, cuts), 3)
        tracks.append({"src": src, "start": round(start, 3), "dur": dur,
                       "text": " ".join(s["text"] for s in by_take.get(tk["id"], []))})
        for s, ws in per:
            for w in ws:
                w["sec"] = s["id"]
            words += ws
            secs.append({"id": s["id"], "take": tk["id"], "src": src, "start": ws[0]["s"], "end": ws[-1]["e"],
                         "dur": round(ws[-1]["e"] - ws[0]["s"], 3), "text": s["text"]})
        t = start + dur + gap
    return secs, words, tracks, round(tracks[-1]["start"] + tracks[-1]["dur"], 3)


def main():
    ap = argparse.ArgumentParser(description="Nối các phần lời dẫn, dựng mốc chữ tuyệt đối → timeline.json")
    ap.add_argument("--work", required=True, help="thư mục làm việc work/<slug>")
    ap.add_argument("--gap", type=float, default=0.3, help="khoảng nghỉ giữa các phần (giây, 0.3)")
    ap.add_argument("--lead", type=float, default=0.3, help="giây bắt đầu phần đầu tiên (0.3)")
    ap.add_argument("--starts", default="", help='ép mốc bắt đầu: "s2=3.8,s3=12.7"')
    ap.add_argument("--snap-beats", action="store_true", help="đẩy mốc mỗi phần tới phách kế tiếp (cần beats.json)")
    ap.add_argument("--breathe", type=float, default=0.0,
                    help="lời một lượt: khoảng lặng tối thiểu giữa hai đoạn (giây, vd 0.7) – chèn lặng vào file take (mặc định 0 = giữ nguyên)")
    ap.add_argument("--no-refine", action="store_true", help="giữ nguyên mốc chữ của ElevenLabs (mặc định: chỉnh đầu/cuối chữ theo tiếng thật)")
    a = ap.parse_args()

    work = C.work_dir(a.work)
    man = C.load_json(os.path.join(work, "voice", "manifest.json"), {})
    forced = {}
    for item in filter(None, a.starts.split(",")):
        k, _, v = item.partition("=")
        forced[k.strip()] = float(v)
    if man.get("mode") == "take":
        if a.snap_beats:
            C.info("  (--snap-beats bỏ qua: lời đọc liền một lượt, không dời từng phần – VO-05; cắt hình theo phách thay vì dời lời)")
        bad = [k for k in forced if k not in {t["id"] for t in man["takes"]}]
        if bad:
            C.die(f"--starts {bad}: lời đọc liền một lượt chỉ dời được cả take ({', '.join(t['id'] for t in man['takes'])})")
        out_secs, words, tracks, vend = place_takes(work, man, a.lead, a.gap, forced, not a.no_refine, a.breathe)
        return save(work, out_secs, words, tracks, vend)
    secs = voice_sections(work)
    beats = C.load_json(os.path.join(work, "beats.json"))["beatsVideo"] if a.snap_beats else None

    t, out_secs, words = a.lead, [], []
    for s in secs:
        start = forced.get(s["id"], t)
        if beats and s["id"] not in forced:
            start = next((b for b in beats if b >= start - 1e-3), start)
        al = C.load_json(os.path.join(work, s["align"]))
        ws = C.words_from_alignment(al, start)
        if words and ws and ws[0]["s"] < words[-1]["e"]:
            C.info(f"  CẢNH BÁO: {s['id']} chồng lên phần trước ({ws[0]['s']:.2f} < {words[-1]['e']:.2f})")
        for w in ws:
            w["sec"] = s["id"]
        words += ws
        out_secs.append({"id": s["id"], "src": s["src"], "start": round(start, 3), "dur": s["dur"],
                         "end": round(start + s["dur"], 3), "text": s.get("text") or " ".join(w["w"] for w in ws)})
        t = start + s["dur"] + a.gap

    tracks = [{"src": s["src"], "start": s["start"], "dur": s["dur"], "text": s["text"]} for s in out_secs]
    return save(work, out_secs, words, tracks, out_secs[-1]["end"])


def save(work, out_secs, words, tracks, vend):
    tl_path = os.path.join(work, "timeline.json")
    old = C.load_json(tl_path, {})
    tl = {"version": 1, "voice": out_secs, "audioVoice": tracks, "words": words, "voiceEnd": vend,
          "captionGroups": []}
    if old.get("captionGroups") and [w["w"] for w in old.get("words", [])] == [w["w"] for w in words]:
        # chữ không đổi → giữ cách ngắt cũ, chỉ dời mốc
        tl["captionGroups"] = []
        for g in old["captionGroups"]:
            i0, i1 = g["i"]
            tl["captionGroups"].append({**g, "s": words[i0]["s"], "e": words[i1 - 1]["e"]})
    elif old.get("captionGroups"):
        C.info("  chữ đã đổi → xóa captionGroups cũ, chạy lại captions.py")
    for k in ("beats",):
        if k in old:
            tl[k] = old[k]
    C.save_json(tl_path, tl)
    C.info(f"xong: {len(words)} chữ, {len(tracks)} file tiếng (plan.audio.voice = timeline.audioVoice), "
           f"lời dẫn kết thúc {tl['voiceEnd']:.2f}s → {tl_path}")
    for s in out_secs:
        C.info(f"  {s['id']}: {s['start']:7.3f} → {s['end']:7.3f}  ({s['dur']:.2f}s)")


if __name__ == "__main__":
    main()
