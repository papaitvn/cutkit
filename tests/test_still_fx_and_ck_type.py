"""still_fx (ảnh tĩnh → cảnh phủ khung có máy quay/2.5D/ánh sáng) – VIS-11."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import still_fx as SF  # noqa: E402



def photo(path, w=600, h=400, band=36):
    """Ảnh ngang giả: nền chuyển màu, một «người» tối ở giữa, dải chân trang xanh lá."""
    im = Image.new("RGB", (w, h), (200, 60, 60))
    d = ImageDraw.Draw(im)
    for x in range(w):
        d.line([(x, 0), (x, h - band)], fill=(40 + x * 200 // w, 120, 200 - x * 150 // w))
    d.rectangle([w // 2 - 30, 120, w // 2 + 30, h - band - 6], fill=(20, 20, 30))
    for y in range(h - band, h):
        d.line([(0, y), (w, y)], fill=(70, 150 + (y % 20), 90))
    im.save(path)
    cut = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(cut).rectangle([w // 2 - 30, 120, w // 2 + 30, h - band - 6], fill=(20, 20, 30, 255))
    cut.save(path.replace(".png", "_cut.png"))


class StillFx(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="stillfx-")
        os.makedirs(os.path.join(self.td, "src"))
        photo(os.path.join(self.td, "src", "a.png"))

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def spec(self, **kw):
        s = {"out": "shots/a.mp4", "dur": 1.0, "w": 108, "h": 192, "fps": 10, "src": "src/a.png", "cropBottom": "auto",
             "from": {"cx": 0.3, "cy": 0.5, "z": 1.0}, "to": {"cx": 0.7, "cy": 0.5, "z": 1.1}}
        s.update(kw)
        return s

    def test_full_bleed_and_real_travel(self):
        a, b = SF.render(self.td, self.spec(), frames=[0, 9])
        A, B = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        self.assertEqual(a.size, (108, 192))
        # phủ khung: không có dải đen/nhòe trống (ảnh nguồn không có điểm ảnh tối hẳn ngoài «người»)
        self.assertGreater(A[:8].mean(), 40)
        self.assertGreater(A[-8:].mean(), 40)
        # dải chân trang xanh lá đã bị cắt: hàng cuối không phải màu dải
        self.assertFalse((A[-2, :, 1] > A[-2, :, 0] + 50).all())
        # máy quay đi thật (lia 40 % ảnh): khung đầu ≠ khung cuối rõ rệt
        self.assertGreater(abs(A - B).mean(), 12)

    def test_parallax_layers_and_clean_plate(self):
        sp = self.spec(cut="src/a_cut.png", par=0.5)
        a, b = SF.render(self.td, sp, frames=[0, 9])
        self.assertEqual(a.size, (108, 192))
        bg, fg = SF.load_layers(self.td, "src/a.png", "src/a_cut.png", "auto")
        self.assertEqual(bg.size, fg.size[:2])
        # hậu cảnh đã vá: chỗ «người» không còn tối
        c = np.asarray(bg, dtype=float)[150:200, 290:310].mean()
        self.assertGreater(c, 60)

    def test_light_sparks_flash_layouts(self):
        sp = self.spec(sparks={"emit": [[0.5, 0.9]], "rate": 60}, flash=[{"at": 0.0, "amount": 1.0, "dur": 0.3}],
                       sweep={"at": 0.2, "dur": 0.6}, glow=0.3)
        f0, f5 = SF.render(self.td, sp, frames=[0, 5])
        self.assertGreater(np.asarray(f0, dtype=float).mean(), 200)          # chớp sáng ở khung đầu
        st = self.spec(layout="stack", gutter=4, gutterColor="#ffffff", panes=[
            {"src": "src/a.png", "cropBottom": "auto", "from": {"cx": 0.3}, "to": {"cx": 0.6}},
            {"src": "src/a.png", "cropBottom": "auto", "from": {"cx": 0.6}, "to": {"cx": 0.3}}])
        s0, = SF.render(self.td, st, frames=[0])
        arr = np.asarray(s0, dtype=float)
        self.assertTrue((arr[94:98].mean(axis=(0, 1)) > 240).all(), "white gutter between panes")
        pn = self.spec(layout="panel", panel={"top": 0.6, "color": "#0e3b26", "line": "#c8a45a"})
        p0, = SF.render(self.td, pn, frames=[0])
        self.assertLess(np.asarray(p0, dtype=float)[180].mean(), 60, "brand panel under the photo")

    def test_cli_writes_mp4(self):
        sp = self.spec()
        p = os.path.join(self.td, "s.json")
        json.dump([sp], open(p, "w"))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "still_fx.py"), "--work", self.td, p],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        self.assertTrue(os.path.getsize(os.path.join(self.td, "shots", "a.mp4")) > 1000)



if __name__ == "__main__":
    unittest.main()
