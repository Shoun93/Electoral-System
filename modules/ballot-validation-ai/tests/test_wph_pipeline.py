"""WP-H: main.py chọn cấu hình bằng nested group-aware OOF. Không huấn luyện, không OOF thật: C4.5 và mọi hàm
huấn luyện là hàm giả ghi lại đầu vào, dữ liệu giả; khóa phê duyệt chỉ mở trong bộ nhớ của test."""
import csv
import io
import json
import os
import sys
import unittest
from unittest import mock

import numpy as np

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src"), os.path.dirname(os.path.abspath(__file__))]

import ablation                                                              # noqa: E402
import decision                                                              # noqa: E402
import main                                                                  # noqa: E402
import predict                                                               # noqa: E402
import privacy                                                               # noqa: E402
import train_cnn                                                             # noqa: E402
from decision import PolicyNotApprovedError                                  # noqa: E402
from preprocess import split_train_val                                       # noqa: E402
from test_training_gates import FLAGS, closed, forbidden, opened                     # noqa: E402
from test_wiring import ANY_QUALITY, PipelineCase, three                     # noqa: E402
from train_cnn import MarkCNN                                                # noqa: E402

USE = "used for selection, not an estimate"
TINY = {"cv_folds": 3, "tau_step": 0.5, "grid_min_leaf": [3, 5], "grid_cf": [0.25], "grid_leaf_min_n": [0]}
N_TRAIN, N_TEST = 80, 20


class FakeC45:
    """Dự đoán chỉ từ cột 0 của đặc trưng (không học gì), đủ để các dòng có kết quả khác nhau."""

    def __init__(self, max_depth, min_leaf, cf):
        self.min_leaf = min_leaf

    def fit(self, H, y, class_names=None):
        pass

    def predict_proba(self, H):
        proba = np.full((len(H), 5), 0.1)
        proba[np.arange(len(H)), (H[:, 0] * 5).astype(int) % 5] = 0.6
        return proba

    def leaf_size(self, H):
        return np.full(len(H), self.min_leaf)


