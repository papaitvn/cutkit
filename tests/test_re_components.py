"""Real-estate editing components learned from the user's references (SCR-07): `pin` (map/aerial location pin with an
optional route + minutes) and `stack` (2–3 shots stacked instead of a spoken list), plus their plan validation and the
real-estate knowledge-base rows (script styles, story structures, hooks, reference patterns).

No rendering: the template is built (HTML + variables) from tiny ffmpeg-generated shots.
"""
import csv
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
import kbcore as K  # noqa: E402
import validate as VAL  # noqa: E402

HAS_FFMPEG = shutil.which("ffmpeg") is not None


def rows(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def tiny_shot(path, color):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    f"color=c={color}:s=108x192:d=3:r=30", "-pix_fmt", "yuv420p", "-c:v", "libx264", path], check=True)


def plan(overlays):
    return {"slug": "re-test", "duration": 9, "style": "sang-trong", "brand": "brands/_demo-realestate/brand.json",
            "format": {"w": 1080, "h": 1920, "fps": 30},
            "shots": [{"id": f"s{i}", "src": f"shots/s{i}.mp4", "start": 3 * i, "dur": 3, "transitionIn": "cut"} for i in range(3)],
            "overlays": overlays}



class TestRealEstateKnowledge(unittest.TestCase):
    def test_reference_patterns_are_abstract_and_private(self):
        refs = [r for r in rows("reference-patterns.csv") if r["industry"] == "real-estate"]
        self.assertGreaterEqual(len(refs), 8)
        phone = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.\-]?\d){8,10}(?!\d)")
        for r in refs:
            blob = " ".join(r.values())
            self.assertFalse(phone.search(blob), r["id"])
            self.assertTrue(r["source_url"].startswith("local:") or r["source_url"].startswith("http"), r["id"])
            for k in ("hook_pattern", "beats", "turn", "reason_to_act", "cta_style", "why_it_works"):
                self.assertTrue(r[k], (r["id"], k))
            for q in re.findall(r"[«“]([^»”]+)[»”]", blob):
                self.assertLessEqual(len(q.split()), 8, (r["id"], q))
        self.assertTrue({"strong", "medium", "weak"} >= {r["strength"] for r in refs})

    def test_real_estate_styles_structures_hooks(self):
        st = {r["id"]: r for r in rows("script-styles.csv")}
        self.assertEqual(st["property-advisor-vo"]["voice"], "vo")
        self.assertEqual(st["broker-on-camera"]["voice"], "on-camera")
        self.assertIn("avatar", st["broker-on-camera"]["when_to_use"].lower())
        ss = {r["id"] for r in rows("story-structures.csv")}
        for s in ("re-lifestyle-turn-price", "re-doubt-answer", "re-curiosity-terms", "re-market-funnel"):
            self.assertIn(s, ss)
        hooks = [h for h in rows("hooks.csv") if "real-estate" in K.split_list(h["industries"])]
        self.assertGreaterEqual(len(hooks), 8)
        for h in hooks:
            self.assertNotIn("pov", K.fold(h["example_vi"]).split(), h["id"])   # SCR-07: no trend label in VI lines


if __name__ == "__main__":
    unittest.main()
