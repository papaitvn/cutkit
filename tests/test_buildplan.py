"""STO-11 – «Kế hoạch dựng»: người dùng xem / đổi / chốt mở đầu, hiệu ứng, khung kết trước khi quay (cả chế độ tự động);
chốt xong lưu làm mặc định của dự án. Phim Remotion: mỗi dòng là một overlay của plan.json, chỉ khung kết đổi được kiểu.
(Phim theo phong cách: tests/test_looks.py.)"""
import json, os, shutil, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import buildplan as BP   # noqa: E402
import dvcommon as C     # noqa: E402
import project as PJ     # noqa: E402


def remotion_plan():
    return {"version": 1, "slug": "tuan-1", "engine": "remotion", "template": "doc-concrete-short",
            "format": {"w": 1920, "h": 1080, "fps": 30}, "duration": 30.0, "brand": "brands/_demo/brand.json",
            "shots": [{"id": f"s{i}", "src": f"shots/s{i}.mp4", "start": 6.0 * i, "dur": 6.0} for i in range(5)],
            "overlays": [{"type": "hook", "start": 0.2, "dur": 3.0, "props": {"text": "Đổ bê tông đúng kỹ thuật"}},
                         {"type": "title", "start": 7.0, "dur": 3.0, "props": {"text": "Phần một", "sub": "Chuẩn bị"}},
                         {"type": "word", "start": 13.0, "dur": 3.0, "props": {"lines": [{"text": "Chắc chắn", "at": 13.2}]}},
                         {"type": "endcard", "start": 26.0, "dur": 4.0, "props": {"cta": "Gọi ngay", "transitionIn": "dip"}}]}


class TestBuildPlan(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.p = mock.patch.object(C, "HOME", self.home)
        self.p.start()
        os.makedirs(os.path.join(self.home, "projects", "cong-trinh", "videos"))
        json.dump({"schema": 1, "slug": "cong-trinh", "name": "Công trình", "brand": "_demo", "defaults": {}, "videos": []},
                  open(PJ.project_file("cong-trinh"), "w"))
        self.w = PJ.add_video("cong-trinh", "tuan-1")
        json.dump(remotion_plan(), open(os.path.join(self.w, "plan.json"), "w"), ensure_ascii=False)

    def tearDown(self):
        self.p.stop()
        shutil.rmtree(self.home, ignore_errors=True)

    def test_summary_shows_opening_effects_ending(self):
        s = BP.summary(self.w)
        self.assertTrue(s["ready"])
        self.assertEqual(s["status"], "draft")
        self.assertEqual(s["opening"]["key"], "hook")
        self.assertEqual([r["key"] for r in s["effects"]], ["title", "word"])
        self.assertIn("Phần một", s["effects"][0]["texts"])
        self.assertEqual(s["ending"]["cta"], "Gọi ngay")
        self.assertEqual(s["project"]["slug"], "cong-trinh")

    def test_gate_until_confirmed(self):
        self.assertFalse(BP.gate(self.w)[0])
        ok, msg = BP.confirm(self.w, "test")
        self.assertTrue(ok)
        self.assertIn("cong-trinh", msg)
        self.assertTrue(BP.gate(self.w)[0])

    def test_endcard_swap_needs_reconfirm(self):
        BP.confirm(self.w, "test")
        self.assertEqual([o["key"] for o in BP.options(self.w, "endcard")], ["endcard-cta", "endcard-brand"])
        ok, _ = BP.set_pin(self.w, "endcard", "endcard-brand")
        self.assertTrue(ok)
        o = BP.load_plan(self.w)["overlays"][-1]
        self.assertEqual(o["props"]["look"], "brand")
        self.assertEqual(o["props"]["cta"], "Gọi ngay")              # giữ lời kêu gọi
        self.assertFalse(BP.gate(self.w)[0])                        # đổi sau khi chốt → chốt lại

    def test_effects_are_not_swapped_from_a_library(self):
        self.assertEqual(BP.options(self.w, "effect"), [])
        ok, msg = BP.set_pin(self.w, "effect", "word", 7.0)
        self.assertFalse(ok)
        self.assertIn("khung kết", msg)

    def test_project_defaults_written_on_confirm(self):
        BP.confirm(self.w, "test")
        bd = json.load(open(PJ.project_file("cong-trinh")))["buildDefaults"]
        self.assertEqual(bd["opening"], "hook")
        self.assertEqual(bd["endcard"], "endcard")
        self.assertEqual(bd["from"], "tuan-1")


if __name__ == "__main__":
    unittest.main()