class NestedCase(PipelineCase):
    def setUp(self):
        super().setUp()
        n = N_TRAIN + N_TEST
        self.files = np.array([f"PHIEU_RIENG_{i:03d}.png" for i in range(n)])
        for name in self.files:
            with open(os.path.join(self.raw, name), "wb") as f:
                f.write(name.encode())
        self.has_stray = np.arange(n) % 3 == 0
        with open(self.cfg["data"]["labels_csv"], "w", encoding="utf-8") as f:
            f.write("file,n_strays\n" + "".join(f"{name},{int(s)}\n" for name, s in zip(self.files, self.has_stray)))
        with open(self.cfg["data"]["boxes_json"], "w", encoding="utf-8") as f:
            json.dump({name: {"boxes": [[10, 10, 40, 40]] * 5} for name in self.files.tolist()}, f)
        self.flagged = np.arange(n) % 4 == 0                      # what the rule says, not the label
        self.spilled = np.arange(n) % 7 == 0
        self.poor, self.quality_seen = np.zeros((n, 2), bool), []
        rows = np.arange(n)
        # nhóm có tên người và nhãn, để chứng minh không giá trị gốc nào còn lại trong file mảng nhãn
        self.data = {
            "X": np.zeros((n, 2, 2), np.float32),
            "F": np.column_stack([np.random.default_rng(0).random(n), rows, np.zeros((n, 6))]),
            "C": np.broadcast_to(rows[:, None, None, None], (n, 5, 1, 1)).astype(np.float32),
            "M": np.repeat(rows[:, None], 5, axis=1), "y": rows % 5, "files": self.files,
            "groups": np.array([f"NHOM_wrong_mark_Nguyen_{i // 5}" for i in rows]),
            "split": np.where(rows < N_TRAIN, "train", "test")}
        self.load_dataset.return_value = self.data
        self.cfg["decision"].update(TINY)
        self.cfg["mark_cnn"] = dict(main.CFG["mark_cnn"], folds=2)
        self.cfg["hashchain"] = {"difficulty": 1}
        idx = split_train_val(self.data, seed=42)
        self.tr, self.va, self.te = idx["train"], idx["val"], idx["test"]
        for name in ("nested_group_oof", "select_final", "oof_c45", "grid_search"):
            self.stubs.pop(name, None)
        self.trained, self.predicted, self.events, self.nested = [], [], [], []
        self.stubs.update(
            stray_flags=self.fake_flags, quality_flags=self.fake_quality, oof_mark_probs=self.fake_marks,
            predict_marks_ensemble=self.fake_predict_marks,
            train_cnn=self.fake_train_cnn, nested_group_oof=self.watch_nested)

    def rows_of(self, names):
        return [int(os.path.splitext(str(name))[0].rsplit("_", 1)[1]) for name in names]

    def fake_flags(self, files, raw_dir, layouts, tpl, rows=None):
        seen = self.rows_of(files)
        assert seen == np.asarray(rows).tolist() and set(layouts) == set(self.files.tolist())
        self.events.append(("flags", seen))
        return np.stack([self.flagged[seen], self.spilled[seen]], axis=1)

    def fake_quality(self, files, raw_dir, limits, rows=None):
        seen = self.rows_of(files)
        assert seen == np.asarray(rows).tolist()
        self.quality_seen.append(limits)
        return self.poor[seen]

    def fake_marks(self, C, M, groups=None, strat=None, **kwargs):
        rows = C[:, 0, 0, 0].astype(int)
        self.trained.append(("mark", rows, M[:, 0], np.asarray(strat), np.asarray(groups)))
        model = MarkCNN()
        model.rows = set(rows.tolist())
        return three(np.full(M.shape, 0.9) * [1, 1, 0, 0, 0]), [model]

    def fake_predict_marks(self, models, C):
        rows = C[:, 0, 0, 0].astype(int) if len(C) else np.array([], int)
        self.predicted.append(("mark", set().union(*(m.rows for m in models)), rows))
        return three(np.full((len(C), 5), 0.9) * [1, 1, 0, 0, 0])

    def fake_train_cnn(self, X_tr, y_tr, X_va, y_va, cfg=None, **kwargs):
        with open(cfg["history_path"], "w", encoding="utf-8") as f:
            f.write("{}")

    def watch_nested(self, *args, **kwargs):
        out = decision.nested_group_oof(*args, **kwargs)
        self.nested.append(out)
        return out

    def run_main(self):
        out = io.StringIO()
        with self.pipeline(), mock.patch.object(decision, "C45Classifier", FakeC45), \
                mock.patch("sys.stdout", out):
            main.main()
            self.run_dir = predict.mf.latest_run_dir(self.results)
        self.printed = out.getvalue()
        return self.run_dir

    def read_json(self, name):
        with open(os.path.join(self.run_dir, name), encoding="utf-8") as f:
            return json.load(f)


