"""Tests for the scripting layer (SCR-01..06, STO-04): script_check.py, the script-styles / cliches / hooks / story data,
brainstorm's script brief, and validate.py's script check.

Run: .venv/bin/python -m unittest discover -s tests -v
"""
import csv
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from kbtest_util import PY, ROOT, SCRIPTS

import brainstorm as B
import kbcore as K
import script_check as SC
import validate as VAL

DATA = os.path.join(ROOT, "data")
RULES = os.path.join(ROOT, "RULES.md")
INDUSTRIES = ["sales", "ads", "real-estate", "review", "construction", "manufacturing", "corporate", "recruitment",
              "events", "fnb", "hospitality", "education", "health-beauty", "experts"]


def rows(name):
    with open(os.path.join(DATA, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def run(text, lang="vi", brands=(), duration=None, style=None, kb=None, first_end_s=None):
    return SC.check(SC.parse_script(text), lang, list(brands), duration, style, kb or KB, first_end_s)


KB = K.KB(DATA, RULES)


class TestScriptCheck(unittest.TestCase):
    def test_parse_joins_sections(self):
        lines = SC.parse_script("## s1\nBánh ngọt, kẹo dẻo,\n\n## s2\ntrái cây tươi.\n<!-- note -->\n[whispers] Ghé nha.")
        self.assertEqual(lines, ["Bánh ngọt, kẹo dẻo,", "trái cây tươi.", "Ghé nha."])
        self.assertEqual(SC.sentences(lines), ["Bánh ngọt, kẹo dẻo, trái cây tươi.", "Ghé nha."])

    def test_greeting_and_presentation_openers_are_errors(self):
        for t in ("Xin chào các bạn, hôm nay mình review căn hộ.", "xin chao ca nha! Hom nay…",
                  "Chúng tôi xin trân trọng giới thiệu bộ sưu tập mới."):
            self.assertTrue(run(t)["errors"], t)
        self.assertTrue(run("Hi everyone, welcome back.", "en")["errors"])
        # a greeting later in the video is only a warning
        r = run("Bạn thấy khay này chưa? Chào mọi người nhé.")
        self.assertFalse(r["errors"])
        self.assertTrue(any("chào" in w for w in r["warnings"]))

    def test_brand_first_is_error_diacritics_insensitive(self):
        r = run("Tiem Lollo co hang moi ve!", brands=["Tiệm Lollo"])
        self.assertTrue(any("tên thương hiệu" in e for e in r["errors"]))
        r = run("Bạn tới đúng lúc Tiệm Lollo ra mẻ mới.", brands=["Tiệm Lollo"])
        self.assertFalse(r["errors"])
        self.assertTrue(any("tên thương hiệu" in w for w in r["warnings"]))
        names = SC.brand_names([{"name": "Tiệm Lollo", "contact": {"company": "TIỆM LOLLO|BÁNH KẸO"}},
                                {"name": "Lollo Mart"}])
        self.assertEqual(names, ["Tiệm Lollo", "Lollo Mart"])

    def test_old_sales_script_is_flagged(self):
        old = ("## s1\nTiệm Lollo có hàng mới về!\n## s2\nGiảm ngay hai mươi phần trăm cho đơn đầu tiên.\n## s3\n"
               "Bánh ngọt, kẹo dẻo, trái cây tươi,\n## s4\nrau củ xanh mướt, chọn thoải mái.\n## s5\nGhé Tiệm Lollo ngay hôm nay!")
        r = run(old, brands=["Tiệm Lollo"], duration=15)
        self.assertTrue(r["errors"])
        w = " ".join(r["warnings"])
        for needle in ("liệt kê", "chung chung", "móc", "«!»"):
            self.assertIn(needle, w)

    def test_new_style_script_passes(self):
        new = ("Nhìn khay anh đào vừa ra tủ. Mình định mua một cái thôi. Ăn xong, quay lại lấy thêm hai. "
               "Ra về nhớ ghé sạp trái cây bên cạnh. Ghé Tiệm Lollo, số 8 đường Lollo – tuần nào cũng có mẻ mới.")
        r = run(new, brands=["Tiệm Lollo"], duration=15)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["warnings"], [])

    def test_cliches_long_sentences_specs(self):
        r = run("Căn hộ giữa lòng thành phố mang đến trải nghiệm đẳng cấp. Bạn nhìn xem.")
        w = " ".join(r["warnings"])
        for needle in ("giữa lòng thành phố", "mang đến trải nghiệm", "đẳng cấp"):
            self.assertIn(needle, w)
        r = run("Bạn sẽ thấy rằng căn hộ này có một phòng khách rất rộng với ô cửa lớn nhìn thẳng ra công viên cây xanh.")
        self.assertTrue(any("dài" in x for x in r["warnings"]))
        r = run("Bạn xem: 75 m2, 3 phòng, 2 tầng.")
        self.assertTrue(any("thông số" in x for x in r["warnings"]))
        r = run("World-class service from a leading provider. Book a call at 9.", "en")
        self.assertTrue(any("world-class" in x for x in r["warnings"]))

    def test_hook_length_and_timing(self):
        r = run("Hôm qua đội thi công đã hoàn thành xong toàn bộ phần móng của tòa nhà phía đông. Ghé xem nha.")
        self.assertTrue(any("câu mở dài" in x for x in r["warnings"]))
        r = run("Bạn thấy chưa? Xong rồi.", first_end_s=4.2)
        self.assertTrue(any("kết thúc ở 4.2" in x for x in r["warnings"]))

    def test_rehook_only_for_longer_shorts(self):
        flat = "Bạn mở cửa. Nắng vào phòng. Sofa xám. Bàn ăn dài. Phòng ngủ sáng. Đặt lịch xem nhà ở số 12."
        self.assertFalse(any("SCR-05" in x for x in run(flat, duration=15)["warnings"]))
        self.assertTrue(any("SCR-05" in x for x in run(flat, duration=30)["warnings"]))
        turn = "Bạn mở cửa. Nắng vào phòng. Nhưng đợi tới tối. Bàn ăn dài. Phòng ngủ sáng. Đặt lịch xem nhà ở số 12."
        self.assertFalse(any("SCR-05" in x for x in run(turn, duration=30)["warnings"]))

    def test_cta(self):
        self.assertTrue(any("chung chung" in x for x in run("Bạn thấy chưa? Hàng mới. Liên hệ ngay!")["warnings"]))
        self.assertFalse(any("SCR-06" in x for x in run("Bạn thấy chưa? Hàng mới. Ghé số 8 trước 9 giờ.")["warnings"]))
        self.assertTrue(any("SCR-06" in x for x in run("Bạn thấy chưa? Hàng mới. Thật tuyệt vời.")["warnings"]))
        self.assertTrue(any("chung chung" in x for x in run("Look at this. New stock. Visit us today!", "en")["warnings"]))

    def test_text_only_style_warns_on_narration(self):
        r = run("Bạn nghe tiếng xèo chưa?", style={"id": "sensory-asmr", "voice": "text-only"})
        self.assertTrue(any("SCR-04" in x for x in r["warnings"]))

    def test_builtin_phrases_when_csv_missing(self):
        empty = tempfile.mkdtemp()
        try:
            kb = K.KB(empty, RULES)
            self.assertTrue(run("Xin chào các bạn.", kb=kb)["errors"])
            self.assertTrue(any("uy tín" in x for x in run("Bạn ơi, uy tín lắm.", kb=kb)["warnings"]))
        finally:
            shutil.rmtree(empty, ignore_errors=True)

    def test_check_plan_and_validate_hook(self):
        plan = {"duration": 15, "audio": {"voice": [{"text": "Xin chào cả nhà!"}, {"text": "Ghé số 8 nha."}]},
                "words": [{"w": "Xin", "s": 0.0, "e": 0.2}, {"w": "chào", "s": 0.2, "e": 0.4},
                          {"w": "cả", "s": 0.4, "e": 0.5}, {"w": "nhà!", "s": 0.5, "e": 0.8}]}
        res = SC.check_plan(plan)
        self.assertTrue(res["errors"])
        self.assertTrue(any("SCR-01" in x for x in res["warnings"]))
        plan["script"] = {"style": "talk-to-one-friend"}
        self.assertFalse(any("SCR-01" in x for x in SC.check_plan(plan)["warnings"]))
        v = VAL.V()
        VAL.check_script(plan, [{"name": "Tiệm Lollo"}], v)
        self.assertTrue(any("SCR-02" in e for e in v.errors))
        self.assertEqual(SC.check_plan({"words": []})["errors"], [])

    def test_cli(self):
        r = subprocess.run([PY, "-I", os.path.join(SCRIPTS, "script_check.py"), "--text", "Xin chào! Ghé ngay hôm nay!",
                            "--json"], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertFalse(json.loads(r.stdout)["ok"])
        r = subprocess.run([PY, "-I", os.path.join(SCRIPTS, "script_check.py"), "--text",
                            "Bạn thấy khay này chưa? Ghé số 8 trước 9 giờ."], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class TestScriptData(unittest.TestCase):
    def test_script_styles(self):
        st = rows("script-styles.csv")
        self.assertGreaterEqual(len(st), 15)
        story_ids = {r["id"] for r in rows("story-structures.csv")}
        hooks = rows("hooks.csv")
        hook_keys = {r["id"] for r in hooks} | {r["type"] for r in hooks}
        for r in st:
            for k in ("id", "name", "name_vi", "when_to_use", "voice", "pov", "structures", "hook_types", "cta_style",
                      "example_vi", "example_en", "avoid", "keywords_vi", "sources"):
                self.assertTrue(r.get(k), (r["id"], k))
            self.assertIn(r["voice"], {"vo", "text-only", "dialogue", "on-camera", "mixed"}, r["id"])
            for s in K.split_list(r["structures"]):
                self.assertIn(s, story_ids, r["id"])
            for h in K.split_list(r["hook_types"]):
                self.assertIn(h, hook_keys, (r["id"], h))
        voices = {r["voice"] for r in st}
        self.assertTrue({"vo", "text-only", "dialogue", "on-camera"} <= voices)

    def test_video_types_and_recipes_link_styles(self):
        ids = {r["id"] for r in rows("script-styles.csv")}
        story_ids = {r["id"] for r in rows("story-structures.csv")}
        for r in rows("video-types.csv"):
            refs = K.split_list(r["script_style"])
            self.assertTrue(refs, r["id"])
            self.assertTrue(all(x in ids for x in refs), r["id"])
            self.assertIn(r["story_structure"], story_ids, r["id"])
        # the one-size spine is not the structure of the industry samples
        vt = {r["id"]: r for r in rows("video-types.csv")}
        self.assertNotEqual(vt["retail-store-short"]["story_structure"], "hook-proof-points-payoff-cta")
        with open(os.path.join(ROOT, "catalog", "industries.json"), encoding="utf-8") as f:
            inds = json.load(f)["industries"]
        self.assertEqual(sorted(i["id"] for i in inds), sorted(INDUSTRIES))
        for ind in inds:
            for rec in ind["recipes"]:
                self.assertIn(rec.get("script_style"), ids, (ind["id"], rec["type"]))

    def test_beat_sheets(self):
        for r in rows("story-structures.csv"):
            self.assertIn(r["format"], ("short", "long", "both"), r["id"])
            for col, n in B.SHEET_COLS:
                b = B.parse_timed_beats(r[col])
                self.assertGreaterEqual(len(b), 3, (r["id"], col))
                self.assertEqual(b[0]["t0"], 0, (r["id"], col))
                self.assertEqual(b[-1]["t1"], n, (r["id"], col))
                for a, c in zip(b, b[1:]):
                    self.assertEqual(a["t1"], c["t0"], (r["id"], col))
                self.assertAlmostEqual(sum(x["pct"] for x in b), 100.0, places=6)
                self.assertTrue(b[0]["t1"] <= 5, (r["id"], col, "hook too late"))

    def test_hooks_per_industry_and_anti_patterns(self):
        hooks = rows("hooks.csv")
        for ind in INDUSTRIES:
            mine = [h for h in hooks if ind in K.split_list(h["industries"]) and not h["anti_pattern"]]
            self.assertGreaterEqual(len(mine), 3, ind)
        new = [h for h in hooks if h["on_screen_vi"]]
        self.assertGreaterEqual(len(new), 30)
        for h in new:
            self.assertTrue(h["example_vi"] and h["example_en"] and h["visual"], h["id"])
        anti = [h for h in hooks if h["anti_pattern"] == "yes"]
        self.assertGreaterEqual(len(anti), 5)
        self.assertIn("anti-brand-first", {h["id"] for h in anti})

    def test_cliches(self):
        cl = rows("script-cliches.csv")
        self.assertGreaterEqual(len(cl), 25)
        for r in cl:
            self.assertIn(r["level"], ("error", "warn"), r["id"])
            self.assertIn(r["lang"], ("vi", "en"), r["id"])
            self.assertTrue(r["match"] and r["why"] and (r["better_vi"] or r["better_en"]), r["id"])
        langs = {(r["lang"], r["kind"]) for r in cl}
        for need in (("vi", "greeting"), ("en", "greeting"), ("vi", "cliche"), ("en", "cliche"), ("vi", "generic-cta")):
            self.assertIn(need, langs)

    def test_search_domains(self):
        self.assertEqual(K.canon_domain("script-styles"), "script")
        self.assertEqual(K.canon_domain("cliche"), "cliches")
        self.assertEqual(KB.detect_domain("kiểu kịch bản pov")[0], "script")
        self.assertEqual(KB.detect_domain("sáo ngữ quảng cáo")[0], "cliches")
        self.assertEqual(KB.detect_domain("cấu trúc câu chuyện quy trình")[0], "story")
        res = KB.search("khong loi dan chi chu", "script", 3)
        self.assertIn(res["results"][0]["row"]["id"], ("text-only-music", "sensory-asmr"))
        res = KB.search("giai phap toi uu", "cliches", 1)
        self.assertEqual(res["results"][0]["row"]["id"], "cliche-giai-phap")


class TestIndustries(unittest.TestCase):
    def test_resolve_exposes_script_style(self):
        import industries as IND
        data = IND.resolve()
        rec = {r["type"]: r for i in data for r in i["recipes"]}
        self.assertEqual(rec["retail-store-short"]["script_style"], "talk-to-one-friend")
        self.assertEqual(rec["real-estate-walkthrough-short"]["script_style"], "property-advisor-vo")
        self.assertEqual(rec["real-estate-walkthrough-short"]["story"]["id"], "re-lifestyle-turn-price")


class TestRules(unittest.TestCase):
    def test_scr_rules_and_cancelled_sto02(self):
        rules = {r["id"]: r for r in K.parse_rules(RULES)}
        for i in ("SCR-01", "SCR-02", "SCR-03", "SCR-04", "SCR-05", "SCR-06", "STO-04"):
            self.assertIn(i, rules)
            self.assertIn(rules[i]["level"], ("Bắt buộc", "Khuyến nghị"))
        if "STO-02" in rules:                                                  # «Hủy» rules live only in the Pro rulebook
            self.assertEqual(rules["STO-02"]["level"], "Hủy")
        if os.path.exists(os.path.join(ROOT, "RULES-CHANGELOG.md")):          # the changelog is Pro-only
            with open(os.path.join(ROOT, "RULES-CHANGELOG.md"), encoding="utf-8") as f:
                log = f.read()
            self.assertIn("| 2026-11-17 | SCR-01 |", log)


class TestBrainstormScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = K.KB(DATA, RULES)

    def bs(self, brief, **kw):
        b = B.Brainstorm(self.kb, brief, None, kw.get("platform", "tiktok"), kw.get("duration", 15), kw.get("lang", "vi"),
                         script_style=kw.get("script_style"))
        return b.run()

    def test_timed_sheets(self):
        b = B.parse_timed_beats("hook@0-2:x;find@2-7:y;cta@7-15:z")
        self.assertEqual([x["id"] for x in b], ["hook", "find", "cta"])
        self.assertAlmostEqual(b[1]["pct"], 5 * 100 / 15)
        row = {"beats_15": "a@0-5:x;b@5-15:y", "beats_60": "a@0-10:x;b@10-30:y;c@30-60:z"}
        self.assertEqual(B.pick_sheet(row, 20)[0], "beats_15")
        self.assertEqual(B.pick_sheet(row, 45)[0], "beats_60")
        self.assertEqual(B.pick_sheet({}, 15), (None, []))
        self.assertEqual(B.short_text("Miễn phí lắp đặt cho đơn đặt", "vi"), "MIỄN PHÍ LẮP ĐẶT")

    def test_retail_gets_a_conversational_script_brief(self):
        r = self.bs("Short 15 giây cho cửa hàng bán lẻ hàng mới về, có lời dẫn")
        self.assertEqual(r["video_type"]["row"]["id"], "retail-store-short")
        # SCR-09 (2026-11-27): new arrivals in a shop = genre «giới thiệu» → presenter-intro, never «talking to one friend»
        self.assertEqual(r["genre"]["id"], "gioi-thieu")
        self.assertEqual(r["script_style"]["row"]["id"], "presenter-intro")
        self.assertIn(r["story"]["row"]["id"], K.split_list(r["script_style"]["row"]["structures"]))
        self.assertEqual(r["story"]["sheet"], "beats_15")
        sc = r["script"]
        self.assertEqual(sc["style"], "presenter-intro")
        self.assertEqual(len(sc["hooks"]), 3)
        for h in sc["hooks"]:
            self.assertTrue(h["verbal"] and h["visual"] and h["text"], h)
        types = [o["row"]["type"] for o in r["hooks"]["options"]]
        self.assertEqual(len(types), len(set(types)))
        self.assertTrue(all(o["row"].get("anti_pattern") != "yes" for o in r["hooks"]["options"]))
        self.assertTrue(sc["avoid_words"])
        self.assertTrue(sc["beat_sheet"][0]["end"] <= 3.5)
        self.assertNotIn("STO-02", [x.get("id") for x in r["rules"]])
        self.assertIn("SCR-02", [x.get("id") for x in r["rules"]])
        plan = B.make_plan(r, "x", "brands/_demo-sales/brand.json")
        self.assertEqual(plan["script"]["style"], "presenter-intro")
        self.assertEqual((plan["script"]["genre"], plan["script"]["delivery"]), ("gioi-thieu", "presenter"))
        self.assertEqual(plan["_draft"]["script"]["beat_sheet"][0]["id"], "hook")
        md = B.render_md(r)
        self.assertIn("Kịch bản – cách video nói", md)
        self.assertIn("Chữ trên hình", md)

    def test_real_estate_advisor_and_rehook_for_30s(self):
        # learned from the user's real-estate references (SCR-07): advisor voice, lifestyle → turn → price payoff
        r = self.bs("Short giới thiệu căn hộ mẫu dự án bất động sản", duration=30, lang="en")
        self.assertEqual(r["script_style"]["row"]["id"], "property-advisor-vo")
        self.assertEqual(r["story"]["row"]["id"], "re-lifestyle-turn-price")
        self.assertTrue(any("re-hook" in x["what"] for x in r["script"]["retention"]))
        self.assertIn("Script brief", B.render_md(r))

    def test_text_only_override(self):
        r = self.bs("Short món ăn sáng", script_style="sensory-asmr")
        self.assertEqual(r["script_style"]["row"]["id"], "sensory-asmr")
        self.assertTrue(all(b["word_budget"] == 0 for b in r["beats"]))
        self.assertEqual(r["script"]["budget_total"], 0)
        self.assertIn("chữ trên hình", r["beats"][0]["narration"])

    def test_brief_cue_beats_default_style(self):
        r = self.bs("Short cửa hàng bán lẻ, không lời dẫn, chỉ chữ và nhạc")
        self.assertEqual(r["script_style"]["row"]["voice"], "text-only")


if __name__ == "__main__":
    unittest.main()
