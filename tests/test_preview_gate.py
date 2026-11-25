"""STO-05 – samples first: preview plans, options.json, choices.json and the render gate. QA-02 – review metrics."""
import json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import preview as PV   # noqa: E402
PY = [sys.executable, "-I"]


def full_plan():
    shots = [{"id": f"s{i}", "clip": "c", "start": i * 3.0, "dur": 3.0, "move": "in", "transitionIn": "cut"} for i in range(20)]
    return {"version": 1, "slug": "film", "engine": "remotion", "template": "doc-concrete-short", "format": {"w": 1080, "h": 1920, "fps": 30},
            "duration": 60.0, "brand": "brands/_demo/brand.json",
            "audio": {"voice": [{"src": "voice/take1.mp3", "start": 0.2}], "music": {"src": "m.mp3", "volume": 0.4},
                      "sfx": [{"src": "a.mp3", "start": 0.3}, {"src": "b.mp3", "start": 30}]},
            "words": [{"w": "a", "s": 0.3, "e": 0.5}, {"w": "b", "s": 20.0, "e": 20.4}],
            "captionGroups": [{"s": 0.3, "e": 2.0, "text": "x"}, {"s": 22.0, "e": 24.0, "text": "y"}], "sections": [],
            "shots": shots, "overlays": [{"type": "title", "start": 0.9, "dur": 3, "props": {}},
                                         {"type": "word", "start": 7.5, "dur": 4, "props": {"lines": [{"text": "x", "at": 7.6}]}},
                                         {"type": "endcard", "start": 56, "dur": 4, "props": {}}]}


class CutPlan(unittest.TestCase):
    def test_first_seconds_only(self):
        p = PV.cut_plan(full_plan(), 9)
        self.assertEqual(p["duration"], 9)
        self.assertEqual([s["id"] for s in p["shots"]], ["s0", "s1", "s2"])
        self.assertTrue(all(s["start"] + s["dur"] <= 9.001 for s in p["shots"]))
        self.assertEqual([o["type"] for o in p["overlays"]], ["title", "word"])
        self.assertAlmostEqual(p["overlays"][1]["dur"], 1.5)
        self.assertEqual(len(p["words"]), 1)
        self.assertEqual(len(p["captionGroups"]), 1)
        self.assertEqual(len(p["audio"]["sfx"]), 1)
        self.assertTrue(p["_preview"])



class Choices(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp(prefix="pv-")

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def run_pv(self, *args):
        return subprocess.run(PY + [os.path.join(ROOT, "scripts", "preview.py"), *args], capture_output=True, text=True, cwd=ROOT)

    def test_gate_needs_both_choices(self):
        self.assertFalse(PV.choices_state(self.work)[0])
        PV.save_options(self.work, {"version": 1, "voices": [{"id": "v1", "name": "A", "sample": "voice/audition/1.mp3"}],
                                    "looks": [{"id": "A", "label": "x", "video": "previews/A/preview.mp4"}]})
        r = self.run_pv("choose", "--work", self.work, "--look", "A")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(PV.choices_state(self.work)[0])                 # voice still missing
        self.assertEqual(self.run_pv("status", "--work", self.work).returncode, 1)
        self.run_pv("choose", "--work", self.work, "--voice", "v1")
        ok, why = PV.choices_state(self.work)
        self.assertTrue(ok, why)
        self.assertEqual(json.load(open(os.path.join(self.work, "choices.json")))["look"], "A")

    def test_unknown_look_rejected(self):
        PV.save_options(self.work, {"version": 1, "voices": [], "looks": [{"id": "A", "label": "x", "video": "v.mp4"}]})
        self.assertNotEqual(self.run_pv("choose", "--work", self.work, "--look", "Z").returncode, 0)

    def test_skip_is_recorded(self):
        self.run_pv("skip", "--work", self.work, "--reason", "người dùng nói dựng thẳng")
        ok, why = PV.choices_state(self.work)
        self.assertTrue(ok)
        self.assertIn("bỏ qua", why)

    def test_render_refuses_full_film_without_choices(self):
        pp = os.path.join(self.work, "plan.json")
        json.dump(full_plan(), open(pp, "w"), ensure_ascii=False)
        r = subprocess.run(PY + [os.path.join(ROOT, "scripts", "render.py"), pp, "--no-validate"], capture_output=True, text=True, cwd=ROOT)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("STO-05", r.stdout + r.stderr)

    def test_unknown_template_is_an_error(self):
        pp = os.path.join(self.work, "plan.json")
        json.dump(dict(full_plan(), template="khong-co-mau"), open(pp, "w"), ensure_ascii=False)
        r = subprocess.run(PY + [os.path.join(ROOT, "scripts", "validate.py"), pp, "--no-files"], capture_output=True, text=True, cwd=ROOT)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("không có mẫu templates/khong-co-mau", r.stdout + r.stderr)

    def test_long_sample_rejected(self):
        self.assertNotEqual(self.run_pv("cut", "--plan", "x.json", "--seconds", "30", "--out", os.path.join(self.work, "p.json")).returncode, 0)


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg needed")
class Review(unittest.TestCase):
    """A still frame floating in a blurred fill must measure worse than a full-frame moving picture."""
    @classmethod
    def setUpClass(cls):
        import review as RV
        cls.RV = RV
        cls.tmp = tempfile.mkdtemp(prefix="rv-")
        cls.live = os.path.join(cls.tmp, "live.mp4")
        cls.dull = os.path.join(cls.tmp, "dull.mp4")
        base = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi"]
        subprocess.run(base + ["-i", "testsrc2=s=360x640:r=24:d=6", "-vf", "noise=alls=8:allf=t", "-pix_fmt", "yuv420p", cls.live], check=True)
        # same picture frozen, shrunk to a strip in the middle of a heavily blurred copy
        subprocess.run(base + ["-i", "testsrc2=s=360x640:r=24:d=6", "-filter_complex",
                               "[0:v]select=eq(n\\,0),loop=143:1:0,setpts=N/24/TB,split[a][b];[a]gblur=sigma=30[bg];"
                               "[b]scale=360:210[fg];[bg][fg]overlay=0:215", "-t", "6", "-pix_fmt", "yuv420p", cls.dull], check=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_metrics_separate_live_from_dull(self):
        a, b = self.RV.measure(self.live), self.RV.measure(self.dull)
        self.assertGreater(a["motion"], b["motion"] + 2)
        self.assertGreater(a["detail"], b["detail"] + 0.2)
        self.assertGreater(b["mush_time"], 0.9)
        self.assertLess(a["mush_time"], 0.1)

    def test_check_fails_dull_against_reference(self):
        prof = {"n": 1, "threshold": {"motion": 3.0, "mush_time": 0.2, "detail": 0.6}}
        fails, _ = self.RV.check(self.RV.measure(self.dull), prof)
        self.assertEqual({f[0] for f in fails}, {"motion", "mush_time", "detail"})
        fails, _ = self.RV.check(self.RV.measure(self.live), prof)
        self.assertFalse(fails)

    def test_sheet_written(self):
        out = self.RV.sheet(self.live, every=2, out=os.path.join(self.tmp, "sheet.jpg"))
        self.assertTrue(os.path.getsize(out) > 2000)


if __name__ == "__main__":
    unittest.main()
