"""WP-D2: the comparison report. Pure functions on small synthetic arrays; no model, no training."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, recall_score

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src")]

import ablation                                                              # noqa: E402
from evaluate import clopper_pearson_upper                                   # noqa: E402

RNG = np.random.default_rng(1)
Y = np.arange(60) % 5
GROUPS = np.array([f"g{i // 3}" for i in range(60)])
A = np.where(RNG.random(60) < 0.2, (Y + 1) % 5, Y)
B = np.where(RNG.random(60) < 0.4, (Y + 2) % 5, Y)
PEND = RNG.random(60) < 0.3


def make(**kwargs):
    args = dict(y_true=Y, groups=GROUPS, predictions={"hybrid": A, "c45_manual": B}, role="VALIDATION",
                pending={"hybrid": PEND}, reference="c45_manual", n_boot=200, seed=3)
    args.update(kwargs)
    return ablation.compare(**args)


class TestNumbers(unittest.TestCase):
    def test_points_and_intervals_equal_a_direct_calculation(self):
        out = make(level=0.9)
        ids = np.unique(GROUPS)
        draws = np.random.default_rng(3).integers(len(ids), size=(200, len(ids)))
        direct = {"accuracy": [], "macro_f1": [], "diff": [], "blank": [], "coverage": [], "risk": []}
        for draw in draws:
            rows = np.concatenate([np.flatnonzero(GROUPS == ids[i]) for i in draw])
            direct["accuracy"].append(accuracy_score(Y[rows], A[rows]))
            direct["macro_f1"].append(f1_score(Y[rows], A[rows], average="macro", zero_division=0))
            direct["diff"].append(accuracy_score(Y[rows], A[rows]) - accuracy_score(Y[rows], B[rows]))
            direct["blank"].append(recall_score(Y[rows], A[rows], labels=[1], average=None, zero_division=np.nan)[0])
            auto = rows[~PEND[rows]]
            direct["coverage"].append(len(auto) / len(rows))
            direct["risk"].append((Y[auto] != A[auto]).mean())
        model, diff = out["models"]["hybrid"], out["differences"]["hybrid"]
        got = {"accuracy": model["accuracy"], "macro_f1": model["macro_f1"], "diff": diff["accuracy"],
               "blank": model["recall"]["blank"], "coverage": model["selective"]["coverage"],
               "risk": model["selective"]["selective_risk"]}
        for name, metric in got.items():
            with self.subTest(name):
                np.testing.assert_allclose(metric["interval"], np.nanpercentile(direct[name], [5, 95]))
        self.assertAlmostEqual(model["accuracy"]["value"], accuracy_score(Y, A))
        self.assertAlmostEqual(diff["accuracy"]["value"], accuracy_score(Y, A) - accuracy_score(Y, B))
        self.assertEqual(model["confusion_matrix"], confusion_matrix(Y, A, labels=range(5)).tolist())
        self.assertEqual(list(out["differences"]), ["hybrid"])
        self.assertEqual((out["bootstrap"]["seed"], out["bootstrap"]["draws"], out["bootstrap"]["level"]), (3, 200, 0.9))
        self.assertEqual(out, make(level=0.9))

    def test_groups_with_several_rows_give_a_wider_interval_than_single_rows(self):
        y = np.zeros(200, int)
        pred = np.repeat(np.arange(20) % 2, 10)                  # whole groups right or wrong
        width = {}
        for name, groups in (("grouped", np.arange(200) // 10), ("single", np.arange(200))):
            low, high = make(y_true=y, groups=groups, predictions={"m": pred}, pending=None,
                             reference=None, n_boot=500)["models"]["m"]["accuracy"]["interval"]
            width[name] = high - low
        self.assertGreater(width["grouped"], 2 * width["single"])

    def test_macro_f1_leaves_out_absent_labels_as_summarize_does(self):
        y = np.arange(20) % 2
        out = make(y_true=y, groups=np.arange(20), predictions={"m": y}, pending=None, reference=None)
        self.assertEqual(out["models"]["m"]["macro_f1"]["value"], 1.0)
        self.assertIn("present in y_true or", out["macro_f1_rule"])
        self.assertIn(out["macro_f1_rule"], ablation.markdown(out))

    def test_draws_without_a_label_are_left_out_not_counted_as_zero(self):
        y = np.zeros(20, int)
        y[:2] = 4                                                # one group holds the whole label
        out = make(y_true=y, groups=np.arange(20) // 2, predictions={"m": y}, pending=None, reference=None)
        recall = out["models"]["m"]["recall"]["multi_mark"]
        self.assertGreater(recall["undefined_draws"], 0)
        self.assertEqual(recall["interval"], [1.0, 1.0])

    def test_clopper_pearson_only_with_a_complete_estimand(self):
        out = make()
        for model in out["models"].values():
            self.assertEqual(model["clopper_pearson"], "NOT_COMPUTED_NO_APPROVED_ESTIMAND")
        self.assertNotIn("cp_upper", json.dumps(out))
        error, denom = (A != Y) & ~PEND, ~PEND
        estimand = {"name": "test value only", "level": 0.9, "approval_source": "synthetic test",
                    "error_rows": {"hybrid": error}, "denominator_rows": {"hybrid": denom}}
        out = make(estimand=estimand)
        bound = out["models"]["hybrid"]["clopper_pearson"]
        self.assertEqual(bound["upper_one_sided"], clopper_pearson_upper(int(error.sum()), int(denom.sum()), 0.9))
        self.assertIn("independent", bound["assumption"])
        self.assertEqual(out["models"]["c45_manual"]["clopper_pearson"], "NOT_COMPUTED_NO_APPROVED_ESTIMAND")
        for key in estimand:
            with self.subTest(missing=key), self.assertRaises(ValueError):
                make(estimand={k: v for k, v in estimand.items() if k != key})
        with self.assertRaises(ValueError):                      # an error outside the denominator
            make(estimand=dict(estimand, denominator_rows={"hybrid": denom & ~error}))

    def test_bad_input_refused(self):
        for name, kwargs in (("float labels", {"predictions": {"m": A.astype(float)}}),
                             ("out of range", {"predictions": {"m": A + 1}}),
                             ("rows", {"predictions": {"m": A[:-1]}}), ("no model", {"predictions": {}}),
                             ("one group", {"groups": np.zeros(60)}), ("no role", {"role": " "}),
                             ("reference", {"reference": "absent"}), ("pending name", {"pending": {"x": PEND}}),
                             ("pending type", {"pending": {"hybrid": A}}), ("level", {"level": 1.0}),
                             ("draws", {"n_boot": 0})):
            with self.subTest(name), self.assertRaises(ValueError):
                make(**kwargs)


class TestOutput(unittest.TestCase):
    def test_markdown_labels_every_table_and_marks_a_test_partition(self):
        for role in ("VALIDATION", "OBSERVED_TEST"):
            text = ablation.markdown(make(role=role))
            tables = sum(line.startswith("|---") for line in text.splitlines())
            self.assertGreater(tables, 3)
            self.assertEqual(text.count(f"*đánh giá kỹ thuật trên dữ liệu giả lập — partition: {role}*"), tables)
            self.assertEqual("descriptive only, not for selection" in text, "TEST" in role)

    def test_names_and_role_cannot_add_lines_or_columns(self):
        out = make(predictions={"a|b\n# x": A, "base": B}, pending=None, reference="base", role="VAL\r\n# y")
        text = ablation.markdown(out)
        self.assertIn("| a\\|b # x |", text)
        self.assertFalse([line for line in text.splitlines() if line.startswith(("# x", "# y"))])

    def test_failed_second_write_leaves_nothing_that_blocks_a_rerun(self):
        real = ablation.sec._atomic_write_restricted
        for after_linking in (False, True):
            def failing(path, data):
                if path.endswith("report.md"):
                    if after_linking:
                        real(path, data)
                    raise OSError("disk full")
                real(path, data)
            with self.subTest(after_linking=after_linking), tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "out")
                with mock.patch.object(ablation.sec, "_atomic_write_restricted", failing), \
                        self.assertRaisesRegex(OSError, "disk full"):
                    ablation.write(make(), out)
                self.assertEqual(os.listdir(out), [])
                ablation.write(make(), out)

    def test_cleanup_keeps_the_file_of_another_writer(self):
        real = ablation.sec._atomic_write_restricted
        # another writer creates report.md after the exists-check; our write then fails
        for error, other in ((OSError, b"other"), (KeyboardInterrupt, b"other"), (FileExistsError, None)):
            def failing(path, data):
                if not path.endswith("report.md"):
                    return real(path, data)
                real(path, data if other is None else other)       # None: the other writer wrote the same bytes
                raise error
            with self.subTest(error.__name__), tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "out")
                with mock.patch.object(ablation.sec, "_atomic_write_restricted", failing), self.assertRaises(error):
                    ablation.write(make(), out)
                self.assertEqual(os.listdir(out), ["report.md"])

    def test_pickled_arrays_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "input.npz")
            np.savez(source, y_true=Y, groups=GROUPS.astype(object), pred_m=A, partition_role="VALIDATION")
            with self.assertRaisesRegex(ValueError, "allow_pickle"):
                ablation.main([source, os.path.join(tmp, "out")])

    def test_command_line_writes_private_files_once_and_outside_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, out = os.path.join(tmp, "input.npz"), os.path.join(tmp, "out")
            np.savez(source, y_true=Y, groups=GROUPS, pred_hybrid=A, pred_c45_manual=B, pending_hybrid=PEND,
                     partition_role="VALIDATION", reference="c45_manual")
            ablation.main([source, out, "--n-boot", "50"])
            with open(os.path.join(out, "report.json"), encoding="utf-8") as f:
                text = f.read()
            report = json.loads(text)
            self.assertEqual(text, json.dumps(report, sort_keys=True, ensure_ascii=False, indent=1))
            with open(source, "rb") as f:
                self.assertEqual(report["input_sha256"]["file"], hashlib.sha256(f.read()).hexdigest())
            self.assertIn("numpy", report["versions"])
            if os.name == "posix":
                self.assertEqual(os.stat(os.path.join(out, "report.md")).st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                ablation.main([source, out])
            os.unlink(os.path.join(out, "report.json"))          # one file left: still nothing is written
            with self.assertRaises(FileExistsError):
                ablation.main([source, out])
            self.assertFalse(os.path.exists(os.path.join(out, "report.json")))
            os.mkdir(os.path.join(tmp, ".git"))
            with self.assertRaises(Exception) as caught:
                ablation.main([source, os.path.join(tmp, "other")])
            self.assertEqual(type(caught.exception).__name__, "SecretPathError")
            self.assertFalse(os.path.exists(os.path.join(tmp, "other")))

    def test_unknown_array_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "input.npz")
            np.savez(source, y_true=Y, groups=GROUPS, pred_m=A, pendng_m=PEND, partition_role="VALIDATION")
            with self.assertRaisesRegex(ValueError, "pendng_m"):
                ablation.main([source, os.path.join(tmp, "out")])


if __name__ == "__main__":
    unittest.main()