class TestIsolationInThePipeline(NestedCase):
    def test_no_held_validation_or_test_row_reaches_a_training_function(self):
        self.run_main()
        (nested,) = self.nested
        folds = [(set(self.tr[a].tolist()), set(self.tr[b].tolist())) for a, b in nested["splits"]]
        self.assertEqual(len(folds), 3)
        y, groups = self.data["y"], self.data["groups"]
        stage1_calls = {"mark": []}
        for kind, rows, marks, labels, seen_groups in self.trained:
            self.assertLessEqual(set(rows.tolist()), set(self.tr.tolist()), kind)
            np.testing.assert_array_equal(seen_groups, groups[rows])
            np.testing.assert_array_equal(labels, y[rows])
            np.testing.assert_array_equal(marks, rows)
            if len(rows) < len(self.tr):
                stage1_calls[kind].append(set(rows.tolist()))
        for kind, calls in stage1_calls.items():
            self.assertEqual(calls, [train for train, _ in folds], kind)
        for kind in ("mark",):
            held = [(seen, set(rows.tolist())) for k, seen, rows in self.predicted
                    if k == kind and len(seen) < len(self.tr)]
            self.assertEqual(held, folds, kind)

    def test_the_rule_reads_test_rows_only_after_the_selection(self):
        def final(*args, **kwargs):
            np.testing.assert_array_equal(args[4], np.stack([self.flagged, self.spilled], axis=1)[self.tr])
            out = decision.select_final(*args, **kwargs)
            self.events.append(("selected", None))
            return out

        with mock.patch.object(main, "select_final", final):
            self.run_main()
        self.assertEqual(self.events, [("flags", self.tr.tolist()), ("selected", None), ("flags", self.te.tolist())])
        metrics = self.read_json("metrics.json")
        for name, part in (("stray_rule_train", self.tr), ("stray_rule_observed_test", self.te)):
            truth, flag = self.has_stray[part], self.flagged[part]
            self.assertEqual(metrics[name], {
                "n_with_stray": int(truth.sum()), "n_flagged_with_stray": int((truth & flag).sum()),
                "recall": round(float(flag[truth].mean()), 4), "n_without_stray": int((~truth).sum()),
                "n_flagged_without_stray": int((~truth & flag).sum()),
                "false_alarm": round(float(flag[~truth].mean()), 4)}, name)
        self.assertIn(f"recall={metrics['stray_rule_train']['recall']}", self.printed)

    def test_a_flagged_test_row_goes_to_review(self):
        self.flagged[:] = False
        self.run_main()
        control = self.read_json("metrics.json")["hybrid_selective_observed_test"]
        self.assertLess(control["n_pending"], len(self.te))          # đối chứng: không cờ thì có phiếu tự động
        self.flagged[self.te] = True
        self.run_main()
        report = self.read_json("metrics.json")["hybrid_selective_observed_test"]
        self.assertEqual((report["n_pending"], report["n_auto"]), (len(self.te), 0))
        with open(os.path.join(self.run_dir, "predictions.csv"), encoding="utf-8") as f:
            self.assertEqual({r["status"] for r in csv.DictReader(f)}, {"PENDING_REVIEW"})

    def test_the_train_figures_of_the_rule_are_printed_before_any_training(self):
        self.run_main()
        self.assertEqual(self.printed.count("[dấu ngoài ô] Train:"), 1)
        line = self.printed.index("[dấu ngoài ô] Train:")
        self.assertLess(self.printed.index("[bước] luật dấu ngoài ô: xong"), line)
        self.assertLess(line, self.printed.index("[bước] baseline và C4.5 đối chứng: bắt đầu"))

    def test_the_labels_of_stray_marks_enter_no_decision(self):
        def decisions():
            self.run_main()
            (nested,) = self.nested[-1:]
            return nested["pending"].tolist(), self.read_json("thresholds.json")

        first = decisions()
        with open(self.cfg["data"]["labels_csv"], "w", encoding="utf-8") as f:
            f.write("file,n_strays\n" + "".join(f"{name},0\n" for name in self.files))
        self.assertEqual(decisions(), first)
        empty = self.read_json("metrics.json")["stray_rule_train"]
        self.assertEqual((empty["n_with_stray"], empty["recall"]), (0, None))

    def test_metrics_thresholds_and_the_deployed_configuration(self):
        with mock.patch.object(main, "select_final", wraps=decision.select_final) as final:
            self.run_main()
        (nested,) = self.nested
        metrics = self.read_json("metrics.json")
        outer = metrics["nested_outer_estimate"]
        self.assertIn("estimate of the selection procedure", outer["description"])
        self.assertEqual(outer["report"], nested["report"])
        self.assertEqual([f["fold"] for f in metrics["nested_outer_folds"]], [0, 1, 2])
        for fold in metrics["nested_outer_folds"]:
            self.assertNotIn("inner_oof", fold)
            self.assertIn("min_leaf", fold)
        chosen = metrics["final_selection_used_for_selection_not_an_estimate"]
        self.assertEqual(chosen["use"], USE)
        self.assertIn("report", chosen)
        self.assertEqual(metrics["invalid_to_valid_oof"]["use"], USE)
        final.assert_called_once()
        self.assertEqual(set(self.read_json("thresholds.json")),
                         {"tau_cnn", "tau_c45", "leaf_min_n", "stray_rule_version", *ANY_QUALITY,
                          "threshold_source", "limits"})
        self.assertEqual(self.read_json("thresholds.json")["limits"], chosen["limits"])
        self.assertIn(f"hybrid_acc_oof: {USE}", self.printed)
        with open(os.path.join(self.results, "metrics_log.json"), encoding="utf-8") as f:
            self.assertIn(USE, f.read())


    def test_a_selection_report_that_the_recomputation_does_not_give_stops_the_run(self):
        def other(*args, **kwargs):
            out = decision.select_final(*args, **kwargs)
            return dict(out, oof=dict(out["oof"], coverage=-1))
        with mock.patch.object(main, "select_final", other), self.assertRaisesRegex(RuntimeError, "không khớp"):
            self.run_main()


