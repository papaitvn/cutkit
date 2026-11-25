"""VO-05: narration is one continuous take (voice.py --mode take, the default), word/section times come from the take's
alignment, words.py places takes (not lines) and writes timeline.audioVoice, a single bad line can be re-read and spliced
back into the take, and validate.py flags line-by-line narration. No network: the ElevenLabs call is mocked.

Run: .venv/bin/python -m unittest tests.test_voice_take -v
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import numpy as np  # noqa: E402

import dvcommon as C  # noqa: E402
import validate as VAL  # noqa: E402
import voice as V  # noqa: E402
import words as WO  # noqa: E402

HAS_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
SR = 44100
CH = 0.06          # fake narrator: 60 ms per character
PAUSE = 0.5        # … and 0.5 s of silence on every newline


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def fake_alignment(text):
    """Per-character times like ElevenLabs: speech on characters, silence on newlines. Like eleven_v3, the pause before
    a new line is (wrongly) attributed to the first character of that line."""
    cs, ce, t, pending = [], [], 0.0, 0.0
    for ch in text:
        if ch == "\n":
            cs.append(t)
            ce.append(t)
            pending += PAUSE
            continue
        start = t
        t += CH + pending
        cs.append(round(start, 4))
        ce.append(round(t, 4))
        pending = 0.0
    return {"characters": list(text), "character_start_times_seconds": cs, "character_end_times_seconds": ce}


def fake_audio(al, tail=0.3):
    """Tone where characters are spoken (after the pause that leads them), silence in the pauses."""
    dur = al["character_end_times_seconds"][-1] + tail
    x = np.zeros(int(dur * SR), dtype="float32")
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch == "\n":
            continue
        real_s = max(s, e - CH)       # the char itself is the last CH seconds of its span
        if ch.strip():
            i0, i1 = int(real_s * SR), int(e * SR)
            x[i0:i1] = 0.3 * np.sin(2 * np.pi * 180 * np.arange(i1 - i0) / SR)
    return x


class FakeTTS:
    def __init__(self, tmp):
        self.calls, self.tmp = [], tmp

    def __call__(self, text, voice_id, key, a, previous_text=None, next_text=None):
        self.calls.append({"text": text, "voice": voice_id, "prev": previous_text, "next": next_text})
        al = fake_alignment(text)
        p = os.path.join(self.tmp, f"fake{len(self.calls)}.mp3")
        V.write_mp3(fake_audio(al), p)
        with open(p, "rb") as f:
            return f.read(), al


SCRIPT = """## s1
Sáu giờ sáng, [softly] xe bê tông đã tới.

## s2
Nhưng chưa đổ ngay.

