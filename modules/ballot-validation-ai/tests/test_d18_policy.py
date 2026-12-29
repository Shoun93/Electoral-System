"""WP-K: phép chọn theo chính sách D-18 (PM, 2026-12-26). Số liệu giả, cờ chỉ mở trong bộ nhớ, không huấn luyện."""
import csv
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(MODULE, "src"), MODULE, os.path.dirname(os.path.abspath(__file__))]

import ablation                                                              # noqa: E402
import decision                                                              # noqa: E402
import evaluate                                                              # noqa: E402
import main                                                                  # noqa: E402
from test_wph_pipeline import NestedCase                                     # noqa: E402

D18 = dict(acceptance_policy_approved=True, oof_selection_authorized=True, nested_oof_selection_implemented=True,
           invalid_labels=[2, 3, 4], nfr10_target=0.98, coverage_min=0.72, selective_risk_max=0.02)


def policy():
    return mock.patch.dict(decision.CFG["decision"], D18)


def counts(n=1000, pending=0, wrong=0, invalid=100, caught=100):
    """Báo cáo từ mảng thật: `wrong` phiếu tự động sai, `invalid - caught` phiếu INVALID tự nhận là valid."""
    missed = invalid - caught
    y = np.zeros(n, int)
    y[:invalid] = 2
    pred = y.copy()
    pred[:missed] = 0                                       # INVALID lọt: cũng là tự động sai
    pred[invalid:invalid + wrong - missed] = 1
    flags = np.zeros(n, bool)
    flags[n - pending:] = True
    return decision.screening_report(y, pred, flags, invalid_labels=[2, 3, 4])


def referred(pending, invalid_referred, missed, wrong):
    """1000 phiếu, 100 INVALID. Có phiếu INVALID nằm trong phần chờ duyệt, nên automatic recall khác screening recall.
    missed: INVALID tự nhận là valid; wrong: phiếu thường tự động sai."""
    y = np.zeros(1000, int)
    y[:100] = 2
    pred = y.copy()
    pred[:missed] = 0
    pred[100:100 + wrong] = 1
    flags = np.zeros(1000, bool)
    flags[100 - invalid_referred:100] = True
    flags[1000 - (pending - invalid_referred):] = True
    return decision.screening_report(y, pred, flags, invalid_labels=[2, 3, 4])


class TestPolicy(unittest.TestCase):
    def test_ceiling_is_feasible_on_screening_recall_only(self):
        y = np.arange(50) % 5
        report = decision.screening_report(y, y, y == 3, invalid_labels=[2, 3, 4])
        self.assertLess(report["automatic_invalid_recall"], D18["nfr10_target"])
        self.assertEqual((report["invalid_interception_rate"], report["coverage"], report["selective_risk"]),
                         (1.0, 0.8, 0.0))
        with policy():
            self.assertTrue(decision.feasible(report))
            everything = decision.screening_report(y, y, np.ones(50, bool), invalid_labels=[2, 3, 4])
            self.assertEqual(everything["invalid_interception_rate"], 1.0)
            self.assertFalse(decision.feasible(everything))

    def test_among_feasible_reports_coverage_then_risk_then_screening_recall(self):
        with policy():
            for better, worse in ((counts(pending=100, wrong=10, caught=98), counts(pending=200)),
                                  (counts(pending=100, wrong=2, caught=98), counts(pending=100, wrong=3)),
                                  (counts(pending=100, wrong=2, caught=100), counts(pending=100, wrong=2, caught=99))):
                self.assertTrue(decision.feasible(better) and decision.feasible(worse))
                self.assertGreater(decision.rank(better), decision.rank(worse))

    def test_both_orders_use_screening_recall_not_automatic_recall(self):
        with policy():
            for pending, feasible, missed in ((100, True, 1), (500, False, 3)):        # không đạt: recall dưới 0.98
                better = referred(pending, invalid_referred=50, missed=missed, wrong=1)      # automatic 0.49 / 0.47
                worse = referred(pending, invalid_referred=0, missed=missed + 1, wrong=0)    # automatic 0.98 / 0.96
                self.assertEqual((better["coverage"], better["selective_risk"]),
                                 (worse["coverage"], worse["selective_risk"]))
                self.assertEqual((decision.feasible(better), decision.feasible(worse)), (feasible, feasible))
                self.assertGreater(decision.rank(better), decision.rank(worse))

    def test_referring_everything_misses_coverage_and_risk(self):
        with policy():
            everything = counts(pending=1000)
            self.assertIsNone(everything["selective_risk"])
            self.assertEqual(decision.rank(everything)[:2], (0, -2))

    def test_nothing_is_feasible_without_the_approval(self):
        report = counts(pending=100)
        with policy():
            self.assertTrue(decision.feasible(report))
            with mock.patch.dict(decision.CFG["decision"], acceptance_policy_approved=False):
                self.assertFalse(decision.feasible(report))

    def test_a_rounded_value_that_misses_its_target_does_not_pass(self):
        cases = {"selective_risk": (counts(n=1347, wrong=27), 0.02),
                 "invalid_interception_rate": (counts(n=5100, invalid=4999, caught=4899), 0.98),
                 "coverage": (counts(n=25001, pending=7001), 0.72)}
        with policy():
            for name, (report, written) in cases.items():
                with self.subTest(name):
                    self.assertEqual(report[name], written)           # số được ghi vẫn làm tròn
                    self.assertFalse(decision.feasible(report))
                    self.assertEqual(decision.rank(report)[:2], (0, -1))

    def test_a_value_exactly_on_its_target_passes(self):
        with policy():
            self.assertTrue(decision.feasible(counts(n=1750, pending=490, wrong=0, caught=98)))     # 0.72, 0.98
            self.assertTrue(decision.feasible(counts(n=1750, pending=400, wrong=27, caught=100)))   # risk 0.02


