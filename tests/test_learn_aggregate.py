"""WP4.2–4.3 – references: the re-measure sees cuts, dissolves and overlay changes (synthetic clip), and aggregation proposes
rule changes only with ≥ 3 agreeing references, targeted at the right rows, suggesting buildable cards only."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import dvcommon as C      # noqa: E402
import learn_ref as L     # noqa: E402


class Measure(unittest.TestCase):
    def test_cut_dissolve_overlay(self):
        d = tempfile.mkdtemp()
        try:
            v = os.path.join(d, "syn.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x203040:s=180x320:d=2:r=25",
                            "-f", "lavfi", "-i", "color=c=0xc08040:s=180x320:d=3:r=25", "-f", "lavfi", "-i", "color=c=0x40a060:s=180x320:d=4:r=25",
                            "-filter_complex", "[1][2]xfade=transition=fade:duration=1:offset=2[bc];[0][bc]concat=n=2:v=1,"
                            "drawbox=x=20:y=40:w=140:h=30:color=white@1:t=fill:enable='gte(t,6)'[v]", "-map", "[v]", "-pix_fmt", "yuv420p", v], check=True)
            m = L.measure_changes(v)
            self.assertEqual(m["cuts"], [2.0])
            self.assertEqual(len(m["dissolves"]), 1)
            self.assertAlmostEqual(m["dissolves"][0], 4.5, delta=0.5)
            self.assertEqual(m["overlays"], [6.0])
            self.assertEqual(len(m["changes"]), 3)
        finally:
            shutil.rmtree(d, ignore_errors=True)


def card(i, sub, gap, first_text, still, captions=False):
    return {"card": {"id": f"tt-x-{i}", "tiktok_industry": "Home Improvement", "tiktok_sub_industry": sub, "ctr_rank": "Top 10%",
                     "duration_s": 30, "captions": {"present": captions}, "voice": "voice-over"},
            "m": {"median_gap_s": gap, "changes_per_min": 20, "longest_still_s": still},
            "fx": {"devices": [{"t": first_text, "kind": "label", "role": "label", "match": {"grade": "close", "keys": ["old-card"]}},
                               {"t": 28, "kind": "end-card", "role": "cta"}]}}


import kbcore as K      # noqa: E402


@unittest.skipUnless(K.knowledge_path("data/edit-systems.csv")[1] == "pro", "pro/ hidden – proposals target pro rule rows")
class Aggregate(unittest.TestCase):
    SUB = "Interior Design & Decorating Services"

    def run_p(self, refs, sub=None):
        with mock.patch.object(L, "industry_refs", return_value=("home-improvement", sub, refs)):
            return L.propose("home-improvement", sub)

    def test_two_references_are_leads_not_rules(self):
        res = self.run_p([card(1, self.SUB, 2.0, 1.0, 9), card(2, self.SUB, 2.5, 1.0, 9)])
        self.assertEqual(res["proposals"], [])
        self.assertIn("chưa thành luật", res["note"])

    def test_three_agreeing_references_propose_with_provenance(self):
        res = self.run_p([card(i, self.SUB, g, 1.0, 9) for i, g in ((1, 2.0), (2, 2.5), (3, 3.0))], "interior-design-and-decorating-services")
        fields = {p["field"]: p for p in res["proposals"]}
        self.assertTrue(all(p["row"] == "interior-reveal-short" for p in res["proposals"]))       # sub-industry rows only
        self.assertEqual(fields["opening_pattern"]["agree"], "3 / 3")
        self.assertEqual(fields["opening_pattern"]["confidence"], "medium")
        self.assertIn("label (3/3", fields["must_have"]["proposed"])                              # no card library – kind only
        self.assertNotIn("old-card", fields["must_have"]["proposed"])
        self.assertIn("anti_patterns", fields)                                                     # 3/3 longest still > 8 s
        self.assertIn("checklist_extra", fields)                                                   # 3/3 end cards


if __name__ == "__main__":
    unittest.main()
