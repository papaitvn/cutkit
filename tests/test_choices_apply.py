"""STO-06 – every option the user sees has a preview made by the same transform the full build uses (choices_apply),
choices change the build (render.py → plan.applied.json), and options that change nothing in this video are hidden."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import choices_apply as CA   # noqa: E402
import preview as PV         # noqa: E402


def plan():
    shots = [{"id": f"s{i}", "src": f"shots/s{i}.mp4", "start": i * 2.5, "dur": 2.5, "move": "in",
              "transitionIn": ("flash" if i == 4 else "cut")} for i in range(12)]
    words = [{"w": f"w{i}", "s": 3.0 + i * 0.5, "e": 3.4 + i * 0.5} for i in range(40)]
    groups = [{"text": "g", "s": 3.0 + k * 2.0, "e": 4.9 + k * 2.0, "i": [k * 4, k * 4 + 4]} for k in range(10)]
    return {"version": 1, "slug": "film", "engine": "hyperframes", "format": {"w": 1080, "h": 1920, "fps": 30},
            "duration": 30.0, "style": "chac-chan", "locale": "vi-VN", "look": {"captionFont": {"size": 56, "weight": 800, "case": "none"}},
            "audio": {"voice": [{"src": "voice/take1.wav", "start": 3.0}], "music": {"src": "music/bed.mp3", "volume": 0.4},
                      "sfx": [{"src": "sfx/a.mp3", "start": 0.2, "volume": 0.5}, {"src": "sfx/b.mp3", "start": 12.0, "volume": 0.5}]},
            "words": words, "captionGroups": groups, "sections": [], "shots": shots,
            "overlays": [{"type": "hf-grain", "start": 0, "dur": 30, "props": {}},
                         {"type": "route-line", "start": 0.0, "dur": 2.4, "props": {"title": "Metro", "hiLabel": "Ga A"}},
                         {"type": "stat", "start": 8.0, "dur": 2.5, "props": {"value": 1200, "unit": "căn", "label": "căn hộ"}},
                         {"type": "route-line", "start": 14.0, "dur": 3.0, "props": {"title": "Tuyến 1", "hiLabel": "Ga B"}},
                         {"type": "ck-type", "start": 20.0, "dur": 2.0, "props": {"text": "X", "pace": 0.6}},
                         {"type": "endcard", "start": 27.0, "dur": 3.0, "props": {}}]}


class Transforms(unittest.TestCase):
    def test_captions(self):
        p, n = CA.apply(plan(), {"captions": "off"}, None)
        self.assertEqual(p["captionGroups"], [])
        self.assertTrue(n)
        p, _ = CA.apply(plan(), {"captions": "bold"}, None)
        self.assertEqual(p["look"]["captionFont"]["case"], "upper")

    def test_stat_styles(self):
        p, _ = CA.apply(plan(), {"statStyle": "count"}, None)
        self.assertEqual(next(o for o in p["overlays"] if o["type"] == "stat")["props"]["look"], "count")
        p, _ = CA.apply(plan(), {"statStyle": "big"}, None)
        big = [o for o in p["overlays"] if o.get("_effect") == "stat-big"]
        self.assertEqual(len(big), 1)
        self.assertEqual(big[0]["type"], "ck-type")
        self.assertIn("1.200", big[0]["props"]["text"])                 # vi-VN: dấu chấm phân nhóm
        p, _ = CA.apply(plan(), {"statStyle": "none"}, None)
        self.assertFalse([o for o in p["overlays"] if o["type"] == "stat"])

    def test_location_keeps_the_opening(self):
        for v, t in (("pin", "pin"), ("tag", "ck-tag")):
            p, n = CA.apply(plan(), {"locationStyle": v}, None)
            self.assertEqual([o["start"] for o in p["overlays"] if o["type"] == "route-line"], [0.0])     # mở đầu do «hook» quyết định
            self.assertTrue(any(o["type"] == t and o["start"] == 14.0 for o in p["overlays"]))
        p, n = CA.apply(plan(), {"locationStyle": "route"}, None)
        self.assertEqual(n, [])

    def test_energy_only_after_the_opening(self):
        p, _ = CA.apply(plan(), {"energy": "calm"}, None)
        self.assertEqual(p["shots"][4]["transitionIn"], "blur")
        self.assertEqual(p["audio"]["sfx"][0]["volume"], 0.5)           # 0.2 s: phần mở đầu giữ nguyên
        self.assertLess(p["audio"]["sfx"][1]["volume"], 0.5)
        r, _ = CA.apply(plan(), {"energy": "rich"}, None)
        changed = [s for s, o in zip(r["shots"], plan()["shots"]) if s != o]
        self.assertTrue(changed)
        self.assertTrue(all(s["start"] >= CA.OPENING for s in changed))
        m, n = CA.apply(plan(), {"energy": "medium"}, None)
        self.assertEqual(n, [])

    def test_text_cards(self):
        p, n = CA.apply(plan(), {"textCards": "block"}, None)
        self.assertEqual(next(o for o in p["overlays"] if o["type"] == "ck-type")["props"]["look"], "block")
        self.assertTrue(n)
        self.assertTrue(CA.relevant(plan(), "textCards"))
        self.assertEqual(CA.card_look(plan()), "news")                     # chac-chan → news khi thẻ chưa ghi kiểu

    def test_music(self):
        p, _ = CA.apply(plan(), {"music": "off"}, None)
        self.assertNotIn("music", p["audio"])
        p, n = CA.apply(plan(), {"music": "cinematic"}, None)
        self.assertEqual(n, [])                                          # nhạc đang có = điện ảnh
        tmp = tempfile.mkdtemp()
        try:
            with mock.patch("music.ensure") as ens:
                p, n = CA.apply(plan(), {"music": "gentle"}, tmp)
            ens.assert_called_once()
            self.assertEqual(p["audio"]["music"]["src"], "music/gentle.mp3")
        finally:
            shutil.rmtree(tmp)

    def test_relevance(self):
        p = plan()
        self.assertTrue(CA.relevant(p, "statStyle"))
        self.assertTrue(CA.relevant(p, "locationStyle"))
        p["overlays"] = [o for o in p["overlays"] if not (o["type"] == "route-line" and o["start"] > 5) and o["type"] != "stat"]
        self.assertFalse(CA.relevant(p, "locationStyle"))                 # chỉ có ở phần mở đầu
        self.assertFalse(CA.relevant(p, "statStyle"))
        q = dict(plan(), template="look-hf")                              # nhóm lớp phủ không hiện / không áp ở phim theo phong cách
        self.assertFalse(CA.relevant(q, "statStyle"))
        self.assertTrue(CA.relevant(q, "music"))
        self.assertEqual(CA.apply(q, {"statStyle": "none", "captions": "off"}, None)[1], [])


class Window(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "voice"))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=25", os.path.join(self.tmp, "voice", "take1.wav")],
                       check=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_window_shifts_everything(self):
        w = PV.plan_window(plan(), self.tmp, 6.0, 4.0, os.path.join(self.tmp, "win"))
        self.assertEqual(w["duration"], 4.0)
        self.assertEqual(w["shots"][0]["id"], "s2")
        self.assertAlmostEqual(w["shots"][0]["srcIn"], 1.0)
        self.assertEqual(w["shots"][0]["transitionIn"], "cut")
        self.assertTrue(all(s["start"] >= 0 and s["start"] + s["dur"] <= 4.001 for s in w["shots"]))
        self.assertEqual({o["type"] for o in w["overlays"]}, {"hf-grain", "stat"})
        self.assertAlmostEqual(next(o for o in w["overlays"] if o["type"] == "stat")["start"], 2.0)
        for g in w["captionGroups"]:                                        # chỉ số từ trỏ đúng vào danh sách từ mới
            self.assertEqual(w["words"][g["i"][0]]["s"], round(g["s"], 3))
        v = w["audio"]["voice"][0]
        self.assertTrue(os.path.isabs(v["src"]) and os.path.exists(v["src"]))
        self.assertEqual(v["start"], 0.0)
        self.assertAlmostEqual(w["audio"]["music"]["offset"], 6.0)
        self.assertTrue(w["_preview"])

    def test_energy_window_shows_a_difference(self):
        t0 = PV.preview_t0(plan(), "energy", 6.0)
        self.assertLessEqual(t0, 10.0)                                        # cảnh s4 (10 s) đổi «flash» → «blur»
        self.assertGreater(t0 + 6.0 - 1.0, 10.0)


class Thumbs(unittest.TestCase):
    def test_band_finds_where_options_differ(self):
        tmp = tempfile.mkdtemp()
        try:
            vids = []
            for k, box in enumerate(("", ",drawbox=x=0:y=1300:w=1080:h=260:color=red:t=fill", ",drawbox=x=0:y=1300:w=1080:h=260:color=blue:t=fill")):
                v = os.path.join(tmp, f"o{k}.mp4")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=1080x1920:d=2", "-vf", "format=yuv420p" + box,
                                "-c:v", "libx264", "-preset", "ultrafast", v], check=True)
                vids.append(v)
            band = PV.effect_band(vids)
            self.assertIsNotNone(band)
            self.assertLessEqual(band[0], 1300 / 1920)
            self.assertGreaterEqual(band[1], 1560 / 1920)
            out = PV.make_thumb(vids[1], os.path.join(tmp, "t.mp4"), band)
            self.assertTrue(out and os.path.getsize(out) > 0)
            self.assertTrue(PV.make_wave(None, os.path.join(tmp, "w.png")))
        finally:
            shutil.rmtree(tmp)



class Build(unittest.TestCase):
    def test_render_writes_applied_plan(self):
        tmp = tempfile.mkdtemp()
        try:
            pp = os.path.join(tmp, "plan.json")
            json.dump(plan(), open(pp, "w"))
            json.dump({"look": "A", "voice": "v", "effects": {"captions": "bold", "energy": "calm"}}, open(os.path.join(tmp, "choices.json"), "w"))
            out, notes = CA.applied_plan_path(pp, plan(), tmp)
            self.assertTrue(out.endswith("plan.applied.json"))
            self.assertEqual(len(notes), 2)
            ap = json.load(open(out))
            self.assertEqual(ap["look"]["captionFont"]["case"], "upper")
            self.assertEqual(ap["_applied"]["choices"], {"captions": "bold", "energy": "calm"})
            prev = dict(plan(), _preview={"of": "film"})
            self.assertEqual(CA.applied_plan_path(pp, prev, tmp), (pp, []))      # mẫu xem trước đã áp sẵn
        finally:
            shutil.rmtree(tmp)

    def test_render_calls_apply(self):
        src = open(os.path.join(ROOT, "engine", "cutkit", "pipeline", "render.py"), encoding="utf-8").read()
        self.assertIn("CA.applied_plan_path", src)


class Photos(unittest.TestCase):
    def test_light_alternates_and_layout(self):
        import cut as CUT
        base = lambda: {"src": "a.png", "from": {"cx": 0.5, "cy": 0.5, "z": 1}, "to": {"cx": 0.5, "cy": 0.5, "z": 1.1}}   # noqa: E731
        self.assertIn("sweep", CUT.photo_fx(base(), 0, {"photoLight": "sweep"}, {}, []))
        self.assertNotIn("sweep", CUT.photo_fx(base(), 1, {"photoLight": "sweep"}, {}, []))
        self.assertEqual(CUT.photo_fx(base(), 0, {"photoLayout": "panel"}, {"dark": "#111111"}, [])["panel"]["color"], "#111111")
        st = CUT.photo_fx(base(), 1, {"photoLayout": "stack"}, {}, ["b.png", "c.png"])
        self.assertEqual([p["src"] for p in st["panes"]], ["a.png", "b.png", "c.png"])
        self.assertNotIn("layout", CUT.photo_fx(base(), 0, {"photoLayout": "stack"}, {}, ["b.png"]))

    def test_cut_reads_choices(self):
        src = open(os.path.join(ROOT, "engine", "cutkit", "pipeline", "cut.py"), encoding="utf-8").read()
        self.assertIn("photo_choices(work)", src)


class Traits(unittest.TestCase):
    def test_quantities_not_dates(self):
        import re
        q = re.compile(PV.QUANTITY)
        self.assertFalse(q.search("sáng nay 17/11 tại nhà ga trung tâm, tuyến số 1"))
        self.assertTrue(q.search("bàn giao 120 căn hộ"))
        self.assertTrue(q.search("tăng 35% doanh số"))

    def test_ui_has_no_unpreviewed_defaults(self):
        if not os.path.exists(os.path.join(ROOT, "scripts", "ui.py")):
            self.skipTest("Studio is Pro – not in the Free export")
        src = open(os.path.join(ROOT, "scripts", "ui.py"), encoding="utf-8").read()
        self.assertNotIn("DEFAULT_EFFECTS", src)

    def test_every_group_has_a_preview_kind(self):
        spec = json.load(open(os.path.join(ROOT, "data", "preview-options.json"), encoding="utf-8"))
        for g in spec["groups"]:
            self.assertIn(g["preview"], ("still", "plan", "music", "footage"), g["id"])
            if g["preview"] == "plan":
                self.assertIn(g["id"], CA.APPLIERS)


if __name__ == "__main__":
    unittest.main()
