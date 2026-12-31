"""Luật chuyển duyệt ảnh nhiều hạt hoặc mờ (src/quality_rule.py) và chỗ nối vào main.py, predict.py. Ảnh tổng hợp."""
import copy
import csv
import json
import os
import sys
import unittest
from unittest import mock

import cv2
import numpy as np

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src")]

import quality_rule                                                          # noqa: E402
from test_verdict_separation import TH, FakeC45, TempDirCase                 # noqa: E402
from test_wiring import PipelineCase, main, predict, three                   # noqa: E402
from test_wph_pipeline import NestedCase                                     # noqa: E402

LIMITS = quality_rule.settings(main.CFG)


def page():
    """Trang nền sáng có nhiều nét đen rõ, không có hạt."""
    img = np.full((850, 1200), 250, np.uint8)
    img[:8] = 245                            # ba mức sáng: không dính luật ảnh đen trắng
    for y in range(20, 840, 20):
        img[y:y + 4, 60:1140] = 10
    return img


def dotted():
    img = page()
    img[2:850:5, 2:1200:5] = 0                                               # hơn 800 chấm một điểm ảnh giữa các nét
    return img


def blurred():
    return cv2.GaussianBlur(page(), (0, 0), 2)


class TestRule(unittest.TestCase):
    def test_config_values_and_the_keys_of_thresholds_json(self):
        self.assertEqual(LIMITS, {"quality_rule_version": 1, "quality_max_specks": 800, "quality_min_edge": 2.93})

    def test_a_missing_or_wrong_setting_stops(self):
        good = {"max_specks": 800, "min_edge": 2.93}
        for bad in (None, {}, [], {"max_specks": 800}, dict(good, min_edge=None), dict(good, max_specks=True),
                    dict(good, max_specks="800"), dict(good, min_edge=float("nan")), dict(good, max_specks=float("inf")),
                    dict(good, max_specks=-1), dict(good, max_specks=10 ** 400), dict(good, min_edge=-0.1)):
            with self.subTest(bad), self.assertRaisesRegex(ValueError, "quality"):
                quality_rule.settings({"quality": bad})
        with self.assertRaisesRegex(ValueError, "quality"):
            quality_rule.settings({})

    def test_grain_and_blur_are_told_apart(self):
        for name, img, expected in (("sharp", page(), (False, False)), ("dots", dotted(), (True, False)),
                                    ("blur", blurred(), (False, True))):
            with self.subTest(name):
                self.assertEqual(quality_rule.poor_quality(img, LIMITS), expected)

    def test_dark_and_pale_pages_are_not_blurred(self):
        dark, pale = (page() * 0.6).astype(np.uint8), (page() * 0.4 + 100).astype(np.uint8)
        spot = pale.copy()
        spot[0, 0] = 0                                                       # một điểm đen không đổi độ tương phản
        for name, img in (("dark", dark), ("pale", pale), ("spot", spot)):
            with self.subTest(name):
                self.assertEqual(quality_rule.poor_quality(img, LIMITS), (False, False))
                np.testing.assert_allclose(quality_rule.measure(img)[1], quality_rule.measure(page())[1], rtol=0.02)

    def test_the_constants_belong_to_this_version(self):
        self.assertEqual((quality_rule.VERSION, quality_rule.SPECK, quality_rule.EDGE_PERCENTILE), (1, 8, 99.5))

    def test_specks_are_pieces_under_8_pixels(self):
        ink = np.zeros((850, 1200), np.uint8)
        ink[10, 10:17] = 1                                                   # 7 px: hạt
        ink[20, 10:18] = 1                                                   # 8 px: không
        ink[30, 30] = ink[31, 31] = 1                                        # chạm chéo: một hạt
        self.assertEqual(quality_rule.measure(page(), ink)[0], 2)

    def test_the_limits_themselves_are_accepted(self):
        with mock.patch.object(quality_rule, "measure", lambda *a: (800, 2.93)):
            self.assertEqual(quality_rule.poor_quality(None, LIMITS), (False, False))
        with mock.patch.object(quality_rule, "measure", lambda *a: (801, 2.9299)):
            self.assertEqual(quality_rule.poor_quality(None, LIMITS), (True, True))

    def test_one_colour_does_not_divide_by_zero(self):
        self.assertEqual(quality_rule.poor_quality(np.full((850, 1200), 255, np.uint8), LIMITS), (False, True))


