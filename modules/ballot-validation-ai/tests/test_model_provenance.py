"""A05-P: nạp mô hình an toàn, nguồn gốc, không khuyến nghị từ dữ liệu Test (A-009, A-017, A-019, L-006, A-030, D-007).

Mô hình giả, dữ liệu tổng hợp; không huấn luyện CNN, không OOF. Cờ phê duyệt chỉ mở trong bộ nhớ.
"""
import ast
import contextlib
import copy
import glob
import io
import json
import os
import pickle
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import torch

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src")]

from test_verdict_separation import MARKER, TH, Payload, TempDirCase        # noqa: E402
from test_wiring import PipelineCase, fake_template, fixed_tree, main, predict, tree  # noqa: E402

import feature_c45                                                           # noqa: E402
import manifest as mf                                                        # noqa: E402
import stray_rule                                                            # noqa: E402
import train_c45                                                             # noqa: E402
import train_cnn                                                             # noqa: E402
from c45 import C45Classifier                                                # noqa: E402
from monitor import check_drift, log_run                                     # noqa: E402

FILES = ("models/hybrid_c45.json", "models/mark_cnn.pt", "models/stray_template.npz", "thresholds.json")
THRESHOLDS = dict(TH, threshold_source="OOF_TRAIN_ONLY")


def small_tree():
    rng = np.random.default_rng(1)
    X = rng.random((200, 4))
    y = (X[:, 0] > 0.5).astype(int) + 2 * (X[:, 1] > 0.3).astype(int)
    y[::17] = 4
    clf = C45Classifier(max_depth=4, min_leaf=3).fit(X, y, feature_names=list("abcd"), class_names=main.CFG["labels"])
    return clf, rng.random((300, 4))


def read(path):
    with open(path, "rb") as f:
        return f.read()


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def read_json(*parts):
    return json.loads(read(os.path.join(*parts)))


class TestC45Json(unittest.TestCase):
    def test_ac1_round_trip_is_exact(self):
        clf, X = small_tree()
        self.assertFalse(clf.tree_["leaf"])
        back = C45Classifier.from_dict(json.loads(json.dumps(clf.to_dict())))
        np.testing.assert_array_equal(back.predict_proba(X), clf.predict_proba(X))
        np.testing.assert_array_equal(back.predict(X), clf.predict(X))
        np.testing.assert_array_equal(back.leaf_size(X), clf.leaf_size(X))
        self.assertEqual(back.to_dict(), clf.to_dict())
        self.assertEqual(back.export_text(), clf.export_text())

    def test_ac1_damaged_files_are_refused(self):
        good = small_tree()[0].to_dict()

        def deep(d):
            node = d["tree"]
            for _ in range(d["max_depth"] + 1):
                node["left"] = copy.deepcopy(dict(d["tree"], left=node["right"], right=node["right"]))
                node = node["left"]

        cases = {
            "not an object": lambda d: [d],
            "missing key": lambda d: d.pop("tree"),
            "unknown key": lambda d: d.update(extra=1),
            "tree of wrong type": lambda d: d.update(tree=[]),
            "max_depth text": lambda d: d.update(max_depth="4"),
            "max_depth huge": lambda d: d.update(max_depth=10 ** 9),
            "threshold NaN": lambda d: d["tree"].update(threshold=float("nan")),
            "threshold infinite": lambda d: d["tree"].update(threshold=float("inf")),
            "threshold text": lambda d: d["tree"].update(threshold="0.5"),
            "missing child": lambda d: d["tree"].pop("left"),
            "feature out of range": lambda d: d["tree"].update(feature=4),
            "feature negative": lambda d: d["tree"].update(feature=-1),
            "feature bool": lambda d: d["tree"].update(feature=True),
            "n not the sum": lambda d: d["tree"].update(n=d["tree"]["n"] + 1),
            "short counts": lambda d: d["tree"].update(counts=[d["tree"]["n"]]),
            "negative count": lambda d: d["tree"].update(counts=[-1, 1, 0, 0, 0], n=0),
            "float count": lambda d: d["tree"].update(counts=[float(c) for c in d["tree"]["counts"]]),
            "pred out of range": lambda d: d["tree"].update(pred=5),
            "too deep": deep,
            "extra class": lambda d: d["class_names"].append("x"),
        }
        for name, damage in cases.items():
            with self.subTest(name):
                d = copy.deepcopy(good)
                out = damage(d)
                d = out if isinstance(out, list) else d
                with self.assertRaises(ValueError):
                    C45Classifier.from_dict(d)


