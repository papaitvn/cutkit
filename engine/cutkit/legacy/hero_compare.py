"""hero_compare – video so sánh "không có / có Cutkit" cho thanh kéo ở trang chủ trang tài liệu.

Nguồn: demo-assets/stock/*.mp4 – cảnh quay công trường CÓ GIẤY PHÉP (CC0 / CC BY 4.0, Wikimedia Commons; ghi công đầy đủ
trong demo-assets/stock/LICENSES.md). Không dùng cảnh/logo/chữ của khách (RULES #7).

Cùng một bộ cảnh, cùng điểm cắt, cùng độ dài, cùng khung 1080x1920 @30 fps:
  before.mp4        KHÔNG có Cutkit: cảnh thô cắt thẳng nối nhau – không chỉnh màu, không chữ, không chuyển động máy.
  after__<lang>.mp4 CÓ Cutkit: plan.json thật dựng bằng mẫu doc-concrete-short + brands/_demo (câu mở, tiêu đề phần,
                    phụ đề, chỉnh màu, máy đẩy chậm, chuyển cảnh, khung kết). en + vi (RULES #8; chữ ở catalog/demo-text.json hero.*).
Kết quả: catalog/hero/ (+ ảnh .jpg cùng tên). Trang tài liệu liên kết vào public/media/hero.

  .venv/bin/python -I scripts/hero_compare.py [--lang en|vi|all] [--force]
"""
import argparse
import os
import subprocess
import sys

from cutkit.core import dvcommon as C  # noqa: E402
from cutkit.legacy import demo as D  # noqa: E402

STOCK = os.path.join(C.ROOT, "demo-assets", "stock")
OUT = os.path.join(C.ROOT, "catalog", "hero")
BUILD = os.path.join(C.ROOT, "catalog", ".build", "hero")
FPS, W, H = 30, 1080, 1920
TOTAL = 15.4
# (tên file nguồn 1920x1080, vị trí cắt dọc x trong khung nguồn, bắt đầu, độ dài, chuyển động, chuyển cảnh vào)
SHOTS = [
    ("site-wide", 560, 0.0, 3.0, "in", "cut"),
    ("welding", 700, 3.0, 2.0, "in", "cut"),
    ("trench", 400, 5.0, 2.0, "in", "blur"),
    ("scaffold", 620, 7.0, 2.0, "out", "cut"),
    ("pipes", 600, 9.0, 6.4, "in", "dip"),   # bản "không có" chạy cảnh này tới hết; bản "có" chuyển sang khung kết ở 11.0
]
END_AT = 11.0


def vertical(name, x, dur, out):
    """Cắt dọc 9:16 (608x1080 → 1080x1920) đúng một cách cho cả hai bản."""
    C.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", os.path.join(STOCK, f"{name}.mp4"), "-t", f"{dur:.3f}",
           "-vf", f"crop=608:1080:{x}:0,scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p", "-an",
           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-g", str(FPS), out])


def poster(mp4, jpg, t):
    C.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", mp4, "-frames:v", "1",
           "-vf", "scale=720:-2", "-q:v", "3", jpg])


def final(src, out):
    """Bản giao: đúng TOTAL giây, 30 fps, 1080x1920, H.264 yuv420p faststart, không tiếng – hai bên khớp từng khung."""
    C.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-an",
           "-vf", f"fps={FPS},scale={W}:{H},setsar=1,tpad=stop_mode=clone:stop_duration=1,trim=duration={TOTAL},format=yuv420p",
           "-frames:v", str(round(TOTAL * FPS)), "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-g", str(FPS),
           "-movflags", "+faststart", out])


def shots_dir():
    d = os.path.join(BUILD, "shots")
    os.makedirs(d, exist_ok=True)
    paths = []
    for name, x, st, dur, *_ in SHOTS:
        p = os.path.join(d, f"{name}.mp4")
        if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(os.path.join(STOCK, f"{name}.mp4")):
            vertical(name, x, dur + 0.6, p)
        paths.append(p)
    return paths