class TestLabelArrays(NestedCase):
    FILES = ("ablation_outer_oof.npz", "ablation_observed_test.npz")

    def arrays(self, name):
        with np.load(os.path.join(self.run_dir, name), allow_pickle=False) as data:
            return {key: data[key] for key in data.files}

    def test_ablation_reads_both_files_and_the_manual_tree_uses_the_outer_folds(self):
        with mock.patch.object(main, "oof_c45", wraps=decision.oof_c45) as oof:
            self.run_main()
        (nested,) = self.nested
        manual = [c for c in oof.call_args_list if c.kwargs.get("splits") is not None]
        self.assertEqual(len(manual), 1)
        self.assertIs(manual[0].kwargs["splits"], nested["splits"])
        np.testing.assert_array_equal(manual[0].args[0], self.data["F"][self.tr])
        self.assertEqual(manual[0].args[3], {"min_leaf": main.CFG["c45"]["min_leaf"], "cf": main.CFG["c45"]["cf"]})
        roles = ("TRAIN_NESTED_OUTER_OOF", "OBSERVED_TEST_DESCRIPTIVE_ONLY")
        for name, role, n in zip(self.FILES, roles, (len(self.tr), len(self.te))):
            data = self.arrays(name)
            self.assertEqual((str(data["partition_role"]), str(data["reference"]), len(data["y_true"])),
                             (role, "c45_manual", n))
            self.assertNotIn("pred_mark_cnn", data)
            out = os.path.join(self.dir, f"out-{n}")
            ablation.main([os.path.join(self.run_dir, name), out, "--n-boot", "20"])
            self.assertTrue(os.path.exists(os.path.join(out, "report.json")))
        self.assertEqual({k for k in self.arrays(self.FILES[0]) if k.startswith(("pred_", "pending_"))},
                         {"pred_hybrid", "pred_c45_manual", "pending_hybrid"})
        self.assertEqual({k for k in self.arrays(self.FILES[1]) if k.startswith("pred_")},
                         {"pred_hybrid", "pred_c45_manual", "pred_ballot_cnn"})     # baseline giả: không có

    def test_rows_and_groups_carry_nothing_of_the_input(self):
        self.run_main()
        (nested,) = self.nested
        manifest = self.read_json("manifest.json")
        codes = []
        for name in self.FILES:
            path = os.path.join(self.run_dir, name)
            self.assertIn(name, manifest["artifacts"])
            self.assertEqual(privacy.classify("run", name), privacy.LOCAL_SECRET)
            if os.name == "posix":
                self.assertEqual(os.stat(path).st_mode & 0o777, 0o400)
            with open(path, "rb") as f:
                raw = f.read()
            data = self.arrays(name)
            for value in ("NHOM_", "Nguyen", "PHIEU_RIENG"):
                for blob in (raw, *(a.tobytes() for a in data.values())):
                    self.assertNotIn(value.encode(), blob)
                    self.assertNotIn(value.encode("utf-32-le"), blob)
            codes.append(set(data["groups"].tolist()))
        self.assertFalse(codes[0] & codes[1])
        data = self.arrays(self.FILES[0])
        y, groups = self.data["y"][self.tr], self.data["groups"][self.tr]

        def by_group(labels, *columns):
            return sorted(sorted(zip(*(c[labels == g].tolist() for c in columns))) for g in set(labels.tolist()))

        # các dòng của một nhóm đi cùng nhau, cột nào cũng theo cùng một hoán vị
        self.assertEqual(by_group(data["groups"], data["y_true"], data["pred_hybrid"], data["pending_hybrid"]),
                         by_group(groups, y, nested["pred"], nested["pending"]))
        self.assertNotEqual(data["y_true"].tolist(), y.tolist())

    def test_the_same_groups_get_other_codes_in_another_file(self):
        y, groups = np.arange(6) % 2, np.array(["a", "a", "b", "b", "c", "c"])
        codes = []
        for name in ("one.npz", "two.npz"):
            path = os.path.join(self.dir, name)
            main._write_label_arrays(path, "ROLE", y, groups, {"c45_manual": y}, {})
            with np.load(path) as data:
                codes.append(set(data["groups"].tolist()))
        self.assertEqual((len(codes[0]), len(codes[1]), codes[0] & codes[1]), (3, 3, set()))

    def test_each_run_has_its_own_order(self):
        orders = []
        for _ in range(2):
            self.run_main()
            orders.append(self.arrays(self.FILES[0])["y_true"].tolist())
        self.assertNotEqual(*orders)


