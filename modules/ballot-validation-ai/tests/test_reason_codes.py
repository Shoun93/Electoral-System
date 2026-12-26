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
        self.assertFalse(a.handbook_approved)
        self.assertFalse(a.label_resolved)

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


class TestLabelMapping(_CFGSandbox):
    """Bảng ánh xạ dưới đây là giá trị thử nghiệm tổng hợp, KHÔNG phải quy tắc pháp lý."""

    FILLED = {"version": "synthetic-1", "approved": True, "map": {"valid": "LEGAL_VALID"}}
    ABSENT = object()

    def assign(self, block, approved=True):
        CFG["legal_label"] = {"approved": approved, "handbook_version": "synthetic-1"}
        if block is not self.ABSENT:
            CFG["legal_label"]["label_mapping"] = block
        a = ll.assign_legal_label("valid")
        self.assertEqual((a.legal_label, a.handbook_approved, a.label_resolved), (ll.LEGAL_UNRESOLVED, approved, False))
        with self.assertRaises(ll.LegalLabelNotApprovedError):
            ll.require_resolved_for_decision(a)
        return a.provenance.removeprefix("morphological_label:")

    def test_provenance_says_why(self):
        empty = {"version": None, "approved": False, "map": {}}
        self.assertEqual(self.assign(self.FILLED, approved=False), "policy_not_approved")
        for block in (self.ABSENT, empty, {**empty, "approved": True}):
            self.assertEqual(self.assign(block), "mapping_not_specified_by_handbook")
        self.assertEqual(self.assign({**self.FILLED, "approved": False}), "mapping_not_approved")
        for block in (self.FILLED, {**self.FILLED, "version": None, "map": {"blank": "LEGAL_UNRESOLVED"}}):
            self.assertEqual(self.assign(block), "mapping_activation_not_implemented")

    def test_wrong_structure_never_raises(self):
        bad = [None, [], "x", 1, {}, {**self.FILLED, "extra": 1}]
        bad += [{k: v for k, v in self.FILLED.items() if k != key} for key in self.FILLED]
        bad += [{**self.FILLED, key: value} for key, values in (
            ("version", (1, True, [])), ("approved", (None, 1, "true")),
            ("map", (None, [], "x", {"other": "LEGAL_VALID"}, {1: "LEGAL_VALID"}, {"valid": "VALID"},
                     {"valid": None}, {"valid": []}, {"valid": {}}))) for value in values]
        for block in bad:
            with self.subTest(block=block):
                self.assertEqual(self.assign(block), "mapping_malformed")

    def test_handbook_approval_must_be_true_itself(self):
        with self.assertRaises(ll.LegalLabelNotApprovedError):
            ll.require_resolved_for_decision(ll.LegalLabelAssignment("LEGAL_VALID", "synthetic-1", "false", "test"))

    def test_decision_needs_handbook_and_resolved_label(self):
        for label, handbook, ok in (("LEGAL_VALID", True, True), ("LEGAL_INVALID", True, True),
                                    ("LEGAL_VALID", False, False), ("LEGAL_UNRESOLVED", True, False),
                                    ("garbage", True, False)):
            a = ll.LegalLabelAssignment(label, "synthetic-1", handbook, "test")
            with self.subTest(label=label, handbook=handbook):
                if ok:
                    self.assertIs(ll.require_resolved_for_decision(a), a)
                else:
                    with self.assertRaises(ll.LegalLabelNotApprovedError):
                        ll.require_resolved_for_decision(a)


