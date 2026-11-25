"""cut – cắt các cảnh trong plan.json còn thiếu file `src` từ clip gốc (`clip` + `in`).

Mỗi cảnh: phóng/cắt phủ kín khung `format` (cover), đổi fps, `-an -c:v libx264 -crf 18 -g <fps> -pix_fmt yuv420p`.
Cảnh có transitionIn "wipe" được cắt dư 0.5 s (vì cảnh bắt đầu sớm 0.5 s để quét mở); ck-* / hf-* cắt dư 1.4 s (cửa sổ dài nhất).
Nếu đoạn gốc còn lại ngắn hơn cần → làm chậm bằng setpts cho vừa (có báo).
Cảnh keepAudio giữ tiếng (AAC). Cảnh không có `src` sẽ được đặt src = shots/<id>.mp4 và ghi lại vào plan.
`crop: [x%, y%]` (như object-position) chọn phần nào của clip gốc nằm trong khung khi tỉ lệ khác nhau – vd. clip ngang
trong khung dọc: [15, 50] lấy phần bên trái, [85, 50] phần bên phải; mặc định giữa [50, 50]. Một clip ngang cho được hai
khung dọc khác hẳn nhau.
Cảnh được overlay `stack` (props.shots) hoặc `hf-compare` (before/after) dùng lại được cắt đủ dài cho cả overlay đó
(srcIn/beforeIn… + thời lượng overlay), không chỉ cho `dur` của chính cảnh – nếu không dải hình đứng khung giữa chừng.

Ví dụ:
  .venv/bin/python -I scripts/cut.py --work work/dc --plan work/dc/plan.json
"""
import argparse
import os
import sys

from cutkit.core import dvcommon as C  # noqa: E402

WIPE_PRE = 0.5


def clip_path(work, clip, clips):
    if clip in clips:
        return clips[clip]["path"], clips[clip].get("duration")
    p = C.resolve(work, clip)
    if os.path.exists(p):
        return p, C.media_duration(p)
    C.die(f"không tìm thấy clip «{clip}» (không có trong ingest/clips.json và không phải đường dẫn)")


def atempo_chain(f):
    """Hệ số tốc độ âm thanh (f<1 là chậm) → chuỗi atempo (mỗi khâu 0.5–2)."""
    parts = []
    while f < 0.5:
        parts.append(0.5)
        f /= 0.5
    parts.append(f)
    return ",".join(f"atempo={p:.5f}" for p in parts)


def out_frames(need, fps):
    """Số khung của file cảnh: làm tròn + 1 khung dự phòng (FTG-01). Mốc cảnh trong plan ghi 3 chữ số thập phân nên
    thường lệch lưới khung vài phần mười mili-giây (5.867 > 176/30); thiếu đúng 1 khung là trình dựng hiện một khung
    đen ở đường nối. Khung thừa (bản sao khung cuối – tpad) bị host cắt bỏ nên vô hại."""
    return int(round(need * fps)) + 1

# ---------------------------------------------------------------- ảnh tĩnh → cảnh phủ khung có máy quay (still_fx)
# Chuyển động máy của cảnh được «nướng» vào hình với hành trình thật (6–14 %), lấy tâm khung từ shots[].crop [x%, y%].
STILL_MOVES = {
    "in": lambda x, y: ((x, y, 1.0), (x, y, 1.10), "inout"),
    "auto": lambda x, y: ((x, y, 1.0), (x, y, 1.10), "inout"),
    "out": lambda x, y: ((x, y, 1.12), (x, y, 1.0), "inout"),
    "still": lambda x, y: ((x, y, 1.0), (x, y, 1.035), "linear"),
    "punch": lambda x, y: ((x, y, 1.0), (x, y, 1.16), "out"),
    "push-in-hold": lambda x, y: ((x, y, 1.0), (x, y, 1.14), "out"),
    "push-left": lambda x, y: ((x + 0.07, y, 1.05), (x - 0.07, y, 1.09), "inout"),
    "push-right": lambda x, y: ((x - 0.07, y, 1.05), (x + 0.07, y, 1.09), "inout"),
    "tilt-up": lambda x, y: ((x, y + 0.06, 1.05), (x, y - 0.05, 1.10), "inout"),
    "drift": lambda x, y: ((x - 0.035, y, 1.02), (x + 0.035, y, 1.06), "inout"),
}


