"""Luật xử lý ảnh cho dấu ngoài ô (src/stray_rule.py). Ảnh tổng hợp; không huấn luyện."""
import io
import os
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np
from PIL import ImageDraw

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import stray_rule                                                            # noqa: E402

class TestStrayRule(unittest.TestCase):
    """The printed card is drawn on the fly with whatever font the generator finds."""

    @classmethod
    def setUpClass(cls):
        cls.gd = stray_rule.load_generator()
        cls.tpl = stray_rule.build_template()
        voter = dict.fromkeys(("ho_ten", "ngay_sinh", "gioi_tinh", "noi_cu_tru_1", "noi_cu_tru_2", "so_can_cuoc",
                               "so_the_cu_tri", "khu_vuc_bo_phieu", "xa_phuong", "tinh_tp"), "TEST 123")
        cls.card, cls.boxes = cls.gd.draw_ballot_template(cls.gd.CANDIDATE_NAMES, voter)

    def flagged(self, center=None, angle=0.0):
        img = self.card.convert("L")
        if center is not None:                                               # one tick, about 24 x 22 px
            x, y = center
            ImageDraw.Draw(img).line([(x - 12, y), (x - 3, y + 11), (x + 12, y - 11)], fill=0, width=4)
        img = img.rotate(angle, fillcolor=255)
        boxes = [self.gd.rotate_box(b, angle, self.gd.W, self.gd.H) for b in self.boxes]
        return stray_rule.has_stray(np.asarray(img), boxes, self.tpl)

    def marks(self):
        b0, b1, b2 = (self.boxes[i] for i in range(3))
        mid = (b0[0] + b0[2]) / 2
        return {"far": (870, 625), "left_band": (b0[0] - 45, (b2[1] + b2[3]) / 2),
                "between_boxes": (mid, (b0[3] + b1[1]) / 2), "half_across_border": (b0[0], (b2[1] + b2[3]) / 2)}

    def test_clean_card_and_centred_mark_are_not_flagged(self):
        b = self.boxes[2]
        for angle in (0.0, 3.0, -3.0):
            self.assertFalse(self.flagged(angle=angle), angle)
            self.assertFalse(self.flagged(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), angle), angle)

    def test_marks_outside_the_boxes_are_flagged(self):
        for angle in (0.0, 3.0, -3.0):
            for name, center in self.marks().items():
                self.assertTrue(self.flagged(center, angle), (name, angle))

    def test_strikes_running_into_each_other_are_not_flagged(self):
        """Crosses 4 px beyond neighbouring boxes merge into one piece; only its ink outside all boxes counts."""
        img = self.card.convert("L")
        draw = ImageDraw.Draw(img)
        for x1, y1, x2, y2 in self.boxes:
            draw.line([(x1 - 4, y1 - 4), (x2 + 4, y2 + 4)], fill=0, width=7)
            draw.line([(x1 - 4, y2 + 4), (x2 + 4, y1 - 4)], fill=0, width=7)
        self.assertFalse(stray_rule.has_stray(np.asarray(img), self.boxes, self.tpl))

    def test_scattered_speckle_is_not_flagged(self):
        img = np.array(self.card.convert("L"))
        for y in range(650, 690, 5):                                         # 2 x 2 dots, 3 px apart
            for x in range(200, 320, 5):
                img[y:y + 2, x:x + 2] = 0
        self.assertFalse(stray_rule.has_stray(img, self.boxes, self.tpl))

    def test_image_without_the_printed_card_is_refused(self):
        img = np.full((850, 1200), 255, np.uint8)
        img[100:140, 100:400] = 0
        with self.assertRaises(ValueError):
            stray_rule.has_stray(img, self.boxes, self.tpl)


class TemplateCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tpl = stray_rule.build_template()


def npz(**arrays):
    buffer = io.BytesIO()
    np.savez(buffer, **arrays)
    return buffer.getvalue()