class TestFlagsOfFiles(TempDirCase):
    def setUp(self):
        super().setUp()
        for name, img in (("a.png", page()), ("b.png", dotted()), ("c.png", blurred())):
            cv2.imwrite(os.path.join(self.dir, name), img)

    def test_order_and_shape(self):
        out = quality_rule.quality_flags(["c.png", "a.png", "b.png"], self.dir, LIMITS)
        self.assertEqual((out.dtype, out.tolist()), (np.dtype(bool), [[False, True], [False, False], [True, False]]))
        self.assertEqual(quality_rule.quality_flags([], self.dir, LIMITS).shape, (0, 2))

    def test_errors_give_the_row_and_no_name(self):
        inner = os.path.join(self.dir, "trong")
        os.mkdir(inner)
        cv2.imwrite(os.path.join(inner, "a.png"), page())
        cv2.imwrite(os.path.join(self.dir, "bi_mat.png"), page())             # có thật, nhưng nằm ngoài thư mục ảnh
        for name in ("bi_mat.png", "../bi_mat.png"):
            with self.subTest(name), self.assertRaisesRegex(ValueError, "dòng 42 ") as caught:
                quality_rule.quality_flags(["a.png", name], inner, LIMITS, rows=[7, 41])
            self.assertNotIn("bi_mat", str(caught.exception))


class TestPredict(TempDirCase):
    def one(self, img, label="valid", th=None):
        path = os.path.join(self.dir, "x.png")
        cv2.imwrite(path, img)
        with mock.patch.object(predict, "predict_marks_ensemble", lambda *a: three([[0.99, 0.99, 0.01, 0.01, 0.01]])), \
                mock.patch.object(predict, "rule_flags", lambda *a: (False, False)):
            return predict.predict_one(path, FakeC45(label), (None, None), dict(TH, **(th or LIMITS)), {})

    def test_poor_images_are_always_reviewed_and_keep_their_label(self):
        sharp = self.one(page())
        self.assertEqual(sharp["status"], "AUTO_CLASSIFIED")
        for img, reason in ((dotted(), predict.GRAIN_REASON), (blurred(), predict.BLUR_REASON)):
            for label in predict.CFG["labels"]:
                with self.subTest(reason, label=label):
                    r = self.one(img, label)
                    self.assertEqual((r["status"], r["technical_label"], r["confidence"]), ("PENDING_REVIEW", label, 1.0))
                    self.assertIn(reason, r["reason"])
                    self.assertNotIn(reason, sharp["reason"])

    def test_the_limits_come_from_the_run_not_from_the_config(self):
        loose = dict(LIMITS, quality_max_specks=1e9, quality_min_edge=0)
        for img in (dotted(), blurred()):
            self.assertEqual(self.one(img, th=loose)["status"], "AUTO_CLASSIFIED")

    def test_missing_limits_are_an_error_not_a_pass(self):
        path = os.path.join(self.dir, "x.png")
        cv2.imwrite(path, page())
        th = {k: v for k, v in TH.items() if not k.startswith("quality")}
        with mock.patch.object(predict, "predict_marks_ensemble", lambda *a: three([[0.99, 0, 0, 0, 0]])), \
                mock.patch.object(predict, "rule_flags", lambda *a: (False, False)), self.assertRaises(KeyError):
            predict.predict_one(path, FakeC45("valid"), (None, None), th, {})

    def test_a_run_without_the_rule_or_of_another_version_is_refused(self):
        good = dict(TH, threshold_source="OOF_TRAIN_ONLY", limits={"met": True})
        self.assertEqual(predict.load_thresholds(json.dumps(good).encode(), "thresholds.json"), TH)
        for key in LIMITS:
            for change in ({key: None}, {key: -1}, None):
                bad = {k: v for k, v in good.items() if k != key} if change is None else dict(good, **change)
                with self.subTest(key, change=change), self.assertRaisesRegex(SystemExit, "thresholds.json.*main.py"):
                    predict.load_thresholds(json.dumps(bad).encode(), "thresholds.json")