class TestThresholdRanges(_CFGSandbox):
    """Giá trị thử nghiệm tổng hợp trong bộ nhớ, KHÔNG phải đề xuất ngưỡng."""

    R03 = TestBooleanThresholds.R03
    R10 = TestBooleanThresholds.R10
    NOT_NUMBERS = (float("nan"), float("inf"), float("-inf"), "0.5", [0.5], {})

    def check(self, result, status):
        self.assertEqual(result.review_status, status)
        if status == rc.REVIEW_REQUIRED:
            self.assertEqual(result.detail["status_reason"], "UNAPPROVED_OR_MISSING_THRESHOLD")

    def test_r03_threshold_outside_its_range_is_missing(self):
        for key, bad in (("mark_threshold", (*self.NOT_NUMBERS, -0.01, 1.01)),
                         ("max_candidates", (*self.NOT_NUMBERS, -1, 1.5, 4, 10 ** 400))):
            for value in bad:
                for approved in (True, False):
                    with self.subTest(key=key, value=value, approved=approved):
                        CFG["reason_codes"]["r03"] = {**self.R03, "approved": approved, key: value}
                        res = rc.r03_overvote("b1", [0.9, 0.9, 0.1])
                        self.assertEqual(res.review_status, rc.REVIEW_REQUIRED)
                        if key == "mark_threshold":
                            self.assertIsNone(res.detail["marked_count"])

    def test_r03_range_ends_are_usable(self):
        for key, value, status in (("mark_threshold", 0, rc.FLAGGED), ("mark_threshold", 1, rc.PASS),
                                   ("max_candidates", 0, rc.FLAGGED), ("max_candidates", 3, rc.PASS)):
            with self.subTest(key=key, value=value):
                CFG["reason_codes"]["r03"] = {**self.R03, key: value}
                self.check(rc.r03_overvote("b1", [0.9, 0.9, 0.1]), status)

    def test_r10_threshold_outside_its_range_is_missing(self):
        image = np.zeros((64, 64), dtype=np.uint8)
        ranges = [(v, 255) for v in self.NOT_NUMBERS] + [(0, v) for v in self.NOT_NUMBERS]
        ranges += [(-1, 255), (0, 256), (200, 100), (0,), (0, 1, 2), (), "ab", 200, {0: 0, 1: 255}]
        for key, bad in (("min_blur_variance", (*self.NOT_NUMBERS, -0.01)),
                         ("min_contrast", (*self.NOT_NUMBERS, -0.01, 127.51, 10 ** 400)),
                         ("brightness_range", ranges)):
            for value in bad:
                with self.subTest(key=key, value=value):
                    CFG["reason_codes"]["r10"] = {**self.R10, key: value}
                    self.check(rc.r10_image_quality("b1", image), rc.REVIEW_REQUIRED)

    def test_r10_range_ends_are_usable(self):
        image = np.zeros((64, 64), dtype=np.uint8)
        base = {**self.R10, "min_blur_variance": 0, "min_contrast": 0}
        for key, value, status in (("min_contrast", 127.5, rc.FLAGGED), ("brightness_range", [0, 0], rc.PASS),
                                   ("brightness_range", (255, 255), rc.FLAGGED),
                                   ("min_blur_variance", 10 ** 400, rc.FLAGGED)):
            with self.subTest(key=key, value=value):
                CFG["reason_codes"]["r10"] = {**base, key: value}
                self.check(rc.r10_image_quality("b1", image), status)

    def test_no_boxes_is_not_measurable(self):
        CFG["reason_codes"]["r03"] = {**self.R03, "max_candidates": 0}
        res = rc.r03_overvote("b1", [])
        self.assertEqual((res.review_status, res.detail["status_reason"]),
                         (rc.REVIEW_REQUIRED, "NON_FINITE_MEASUREMENT"))

    def test_empty_config_block_is_missing_threshold(self):
        CFG["reason_codes"].update(r03=None, r10=None)
        self.check(rc.r03_overvote("b1", [0.9]), rc.REVIEW_REQUIRED)
        self.check(rc.r10_image_quality("b1", np.zeros((8, 8), dtype=np.uint8)), rc.REVIEW_REQUIRED)

    def test_measurements_that_are_not_finite_are_review_required(self):
        CFG["reason_codes"].update(r03=dict(self.R03), r10={**self.R10, "min_blur_variance": 0, "min_contrast": 0})
        results = [rc.r03_overvote("b1", [value, 0.1]) for value in self.NOT_NUMBERS[:3]]
        results += [rc.r10_image_quality("b1", np.zeros(shape, dtype=np.uint8)) for shape in ((0, 0), (0, 5), (5, 0))]
        for res in results:
            self.assertEqual((res.review_status, res.detail["status_reason"]),
                             (rc.REVIEW_REQUIRED, "NON_FINITE_MEASUREMENT"))


if __name__ == "__main__":
    unittest.main()
