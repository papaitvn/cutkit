"""Fixes found while re-rendering the industry samples with the new scripts (2026-11-17):
STT compare (VO-02) understands numbers and transliterated names; --lang en resolves brand.en.json values;
caption/hook text boxes follow the real layout (VIS-07 measurement); stacked diacritics in hf-hook (VIS-05);
whip never shows the black background (FTG-01); optional end-card address (SCR-06)."""
import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import qa  # noqa: E402
import project as P  # noqa: E402



def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


class SttCompare(unittest.TestCase):
    def test_digits_match_spoken_numbers(self):
        self.assertEqual(qa.stt_compare(["7", "giờ", "sáng,"], ["Bảy", "giờ", "sáng."], "vi")[0], 1.0)
        self.assertEqual(qa.stt_compare(["số", "8", "đường"], ["số", "tám", "đường"], "vi")[0], 1.0)
        self.assertEqual(qa.stt_compare(["8", "Lollo", "Street"], ["eight", "Lollo", "Street"], "en")[0], 1.0)
        self.assertEqual(qa.stt_compare(["21"], ["twenty-one"], "en")[0], 1.0)
        self.assertEqual(qa.spoken_number(125, "vi"), ["một", "trăm", "hai", "mươi", "năm"])
        self.assertEqual(qa.stt_compare(["24"], ["hai", "mươi", "tư"], "vi")[0], 1.0)

    def test_transliterated_invented_name_is_not_a_lost_word(self):
        r, diff = qa.stt_compare("Ghé Tiệm Lollo, số 8 đường Lollo".split(), "Ghé tiệm lô lô số tám đường lô lô".split(), "vi")
        self.assertEqual((r, diff), (1.0, []))
        self.assertEqual(qa.stt_compare(["Lollo", "Mart"], ["Lolo", "Mart"], "en")[0], 1.0)

    def test_real_errors_still_fail(self):
        self.assertLess(qa.stt_compare(["ghé", "tiệm"], ["ghe", "tiem"], "vi")[0], 1.0)     # wrong tones (VO-01)
        self.assertLess(qa.stt_compare(["định"], ["vịn"], "vi")[0], 1.0)
        self.assertLess(qa.stt_compare(["cat"], ["cut"], "en")[0], 1.0)
        r, diff = qa.stt_compare(["mua", "một", "cái"], ["mua", "cái"], "vi")
        self.assertLess(r, 1.0)
        self.assertTrue(diff)

    def test_dash_tokens_ignored(self):
        self.assertEqual(qa.stt_compare(["Lights", "off", "–", "and"], ["Lights", "off,", "and"], "en")[0], 1.0)


class BrandLanguageFile(unittest.TestCase):
    def test_lang_en_reads_brand_en_json(self):
        res = P.resolve(None, None, None, "en", "_demo-sales")
        self.assertEqual(P.get(res, "cta"), "VISIT THE SHOP")
        self.assertEqual(res["values"]["lang"]["value"], "en")
        self.assertEqual(P.get(P.resolve(None, None, None, "vi", "_demo-sales"), "cta"), "GHÉ TIỆM NGAY")



if __name__ == "__main__":
    unittest.main()
