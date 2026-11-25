"""Tests for scripts/brainstorm.py (stdlib unittest): beats, clip matching, style → template, plan draft validity.

Run: .venv/bin/python -m unittest discover -s tests -v
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from kbtest_util import PY, ROOT, SCRIPTS, make_data_dir, make_work

import brainstorm as B
import kbcore as K

BRIEF = "Video TikTok giới thiệu quy trình đổ bê tông sàn tại công trường"


def run_bs(kb, brief=BRIEF, work=None, **kw):
    bs = B.Brainstorm(kb, brief, work, kw.get("platform"), kw.get("duration"), kw.get("lang", "vi"),
                      kw.get("template"), kw.get("mode"))
    return bs.run()


class TestBeats(unittest.TestCase):
    def test_parse_beats_normalises(self):
        b = B.parse_beats("hook:5:stop;proof:20:who;body:50:points;cta:10:call")
        self.assertAlmostEqual(sum(x["pct"] for x in b), 100.0, places=6)
        self.assertEqual([x["id"] for x in b], ["hook", "proof", "body", "cta"])
        self.assertEqual(B.parse_beats(""), [])

    def test_roles_are_position_aware(self):
        b = B.parse_beats("start:10:first;milestones:60:steps;reveal:20:result;cta:10:call")
        self.assertEqual(B.classify_beats(b), ["hook", "point", "result", "cta"])
        star = B.parse_beats("situation:15:x;challenge:20:x;action:35:the main work in action;result:20:x;takeaway:10:x")
        roles = B.classify_beats(star)
        self.assertEqual(roles[2], "point")            # STAR "action" mid-video is not a CTA
        self.assertEqual(B.classify_beats(B.parse_beats("attention:10:a;interest:30:b;desire:40:c;action:20:d"))[-1],
                         "cta")


class TestStoryboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_data_dir()
        cls.kb = K.KB(cls.data, os.path.join(ROOT, "RULES.md"))
        cls.work = make_work()
        cls.res = run_bs(cls.kb, work=cls.work)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.data, ignore_errors=True)
        shutil.rmtree(os.path.dirname(cls.work), ignore_errors=True)

    def test_choices(self):
        r = self.res
        self.assertEqual(r["video_type"]["row"]["id"], "construction-process")
        self.assertEqual(r["platform"]["row"]["id"], "tiktok")
        self.assertEqual((r["format"]["w"], r["format"]["h"]), (1080, 1920))
        self.assertEqual(r["story"]["row"]["id"], "process-steps")
        self.assertTrue(2 <= len(r["hooks"]["options"]) <= 3)
        self.assertEqual(r["captions"]["row"]["id"], "doc-meaning-groups")
        self.assertEqual(r["music"]["row"]["id"], "cinematic-build")
        for k in ("video_type", "platform", "duration", "template", "story", "style"):
            self.assertTrue(r[k]["why"], k)

    def test_beats_cover_duration(self):
        beats, D = self.res["beats"], self.res["duration"]["seconds"]
        self.assertEqual(beats[0]["start"], 0)
        self.assertAlmostEqual(beats[-1]["end"], D)
        for a, b in zip(beats, beats[1:]):
            self.assertAlmostEqual(a["end"], b["start"])
        self.assertEqual(beats[0]["role"], "hook")
        self.assertTrue(beats[-1]["has_endcard"])

    def test_clip_matching(self):
        beats = self.res["beats"]
        used = [m["clip"]["id"] for b in beats for m in b.get("matches", [])]
        self.assertEqual(len(used), len(set(used)), "a clip was reused")
        self.assertNotIn("C12_nodesc", used)
        self.assertIn("C01_drone", [m["clip"]["id"] for m in beats[0]["matches"]])
        result = next(b for b in beats if b["role"] == "result")
        self.assertIn("C09_finished", [m["clip"]["id"] for m in result["matches"]])
        # process beats keep shooting order
        pts = [m["idx"] for b in beats if b["role"] == "point" for m in b["matches"]]
        self.assertEqual(pts, sorted(pts))

    def test_transitions_and_moves_valid_for_template(self):
        tpl = self.res["template"]["template"]
        light = 0
        for b in self.res["beats"]:
            self.assertIn(b["trans"], B.TRANS_BY_TEMPLATE[tpl])
            light += b["trans"] in B.LIGHT_FX
            for m in b["moves"]:
                self.assertIn(m, B.MOVES)
                if tpl == "doc-concrete-short" and b["role"] != "hook":
                    self.assertNotEqual(m, "punch")
        self.assertLessEqual(light, 2)

    def test_style_drives_choices(self):
        st = self.res["style"]
        self.assertEqual(st["row"]["id"], "documentary-concrete")
        self.assertEqual(st["impl"]["status"], "ready")
        self.assertEqual(len(st["alts"]), 2)
        self.assertEqual(self.res["typography"]["row"]["id"], "be-vietnam-pro")
        self.assertIn("★", " ".join(b.get("trans_why", "") + b.get("move_why", "") for b in self.res["beats"]))
        self.assertTrue(any("RULES #6" in w for w, _ in self.res["warnings"]))     # rule_conflicts surfaced

    def test_missing_footage_flagged(self):
        work = make_work(clips=["C01_drone", "C09_finished"])
        try:
            res = run_bs(self.kb, work=work)
            gaps = [b for b in res["beats"] if b["slots"] and not b.get("matches")]
            self.assertTrue(gaps)
            plan = B.make_plan(res, "fx-site", "brands/_demo/brand.json")
            self.assertEqual(plan["template"], "look-hf")                      # LOOK-01: shot matches stay as ideas for film.json
            self.assertEqual(plan["shots"], [])
            self.assertTrue(any(s["clip"].startswith("MISSING-") for s in plan["_ideas"]["shots"]))
            self.assertTrue(any(b["noFootage"] for b in plan["_draft"]["beats"]))
            errs, _ = B.validate_plan(plan, work)
            self.assertEqual(errs, [])
        finally:
            shutil.rmtree(os.path.dirname(work), ignore_errors=True)

    def test_markdown(self):
        md = B.render_md(self.res, self.work, self.work, ([], []))
        self.assertTrue(md.index("## Phong cách / Style") < md.index("## Tóm tắt lựa chọn"))
        for part in ("C01_drone", "‹", "RULES.md", "Cần anh/chị xác nhận", "Cutkit knowledge base"):
            self.assertIn(part, md)
        en = B.render_md(run_bs(self.kb, work=self.work, lang="en"), self.work, self.work, None)
        self.assertIn("Please confirm", en)


class TestStyles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_data_dir()
        cls.kb = K.KB(cls.data, os.path.join(ROOT, "RULES.md"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.data, ignore_errors=True)

    def test_luxury_style_picks_look_path(self):
        r = run_bs(self.kb, "Reels sản phẩm nội thất cao cấp sang trọng")
        self.assertEqual(r["style"]["row"]["id"], "luxury-calm")
        self.assertEqual((r["template"]["template"], r["template"]["mode"]), ("look-hf", None))   # LOOK-01: vertical → industry look
        self.assertEqual(r["typography"]["row"]["id"], "playfair-be")
        self.assertTrue(any("không hợp làm phụ đề" in w for w, _ in r["warnings"]))   # caption_ok = no

    def test_adaptable_style_offers_closest_ready(self):
        r = run_bs(self.kb, "explainer editorial paper diagram video")
        st = r["style"]
        self.assertEqual(st["row"]["id"], "editorial-explainer")
        self.assertEqual(st["impl"]["status"], "adaptable")
        self.assertIsNotNone(st["ready_alt"])
        self.assertEqual(r["template"]["template"], "look-hf")
        self.assertTrue(any("CHƯA có mẫu dựng sẵn" in w for w, _ in r["warnings"]))

    def test_not_yet_style(self):
        r = run_bs(self.kb, "retro vhs film grain nostalgia event")
        self.assertEqual(r["style"]["row"]["id"], "retro-film")
        self.assertEqual(r["style"]["impl"]["status"], "not-yet")
        self.assertTrue(any("not yet" in w for w, _ in r["warnings"]))
        self.assertTrue(any("một phần dấu" in w for w, _ in r["warnings"]))      # partial Vietnamese font

    def test_rule_conflicts_and_ban_ve(self):
        r = run_bs(self.kb, "video tuyển dụng năng lượng trẻ trung tiktok")
        self.assertEqual(r["style"]["row"]["id"], "social-energetic")
        self.assertTrue(any("RULES #3" in w for w, _ in r["warnings"]))
        r = run_bs(self.kb, "blueprint technical drawing leader lines construction")
        self.assertEqual(r["style"]["row"]["id"], "blueprint-technical")
        self.assertNotEqual(r["template"].get("mode"), "ban-ve")
        self.assertTrue(any("RULES #4" in w for w, _ in r["warnings"]))


    def test_cli_overrides_style(self):
        r = run_bs(self.kb, "Reels sản phẩm nội thất cao cấp sang trọng", template="doc-concrete-short")
        self.assertEqual(r["template"]["template"], "doc-concrete-short")


class TestMissingData(unittest.TestCase):
    def test_runs_with_no_csvs(self):
        empty = tempfile.mkdtemp()
        work = make_work()
        try:
            kb = K.KB(empty, os.path.join(ROOT, "RULES.md"))
            r = run_bs(kb, work=work)
            self.assertEqual(r["template"]["template"], "look-hf")            # LOOK-01: video dọc → phong cách của ngành
            self.assertEqual(r["story"]["row"]["id"], "cutkit-five-step")
            self.assertIsNone(r["style"]["row"])
            plan = B.make_plan(r, "fx-site", "brands/_demo/brand.json")
            self.assertEqual(B.validate_plan(plan, work)[0], [])
            self.assertIn("Chưa có data/styles.csv", B.render_md(r, work, work))
        finally:
            shutil.rmtree(empty, ignore_errors=True)
            shutil.rmtree(os.path.dirname(work), ignore_errors=True)


class TestCLI(unittest.TestCase):
    """End to end: --out writes storyboard.md + plan.draft.json, and the draft passes validate.py --no-files."""

    @classmethod
    def setUpClass(cls):
        cls.data = make_data_dir()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.data, ignore_errors=True)

    def brainstorm(self, work, *args):
        return subprocess.run([PY, "-I", os.path.join(SCRIPTS, "brainstorm.py"), *args, "--work", work, "--out",
                               "--data", self.data], capture_output=True, text=True, cwd=ROOT)

    def validate(self, plan):
        return subprocess.run([PY, "-I", os.path.join(SCRIPTS, "validate.py"), plan, "--no-files", "--json"],
                              capture_output=True, text=True, cwd=ROOT)

    def test_out_and_validate(self):
        cases = [
            (BRIEF,),
            (BRIEF, "--lang", "en"),
            (BRIEF, "--template", "doc-concrete-short", "--duration", "20"),
            ("Phim giới thiệu doanh nghiệp xây dựng", "--platform", "youtube"),
            ("Video tuyển dụng năng lượng",),
        ]
        for args in cases:
            work = make_work()
            try:
                r = self.brainstorm(work, *args)
                self.assertEqual(r.returncode, 0, (args, r.stdout, r.stderr))
                self.assertTrue(os.path.exists(os.path.join(work, "storyboard.md")))
                plan_path = os.path.join(work, "plan.draft.json")
                v = self.validate(plan_path)
                self.assertEqual(v.returncode, 0, (args, v.stdout))
                self.assertTrue(json.loads(v.stdout)["ok"])
                plan = json.load(open(plan_path, encoding="utf-8"))
                self.assertEqual(plan["words"], [])
                self.assertEqual(plan["audio"]["voice"], [])
                self.assertTrue(all("clip" in s and "in" in s for s in plan["shots"]))
                if "youtube" in args:
                    self.assertEqual((plan["format"]["w"], plan["format"]["h"]), (1920, 1080))
                if "doc-concrete-short" in args:
                    self.assertEqual(plan["template"], "doc-concrete-short")
            finally:
                shutil.rmtree(os.path.dirname(work), ignore_errors=True)

    def test_out_requires_work(self):
        r = subprocess.run([PY, "-I", os.path.join(SCRIPTS, "brainstorm.py"), "x", "--out"], capture_output=True,
                           text=True, cwd=ROOT)
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
