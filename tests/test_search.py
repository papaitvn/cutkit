"""Tests for scripts/kbcore.py + scripts/search.py (stdlib unittest).

Run: .venv/bin/python -m unittest discover -s tests -v
"""
import json
import os
import shutil
import subprocess
import unittest

from kbtest_util import FIX, PY, ROOT, SCRIPTS, make_data_dir

import kbcore as K


class TestFolding(unittest.TestCase):
    def test_fold_vietnamese(self):
        self.assertEqual(K.fold("Đổ bê tông"), "do be tong")
        self.assertEqual(K.fold("ĐƯỜNG KẺ Ợ"), "duong ke o")
        self.assertEqual(K.fold("phụ đề cụm nghĩa"), "phu de cum nghia")

    def test_fold_nfc_and_nfd_inputs_agree(self):
        import unicodedata
        s = "Thi công cốt thép"
        self.assertEqual(K.fold(unicodedata.normalize("NFD", s)), K.fold(unicodedata.normalize("NFC", s)))

    def test_tokens_have_bigrams_and_drop_stopwords(self):
        t = K.tokens("Đổ bê tông và cốt thép")
        self.assertIn("be_tong", t)
        self.assertIn("cot_thep", t)
        self.assertNotIn("va", t)

    def test_ranges_and_ratio(self):
        self.assertEqual(K.parse_range("30–60 s"), (30.0, 60.0))
        self.assertEqual(K.parse_ranges("9-15 for ads; 20-60 organic"), [(9.0, 15.0), (20.0, 60.0)])
        self.assertEqual(K.ratio("9:16 (recommended); 1:1 and 16:9 accepted"), "9:16")


class TestBM25(unittest.TestCase):
    def test_ranking_prefers_tf_and_rare_terms(self):
        docs = [K.tokens("concrete pour concrete slab"), K.tokens("concrete office"), K.tokens("office party")]
        bm = K.BM25(docs)
        s = bm.scores(K.query_weights("concrete"))
        self.assertGreater(s[0], s[1])
        self.assertEqual(s[2], 0)
        s2 = bm.scores(K.query_weights("party"))     # rare term
        self.assertGreater(s2[2], 0)
        self.assertEqual(max(range(3), key=lambda i: s2[i]), 2)

    def test_weighted_query(self):
        bm = K.BM25([K.tokens("drone wide"), K.tokens("close up")])
        q = {"drone": 1.0, "close": 0.1}
        s = bm.scores(q)
        self.assertGreater(s[0], s[1])


class TestKB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_data_dir()
        cls.kb = K.KB(cls.data, os.path.join(ROOT, "RULES.md"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.data, ignore_errors=True)

    def test_accentless_query_matches(self):
        res = self.kb.search("dong be tong", "video-types", 3)
        self.assertEqual(res["results"][0]["row"]["id"], "construction-process")

    def test_bilingual(self):
        en = self.kb.search("concrete pour rebar", "video-types", 1)["results"][0]["row"]["id"]
        vi = self.kb.search("đổ bê tông cốt thép", "video-types", 1)["results"][0]["row"]["id"]
        self.assertEqual(en, "construction-process")
        self.assertEqual(vi, "construction-process")
        # keywords_vi-only term
        self.assertEqual(self.kb.search("tuyển dụng", "video-types", 1)["results"][0]["row"]["id"],
                         "recruitment-short")

    def test_exact_id_first(self):
        res = self.kb.search("whip-pan", "transitions", 3)
        self.assertEqual(res["results"][0]["row"]["id"], "whip-pan")

    def test_domain_detection(self):
        cases = {
            "câu mở cho video tuyển dụng": "hooks",
            "phụ đề bao nhiêu chữ": "captions",
            "chuyển cảnh lia máy": "transitions",
            "luật về phụ đề": "rules",
            "phong cách điện ảnh": "style",
            "font tiếng Việt có dấu": "typography",
            "mẫu dựng remotion": "template",
            "tiktok safe zone": "platforms",
            "nhạc nền điện ảnh": "music",
            "cấu trúc câu chuyện quy trình": "story",
            "push in dolly": "camera",
            "callout overlay": "components",
        }
        for q, want in cases.items():
            self.assertEqual(self.kb.detect_domain(q)[0], want, q)

    def test_detection_fallback_by_coverage(self):
        d, _, method = self.kb.detect_domain("bơm cần xe bồn")
        self.assertEqual(method, "coverage")
        self.assertIn(d, K.DOMAINS)

    def test_auto_search_falls_back_when_domain_empty(self):
        data = make_data_dir(skip=("captions.csv",))
        try:
            kb = K.KB(data, os.path.join(ROOT, "RULES.md"))
            res = kb.search("phụ đề cụm nghĩa", None, 3)
            self.assertNotEqual(res["domain"], "captions")
            self.assertTrue(res["results"])
        finally:
            shutil.rmtree(data, ignore_errors=True)

    def test_missing_domain_reports_error(self):
        kb = K.KB(os.path.join(FIX, "nope"), os.path.join(ROOT, "RULES.md"))
        res = kb.search("hook", "hooks", 3)
        self.assertIn("error", res)

    def test_new_domains(self):
        self.assertEqual(self.kb.search("sang trọng nội thất", "style", 1)["results"][0]["row"]["id"], "luxury-calm")
        self.assertEqual(self.kb.search("remotion documentary", "template", 1)["results"][0]["row"]["id"], "doc-concrete-short")
        self.assertEqual(self.kb.search("serif sang trọng", "typography", 1)["results"][0]["row"]["id"], "playfair-be")
        self.assertEqual(K.canon_domain("styles"), "style")
        self.assertEqual(K.canon_domain("fonts"), "typography")

    def test_components_rows(self):
        res = self.kb.search("lia máy năng lượng", "components", 3)
        self.assertEqual(res["results"][0]["row"]["id"], "whip")


class TestRules(unittest.TestCase):
    def test_parse_rules_md(self):
        rows = K.parse_rules(os.path.join(ROOT, "RULES.md"))
        ids = [r["id"] for r in rows]
        self.assertIn("VO-01", ids)
        self.assertEqual(len(ids), len(set(ids)))
        rules = [r for r in rows if r["kind"] == "rule"]
        self.assertGreaterEqual(len(rules), 20)
        self.assertTrue(all(r["level"] in ("Bắt buộc", "Khuyến nghị", "Hủy") for r in rules))
        self.assertTrue(any("bịa" in r["rule"] for r in rules))

    def test_rules_search(self):
        kb = K.KB(os.path.join(FIX, "data"), os.path.join(ROOT, "RULES.md"))
        res = kb.search("elevenlabs language code tieng viet", "rules", 3)
        self.assertEqual(res["results"][0]["row"]["id"], "VO-01")


class TestCLI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_data_dir()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.data, ignore_errors=True)

    def run_cli(self, *args):
        return subprocess.run([PY, "-I", os.path.join(SCRIPTS, "search.py"), *args, "--data", self.data],
                              capture_output=True, text=True, cwd=ROOT)

    def test_json(self):
        r = self.run_cli("dong be tong", "--domain", "video-types", "-n", "2", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertEqual(d["domain"], "video-types")
        self.assertEqual(d["results"][0]["row"]["id"], "construction-process")

    def test_text_autodetect(self):
        r = self.run_cli("câu mở kết quả trước", "-n", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("hooks (auto-detected", r.stdout)
        self.assertIn("result-first", r.stdout)

    def test_list_and_bad_domain(self):
        r = self.run_cli("--list")
        self.assertIn("style", r.stdout)
        r = self.run_cli("x", "--domain", "nope")
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()