class TestTemplateFile(TemplateCase):
    def test_round_trip_is_exact(self):
        back = stray_rule.load_template(stray_rule.save_template(self.tpl))
        for name in ("printed", "ignore"):
            a, b = getattr(back, name), getattr(self.tpl, name)
            self.assertEqual((a.dtype, a.shape, a.tobytes()), (b.dtype, b.shape, b.tobytes()), name)
        self.assertEqual((back.boxes, back.excluded), (self.tpl.boxes, self.tpl.excluded))

    def test_malformed_content_raises_value_error(self):
        good = {"printed": self.tpl.printed, "ignore": self.tpl.ignore, "boxes": np.array(self.tpl.boxes),
                "excluded": np.array(self.tpl.excluded)}
        self.assertTrue(stray_rule.load_template(npz(**good)).boxes)          # đối chứng
        single = io.BytesIO()
        np.save(single, self.tpl.printed)
        whole = stray_rule.save_template(self.tpl)
        cases = {"empty": b"", "text": b"not a template", "npy": single.getvalue(), "cut": whole[:len(whole) // 2],
                 "missing": npz(**{k: v for k, v in good.items() if k != "boxes"}),
                 "extra": npz(**good, other=np.zeros(1)),
                 "object": npz(**dict(good, boxes=np.array([None] * 5, dtype=object))),
                 "not bool": npz(**dict(good, printed=self.tpl.printed.astype(np.uint8))),
                 "other size": npz(**dict(good, printed=self.tpl.printed[:10])),
                 "four boxes": npz(**dict(good, boxes=np.array(self.tpl.boxes[:4]))),
                 "float boxes": npz(**dict(good, boxes=np.array(self.tpl.boxes, float))),
                 "box outside": npz(**dict(good, boxes=np.array(self.tpl.boxes) - 1000)),
                 "excluded shape": npz(**dict(good, excluded=np.zeros((3, 3), int)))}
        for name, data in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                stray_rule.load_template(data)


class TestStrayFlags(TemplateCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raw = tmp.name
        gen = stray_rule.load_generator()
        card, boxes = gen.draw_ballot_template(gen.CANDIDATE_NAMES, dict.fromkeys(stray_rule.VOTER_FIELDS, "TEST 1"))
        clean = card.convert("L")
        marked = clean.copy()
        ImageDraw.Draw(marked).line([(858, 625), (867, 636), (882, 614)], fill=0, width=4)
        for name, img in (("sach.png", clean), ("bi_mat_dau.png", marked)):
            cv2.imwrite(os.path.join(self.raw, name), np.asarray(img))
        cv2.imwrite(os.path.join(self.raw, "bi_mat_trang.png"), np.full((850, 1200), 255, np.uint8))
        cv2.imwrite(os.path.join(self.raw, "bi_mat_co.png"), np.full((425, 600), 255, np.uint8))
        with open(os.path.join(self.raw, "bi_mat_hong.png"), "wb") as f:
            f.write(b"x")
        entry = {"boxes": [list(b) for b in boxes]}
        self.layouts = {name: entry for name in os.listdir(self.raw)}

    def flags(self, files, **kwargs):
        return stray_rule.stray_flags(np.array(files), self.raw, self.layouts, self.tpl, **kwargs)

    def test_flags_follow_the_order_of_the_files(self):
        files = ["bi_mat_dau.png", "sach.png"] * 5 + ["sach.png"]
        out = self.flags(files)
        self.assertEqual((out.dtype, out.tolist()), (np.dtype(bool), [True, False] * 5 + [False]))
        self.assertEqual(self.flags([]).tolist(), [])

    def test_errors_give_the_row_number_and_no_name(self):
        self.layouts["bi_mat_khuyet.png"] = {"boxes": [[1, 2, 3, "bi_mat"]] * 5}
        cv2.imwrite(os.path.join(self.raw, "bi_mat_khuyet.png"), np.full((850, 1200), 255, np.uint8))
        cv2.imwrite(os.path.join(self.raw, "bi_mat_thieu.png"), np.full((850, 1200), 255, np.uint8))
        for name in ("bi_mat_trang.png", "bi_mat_co.png", "bi_mat_hong.png", "bi_mat_thieu.png",
                     "bi_mat_khuyet.png", "bi_mat_khong_co.png", "../bi_mat.png"):
            with self.subTest(name):
                with self.assertRaises(ValueError) as caught:
                    self.flags(["sach.png", name])
                self.assertRegex(str(caught.exception), "dòng 2 ")
                self.assertNotIn("bi_mat", str(caught.exception))
                self.assertIsNone(caught.exception.__cause__)
                self.assertTrue(caught.exception.__suppress_context__ or caught.exception.__context__ is None)
                with self.assertRaisesRegex(ValueError, "dòng 42 "):          # dòng của manifest do người gọi đưa vào
                    self.flags(["sach.png", name], rows=[7, 41])

    def test_the_rule_imports_without_torch(self):
        code = "import sys; sys.path.insert(0, sys.argv[1]); import stray_rule; assert 'torch' not in sys.modules"
        subprocess.run([sys.executable, "-c", code, SRC], check=True)


if __name__ == "__main__":
    unittest.main()
