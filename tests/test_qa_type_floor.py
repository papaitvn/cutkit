"""WP5.1 – checks on what was rendered: reading text ≥ 28 px (VIS-13, from the saved hyperframes check) and hand-placed cards
inside the vertical safe zone (VIS-06)."""
import json, os, shutil, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import qa as Q   # noqa: E402


class TypeFloor(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.video = os.path.join(self.d, "film.mp4")
        open(self.video, "wb").close()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_small_text_from_check_report(self):
        rep = {"craft": {"findings": [{"code": "text_below_floor", "text": "MỖI NGÀY", "fontPx": 19.6, "time": 10.9, "sourceFile": "compositions/x.html"}]}}
        json.dump(rep, open(os.path.join(self.d, "check_film.json"), "w"), ensure_ascii=False)
        n, lines = Q.type_floor_check(self.video, {"slug": "film"})
        self.assertEqual(n, 1)
        self.assertIn("19.6 px", "\n".join(lines))
        json.dump({"craft": {"findings": []}}, open(os.path.join(self.d, "check_film.json"), "w"))
        self.assertEqual(Q.type_floor_check(self.video, {"slug": "film"})[0], 0)

    def test_no_report_is_said_not_passed(self):
        n, lines = Q.type_floor_check(self.video, {"slug": "film"})
        self.assertEqual(n, 0)
        self.assertIn("chưa kiểm", lines[0])


if __name__ == "__main__":
    unittest.main()