class TestInfeasibleOrder(unittest.TestCase):
    """D-18b (B2). `counts(pending, wrong, caught)`: n=1000, 100 INVALID; wrong gồm cả INVALID bị lọt."""

    def better(self, first, second, misses=None):
        with policy():
            self.assertFalse(decision.feasible(first) or decision.feasible(second))
            found = [sum(decision._violations(r)) for r in (first, second)]
            self.assertEqual(found, misses or [found[0]] * 2)
            self.assertGreater(decision.rank(first), decision.rank(second))

    def test_fewer_missed_limits_first(self):
        self.better(counts(pending=500, caught=95), counts(pending=500, wrong=20, caught=97), [2, 3])

    def test_every_feasible_report_is_above_a_single_missed_limit(self):
        with policy():
            feasible, missed = counts(pending=280), counts(pending=0, wrong=21)       # coverage 0.72; 1.0 nhưng risk 0.021
            self.assertTrue(decision.feasible(feasible))
            self.assertEqual(sum(decision._violations(missed)), 1)
            self.assertGreater(missed["coverage"], feasible["coverage"])
            self.assertGreater(decision.rank(feasible), decision.rank(missed))

    def test_referring_everything_is_last_among_equal_misses(self):
        everything = counts(pending=1000)                                              # trượt coverage, risk
        self.better(counts(pending=500, wrong=5, caught=95), everything, [2, 2])       # trượt recall, coverage
        self.better(counts(pending=999, wrong=1, caught=99), everything, [2, 2])       # đúng một phiếu tự động

    def test_below_target_screening_recall_comes_before_coverage(self):
        self.better(counts(pending=600, wrong=4, caught=97), counts(pending=400, wrong=4, caught=96))

    def test_screening_recall_counts_only_up_to_its_target(self):
        self.better(counts(pending=400, wrong=2, caught=98), counts(pending=500, wrong=0, caught=100))

    def test_risk_at_or_below_the_limit_is_equal_and_coverage_decides(self):
        self.better(counts(n=2000, pending=995, wrong=20), counts(pending=500, wrong=0))          # 0.0199 và 0

    def test_above_the_limit_lower_risk_comes_before_coverage(self):
        self.better(counts(pending=200, wrong=17), counts(pending=100, wrong=27), [1, 1])         # 0.021 và 0.03
        self.better(counts(n=2000, pending=1000, wrong=21), counts(pending=400, wrong=18))      # như trên, trượt cả coverage

    def test_values_that_round_to_the_limit_are_compared_unrounded(self):
        high, low = counts(n=6000, invalid=4999, caught=4899, pending=3000), \
            counts(n=4000, invalid=2999, caught=2939, pending=1500)
        self.assertEqual((high["invalid_interception_rate"], low["invalid_interception_rate"]), (0.98, 0.98))
        self.better(high, low)                                                   # 0.979996 trên 0.979993
        first, second = counts(n=3000, pending=1603, wrong=28), counts(n=2000, pending=653, wrong=27)
        self.assertEqual((first["selective_risk"], second["selective_risk"]), (0.02, 0.02))
        self.better(first, second)                                               # 0.0200429 dưới 0.0200445

    def test_a_report_without_recall_is_worst(self):
        y = np.zeros(1000, int)
        no_invalid = decision.screening_report(y, y, np.arange(1000) < 400, invalid_labels=[2, 3, 4])
        self.better(counts(pending=500, caught=95), no_invalid, [2, 2])