def subject_pop(work):
    """choices.json → effects.subjectPop: "on" | "soft" | "off" (mặc định off – chỉ bật khi người dùng chọn)."""
    ch = C.load_json(os.path.join(work, "choices.json"), {}) if os.path.exists(os.path.join(work, "choices.json")) else {}
    return ((ch.get("effects") or {}).get("subjectPop")) or "off"


def photo_choices(work):
    """choices.json → effects cho cảnh ảnh (STO-06): photoLayout cover|stack|panel, photoLight sweep|sparks|none."""
    ch = C.load_json(os.path.join(work, "choices.json"), {}) if os.path.exists(os.path.join(work, "choices.json")) else {}
    eff = ch.get("effects") or {}
    return {"photoLayout": eff.get("photoLayout") or "cover", "photoLight": eff.get("photoLight")}


LIGHT = {"sweep": {"sweep": {"at": 0.5, "dur": 1.4, "angle": 24, "amount": 0.25}},
         "sparks": {"sparks": {"emit": [[0.15, 0.95], [0.5, 0.97], [0.85, 0.95]], "rate": 60, "speed": 0.6, "spread": 0.3, "life": 1.0,
                               "color": "#ffe9b0"}}}


def photo_fx(spec, k_still, fx, colors, next_srcs):
    """Áp lựa chọn ảnh của người dùng lên đặc tả still_fx (trước khi `shots[].still` ghi đè): ánh sáng ở xen kẽ các cảnh ảnh
    (cảnh 1, 3, 5… – không phải cảnh nào cũng lóe), bố cục «panel» cho mọi cảnh ảnh, «stack» cứ 3 cảnh ảnh một lần (ảnh này +
    2 ảnh kế tiếp)."""
    light = fx.get("photoLight")
    if light in LIGHT and k_still % 2 == 0:
        spec.update(LIGHT[light])
    lay = fx.get("photoLayout")
    if lay == "panel":
        spec.update(layout="panel", panel={"top": 0.62, "color": colors.get("dark", "#14181d"), "line": colors.get("secondary", "#c8a45a")})
    elif lay == "stack" and k_still % 3 == 1 and len(next_srcs) >= 1:
        f, t = spec["from"], spec["to"]
        panes = [{"src": spec["src"], "cropBottom": spec.get("cropBottom", 0), "from": f, "to": t}] + [
            {"src": x, "cropBottom": "auto", "from": {"cx": 0.45, "cy": 0.5, "z": 1.0}, "to": {"cx": 0.55, "cy": 0.5, "z": 1.08}} for x in next_srcs[:2]]
        spec.update(layout="stack", panes=panes, gutter=8, gutterColor=colors.get("secondary", "#c8a45a"))
    return spec


def still_cutout(work, clip_id, src):
    """Ảnh tách nền cho 2.5D (work/cut/<clip>.png) – tạo bằng `hyperframes remove-background` nếu chưa có; lỗi → None."""
    import subprocess
    out = os.path.join(work, "cut", f"{clip_id}.png")
    if os.path.exists(out):
        return out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run(["nice", "-n", "15", "npx", "hyperframes", "remove-background", src, "-o", out], cwd=C.ROOT,
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out):
        C.info(f"  ! không tách được nền {os.path.basename(src)} – cảnh này không dùng 2.5D")
        return None
    return out


def still_spec(s, clip, need, W, H, fps, work, pop="off"):
    """Đặc tả still_fx cho một cảnh lấy từ ảnh tĩnh. `shots[].still` (nếu có) ghi đè từng khóa (from/to/sweep/sparks/layout…)."""
    st = clip.get("still") or {}
    key = st.get("key") or {}
    cx, cy = [float(v) / 100.0 for v in (s.get("crop") or [50, 48])[:2]]
    mv = s.get("move") or "auto"
    name = (s.get("push") or {}).get("preset") if mv == "hf-push" and isinstance(s.get("push"), dict) else mv
    baked = name in STILL_MOVES
    f, t, ease = STILL_MOVES[name if baked else "still"](cx, cy)
    spec = {"dur": round(need + 0.5, 2), "w": W, "h": H, "fps": fps, "src": key.get("src") or clip.get("path"),
            "cropBottom": "auto" if str(key.get("crop", "0")) not in ("0", "0.0", "") else 0,
            "from": dict(zip(("cx", "cy", "z"), f)), "to": dict(zip(("cx", "cy", "z"), t)), "ease": ease, "moveDur": round(need, 2)}
    if pop in ("on", "soft") and key.get("src"):
        cut = still_cutout(work, s["clip"], key["src"])
        if cut:
            spec.update(cut=cut, par=0.35 if pop == "on" else 0.18, bgBlur=2.5 if pop == "on" else 1.0)
    spec.update(s.get("still") or {})
    return spec, baked


