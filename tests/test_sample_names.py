"""DAT-04: fictional demo brands carry invented names – never «Mẫu» / «Sample» / «Demo» / «Minh họa» on screen."""
import glob, json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD = re.compile(r"\b(mẫu|sample|demo|minh họa|minh hoạ|illustrative)\b", re.I)


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            if not k.startswith("_"):
                yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


class SampleNames(unittest.TestCase):
    def test_demo_brands_have_invented_names(self):
        files = glob.glob(os.path.join(ROOT, "brands", "_demo*", "brand*.json"))
        self.assertTrue(files)
        for f in files:
            b = json.load(open(f, encoding="utf-8"))
            for s in strings({k: b.get(k) for k in ("name", "contact", "cta", "tagline", "contactLabels")}):
                self.assertIsNone(BAD.search(s), f"{os.path.relpath(f, ROOT)}: «{s}»")

    def test_demo_text_brand_strings(self):
        d = json.load(open(os.path.join(ROOT, "catalog", "demo-text.json"), encoding="utf-8"))
        for lang, t in d.items():
            if not isinstance(t, dict):
                continue
            for k, v in t.items():
                if k.startswith(("brand.", "bf.org", "frame.series")):
                    for s in strings(v):
                        self.assertIsNone(BAD.search(s), f"{lang}.{k}: «{s}»")

    def test_template_defaults(self):
        for f in glob.glob(os.path.join(ROOT, "templates", "*", "compositions", "*endcard*.html")):
            txt = open(f, encoding="utf-8").read()
            for m in re.finditer(r'"id":"(company|wordmark|series)"[^}]*"default":"([^"]*)"', txt):
                self.assertIsNone(BAD.search(m.group(2)), f"{os.path.basename(f)}: {m.group(2)}")


if __name__ == "__main__":
    unittest.main()