class TestLimitsLine(unittest.TestCase):
    SCOPE = "giới hạn kỹ thuật cho dữ liệu giả lập, không phải nghiệm thu"

    def test_met_missed_and_null_risk(self):
        cases = [(counts(pending=100), []),
                 (counts(pending=400), ["coverage"]),
                 (counts(pending=400, wrong=40, caught=90), ["screening_recall", "coverage", "selective_risk"]),
                 (counts(pending=1000), ["coverage", "selective_risk"])]
        with policy():
            for report, missed in cases:
                with self.subTest(missed=missed):
                    found = decision.limits_status(report)
                    self.assertEqual((found["met"], found["missed"]), (not missed, missed))
                    head = "KHÔNG ĐẠT: " + ", ".join(missed) if missed else "ĐẠT"
                    self.assertEqual(found["text"], f"{head} ({self.SCOPE})")


class TestReports(unittest.TestCase):
    def test_blank_rows_are_counted_apart(self):
        y = np.array([1, 1, 1, 1, 1, 0, 2])
        pred = np.array([1, 1, 0, 3, 0, 1, 1])
        pending = np.array([0, 1, 0, 0, 1, 0, 0], bool)
        self.assertEqual(evaluate.blank_report(y, pred, pending, [2, 3, 4]), {
            "technical_label": "blank", "part_of_invalid_set": False, "n": 5, "n_pending": 2, "n_auto_blank": 1,
            "n_auto_valid": 1, "n_auto_other": 1, "rate_pending": 0.4, "rate_auto_blank": 0.2,
            "rate_auto_valid": 0.2, "rate_auto_other": 0.2})
        self.assertTrue(evaluate.blank_report(y, pred, pending, [1, 2])["part_of_invalid_set"])

    def test_no_blank_row_gives_null_rates(self):
        y = np.array([0, 2])
        report = evaluate.blank_report(y, y, np.zeros(2, bool), [2, 3, 4])
        self.assertEqual(report["n"], 0)
        self.assertEqual([v for k, v in report.items() if k.startswith("rate_")], [None] * 4)

    def test_mark_boxes(self):
        truth = np.array([[1, 1, 0, 0, 0], [1, 0, 0, 0, 0]])
        p = np.array([[0.9, 0.5, 0.6, 0.1, 0.1], [0.51, 0.0, 0.0, 0.0, 0.0]])      # 0.5 là "không có dấu"
        self.assertEqual(evaluate.mark_box_report(truth, p), {
            "level": "box", "threshold": 0.5, "n_boxes": 10, "accuracy": 0.8, "precision": 0.6667,
            "recall": 0.6667})
        empty = evaluate.mark_box_report(np.zeros((1, 5)), np.zeros((1, 5)))
        self.assertEqual((empty["precision"], empty["recall"]), (None, None))


class TestPipelineReports(NestedCase):
    def test_metrics_carry_the_d18_reports(self):
        calls = []
        self.data["M"] = np.tile([1, 2, 0, 0, 0], (len(self.data["y"]), 1))     # mạng giả đọc [1, 1, 0, 0, 0]
        with mock.patch.object(main, "blank_report", wraps=evaluate.blank_report) as blank, \
                mock.patch.object(main, "invalid_to_valid_report", wraps=evaluate.invalid_to_valid_report) as invalid, \
                mock.patch.object(main, "mark_box_report", wraps=evaluate.mark_box_report) as marks:
            self.run_main()
        calls = (blank, invalid, marks)
        (nested,) = self.nested
        metrics = self.read_json("metrics.json")
        y, M = self.data["y"], self.data["M"]
        for spy in calls[:2]:                        # fold ngoài, lượt chọn cuối, Observed Test: theo thứ tự đó
            self.assertEqual(spy.call_count, 3)
            outer, final, test = spy.call_args_list
            np.testing.assert_array_equal(outer.args[0], y[self.tr])
            self.assertIs(outer.args[1], nested["pred"])          # cây giả cho giá trị trùng: phải đúng đối tượng
            self.assertIs(outer.args[2], nested["pending"])
            np.testing.assert_array_equal(final.args[0], y[self.tr])
            np.testing.assert_array_equal(test.args[0], y[self.te])
        self.assertEqual(metrics["blank_outer_oof"]["n"], int((y[self.tr] == 1).sum()))
        self.assertEqual(metrics["blank_final_selection_oof"]["use"], decision.SELECTION_ONLY)
        self.assertEqual(metrics["blank_observed_test"]["n"], int((y[self.te] == 1).sum()))
        self.assertIs(blank.call_args_list[2].args[2], invalid.call_args_list[2].args[2])     # đúng cờ chờ của Test
        with open(os.path.join(self.run_dir, "predictions.csv"), encoding="utf-8", newline="") as f:
            waiting = sum(r["true"] == "blank" and r["status"] == "PENDING_REVIEW" for r in csv.DictReader(f))
        self.assertEqual(metrics["blank_observed_test"]["n_pending"], waiting)
        self.assertIn("independent rows", metrics["invalid_to_valid_outer_oof"]["note"])
        self.assertIn("N_invalid", metrics["invalid_to_valid_outer_oof"])
        for call, rows in zip(marks.call_args_list, (self.tr, self.te)):
            np.testing.assert_array_equal(call.args[0], M[rows] > 0)
            np.testing.assert_allclose(call.args[1], np.tile([0.9, 0.9, 0, 0, 0], (len(rows), 1)))
        self.assertEqual(metrics["mark_cnn_box_train_oof"]["n_boxes"], 5 * len(self.tr))
        self.assertEqual(metrics["mark_cnn_box_observed_test"]["n_boxes"], 5 * len(self.te))
        self.assertEqual(metrics["mark_cnn_box_accuracy_observed_test"], 1.0)    # có dấu hay không
        self.assertEqual(metrics["mark_cnn_box_type_accuracy_train_oof"], 0.8)   # đúng cả loại dấu
        self.assertEqual(metrics["mark_cnn_box_type_accuracy_observed_test"], 0.8)