def crop_expr(s, W, H):
    """Bộ lọc crop phủ kín khung theo `crop: [x%, y%]` của cảnh (mặc định giữa)."""
    c = s.get("crop")
    if not (isinstance(c, (list, tuple)) and len(c) == 2):
        return f"crop={W}:{H}"
    x, y = (min(100.0, max(0.0, float(v))) / 100 for v in c)
    return f"crop={W}:{H}:(iw-{W})*{x:.4f}:(ih-{H})*{y:.4f}"


def overlay_needs(plan):
    """{id cảnh: số giây file cần có} cho cảnh được overlay phủ kín khung phát lại (stack, hf-compare) –
    các overlay này phát file của cảnh từ srcIn trong suốt thời lượng overlay, có thể dài hơn `dur` của cảnh."""
    need = {}
    for o in plan.get("overlays", []) or []:
        p, d = o.get("props") or {}, float(o.get("dur", 0) or 0)
        if o.get("type") == "stack":
            ins = list(p.get("srcIn") or [])
            for i, sid in enumerate(list(p.get("shots") or [])[:3]):
                need[sid] = max(need.get(sid, 0.0), (float(ins[i]) if i < len(ins) else 0.0) + d)
        elif o.get("type") == "hf-compare":
            for k in ("before", "after"):
                if p.get(k):
                    need[p[k]] = max(need.get(p[k], 0.0), float(p.get(k + "In", 0) or 0) + d)
    return need


