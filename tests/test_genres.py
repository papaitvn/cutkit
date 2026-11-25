"""SCR-09: giọng văn mặc định theo thể loại (data/genres.csv) – chọn thể loại, look.json › voice.genre, script_check theo thể loại.

Run: .venv/bin/python -m unittest tests.test_genres -v   (from the kit root, or discover -s tests)
"""
import csv
import json
import os
import unittest

from kbtest_util import ROOT

import script_check as SC
from cutkit.kb import genres as GN
from cutkit.kb import kbcore as K

DATA = os.path.join(ROOT, "data")
DELIVERY_KEYS = {"presenter", "review", "news", "hype", "lively", "explainer", "corporate", "gentle", "storytelling"}


def rows(name):
    with open(os.path.join(DATA, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def run(text, genre, duration=30):
    return SC.check(SC.parse_script(text), "vi", [], duration, None, None, genre=genre)


class TestGenreData(unittest.TestCase):
    def test_columns_and_links(self):
        gs = rows("genres.csv")
        self.assertGreaterEqual(len(gs), 10)
        styles = {r["id"] for r in rows("script-styles.csv")}
        vts = {r["id"] for r in rows("video-types.csv")}
        for r in gs:
            for k in ("id", "name", "name_vi", "when", "beats", "sentence_rules_vi", "hook_rule", "hook_check", "must_have",
                      "banned", "cta_rule", "delivery", "script_style", "example_vi_30s", "example_en", "keywords_vi",
                      "sources", "confidence"):
                self.assertTrue(r.get(k), (r["id"], k))
            self.assertIn(r["delivery"], DELIVERY_KEYS, r["id"])
            self.assertIn(r["script_style"], styles, r["id"])
            for v in K.split_list(r["video_types"]):
                self.assertIn(v, vts, (r["id"], v))
            # every example passes its own genre's check without errors
            res = run(r["example_vi_30s"], r["id"])
            self.assertEqual(res["errors"], [], (r["id"], res["errors"]))
            self.assertFalse([w for w in res["warnings"] if w.startswith("SCR-09")], r["id"])

    def test_delivery_keys_match_voice(self):
        from cutkit.pipeline import voice as VO
        self.assertTrue(DELIVERY_KEYS <= set(VO.DELIVERY))

    def test_every_look_has_a_genre(self):
        ids = {r["id"] for r in rows("genres.csv")}
        looks = os.path.join(ROOT, "looks")
        n = 0
        for d in sorted(os.listdir(looks)):
            p = os.path.join(looks, d, "look.json")
            if not os.path.isfile(p):
                continue
            with open(p, encoding="utf-8") as f:
                v = json.load(f).get("voice") or {}
            self.assertIn(v.get("genre"), ids, d)
            n += 1
        self.assertGreaterEqual(n, 15)            # Free ships 15 styles, Studio all of them – every one present has a genre


class TestGenreChoice(unittest.TestCase):
    def test_brief_cues(self):
        self.assertEqual(GN.choose("Video quảng bá dịch vụ dán PPF cho ô tô")["id"], "quang-cao-dich-vu")
        self.assertEqual(GN.choose("Video giới thiệu tin rao bán căn hộ 2PN")["id"], "gioi-thieu")
        self.assertEqual(GN.choose("Review iPhone Duo so với Galaxy Z Fold8")["id"], "review")
        self.assertEqual(GN.choose("Lịch nghỉ Tết 2027 theo thông báo của Bộ Nội vụ")["id"], "ban-tin")
        self.assertEqual(GN.choose("Flash sale giảm 30% cuối tuần")["id"], "khuyen-mai")

    def test_negated_cue_does_not_count(self):
        g = GN.choose("Quảng bá dịch vụ rửa xe. Không khuyến mãi, không giá.")
        self.assertEqual(g["id"], "quang-cao-dich-vu")
        self.assertNotIn("khuyen-mai", GN.cue_hits("không khuyến mãi"))

    def test_longer_cue_wins(self):
        hits = GN.cue_hits("video giới thiệu công ty xây dựng")
        self.assertIn("doanh-nghiep", hits)
        self.assertNotIn("gioi-thieu", hits)

    def test_look_default_and_delivery(self):
        if os.path.isfile(os.path.join(ROOT, "looks", "xe-may", "look.json")):     # Studio style – absent from Free
            g = GN.choose("Video dọc cho tiệm", look_id="xe-may")
            self.assertEqual((g["id"], g["source"]), ("quang-cao-dich-vu", "look"))
        g = GN.choose("Video dọc", look_id="dap-hop")
        self.assertEqual((g["id"], g["delivery"]), ("review", "review"))
        # brief cue beats the look's genre; the genre's delivery wins over the look's
        g = GN.choose("Video giảm giá 50% dịp Tết", look_id="tet")
        self.assertEqual((g["id"], g["source"], g["delivery"]), ("khuyen-mai", "brief", "hype"))

    def test_video_type_then_never_storytelling_by_default(self):
        self.assertEqual(GN.choose("abc", vt_id="product-comparison-short")["id"], "review")
        g = GN.choose("abc xyz")
        self.assertEqual(g["id"], "gioi-thieu")
        self.assertNotEqual(GN.choose("abc", script_style="story-with-turn")["id"], "ke-chuyen")
        self.assertEqual(GN.choose("Kể chuyện thương hiệu tiệm bánh")["id"], "ke-chuyen")


class TestGenreCheck(unittest.TestCase):
    def test_service_ad_bans_melodrama(self):
        r = run("Xe mới, vết xước đầu tiên là đau nhất. Đá văng trên đường. Nhắn tin để được tư vấn.", "quang-cao-dich-vu")
        self.assertTrue(any("SCR-09" in e and "đau nhất" in e for e in r["errors"]))
        self.assertTrue(any("SCR-09" in w and "tên dịch vụ" in w for w in r["warnings"]))
        r = run("Dán PPF – sơn xe không sợ đá văng. Lớp phim trong suốt. Nhắn tin để được tư vấn.", "quang-cao-dich-vu")
        self.assertEqual(r["errors"], [])
        self.assertFalse([w for w in r["warnings"] if "SCR-09" in w or "chưa có móc" in w])

    def test_news_needs_fact_and_source(self):
        r = run("Tết năm nay vui lắm. Mọi người háo hức. Lưu lại nhé.", "ban-tin")
        self.assertTrue(any("ngày/con số" in w for w in r["warnings"]))
        self.assertTrue(any("nguồn" in w for w in r["warnings"]))
        r = run("Mình nghĩ Tết năm nay được nghỉ bảy ngày.", "ban-tin")
        self.assertTrue(any("mình nghĩ" in e for e in r["errors"]))
        r = run("Công chức nghỉ Tết bảy ngày, từ 4/2 đến 10/2. Theo Thông báo 11483 của Bộ Nội vụ. Lưu lại nhé.", "ban-tin")
        self.assertFalse([w for w in r["warnings"] if "SCR-09" in w or "SCR-05" in w])

    def test_review_needs_verdict(self):
        r = run("Máy A nặng 254 g. Máy B nặng 201 g. Pin ngang nhau. Bình luận nhé.", "review")
        self.assertTrue(any("câu hỏi kết luận" in w for w in r["warnings"]))
        self.assertTrue(any("kết luận" in w and "trước lời kêu gọi" in w for w in r["warnings"]))
        r = run("Máy A hay máy B – mua máy nào? Máy B nhẹ hơn 53 gam. Cần máy nhẹ thì chọn B. Bình luận nhé.", "review")
        self.assertFalse([w for w in r["warnings"] if "SCR-09" in w])

    def test_plan_and_cli(self):
        plan = {"duration": 15, "script": {"style": "service-ad", "genre": "quang-cao-dich-vu"},
                "audio": {"voice": [{"text": "Bạn có biết sơn xe dễ xước?"}, {"text": "Nhắn tin để được tư vấn."}]}}
        self.assertTrue(any("SCR-09" in e for e in SC.check_plan(plan)["errors"]))
        self.assertEqual(SC.check_plan({"duration": 15, "audio": {"voice": [{"text": "Bạn có biết sơn xe dễ xước?"}]},
                                        "script": {"style": "service-ad"}})["errors"], [])