class TestC45Strict(unittest.TestCase):
    opened = dict(main.CFG["decision"], acceptance_policy_approved=True, oof_selection_authorized=True,
                  nested_oof_selection_implemented=True, invalid_labels=[1, 2, 3, 4], nfr10_target=0.9,
                  coverage_min=0.1)

    def test_r3_pred_must_be_the_first_largest_count(self):
        good = small_tree()[0].to_dict()
        d = copy.deepcopy(good)
        d["tree"]["pred"] = (d["tree"]["pred"] + 1) % 5
        with self.assertRaises(ValueError):
            C45Classifier.from_dict(d)
        leaf = {"counts": [0, 2, 2, 0, 0], "n": 4, "pred": 2}        # hòa: argmax lấy lớp đầu tiên
        with self.assertRaises(ValueError):
            C45Classifier.from_dict(dict(good, tree=leaf))
        C45Classifier.from_dict(dict(good, tree=dict(leaf, pred=1)))

    def test_r3_no_unreadable_model_is_written(self):
        x, y = np.random.default_rng(0).random((40, 8)), np.arange(40) % 5
        fake = mock.Mock(from_dict=C45Classifier.from_dict)         # fit giả, from_dict thật
        clf = fake.return_value
        clf.to_dict.return_value = dict(fixed_tree(feature_c45.FEATURE_NAMES), max_depth=65)
        clf.export_text.return_value = ""
        clf.predict.return_value = np.zeros(len(y), int)
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(main.CFG, {"decision": self.opened}), \
                mock.patch.object(train_c45, "C45Classifier", fake), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                train_c45.train_c45(x, y, x, y, tag="m", hp={"max_depth": 65}, model_dir=d)
            self.assertEqual(os.listdir(d), [])
        clf.fit.assert_called_once()
        self.assertEqual(fake.call_args.kwargs["max_depth"], 65)

    def test_readable_model_is_written(self):
        x, y, names = np.zeros((10, 8)), np.arange(10) % 5, list("abcdefgh")
        data = fixed_tree(names)
        fake = mock.Mock(from_dict=C45Classifier.from_dict)
        clf = fake.return_value
        clf.to_dict.return_value, clf.export_text.return_value = data, ""
        clf.predict.return_value = np.zeros(len(y), int)
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(main.CFG, {"decision": self.opened}), \
                mock.patch.object(train_c45, "C45Classifier", fake), contextlib.redirect_stdout(io.StringIO()):
            train_c45.train_c45(x, y, x, y, feature_names=names, tag="m", hp={"min_leaf": 3, "cf": 0.1}, model_dir=d)
            self.assertEqual(read_json(d, "m.json"), data)
        fake.assert_called_once_with(max_depth=main.CFG["c45"]["max_depth"], min_leaf=3, cf=0.1)
        self.assertEqual(clf.fit.call_args.kwargs, {"feature_names": names, "class_names": main.CFG["labels"]})