def main():
    ap = argparse.ArgumentParser(description="Cắt các cảnh còn thiếu trong plan.json từ clip gốc")
    ap.add_argument("--plan", required=True, help="plan.json")
    ap.add_argument("--work", help="thư mục làm việc (mặc định: thư mục chứa plan.json)")
    ap.add_argument("--force", action="store_true", help="cắt lại kể cả cảnh đã có file")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--no-still-fx", action="store_true", help="ảnh tĩnh: cắt từ clip tĩnh của ingest như cũ (không dùng still_fx)")
    a = ap.parse_args()

    plan, pw = C.plan_paths(a.plan)
    work = C.work_dir(a.work) if a.work else pw
    fmt = plan.get("format") or {}
    W, H, fps = int(fmt.get("w", 1080)), int(fmt.get("h", 1920)), int(round(fmt.get("fps", 30)))
    clips = {c["id"]: c for c in C.load_json(os.path.join(work, "ingest", "clips.json"), {"clips": []}).get("clips", [])}
    changed, n_cut, slowed = False, 0, []
    pop = subject_pop(work)
    pfx = photo_choices(work)
    bj = C.home_path(plan["brand"]) if plan.get("brand") else os.path.join(work, "brand", "brand.json")
    colors = (C.load_json(bj, {}) if os.path.exists(bj) else {}).get("colors") or {}
    still_srcs = []
    for x in plan.get("shots", []):
        c = clips.get(x.get("clip")) or {}
        src_x = ((c.get("still") or {}).get("key") or {}).get("src") or c.get("path")
        if c.get("still") and src_x and src_x not in still_srcs:
            still_srcs.append(src_x)
    still_ids = [x["id"] for x in plan.get("shots", []) if (clips.get(x.get("clip")) or {}).get("still")]
    ov_need = overlay_needs(plan)
    n_all = len(plan.get("shots", []))
    for k_shot, s in enumerate(plan.get("shots", [])):
        C.status(work, "cut", label="Đang cắt và dựng từng cảnh", percent=100.0 * k_shot / max(1, n_all), frame=k_shot, frames=n_all,
                 plan=C.plan_file(a.plan))
        if not s.get("src"):
            s["src"] = f"shots/{s['id']}.mp4"
            changed = True
        out = C.resolve(work, s["src"])
        if os.path.exists(out) and not a.force:
            continue
        if not s.get("clip"):
            C.die(f"cảnh {s['id']}: chưa có file {s['src']} và không có 'clip' để cắt")
        src, sdur = clip_path(work, s["clip"], clips)
        is_still = bool((clips.get(s["clip"]) or {}).get("still")) and not a.no_still_fx
        need = float(s["dur"]) + (WIPE_PRE if s.get("transitionIn") == "wipe" and float(s.get("start", 0)) >= WIPE_PRE else 0)
        need = max(need, ov_need.get(s["id"], 0.0))
        if is_still:
            # Ảnh tĩnh: không cắt từ clip tĩnh (ảnh nhỏ trên nền nhòe) mà dựng lại từ ảnh gốc, phủ kín khung, có máy quay thật
            from cutkit.pipeline import still_fx as SFX   # noqa: E402
            k_still = still_ids.index(s["id"]) if s["id"] in still_ids else 0     # vị trí trong các cảnh ảnh (kể cả cảnh đã có file)
            spec, baked = still_spec(s, clips[s["clip"]], need, W, H, fps, work, pop)
            if pfx["photoLight"] or pfx["photoLayout"] != "cover":
                i = still_srcs.index(spec["src"]) if spec["src"] in still_srcs else -1
                nxt = [x for x in still_srcs[i + 1:] + still_srcs[:max(0, i)] if x != spec["src"]]
                spec = photo_fx(spec, k_still, pfx, colors, nxt)
                spec.update(s.get("still") or {})          # cài đặt riêng của từng cảnh vẫn thắng
            os.makedirs(os.path.dirname(out), exist_ok=True)
            SFX.render(work, spec, out)
            if s.get("stillBaked") != baked:
                s["stillBaked"] = baked          # mẫu dựng không áp thêm chuyển động lên cảnh đã nướng máy quay
                changed = True
            n_cut += 1
            continue
        t0 = float(s.get("in", 0))
        avail = max(0.0, (sdur or C.media_duration(src)) - t0)
        if avail <= 0.05:
            C.die(f"cảnh {s['id']}: in={t0}s vượt quá độ dài clip {s['clip']} ({sdur}s)")
        factor = 1.0
        if avail < need - 1e-3:
            factor = need / avail
            slowed.append((s["id"], round(avail, 2), round(need, 2), round(factor, 3)))
        vf = f"setpts={factor:.6f}*PTS," if factor != 1.0 else ""
        vf += f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,{crop_expr(s, W, H)},setsar=1,fps={fps},tpad=stop_mode=clone:stop_duration=0.5"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{min(avail, need / factor) + 0.05:.3f}",
               "-i", src, "-vf", vf, "-frames:v", str(out_frames(need, fps)), "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf),
               "-g", str(fps), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        if s.get("keepAudio"):
            af = (atempo_chain(1 / factor) + "," if factor != 1.0 else "") + f"apad=whole_dur={need:.3f},atrim=end={need:.3f}"
            cmd += ["-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        else:
            cmd += ["-an"]
        os.makedirs(os.path.dirname(out), exist_ok=True)
        C.run(cmd + [out])
        n_cut += 1
        C.info(f"  {s['id']}: {s['clip']} @{t0:.2f}s → {s['src']} ({need:.2f}s{' ×' + format(factor, '.2f') + ' chậm' if factor != 1 else ''})")
    if changed:
        C.save_json(C.plan_file(a.plan), plan)
        C.info("  đã ghi src mới vào plan.json")
    for sid, av, nd, f in slowed:
        C.info(f"  LƯU Ý: cảnh {sid} – gốc chỉ còn {av}s nhưng cần {nd}s → làm chậm ×{f}")
    C.status(work, "cut", "done", label="Đã cắt xong các cảnh", percent=100, frame=n_all, frames=n_all, plan=C.plan_file(a.plan))
    C.info(f"xong: cắt {n_cut} cảnh ({len(plan.get('shots', [])) - n_cut} cảnh đã có sẵn)")


if __name__ == "__main__":
    main()
