"""Fixes found while making the real-estate short v4 with Cutkit itself (work/_ind-real-estate-short-v4):

- cut.py: `shots[].crop` [x%, y%] chooses which part of a landscape clip fills a 9:16 frame (two framings from one clip),
  and shots replayed by a full-frame `stack` / `hf-compare` overlay are cut as long as that overlay (no frozen strips).
- validate.py: illustrative numbers on a `pin` are accepted when an on-screen «… minh họa» label covers the pin (DAT-01).
- captions: hf-captions (highlight / clip-wipe) get the same VIS-07 treatment as the default captions – one tone, a tight
  rectangular band measured on the footage, entries in contrast.json; `stack` labels are measured too, and a stack label
  that would sit right under the caption band moves to the top of its strip.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import cut as CUT  # noqa: E402
import validate as VAL  # noqa: E402

HAS_FFMPEG = shutil.which("ffmpeg") is not None


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestCutCropAndOverlayLength(unittest.TestCase):
    def test_crop_expr(self):
        self.assertEqual(CUT.crop_expr({}, 1080, 1920), "crop=1080:1920")
        self.assertEqual(CUT.crop_expr({"crop": [15, 50]}, 1080, 1920), "crop=1080:1920:(iw-1080)*0.1500:(ih-1920)*0.5000")
        self.assertIn("*1.0000", CUT.crop_expr({"crop": [140, 50]}, 1080, 1920))        # clamped to 0–100 %
        self.assertNotIn(",", CUT.crop_expr({"crop": [80, 20]}, 1080, 1920))           # safe inside an ffmpeg filter chain

    def test_overlay_needs(self):
        need = CUT.overlay_needs({"overlays": [
            {"type": "stack", "start": 10, "dur": 3.4, "props": {"shots": ["b1", "b2", "b3"], "srcIn": [0, 0.5]}},
            {"type": "hf-compare", "start": 20, "dur": 2, "props": {"before": "c1", "after": "c2", "afterIn": 1}},
            {"type": "pin", "start": 1, "dur": 3, "props": {}}]})
        self.assertEqual(need, {"b1": 3.4, "b2": 3.9, "b3": 3.4, "c1": 2.0, "c2": 3.0})

    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg missing")
    def test_cut_uses_crop_and_overlay_length(self):
        d = tempfile.mkdtemp(prefix="cutkit-cut-")
        try:
            src = os.path.join(d, "wide.mp4")
            # left half red, right half blue
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=160x90:d=4:r=30",
                            "-f", "lavfi", "-i", "color=c=blue:s=160x90:d=4:r=30", "-filter_complex", "[0][1]hstack", "-pix_fmt", "yuv420p", src],
                           check=True)
            plan = {"format": {"w": 54, "h": 96, "fps": 30},
                    "shots": [{"id": "l", "clip": src, "in": 0, "start": 0, "dur": 0.5, "crop": [0, 50]},
                              {"id": "r", "clip": src, "in": 0, "start": 0.5, "dur": 0.5, "crop": [100, 50]}],
                    "overlays": [{"type": "stack", "start": 0, "dur": 2.0, "props": {"shots": ["l", "r"]}}]}
            p = os.path.join(d, "plan.json")
            with open(p, "w") as f:
                json.dump(plan, f)
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "cut.py"), "--plan", p], check=True, capture_output=True)
            import dvcommon as C
            for sid, want in (("l", "red"), ("r", "blue")):
                f = os.path.join(d, "shots", f"{sid}.mp4")
                self.assertGreaterEqual(C.media_duration(f), 1.95)                  # long enough for the 2 s stack
                px = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-frames:v", "1", "-vf", "scale=1:1", "-f", "rawvideo",
                                     "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
                r, _, b = px[0], px[1], px[2]
                self.assertTrue(r > b if want == "red" else b > r, (sid, r, b))
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TestValidateIllustrativePin(unittest.TestCase):
    PIN = {"type": "pin", "start": 5, "dur": 3, "props": {"target": [700, 900], "text": "Trung tâm", "sub": "12 phút"}}

    def test_cover(self):
        lab = {"type": "lower", "start": 0.3, "dur": 20, "props": {"look": "rule", "role": "HÌNH & THÔNG TIN MINH HỌA"}}
        self.assertTrue(VAL.illustrative_cover([lab, self.PIN], 5, 8))
        self.assertTrue(VAL.illustrative_cover([dict(lab, props={"role": "Thông tin minh hoạ"})], 5, 8))   # «hoạ» spelling
        self.assertTrue(VAL.illustrative_cover([dict(lab, props={"role": "Illustrative figures"})], 5, 8))
        self.assertFalse(VAL.illustrative_cover([dict(lab, dur=4)], 5, 8))                     # label gone before the pin ends
        self.assertFalse(VAL.illustrative_cover([dict(lab, props={"role": "Aurelle"})], 5, 8))



if __name__ == "__main__":
    unittest.main()
