"""ingest.py --stills: ảnh tĩnh → clip tĩnh đúng khung (blur / cover), tự cắt dải chân trang đặc màu in sẵn."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DV, "scripts"))

from PIL import Image, ImageDraw  # noqa: E402

import ingest  # noqa: E402


def photo(path, w=1200, h=800, band=72):
    """Ảnh giả: nền chuyển màu + 'người' ở hai mép + dải chân trang xanh lá có chữ trắng."""
    im = Image.new("RGB", (w, h), (200, 60, 60))
    d = ImageDraw.Draw(im)
    for y in range(h - band):
        d.line([(0, y), (w, y)], fill=(180 - y // 8, 120, 90 + y // 10))
    d.rectangle([20, 200, 90, h - band - 10], fill=(30, 30, 40))          # người mép trái
    d.rectangle([w - 90, 200, w - 20, h - band - 10], fill=(30, 30, 40))  # người mép phải
    for y in range(h - band, h):
        d.line([(0, y), (w, y)], fill=(70, 150 + (y % 30), 90))           # dải xanh lá, sáng tối bên trong
    d.rectangle([60, h - band + 20, 300, h - band + 40], fill=(255, 255, 255))
    im.save(path)


class StillIngest(unittest.TestCase):
    def test_band_detect(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.png")
            photo(p)
            b = ingest.band_bottom(Image.open(p))
            self.assertGreaterEqual(b, 72)
            self.assertLessEqual(b, 72 + 12)
            # không có dải màu → không cắt
            Image.new("RGB", (800, 600), (240, 240, 240)).save(p)
            self.assertEqual(ingest.band_bottom(Image.open(p)), 0)

    def test_fit_map(self):
        m = ingest.parse_fit_map("12=blur;12=cover@0.3,0.6;17=cover")
        self.assertEqual(m["12"], [("blur", None), ("cover", (0.3, 0.6))])
        self.assertEqual(m["17"], [("cover", None)])

    def test_ingest_stills_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            src, work = os.path.join(td, "src"), os.path.join(td, "work")
            os.makedirs(src)
            photo(os.path.join(src, "11.png"))
            r = subprocess.run([sys.executable, "-I", os.path.join(DV, "scripts", "ingest.py"), src, "--work", work,
                                "--stills", "--still-dur", "2", "--still-crop-bottom", "auto", "--no-stt",
                                "--still-fit-map", "11=blur;11=cover@0.5,0.5"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            clips = {c["id"]: c for c in json.load(open(os.path.join(work, "ingest", "clips.json")))["clips"]}
            self.assertEqual(set(clips), {"11", "11_2"})
            for c in clips.values():
                self.assertEqual((c["displayW"], c["displayH"]), (1080, 1920))
                self.assertAlmostEqual(c["duration"], 2.0, delta=0.1)
                self.assertGreater(c["still"]["cropBottom"], 60)
            self.assertEqual(clips["11"]["still"]["mode"], "blur")
            # blur: cả ảnh nằm giữa khung → hai 'người' ở mép vẫn còn (cột tối gần mép trái/phải của ảnh)
            fr = os.path.join(td, "f.png")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", clips["11"]["path"], "-frames:v", "1", fr], check=True)
            im = Image.open(fr).convert("L")
            self.assertLess(im.getpixel((40, 960)), 70)
            self.assertLess(im.getpixel((1040, 960)), 70)
            # dải xanh đã bị cắt: hàng ngay dưới ảnh giữa khung không còn xanh lá đặc
            im_rgb = Image.open(fr).convert("RGB")
            r_, g_, b_ = im_rgb.getpixel((540, 960 + 340))
            self.assertFalse(g_ > 140 and r_ < 90)


if __name__ == "__main__":
    unittest.main()
