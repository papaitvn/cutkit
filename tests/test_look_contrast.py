"""VIS-07 / VIS-08: contrast maths, style → look resolution, sample brands, format-aware video-type choice."""
import importlib.util
import json
import os
import sys
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import contrast as CT  # noqa: E402


PAST_CLIENT_ACCENT = "#db6d29"


class ContrastMaths(unittest.TestCase):
    def test_wcag_reference_values(self):
        self.assertAlmostEqual(CT.ratio(CT.lum_hex("#ffffff"), CT.lum_hex("#000000")), 21.0, places=2)
        self.assertAlmostEqual(CT.ratio(CT.lum_hex("#777777"), CT.lum_hex("#ffffff")), 4.48, places=2)

    def test_bright_background_gets_enough_help(self):
        for stats in [(0.6, 0.8, 0.95), (0.02, 0.4, 0.9), (0.0, 0.05, 0.12), (0.3, 0.3, 0.3)]:
            d = CT.plan_tone(stats, "#fbf8f2", "#24211d", "#f3eee6", "#1d1c1a", accent="#7a5b3a")
            self.assertGreaterEqual(d["ratio"], CT.AA, (stats, d))
            self.assertLessEqual(d["scrim"], CT.SCRIM_MAX)

    def test_dark_background_needs_no_scrim_for_light_text(self):
        d = CT.plan_tone((0.0, 0.02, 0.05), "#ffffff", "#1e1e1e", "#ffffff", "#000000")
        self.assertEqual((d["tone"], d["scrim"]), ("light", 0.0))

    def test_accent_only_when_it_passes(self):
        d = CT.plan_tone((0.7, 0.8, 0.9), "#ffffff", "#1e1e1e", "#ffffff", "#000000", accent=PAST_CLIENT_ACCENT)
        self.assertFalse(d["acc_ok"])            # orange small text on a bright room = the rejected case

    def test_measure_text_on_synthetic_frames(self):
        def letters(img, val):
            for x in range(60, 340, 40):         # letter-sized strokes
                img[80:120, x:x + 8] = val
                img[80:88, x:x + 24] = val
            return img
        bad = CT.measure_text(letters(np.full((200, 400, 3), 225, np.uint8), 255), [40, 40, 360, 160], "#ffffff")
        self.assertTrue(not bad["found"] or bad["ratio"] < CT.AA, bad)     # white text on a light wall → fails
        ok = CT.measure_text(letters(np.full((200, 400, 3), 30, np.uint8), 255), [40, 40, 360, 160], "#ffffff")
        self.assertTrue(ok["found"] and ok["ratio"] >= CT.AA, ok)



class SampleBrands(unittest.TestCase):
    def test_no_client_colours_in_sample_brands(self):
        bdir = os.path.join(ROOT, "brands")
        for slug in os.listdir(bdir):
            if not slug.startswith("_demo"):
                continue
            for f in os.listdir(os.path.join(bdir, slug)):
                if f.startswith("brand") and f.endswith(".json"):
                    b = json.load(open(os.path.join(bdir, slug, f), encoding="utf-8"))
                    self.assertNotIn(PAST_CLIENT_ACCENT, json.dumps(b).lower(), f"{slug}/{f}")
                    for k in ("display", "body"):
                        self.assertTrue(os.path.exists(os.path.join(bdir, slug, b["fonts"][k])), f"{slug}/{f} {k}")

    def test_real_estate_sample_brand_matches_style(self):
        b = json.load(open(os.path.join(ROOT, "brands", "_demo-realestate", "brand.json"), encoding="utf-8"))
        self.assertEqual(b["style"], "real-estate-premium")
        self.assertIn("real-estate", b["industries"])
        # accent used for text on the endcard paper must pass AA
        self.assertGreaterEqual(CT.ratio(CT.lum_hex(b["colors"]["primary"]), CT.lum_hex(b["colors"]["paper"])), CT.AA)


class VoiceLang(unittest.TestCase):
    def test_language_codes(self):
        spec = importlib.util.spec_from_file_location("voice", os.path.join(ROOT, "scripts", "voice.py"))
        V = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(V)
        self.assertEqual(V.LANGS["vi"]["code"], "vi")
        self.assertEqual(V.LANGS["en"]["code"], "en")


if __name__ == "__main__":
    unittest.main()


class BrainstormFormat(unittest.TestCase):
    def test_short_vertical_brief_picks_short_type_and_industry_brand(self):
        import brainstorm as B
        import kbcore as K
        kb = K.KB(None, None)
        bs = B.Brainstorm(kb, "Short 15 giây giới thiệu căn hộ mẫu cho một dự án bất động sản cao cấp, dọc 9:16, có lời dẫn, cho TikTok/Reels",
                          None, "tiktok", 15, "vi")
        res = bs.run()
        self.assertEqual(res["video_type"]["row"]["id"], "real-estate-walkthrough-short")
        self.assertEqual(res["style"]["row"]["id"], "real-estate-premium")
        self.assertEqual(B.sample_brand(res, "en"), ("_demo-realestate", "brands/_demo-realestate/brand.en.json"))
        plan = B.make_plan(res, "x", "brands/_demo-realestate/brand.json")
        self.assertEqual(plan["look"]["style"], "real-estate-premium")


