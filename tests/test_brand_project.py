"""Brand → Project → Video: brand import (logo / HTML+CSS / PDF), brand check, Q&A drafts, approve, project inheritance.

Fixtures are FICTIONAL (DAT-02): «Sông Xanh Mẫu», example.com addresses, 0900 000 000. No network: the site fixture is a
local HTML/CSS folder; the logo and the PDF are generated here.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import dvcommon as C  # noqa: E402
import brand as B  # noqa: E402
import project as P  # noqa: E402

SITE = os.path.join(HERE, "fixtures", "brand", "site", "index.html")
PY = sys.executable
GREEN, AMBER = (31, 111, 92), (224, 165, 38)


def make_logo(path, size=(800, 400), transparent=True):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", size, (0, 0, 0, 0) if transparent else (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse([40, 40, 360, 360], fill=GREEN + (255,))
    d.rectangle([420, 160, 760, 240], fill=AMBER + (255,))
    im.save(path)
    return path


def make_pdf(path, lines):
    """Minimal one-page PDF (uncompressed) with text lines, a Type1 font named like a subset font, and a filled rect."""
    esc = [ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for ln in lines]
    content = "BT /F1 12 Tf 50 750 Td 16 TL " + " ".join(f"({x}) Tj T*" for x in esc) + " ET\n0.122 0.435 0.361 rg 50 400 120 60 re f\n"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
            "<< /Type /Font /Subtype /Type1 /BaseFont /ABCDEF+BeVietnamPro-Bold /Encoding /WinAnsiEncoding >>",
            f"<< /Length {len(content)} >>\nstream\n{content}endstream"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    with open(path, "wb") as fh:
        fh.write(out)
    return path


def make_latin_font(path):
    """Tiny sfnt with only a cmap (format 4) mapping A–Z – a 'font' without Vietnamese glyphs."""
    segs = [(0x41, 0x5A, -0x40), (0xFFFF, 0xFFFF, 1)]
    n = len(segs)
    sub = struct.pack(">HHHHHHH", 4, 0, 0, 2 * n, 0, 0, 0)
    sub += struct.pack(f">{n}H", *[e for _, e, _ in segs]) + b"\0\0"
    sub += struct.pack(f">{n}H", *[s for s, _, _ in segs]) + struct.pack(f">{n}h", *[d for _, _, d in segs]) + struct.pack(f">{n}H", *([0] * n))
    sub = sub[:2] + struct.pack(">H", len(sub)) + sub[4:]
    cmap = struct.pack(">HH", 0, 1) + struct.pack(">HHI", 3, 1, 12) + sub
    head = struct.pack(">IHHHH", 0x00010000, 1, 16, 0, 0)
    rec = struct.pack(">4sIII", b"cmap", 0, 12 + 16, len(cmap))
    with open(path, "wb") as fh:
        fh.write(head + rec + cmap)
    return path


class TempHome(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="cutkit-home-")
        self._saved = (C.HOME, C.BRANDS, C.WORK)
        C.HOME, C.BRANDS, C.WORK = self.home, os.path.join(self.home, "brands"), os.path.join(self.home, "work")
        self.tmp = tempfile.mkdtemp(prefix="cutkit-fx-")

    def tearDown(self):
        C.HOME, C.BRANDS, C.WORK = self._saved
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def env(self):
        return dict(os.environ, CUTKIT_HOME=self.home)


class Glyphs(unittest.TestCase):
    def test_vietnamese_set(self):
        self.assertEqual(len(B.VI_CHARS), 146)
        self.assertIn("Ặ", B.VI_CHARS)
        self.assertIn("đ", B.VI_CHARS)

    def test_bundled_font_covers_vietnamese(self):
        r = B.vi_coverage(os.path.join(ROOT, "brands", "_demo", "fonts", "BeVietnamPro-Medium.ttf"))
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["family"], "Be Vietnam Pro")
        r = B.vi_coverage(os.path.join(ROOT, "brands", "_demo-realestate", "fonts", "Montserrat[wght].ttf"))
        self.assertTrue(r["ok"], r)

    def test_latin_only_font_fails(self):
        d = tempfile.mkdtemp()
        try:
            p = make_latin_font(os.path.join(d, "latin.ttf"))
            self.assertEqual(B.font_codepoints(p), set(range(0x41, 0x5B)))
            r = B.vi_coverage(p)
            self.assertFalse(r["ok"])
            self.assertIn("Ơ", r["missing"])
        finally:
            shutil.rmtree(d)


class Extract(TempHome):
    def test_logo_palette_kmeans(self):
        pal = B.logo_palette(make_logo(os.path.join(self.tmp, "logo.png")))
        hexes = [p["hex"] for p in pal[:2]]
        def near(h, rgb):
            return sum(abs(a - b) for a, b in zip(C_hex(h), rgb)) < 24
        self.assertTrue(near(hexes[0], GREEN), pal)          # biggest area first
        self.assertTrue(any(near(h, AMBER) for h in hexes), pal)
        info = B.logo_info(os.path.join(self.tmp, "logo.png"))
        self.assertTrue(info["transparent"])

    def test_opaque_logo_background_removed(self):
        p = make_logo(os.path.join(self.tmp, "logo-white.png"), transparent=False)
        info = B.logo_info(p)
        self.assertFalse(info["transparent"])
        self.assertEqual(info["bg"], "#ffffff")
        self.assertFalse(any(x["hex"] == "#ffffff" for x in B.logo_palette(p)))

    def test_html_css_fixture(self):
        s = B.html_extract(SITE)
        self.assertIn("#1f6f5c", s["colors"])
        self.assertIn("--brand-primary", s["colors"]["#1f6f5c"]["names"])
        self.assertIn("Be Vietnam Pro", s["fonts"])
        self.assertNotIn("Arial", s["fonts"])
        fields = {(f["field"], f["value"]) for f in s["facts"]}
        self.assertIn(("name", "Sông Xanh Mẫu"), fields)
        self.assertIn(("contact.email", "lienhe@example.com"), fields)
        self.assertTrue(any(f == "contact.phone" and v.replace(" ", "") == "0900000000" for f, v in fields))
        self.assertIn(("tagline", "Bền như dòng sông"), fields)
        self.assertTrue(s["logoCandidates"][0].endswith("logo.png"))

    def test_pdf_fixture(self):
        pdf = make_pdf(os.path.join(self.tmp, "guide.pdf"), [
            "Song Xanh Mau - brand guideline (fictional sample)", "Primary colour #1F6F5C", "Accent RGB 224 165 38",
            "Typeface: Be Vietnam Pro", "Hotline 0900 000 000", "Email hello@example.com",
            "Tone of voice: calm and precise", "Do not say: cheapest"])
        g = B.pdf_extract(pdf)
        self.assertIn("#1f6f5c", g["colors"])
        self.assertIn("#e0a526", g["colors"])
        self.assertIn("Be Vietnam Pro", g["fonts"])
        vals = {f["value"] for f in g["facts"]}
        self.assertIn("hello@example.com", vals)
        self.assertTrue(g["notes"]["tone"] and g["notes"]["banned"])

    def test_import_all_sources_writes_draft_without_inventing(self):
        logo = make_logo(os.path.join(self.tmp, "logo.png"))
        pdf = make_pdf(os.path.join(self.tmp, "guide.pdf"), ["Primary colour #1F6F5C", "Typeface: Be Vietnam Pro"])
        b, rep = B.import_brand("song-xanh-mau", logo, SITE, pdf)
        bdir = os.path.join(self.home, "brands", "song-xanh-mau")
        self.assertTrue(os.path.exists(os.path.join(bdir, "brand.draft.json")))
        self.assertFalse(os.path.exists(os.path.join(bdir, "brand.json")))      # never auto-approved
        self.assertTrue(os.path.exists(os.path.join(bdir, "import-report.md")))
        self.assertEqual(b["status"], "draft")
        self.assertEqual(b["colors"]["primary"], "#1f6f5c")
        self.assertEqual(b["name"], "Sông Xanh Mẫu")
        self.assertEqual(b["contact"]["email"], "lienhe@example.com")
        self.assertEqual(set(b["contact"]) - {"company", "social"}, {"phone", "email", "address"})   # only what the sources hold
        self.assertTrue(b["sources"]["contact.email"])
        self.assertEqual(b["fontFamilies"]["display"], "Be Vietnam Pro")
        self.assertTrue(os.path.exists(os.path.join(bdir, b["fonts"]["display"])))
        self.assertEqual(b["logos"]["onDark"], "logo-on-dark.png")
        self.assertTrue(b["cta"].startswith("‹"))                                # not in any source → placeholder
        res = B.check_brand(b, bdir)
        self.assertEqual(res["errors"], [], res)
        strict = B.check_brand(b, bdir, strict=True)
        self.assertTrue(any("‹" in e for e in strict["errors"]))
        self.assertIn("Cần hỏi người dùng", rep)

    def test_merge_qa_answers_into_import_draft(self):
        b, _ = B.import_brand("song-xanh-mau", make_logo(os.path.join(self.tmp, "logo.png")), SITE)
        m = B.merge_answers(b, {"cta": "LIÊN HỆ NGAY", "style": "corporate-solid", "banned": ["rẻ nhất"], "tone": "formal"})
        self.assertEqual(m["colors"], b["colors"])                       # imported facts kept
        self.assertEqual(m["contact"]["email"], "lienhe@example.com")
        self.assertEqual((m["cta"], m["style"], m["wording"]["banned"]), ("LIÊN HỆ NGAY", "corporate-solid", ["rẻ nhất"]))
        self.assertTrue(m["tone"]["summary"].startswith("Trang trọng"))
        self.assertEqual(B.check_brand(m, os.path.join(self.home, "brands", "song-xanh-mau"), strict=True)["errors"], [])

    def test_import_logo_only_uses_neutral_defaults(self):
        b, _ = B.import_brand("chi-logo", make_logo(os.path.join(self.tmp, "logo.png")))
        self.assertEqual(b["contact"], {})
        self.assertTrue(b["name"].startswith("‹"))
        self.assertIn("mặc định", b["sources"]["colors.ink"])
        self.assertGreaterEqual(B.cr(b["colors"]["ink"], b["colors"]["dark"]), 4.5)
        self.assertGreaterEqual(B.cr(b["colors"]["textDark"], b["colors"]["paper"]), 4.5)


def C_hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


class Check(TempHome):
    def base(self):
        b = B.brand_from_answers("mau-kiem", {"name": "Mẫu Kiểm", "palette": "preset:green-fresh", "typography": "be-vietnam-documentary",
                                              "cta": "LIÊN HỆ NGAY", "contact": {"phone": "0900 000 000"}})
        return b, os.path.join(self.home, "brands", "mau-kiem")

    def test_answers_draft_passes(self):
        b, d = self.base()
        res = B.check_brand(b, d, strict=True)
        self.assertEqual(res["errors"], [], res)
        self.assertTrue(all(p["ok"] for p in res["pairs"] if p["required"]))

    def test_bad_contrast_is_error(self):
        b, d = self.base()
        b["colors"]["dark"] = "#9a9a9a"
        self.assertTrue(any("VIS-07" in e and "ink" in e for e in B.check_brand(b, d)["errors"]))

    def test_font_without_vietnamese_is_error(self):
        b, d = self.base()
        make_latin_font(os.path.join(d, "fonts", "latin.ttf"))
        b["fonts"]["body"] = "fonts/latin.ttf"
        self.assertTrue(any("VIS-05" in e for e in B.check_brand(b, d)["errors"]))

    def test_missing_font_and_banned_cta(self):
        b, d = self.base()
        b["fonts"]["display"] = "fonts/none.ttf"
        b["wording"]["banned"] = ["rẻ nhất"]
        b["cta"] = "GIÁ RẺ NHẤT"
        errs = B.check_brand(b, d)["errors"]
        self.assertTrue(any("không thấy file" in e for e in errs))
        self.assertTrue(any("rẻ nhất" in e for e in errs))

    def test_v1_brand_still_loads(self):
        b = B.load(os.path.join(ROOT, "brands", "_demo-realestate", "brand.json"))
        self.assertEqual(b["schema"], 2)
        self.assertEqual(b["logos"]["primary"], "logo.png")
        self.assertEqual(B.check_brand(b, os.path.join(ROOT, "brands", "_demo-realestate"))["errors"], [])

    def test_qa_spec_and_approve_with_en_variant(self):
        spec = B.qa_spec("mau-qa", "real-estate")
        ids = [q["id"] for q in spec["questions"]]
        for k in ("name", "style", "palette", "typography", "voice", "tone", "banned", "contact", "cta", "en"):
            self.assertIn(k, ids)
        st = next(q for q in spec["questions"] if q["id"] == "style")
        self.assertEqual(st["options"][0]["value"], "real-estate-premium")
        B.brand_from_answers("mau-qa", {"name": "Mẫu QA", "industry": "real-estate", "style": "real-estate-premium",
                                        "palette": "preset:bronze-premium", "typography": "cormorant-montserrat", "cta": "ĐẶT LỊCH",
                                        "enVariant": {"name": "QA Sample", "cta": "BOOK NOW"}})
        r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "brand.py"), "approve", "mau-qa"], capture_output=True, text=True, env=self.env())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        d = os.path.join(self.home, "brands", "mau-qa")
        self.assertEqual(C.load_json(os.path.join(d, "brand.json"))["status"], "approved")
        en = C.load_json(os.path.join(d, "brand.en.json"))
        self.assertEqual((en["name"], en["cta"]), ("QA Sample", "BOOK NOW"))
        self.assertEqual(B.load("mau-qa", "en")["cta"], "BOOK NOW")
        self.assertEqual(en["fonts"]["body"], "fonts/Montserrat[wght].ttf")

    def test_card_still_and_plan(self):
        if not os.path.exists(os.path.join(ROOT, "demo-assets", "b_v.mp4")):
            self.skipTest("demo-assets missing – run scripts/demo_assets.py")
        b, d = self.base()
        png = B.card_still(b, d, os.path.join(d, "card", "card-vi.png"))
        from PIL import Image
        self.assertEqual(Image.open(png).size, (1080, 1350))
        plan = B.card_plan("mau-kiem", b, "brands/mau-kiem/brand.draft.json")
        import validate as VAL
        v = VAL.check(plan, d, VAL.V())
        self.assertEqual(v.errors, [], v.errors)
        self.assertLessEqual(plan["duration"], 8)


class Inheritance(TempHome):
    def setUp(self):
        super().setUp()
        B.brand_from_answers("khach-mau", {"name": "Khách Mẫu", "style": "luxury-calm", "palette": "preset:bronze-premium",
                                           "typography": "cormorant-montserrat", "cta": "LIÊN HỆ NGAY", "music": "luxury-minimal",
                                           "captions": "premium-minimal", "voiceSpeed": 0.95, "banned": ["số 1"]})
        r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "brand.py"), "approve", "khach-mau"], capture_output=True, text=True, env=self.env())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "project.py"), "new", "du-an-mau", "--brand", "khach-mau",
                            "--platform", "tiktok", "--mode", "sang-trong", "--cta", "ĐẶT LỊCH THAM QUAN", "--goal", "giới thiệu dự án mẫu"],
                           capture_output=True, text=True, env=self.env())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.work = P.add_video("du-an-mau", "video-1")

    def test_detect_and_resolve_sources(self):
        self.assertEqual(P.detect_project(self.work), "du-an-mau")
        self.assertEqual(P.detect_project(os.path.join(self.work, "vi")), "du-an-mau")
        res = P.resolve(None, self.work)
        val = {k: (v["value"], v["source"]) for k, v in res["values"].items()}
        self.assertEqual(val["brand"], ("khach-mau", "project"))
        self.assertEqual(val["style"], ("luxury-calm", "brand"))
        self.assertEqual(val["mode"], ("sang-trong", "project"))
        self.assertEqual(val["cta"], ("ĐẶT LỊCH THAM QUAN", "project"))     # project overrides brand
        self.assertEqual(val["platform"], ("tiktok", "project"))
        self.assertEqual(val["voiceSpeed"], (0.95, "brand"))

    def test_video_overrides_last_and_apply_fills_gaps(self):
        plan = {"version": 1, "slug": "video-1", "engine": "remotion", "template": "doc-concrete-short", "look": {"style": "corporate-solid"},
                "overlays": [{"type": "endcard", "start": 1, "dur": 2, "props": {}}]}
        res = P.resolve(plan, self.work)
        self.assertEqual((res["values"]["style"]["value"], res["values"]["style"]["source"]), ("corporate-solid", "video"))
        out, filled = P.apply(plan, res)
        self.assertEqual(out["brand"], "brands/khach-mau/brand.json")
        self.assertEqual(out["look"]["style"], "corporate-solid")             # never overwritten
        self.assertNotIn("style", out)                                       # plan.style (a HyperFrames mode) is not filled
        self.assertEqual(out["overlays"][0]["props"]["cta"], "ĐẶT LỊCH THAM QUAN")
        self.assertEqual(out["project"], "projects/du-an-mau/project.json")
        self.assertIn("brand", [k for k, _, _ in filled])

    def test_linked_work_dir(self):
        w = P.add_video("du-an-mau", "video-2", link=os.path.join(self.home, "work", "cu"))
        self.assertEqual(P.detect_project(w), "du-an-mau")
        self.assertEqual(len(P.load_project("du-an-mau")["videos"]), 2)

    def test_no_project_no_brand_is_quick_mode(self):
        res = P.resolve(None, os.path.join(self.home, "work", "nhanh"))
        self.assertIsNone(res["project"])
        self.assertIsNone(res["brandSlug"])

    def test_brainstorm_and_validate_inherit(self):
        r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "brainstorm.py"), "video giới thiệu căn hộ mẫu", "--work", self.work,
                            "--out"], capture_output=True, text=True, env=self.env())
        self.assertIn(r.returncode, (0, 1), r.stderr)
        plan = C.load_json(os.path.join(self.work, "plan.draft.json"))
        self.assertEqual(plan["brand"], "brands/khach-mau/brand.json")
        self.assertEqual(plan["project"], "projects/du-an-mau/project.json")
        self.assertEqual(plan["look"]["style"], "luxury-calm")
        self.assertEqual(plan["_draft"]["platform"], "tiktok")
        self.assertEqual(plan["_draft"]["musicMood"], "luxury-minimal")
        self.assertEqual(plan["_draft"]["inherited"]["style"]["source"], "brand")
        with open(os.path.join(self.work, "storyboard.md"), encoding="utf-8") as fh:
            self.assertIn("Kế thừa", fh.read())
        plan["words"] = [{"w": "số", "s": 0.1, "e": 0.3}, {"w": "1", "s": 0.3, "e": 0.5}]
        C.save_json(os.path.join(self.work, "plan.json"), plan)
        r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "validate.py"), os.path.join(self.work, "plan.json"), "--no-files", "--json"],
                           capture_output=True, text=True, env=self.env())
        out = json.loads(r.stdout)
        self.assertEqual(out["project"], "du-an-mau")
        self.assertEqual(out["resolved"]["style"], {"value": "luxury-calm", "source": "brand"})
        self.assertEqual(out["resolved"]["cta"]["source"], "project")
        self.assertTrue(any("số 1" in e for e in out["errors"]), out["errors"])


if __name__ == "__main__":
    unittest.main()