class TestSelectFinal(unittest.TestCase):
    N = 60

    def setUp(self):
        rng = np.random.default_rng(3)
        self.y = np.arange(self.N) % 5
        self.args = (np.column_stack([rng.random(self.N)] * 2), self.y, np.arange(self.N) // 2,
                     three(rng.random((self.N, 5))), rng.random((self.N, 2)) < 0.1)

    def test_each_closed_flag_refuses_before_any_work(self):
        for flag in FLAGS:
            with self.subTest(flag), opened(**{flag: False}), \
                    forbidden((decision, "_search_grid"), (decision, "_as_1d")), \
                    self.assertRaises(PolicyNotApprovedError):
                decision.select_final(*self.args, seed=1)
        with closed(), forbidden((decision, "_search_grid")), self.assertRaises(PolicyNotApprovedError):
            decision.select_final(*self.args, seed=1)

    def test_it_is_one_search_over_all_rows_with_the_flags(self):
        H, y, groups, p, flag = self.args
        with opened(**TINY), mock.patch.object(decision, "C45Classifier", FakeC45), \
                mock.patch.object(decision, "_search_grid", wraps=decision._search_grid) as search:
            out = decision.select_final(H, y, groups, p, flag.astype(int), seed=1)
            (call,) = search.call_args_list
            expected = decision._search_grid(H, y, groups, p, decision.CFG["decision"], flag, 1)
        np.testing.assert_array_equal(call.args[5], flag)
        self.assertEqual(out, dict(expected, use=USE))

    def test_a_bad_flag_array_is_refused(self):
        H, y, groups, p, flag = self.args
        for name, bad in (("short", flag[:-1]), ("1-D", flag[:, 0]), ("3 columns", flag[:, [0, 1, 1]]),
                          ("score", flag * 0.5)):
            with self.subTest(name), opened(**TINY), forbidden((decision, "_search_grid")), \
                    self.assertRaisesRegex(ValueError, "stray_flag"):
                decision.select_final(H, y, groups, p, bad, seed=1)