class Counters(unittest.TestCase):
    def test_vis09_bare_counters_warned(self):
        import validate as VAL
        for bad in ("01 / 03", "1/3", "02", " 3 / 4 "):
            self.assertTrue(VAL.COUNTER_RE.match(bad), bad)
        for ok in ("Phòng 1", "Step 2", "120 m²", "2026", "3 PN"):
            self.assertFalse(VAL.COUNTER_RE.match(ok), ok)


CLIENT_HEXES = ("#db6d29", "#f05c24", "#0074b5")


class SalesSample(unittest.TestCase):
    """VIS-08 sales sample: own look (promo-retail-offer), own sample brand, offer numeral on a brand panel (VIS-07)."""


    def test_sales_sample_brand(self):
        import brand as BR
        bdir = os.path.join(ROOT, "brands", "_demo-sales")
        b = json.load(open(os.path.join(bdir, "brand.json"), encoding="utf-8"))
        self.assertEqual(b["style"], "promo-retail-offer")
        self.assertIn("sales", b["industries"])
        self.assertTrue(os.path.exists(os.path.join(bdir, b["logos"]["onDark"])))        # cta endcard sits on colors.dark
        c = b["colors"]
        self.assertGreaterEqual(CT.ratio(CT.lum_hex(c["ink"]), CT.lum_hex(c["primary"])), CT.AA)
        self.assertGreaterEqual(CT.ratio(CT.lum_hex(c["ink"]), CT.lum_hex(c["dark"])), CT.AA)
        for f in set(b["fonts"].values()):
            self.assertTrue(BR.vi_coverage(os.path.join(bdir, f))["ok"], f)
        for slug in ("_demo-sales", "_demo-realestate"):
            for f in ("brand.json", "brand.en.json"):
                txt = open(os.path.join(ROOT, "brands", slug, f), encoding="utf-8").read().lower()
                for h in CLIENT_HEXES:
                    self.assertNotIn(h, txt, f"{slug}/{f}")
        other = json.load(open(os.path.join(ROOT, "brands", "_demo-realestate", "brand.json"), encoding="utf-8"))
        self.assertNotEqual(other["colors"]["primary"], c["primary"])
        self.assertNotEqual(other["fonts"]["display"], b["fonts"]["display"])

    def test_bag_mark_draws(self):
        import demo_assets as DA
        im = DA.mark(120, (209, 15, 90), (28, 11, 51), "bag")
        self.assertIsNotNone(im.getbbox())
        self.assertIn("_demo-sales", DA.SAMPLE_BRANDS)


    def test_industry_recipe_points_at_sample(self):
        ind = json.load(open(os.path.join(ROOT, "catalog", "industries.json"), encoding="utf-8"))
        r = next(r for i in ind["industries"] if i["id"] == "sales" for r in i["recipes"] if r["type"] == "retail-store-short")
        self.assertEqual((r["brand"], r["style"], r["preview"]["sample"]), ("_demo-sales", "promo-retail-offer", "sales__retail-store-short"))

    def test_sales_brief_picks_retail_style_and_look_path(self):
        import brainstorm as B
        import kbcore as K
        bs = B.Brainstorm(K.KB(None, None), "Short 15 giây bán hàng cho một cửa hàng bán lẻ: hàng mới về, ưu đãi rõ ngay giây đầu, "
                          "sản phẩm cận cảnh, lời kêu gọi ghé cửa hàng; dọc 9:16, có lời dẫn, cho TikTok/Reels", None, "tiktok", 15, "vi")
        res = bs.run()
        self.assertEqual(res["video_type"]["row"]["id"], "retail-store-short")
        self.assertEqual(res["style"]["row"]["id"], "promo-retail-offer")
        self.assertEqual(res["template"]["template"], "look-hf")       # vertical → industry look (LOOK-01)
        self.assertEqual(B.sample_brand(res, "vi"), ("_demo-sales", "brands/_demo-sales/brand.json"))


class CutFrames(unittest.TestCase):
    def test_shot_files_carry_a_spare_frame(self):
        """FTG-01: an off-grid seam (start 5.867 > 176/30) must not run past the end of the previous shot's file."""
        import cut as CU
        for dur in (0.867, 0.6, 1.033, 2.533, 1.0):
            self.assertGreaterEqual(CU.out_frames(dur, 30) / 30, dur + 1e-3, dur)
        self.assertEqual(CU.out_frames(1.0, 30), 31)
