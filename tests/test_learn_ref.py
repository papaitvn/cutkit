"""Tests for learning from reference videos (SCR-07): scripts/learn_ref.py, the `refs` KB domain, brainstorm's reference
block and script_check's SCR-07 warnings. No network: a tiny ffmpeg-generated video, mocked STT, a fake yt-dlp.

Run: .venv/bin/python -m unittest discover -s tests -v
"""
import argparse
import csv
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest import mock

from kbtest_util import PY, ROOT, SCRIPTS

import brainstorm as B
import kbcore as K
import learn_ref as LR
import script_check as SC

DATA = os.path.join(ROOT, "data")
RULES = os.path.join(ROOT, "RULES.md")
HAS_FFMPEG = shutil.which("ffmpeg") is not None

WORDS = [{"w": w, "s": s, "e": e} for w, s, e in (
    ("Căn", 0.2, 0.4), ("góc", 0.4, 0.6), ("này", 0.6, 0.8), ("giá", 0.8, 1.0), ("bao", 1.0, 1.2), ("nhiêu?", 1.2, 1.5),
    ("Ba", 2.2, 2.4), ("phút", 2.4, 2.6), ("ra", 2.6, 2.8), ("biển.", 2.8, 3.1))]


def make_video(path, segs=(("white", 1.0), ("black", 1.5), ("gray", 1.0))):
    """Solid-colour segments (hard cuts) + a sine tone, 160x284 vertical."""
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for c, d in segs:
        args += ["-f", "lavfi", "-i", f"color=c={c}:s=160x284:d={d}:r=25"]
    total = sum(d for _, d in segs)
    args += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={total}"]
    n = len(segs)
    fc = "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"
    args += ["-filter_complex", fc, "-map", "[v]", "-map", f"{n}:a", "-pix_fmt", "yuv420p", "-c:v", "libx264",
             "-c:a", "aac", "-shortest", path]
    subprocess.run(args, check=True)
    return path


def ns(**kw):
    return argparse.Namespace(**kw)