class TestPreflight(PipelineCase):
    def test_a_wrong_setting_stops_before_anything_is_read_or_written(self):
        self.assertIn("quality", self.assert_refused_first(ValueError, quality={"max_specks": None, "min_edge": 2.93}))


class TestPipeline(NestedCase):
    def rows(self, name):
        with open(os.path.join(self.run_dir, name), encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def run_with(self, poor):
        self.poor = poor
        self.run_main()
        return self.read_json("metrics.json"), self.rows("oof_predictions.csv"), self.rows("predictions.csv")

    def test_flags_reach_selection_outer_folds_test_and_reports(self):
        n = len(self.files)
        plain, _, _ = self.run_with(np.zeros((n, 2), bool))
        poor = np.zeros((n, 2), bool)
        poor[::2, 0] = poor[::3, 1] = True
        seen = []
        real = main.nested_group_oof if "nested_group_oof" not in self.stubs else self.stubs["nested_group_oof"]
        self.stubs["nested_group_oof"] = lambda F, y, g, flag, *a, **k: seen.append(np.array(flag)) or real(F, y, g, flag, *a, **k)
        metrics, oof, _ = self.run_with(poor)
        either = poor.any(1)
        np.testing.assert_array_equal(seen[0][:, 0], (self.flagged | either)[self.tr])
        np.testing.assert_array_equal(seen[0][:, 1], self.spilled[self.tr])
        self.assertTrue(self.nested[-1]["pending"][either[self.tr]].all())
        for key, idx in (("quality_rule_train", self.tr), ("quality_rule_observed_test", self.te)):
            self.assertEqual(metrics[key], {"n": len(idx), "n_grainy": int(poor[idx, 0].sum()),
                                            "n_blurry": int(poor[idx, 1].sum()), "n_flagged": int(either[idx].sum())})
        self.assertEqual(sum(r["quality_flag"] == "True" for r in oof), int(either[self.tr].sum()))
        self.assertTrue(all(r["pending"] == "True" for r in oof if r["quality_flag"] == "True"))
        # luật dấu ngoài ô được báo cáo riêng, không lẫn cờ chất lượng ảnh
        for key in ("stray_rule_train", "stray_rule_observed_test"):
            self.assertEqual(metrics[key], plain[key])
        self.assertEqual(sum(r["stray_flag"] == "True" for r in oof), int(self.flagged[self.tr].sum()))

    def test_every_poor_image_is_reviewed_on_test(self):
        _, _, tested = self.run_with(np.ones((len(self.files), 2), bool))
        self.assertEqual({r["status"] for r in tested}, {"PENDING_REVIEW"})

    def test_test_images_are_measured_only_after_the_selection(self):
        order = []
        final = main.select_final
        self.stubs["select_final"] = lambda *a, **k: order.append("select") or final(*a, **k)
        flags = self.stubs["quality_flags"]
        self.stubs["quality_flags"] = lambda files, *a, **k: order.append(self.rows_of(files)) or flags(files, *a, **k)
        self.run_main()
        self.assertEqual(order, [self.tr.tolist(), "select", self.te.tolist()])

    def test_the_settings_used_are_written_for_predict(self):
        cfg = {"max_specks": 123, "min_edge": 1.5}
        self.cfg["quality"] = copy.deepcopy(cfg)
        self.run_main()
        th = self.read_json("thresholds.json")
        self.assertEqual([th[k] for k in LIMITS], [1, 123, 1.5])
        self.assertEqual(self.quality_seen, [quality_rule.settings({"quality": cfg})] * 2)


if __name__ == "__main__":
    unittest.main()