class TestDeadUnits(unittest.TestCase):
    """Không huấn luyện: mô hình, optimizer và loss đều là giả."""

    class Fake(train_cnn.nn.Module):
        """Đầu ra khác nhau theo lớp, theo ảnh và theo chế độ. Chỉ 64 đơn vị cuối là chết."""
        fail_in_eval = False
        made = []

        def __init__(self, num_classes=5, size=2):
            super().__init__()
            nn, outer = train_cnn.nn, type(self)

            class Linear(nn.Module):                 # mọi đơn vị dương: hook ở đây thì không thấy đơn vị chết
                def forward(self, x):
                    return x.new_ones(len(x), 128)

            class Norm(nn.Module):
                def forward(self, x):
                    if outer.fail_in_eval and not self.training:
                        raise RuntimeError("fake forward failed")
                    out = -x.new_ones(x.shape)
                    out[:, :32] = 1                  # dương với mọi ảnh
                    out[0, 32:64] = 1                # chỉ dương với một ảnh: chưa chết
                    if self.training:
                        out[:, 64:96] = 1            # chỉ dương ở chế độ train
                    return out

            self.classifier = nn.Sequential(nn.Identity(), Linear(), Norm(), nn.ReLU())
            outer.made.append(self)

        def forward(self, x):
            return self.classifier(x)

        def parameters(self, recurse=True):
            return iter([])

    def train(self, tmp):
        torch = train_cnn.torch
        self.Fake.made.clear()
        loss = mock.Mock(item=mock.Mock(return_value=2.5))
        x, y = np.zeros((4, 2, 2), np.float32), np.arange(4)
        with opened(), mock.patch.object(train_cnn, "BallotCNN", self.Fake), mock.patch.object(torch.optim, "Adam"), \
                mock.patch.object(train_cnn.nn, "CrossEntropyLoss", return_value=lambda *a: loss), \
                mock.patch.object(torch, "save"), mock.patch.object(torch, "load", return_value={}), \
                mock.patch("sys.stdout", io.StringIO()) as out:
            train_cnn.train_cnn(x, y, x, y, cfg={"epochs": 2, "batch_size": 4, "augment": False,
                                                 "save_path": os.path.join(tmp, "m.pt"),
                                                 "history_path": os.path.join(tmp, "cnn_history.json")}, seed=5)
        return out.getvalue()

    def hooks(self):
        self.assertEqual(len(self.Fake.made), 1)
        return [len(layer._forward_hooks) for layer in self.Fake.made[0].classifier]

    def test_history_is_recorded_without_touching_the_random_state(self):
        import tempfile
        torch = train_cnn.torch
        with tempfile.TemporaryDirectory() as tmp:
            printed = self.train(tmp)
            state = torch.get_rng_state()
            torch.manual_seed(5)
            for _ in range(2):
                torch.randperm(4)                    # chỉ có hai lần xáo, như trước WP-H
            self.assertTrue(torch.equal(state, torch.get_rng_state()))
            with open(os.path.join(tmp, "cnn_history.json"), encoding="utf-8") as f:
                history = json.load(f)
        self.assertEqual(history["evaluation_label"], privacy.EVALUATION_LABEL)
        self.assertEqual((history["partition_role"], history["units"]), ("VALIDATION", 128))
        self.assertEqual(history["epochs"], [{"epoch": e, "train_loss": 2.5, "val_accuracy": 0.25,
                                              "dead_unit_share": 0.5} for e in (1, 2)])
        self.assertEqual(printed.count("dead=0.5000"), 2)
        self.assertEqual(self.hooks(), [0, 0, 0, 0])

    def test_hook_is_removed_when_the_validation_forward_fails(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(self.Fake, "fail_in_eval", True):
            with self.assertRaisesRegex(RuntimeError, "fake forward failed"):
                self.train(tmp)
        self.assertEqual(self.hooks(), [0, 0, 0, 0])


class TestLabelArraysFile(unittest.TestCase):
    def test_an_existing_file_is_not_overwritten(self):
        import tempfile
        y = np.arange(4) % 2
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "one.npz")
            with open(path, "wb") as f:
                f.write(b"kept")
            with self.assertRaises(FileExistsError):
                main._write_label_arrays(path, "ROLE", y, y, {"c45_manual": y}, {})
            with open(path, "rb") as f:
                self.assertEqual(f.read(), b"kept")


if __name__ == "__main__":
    unittest.main()
