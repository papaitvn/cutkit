"""talk – video NGƯỜI NÓI TRƯỚC CAMERA cho phim dựng theo phong cách (look-hf): chép lời clip ngay trên máy, rồi đổi mốc từng chữ
của clip thành mốc trên phim theo các đoạn tiếng đã chọn (film.json › voice).

  talk.py transcribe <clip> [--lang en|vi]            chép lời + mốc từng chữ bằng whisper chạy trên máy (không gửi đi đâu)
                                                      → <clip>.words.json  [{w, s, e}] theo giây của CLIP
  talk.py show <clip>                                 in lời kèm giây + các chỗ clip đổi cảnh (để chọn đoạn người nói đứng trước máy)
  talk.py words --work <video>                        đọc film.json › voice [{src, from, start, dur}] + <src>.words.json
                                                      → ghi plan.json › words theo giây của PHIM (và duration nếu chưa có)

Cách làm một phim người nói (xem looks/README.md › «Người nói trước camera»):
  1. transcribe → show: chọn các đoạn người nói đứng trước máy, cắt ở ranh giới câu.
  2. viết film.json: `voice` = các đoạn tiếng nối nhau trên phim; `scenes` = cảnh `nguoi-noi` cho đoạn có mặt người, cảnh khác của
     phong cách (chữ chiếm khung, so sánh…) cho đoạn chỉ còn tiếng; `media[].from` = giây trong clip ứng với `start` của cảnh.
  3. talk.py words → film_check.py → chụp khung và NHÌN.
"""
import argparse
import json
import os
import re
import subprocess
import sys

from cutkit.core import dvcommon as C  # noqa: E402

HF_BIN = os.path.join(C.ROOT, "node_modules", ".bin", "hyperframes")


def words_path(clip):
    return clip + ".words.json"


def cmd_transcribe(a):
    clip = os.path.abspath(a.clip)
    if not os.path.exists(clip):
        C.die(f"không thấy {a.clip}")
    model = ["--model", "small.en"] if a.lang == "en" else ["--model", "small", "--language", a.lang]
    r = subprocess.run([HF_BIN, "transcribe", clip, *model, "--json"], cwd=os.path.dirname(clip), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    tp = None
    for line in r.stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        tp = d.get("transcriptPath") or tp
    if r.returncode != 0 or not tp or not os.path.exists(tp):
        C.die(f"chép lời thất bại:\n{r.stdout[-1200:]}")
    raw = C.load_json(tp)
    raw = raw if isinstance(raw, list) else raw.get("words", [])
    words = [{"w": str(x.get("text", "")).strip(), "s": round(float(x["start"]), 3), "e": round(float(x["end"]), 3)} for x in raw
             if str(x.get("text", "")).strip() and not re.fullmatch(r"[♪�\W]+", str(x.get("text", "")).strip())]
    C.save_json(words_path(clip), words)
    C.info(f"{len(words)} chữ → {words_path(clip)}")
    C.info("Mốc của whisper lệch được ±0,2 s – nghe lại chỗ định cắt; lời chép sai thì sửa thẳng trong tệp .words.json.")


def scene_cuts(clip):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", clip, "-vf", "select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return [round(float(x), 2) for x in re.findall(r"pts_time:([0-9.]+)", r.stdout)]


def cmd_show(a):
    clip = os.path.abspath(a.clip)
    wp = words_path(clip)
    if not os.path.exists(wp):
        C.die(f"chưa có {wp} – chạy talk.py transcribe trước")
    words = C.load_json(wp)
    cuts = scene_cuts(clip)
    print(f"Clip dài {C.media_duration(clip):.2f}s · đổi cảnh ở: {', '.join(f'{c:.2f}' for c in cuts) or '—'}")
    line, t0 = [], None
    for w in words:
        if t0 is None:
            t0 = w["s"]
        line.append(w["w"])
        if w["w"][-1:] in ".?!…":
            print(f"  {t0:6.2f}–{w['e']:6.2f}  {' '.join(line)}")
            line, t0 = [], None
    if line:
        print(f"  {t0:6.2f}–{words[-1]['e']:6.2f}  {' '.join(line)}")
    print("Xem tờ khung hình của clip để biết đoạn nào người nói đứng trước máy (ingest/sheet_*.jpg hoặc ffmpeg fps=1 tile).")


def remap(film, work):
    """film.json › voice + <src>.words.json → mốc từng chữ theo giây của phim."""
    out, cache = [], {}
    for v in sorted(film.get("voice") or [], key=lambda x: float(x.get("start", 0))):
        src = C.resolve(work, v["src"])
        if src not in cache:
            wp = words_path(src)
            if not os.path.exists(wp):
                C.die(f"chưa có {wp} – chạy talk.py transcribe {v['src']}")
            cache[src] = C.load_json(wp)
        t0, st, d = float(v.get("from", 0)), float(v.get("start", 0)), float(v["dur"])
        for w in cache[src]:
            mid = (w["s"] + w["e"]) / 2
            if t0 <= mid < t0 + d:
                out.append({"w": w["w"], "s": round(max(st, st + w["s"] - t0), 3), "e": round(min(st + d, st + w["e"] - t0), 3)})
    return out


def cmd_words(a):
    work = os.path.abspath(a.work)
    plan = C.load_json(os.path.join(work, "plan.json"))
    fp = plan.get("film") or "film.json"
    film = C.load_json(fp if os.path.isabs(fp) else os.path.join(work, fp))
    if not film.get("voice"):
        C.die("film.json chưa có `voice` (các đoạn tiếng gốc của clip)")
    plan["words"] = remap(film, work)
    C.save_json(os.path.join(work, "plan.json"), plan)
    C.info(f"{len(plan['words'])} chữ theo giây của phim → plan.json › words")
    for v in sorted(film["voice"], key=lambda x: float(x.get("start", 0))):
        st, d = float(v.get("start", 0)), float(v["dur"])
        said = " ".join(w["w"] for w in plan["words"] if st <= w["s"] < st + d)
        C.info(f"  phim {st:5.2f}–{st + d:5.2f}  (clip từ {float(v.get('from', 0)):.2f})  {said}")


def main():
    ap = argparse.ArgumentParser(description="Video người nói trước camera: chép lời trên máy, mốc chữ theo giây của phim")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("transcribe")
    p.add_argument("clip")
    p.add_argument("--lang", default="vi", help="vi (mặc định) | en | mã ngôn ngữ khác")
    p.set_defaults(fn=cmd_transcribe)
    p = sub.add_parser("show")
    p.add_argument("clip")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("words")
    p.add_argument("--work", required=True)
    p.set_defaults(fn=cmd_words)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
