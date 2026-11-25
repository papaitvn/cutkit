"""Fixes 2026-11-20: preview plans keep absolute media paths (STO-05), review counts changes per block (QA-02)."""
import os
import sys
import tempfile
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import preview as PV  # noqa: E402
import review as R  # noqa: E402


class PreviewPaths(unittest.TestCase):
    def test_relative_media_become_absolute(self):
        with tempfile.TemporaryDirectory() as work:
            for p in ("voice/a.mp3", "music/m.mp3", "compose/mg/p1.html"):
                os.makedirs(os.path.dirname(os.path.join(work, p)), exist_ok=True)
                open(os.path.join(work, p), "w").close()
            plan = {"audio": {"voice": [{"src": "voice/a.mp3", "text": "Lời đọc. Có dấu chấm."}], "music": {"src": "music/m.mp3"}},
                    "brand": "brands/_demo/brand.json", "edit": "edit.json"}
            PV.abs_files(plan, work)
            self.assertEqual(plan["audio"]["voice"][0]["src"], os.path.join(work, "voice/a.mp3"))
            self.assertTrue(os.path.isabs(plan["audio"]["music"]["src"]))
            self.assertEqual(plan["brand"], "brands/_demo/brand.json")     # not under the video folder → untouched
            self.assertEqual(plan["edit"], "edit.json")                    # skipped key stays as written
            self.assertEqual(plan["audio"]["voice"][0]["text"], "Lời đọc. Có dấu chấm.")


class ChangeCount(unittest.TestCase):
    def test_cut_and_label_on_moving_footage(self):
        n, h, w = 100, 60, 60                                   # 10 s at 10 fps
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        f = np.zeros((n, h, w), np.float32)
        for i in range(n):                                      # a slow pan over textured footage, cut to new footage at 4 s
            o = i * 0.6
            if i < 40:
                f[i] = 0.5 + 0.2 * np.sin((x + o) * 0.35) * np.cos(y * 0.3)
            else:
                f[i] = 0.4 + 0.25 * np.cos((x + o) * 0.22 + y * 0.18)
        f[70:, 0:10, 0:10] = 1.0                                # a small label appears at 7 s while the pan goes on
        t = [round(i / R.EV_FPS, 1) for i in R.change_events(f)]
        self.assertTrue(any(abs(x - 4.0) <= 0.2 for x in t), t)
        self.assertTrue(any(abs(x - 7.0) <= 0.2 for x in t), t)
        self.assertLessEqual(len(t), 4, t)                      # the pan itself is not counted every frame

    def test_still_picture_has_no_events(self):
        f = np.full((50, 60, 60), 0.5, np.float32)
        self.assertEqual(R.change_events(f), [])



if __name__ == "__main__":
    unittest.main()
