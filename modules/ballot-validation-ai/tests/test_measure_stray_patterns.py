import importlib.util
import os
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageDraw

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(MODULE))
NAME = "measure_stray_patterns"
_spec = importlib.util.spec_from_file_location(NAME, os.path.join(REPO, "tools", "evidence", NAME + ".py"))
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


class TestStrayRule(unittest.TestCase):
    """The printed card is drawn on the fly with whatever font the generator finds."""

    @classmethod
    def setUpClass(cls):
        cls.gd = tool.load_generator()
        cls.tpl = tool.build_template()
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
        return tool.has_stray(np.asarray(img), boxes, self.tpl)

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
        self.assertFalse(tool.has_stray(np.asarray(img), self.boxes, self.tpl))

    def test_scattered_speckle_is_not_flagged(self):
        img = np.array(self.card.convert("L"))
        for y in range(650, 690, 5):                                         # 2 x 2 dots, 3 px apart
            for x in range(200, 320, 5):
                img[y:y + 2, x:x + 2] = 0
        self.assertFalse(tool.has_stray(img, self.boxes, self.tpl))

    def test_image_without_the_printed_card_is_refused(self):
        img = np.full((850, 1200), 255, np.uint8)
        img[100:140, 100:400] = 0
        with self.assertRaises(ValueError):
            tool.has_stray(img, self.boxes, self.tpl)


class TestReport(unittest.TestCase):
    def test_wilson_interval(self):
        np.testing.assert_allclose(tool.wilson(8, 10), (0.4902, 0.9433), atol=5e-5)
        np.testing.assert_allclose(tool.wilson(0, 10), (0.0, 0.2775), atol=5e-5)

    def test_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out.csv")
            with open(out, "w", encoding="utf-8") as stream:
                stream.write("kept")
            with self.assertRaises(SystemExit):
                tool.main([out, tmp])
            with open(out, encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "kept")

    def test_pipeline_does_not_mention_the_tool(self):
        paths = [os.path.join(MODULE, "main.py"), os.path.join(MODULE, "predict.py")]
        for root, _, files in os.walk(os.path.join(MODULE, "src")):
            paths += [os.path.join(root, f) for f in files if f.endswith(".py")]
        for path in paths:
            with open(path, encoding="utf-8") as stream:
                self.assertNotIn(NAME, stream.read(), os.path.basename(path))


if __name__ == "__main__":
    unittest.main()
