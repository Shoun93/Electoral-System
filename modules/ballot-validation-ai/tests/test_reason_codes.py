import copy
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from config import CFG                                                   # noqa: E402
import reason_codes as rc                                                # noqa: E402
import legal_label as ll                                                 # noqa: E402


class _CFGSandbox(unittest.TestCase):
    """Snapshot/restore CFG around each test so tests can set approved thresholds
    without leaking state into other test modules (CFG is a shared module-level dict)."""

    def setUp(self):
        self._snapshot = copy.deepcopy(CFG)

    def tearDown(self):
        CFG.clear()
        CFG.update(self._snapshot)


class TestR10ImageQuality(_CFGSandbox):
    def _img(self, brightness=128, noise=0.0):
        rng = np.random.default_rng(0)
        base = np.full((64, 64), brightness, dtype=np.float64)
        if noise:
            base += rng.normal(0, noise, base.shape)
        return np.clip(base, 0, 255).astype(np.uint8)

    def test_unapproved_is_review_required_even_with_good_image(self):
        CFG["reason_codes"]["r10"] = {"approved": False, "min_blur_variance": 1,
                                       "brightness_range": [0, 255], "min_contrast": 0}
        res = rc.r10_image_quality("b1", self._img(noise=5))
        self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)

    def test_missing_threshold_is_review_required(self):
        CFG["reason_codes"]["r10"] = {"approved": True}
        res = rc.r10_image_quality("b1", self._img(noise=5))
        self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)

    def test_approved_pass_on_good_image(self):
        CFG["reason_codes"]["r10"] = {"approved": True, "min_blur_variance": 0.0,
                                       "brightness_range": [0, 255], "min_contrast": 0.0}
        res = rc.r10_image_quality("b1", self._img(noise=5))
        self.assertEqual(res.review_status, rc.PASS)

    def test_approved_flagged_on_blank_flat_image(self):
        # Ảnh phẳng tuyệt đối: blur_variance=0, contrast=0 -> phải FLAGGED khi ngưỡng > 0.
        CFG["reason_codes"]["r10"] = {"approved": True, "min_blur_variance": 1.0,
                                       "brightness_range": [0, 255], "min_contrast": 1.0}
        res = rc.r10_image_quality("b1", self._img(noise=0))
        self.assertEqual(res.review_status, rc.FLAGGED)

    def test_rejects_non_grayscale_input(self):
        with self.assertRaises(ValueError):
            rc.r10_image_quality("b1", np.zeros((4, 4, 3), dtype=np.uint8))

    def test_result_schema_fields_present(self):
        CFG["reason_codes"]["r10"] = {"approved": False}
        res = rc.r10_image_quality("ballot-42", self._img(), evidence_ref="img/42.png")
        self.assertEqual(res.ballot_ref, "ballot-42")
        self.assertEqual(res.reason_code, "R10")
        self.assertEqual(res.evidence_ref, "img/42.png")
        self.assertTrue(res.created_at)
        self.assertEqual(res.rule_version, rc.RULE_VERSION)


class TestR03Overvote(_CFGSandbox):
    def test_disabled_without_config_is_review_required(self):
        CFG["reason_codes"]["r03"] = {"approved": False}
        res = rc.r03_overvote("b1", [0.9, 0.9, 0.1])
        self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)

    def test_approved_pass_within_max_candidates(self):
        CFG["reason_codes"]["r03"] = {"approved": True, "mark_threshold": 0.5, "max_candidates": 1}
        res = rc.r03_overvote("b1", [0.9, 0.1, 0.2])
        self.assertEqual(res.review_status, rc.PASS)
        self.assertEqual(res.detail["marked_count"], 1)

    def test_approved_flagged_when_exceeding_max_candidates(self):
        CFG["reason_codes"]["r03"] = {"approved": True, "mark_threshold": 0.5, "max_candidates": 1}
        res = rc.r03_overvote("b1", [0.9, 0.9, 0.1])
        self.assertEqual(res.review_status, rc.FLAGGED)
        self.assertEqual(res.detail["marked_count"], 2)

    def test_boundary_exactly_at_max_candidates_passes(self):
        CFG["reason_codes"]["r03"] = {"approved": True, "mark_threshold": 0.5, "max_candidates": 2}
        res = rc.r03_overvote("b1", [0.9, 0.9, 0.1])
        self.assertEqual(res.review_status, rc.PASS)

    def test_rejects_out_of_range_probabilities(self):
        with self.assertRaises(ValueError):
            rc.r03_overvote("b1", [1.5, 0.2])


