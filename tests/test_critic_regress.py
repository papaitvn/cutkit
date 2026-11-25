"""WP5.2–5.3 – the independent critic gets only frames (dense first 3 s, then one per shot), the narration, the edit system's
avoid list and the rubric; at most two fix rounds; it never calls Claude from tests. """
import json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import critic as CR      # noqa: E402


class Critic(unittest.TestCase):
    def setUp(self):
        self.w = tempfile.mkdtemp(prefix="cr-")
        self.video = os.path.join(self.w, "render", "film.mp4")
        os.makedirs(os.path.dirname(self.video))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=108x192:d=12:r=10", "-pix_fmt", "yuv420p", self.video], check=True)
        json.dump({"version": 1, "slug": "film", "template": "look-hf", "duration": 12, "format": {"w": 1080, "h": 1920, "fps": 30},
                   "words": [{"w": "một", "s": 0.2, "e": 0.5}, {"w": "ngôi", "s": 0.5, "e": 0.8}]}, open(os.path.join(self.w, "plan.json"), "w"))
        json.dump({"system": {"anti_patterns": ["mở bằng logo"]}}, open(os.path.join(self.w, "edit-system.json"), "w"), ensure_ascii=False)

    def tearDown(self):
        shutil.rmtree(self.w, ignore_errors=True)

    def test_pack_frames_and_round_cap(self):
        d = CR.pack(self.video, os.path.join(self.w, "plan.json"))
        frames = sorted(f for f in os.listdir(d) if f.startswith("frame-"))
        self.assertEqual(len([f for f in frames if float(f[6:-5]) < 3.0]), 6)          # dense opening
        self.assertIn("frame-004.50s.jpg", frames); self.assertIn("frame-010.50s.jpg", frames)   # one every 3 s after 3 s
        for f in ("narration.txt", "avoid.txt", "rubric.md", "prompt.md"):
            self.assertTrue(os.path.exists(os.path.join(d, f)))
        self.assertIn("mở bằng logo", open(os.path.join(d, "avoid.txt"), encoding="utf-8").read())
        CR.pack(self.video, os.path.join(self.w, "plan.json")); CR.pack(self.video, os.path.join(self.w, "plan.json"))
        with self.assertRaises(SystemExit):                                               # 1 critique + 2 fix rounds max
            CR.pack(self.video, os.path.join(self.w, "plan.json"))

    def test_run_refuses_under_tests(self):
        with self.assertRaises(SystemExit):
            CR.run(self.w)



if __name__ == "__main__":
    unittest.main()