def pattern(**over):
    p = {"industry": "real-estate", "format": "short", "strength": "strong", "narration_mode": "vo",
         "speaker": "AI voice-over, no presenter", "register_vi": "mình–bạn, casual", "hook_type": "price-question",
         "hook_pattern": "Ask what one specific thing costs, answer later", "beats": ["hook@0-3: price question",
                                                                                    "proof@3-10: one fact", "cta@10-15: book"],
         "turn": "the price is lower than the view suggests", "facts_density": "high – price, distance, legal status",
         "reason_to_act": "limited first-phase units", "cta_style": "book a viewing, number on end card",
         "pace": "1.4 s median shot", "why_it_works": "opens a money loop and closes it with a number"}
    p.update(over)
    return p


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg missing")
class TestLearnRefPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cutkit-lr-")
        self.home = os.path.join(self.tmp, "home")
        self.data = os.path.join(self.tmp, "data")
        os.makedirs(self.data)
        self.env = mock.patch.dict(os.environ, {"CUTKIT_HOME": self.home, "CUTKIT_DATA": self.data})
        self.env.start()
        self.video = make_video(os.path.join(self.tmp, "clip.mp4"))

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def add(self, src=None, **kw):
        with redirect_stdout(StringIO()):
            return LR.cmd_add(ns(source=src or self.video, industry=kw.get("industry", "real-estate"),
                                 note=kw.get("note", "likes the price hook"), id=kw.get("id", "t1"), symlink=False))

    def analyze(self, rid="t1", words=WORDS):
        def fake_stt(video, out_json, lang):
            d = {"text": " ".join(w["w"] for w in words), "language": "vie", "words": words}
            with open(out_json, "w", encoding="utf-8") as f:
                json.dump(d, f)
            return d
        with mock.patch.object(LR, "stt_words", side_effect=fake_stt) as m, redirect_stdout(StringIO()):
            res = LR.cmd_analyze(ns(id=rid, lang="vi", no_stt=False, redo_stt=False, scene=0.3))
        return res, m

    def test_add_local_file_stays_outside_kit(self):
        rid = self.add()
        d = os.path.join(self.home, "refs", rid)
        self.assertTrue(os.path.exists(os.path.join(d, "video.mp4")))
        meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
        self.assertEqual(meta["industry"], "real-estate")
        self.assertEqual(meta["user_note"], "likes the price hook")
        self.assertEqual(meta["source"], "file")
        self.assertAlmostEqual(meta["duration"], 3.5, delta=0.2)
        self.assertFalse(d.startswith(ROOT + os.sep))

    def test_add_refuses_missing_file(self):
        with self.assertRaises(SystemExit), redirect_stdout(StringIO()), mock.patch("sys.stderr", StringIO()):
            LR.cmd_add(ns(source=os.path.join(self.tmp, "nope.mp4"), industry="", note="", id="", symlink=False))

    def test_analyze_shots_sheets_audio(self):
        self.add()
        res, m = self.analyze()
        m.assert_called_once()
        d = os.path.join(self.home, "refs", "t1")
        self.assertEqual(len(res["shots"]), 3)
        starts = [s["start"] for s in res["shots"]]
        self.assertAlmostEqual(starts[1], 1.0, delta=0.1)
        self.assertAlmostEqual(starts[2], 2.5, delta=0.1)
        self.assertEqual(res["shot_stats"]["n"], 3)
        self.assertIn("sheet_first3s.jpg", res["sheets"])
        self.assertIn("sheet_shots_01.jpg", res["sheets"])
        for s in res["sheets"]:
            self.assertTrue(os.path.getsize(os.path.join(d, s)) > 1000, s)
        au = res["audio"]
        self.assertEqual(au["unit"], "syllables")
        self.assertEqual(au["units"], 10)
        self.assertGreater(au["speech_rate"], 3)
        self.assertEqual(au["n_pauses"], 1)
        self.assertIn("music_likely", au)
        self.assertIn("giá", res["first3s"]["words"])
        self.assertTrue(os.path.exists(os.path.join(d, "analysis.json")))
        # second run reuses transcript.json (no second STT call)
        with mock.patch.object(LR, "stt_words") as m2, redirect_stdout(StringIO()):
            LR.cmd_analyze(ns(id="t1", lang="vi", no_stt=False, redo_stt=False, scene=0.3))
        m2.assert_not_called()

    def test_notes_and_template(self):
        self.add()
        self.analyze()
        buf = StringIO()
        with redirect_stdout(buf):
            LR.cmd_notes(ns(id="t1"))
        md = buf.getvalue()
        for needle in ("## Pacing numbers", "## First 3 s", "## Timed transcript", "## Shot list", "sheet_first3s.jpg",
                       "Hook 0–3 s", "Xưng hô", "The turn", "Reason to act", "Editing / effects", "giá bao nhiêu?"):
            self.assertIn(needle, md)
        tpl = json.load(open(os.path.join(self.home, "refs", "t1", "pattern.template.json"), encoding="utf-8"))
        self.assertEqual(tpl["format"], "short")
        self.assertIn("cuts/min", tpl["pace"])

    def test_save_validates_and_writes_csv(self):
        self.add()
        self.analyze()
        pp = os.path.join(self.tmp, "p.json")
        # verbatim copy of ≥ 9 words is refused
        long_words = [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate(
            "căn hộ này nhìn thẳng ra biển và chỉ cách trung tâm mười phút".split())]
        self.analyze(words=long_words)
        os.remove(os.path.join(self.home, "refs", "t1", "transcript.json"))
        self.analyze(words=long_words)
        json.dump(pattern(hook_pattern="căn hộ này nhìn thẳng ra biển và chỉ cách trung tâm"), open(pp, "w"))
        with self.assertRaises(SystemExit), redirect_stdout(StringIO()), mock.patch("sys.stderr", StringIO()):
            LR.cmd_save(ns(id="t1", pattern=pp))
        # contact details are refused
        json.dump(pattern(cta_style="call 0901 234 567 now"), open(pp, "w"))
        with self.assertRaises(SystemExit), redirect_stdout(StringIO()), mock.patch("sys.stderr", StringIO()):
            LR.cmd_save(ns(id="t1", pattern=pp))
        # missing fields are refused
        json.dump({"industry": "real-estate"}, open(pp, "w"))
        with self.assertRaises(SystemExit), redirect_stdout(StringIO()), mock.patch("sys.stderr", StringIO()):
            LR.cmd_save(ns(id="t1", pattern=pp))
        # a valid pattern is saved; saving again replaces the row
        json.dump(pattern(), open(pp, "w"))
        with redirect_stdout(StringIO()):
            LR.cmd_save(ns(id="t1", pattern=pp))
            LR.cmd_save(ns(id="t1", pattern=pp))
        rows = list(csv.DictReader(open(os.path.join(self.data, "reference-patterns.csv"), encoding="utf-8")))
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["id"], "t1")
        self.assertEqual(r["source_url"], "local:t1")
        self.assertIn("hook@0-3", r["beats"])
        self.assertEqual(r["duration_s"], "4")
        self.assertEqual(list(rows[0].keys()), LR.FIELDS)
        buf = StringIO()
        with redirect_stdout(buf):
            out = LR.cmd_list(ns())
        self.assertEqual(out, [{"id": "t1", "analyzed": True, "saved": True}])

    def test_add_url_uses_ytdlp_and_trims_info(self):
        fake = os.path.join(self.tmp, "fake-ytdlp.py")
        with open(fake, "w") as f:
            f.write("#!" + sys.executable + "\n"
                    "import sys, os, shutil, json\n"
                    "out = sys.argv[sys.argv.index('-o') + 1]\n"
                    "d = os.path.dirname(out)\n"
                    f"shutil.copy({self.video!r}, os.path.join(d, 'video.mp4'))\n"
                    "json.dump({'title': 'T', 'channel': 'C', 'view_count': 1234, 'like_count': 5, 'duration': 3.5,\n"
                    "           'upload_date': '20260101', 'extractor_key': 'TikTok', 'formats': [1] * 50,\n"
                    "           'webpage_url': sys.argv[-1]}, open(os.path.join(d, 'video.info.json'), 'w'))\n")
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        with mock.patch.dict(os.environ, {"CUTKIT_YTDLP": fake}):
            cmd = LR.ytdlp_cmd("https://example.com/v/1", "/x")
            self.assertIn("https://example.com/v/1", cmd)
            self.assertTrue(any("height<=1080" in c for c in cmd))
            self.assertIn("--write-info-json", cmd)
            rid = self.add("https://example.com/v/1", id="u1")
        d = os.path.join(self.home, "refs", rid)
        meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
        self.assertEqual((meta["channel"], meta["views"], meta["platform"]), ("C", 1234, "TikTok"))
        self.assertNotIn("formats", meta)
        self.assertFalse([f for f in os.listdir(d) if f.endswith(".info.json")])


