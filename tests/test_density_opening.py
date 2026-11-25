"""VIS-11 – designed opening + effect density for Remotion drafts (scripts/director.py, validate.py)."""
import copy, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import director as DIR   # noqa: E402
import validate as VAL   # noqa: E402
def synthetic(slug="t-video", n_beats=5, shots_per=5, style=None):
    roles = ["hook", "point", "problem", "result", "cta"][:n_beats]
    beats, shots, t, sid = [], [], 0.0, 0
    for i, r in enumerate(roles):
        k = 1 if r in ("hook", "cta") else shots_per
        dur = 2.4 * k
        beats.append({"id": ["hook", "steps", "turn", "result", "cta"][i], "role": r, "label": r, "purpose": r, "start": round(t, 2),
                      "end": round(t + dur, 2), "dur": dur, "has_endcard": r == "cta", "matches": [{"clip": {}}], "slots": 1})
        for j in range(k):
            sid += 1
            shots.append({"id": f"s{sid:02d}", "clip": "c", "start": round(t + 2.4 * j, 2), "dur": 2.4, "move": "in", "transitionIn": "cut"})
        t += dur
    plan = {"slug": slug, "template": "doc-concrete-short", "duration": round(t, 2), "shots": shots,
            "overlays": [{"type": "hook", "start": 0, "dur": 2.4, "props": {"lines": ["‹CÂU MỞ›"]}},
                         {"type": "endcard", "start": beats[-1]["start"], "dur": beats[-1]["dur"], "props": {}}]}
    res = {"beats": beats, "style": {"row": style or {"id": "industrial-engineering", "category": "technical"}},
           "video_type": {"row": {"id": "construction-progress-short", "category": "construction"}},
           "template": {"template": "doc-concrete-short", "mode": None, "engine": "remotion"}}
    return res, plan



def long_film(mode="chac-chan", style=None, slug="long-film"):
    """A 99 s film with only 5 beats – one of them 44 s long (the shape that produced 5 effects in 99 s)."""
    res, plan = synthetic(slug=slug, style=style)
    spans = [(0.0, 3.5), (3.5, 15.8), (15.8, 34.8), (34.8, 79.2), (79.2, 95.0), (95.0, 99.4)]
    roles = ["hook", "point", "point", "cred", "result", "cta"]
    beats, shots, sid = [], [], 0
    for i, ((a, b), r) in enumerate(zip(spans, roles)):
        beats.append({"id": f"b{i}", "role": r, "label": r, "purpose": r, "start": a, "end": b, "dur": b - a,
                      "has_endcard": r == "cta", "matches": [{"clip": {}}], "slots": 1})
        n = max(1, round((b - a) / 3.0))
        for j in range(n):
            sid += 1
            shots.append({"id": f"s{sid:02d}", "clip": f"c{sid}", "in": 0.5, "start": round(a + j * (b - a) / n, 2),
                          "dur": round((b - a) / n, 2), "move": "in", "transitionIn": "cut"})
    plan.update(duration=99.4, shots=shots, style=mode,
                overlays=[{"type": "hook", "start": 0, "dur": 3.0, "props": {"lines": ["‹CÂU MỞ›"]}},
                          {"type": "endcard", "start": 95.0, "dur": 4.4, "props": {}}])
    res["beats"] = beats
    res["template"]["mode"] = mode
    res["video_type"] = {"row": {"id": "event-recap", "category": "corporate"}}
    return res, plan


class Density(unittest.TestCase):
    def test_effects_follow_the_narration_not_the_beats(self):
        res, plan = long_film()
        rows, summary = DIR.direct(res, plan, "vi")
        d = summary["density"]
        self.assertLessEqual(d["maxGap"], 10.0, d)
        self.assertGreaterEqual(d["events"], 12, d)                       # before the fix: 5
        long_beat = next(r for r in rows if r["beat"] == "b3")
        self.assertGreaterEqual(len(long_beat["texts"]), 6, long_beat["texts"])   # 44 s beat → ≥ 6 effects, not 1

    def test_gentle_mode_is_slower_not_sparser(self):
        res, plan = long_film(mode="sang-trong", style={"id": "warm-lifestyle", "category": "luxury"})
        rows, summary = DIR.direct(res, plan, "vi")
        res2, plan2 = long_film()
        _, summary2 = DIR.direct(res2, plan2, "vi")
        self.assertGreaterEqual(summary["density"]["events"], summary2["density"]["events"] - 2)
        self.assertLessEqual(summary["density"]["maxGap"], 10.0)


    def test_no_placeholder_numbers_or_name_straps(self):
        res, plan = long_film()
        DIR.direct(res, plan, "vi")
        keys = [o.get("_effect", "") for o in plan["overlays"]]
        self.assertFalse([k for k in keys if "-stat-" in k or k.startswith("stat-")], keys)


