"""A04-R1: trạng thái trung thực của các luật R03-R10 và của legal_label.

Ngưỡng trong file này chỉ là giá trị thử trong bộ nhớ, không phải ngưỡng được duyệt
hay đề xuất. Ảnh và xác suất đều là mảng tổng hợp.
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from config import CFG                                                   # noqa: E402
import reason_codes as rc                                                # noqa: E402
import legal_label as ll                                                 # noqa: E402

NOT_IMPL = "NOT_IMPLEMENTED"
PENDING = "IMPLEMENTED_PENDING_VERIFICATION"
STUBS = {"R04": "r04_stub", "R05": "r05_stub", "R06": "r06_stub",
         "R07": "r07_stub", "R08": "r08_stub"}
R03_TEST = {"approved": True, "mark_threshold": 0.5, "max_candidates": 1}
R10_TEST = {"approved": True, "min_blur_variance": 0.0, "brightness_range": [0, 255],
            "min_contrast": 0.0}
GRAY = np.full((16, 16), 128, dtype=np.uint8)


def _cfg(**rules):
    return mock.patch.dict(CFG, {"reason_codes": rules})


class TestRuleStatus(unittest.TestCase):
    def test_t_lbl_06_stubs_are_not_implemented_under_any_config(self):
        configs = [{}, {c.lower(): {"approved": False} for c in STUBS},
                   {c.lower(): {"approved": True} for c in STUBS}]
        for config in configs:
            for code, name in STUBS.items():
                with self.subTest(code=code, config=config), _cfg(**config):
                    res = getattr(rc, name)("b1")
                    self.assertEqual(res.implementation_status, NOT_IMPL)
                    self.assertEqual(res.detection_method, "not_implemented")
                    self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)

    def test_t_lbl_06_default_status_is_not_implemented(self):
        res = rc.DetectionResult("b1", "RXX", "rule", None, "", rc.REVIEW_REQUIRED, "v", "t")
        self.assertEqual(res.implementation_status, NOT_IMPL)

    def test_t_lbl_07_r03_without_approved_thresholds(self):
        cases = [{"approved": False},
                 {"approved": True, "max_candidates": 1},
                 {"approved": True, "mark_threshold": 0.5},
                 {**R03_TEST, "approved": False}]
        for config in cases:
            with self.subTest(config=config), _cfg(r03=config):
                res = rc.r03_overvote("b1", [0.9, 0.9, 0.1])
                self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)
                self.assertIsNone(res.confidence)

    def test_t_lbl_07_r10_without_approved_thresholds(self):
        cases = [{"approved": False},
                 {"approved": True},
                 {**R10_TEST, "min_contrast": None},
                 {**R10_TEST, "approved": False}]
        for config in cases:
            with self.subTest(config=config), _cfg(r10=config):
                res = rc.r10_image_quality("b1", GRAY)
                self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)
                self.assertIsNone(res.confidence)

    def test_ac3_r03_box_close_to_threshold_has_no_confidence(self):
        with _cfg(r03=R03_TEST):
            res = rc.r03_overvote("b1", [0.5001, 0.4999, 0.1])
        self.assertIsNone(res.confidence)
        self.assertEqual(res.detail["marked_count"], 1)
        self.assertEqual(res.review_status, rc.PASS)

    def test_a_ac_04_rule_status_covers_r03_to_r10(self):
        self.assertEqual(rc.RULE_STATUS, {
            "R03": PENDING, "R04": NOT_IMPL, "R05": NOT_IMPL, "R06": NOT_IMPL,
            "R07": NOT_IMPL, "R08": NOT_IMPL, "R09": NOT_IMPL, "R10": PENDING})
        self.assertEqual(rc.RULE_OWNER, {"R09": "UNRESOLVED"})
        self.assertEqual(rc.RULE_VERSION, "reason_codes_v2")

    def test_a_ac_04_every_detector_reads_status_from_rule_status(self):
        calls = {"R03": lambda: rc.r03_overvote("b1", [0.1]),
                 "R10": lambda: rc.r10_image_quality("b1", GRAY)}
        calls.update({c: (lambda n=n: getattr(rc, n)("b1")) for c, n in STUBS.items()})
        for code, call in calls.items():
            with self.subTest(code=code):
                self.assertEqual(call().implementation_status, rc.RULE_STATUS[code])
                with mock.patch.dict(rc.RULE_STATUS, {code: "SENTINEL"}):
                    self.assertEqual(call().implementation_status, "SENTINEL")


class TestLegalLabelNeverApprovedWhenUnresolved(unittest.TestCase):
    def test_t_lbl_12_approved_handbook_without_mapping_is_not_approved(self):
        with mock.patch.dict(CFG, {"legal_label": {"approved": True, "handbook_version": "x"}}):
            a = ll.assign_legal_label("valid")
        self.assertEqual(a.legal_label, ll.LEGAL_UNRESOLVED)
        self.assertIs(a.handbook_approved, True)
        self.assertIs(a.label_resolved, False)
        self.assertEqual(a.handbook_version, "x")
        self.assertEqual(a.provenance, "morphological_label:mapping_not_specified_by_handbook")
        with self.assertRaises(ll.LegalLabelNotApprovedError):
            ll.require_resolved_for_decision(a)


if __name__ == "__main__":
    unittest.main()
