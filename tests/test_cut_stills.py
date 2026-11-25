"""cut.py renders shots taken from still photos through still_fx: full-bleed, real camera travel, no blurred fill."""
import json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import cut as CUT   # noqa: E402


class Spec(unittest.TestCase):
    CLIP = {"id": "p1", "path": "/x/ingest/stills/p1.mp4", "still": {"key": {"src": "/x/src/p1.png", "crop": "auto"}, "mode": "blur"}}

    def test_moves_become_real_travel(self):
        s = {"id": "s1", "clip": "p1", "dur": 3, "move": "hf-push", "push": {"preset": "push-left"}, "crop": [30, 45]}
        spec, baked = CUT.still_spec(s, self.CLIP, 3.0, 1080, 1920, 30, "/x")
        self.assertTrue(baked)
        self.assertEqual(spec["src"], "/x/src/p1.png")
        self.assertEqual(spec["cropBottom"], "auto")
        self.assertGreater(spec["from"]["cx"], spec["to"]["cx"])                 # travels left across the photo
        self.assertGreaterEqual(abs(spec["from"]["cx"] - spec["to"]["cx"]), 0.1)
        self.assertAlmostEqual((spec["from"]["cx"] + spec["to"]["cx"]) / 2, 0.30, places=2)
        self.assertNotIn("cut", spec)                                             # subject pop is off unless the user chose it

    def test_library_moves_stay_live(self):
        spec, baked = CUT.still_spec({"id": "s1", "clip": "p1", "dur": 3, "move": "sx-crane-rise-reveal"}, self.CLIP, 3.0, 1080, 1920, 30, "/x")
        self.assertFalse(baked)                                                   # the sx-* move runs in the template
        self.assertLess(spec["to"]["z"], 1.05)

    def test_explicit_still_overrides(self):
        s = {"id": "s1", "clip": "p1", "dur": 3, "move": "in", "still": {"sweep": {"at": 0.5, "dur": 1.2}, "to": {"cx": 0.6, "cy": 0.5, "z": 1.2}}}
        spec, _ = CUT.still_spec(s, self.CLIP, 3.0, 1080, 1920, 30, "/x")
        self.assertEqual(spec["to"]["z"], 1.2)
        self.assertIn("sweep", spec)


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg needed")
class Render(unittest.TestCase):
    def test_landscape_photo_fills_the_vertical_frame_and_moves(self):
        from PIL import Image, ImageDraw
        import review as RV
        work = tempfile.mkdtemp(prefix="cutstill-")
        try:
            os.makedirs(os.path.join(work, "src")); os.makedirs(os.path.join(work, "ingest"))
            img = Image.new("RGB", (1200, 800), (40, 90, 60))
            d = ImageDraw.Draw(img)
            for i in range(0, 1200, 40):                                          # busy picture: bars + boxes
                d.rectangle([i, 0, i + 18, 800], fill=(200 - i % 160, 120 + i % 100, 60 + i % 180))
            for j in range(0, 800, 50):
                d.rectangle([0, j, 1200, j + 6], fill=(250, 250, 240))
            src = os.path.join(work, "src", "p1.png")
            img.save(src)
            json.dump({"clips": [{"id": "p1", "path": src, "duration": 12, "still": {"key": {"src": src, "crop": "0"}, "mode": "blur"}}]},
                      open(os.path.join(work, "ingest", "clips.json"), "w"))
            plan = {"format": {"w": 360, "h": 640, "fps": 24}, "duration": 2.0,
                    "shots": [{"id": "s1", "clip": "p1", "start": 0, "dur": 2.0, "move": "hf-push", "push": {"preset": "push-right"}, "transitionIn": "cut"}]}
            pp = os.path.join(work, "plan.json")
            json.dump(plan, open(pp, "w"))
            r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "cut.py"), "--plan", pp], capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(r.returncode, 0, r.stdout[-600:] + r.stderr[-600:])
            out = os.path.join(work, "shots", "s1.mp4")
            self.assertTrue(os.path.exists(out))
            m = RV.measure(out)
            self.assertEqual((m["width"], m["height"]), (360, 640))
            self.assertLess(m["mush_time"], 0.05)                                 # no blurred fill
            self.assertGreater(m["detail"], 0.8)                                  # the photo covers the frame
            self.assertGreater(m["motion"], 3.0)                                  # and it travels
            self.assertTrue(json.load(open(pp))["shots"][0]["stillBaked"])
        finally:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