class RunCase(TempDirCase):
    def make_run(self, run_id="run-1"):
        """Run giả đã hoàn tất với bốn file mà predict.py nạp."""
        run = os.path.join(self.results, "runs", run_id)
        os.makedirs(os.path.join(run, "models"))
        write(os.path.join(run, FILES[0]), json.dumps(small_tree()[0].to_dict()).encode())
        torch.save([predict.MarkCNN().state_dict()], os.path.join(run, FILES[1]))
        write(os.path.join(run, FILES[2]), stray_rule.save_template(fake_template()))
        write(os.path.join(run, FILES[3]), json.dumps(THRESHOLDS).encode())
        self.write_manifest(run)
        write(os.path.join(self.results, "latest_run.txt"), run_id.encode())
        return run

    def write_manifest(self, run, drop=None):
        artifacts = {n: mf.file_sha256(os.path.join(run, n)) for n in FILES if n != drop}
        write(os.path.join(run, "manifest.json"), json.dumps({"artifacts": artifacts}).encode())

    def assert_refused_before_load(self, message="(?i)manifest"):
        with mock.patch.object(predict.C45Classifier, "from_dict") as c45, mock.patch.object(torch, "load") as tl, \
                mock.patch.object(predict, "load_thresholds") as th:
            with self.assertRaisesRegex(SystemExit, message):
                predict.load_models()
        for loader in (c45, tl, th):
            loader.assert_not_called()