class TestLimitsInThePipeline(NestedCase):
    def test_three_places_in_metrics_and_console_but_not_observed_test(self):
        def tagged(report):          # run giả cho hai dòng cùng chữ: đánh dấu báo cáo gộp để biết dòng in lấy từ đâu
            found = decision.limits_status(report)
            tag = " [gộp]" if "selective_risk_cp_upper_note" in report else ""
            return dict(found, text=found["text"] + tag)

        with mock.patch.object(main, "limits_status", tagged):
            self.run_main()
        (nested,) = self.nested
        metrics = self.read_json("metrics.json")
        with mock.patch.dict(decision.CFG["decision"], self.cfg["decision"]):
            final = metrics["final_selection_used_for_selection_not_an_estimate"]
            folds = metrics["nested_outer_folds"]
            outer = metrics["nested_outer_estimate"]
            self.assertEqual(final["limits"], decision.limits_status(final["report"]))
            self.assertEqual([f["limits"] for f in folds],
                             [decision.limits_status(f["inner_oof"]) for f in nested["folds"]])
            self.assertEqual(outer["limits"], tagged(outer["report"]))
        for fold in folds:
            self.assertEqual(fold["limits"]["met"], fold["target_met_oof"])
        text = json.dumps(metrics, ensure_ascii=False)
        self.assertEqual(text.count('"limits"'), 2 + len(folds))              # không có ở Observed Test
        missing = sum(not f["limits"]["met"] for f in folds)
        self.assertIn(f"[D-18] lựa chọn cuối ({decision.SELECTION_ONLY}): {final['limits']['text']}\n", self.printed)
        self.assertIn(f"[D-18] ước lượng gộp fold ngoài: {outer['limits']['text']}\n", self.printed)
        self.assertNotIn("[gộp]", final["limits"]["text"])
        self.assertIn(f"[D-18] số fold ngoài chọn cấu hình trượt giới hạn: {missing}/{len(folds)}", self.printed)
        self.assertEqual(self.printed.count("[D-18]"), 3)
        self.assertTrue(os.path.exists(os.path.join(self.run_dir, "thresholds.json")))


class TestEstimandDefaults(unittest.TestCase):
    """D-18 (5A): lệnh mặc định của ablation.py trên file fold ngoài cho đúng estimand đã chốt."""

    def test_default_call_on_the_outer_file(self):
        y = np.arange(30) % 5
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ablation_outer_oof.npz")
            main._write_label_arrays(path, "TRAIN_NESTED_OUTER_OOF", y, np.arange(30) // 2,
                                     {"hybrid": y, "c45_manual": (y + (np.arange(30) % 7 == 0)) % 5},
                                     {"hybrid": np.zeros(30, bool)})
            with mock.patch.object(ablation, "write") as write, mock.patch("sys.stdout", io.StringIO()):
                ablation.main([path, os.path.join(tmp, "out")])
        report = write.call_args.args[0]
        self.assertEqual(report["bootstrap"],
                         {"unit": "group", "method": "percentile", "seed": 42, "draws": 2000, "level": 0.95})
        self.assertEqual(report["reference"], "c45_manual")
        self.assertEqual(list(report["differences"]), ["hybrid"])
        diff = report["differences"]["hybrid"]["macro_f1"]
        self.assertAlmostEqual(diff["value"], report["models"]["hybrid"]["macro_f1"]["value"]
                               - report["models"]["c45_manual"]["macro_f1"]["value"], places=3)
        self.assertGreater(diff["value"], 0)
        for model in report["models"].values():
            self.assertNotIn("upper_one_sided", str(model["clopper_pearson"]))


if __name__ == "__main__":
    unittest.main()
