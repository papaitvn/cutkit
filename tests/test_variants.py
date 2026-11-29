"""Biến thể của phong cách (looks/<id>/variants/<vid>/, pro/notes/variants-plan.md Phần A): gộp look.json + variant.json,
thứ tự CSS, cảnh thay / cảnh mới, hiệu ứng mặc định, kiểm biến thể (tương phản, biến của cảnh, năng lượng), pick, film_check,
filmplan. Không quay video, không gọi HyperFrames (SYS-01)."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import film_check as FC  # noqa: E402
import filmplan as FP  # noqa: E402
import look as LK  # noqa: E402
import lookpath as LP  # noqa: E402
from cutkit.styles import lookhf_build as B  # noqa: E402

BASE = "gon"


def words(text, t0=0.5, step=0.3):
    return [{"w": w, "s": round(t0 + i * step, 3), "e": round(t0 + i * step + 0.25, 3)} for i, w in enumerate(text.split())]


class VariantFixture(unittest.TestCase):
    """Bản sao của «gon» trong thư mục người dùng tạm (bản người dùng thắng bản đi kèm) + biến thể «toi»."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cutkit-variant-")
        self._user = LP.USER
        LP.USER = os.path.join(self.tmp, "looks")
        self.base = os.path.join(LP.USER, BASE)
        shutil.copytree(os.path.join(ROOT, "looks", BASE), self.base, ignore=shutil.ignore_patterns("posters", "*.mp4", "variants"))
        self.vd = os.path.join(self.base, "variants", "toi")
        os.makedirs(os.path.join(self.vd, "scenes"))
        self.vj = {"id": "toi", "name_vi": "Tối", "tagline_vi": "Trang mực đêm, chữ ngà.", "axis": "sang-toi", "energy": 2,
                   "palette": {"bg": "#121212", "paper": "#121212", "ink": "#f1efe8", "muted": "#a9a79f", "accent": "#ff5a36"},
                   "keywords": ["buổi tối"], "avoid_for_vi": ["mầm non"], "fx": {"text": "hien"},
                   "transitions": {"default": "flash"},
                   "prefer": {"open": "mo-anh", "roles": {"label": ["ngang-tron"]}},
                   "contrast_runtime": ["--ck-kw-ink/--ck-kw-bg"],
                   "scenes": [{"id": "dem-moi", "name_vi": "Cảnh mới của bộ áo tối", "roles": ["turn"], "media": 0, "cap": "off",
                               "vars": {"kicker": "", "text": "Một|*đêm*", "tone": "ink"}}]}
        self.save_vj()
        open(os.path.join(self.vd, "variant.css"), "w", encoding="utf-8").write(
            ":root { --ck-cap-on-paper: #f1efe8; --ck-cap-on-photo: #f1efe8; }\n.gn { background: url(\"img/sao.png\"); }\n")
        # cảnh thay: chép cảnh gốc + một dấu để nhận ra
        src = open(os.path.join(self.base, "scenes", "chu-lon.html"), encoding="utf-8").read()
        open(os.path.join(self.vd, "scenes", "chu-lon.html"), "w", encoding="utf-8").write(src.replace("</template>", "<!-- BO-AO-TOI --></template>", 1)
                                                                                         if "</template>" in src else src + "\n<!-- BO-AO-TOI -->\n")
        open(os.path.join(self.vd, "scenes", "dem-moi.html"), "w", encoding="utf-8").write(src.replace("chu-lon", "dem-moi"))
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)

    def tearDown(self):
        LP.USER = self._user
        shutil.rmtree(self.tmp, ignore_errors=True)       # bản sao phong cách vài chục MB – không để lại sau mỗi lần chạy

    def save_vj(self):
        json.dump(self.vj, open(os.path.join(self.vd, "variant.json"), "w", encoding="utf-8"), ensure_ascii=False)

    def media(self):
        return [os.path.join(self.base, "sample", "media", f) for f in sorted(os.listdir(os.path.join(self.base, "sample", "media")))]

    def film(self, variant="toi", scenes=None, **extra):
        m = self.media()
        scs = scenes or [
            {"scene": "mo-anh", "start": 0, "dur": 2.0, "media": [m[0]], "vars": {"kicker": "", "title": "Đêm", "sub": ""}},
            {"scene": "chu-lon", "start": 2.0, "dur": 2.0, "vars": {"kicker": "", "text": "Làm ít|*hơn*", "tone": "ink"}},
            {"scene": "anh-nhan", "start": 4.0, "dur": 2.0, "media": [m[1]], "vars": {"kicker": "", "title": "Mặt tiền"}, "fx": {"text": ""}},
        ]
        f = dict({"look": BASE, "scenes": scs}, **extra)
        if variant:
            f["variant"] = variant
        json.dump(f, open(os.path.join(self.work, "film.json"), "w", encoding="utf-8"), ensure_ascii=False)
        plan = {"version": 1, "slug": "work", "engine": "hyperframes", "template": "look-hf", "format": {"w": 1080, "h": 1920, "fps": 30},
                "duration": sum(s["dur"] for s in scs), "audio": {}, "words": words("Đêm nay làm ít hơn"), "film": "film.json"}
        json.dump(plan, open(os.path.join(self.work, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False)
        return os.path.join(self.work, "plan.json")


class Resolution(VariantFixture):
    def test_split_list_and_merge(self):
        self.assertEqual(LP.split_id("gon/toi"), ("gon", "toi"))
        self.assertEqual(LP.split_id("gon"), ("gon", None))
        self.assertEqual([v for v, _ in LP.variants(BASE)], ["toi"])
        lk = LP.load("gon/toi")
        self.assertEqual(lk["name_vi"], "Gọn – Tối")
        self.assertEqual(lk["id"], BASE)
        self.assertEqual(lk["variant"], "toi")
        self.assertEqual(lk["palette"]["bg"], "#121212")
        self.assertIn("buổi tối", lk["keywords"])
        self.assertIn("mầm non", lk["avoid_for_vi"])
        self.assertEqual(lk["transitions"]["default"], "flash")
        self.assertIn("cut", lk["transitions"]["kinds"])                 # chuyển cảnh của bản gốc vẫn còn
        self.assertEqual(lk["fx_defaults"], {"text": "hien"})
        ids = [s["id"] for s in lk["scenes"]]
        self.assertEqual(ids[-1], "dem-moi")                               # cảnh mới thêm sau cảnh gốc
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(LP.scene_file(lk, "chu-lon").startswith(self.vd))  # cảnh thay thắng
        self.assertTrue(LP.scene_file(lk, "mo-anh").startswith(self.base + os.sep))
        self.assertIsNone(LP.load("gon/khong-co"))
        self.assertIn("toi", LP.variant_note(BASE, "khong-co"))
        self.assertIsNone(LP.load("gon").get("variant"))

    def test_bad_variant_ids_never_leave_the_style_folder(self):
        for bad in ("../cho-pho", "a/b", ".an", "", "TOI"):
            self.assertIsNone(LP.variant_dir(BASE, bad))


class Build(VariantFixture):
    def build(self, **kw):
        out = os.path.join(self.work, "hf")
        B.build(self.film(**kw), out)
        return out, open(os.path.join(out, "index.html"), encoding="utf-8").read()

    def test_variant_css_loads_after_look_css_with_brand_last(self):
        out, page = self.build(palette={"accent": "#123456"})
        self.assertLess(page.index('href="look/look.css"'), page.index('href="look/variant.css"'))
        self.assertIn('data-ck-variant="toi"', page)
        vcss = open(os.path.join(out, "look", "variant.css"), encoding="utf-8").read()
        self.assertIn("--ck-bg: #121212;", vcss)                           # bảng màu variant.json → token
        self.assertIn("../assets/look-v/sao.png", vcss)                     # img/ của biến thể không đè img/ của bản gốc
        self.assertGreater(vcss.index("--ck-accent: #123456"), vcss.index("--ck-cap-on-paper"))   # thương hiệu sau cùng
        self.assertNotIn("#123456", open(os.path.join(out, "look", "look.css"), encoding="utf-8").read())

    def test_variant_js_loads_after_look_js(self):
        open(os.path.join(self.vd, "variant.js"), "w", encoding="utf-8").write("/* bộ áo */ window.CK_TOI = 1;\n")
        out, page = self.build()
        self.assertLess(page.index('src="look/look.js"'), page.index('src="look/variant.js"'))
        self.assertTrue(os.path.exists(os.path.join(out, "look", "variant.js")))
        open(os.path.join(self.vd, "variant.js"), "w", encoding="utf-8").write("var x = Math.random();\n")
        self.assertTrue(any("variant.js" in e for e in LK.check_look(LK.get("gon/toi"))[0]))

    def test_base_page_has_no_variant(self):
        out, page = self.build(variant=None)
        self.assertNotIn("variant.css", page)
        self.assertNotIn("data-ck-variant", page)
        self.assertFalse(os.path.exists(os.path.join(out, "look", "variant.css")))

    def test_scene_override_and_default_effects(self):
        out, _ = self.build()
        comp = {f: open(os.path.join(out, "compositions", f), encoding="utf-8").read() for f in os.listdir(os.path.join(out, "compositions"))}
        self.assertIn("BO-AO-TOI", comp["s02-chu-lon.html"])
        self.assertNotIn("BO-AO-TOI", comp["s01-mo-anh.html"])
        text_fx = {k: bool(re.search(r'"fxText"', v)) for k, v in comp.items()}
        takes = {k: "CK.text(" in v for k, v in comp.items()}
        self.assertTrue(takes["s02-chu-lon.html"] and text_fx["s02-chu-lon.html"])   # mặc định của biến thể lên cảnh dựng chữ bằng CK.text
        self.assertTrue(text_fx["s01-mo-anh.html"])
        self.assertFalse(text_fx["s03-anh-nhan.html"])                            # cảnh ghi "text": "" thì cảnh thắng

    def test_film_can_turn_variant_defaults_off(self):
        out, _ = self.build(fxDefaults=False)
        for f in os.listdir(os.path.join(out, "compositions")):
            self.assertNotIn('"fxText"', open(os.path.join(out, "compositions", f), encoding="utf-8").read(), f)

    def test_unknown_variant_stops_the_build(self):
        with self.assertRaises(SystemExit):
            self.build(variant="khong-co")


class FilmCheck(VariantFixture):
    def check(self, plan_path):
        return FC.check(json.load(open(plan_path, encoding="utf-8")), self.work, FC.V())

    def test_unknown_variant_is_an_error(self):
        v = self.check(self.film(variant="khong-co"))
        self.assertTrue(any("không có biến thể «khong-co»" in e for e in v.errors), v.errors)

    def test_new_scene_of_the_variant_is_known(self):
        m = self.media()
        v = self.check(self.film(scenes=[{"scene": "mo-anh", "start": 0, "dur": 2.0, "media": [m[0]], "vars": {"kicker": "", "title": "Đêm", "sub": ""}},
                                         {"scene": "dem-moi", "start": 2.0, "dur": 2.0, "vars": {"kicker": "", "text": "Một|*đêm*", "tone": "ink"}}]))
        self.assertFalse(any("không có cảnh này" in e for e in v.errors), v.errors)
        v = self.check(self.film(variant=None, scenes=[{"scene": "mo-anh", "start": 0, "dur": 2.0, "media": [m[0]], "vars": {"kicker": "", "title": "Đêm", "sub": ""}},
                                                       {"scene": "dem-moi", "start": 2.0, "dur": 2.0, "vars": {"kicker": "", "text": "Một|*đêm*", "tone": "ink"}}]))
        self.assertTrue(any("không có cảnh này" in e for e in v.errors), v.errors)   # bản gốc không có cảnh của biến thể


class CheckVariant(VariantFixture):
    def errs(self):
        return LK.check_look(LK.get("gon/toi"))[0]

    def test_good_variant_passes(self):
        self.assertEqual([e for e in self.errs() if "ảnh mẫu" not in e], [])

    def test_low_contrast_is_caught(self):
        self.vj["palette"]["muted"] = "#2a2a2a"                             # chữ phụ tối trên nền tối
        self.save_vj()
        self.assertTrue(any("--ck-muted" in e and "4,5" in e for e in self.errs()), self.errs())

    def test_override_must_keep_the_scene_variables(self):
        p = os.path.join(self.vd, "scenes", "chu-lon.html")
        txt = open(p, encoding="utf-8").read()
        m = re.search(r"data-composition-variables='(.*?)'", txt, re.S)
        dec = [v for v in json.loads(m.group(1)) if v["id"] != "text"]
        open(p, "w", encoding="utf-8").write(txt[:m.start(1)] + json.dumps(dec) + txt[m.end(1):])
        self.assertTrue(any("thiếu biến của cảnh gốc: text" in e for e in self.errs()), self.errs())

    def test_default_effect_must_exist_and_fit_the_energy(self):
        self.vj["fx"] = {"text": "khong-co"}
        self.save_vj()
        self.assertTrue(any("không có trong thư viện" in e for e in self.errs()))
        strong = next(x["id"] for x in LK.fx_registry()["text"] if int(x.get("energy", 1)) == 3 and x["id"] not in LP.FX_NEEDS_ALT)
        self.vj["fx"], self.vj["energy"] = {"text": strong}, 2
        self.save_vj()
        self.assertTrue(any("mạnh hơn năng lượng" in e for e in self.errs()))

    def test_energy_moves_one_step_and_axis_is_known(self):
        self.vj["energy"], self.vj["axis"] = 0, "cau-vong"
        self.save_vj()
        e = self.errs()
        self.assertTrue(any("1–3" in x for x in e))
        self.assertTrue(any("trục «cau-vong» lạ" in x for x in e))

    def test_prefer_must_name_real_scenes(self):
        self.vj["prefer"] = {"open": "chu-lon", "roles": {"label": ["khong-co"]}}
        self.save_vj()
        e = self.errs()
        self.assertTrue(any("không mang vai «hook»" in x for x in e))
        self.assertTrue(any("«khong-co» không phải cảnh" in x for x in e))


class TextSupport(unittest.TestCase):
    def test_style_can_refuse_named_text_effects(self):
        self.assertFalse(LP.text_support({"fx": {"text": "none"}}, "a", "CK.text(x)")[0])
        self.assertTrue(LP.text_support({"fx": {"text": ["a"]}}, "a", "")[0])
        self.assertFalse(LP.text_support({"fx": {"text": ["a"]}}, "b", "CK.text(x)")[0])
        self.assertTrue(LP.text_support({}, "a", "CK.text(x)")[0])
        self.assertFalse(LP.text_support({}, "a", "<div></div>")[0])
        self.assertFalse(LK.scene_takes_text_fx(LK.get("ho-so"), LK.get("ho-so")["scenes"][0]["id"]))   # ô điền tay của Hồ sơ


class Pick(VariantFixture):
    def test_variant_wins_only_on_its_own_keywords(self):
        got = LK.pick("video giới thiệu dịch vụ buổi tối")
        if got["main"] == BASE:
            self.assertEqual(got["variant"], "toi")
            self.assertIn("buổi tối", got["why"]["variant"])
        got = LK.pick("video giới thiệu dịch vụ")
        self.assertIsNone(got["variant"])

    def test_pick_with_industry_does_not_crash_on_the_neutral_style(self):
        self.assertTrue(LK.pick("quán phở", "food-and-beverage")["main"])

    def test_drawn_styles_get_no_industry_bonus(self):
        lk = dict(LK.get(BASE), group="ve", industries=["business-services/safety-and-security"], keywords=[])
        self.assertEqual(LK.score(lk, "Safety & Security", "business-services/safety-and-security")[0], 0)

    def test_base_ranking_ignores_variant_keywords(self):
        lk = LK.get(BASE)
        self.assertNotIn("buổi tối", lk["keywords"])
        self.assertEqual(LK.score(lk, "buổi tối", None)[1], [])


class Plan(VariantFixture):
    def test_options_put_preferred_scenes_first(self):
        self.film()
        plan = json.load(open(os.path.join(self.work, "plan.json"), encoding="utf-8"))
        opts = FP.options(self.work, plan, "opening")
        self.assertEqual(opts[0]["key"], "mo-anh")
        s = FP.summary(self.work, plan, {})
        self.assertEqual(s["look"]["variant"], "toi")
        self.assertEqual(s["look"]["mode"], "Gọn – Tối")


if __name__ == "__main__":
    unittest.main()