class TestLoadModels(RunCase):
    def rewrite(self, run, name, content):
        write(os.path.join(run, name), content)
        self.write_manifest(run)

    def test_r3_deep_manifest_and_non_utf8_pointer_are_refused_normally(self):
        run = self.make_run()
        write(os.path.join(run, "manifest.json"), b"[" * 100000)
        self.assert_refused_before_load()
        write(os.path.join(self.results, "latest_run.txt"), b"\xff\xfe")
        self.assert_refused_before_load("latest_run.txt")

    def test_r3_run_id_must_be_a_plain_folder_name(self):
        run = self.make_run()
        os.makedirs(os.path.join(self.results, "runs", "a"))
        shutil.copytree(run, os.path.join(self.results, "runs", "a", "b"))
        shutil.copyfile(os.path.join(run, "manifest.json"), os.path.join(self.results, "manifest.json"))
        for run_id in ("a/b", "../runs/run-1", run, "..", "."):
            with self.subTest(run_id):
                write(os.path.join(self.results, "latest_run.txt"), run_id.encode())
                with self.assertRaises(FileNotFoundError):
                    mf.latest_run_dir(self.results)
        write(os.path.join(self.results, "latest_run.txt"), b"run-1\n")
        self.assertEqual(mf.latest_run_dir(self.results), run)

    def test_r3_threshold_ranges(self):
        run = self.make_run()
        for change in ({"tau_cnn": -0.01}, {"tau_cnn": 1.01}, {"tau_c45": -1}, {"tau_c45": 2}, {"leaf_min_n": -1}):
            with self.subTest(str(change)):
                self.rewrite(run, FILES[3], json.dumps(dict(THRESHOLDS, **change)).encode())
                with self.assertRaisesRegex(SystemExit, "thresholds.json"):
                    predict.load_models()
        edges = {"tau_cnn": 0, "tau_c45": 1, "stray_rule_version": stray_rule.RULE_VERSION, "leaf_min_n": 0}
        self.rewrite(run, FILES[3], json.dumps(dict(THRESHOLDS, **edges)).encode())
        self.assertEqual(predict.load_models()[2], edges)

    def test_an_old_run_is_refused_with_a_message(self):
        run = self.make_run()                                    # as main.py wrote it before the rule
        os.rename(os.path.join(run, FILES[2]), os.path.join(run, "models", "stray_cnn.pt"))
        self.assert_refused_before_load("stray_template.npz.*main.py")
        run = self.make_run("run-2")
        old = {"tau_cnn": 0.5, "tau_c45": 0.5, "leaf_min_n": 0, "tau_stray": 0.5, "threshold_source": "OOF_TRAIN_ONLY"}
        for content in (old, dict(THRESHOLDS, stray_rule_version=stray_rule.RULE_VERSION + 1)):
            with self.subTest(sorted(content)):
                self.rewrite(run, FILES[3], json.dumps(content).encode())
                with self.assertRaisesRegex(SystemExit, "thresholds.json.*main.py"):
                    predict.load_models()

    def test_a_malformed_template_is_refused(self):
        run = self.make_run()
        self.rewrite(run, FILES[2], b"not a template")
        with self.assertRaisesRegex(SystemExit, "stray_template.npz.*main.py"):
            predict.load_models()

    def test_r3_other_class_names_are_refused(self):
        run = self.make_run()
        tree_ = small_tree()[0].to_dict()
        tree_["class_names"] = tree_["class_names"][::-1]
        self.rewrite(run, FILES[0], json.dumps(tree_).encode())
        with self.assertRaisesRegex(SystemExit, "hybrid_c45.json"):
            predict.load_models()

    def test_ac2_one_changed_byte_or_missing_entry_or_swapped_file(self):
        for i, name in enumerate(FILES):
            with self.subTest("changed byte", file=name):
                run = self.make_run(f"run-b{i}")
                data = bytearray(read(os.path.join(run, name)))
                data[len(data) // 2] ^= 1
                write(os.path.join(run, name), bytes(data))
                self.assert_refused_before_load()
            with self.subTest("missing entry", file=name):
                self.write_manifest(self.make_run(f"run-m{i}"), drop=name)
                self.assert_refused_before_load()
            with self.subTest("swapped", file=name):
                run = self.make_run(f"run-s{i}")
                a, b = os.path.join(run, name), os.path.join(run, FILES[(i + 1) % 4])
                first, second = read(a), read(b)
                write(a, second)
                write(b, first)
                self.assert_refused_before_load()

    def test_ac2_pickle_under_the_c45_name_does_not_run(self):
        data = pickle.dumps(Payload())
        MARKER.clear()
        pickle.loads(data)                                           # đối chứng: payload có tác dụng thật
        self.assertEqual(MARKER, [1])
        MARKER.clear()
        run = self.make_run()
        write(os.path.join(run, FILES[0]), data)
        self.assert_refused_before_load()
        self.write_manifest(run)                                     # kể cả khi manifest bị sửa theo
        with self.assertRaises(SystemExit):
            predict.load_models()
        self.assertEqual(MARKER, [])

    def test_ac3_files_swapped_after_the_hash_check_have_no_effect(self):
        run = self.make_run()
        real = predict._read_verified

        def check_then_swap(*args):
            blobs = real(*args)
            for name in FILES:
                write(os.path.join(run, name), pickle.dumps(Payload()))
            return blobs

        MARKER.clear()
        with mock.patch.object(predict, "_read_verified", check_then_swap), \
                mock.patch.object(torch, "load", wraps=torch.load) as tl:
            c45, (marks, tpl), th = predict.load_models()
        self.assertEqual((c45.to_dict(), len(marks), tpl.boxes, th),
                         (small_tree()[0].to_dict(), 1, fake_template().boxes, TH))
        self.assertEqual(MARKER, [])
        self.assertEqual([call.kwargs["weights_only"] for call in tl.call_args_list], [True])

    def test_a_run_of_stray_rule_version_1_is_refused_before_any_network(self):
        run = self.make_run()
        self.rewrite(run, FILES[3], json.dumps(dict(THRESHOLDS, stray_rule_version=1)).encode())
        with mock.patch.object(predict, "_load_ensemble") as load, \
                self.assertRaisesRegex(SystemExit, "Không đọc được ngưỡng.*thresholds.json.*main.py"):
            predict.load_models()
        load.assert_not_called()

    def test_ac4_thresholds_incomplete_or_from_another_source(self):
        cases = {f"without {k}": {n: v for n, v in THRESHOLDS.items() if n != k} for k in THRESHOLDS}
        cases.update({"test source": dict(THRESHOLDS, threshold_source="OBSERVED_TEST"),
                      "null": dict(THRESHOLDS, tau_cnn=None), "text": dict(THRESHOLDS, tau_c45="0.5"),
                      "NaN": dict(THRESHOLDS, tau_c45=float("nan")), "not an object": [1]})
        for i, (label, content) in enumerate(cases.items()):
            with self.subTest(label):
                run = self.make_run(f"run-{i}")
                write(os.path.join(run, FILES[3]), json.dumps(content).encode())
                self.write_manifest(run)
                with self.assertRaisesRegex(SystemExit, "thresholds.json"):
                    predict.load_models()

    def test_ac4_metrics_json_is_never_read(self):
        run = self.make_run()
        write(os.path.join(run, "metrics.json"),
              json.dumps({"hybrid_selective_observed_test": dict(TH, tau_cnn=0.0)}).encode())
        opened = []
        real = open

        def spy(path, *args, **kwargs):
            opened.append(os.path.basename(str(path)))
            return real(path, *args, **kwargs)

        with mock.patch("builtins.open", spy):
            self.assertEqual(predict.load_models()[2], TH)
        self.assertNotIn("metrics.json", opened)


def snapshot(top):
    dirs, files = tree(top)
    return sorted(dirs), {p: read(p) for p in files}


class TestRunProvenance(PipelineCase):
    def run_main(self, **cfg):
        with self.pipeline(**cfg), contextlib.redirect_stdout(io.StringIO()):
            main.main()
            return mf.latest_run_dir(self.results)

    def test_ac4_thresholds_file_of_a_run(self):
        run = self.run_main()
        metrics = read_json(run, "metrics.json")
        sel = metrics["hybrid_selective_observed_test"]
        th = read_json(run, "thresholds.json")
        self.assertEqual(th, {**{k: sel[k] for k in ("tau_cnn", "tau_c45", "leaf_min_n", "threshold_source")},
                              "stray_rule_version": stray_rule.RULE_VERSION,
                              "limits": metrics["final_selection_used_for_selection_not_an_estimate"]["limits"]})
        self.assertEqual(th["threshold_source"], "OOF_TRAIN_ONLY")
        artifacts = read_json(run, "manifest.json")["artifacts"]
        for name in FILES:
            self.assertEqual(artifacts[name], mf.file_sha256(os.path.join(run, name)), name)
        chain = read_json(run, "hashchain.json")[1]["data"]
        self.assertEqual(chain["hybrid_c45_sha256"], artifacts[FILES[0]])
        self.assertEqual(chain["stray_template_sha256"], artifacts[FILES[2]])
        self.assertEqual([n for n in os.listdir(os.path.join(run, "models")) if n.endswith(".joblib")], [])

    def test_ac5_drift_is_never_checked_on_a_test_value(self):
        with mock.patch.object(main, "check_drift", wraps=check_drift) as spy:
            self.run_main()
            self.run_main()
        self.assertEqual([c.kwargs["key"] for c in spy.call_args_list], ["hybrid_acc_oof"] * 2)
        last = read_json(self.results, "metrics_log.json")[-1]
        self.assertIn("hybrid_acc_observed_test", last)              # giá trị Test vẫn được ghi lại
        self.assertIsInstance(last["hybrid_acc_oof"], float)
        path = os.path.join(self.dir, "log.json")
        log_run({"hybrid_acc_observed_test": 0.9}, path)
        log_run({"hybrid_acc_observed_test": 0.1}, path)
        for key in ("hybrid_acc_observed_test", "coverage_observed_test"):
            with self.subTest(key), self.assertRaises(ValueError):
                check_drift(path, key=key)

    def test_ac6_seed_determinism_and_compute_record(self):
        seen = []

        def fake_cnn(*args, **kwargs):
            seen.append((kwargs.get("seed"), torch.are_deterministic_algorithms_enabled(),
                         os.environ.get("CUBLAS_WORKSPACE_CONFIG")))

        self.stubs["train_cnn"] = fake_cnn
        self.assertFalse(torch.are_deterministic_algorithms_enabled())
        with mock.patch.dict(os.environ):
            os.environ.pop("CUBLAS_WORKSPACE_CONFIG", None)
            run = self.run_main(cache={"seed": 7})
            self.assertNotIn("CUBLAS_WORKSPACE_CONFIG", os.environ)
            self.assertFalse(torch.are_deterministic_algorithms_enabled())
            self.stubs["train_cnn"] = mock.Mock(side_effect=KeyError("boom"))
            with self.assertRaises(KeyError):
                self.run_main()
            self.assertNotIn("CUBLAS_WORKSPACE_CONFIG", os.environ)
            self.assertFalse(torch.are_deterministic_algorithms_enabled())
            os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":16:8"          # giá trị đã đặt thì giữ nguyên
            self.stubs["train_cnn"] = fake_cnn
            self.run_main()
            self.assertEqual(os.environ["CUBLAS_WORKSPACE_CONFIG"], ":16:8")
        self.assertEqual(seen, [(7, True, ":4096:8"), (42, True, ":16:8")])
        self.assertEqual(read_json(run, "manifest.json")["compute"],
                         {"device": train_cnn.DEVICE, "deterministic": True, "cuda_version": torch.version.cuda,
                          "num_threads": torch.get_num_threads(), "mark_ensemble_from_cache": False})

    def test_ac6_train_cnn_uses_the_seed(self):
        x, y = np.zeros((2, 8, 8), np.float32), np.arange(2)
        with mock.patch.dict(main.CFG, self.cfg), mock.patch.object(train_cnn, "BallotCNN") as cnn, \
                mock.patch.object(torch.optim, "Adam") as adam, \
                mock.patch.object(torch, "manual_seed", side_effect=KeyError("stop")) as seed:
            with self.assertRaises(KeyError):                        # dừng trước khi tạo mô hình
                train_cnn.train_cnn(x, y, x, y, seed=7)
        seed.assert_called_once_with(7)
        cnn.assert_not_called()
        adam.assert_not_called()

    def refused(self):
        before = snapshot(self.dir)
        self.load_dataset.reset_mock()
        with self.assertRaises(mf.RegistryIntegrityError):
            self.run_main()
        self.load_dataset.assert_not_called()
        self.assertEqual(snapshot(self.dir), before)                 # không ghi gì

    def test_ac7_t_aud_06_newest_entry_deleted_or_changed(self):
        run = self.run_main()
        self.run_main()
        for name in ("TEST_OBSERVED.json", "metrics_log.json"):
            path = os.path.join(self.results, name)
            good = read(path)
            entries = json.loads(good)
            for label, damaged in (("deleted", entries[:-1]),
                                   ("changed", entries[:-1] + [dict(entries[-1], run_id="EDITED")])):
                with self.subTest(name, how=label):
                    write(path, json.dumps(damaged).encode())
                    self.refused()
            with self.subTest(name, how="file removed"):
                os.remove(path)
                self.refused()
            write(path, good)
        self.assertNotEqual(self.run_main(), run)

    def test_ac7_failed_runs_and_old_manifests_do_not_stop(self):
        self.run_main()
        data = self.load_dataset.return_value
        self.load_dataset.side_effect = KeyError("boom")             # chỉ TEST_OBSERVED.json thêm mục
        with self.assertRaises(KeyError):
            self.run_main()
        self.load_dataset.side_effect = None
        self.load_dataset.return_value = data
        with mock.patch.object(main, "check_drift", side_effect=KeyError("boom")), self.assertRaises(KeyError):
            self.run_main()                                          # cả metrics_log.json thêm mục
        run = self.run_main()
        manifest = read_json(run, "manifest.json")
        self.assertEqual({n: a["count"] for n, a in manifest["registry_anchor"].items()},
                         {"TEST_OBSERVED.json": 4, "metrics_log.json": 3})
        for label, anchor in (("damaged", {}), ("wrong type", 1)):
            with self.subTest(label):
                write(os.path.join(run, "manifest.json"), json.dumps(dict(manifest, registry_anchor=anchor)).encode())
                self.refused()
        write(os.path.join(run, "manifest.json"), json.dumps(manifest).encode())
        for name in os.listdir(os.path.join(self.results, "runs")):  # manifest cũ, không có mốc: không kiểm
            path = os.path.join(self.results, "runs", name, "manifest.json")
            if os.path.exists(path):
                old = read_json(path)
                del old["registry_anchor"]
                write(path, json.dumps(old).encode())
        write(os.path.join(self.results, "metrics_log.json"), b"[]")
        self.run_main()


class TestRunRegistries(PipelineCase):
    run_main = TestRunProvenance.run_main

    def manifests(self):
        return sorted(p for p in tree(os.path.join(self.results, "runs"))[1] if p.endswith("manifest.json"))

    def test_r3_registry_cut_during_a_run(self):
        real = self.stubs["predict_cnn"]
        for i, (name, cut) in enumerate((("TEST_OBSERVED.json", lambda e: e[:-1]), ("TEST_OBSERVED.json", lambda e: []),
                                         ("TEST_OBSERVED.json", None), ("metrics_log.json", lambda e: e[:-1]))):
            with self.subTest(name, case=i):
                results = os.path.join(self.dir, f"results-{i}")
                self.results = self.cfg["results_dir"] = results
                self.stubs["predict_cnn"] = real
                self.run_main()
                self.run_main()
                before = self.manifests(), read(os.path.join(results, "latest_run.txt"))
                path = os.path.join(results, name)

                def cut_then_predict(m, X):
                    if cut is None:
                        os.remove(path)
                    else:
                        write(path, json.dumps(cut(read_json(path))).encode())
                    return real(m, X)

                self.stubs["predict_cnn"] = cut_then_predict
                with self.assertRaises(mf.RegistryIntegrityError):
                    self.run_main()
                self.assertEqual((self.manifests(), read(os.path.join(results, "latest_run.txt"))), before)

    def test_r3_first_run_own_entry_removed(self):
        real = self.stubs["predict_cnn"]

        def cut_then_predict(m, X):
            write(os.path.join(self.results, "TEST_OBSERVED.json"), b"[]")
            return real(m, X)

        self.stubs["predict_cnn"] = cut_then_predict
        with self.assertRaises(mf.RegistryIntegrityError):
            self.run_main()
        self.assertEqual(self.manifests(), [])
        self.assertFalse(os.path.exists(os.path.join(self.results, "latest_run.txt")))

    def test_r3_every_anchor_counts_whatever_latest_run_says(self):
        first = os.path.basename(self.run_main())
        self.run_main()
        path, pointer = os.path.join(self.results, "metrics_log.json"), os.path.join(self.results, "latest_run.txt")
        write(path, json.dumps(read_json(path)[:-1]).encode())       # cắt mục của run mới nhất
        for label, content in (("older run", first.encode()), ("removed", None), ("other", b"nothing")):
            with self.subTest(label):
                if content is None:
                    os.remove(pointer)
                else:
                    write(pointer, content)
                with self.assertRaises(mf.RegistryIntegrityError):
                    self.run_main()

    def test_r3_deep_manifest_stops_the_next_run(self):
        write(os.path.join(self.run_main(), "manifest.json"), b"[" * 100000)
        with self.assertRaises(mf.RegistryIntegrityError):
            self.run_main()

    def test_r3_logged_keys_and_values(self):
        self.run_main()
        last = read_json(self.results, "metrics_log.json")[-1]
        self.assertEqual(last["hybrid_acc_oof"], 1.0)                # OOF giả đúng hết, Test thì không
        self.assertNotEqual(last["hybrid_acc_observed_test"], 1.0)
        self.assertLessEqual({"c45_manual_acc_observed_test", "cnn_full_acc_observed_test"}, set(last))
        self.assertFalse({"c45_manual_acc", "cnn_full_acc"} & set(last))
        with self.assertRaises(ValueError):
            check_drift(os.path.join(self.results, "metrics_log.json"), key="acc_Observed_TEST")

    def test_r3_manifest_states_cached_ensembles(self):
        flags = []
        for _ in range(2):
            compute = read_json(self.run_main(), "manifest.json")["compute"]
            flags.append(compute["mark_ensemble_from_cache"])
        self.assertEqual(flags, [False, True])


class TestManifestWrite(PipelineCase):
    run_main = TestRunProvenance.run_main

    def test_r4_killed_manifest_write_leaves_no_manifest(self):
        real, died = os.fdopen, []

        def half_then_die(fd, *args, **kwargs):
            f = real(fd, *args, **kwargs)
            write_all = f.write

            def write(data):
                if isinstance(data, bytes) and data.startswith(b'{\n "run_id"'):     # manifest.json
                    write_all(data[:len(data) // 2])
                    died.append(True)
                    raise KeyboardInterrupt
                return write_all(data)

            f.write = write
            return f

        with mock.patch("os.fdopen", half_then_die), self.assertRaises(KeyboardInterrupt):
            self.run_main()
        self.assertEqual(died, [True])
        runs = os.path.join(self.results, "runs")
        self.assertEqual([p for p in tree(runs)[1] if os.path.basename(p) == "manifest.json"], [])
        self.assertTrue(os.path.isfile(os.path.join(self.run_main(), "manifest.json")))

    def test_r4_existing_manifest_is_not_overwritten(self):
        path = os.path.join(self.dir, "manifest.json")
        mf.write_manifest(self.dir, {"run_id": "first"})
        before = read(path)
        with self.assertRaises(FileExistsError):
            mf.write_manifest(self.dir, {"run_id": "second"})
        self.assertEqual(read(path), before)


class TestTorchLoadCalls(unittest.TestCase):
    def test_every_torch_load_states_weights_only(self):
        """A-AC-17: không dựa vào giá trị mặc định của phiên bản torch."""
        calls = []
        for path in [os.path.join(MODULE, n) for n in ("main.py", "predict.py")] + \
                glob.glob(os.path.join(MODULE, "src", "*.py")):
            for node in ast.walk(ast.parse(read(path))):
                if isinstance(node, ast.Call) and ast.unparse(node.func) == "torch.load":
                    flag = [ast.unparse(k.value) for k in node.keywords if k.arg == "weights_only"]
                    calls.append((os.path.basename(path), node.lineno, flag))
        self.assertTrue(calls)
        self.assertEqual([c for c in calls if c[2] != ["True"]], [])


class TestHybridFeatures(unittest.TestCase):
    def test_ac8_equal_to_both_former_copies(self):
        def former_main(F, p_marks):
            p_marks = 1 - np.asarray(p_marks)[..., 0]                    # xác suất "có dấu"
            cnn_feats = np.stack([(p_marks > 0.5).sum(1), p_marks.mean(1), p_marks.max(1)], axis=1)
            return np.hstack([F, cnn_feats]).astype(np.float64)

        rng = np.random.default_rng(0)
        for dtype in (np.float32, np.float64):
            F, p = rng.random((20, 8)).astype(dtype), rng.dirichlet(np.ones(3), (20, 5)).astype(dtype)
            out = feature_c45.hybrid_features(F, p)
            np.testing.assert_array_equal(out[:, :11], former_main(F, p))
            self.assertEqual(out.dtype, np.float64)
        self.assertIs(main.hybrid_features, feature_c45.hybrid_features)
        self.assertIs(predict.hybrid_features, feature_c45.hybrid_features)
        self.assertEqual(feature_c45.HYBRID_NAMES,
                         feature_c45.FEATURE_NAMES + ["cnn_count_marked", "cnn_mean_prob", "cnn_max_prob",
                                                      "cnn_count_vote", "cnn_count_strike", "cnn_mean_strike"])

    def test_columns_of_a_hand_made_ballot(self):
        p = np.array([[[0.25, 0.75, 0.0], [0.0, 0.25, 0.75], [0.0, 0.5, 0.5], [1.0, 0.0, 0.0], [0.5, 0.0, 0.5]]])
        np.testing.assert_array_equal(feature_c45.marked_probs(p), [[0.75, 1.0, 1.0, 0.0, 0.5]])
        # có dấu (> 0.5), trung bình, lớn nhất; số ô phiếu bầu, số ô nét gạch (argmax), trung bình nét gạch
        np.testing.assert_array_equal(feature_c45.hybrid_features(np.zeros((1, 8)), p)[0, 8:],
                                      [3, 0.65, 1.0, 2, 1, 0.35])



if __name__ == "__main__":
    unittest.main()