def make_before(paths, force):
    out = os.path.join(OUT, "before.mp4")
    if os.path.exists(out) and not force:
        return out
    lst = os.path.join(BUILD, "before.txt")
    with open(lst, "w") as f:
        for p, (_, _, st, dur, *_) in zip(paths, SHOTS):
            f.write(f"file '{p}'\ninpoint 0\noutpoint {dur:.3f}\n")
    tmp = os.path.join(BUILD, "before_raw.mp4")
    C.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
           "-vf", f"fps={FPS}", "-c:v", "libx264", "-crf", "16", "-an", tmp])
    final(tmp, out)
    poster(out, out[:-4] + ".jpg", 1.2)
    return out


def make_plan(lang, paths, work):
    t = lambda k: D.T(lang, k)  # noqa: E731
    w1, g1 = D.speech({"start": 3.25, "groups": t("hero.s1")})
    w2, g2 = D.speech({"start": 7.35, "groups": t("hero.s2")})
    shots = []
    for p, (name, _, st, dur, move, tin) in zip(paths, SHOTS):
        dur = min(dur, END_AT - st)
        shots.append({"id": name, "src": os.path.relpath(p, work), "start": st, "dur": round(dur, 3), "move": move,
                      "transitionIn": tin, "keepAudio": False})
    return {
        "version": 1, "slug": f"hero__{lang}", "engine": "remotion", "template": "doc-concrete-short",
        "format": {"w": W, "h": H, "fps": FPS}, "duration": TOTAL, "brand": D.BRAND_REL[lang],
        "audio": {"voice": [], "music": None, "sfx": []},
        "words": w1 + w2, "captionGroups": g1 + g2,
        "sections": [],
        "shots": shots,
        "overlays": [
            {"type": "hook", "start": 0, "dur": 3.0, "props": {"lines": [t("hero.l1"), t("hero.l2")]}},
            {"type": "title", "start": 3.0, "dur": 4.0, "props": {"num": "01", "text": t("hero.title"), "sub": t("hero.sub")}},
            {"type": "endcard", "start": END_AT, "dur": round(TOTAL - END_AT, 3), "props": {"transitionIn": "dip"}},
        ],
        "_demo": {"component": "hero-compare", "lang": lang, "note": "so sánh trang chủ – sinh bởi scripts/hero_compare.py, đừng sửa tay"},
    }


def make_after(lang, paths, force):
    out = os.path.join(OUT, f"after__{lang}.mp4")
    work = os.path.join(BUILD, lang)
    os.makedirs(work, exist_ok=True)
    plan = make_plan(lang, paths, work)
    pp = os.path.join(work, "plan.json")
    C.save_json(pp, plan)
    if os.path.exists(out) and not force:
        return out
    tmp = os.path.join(work, "render.mp4")
    with open(os.path.join(work, "render.log"), "w") as lf:
        r = subprocess.run(["node", os.path.join(C.ROOT, "templates", "doc-concrete-short", "render.mjs"), pp, tmp, "--no-bgm"],
                           cwd=C.ROOT, stdout=lf, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        C.die(f"render lỗi – xem {os.path.join(work, 'render.log')}")
    final(tmp, out)
    poster(out, out[:-4] + ".jpg", 1.2)
    return out


def main():
    ap = argparse.ArgumentParser(description="Dựng video so sánh không có / có Cutkit cho thanh kéo ở trang chủ (cảnh quay có giấy phép)")
    ap.add_argument("--lang", choices=[*D.LANGS, "all"], default="all", help="ngôn ngữ chữ bản 'có Cutkit' (mặc định all)")
    ap.add_argument("--force", action="store_true", help="dựng lại dù đã có")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    paths = shots_dir()
    C.info(make_before(paths, a.force))
    for lang in (D.LANGS if a.lang == "all" else (a.lang,)):
        C.info(make_after(lang, paths, a.force))
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".mp4"):
            C.info(f"  {f}  {D.probe_video(os.path.join(OUT, f))}")


if __name__ == "__main__":
    main()