class Opening(unittest.TestCase):
    def test_title_opening_for_event_films(self):
        res, plan = long_film()
        rows, summary = DIR.direct(res, plan, "vi")
        self.assertEqual(summary["opening"]["kind"], "title")
        self.assertGreaterEqual(len(summary["opening"]["devices"]), 3, summary["opening"])
        flashes = [s for s in plan["shots"] if s.get("_opening")]
        self.assertEqual(len(flashes), 3)
        self.assertTrue(all(s["dur"] <= 0.45 for s in flashes))
        first_text = min(o["start"] for o in plan["overlays"] if o["type"] != "endcard")
        self.assertLessEqual(first_text, 3.5)
        # timeline still continuous: the first main shot starts where the flashes end
        main = next(s for s in plan["shots"] if s.get("_openingMain"))
        self.assertAlmostEqual(main["start"], sum(s["dur"] for s in flashes), places=2)

    def test_social_ads_open_on_the_footage_hook(self):
        res, plan = long_film(mode="nang-luong")
        res["video_type"] = {"row": {"id": "retail-store-short", "category": "promo"}}
        res["style"] = {"row": {"id": "promo-retail-offer", "category": "social"}}
        _, summary = DIR.direct(res, plan, "vi")
        self.assertEqual(summary["opening"]["kind"], "hook")
        first = min((o for o in plan["overlays"] if o["type"] != "endcard"), key=lambda o: o["start"])
        self.assertNotEqual(first["type"], "ext", first)                  # no full-frame title card over a social hook
        self.assertLessEqual(first["start"], 1.5)
        self.assertGreaterEqual(len(summary["opening"]["devices"]), 3)


class Pace(unittest.TestCase):
    def test_long_shots_are_split_into_new_framings(self):
        """12 photos over 100 s used to give 9 s per photo; now no shot is longer than ~5 s and parts get another crop."""
        res, plan = long_film(mode="sang-trong")
        for s in plan["shots"]:
            pass
        plan["shots"] = [dict(s) for s in plan["shots"][::3]]             # thin the shot list → long holes
        t = 0.0
        for s in plan["shots"]:
            s["start"], s["dur"] = round(t, 2), 9.3
            t += 9.3
        plan["duration"] = round(t, 2)
        res["beats"][-1]["end"] = plan["duration"]
        n0 = len(plan["shots"])
        DIR.direct(res, plan, "vi")
        real = [s for s in plan["shots"] if not s.get("_opening")]
        self.assertGreater(len(real), n0 * 2)
        self.assertLessEqual(max(s["dur"] for s in real), 5.4)
        parts = [s for s in real if s.get("_split")]
        self.assertTrue(parts and all("crop" in s and "src" not in s for s in parts))
        ids = [s["id"] for s in plan["shots"]]
        self.assertEqual(len(ids), len(set(ids)))


class Gate(unittest.TestCase):
    def check(self, plan):
        v = VAL.V()
        VAL.check_density(plan, v)
        return v

    def test_directed_plan_passes(self):
        res, plan = long_film()
        DIR.direct(res, plan, "vi")
        v = self.check(plan)
        self.assertFalse([e for e in v.errors if "VIS-11" in e], v.errors)

    def test_thinned_plan_is_rejected(self):
        """What happened to the 99 s film: the plan was rewritten with 2 titles, 2 name straps and the end card."""
        res, plan = long_film()
        DIR.direct(res, plan, "vi")
        thin = copy.deepcopy(plan)
        thin["shots"] = [dict(s, transitionIn="cut", move="in") for s in thin["shots"] if not s.get("_opening")]
        thin["shots"][0]["start"] = 0.0
        thin["overlays"] = [{"type": "sx-blur-slide", "start": 0.35, "dur": 5.2, "props": {}},
                            {"type": "lower", "start": 12.0, "dur": 4, "props": {}},
                            {"type": "lower", "start": 52.0, "dur": 4, "props": {}},
                            {"type": "sx-blur-slide", "start": 88.0, "dur": 5, "props": {}},
                            {"type": "endcard", "start": 95.0, "dur": 4.4, "props": {}}]
        v = self.check(thin)
        errs = [e for e in v.errors if "VIS-11" in e]
        self.assertEqual(len(errs), 2, errs)                              # no designed opening + a 40 s hole
        self.assertTrue(any("mở đầu" in e for e in errs) and any("không có hiệu ứng" in e for e in errs))

    def test_user_waiver_downgrades_to_warning(self):
        res, plan = long_film()
        plan["overlays"] = [{"type": "endcard", "start": 95.0, "dur": 4.4, "props": {}}]
        plan["look"] = {"sparse": {"approvedBy": "người dùng – video ASMR không chữ"}}
        v = self.check(plan)
        self.assertFalse([e for e in v.errors if "VIS-11" in e])
        self.assertTrue([w for w in v.warnings if "VIS-11" in w])


if __name__ == "__main__":
    unittest.main()


class VideoType(unittest.TestCase):
    """A keyword phrase in the brief decides the video type – clip descriptions and duration are secondary."""
    def test_inauguration_is_a_ceremony_not_a_greeting(self):
        import brainstorm as B
        import kbcore as K
        import json, shutil, tempfile
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        kb = K.KB(os.path.join(root, "data"), os.path.join(root, "RULES.md"))
        work = tempfile.mkdtemp(prefix="vt-")
        try:
            os.makedirs(os.path.join(work, "ingest"))
            clips = [{"id": str(i), "file": f"{i}.png", "duration": 6, "width": 1080, "height": 1920,
                      "desc": d} for i, d in enumerate(["lẵng hoa chúc mừng lễ, hoa hồng đỏ", "khách mời chúc mừng, chụp ảnh lưu niệm",
                                                         "dâng hương đầu lễ", "phát biểu chúc mừng", "ảnh nhóm chúc mừng"])]
            json.dump({"clips": clips}, open(os.path.join(work, "ingest", "clips.json"), "w"), ensure_ascii=False)
            brief = ("Video dọc về lễ khánh thành cầu vượt bộ hành mới tại nhà ga trung tâm thành phố, "
                     "giọng nữ nhẹ nhàng, trang trọng")
            res = B.Brainstorm(kb, brief, work, None, 99, "vi", None, "sang-trong").run()
            self.assertEqual(res["video_type"]["row"]["id"], "ceremony-signing-short", res["video_type"])
        finally:
            shutil.rmtree(work, ignore_errors=True)