class TestLearnRefHelpers(unittest.TestCase):
    def test_shots_and_stats(self):
        sh = LR.shots_from_cuts([1.0, 2.5], 4.0)
        self.assertEqual([s["dur"] for s in sh], [1.0, 1.5, 1.5])
        st = LR.shot_stats(sh, 4.0)
        self.assertEqual(st["n"], 3)
        self.assertEqual(st["cuts_per_min"], 30.0)

    def test_phrases_split_on_pause_and_punctuation(self):
        ph = LR.phrases(WORDS)
        self.assertEqual([p["text"] for p in ph], ["Căn góc này giá bao nhiêu?", "Ba phút ra biển."])

    def test_validate_pattern(self):
        row, errs, _ = LR.validate_pattern(pattern(), "")
        self.assertEqual(errs, [])
        self.assertEqual(row["beats"], "hook@0-3: price question; proof@3-10: one fact; cta@10-15: book")
        _, errs, _ = LR.validate_pattern(pattern(narration_mode="podcast"), "")
        self.assertTrue(any("narration_mode" in e for e in errs))
        _, errs, _ = LR.validate_pattern(pattern(facts_density="lots"), "")
        self.assertTrue(errs)
        _, errs, _ = LR.validate_pattern(pattern(why_it_works='says «một hai ba bốn năm sáu bảy tám chín mười»'), "")
        self.assertTrue(any("trích dẫn" in e for e in errs))
        _, errs, _ = LR.validate_pattern(pattern(user_note="mail me a@b.co"), "")
        self.assertTrue(errs)

    def test_cli_help_and_list(self):
        r = subprocess.run([PY, "-I", os.path.join(SCRIPTS, "learn_ref.py"), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        for c in ("add", "analyze", "notes", "save", "list"):
            self.assertIn(c, r.stdout)

    def test_refs_are_gitignored(self):
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as f:
            self.assertIn("/refs/", f.read().split())


class TestRefsDomainAndBrainstorm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="cutkit-refkb-")
        for f in os.listdir(DATA):
            if f.endswith(".csv") and f != "reference-patterns.csv":
                shutil.copy(os.path.join(DATA, f), cls.tmp)
        rows = []
        for i, (ind, fmt, hook) in enumerate((("real-estate", "short", "price-first"), ("real-estate", "long", "market-view"),
                                              ("fnb", "short", "sizzle"))):
            row, errs, _ = LR.validate_pattern(pattern(industry=ind, format=fmt, hook_type=hook,
                                                       hook_pattern=f"{hook} opener variant {i}"), "")
            assert not errs, errs
            row.update({"id": f"r{i}", "name": f"{ind} {hook}", "name_vi": f"{ind} {hook}", "sources": "local:r",
                        "confidence": "medium", "keywords": "real estate;price" if ind == "real-estate" else "food",
                        "keywords_vi": "bất động sản;giá" if ind == "real-estate" else "món ăn"})
            rows.append(row)
        LR.write_rows(os.path.join(cls.tmp, "reference-patterns.csv"), rows)
        cls.kb = K.KB(cls.tmp, RULES)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_domain_registered_and_searchable(self):
        self.assertIn("refs", K.DOMAINS)
        self.assertEqual(K.canon_domain("references"), "refs")
        res = self.kb.search("bất động sản giá", "refs", 3)
        self.assertEqual(res["results"][0]["row"]["industry"], "real-estate")
        self.assertEqual(self.kb.detect_domain("video tham khảo bất động sản")[0], "refs")

    def test_brainstorm_shows_matching_references(self):
        b = B.Brainstorm(self.kb, "Short 30 giây giới thiệu căn hộ bất động sản view sông", None, "tiktok", 30, "vi")
        r = b.run()
        refs = r["script"]["refs"]
        self.assertTrue(refs)
        self.assertLessEqual(len(refs), 3)
        self.assertEqual(refs[0]["id"], "r0")          # same industry + short format first
        self.assertNotIn("r2", [x["id"] for x in refs])
        md = B.render_md(r)
        self.assertIn("Học từ video tham khảo (SCR-07)", md)
        self.assertIn("không chép", md.lower())

    def test_brainstorm_without_references_asks_for_links(self):
        kb = K.KB(DATA if not os.path.exists(os.path.join(DATA, "reference-patterns.csv")) else self.tmp, RULES)
        b = B.Brainstorm(kb, "Short 15 giây cho tiệm bánh, món mới", None, "tiktok", 15, "vi")
        r = b.run()
        md = B.render_md(r)
        self.assertIn("SCR-07", md)
        if not r["script"]["refs"]:
            self.assertIn("learn_ref.py add", md)


class TestScriptCheckSCR07(unittest.TestCase):
    KB = K.KB(DATA, RULES)

    def run_(self, text, lang="vi", duration=None, allow=False, brands=()):
        return SC.check(SC.parse_script(text), lang, list(brands), duration, None, self.KB, None, allow_trend=allow)

    def test_trend_words_in_vietnamese(self):
        r = self.run_("POV: bạn mở cửa căn hộ. Nắng chill lắm. Đặt lịch xem nhà ở số 12.")
        w = " ".join(r["warnings"])
        self.assertIn("SCR-07", w)
        self.assertIn("«pov»", w)
        self.assertIn("«chill»", w)
        r = self.run_("POV: bạn mở cửa căn hộ. Nắng chill lắm. Đặt lịch xem nhà ở số 12.", allow=True)
        self.assertFalse(any("nhãn trend" in x for x in r["warnings"]))
        r = self.run_("POV: you open the door. The light is great. Book a viewing at 12 Lollo Street.", "en")
        self.assertFalse(any("nhãn trend" in x for x in r["warnings"]))

    def test_no_concrete_detail(self):
        r = self.run_("Bạn mở cửa. Nắng vào phòng. Không gian thật đẹp. Ghé xem nha.")
        self.assertTrue(any("chi tiết cụ thể" in x for x in r["warnings"]))
        for ok in ("Bạn mở cửa. Ba phút ra bến sông. Không gian thật đẹp. Ghé xem nha.",
                   "Bạn mở cửa. Nắng vào phòng lúc 7 giờ. Không gian thật đẹp. Ghé xem nha.",
                   "Bạn mở cửa. Ngay sau nhà là sông Sài Gòn. Không gian thật đẹp. Ghé xem nha."):
            self.assertFalse(any("chi tiết cụ thể" in x for x in self.run_(ok)["warnings"]), ok)
        # the brand name alone is not a concrete detail
        r = self.run_("Bạn mở cửa. Aurelle đẹp lắm. Không gian thật thoáng. Ghé xem nha.", brands=["Aurelle"])
        self.assertTrue(any("chi tiết cụ thể" in x for x in r["warnings"]))

    def test_thin_script(self):
        thin = "Bạn mở cửa. Nắng vào phòng 3. Đặt lịch nha."
        r = self.run_(thin, duration=30)
        self.assertTrue(any("kịch bản mỏng" in x for x in r["warnings"]))
        self.assertFalse(any("kịch bản mỏng" in x for x in self.run_(thin, duration=5)["warnings"]))
        rich = ("Căn góc này giá bao nhiêu? Ba tỷ hai, sổ hồng riêng. Ra bến sông mất ba phút đi bộ. "
                "Nhưng điều mình thích là ban công hướng đông. Sáng nào nắng cũng vào tới bếp. "
                "Đợt đầu chỉ còn mười hai căn. Đặt lịch xem nhà thứ bảy này ở số 12 đường Lollo.")
        self.assertFalse(any("kịch bản mỏng" in x for x in self.run_(rich, duration=20)["warnings"]))

    def test_plan_flag_allows_trend_words(self):
        plan = {"duration": 15, "script": {"style": "pov-first-person", "allowTrendWords": True},
                "audio": {"voice": [{"text": "POV: bạn vừa mở cửa lúc 7 giờ."}, {"text": "Đặt lịch ở số 12 nha."}]}}
        self.assertFalse(any("nhãn trend" in x for x in SC.check_plan(plan)["warnings"]))
        plan["script"].pop("allowTrendWords")
        self.assertTrue(any("nhãn trend" in x for x in SC.check_plan(plan)["warnings"]))


if __name__ == "__main__":
    unittest.main()
