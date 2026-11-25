"""beats – đo nhịp nhạc (BPM) và pha phách bằng numpy (độ biến thiên phổ + tự tương quan) → work/<slug>/beats.json.

Kết quả: bpm, period (giây/phách), offset (phách mạnh đầu tiên sau khi nhạc vào – nên cắt bỏ đoạn đầu nhạc đúng
offset này để phách rơi vào 0, period, 2·period…), beats (mốc phách tuyệt đối trong FILE NHẠC, từ offset),
beatsVideo (mốc phách trên video khi nhạc đã cắt offset, bắt đầu 0) và bars (phách đầu ô nhịp 4/4, ước lượng).

Ví dụ:
  .venv/bin/python -I scripts/beats.py ../tam/nhac.mp3 --work work/dc
"""
import argparse
import os
import shutil
import subprocess
import sys

from cutkit.core import dvcommon as C  # noqa: E402

import numpy as np  # noqa: E402

SR, HOP, NFFT = 22050, 256, 2048


def load(path, max_sec):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path, "-t", str(max_sec), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def onset_env(x):
    n = 1 + (len(x) - NFFT) // HOP
    if n < 10:
        C.die("nhạc quá ngắn")
    win = np.hanning(NFFT).astype(np.float32)
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    S = np.abs(np.fft.rfft(x[idx] * win, axis=1))
    S = np.log1p(100 * S)
    flux = np.maximum(0, np.diff(S, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    # bỏ xu hướng chậm, chuẩn hóa
    k = int(SR / HOP * 0.5)
    trend = np.convolve(flux, np.ones(k) / k, mode="same")
    env = np.maximum(0, flux - trend)
    env /= (env.std() + 1e-9)
    rms = np.sqrt((x[idx] ** 2).mean(axis=1))
    return env, rms


def tempo(env, lo, hi):
    fr = SR / HOP
    e = env - env.mean()
    ac = np.correlate(e, e, mode="full")[len(e) - 1:]
    ac /= ac[0] + 1e-9
    best = None
    for bpm in np.arange(lo, hi + 1e-9, 0.05):
        lag = 60.0 / bpm * fr
        # cộng đỉnh ở 1, 2, 4 lần chu kỳ (nội suy) để tránh nhầm nửa/gấp đôi
        sc = 0.0
        for m, wgt in ((1, 1.0), (2, 0.5), (4, 0.25)):
            L = lag * m
            i = int(L)
            if i + 1 < len(ac):
                sc += wgt * (ac[i] * (1 - (L - i)) + ac[i + 1] * (L - i))
        sc *= np.exp(-0.5 * (np.log2(bpm / 120.0) / 1.0) ** 2)   # ưu tiên nhẹ quanh 120
        if best is None or sc > best[1]:
            best = (bpm, sc)
    return best[0]


def phase(env, period_fr):
    """Chọn pha (khung) làm tổng onset tại các phách lớn nhất (lấy mẫu nội suy)."""
    n = len(env)
    t = np.arange(n)
    best = None
    for ph in np.arange(0, period_fr, 0.25):
        pos = np.arange(ph, n - 1, period_fr)
        i = pos.astype(int)
        f = pos - i
        sc = (env[i] * (1 - f) + env[i + 1] * f).mean()
        if best is None or sc > best[1]:
            best = (ph, sc)
    del t
    return best[0]


def main():
    ap = argparse.ArgumentParser(description="Đo BPM + pha phách nhạc → beats.json")
    ap.add_argument("music", help="file nhạc (mp3/wav/m4a…)")
    ap.add_argument("--work", required=True, help="thư mục làm việc work/<slug>")
    ap.add_argument("--min-bpm", type=float, default=70)
    ap.add_argument("--max-bpm", type=float, default=180)
    ap.add_argument("--bpm", type=float, default=None, help="ép BPM đã biết, chỉ đo pha")
    ap.add_argument("--max-sec", type=float, default=240, help="chỉ phân tích N giây đầu (240)")
    ap.add_argument("--copy", action="store_true", help="chép nhạc vào work/<slug>/music<ext> để plan tham chiếu")
    a = ap.parse_args()

    x = load(a.music, a.max_sec)
    env, rms = onset_env(x)
    fr = SR / HOP
    bpm = a.bpm or tempo(env, a.min_bpm, a.max_bpm)
    period = 60.0 / bpm
    # tinh chỉnh BPM: quanh ước lượng tự tương quan, chọn BPM có lược phách khớp onset tốt nhất
    if not a.bpm:
        cand = []
        for b in np.arange(bpm - 1.5, bpm + 1.5001, 0.02):
            p_fr = 60.0 / b * fr
            ph_b = phase(env, p_fr)
            pos = np.arange(ph_b, len(env) - 1, p_fr)
            cand.append((float(env[pos.astype(int)].mean()), b))
        bpm = max(cand)[1]
        if abs(bpm - round(bpm)) < 0.15:
            bpm = float(round(bpm))
        period = 60.0 / bpm
    # khung t phủ mẫu [t·HOP, t·HOP+NFFT] → onset nằm ở tâm khung: cộng NFFT/2
    ph = (phase(env, period * fr) / fr + NFFT / 2 / SR) % period   # giây, trong [0, period)
    # nhạc bắt đầu thật (vượt -45 dB so với đỉnh) → phách đầu tiên từ đó
    db = 20 * np.log10(rms + 1e-9)
    on = np.argmax(db > db.max() - 45) / fr
    k0 = int(np.ceil((on - ph) / period - 1e-6))
    first = ph + max(0, k0) * period
    # phách đầu ô nhịp: trong 4 vị trí, vị trí có tổng onset lớn nhất
    beats_all = np.arange(first, len(x) / SR, period)
    sums = []
    for j in range(4):
        b = beats_all[j::4]
        sums.append(float(np.mean([env[min(len(env) - 1, int(round(t * fr)))] for t in b])) if len(b) else 0)
    down = int(np.argmax(sums))
    offset = float(beats_all[down]) if len(beats_all) > down else first
    beats = [round(float(t), 3) for t in beats_all if t >= offset - 1e-6]
    out = {"music": os.path.abspath(a.music), "bpm": round(float(bpm), 2), "period": round(period, 4),
           "offset": round(offset, 3), "firstBeat": round(float(first), 3), "phase": round(float(ph), 3),
           "beats": beats, "beatsVideo": [round(t - offset, 3) for t in beats],
           "bars": [round(t - offset, 3) for t in beats[::4]], "musicStart": round(float(on), 3),
           "note": "Dùng plan.audio.music.offset = offset: phách rơi vào 0, period, 2·period… trên video."}
    work = C.work_dir(a.work)
    if a.copy:
        dst = os.path.join(work, "music" + os.path.splitext(a.music)[1].lower())
        shutil.copyfile(a.music, dst)
        out["copiedTo"] = os.path.relpath(dst, work)
    C.save_json(os.path.join(work, "beats.json"), out)
    C.info(f"BPM {out['bpm']}  phách {out['period']}s  offset {out['offset']}s (phách đầu tiên {out['firstBeat']}s, nhạc vào {out['musicStart']}s)"
           f"  → {os.path.join(work, 'beats.json')}")


if __name__ == "__main__":
    main()
