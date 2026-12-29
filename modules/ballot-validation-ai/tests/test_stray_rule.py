"""Luật xử lý ảnh cho dấu ngoài ô (src/stray_rule.py). Ảnh tổng hợp; không huấn luyện."""
import io
import os
import pickle
import subprocess
import sys
import tempfile
import threading
import unittest
import warnings
from unittest import mock

import cv2
import numpy as np
from PIL import ImageDraw

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import preprocess                                                            # noqa: E402
import stray_rule                                                            # noqa: E402

RAN = []


def mark_ran():
    RAN.append(1)


class Payload:
    def __reduce__(self):
        return mark_ran, ()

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


class TestSpill(unittest.TestCase):
    """Mảnh mực >= 30 px có >= 5% nằm ngoài ô. components() là hàm giả: (px ngoài ô, tổng px) mỗi mảnh."""

    def test_boundaries_from_one_call_of_components(self):
        self.assertEqual((stray_rule.SPILL_INK, stray_rule.SPILL_FRACTION, stray_rule.RULE_VERSION), (30, 0.05, 2))
        cases = {"no piece": ([], (False, False)), "29 px": ([(29, 29)], (False, False)),
                 "29 px, much outside": ([(2, 29)], (False, False)), "30 px": ([(2, 30)], (False, True)),
                 "below 5%": ([(39, 1000)], (False, False)), "at 5%": ([(5, 100)], (False, True)),
                 "just under 5%": ([(4, 100)], (False, False)), "one of two": ([(0, 100), (3, 40)], (False, True))}
        for name, (pieces, expected) in cases.items():
            found = np.array(pieces, int).reshape(-1, 2)
            with self.subTest(name), mock.patch.object(stray_rule, "components", return_value=found) as parts:
                self.assertEqual(stray_rule.rule_flags(None, None, None), expected)
                parts.assert_called_once()
                self.assertEqual(stray_rule.has_stray(None, None, None), expected[0])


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


    def test_no_pickle_in_the_content_is_run(self):
        pickle.loads(pickle.dumps(Payload()))                                # đối chứng: payload có tác dụng thật
        self.assertEqual(RAN, [1])
        RAN.clear()
        good = {"printed": self.tpl.printed, "ignore": self.tpl.ignore, "excluded": np.array(self.tpl.excluded)}
        for name, data in (("plain pickle", pickle.dumps(Payload())),
                           ("object array", npz(**good, boxes=np.array([Payload()], dtype=object)))):
            with self.subTest(name), self.assertRaises(ValueError):
                stray_rule.load_template(data)
            self.assertEqual(RAN, [], name)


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
        cv2.imwrite(os.path.join(self.raw, "bi_mat_to.png"),                # thẻ khớp mẫu, chỉ khác cỡ
                    np.pad(np.asarray(clean), ((0, 10), (0, 10)), constant_values=255))
        entry = {"boxes": [list(b) for b in boxes]}
        self.layouts = {name: entry for name in os.listdir(self.raw)}

    def flags(self, files, **kwargs):
        return stray_rule.stray_flags(np.array(files), self.raw, self.layouts, self.tpl, **kwargs)

    def test_flags_follow_the_order_of_the_files(self):
        files = ["bi_mat_dau.png", "sach.png"] * 5 + ["sach.png"]
        out = self.flags(files)
        self.assertEqual((out.dtype, out.shape, out[:, 0].tolist()),
                         (np.dtype(bool), (11, 2), [True, False] * 5 + [False]))
        self.assertEqual(out[:, 1].tolist(), [True, False] * 5 + [False])     # dấu xa nằm ngoài ô hẳn
        self.assertEqual(self.flags([]).shape, (0, 2))

    def test_errors_give_the_row_number_and_no_name(self):
        self.layouts["bi_mat_khuyet.png"] = {"boxes": [[1, 2, 3, "bi_mat"]] * 5}
        cv2.imwrite(os.path.join(self.raw, "bi_mat_khuyet.png"), np.full((850, 1200), 255, np.uint8))
        cv2.imwrite(os.path.join(self.raw, "bi_mat_thieu.png"), np.full((850, 1200), 255, np.uint8))
        for name in ("bi_mat_trang.png", "bi_mat_co.png", "bi_mat_hong.png", "bi_mat_thieu.png",
                     "bi_mat_khuyet.png", "bi_mat_khong_co.png", "../bi_mat.png", "bi_mat_to.png"):
            with self.subTest(name):
                with self.assertRaises(ValueError) as caught:
                    self.flags(["sach.png", name])
                self.assertRegex(str(caught.exception), "dòng 2 ")
                self.assertNotIn("bi_mat", str(caught.exception))
                self.assertIsNone(caught.exception.__cause__)
                self.assertTrue(caught.exception.__suppress_context__ or caught.exception.__context__ is None)
                with self.assertRaisesRegex(ValueError, "dòng 42 "):          # dòng của manifest do người gọi đưa vào
                    self.flags(["sach.png", name], rows=[7, 41])

    def test_non_finite_boxes_are_a_layout_error(self):
        good = self.layouts["sach.png"]["boxes"]
        for value in (float("nan"), float("inf")):
            self.layouts["bi_mat_dau.png"] = {"boxes": [[value] + list(good[0][1:])] + good[1:]}
            with self.subTest(value), self.assertRaisesRegex(ValueError, "sai ROI của ảnh ở dòng 2 "):
                self.flags(["sach.png", "bi_mat_dau.png"])

    def test_the_warning_settings_are_left_as_they_were(self):
        """read_gray uses catch_warnings, which restores wrongly when two threads overlap. The header reads are
        ordered here so that they do: the second enters while the first is inside, and leaves after it."""
        real_fit, real_open, real_read = preprocess._tiff_values_fit, preprocess.Image.open, np.fromfile
        first_inside, second_inside, first_left = threading.Event(), threading.Event(), threading.Event()
        order, lock = [], threading.Lock()

        def fit(*args):                                  # ngay trước catch_warnings: luồng thứ hai đợi ở đây
            with lock:
                order.append(threading.get_ident())
            if order[0] != threading.get_ident():
                self.assertTrue(first_inside.wait(10))
            return real_fit(*args)

        def opened(*args, **kwargs):                     # bên trong catch_warnings
            if order[0] == threading.get_ident():
                first_inside.set()
                self.assertTrue(second_inside.wait(10))
            else:
                second_inside.set()
                self.assertTrue(first_left.wait(10))
            return real_open(*args, **kwargs)

        def read(*args, **kwargs):                       # đọc sau khi đã ra khỏi catch_warnings
            if order[0] == threading.get_ident():
                first_left.set()
            return real_read(*args, **kwargs)

        with warnings.catch_warnings():                  # không để phép thử khác bị ảnh hưởng
            warnings.resetwarnings()                     # phép thử trước có thể đã làm rò đúng bộ lọc đang tìm
            warnings.simplefilter("default")
            filters, show = list(warnings.filters), warnings.showwarning
            with mock.patch.object(preprocess, "_tiff_values_fit", fit), \
                    mock.patch.object(preprocess.Image, "open", opened), mock.patch.object(np, "fromfile", read):
                self.flags(["sach.png", "sach.png"])
            self.assertEqual(len(set(order)), 2)
            self.assertEqual(warnings.filters, filters)
            self.assertIs(warnings.showwarning, show)

    def test_the_rule_imports_without_torch(self):
        code = "import sys; sys.path.insert(0, sys.argv[1]); import stray_rule; assert 'torch' not in sys.modules"
        subprocess.run([sys.executable, "-c", code, SRC], check=True)


if __name__ == "__main__":
    unittest.main()
