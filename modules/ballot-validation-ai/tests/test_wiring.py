"""Nối dây main.py → results/runs/<run_id>/ → predict.py. Mọi bước huấn luyện và OOF đều là hàm giả,
dữ liệu giả; khóa phê duyệt chỉ được mở trong bộ nhớ của test."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import cv2
import numpy as np
from cryptography.fernet import Fernet

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src")]

import baselines                                                             # noqa: E402
import main                                                                  # noqa: E402
import predict                                                               # noqa: E402
import preprocess                                                            # noqa: E402
import quality_rule                                                          # noqa: E402
import secrets_store as sec                                                  # noqa: E402
import train_cnn                                                             # noqa: E402
from c45 import C45Classifier                                                # noqa: E402
from decision import confidences, is_pending, review_flags, screening_report  # noqa: E402
from feature_c45 import FEATURE_NAMES                                         # noqa: E402
from stray_rule import Template, TemplateMismatch                           # noqa: E402
from train_cnn import MarkCNN                                                # noqa: E402
from platform_support import MKFIFO, SYMLINKS, needs_symlinks, relative

POSIX = unittest.skipUnless(os.name == "posix", "quyền POSIX")


def mode(path):
    return os.stat(path).st_mode & 0o777


def tree(path):
    """(thư mục, file) bên dưới path, kể cả path."""
    dirs, files = [], []
    for root, _, names in os.walk(path):
        dirs.append(root)
        files += [os.path.join(root, n) for n in names]
    return dirs, files


def fixed_tree(feature_names):
    """Cây C4.5 viết tay (một lần tách), ở dạng to_dict, không qua fit."""
    def leaf(pred):
        return {"counts": [int(i == pred) for i in range(5)], "n": 1, "pred": pred}

    return {"max_depth": 1, "min_leaf": 1, "cf": 0.25, "feature_names": list(feature_names),
            "class_names": list(main.CFG["labels"]),
            "tree": {"counts": [1, 1, 0, 0, 0], "n": 2, "pred": 0, "feature": 0, "threshold": 0.5,
                     "left": leaf(0), "right": leaf(1)}}


def fake_template():
    """A template with nothing printed: saved and loaded for real."""
    blank = np.zeros((850, 1200), bool)
    return Template(blank, blank, [(671, 352 + 43 * i, 707, 388 + 43 * i) for i in range(5)], [])


def no_flags(files, raw_dir, layouts, tpl, rows=None):
    return np.zeros((len(files), 2), bool)


# Ngưỡng chất lượng ảnh để ngỏ: ảnh trắng của test không bị chuyển duyệt vì mờ (test_quality_rule.py kiểm luật thật).
OPEN_QUALITY = {"max_specks": 1e9, "min_edge": 0}
ANY_QUALITY = quality_rule.settings({"quality": OPEN_QUALITY})


def no_quality_flags(files, raw_dir, limits, rows=None):
    return np.zeros((len(files), 2), bool)


def three(p):
    """Xác suất "có dấu" -> xác suất ba lớp (trống, phiếu bầu, nét gạch); phần có dấu là phiếu bầu."""
    p = np.asarray(p, dtype=float)
    return np.stack([1 - p, p, np.zeros_like(p)], axis=-1)


def write_samples(labels_csv, entries):
    """metadata/samples.jsonl cạnh thư mục của labels_csv; entries: (file, votes, struck)."""
    path = os.path.join(os.path.dirname(os.path.dirname(labels_csv)), "metadata", "samples.jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps({"file": n, "oracle": {"votes": v, "struck": s}}) + "\n" for n, v, s in entries))
    return path


class PipelineCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = self.dir = tmp.name
        self.results, self.secrets = os.path.join(d, "results"), os.path.join(d, "secrets_outside_repo")
        self.raw = raw = os.path.join(d, "raw")
        n = 40
        os.makedirs(raw)
        y = np.arange(n) % 5
        files = np.array([f"{i}.png" for i in range(n)])
        for name in files:
            cv2.imwrite(os.path.join(raw, name), np.full((850, 1200), 255, np.uint8))
        with open(os.path.join(d, "all.csv"), "w", encoding="utf-8") as f:
            f.write("file,n_strays\n" + "".join(f"{name},{i % 2}\n" for i, name in enumerate(files)))
        with open(os.path.join(d, "boxes.json"), "w", encoding="utf-8") as f:
            json.dump({name: {"boxes": [[10, 10, 40, 40]] * 5} for name in files.tolist()}, f)
        data = {"X": np.zeros((n, 8, 8), np.float32), "F": np.random.default_rng(0).random((n, 8)),
                "C": np.zeros((n, 5, 48, 48), np.float32), "M": np.zeros((n, 5), int), "y": y, "files": files,
                "groups": np.array([f"g{i // 5}" for i in range(n)]),
                "split": np.array(["train"] * 30 + ["test"] * 10)}
        self.cfg = {"results_dir": self.results, "quality": OPEN_QUALITY,
                    "data": dict(main.CFG["data"], origin="SYNTHETIC_RESEARCH_ONLY", raw_dir=raw, labels_csv=os.path.join(d, "all.csv"),
                                 boxes_json=os.path.join(d, "boxes.json"),
                                 processed_npz=os.path.join(d, "processed", "dataset.npz")),
                    "decision": dict(main.CFG["decision"], acceptance_policy_approved=True,
                                     oof_selection_authorized=True, nested_oof_selection_implemented=True,
                                     invalid_labels=[1, 2, 3, 4], nfr10_target=0.9, coverage_min=0.1)}
        self.calls = []
        self.c45_calls = []

        def fake_marks(C, M, **kwargs):
            self.calls.append("mark")
            return three(np.zeros(M.shape)), [MarkCNN()]

        def fake_c45(H, y_, groups, hp, seed=42, splits=None):
            return np.eye(5)[y_], np.full(len(y_), 100)

        def fake_select(H, y_, groups, p_marks, stray_flag, seed=42):
            proba, leaf = fake_c45(H, y_, groups, None)
            cc, cd = confidences(p_marks, proba)
            pending = is_pending(cc, cd, 0.9, 0.5, leaf_n=leaf,
                                 extra=review_flags(proba.argmax(1), p_marks, stray_flag))
            return {"min_leaf": 3, "cf": 0.25, "leaf_min_n": 0, "tau_cnn": 0.9, "tau_c45": 0.5,
                    "oof": screening_report(y_, proba.argmax(1), pending, invalid_labels=[1, 2, 3, 4])}

        def fake_nested(F, y_, groups, stray_flag, stage1, seed=42):
            rows, pending = np.arange(len(y_)), np.zeros(len(y_), bool)
            return {"pred": np.array(y_), "pending": pending, "folds": [], "splits": [(rows, rows)],
                    "report": screening_report(y_, y_, pending, invalid_labels=[1, 2, 3, 4])}

        def fake_train_c45(F_tr, y_tr, F_va, y_va, feature_names=None, save=True, tag="c45_model", hp=None,
                           model_dir=None):
            self.c45_calls.append(tag)
            model = C45Classifier.from_dict(fixed_tree(feature_names or FEATURE_NAMES))
            if save and model_dir:
                with open(os.path.join(model_dir, f"{tag}.json"), "w", encoding="utf-8") as f:
                    json.dump(model.to_dict(), f)
            return model

        self.load_dataset = mock.Mock(return_value=data)
        self.stubs = {"load_dataset": self.load_dataset, "dataset_key": lambda: "k",
                      "train_baselines": lambda F, y: {}, "train_c45": fake_train_c45,
                      "train_cnn": lambda *a, **k: None,
                      "predict_cnn": lambda m, X: (np.zeros(len(X), int), None), "oof_mark_probs": fake_marks,
                      "predict_marks_ensemble": lambda m, C: three(np.zeros((len(C), 5))),
                      "build_template": fake_template, "stray_flags": no_flags,
                      "quality_flags": no_quality_flags, "oof_c45": fake_c45,
                      "nested_group_oof": fake_nested, "select_final": fake_select}
        self.env = {"BALLOT_SALT_KEY": Fernet.generate_key().decode(), "BALLOT_SECRETS_DIR": self.secrets}

    def in_tree_paths(self, name):
        repo, link = os.path.join(self.dir, "repo"), os.path.join(self.dir, "link")
        os.makedirs(os.path.join(repo, ".git"))
        os.mkdir(os.path.join(repo, "sub"))
        paths = {"trực tiếp": os.path.join(repo, name), "..": os.path.join(self.dir, "x", "..", "repo", name),
                 **relative(os.path.join(repo, name), MODULE)}
        if SYMLINKS:
            os.symlink(os.path.join(repo, "sub"), link)      # .git không nhìn thấy được qua link
            paths["symlink"] = os.path.join(link, name)
        return paths

    def write_processed(self):
        """Dựng file .npz thật bằng build_processed() với một ảnh tổng hợp. Trả về mock.DEFAULT."""
        box = [10, 10, 40, 40]
        src = os.path.join(self.dir, "src")
        os.makedirs(os.path.join(src, "labels"))
        cv2.imwrite(os.path.join(src, "0.png"), np.full((850, 1200), 255, np.uint8))
        with open(os.path.join(src, "boxes.json"), "w", encoding="utf-8") as f:
            json.dump({"0.png": {"boxes": [box] * 5, "left_band": box, "extra_zone": box}}, f)
        labels = os.path.join(src, "labels", "all.csv")
        with open(labels, "w", encoding="utf-8") as f:
            f.write("file,label,split,group_id,o_co_danh_dau\n0.png,blank,train,g0,\n")
        write_samples(labels, [("0.png", [], [])])
        data = dict(main.CFG["data"], raw_dir=src, labels_csv=labels,
                    boxes_json=os.path.join(src, "boxes.json"))
        with mock.patch.dict(preprocess.CFG, {"data": data}):
            preprocess.build_processed()
        return mock.DEFAULT

    @contextlib.contextmanager
    def pipeline(self, env=None, **cfg):
        """Cờ phê duyệt chỉ mở trong bộ nhớ. Giá trị None trong env nghĩa là biến không được đặt."""
        env = {**self.env, **(env or {})}
        with mock.patch.dict(os.environ, {k: v for k, v in env.items() if v is not None}), \
                mock.patch.dict(main.CFG, {**self.cfg, **cfg}), mock.patch.multiple(main, **self.stubs), \
                mock.patch.object(C45Classifier, "fit", side_effect=AssertionError("real C4.5 fit in a pipeline test")), \
                mock.patch.object(baselines, "DummyClassifier",
                                  side_effect=AssertionError("real baseline fit in a pipeline test")), \
                mock.patch.object(main.torch.optim, "Adam",
                                  side_effect=AssertionError("real CNN training in a pipeline test")):
            for k in [k for k, v in env.items() if v is None]:
                os.environ.pop(k, None)
            yield

    def assert_refused_first(self, error, env=None, **cfg):
        """main() dừng trước khi đọc dữ liệu và trước khi ghi bất cứ thứ gì."""
        before = tree(self.dir)
        out = io.StringIO()
        with self.pipeline(env, **cfg), contextlib.redirect_stdout(out), self.assertRaises(error) as caught:
            main.main()
        self.load_dataset.assert_not_called()
        self.assertEqual(self.calls, [])
        self.assertEqual(tree(self.dir), before)
        return out.getvalue() + str(caught.exception) + repr(caught.exception)


class TestPipelineWiring(PipelineCase):
    def test_every_training_and_oof_step_is_replaced(self):
        for name in ("train_baselines", "train_c45", "train_cnn", "oof_mark_probs", "stray_flags", "quality_flags", "oof_c45",
                     "nested_group_oof", "select_final"):
            with self.subTest(name):
                self.assertIn(name, self.stubs)
                self.assertIsNot(self.stubs[name], getattr(main, name))

    def test_run_artifacts_feed_predict(self):
        env_before = dict(os.environ)
        with self.pipeline():
            main.main()
            main.main()
            self.assertEqual(self.calls, ["mark"])                   # lần 2 dùng cache
            self.assertEqual(self.c45_calls, ["c45_model", "hybrid_c45"] * 2)
            self.assertEqual(len(os.listdir(os.path.join(self.results, "runs"))), 2)   # không ghi đè run cũ
            c45, models, th = predict.load_models()
            self.assertEqual(th["stray_rule_version"], 2)
            result = predict.predict_one(os.path.join(self.raw, "0.png"), c45, models, th, {})
            self.assertIn("status", result)
            latest = predict.mf.latest_run_dir(self.results)
        self.assertEqual(dict(os.environ), env_before)               # T-FC-11
        with open(os.path.join(latest, "manifest.json"), encoding="utf-8") as f:
            manifest = json.load(f)
        self.assertFalse(manifest["test_observed"]["independent"])
        self.assertIn("models/stray_template.npz", manifest["artifacts"])
        # T-LS-04: bản mã salt và opening store không nằm trong manifest.
        self.assertFalse(any("SECRET" in k or "opening_store" in k for k in manifest["artifacts"]))
        self.assertNotIn(self.secrets, json.dumps(manifest))
        with open(os.path.join(latest, "hashchain.json"), encoding="utf-8") as f:
            hc = json.load(f)
        self.assertTrue(all("pred" not in blk["data"] for blk in hc))

    def test_observed_test_not_compared_with_acceptance_policy(self):
        out = io.StringIO()
        with self.pipeline(), contextlib.redirect_stdout(out):
            main.main()
            run = predict.mf.latest_run_dir(self.results)
        with open(os.path.join(run, "metrics.json"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("acceptance_feasible", text)
        self.assertNotIn("acceptance_feasible", out.getvalue())
        self.assertEqual(json.loads(text)["hybrid_selective_observed_test"]["acceptance_status"],
                         "NOT_AN_ACCEPTANCE_RESULT")


class TestPreflight(PipelineCase):
    """A01: mọi kiểm tra khóa và đường dẫn chạy trước khi đọc hoặc ghi dữ liệu."""

    def test_t_fc_04_t_fc_09_key_checked_first(self):
        for key in (None, "", "   ", "not-a-fernet-key-XYZ"):
            with self.subTest(repr(key)):
                text = self.assert_refused_first(sec.SecretKeyError, {"BALLOT_SALT_KEY": key})
                self.assertNotIn("not-a-fernet-key-XYZ", text)

    def test_t_ls_01_results_dir_in_work_tree(self):
        for label, path in self.in_tree_paths("results").items():
            with self.subTest(label):
                self.assert_refused_first(sec.SecretPathError, results_dir=path)

    def test_t_ls_08_processed_npz_in_work_tree(self):
        for label, path in self.in_tree_paths("d.npz").items():
            with self.subTest(label):
                self.assert_refused_first(sec.SecretPathError, data=dict(self.cfg["data"], processed_npz=path))

    def test_secrets_dir_checked_first(self):
        self.assert_refused_first(sec.SecretPathError, {"BALLOT_SECRETS_DIR": None})
        for label, path in self.in_tree_paths("secrets").items():
            with self.subTest(label):
                self.assert_refused_first(sec.SecretPathError, {"BALLOT_SECRETS_DIR": path})

    @POSIX
    def test_existing_loose_directories_refused(self):
        for path in (self.secrets, self.results, os.path.dirname(self.cfg["data"]["processed_npz"])):
            for loose in (0o755, 0o750):
                with self.subTest(os.path.basename(path), mode=oct(loose)):
                    os.mkdir(path)
                    os.chmod(path, loose)
                    self.assert_refused_first(sec.SecretPathError)
                    self.assertEqual(mode(path), loose)
                    os.rmdir(path)

    @needs_symlinks
    def test_t_ls_01_runs_or_cache_linked_into_work_tree(self):
        repo = os.path.join(self.dir, "repo")
        os.makedirs(os.path.join(repo, ".git"))
        os.mkdir(self.results, 0o700)
        for name in ("runs", "cache"):
            with self.subTest(name):
                os.symlink(repo, os.path.join(self.results, name))
                self.assert_refused_first(sec.SecretPathError)
                os.unlink(os.path.join(self.results, name))

    def test_shipped_config_declares_synthetic_data(self):
        self.assertEqual(main.CFG["data"]["origin"], "SYNTHETIC_RESEARCH_ONLY")

    def test_undeclared_or_real_data_refused_first(self):
        for origin in (None, "", "REAL_ELECTION"):
            with self.subTest(repr(origin)):
                self.assert_refused_first(main.privacy.PrivacyPolicyError, data=dict(self.cfg["data"], origin=origin))
        data = {k: v for k, v in self.cfg["data"].items() if k != "origin"}
        self.assert_refused_first(main.privacy.PrivacyPolicyError, data=data)

    def test_policy_gate_stays_first(self):
        shut = mock.patch.dict(main.CFG["decision"], acceptance_policy_approved=False)
        with shut, mock.patch.object(sec, "require_env_key") as key, self.assertRaises(main.PolicyNotApprovedError):
            main.main()
        key.assert_not_called()


@POSIX
class TestLocalSecretControls(PipelineCase):
    def test_t_ls_02_t_ls_06_t_ls_08_modes(self):
        self.load_dataset.side_effect = self.write_processed
        umask = os.umask(0o022)
        try:
            with self.pipeline():
                main.main()
            self.assertEqual(os.umask(0o022), 0o022)                  # umask được trả lại
        finally:
            os.umask(umask)
        self.assertEqual(mode(self.cfg["data"]["processed_npz"]), 0o600)
        for top in (self.results, self.secrets, os.path.dirname(self.cfg["data"]["processed_npz"])):
            dirs, files = tree(top)
            self.assertTrue(files)
            self.assertEqual({p: oct(mode(p)) for p in dirs if mode(p) != 0o700}, {})
            self.assertEqual({p: oct(mode(p)) for p in files if mode(p) not in (0o600, 0o400)}, {})
        run = predict.mf.latest_run_dir(self.results)
        with open(os.path.join(run, "manifest.json"), encoding="utf-8") as f:
            for name in json.load(f)["artifacts"]:
                self.assertEqual(mode(os.path.join(run, name)), 0o400, name)

    def test_t_ls_03_t_ls_09_temp_files_stay_inside(self):
        outer = os.path.join(self.dir, "system_tmp")
        os.mkdir(outer)
        shm = "/dev/shm"
        before = set(os.listdir(shm)) if os.path.isdir(shm) else set()
        seen = []

        def write_temp():
            fd, path = tempfile.mkstemp()
            os.close(fd)
            seen.extend([path, tempfile.gettempdir(), os.environ["TMPDIR"], os.environ["JOBLIB_TEMP_FOLDER"]])
            return mock.DEFAULT

        self.load_dataset.side_effect = write_temp
        with mock.patch.object(tempfile, "tempdir", outer), \
                self.pipeline({"TMPDIR": None, "JOBLIB_TEMP_FOLDER": None}):
            main.main()
            self.assertEqual(tempfile.gettempdir(), outer)            # trả lại cấu hình cũ
            self.assertNotIn("TMPDIR", os.environ)
            self.assertNotIn("JOBLIB_TEMP_FOLDER", os.environ)
        self.assertEqual(len(seen), 4)
        for path in seen:
            self.assertTrue(path.startswith(os.path.join(self.results, "runs") + os.sep), path)
            self.assertFalse(os.path.exists(path))                    # thư mục tạm bị xóa sau khi chạy
        self.assertEqual(os.listdir(outer), [])
        if os.path.isdir(shm):
            self.assertEqual(set(os.listdir(shm)) - before, set())


class PredictCase(PipelineCase):
    def setUp(self):
        super().setUp()
        self.csv = os.path.join(self.dir, "out.csv")
        self.annotated = os.path.join(self.results, "annotated")

    def run_cli(self, *argv, results=None, origin="SYNTHETIC_RESEARCH_ONLY"):
        """predict.main() với mô hình giả. Trả về (mock của load_models, chữ in ra)."""
        c45 = mock.Mock(leaf_size=lambda H: np.array([100]), predict_proba=lambda H: np.eye(5)[[0]])
        th = {"tau_cnn": 0.0, "tau_c45": 0.0, "leaf_min_n": 0, **ANY_QUALITY}
        out = io.StringIO()
        with mock.patch.dict(predict.CFG, {"results_dir": results or self.results,
                                           "data": dict(predict.CFG["data"], origin=origin)}), \
                mock.patch.multiple(predict, load_models=mock.Mock(return_value=(c45, (None, None), th)),
                                    predict_marks_ensemble=lambda *a: three([[0.9, 0, 0, 0, 0]]),
                                    rule_flags=lambda *a: (False, False)), \
                mock.patch.object(sys, "argv", ["predict.py", *argv]), contextlib.redirect_stdout(out):
            self.load_models = predict.load_models
            predict.main()
        return out.getvalue()


class TestPredictOutputs(PredictCase):
    """T-LS-07: file --csv và thư mục annotated của predict.py."""

    def assert_refused(self, *argv, **kwargs):
        before = tree(self.dir)
        with self.assertRaises(SystemExit) as caught:
            self.run_cli(*argv, **kwargs)
        self.assertIsInstance(caught.exception.code, str)            # có thông báo, khác lỗi cú pháp của argparse
        self.load_models.assert_not_called()
        self.assertEqual(tree(self.dir), before)

    def test_t_ls_07_in_tree_targets_refused_before_any_write(self):
        image = os.path.join(self.raw, "0.png")
        for label, path in self.in_tree_paths("out").items():
            with self.subTest(label, target="--csv"):
                self.assert_refused(image, "--csv", path)
            with self.subTest(label, target="annotated"):
                self.assert_refused(image, "--annotate", results=path)
        os.makedirs(self.results, 0o700)
        os.chmod(os.path.join(self.dir, "repo"), 0o700)              # để chỉ kiểm tra git work tree từ chối
        if SYMLINKS:
            os.symlink(os.path.join(self.dir, "repo"), self.annotated)
            with self.subTest("annotated là symlink vào repo"):
                self.assert_refused(image, "--annotate")
                with mock.patch.dict(predict.CFG, {"results_dir": self.results}), self.assertRaises(sec.SecretPathError):
                    predict.predict_one(image, mock.Mock(leaf_size=lambda H: np.array([100]),
                                                         predict_proba=lambda H: np.eye(5)[[0]]),
                                        ([MarkCNN().to(train_cnn.DEVICE)], fake_template()),    # như load_models
                                        {"tau_cnn": 0.0, "tau_c45": 0.0, "leaf_min_n": 0, **ANY_QUALITY}, {}, True)
                self.assertEqual(sorted(os.listdir(os.path.join(self.dir, "repo"))), [".git", "sub"])

    @POSIX
    def test_t_ls_07_outside_targets_are_private(self):
        old = os.umask(0)
        try:
            self.run_cli(self.raw, "--csv", self.csv, "--annotate")
        finally:
            os.umask(old)
        self.assertEqual(mode(self.csv), 0o600)
        dirs, files = tree(self.annotated)
        self.assertEqual({mode(d) for d in dirs}, {0o700})
        self.assertEqual((len(files), {mode(f) for f in files}), (40, {0o600}))
        self.assertIsNotNone(cv2.imread(files[0]))

    @POSIX
    def test_t_ls_07_loose_annotated_directory_refused(self):
        os.makedirs(self.annotated, 0o700)
        os.chmod(self.annotated, 0o755)
        self.assert_refused(os.path.join(self.raw, "0.png"), "--annotate")

    def test_t_ls_07_existing_annotated_file_not_overwritten(self):
        os.makedirs(self.annotated, 0o700)
        first, outside = os.path.join(self.annotated, "aa.png"), os.path.join(self.dir, "outside")
        with open(first, "wb") as f:
            f.write(b"old")
        taken = ["aa"]
        if SYMLINKS:
            os.symlink(outside, os.path.join(self.annotated, "bb.png"))
            taken.append("bb")
        for name in taken:                                           # tên ngẫu nhiên trùng file có sẵn
            with mock.patch.object(predict.secrets, "token_hex", return_value=name), self.assertRaises(FileExistsError):
                self.run_cli(os.path.join(self.raw, "0.png"), "--annotate")
        with open(first, "rb") as f:
            self.assertEqual(f.read(), b"old")
        self.assertFalse(os.path.exists(outside))                    # không ghi xuyên qua symlink có sẵn

    @POSIX
    def test_t_ls_07_csv_never_replaces_other_files(self):
        locked, store, fifo, folder = (os.path.join(self.dir, n) for n in
                                       ("predictions.csv", "opening_store.enc", "fifo.csv", "folder.csv"))
        for path in (locked, store):
            with open(path, "w", encoding="utf-8") as f:
                f.write("giữ nguyên")
        os.chmod(locked, 0o400)                                      # artifact đã khóa của một run
        writable = os.path.join(self.dir, "old.csv")
        with open(writable, "w", encoding="utf-8") as f:
            f.write("giữ nguyên")
        dangling = os.path.join(self.dir, "dangling.csv")
        special = []
        if SYMLINKS:
            os.symlink(os.path.join(self.dir, "elsewhere.csv"), dangling)
            special.append(dangling)
        if MKFIFO:
            os.mkfifo(fifo)
            special.append(fifo)
        os.mkdir(folder)
        image = os.path.join(self.raw, "0.png")
        for path in (locked, writable, store, *special, folder, image, os.path.join(self.dir, "missing", "out.csv")):
            with self.subTest(os.path.basename(path)):
                self.assert_refused(image, "--csv", path)
        for path in (locked, writable, store):
            with open(path, encoding="utf-8") as f:
                self.assertEqual(f.read(), "giữ nguyên")

    def test_t_ls_07_failed_write_leaves_no_partial_file(self):
        opened, closed, real_open, real_unlink = [], [], open, os.unlink

        def spy_open(*args, **kwargs):
            opened.append(real_open(*args, **kwargs))
            return opened[-1]

        def spy_unlink(path):
            closed.append(opened[-1].closed)                         # Windows không xóa được file còn mở
            real_unlink(path)

        with mock.patch.object(predict, "open", spy_open, create=True), mock.patch.object(os, "unlink", spy_unlink), \
                self.assertRaises(TypeError):
            predict._create_private(self.csv, None)                  # lỗi khi ghi, sau khi file đã được tạo
        self.assertEqual(closed, [True])
        self.assertFalse(os.path.exists(self.csv))

    def test_t_ls_07_write_error_is_not_replaced_by_close_error(self):
        stream = mock.Mock()
        stream.write.side_effect, stream.close.side_effect = ValueError("write"), OSError("close")
        with mock.patch.object(predict, "open", return_value=stream, create=True), \
                mock.patch.object(os, "unlink") as unlink, self.assertRaisesRegex(ValueError, "write"):
            predict._write_new(self.csv, b"x")
        unlink.assert_called_once_with(self.csv)

    def test_t_ls_07_close_error_after_a_good_write_is_reported(self):
        stream = mock.Mock()                                         # đĩa đầy chỉ lộ ra khi đóng file
        stream.close.side_effect = OSError("close")
        with mock.patch.object(predict, "open", return_value=stream, create=True), \
                mock.patch.object(os, "unlink") as unlink, self.assertRaisesRegex(OSError, "close"):
            predict._write_new(self.csv, b"x")
        unlink.assert_called_once_with(self.csv)

    def test_t_ls_07_name_created_after_the_check_is_not_overwritten(self):
        with open(self.csv, "wb") as f:
            f.write(b"old")
        for write in (predict._create_private, predict._write_new):
            with self.subTest(write.__name__), mock.patch.object(os.path, "lexists", return_value=False), \
                    self.assertRaises(FileExistsError):
                write(self.csv, b"new")
        with open(self.csv, "rb") as f:
            self.assertEqual(f.read(), b"old")

    @needs_symlinks
    def test_t_ls_07_dangling_symlink_refused_even_if_open_follows_it(self):
        link, outside = os.path.join(self.dir, "link.csv"), os.path.join(self.dir, "outside")
        os.symlink(outside, link)
        real_open = open

        def follow(path, *args, **kwargs):                           # như mode "x" trên Windows
            return real_open(os.path.realpath(path), *args, **kwargs)

        for write in (predict._create_private, predict._write_new):
            with self.subTest(write.__name__), mock.patch.object(predict, "open", follow, create=True), \
                    self.assertRaises(FileExistsError):
                write(link, b"x")
        self.assertFalse(os.path.exists(outside))
        self.assertTrue(os.path.islink(link))

    def test_t_ls_07_process_killed_while_writing_leaves_the_target_free(self):
        """Tắt ngay sau khi file được tạo, trước khi ghi nội dung: tên đích vẫn trống nên chạy lại được."""
        code = ("import os, sys\nsys.path.insert(0, sys.argv[1])\nimport predict\nreal = os.open\n"
                "def kill(path, *args, **kwargs):\n    real(path, *args, **kwargs)\n    os._exit(9)\n"
                "os.open = kill\npredict._create_private(sys.argv[2], b'new')\n")
        done = subprocess.run([sys.executable, "-c", code, MODULE, self.csv], capture_output=True, timeout=300)
        self.assertEqual(done.returncode, 9, done.stderr[-500:])
        self.assertFalse(os.path.lexists(self.csv))
        predict._create_private(self.csv, b"new")
        with open(self.csv, "rb") as f:
            self.assertEqual(f.read(), b"new")

    def test_t_ls_07_no_temporary_file_is_left(self):
        before = set(os.listdir(self.dir))
        predict._create_private(self.csv, b"new")
        self.assertEqual(set(os.listdir(self.dir)) - before, {"out.csv"})
        with self.assertRaises(FileExistsError):
            predict._create_private(self.csv, b"other")
        self.assertEqual(set(os.listdir(self.dir)) - before, {"out.csv"})

    def test_t_ls_07_file_system_without_hard_links(self):
        before = set(os.listdir(self.dir))
        with mock.patch.object(os, "link", side_effect=PermissionError("no hard link")):
            predict._create_private(self.csv, b"new")
            with self.assertRaises(FileExistsError):
                predict._create_private(self.csv, b"other")
        with open(self.csv, "rb") as f:
            self.assertEqual(f.read(), b"new")
        self.assertEqual(set(os.listdir(self.dir)) - before, {"out.csv"})

    def test_missing_input_path_is_refused_before_the_model_is_loaded(self):
        for name in ("missing.png", "missing_folder"):
            with self.subTest(name):
                self.assert_refused(os.path.join(self.dir, name), "--csv", os.path.join(self.dir, f"{name}.csv"))

    def test_missing_input_message_does_not_name_the_file(self):
        with self.assertRaises(SystemExit) as caught:
            self.run_cli(os.path.join(self.dir, "ten_rieng.png"))
        self.assertNotIn("ten_rieng", caught.exception.code)

    def test_failed_png_encoding_stops_and_leaves_no_file(self):
        with mock.patch.object(predict.cv2, "imencode", return_value=(False, np.empty(0, np.uint8))), \
                self.assertRaises(SystemExit) as caught:
            self.run_cli(os.path.join(self.raw, "0.png"), "--annotate", "--csv", self.csv)
        self.assertIsInstance(caught.exception.code, str)
        self.assertEqual(os.listdir(self.annotated), [])
        self.assertFalse(os.path.exists(self.csv))

    def test_end_of_input_and_ctrl_c_end_the_interactive_mode_like_an_empty_line(self):
        with mock.patch("builtins.input", side_effect=[""]):
            expected = self.run_cli()
        for stop in (EOFError, KeyboardInterrupt):
            with self.subTest(stop.__name__), mock.patch("builtins.input", side_effect=stop):
                try:
                    printed = self.run_cli()
                except KeyboardInterrupt:                    # không để nó dừng cả bộ test
                    self.fail("KeyboardInterrupt thoát ra ngoài")
                self.assertEqual(printed, expected)

    def test_t_ls_07_csv_created_during_the_run_is_kept(self):
        def late(*a):                                                # file xuất hiện sau lần kiểm tra đầu tiên
            with open(self.csv, "w", encoding="utf-8") as f:
                f.write("của người khác")
            return np.zeros(1)

        with mock.patch.object(predict, "show", late), self.assertRaisesRegex(SystemExit, "đã tồn tại"):
            self.run_cli(os.path.join(self.raw, "0.png"), "--csv", self.csv, "--synthetic-debug-console")
        with open(self.csv, encoding="utf-8") as f:
            self.assertEqual(f.read(), "của người khác")


if __name__ == "__main__":
    unittest.main()