class TestBooleanThresholds(_CFGSandbox):
    """Ngưỡng dưới đây là giá trị thử nghiệm tổng hợp, đặt trong bộ nhớ, KHÔNG phải đề xuất."""

    R03 = {"approved": True, "mark_threshold": 0.5, "max_candidates": 1}
    R10 = {"approved": True, "min_blur_variance": 1.0, "brightness_range": [0, 255], "min_contrast": 1.0}

    def test_r03_boolean_threshold_is_missing_threshold(self):
        for key in ("mark_threshold", "max_candidates"):
            for value in (True, False):
                with self.subTest(key=key, value=value):
                    CFG["reason_codes"]["r03"] = {**self.R03, key: value}
                    res = rc.r03_overvote("b1", [0.9, 0.9, 0.1])
                    self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)
                    self.assertEqual(res.detail["status_reason"], "UNAPPROVED_OR_MISSING_THRESHOLD")
                    if key == "mark_threshold":
                        self.assertIsNone(res.detail["marked_count"])

    def test_r10_boolean_threshold_is_missing_threshold(self):
        image = np.zeros((64, 64), dtype=np.uint8)
        for value in (True, False):
            for key, bad in (("min_blur_variance", value), ("min_contrast", value),
                             ("brightness_range", [value, 255]), ("brightness_range", [0, value])):
                with self.subTest(key=key, bad=bad):
                    CFG["reason_codes"]["r10"] = {**self.R10, key: bad}
                    res = rc.r10_image_quality("b1", image)
                    self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)
                    self.assertEqual(res.detail["status_reason"], "UNAPPROVED_OR_MISSING_THRESHOLD")

    def test_r10_boolean_as_whole_range_is_missing_threshold(self):
        image = np.zeros((64, 64), dtype=np.uint8)
        for approved in (True, False):
            for value in (True, False):
                with self.subTest(approved=approved, value=value):
                    CFG["reason_codes"]["r10"] = {**self.R10, "approved": approved, "brightness_range": value}
                    res = rc.r10_image_quality("b1", image)
                    self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)
                    self.assertEqual(res.detail["status_reason"], "UNAPPROVED_OR_MISSING_THRESHOLD")

    def test_r10_scalar_range_unapproved_is_review_required(self):
        CFG["reason_codes"]["r10"] = {**self.R10, "approved": False, "brightness_range": 200}
        res = rc.r10_image_quality("b1", np.zeros((64, 64), dtype=np.uint8))
        self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)

    def test_zero_and_one_remain_numbers(self):
        # Đối chứng: 0 và 1 bằng False/True nhưng vẫn là ngưỡng hợp lệ.
        for max_candidates, status in ((0, rc.FLAGGED), (1, rc.PASS)):
            CFG["reason_codes"]["r03"] = {**self.R03, "mark_threshold": 1, "max_candidates": max_candidates}
            self.assertEqual(rc.r03_overvote("b1", [1.0, 0.1]).review_status, status)
        for limit, status in ((0, rc.PASS), (1, rc.FLAGGED)):
            CFG["reason_codes"]["r10"] = {"approved": True, "min_blur_variance": limit,
                                          "brightness_range": [0, 1], "min_contrast": limit}
            res = rc.r10_image_quality("b1", np.zeros((64, 64), dtype=np.uint8))
            self.assertEqual(res.review_status, status)


class TestReasonCodeStubs(_CFGSandbox):
    def test_r04_through_r08_are_review_required(self):
        for fn, code in [(rc.r04_stub, "R04"), (rc.r05_stub, "R05"), (rc.r06_stub, "R06"),
                          (rc.r07_stub, "R07"), (rc.r08_stub, "R08")]:
            res = fn("b1")
            self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)
            self.assertEqual(res.reason_code, code)


class TestLegalLabelRegistry(_CFGSandbox):
    def test_unapproved_registry_is_always_unresolved(self):
        CFG["legal_label"] = {"approved": False, "handbook_version": None}
        a = ll.assign_legal_label("valid")
        self.assertEqual(a.legal_label, ll.LEGAL_UNRESOLVED)
        self.assertFalse(a.approved)

    def test_approved_registry_without_mapping_still_unresolved(self):
        # Hạ tầng duyệt KHÔNG tự phát minh ánh xạ pháp lý — vẫn UNRESOLVED cho tới khi
        # handbook thật sự định nghĩa ánh xạ (ngoài phạm vi module này).
        CFG["legal_label"] = {"approved": True, "handbook_version": "v1-approved-2026"}
        a = ll.assign_legal_label("valid")
        self.assertEqual(a.legal_label, ll.LEGAL_UNRESOLVED)

    def test_unresolved_assignment_cannot_drive_final_decision(self):
        CFG["legal_label"] = {"approved": False, "handbook_version": None}
        a = ll.assign_legal_label("valid")
        with self.assertRaises(ll.LegalLabelNotApprovedError):
            ll.require_resolved_for_decision(a)


if __name__ == "__main__":
    unittest.main()