## s3
Kỹ sư kiểm tra phiếu giao hàng trước.
"""


def args(work, **kw):
    a = dict(lang="vi", voice_id="VOICE", stability=0.5, similarity=0.75, speed=1.0, seed=None, work=work,
             delivery="storytelling", tag="[warm, storytelling tone]", force=False, max_chars=V.MAX_CHARS,
             audition_sentences=2)
    a.update(kw)
    return argparse.Namespace(**a)


class TestScriptAndTakeText(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.script = os.path.join(self.tmp, "script.txt")
        write(self.script, SCRIPT)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_tags_are_spoken_but_not_captioned(self):
        secs = V.parse_script(self.script)
        self.assertEqual([s["id"] for s in secs], ["s1", "s2", "s3"])
        self.assertIn("[softly]", secs[0]["spoken"])
        self.assertEqual(secs[0]["text"], "Sáu giờ sáng, xe bê tông đã tới.")

    def test_one_take_by_default_split_only_at_paragraphs(self):
        secs = V.parse_script(self.script)
        self.assertEqual(len(V.split_takes(secs, "[t]")), 1)
        groups = V.split_takes(secs, "", max_chars=60)
        self.assertGreater(len(groups), 1)
        self.assertEqual([s["id"] for g in groups for s in g], ["s1", "s2", "s3"])   # whole paragraphs, in order

    def test_spans_and_words_skip_tags(self):
        secs = V.parse_script(self.script)
        text, spans = V.take_text(secs, "[warm]")
        self.assertTrue(text.startswith("[warm] "))
        for sid, c0, c1 in spans:
            self.assertEqual(text[c0:c1], next(s["spoken"] for s in secs if s["id"] == sid))
        al = fake_alignment(text)
        ws = V.words_in_range(al, spans[0][1], spans[0][2])
        self.assertEqual([w["w"] for w in ws], ["Sáu", "giờ", "sáng,", "xe", "bê", "tông", "đã", "tới."])

    def test_delivery_follows_script_style(self):
        for style, want in (("behind-the-scenes", "storytelling"), ("property-advisor-vo", "storytelling"),
                            ("listicle", "lively"), ("news-first", "plain")):
            write(os.path.join(self.tmp, "plan.json"), json.dumps({"script": {"style": style}}))
            self.assertEqual(V.resolve_delivery(argparse.Namespace(delivery="auto"), self.tmp), want, style)
        self.assertEqual(V.resolve_delivery(argparse.Namespace(delivery="plain"), self.tmp), "plain")
        self.assertEqual(V.DELIVERY["storytelling"]["stability"], 0.5)    # v3 "Natural", not "Robust"


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg needed")
class TestContinuousTake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.work = os.path.join(self.tmp, "w")
        os.makedirs(os.path.join(self.work, "voice"))
        self.script = os.path.join(self.tmp, "script.txt")
        write(self.script, SCRIPT)
        self.secs = V.parse_script(self.script)
        self.fake = FakeTTS(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def take(self, only=()):
        with mock.patch.object(V, "tts", self.fake):
            return V.run_take(self.secs, os.path.join(self.work, "voice"), "KEY", args(self.work), set(only))

    def test_whole_script_in_one_request(self):
        man = self.take()
        self.assertEqual(len(self.fake.calls), 1)
        self.assertTrue(self.fake.calls[0]["text"].startswith("[warm, storytelling tone] Sáu giờ sáng"))
        self.assertEqual(man["mode"], "take")
        self.assertEqual(len(man["takes"]), 1)
        self.assertEqual([s["id"] for s in man["sections"]], ["s1", "s2", "s3"])
        t = [(s["t0"], s["t1"]) for s in man["sections"]]
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(t, t[1:])))      # sections follow each other inside the take
        self.take()                                                          # cached: no second request
        self.assertEqual(len(self.fake.calls), 1)

    def test_words_places_the_take_not_the_lines(self):
        self.take()
        with mock.patch.object(sys, "argv", ["words.py", "--work", self.work, "--lead", "0.3"]):
            WO.main()
        tl = C.load_json(os.path.join(self.work, "timeline.json"))
        self.assertEqual(len(tl["audioVoice"]), 1)
        self.assertEqual(tl["audioVoice"][0]["src"], "voice/take1.mp3")
        self.assertEqual(tl["audioVoice"][0]["start"], 0.3)
        self.assertEqual([w["w"] for w in tl["words"]][:3], ["Sáu", "giờ", "sáng,"])
        self.assertNotIn("[softly]", " ".join(w["w"] for w in tl["words"]))
        self.assertEqual({w["sec"] for w in tl["words"]}, {"s1", "s2", "s3"})
        # refine: the first word of s2 starts when the tone starts, not at the start of the pause before it
        al = C.load_json(os.path.join(self.work, "voice", "take1.json"))
        raw = [w for w in V.words_in_range(al, 0, len(al["characters"]), 0.3) if w["w"] == "Nhưng"][0]
        got = [w for w in tl["words"] if w["w"] == "Nhưng"][0]
        self.assertGreater(got["s"] - raw["s"], PAUSE - 0.05)
        sec2 = [s for s in tl["voice"] if s["id"] == "s2"][0]
        self.assertAlmostEqual(sec2["start"], got["s"], places=3)

    def test_repair_one_line_splices_into_the_take(self):
        man = self.take()
        before = {s["id"]: s for s in man["sections"]}
        dur0 = man["takes"][0]["dur"]
        man2 = self.take(only=["s2"])
        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.fake.calls[1]["text"], "Nhưng chưa đổ ngay.")       # only the bad line is re-read
        self.assertIn("xe bê tông", self.fake.calls[1]["prev"])                    # neighbours sent as context
        self.assertIn("phiếu giao hàng", self.fake.calls[1]["next"])
        tk = man2["takes"][0]
        self.assertEqual(tk["repaired"], ["s2"])
        self.assertTrue(os.path.exists(os.path.join(self.work, "voice", "take1.orig.mp3")))
        al = C.load_json(os.path.join(self.work, "voice", "take1.json"))
        self.assertEqual("".join(al["characters"]), tk["text"])
        after = {s["id"]: s for s in man2["sections"]}
        self.assertAlmostEqual(after["s1"]["t0"], before["s1"]["t0"], places=2)    # audio before the line untouched
        self.assertLess(after["s2"]["t1"], after["s3"]["t0"])
        self.assertAlmostEqual(tk["dur"], dur0, delta=0.6)
        self.take()                                                                 # repaired take counts as current
        self.assertEqual(len(self.fake.calls), 2)

    def test_lines_mode_is_explicit_and_sends_context(self):
        with mock.patch.object(V, "tts", self.fake):
            V.run_lines(self.secs, os.path.join(self.work, "voice"), "KEY", args(self.work), set())
        self.assertEqual(len(self.fake.calls), 3)
        self.assertIsNone(self.fake.calls[0]["prev"])
        self.assertIn("Nhưng", self.fake.calls[2]["prev"])
        man = C.load_json(os.path.join(self.work, "voice", "manifest.json"))
        self.assertEqual(man["mode"], "lines")
        al = C.load_json(os.path.join(self.work, "voice", "s1.json"))
        self.assertTrue("".join(al["characters"]).startswith("Sáu"))               # tag stripped from the alignment


class TestRefineAndValidate(unittest.TestCase):
    def test_refine_moves_start_to_real_onset(self):
        x = np.zeros(SR * 2, dtype="float32")
        x[int(1.2 * SR):int(1.6 * SR)] = 0.3
        ws = V.refine_words([{"w": "Hai", "s": 0.8, "e": 1.6}], x, offset=0.0)
        self.assertAlmostEqual(ws[0]["s"], 1.2, delta=0.02)
        self.assertAlmostEqual(ws[0]["e"], 1.6, delta=0.02)
        keep = V.refine_words([{"w": "a", "s": 0.1, "e": 0.3}], x)                  # no speech inside: unchanged
        self.assertEqual(keep[0]["s"], 0.1)

    def test_validate_flags_take_placed_many_times_and_line_mode(self):
        tmp = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(tmp, "voice"))
            v = VAL.V()
            VAL.check_voice_takes({"voice": [{"src": "voice/take1.mp3", "start": 0.3}, {"src": "voice/take1.mp3", "start": 3}]}, tmp, v)
            self.assertTrue(any("VO-05" in e for e in v.errors))
            C.save_json(os.path.join(tmp, "voice", "manifest.json"), {"mode": "lines", "sections": [{"id": "s1"}, {"id": "s2"}]})
            v = VAL.V()
            VAL.check_voice_takes({"voice": [{"src": "voice/s1.mp3", "start": 0.3}, {"src": "voice/s2.mp3", "start": 3}]}, tmp, v)
            self.assertFalse(v.errors)
            self.assertTrue(any("VO-05" in w for w in v.warnings))
            C.save_json(os.path.join(tmp, "voice", "manifest.json"), {"mode": "take", "takes": [], "sections": [{"id": "s1"}]})
            v = VAL.V()
            VAL.check_voice_takes({"voice": [{"src": "voice/take1.mp3", "start": 0.3}]}, tmp, v)
            self.assertFalse(v.errors or v.warnings)
        finally:
            shutil.rmtree(tmp)

    def test_rules_and_docs_have_vo05(self):
        rules = read(os.path.join(ROOT, "RULES.md"))
        self.assertIn("| VO-05 |", rules)
        if os.path.exists(os.path.join(ROOT, "RULES-CHANGELOG.md")):          # the changelog is Pro-only
            self.assertIn("VO-05", read(os.path.join(ROOT, "RULES-CHANGELOG.md")))
        self.assertIn("audioVoice", read(os.path.join(ROOT, "PLAN_SCHEMA.md")))


if __name__ == "__main__":
    unittest.main()
