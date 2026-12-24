"""R10 measurements on a ballot-like page with text and lines (finding A-027).

The generated ballot template is a project-owned research drawing and is NOT an
official electoral ballot template. The page is drawn in memory with invented
field values; nothing is saved. Limits set inside these tests are test values
only and suggest no threshold.

Drawing the page needs one of the fonts listed in the generator (DejaVu, Times
or Arial). Without one, get_font raises and these tests error.
"""
import importlib.util
import os
import sys
import unittest
from unittest import mock

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from config import CFG                                                   # noqa: E402
from preprocess import GENERATOR_PATH                                    # noqa: E402
import reason_codes as rc                                                # noqa: E402

FIELDS = ("ho_ten", "ngay_sinh", "gioi_tinh", "noi_cu_tru_1", "noi_cu_tru_2",
          "so_can_cuoc", "so_the_cu_tri", "khu_vuc_bo_phieu", "xa_phuong", "tinh_tp")


class TestR10OnBallotPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("generate_dataset", GENERATOR_PATH)
        cls.gen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.gen)
        img, _ = cls.gen.draw_ballot_template([f"TEST {i}" for i in range(1, 6)],
                                              dict.fromkeys(FIELDS, "TEST"))
        cls.page = np.asarray(img.convert("L"), dtype=np.uint8)
        mean = cls.page.mean()
        cls.blurred = cv2.GaussianBlur(cls.page, (0, 0), 2)
        cls.darker = (cls.page * 0.7).astype(np.uint8)
        cls.flatter = np.rint(mean + (cls.page - mean) * 0.5).astype(np.uint8)

    def measure(self, image):
        return rc.r10_image_quality("test-page", image).detail

    def test_page_has_generator_size_and_content(self):
        self.assertEqual(self.page.shape, (self.gen.IMG_H, self.gen.IMG_W))
        self.assertGreater(self.measure(self.page)["contrast"], 10)

    def test_blur_lowers_blur_variance(self):
        self.assertLess(self.measure(self.blurred)["blur_variance"],
                        self.measure(self.page)["blur_variance"])

    def test_darker_copy_lowers_brightness(self):
        self.assertLess(self.measure(self.darker)["brightness"],
                        self.measure(self.page)["brightness"])

    def test_flatter_copy_lowers_contrast_around_same_mean(self):
        page, flatter = self.measure(self.page), self.measure(self.flatter)
        self.assertAlmostEqual(flatter["brightness"], page["brightness"], delta=1)
        self.assertLess(flatter["contrast"], page["contrast"])

    def test_configuration_on_disk_requires_review(self):
        for name in ("page", "blurred", "darker", "flatter"):
            with self.subTest(name):
                res = rc.r10_image_quality("test-page", getattr(self, name))
                self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)
                self.assertIsNone(res.confidence)

    def test_in_memory_blur_limit_separates_sharp_from_blurred(self):
        between = (self.measure(self.page)["blur_variance"]
                   + self.measure(self.blurred)["blur_variance"]) / 2
        limits = {"approved": True, "min_blur_variance": between,
                  "brightness_range": [0, 255], "min_contrast": 0}
        with mock.patch.dict(CFG["reason_codes"], {"r10": limits}):
            self.assertEqual(rc.r10_image_quality("test-page", self.page).review_status, rc.PASS)
            self.assertEqual(rc.r10_image_quality("test-page", self.blurred).review_status, rc.FLAGGED)


if __name__ == "__main__":
    unittest.main()
