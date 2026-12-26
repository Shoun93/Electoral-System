"""H-07: cùng fold, cùng seed, cùng quy tắc chuyển sang chờ duyệt ở mọi nơi. Mọi bước fit là hàm giả,
dữ liệu giả; khóa phê duyệt chỉ được mở trong bộ nhớ của test."""
import ast
import csv
import importlib.util
import inspect
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import cv2
import numpy as np

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src"), os.path.dirname(os.path.abspath(__file__))]

import decision                                                              # noqa: E402
import evaluate                                                              # noqa: E402
import main                                                                  # noqa: E402
import predict                                                               # noqa: E402
import stray_cnn                                                             # noqa: E402
import train_cnn                                                             # noqa: E402
from test_training_gates import forbidden, opened                            # noqa: E402
from test_wiring import PipelineCase, PredictCase                            # noqa: E402

GROUPS = np.array([f"g{i // 2}" for i in range(20)])
Y = np.arange(20) // 2 % 2
LONE = np.array([1] * 2 + [0] * 18)          # lớp 1 chỉ có ở một group: fold giữ group đó thiếu lớp để học


class TestBooleanStep(unittest.TestCase):
    ARGS = (np.array([0, 1]), np.array([0, 1]), np.array([0.9, 0.9]), np.array([0.9, 0.9]))

    def test_boolean_step_is_refused(self):
        for value in (True, False):
            for label, override, kwargs in (("argument", {}, {"step": value}), ("tau_step", {"tau_step": value}, {})):
                with self.subTest(label, value=value), opened(**override), \
                        forbidden((decision, "is_pending")), self.assertRaisesRegex(ValueError, "step"):
                    decision.select_tau(*self.ARGS, **kwargs)
        with opened():
            self.assertIn("tau_cnn", decision.select_tau(*self.ARGS, step=1))        # đối chứng: số 1


class TestValidIndex(unittest.TestCase):
    def test_index_comes_from_the_labels_and_is_defined_once(self):
        spec = importlib.util.spec_from_file_location("evaluate_copy", evaluate.__file__)
        copy = importlib.util.module_from_spec(spec)
        with mock.patch.dict(evaluate.CFG, {"labels": evaluate.CFG["labels"][::-1]}):
            spec.loader.exec_module(copy)
        self.assertEqual((copy.VALID_IDX, evaluate.VALID_IDX), (4, 0))
        nodes = list(ast.walk(ast.parse(inspect.getsource(decision))))
        self.assertFalse([n for n in nodes if isinstance(n, ast.Name) and n.id == "VALID_IDX"
                          and isinstance(n.ctx, ast.Store)])
        self.assertIn("VALID_IDX", [a.name for n in nodes if isinstance(n, ast.ImportFrom) and n.module == "evaluate"
                                    for a in n.names])


def run_mark_oof(y, k, seed, fit, groups=GROUPS):
    C = np.broadcast_to(np.arange(20.0)[:, None, None, None], (20, 5, 1, 1))
    held = []

    def predict_marks(model, crops):
        held.append(crops[:, 0, 0, 0].astype(int).tolist())
        return np.zeros((len(crops), 5))

    with opened(), mock.patch.object(train_cnn, "_fit_mark_cnn", fit), \
            mock.patch.object(train_cnn, "predict_marks", predict_marks):
        train_cnn.oof_mark_probs(C, np.zeros((20, 5)), k=k, seed=seed, groups=groups, strat=y)
    return held


def run_stray_oof(y, k, seed, fit, groups=GROUPS):
    held = []

    def predict_fake(model, crops):
        held.append(crops[:, 0, 0].astype(int).tolist())
        return np.zeros(len(crops))

    with opened(), mock.patch.object(stray_cnn, "_fit", fit), mock.patch.object(stray_cnn, "predict", predict_fake):
        stray_cnn.oof_stray(np.arange(20, dtype=np.float32)[:, None, None], y, groups, seed=seed, k=k, epochs=1)
    return held


RUNS = {"oof_mark_probs": run_mark_oof, "oof_stray": run_stray_oof}


class TestFoldsAndSeeds(unittest.TestCase):
    def test_fold_i_is_trained_with_seed_plus_i(self):
        for name, run in RUNS.items():
            seeds = []

            def fit(x, labels, third, fourth):
                seeds.append(third if name == "oof_stray" else fourth)
                return "fake"

            with self.subTest(name):
                run(Y, 3, 7, fit)
                self.assertEqual(seeds, [7, 8, 9])

    def test_same_folds_as_the_c45_oof(self):
        expected = [held.tolist() for _, held in decision._validate_group_folds(Y, GROUPS, 3, seed=7)]
        for name, run in RUNS.items():
            with self.subTest(name):
                self.assertEqual(run(Y, 3, 7, lambda *a: "fake"), expected)

    def test_folds_are_checked_before_any_fit(self):
        for name, run in RUNS.items():
            fit = mock.Mock(return_value="fake")
            with self.subTest(name), self.assertRaisesRegex(ValueError, "misses classes"):
                run(LONE, 2, 42, fit)
            fit.assert_not_called()

    def test_the_gate_refuses_before_any_fold(self):
        calls = {"oof_mark_probs": (train_cnn, lambda: train_cnn.oof_mark_probs(
                     np.zeros((20, 5, 1, 1)), np.zeros((20, 5)), k=2, groups=GROUPS, strat=Y)),
                 "oof_stray": (stray_cnn, lambda: stray_cnn.oof_stray(np.zeros((20, 1, 1)), Y, GROUPS, k=2, epochs=1))}
        for name, (module, call) in calls.items():
            with self.subTest(name), forbidden((module, "_validate_group_folds")), \
                    self.assertRaises(decision.PolicyNotApprovedError):
                call()

    def test_nan_group_ids_are_refused(self):
        names = GROUPS.tolist()
        numbers = np.arange(20) // 2
        for label, groups in (("float array", np.where(numbers == 3, np.nan, numbers)),
                              ("float32 array", np.where(numbers == 3, np.nan, numbers).astype(np.float32)),
                              ("object array", np.array(names[:-1] + [float("nan")], dtype=object)),
                              ("numpy float in object", np.array(names[:-1] + [np.float32("nan")], dtype=object)),
                              ("list", names[:-1] + [float("nan")])):
            with self.subTest(label):
                with self.assertRaisesRegex(ValueError, "group IDs"):
                    decision._validate_group_folds(Y, groups, 2)
                with opened(), mock.patch.object(decision, "C45Classifier") as c45, \
                        self.assertRaisesRegex(ValueError, "group IDs"):
                    decision.oof_c45(np.zeros((20, 1)), Y, groups, {"min_leaf": 3, "cf": 0.25}, k=2)
                c45.assert_not_called()
        self.assertEqual(len(decision._validate_group_folds(Y, numbers.astype(float), 2)), 2)    # đối chứng


def reachable_grid_search(**fakes):
    """grid_search bị tắt bằng câu raise đầu tiên. Bản sao trong test bỏ đúng câu đó để kiểm tra phần sau."""
    tree = ast.parse(inspect.getsource(decision.grid_search))
    body = tree.body[0].body
    body.remove(next(s for s in body if isinstance(s, ast.Raise)))
    space = dict(vars(decision), **fakes)
    exec(compile(tree, "grid_search", "exec"), space)
    return space["grid_search"]


class TestGridSearch(unittest.TestCase):
    def test_passes_the_seed_and_adds_the_mark_rule_to_extra(self):
        seen = {}
        proba = np.eye(5)[[0, 0, 0, 1]]
        p_marks = np.zeros((4, 5))
        p_marks[2, 0] = 0.9

        def oof(H, y, groups, hp, seed=None):
            seen["seed"] = seed
            return proba, np.full(4, 9)

        def select(y, pred, cc, cd, leaf_n=None, leaf_min_n=0, extra=None):
            seen["extra"] = np.asarray(extra).tolist()
            return {"oof": {}}

        search = reachable_grid_search(oof_c45=oof, select_tau=select)
        grid = {"grid_min_leaf": [3], "grid_cf": [0.25], "grid_leaf_min_n": [0]}
        for extra, expected in ((None, [True, True, False, False]), ([False, False, True, False],
                                                                      [True, True, True, False])):
            with self.subTest(extra=extra), opened():
                search(np.zeros((4, 1)), [0] * 4, [0] * 4, p_marks, grid=grid, extra=extra, seed=7)
                self.assertEqual(seen, {"seed": 7, "extra": expected})

    def test_stays_disabled(self):
        with opened(), self.assertRaises(decision.PolicyNotApprovedError):
            decision.grid_search(None, None, None, None, seed=7)


def marks(count, rows=1):
    p = np.zeros((rows, 5))
    p[:, :count] = 0.9
    return p


class TestMarkCountRule(unittest.TestCase):
    def test_only_valid_outside_one_to_three(self):
        for count in range(6):
            for label in range(5):
                with self.subTest(count=count, label=label):
                    self.assertEqual(decision.review_by_mark_count([label], marks(count)).tolist(),
                                     [label == 0 and count in (0, 4, 5)])
        # 0.5 chưa là dấu: còn 1 ô (không chờ duyệt); nếu tính cả 0.5 thì thành 4 ô (chờ duyệt)
        self.assertEqual(decision.review_by_mark_count([0], [[0.9, 0.5, 0.5, 0.5, 0.0]]).tolist(), [False])

    def test_docstring_keeps_the_legal_marker(self):
        for text in ("[Legal confirmation needed]", "A-008"):
            self.assertIn(text, decision.review_by_mark_count.__doc__)


class TestPipelineSeedAndRouting(PipelineCase):
    def run_main(self, count):
        self.stubs.update(predict_marks_ensemble=lambda m, C: marks(count, len(C)),
                          oof_mark_probs=lambda C, M, **k: (marks(count, len(M)), [train_cnn.MarkCNN()]),
                          # chỉ phiếu có dấu sai bị gắn cờ, để phiếu valid không bị cờ này che
                          oof_stray=lambda X, y, g, **k: (y.astype(float), [stray_cnn.StrayNet()]))
        with self.pipeline():
            main.main()
            run = predict.mf.latest_run_dir(self.results)
        out = {}
        for name in ("predictions.csv", "oof_predictions.csv"):
            with open(os.path.join(run, name), encoding="utf-8") as f:
                out[name] = list(csv.DictReader(f))
        return out

    def test_main_passes_its_seed_to_oof_c45_and_grid_search(self):
        seen = {}
        for name in ("oof_c45", "grid_search"):
            def spy(*args, fake=self.stubs[name], name=name, **kwargs):
                seen[name] = kwargs.get("seed")
                return fake(*args, **kwargs)
            self.stubs[name] = spy
        self.cfg["cache"] = dict(main.CFG["cache"], seed=7)
        self.run_main(1)
        self.assertEqual(seen, {"oof_c45": 7, "grid_search": 7})

    def test_valid_outside_one_to_three_marks_goes_to_review(self):
        for count in (0, 4):
            with self.subTest(count=count):
                out = self.run_main(count)
                te = [r["status"] for r in out["predictions.csv"] if r["pred"] == "valid"]
                tr = [r["pending"] for r in out["oof_predictions.csv"] if r["pred"] == "valid"]
                self.assertEqual((set(te), set(tr)), ({"PENDING_REVIEW"}, {"True"}))

    def test_one_mark_is_not_sent_to_review_by_the_rule(self):
        out = self.run_main(1)
        te = {r["status"] for r in out["predictions.csv"] if r["pred"] == "valid"}
        self.assertEqual(te, {"AUTO_CLASSIFIED"})
        self.assertIn("False", {r["pending"] for r in out["oof_predictions.csv"] if r["pred"] == "valid"})


class TestCacheFollowsTheFoldCode(PipelineCase):
    def recomputed(self, changed=None):
        """Ensemble nào được tính lại khi mã trong src/`changed` khác đi so với lần chạy trước."""
        real = main._file_sha256

        def sha(path):
            return "0" * 64 if changed and os.path.basename(path) == changed else real(path)

        with self.pipeline():
            main.main()
            self.calls.clear()
            with mock.patch.object(main, "_file_sha256", sha):
                main.main()
        return self.calls[:]

    def test_a_change_of_fold_or_training_code_drops_the_cache(self):
        for changed, expected in ((None, []), ("decision.py", ["mark", "stray"]), ("train_cnn.py", ["mark"]),
                                  ("stray_cnn.py", ["stray"])):
            with self.subTest(changed):
                self.assertEqual(self.recomputed(changed), expected)


class TestLoadCnnSize(unittest.TestCase):
    def test_network_is_built_with_the_configured_size(self):
        for size in (64, 224):
            with self.subTest(size), tempfile.TemporaryDirectory() as d, \
                    mock.patch.dict(train_cnn.CFG, {"preprocess": dict(train_cnn.CFG["preprocess"], img_size=size)}):
                path = os.path.join(d, "m.pt")
                train_cnn.torch.save(train_cnn.BallotCNN(5, size=size).state_dict(), path)
                self.assertEqual(train_cnn.load_cnn(path).classifier[1].in_features, 64 * (size // 8) ** 2)


class TestStrayInput(unittest.TestCase):
    def test_850_by_1200_is_unchanged(self):
        b = (np.random.default_rng(0).random((850, 1200)) > 0.999).astype(np.uint8)
        old = np.pad(b.astype(np.float32), ((0, 2), (0, 0))).reshape(213, 4, 300, 4).max(axis=(1, 3))
        out = stray_cnn.maxpool_input(b)
        self.assertEqual((out.shape, out.dtype, out.tobytes()), (old.shape, old.dtype, old.tobytes()))

    def test_other_sizes_are_padded_not_cut(self):
        for shape in ((851, 1202), (849, 1199), (5, 7)):
            b = np.zeros(shape, np.uint8)
            b[-1, -1] = 1
            with self.subTest(shape):
                out = stray_cnn.maxpool_input(b)
                self.assertEqual(out.shape, ((shape[0] + 3) // 4, (shape[1] + 3) // 4))
                self.assertEqual(out[-1, -1], 1.0)

    def test_load_inputs_refuses_another_size_by_row_number(self):
        with tempfile.TemporaryDirectory() as d:
            for name, shape in (("ok.png", (850, 1200)), ("bi_mat.png", (1200, 850)), ("bi_mat2.png", (851, 1200))):
                cv2.imwrite(os.path.join(d, name), np.full(shape, 255, np.uint8))
            self.assertEqual(stray_cnn.load_inputs(["ok.png"], d).shape, (1, 213, 300))     # đối chứng
            for name in ("bi_mat.png", "bi_mat2.png"):
                with self.subTest(name), self.assertRaisesRegex(ValueError, "dòng 2") as caught:
                    stray_cnn.load_inputs(["ok.png", name], d)
                self.assertNotIn("bi_mat", str(caught.exception))
                self.assertNotIn(d, str(caught.exception))


BOX = [10, 10, 40, 40]
ENTRY = {"boxes": [BOX] * 5, "left_band": BOX, "extra_zone": BOX}


class TestPredictLayout(PredictCase):
    def layout(self, content):
        path = os.path.join(self.dir, "layout.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content if isinstance(content, str) else json.dumps(content))
        return path

    def test_bad_layout_stops_before_any_model(self):
        name = "bi_mat.png"
        cases = {"not json": "{bi_mat", "too deep": "[" * 100000, "list": [ENTRY], "entry is a list": {name: []},
                 "no boxes": {name: {k: v for k, v in ENTRY.items() if k != "boxes"}},
                 "no left_band": {name: {k: v for k, v in ENTRY.items() if k != "left_band"}},
                 "no extra_zone": {name: {k: v for k, v in ENTRY.items() if k != "extra_zone"}},
                 "boxes not a list": {name: dict(ENTRY, boxes=5)},
                 "four boxes": {name: dict(ENTRY, boxes=[BOX] * 4)},
                 "six boxes": {name: dict(ENTRY, boxes=[BOX] * 6)},
                 "second entry bad": {"0.png": ENTRY, name: dict(ENTRY, boxes=[])}}
        for label, box in {"three numbers": [1, 2, 3], "text": [1, 2, "3", 4], "boolean": [False, 2, 3, 4],
                           "nan": [1, 2, float("nan"), 4], "infinity": [1, 2, float("inf"), 4],
                           "huge": [1, 2, 10 ** 400, 4], "x1 = x2": [3, 2, 3, 4], "y1 > y2": [1, 5, 3, 4],
                           "negative": [-1, 2, 3, 4], "too wide": [1, 2, 1201, 4], "too high": [1, 2, 3, 851],
                           "object": {"x1": 1, "x2": 2, "y1": 3, "y2": 4}}.items():
            cases[f"box {label}"] = {name: dict(ENTRY, boxes=[BOX] * 4 + [box])}
            cases[f"extra_zone {label}"] = {name: dict(ENTRY, extra_zone=box)}
        image = os.path.join(self.raw, "0.png")
        for label, content in cases.items():
            with self.subTest(label), self.assertRaises(SystemExit) as caught:
                self.run_cli(image, "--layout", self.layout(content))
            self.assertIsInstance(caught.exception.code, str)
            self.assertNotIn("bi_mat", caught.exception.code)
            self.load_models.assert_not_called()
        with self.assertRaises(SystemExit) as caught:
            self.run_cli(image, "--layout", os.path.join(self.dir, "khong_co.json"))
        self.assertIsInstance(caught.exception.code, str)

    def test_own_entry_needs_a_1200_by_850_image(self):
        small = os.path.join(self.dir, "bi_mat.png")
        cv2.imwrite(small, np.full((425, 600), 255, np.uint8))
        edge = {"boxes": [[0, 0, 1200, 850]] * 5, "left_band": [0.5, 0.5, 9.5, 9.5], "extra_zone": BOX}
        own = self.layout({"bi_mat.png": ENTRY, "0.png": edge})
        out = self.run_cli(small, "--layout", own, "--synthetic-debug-console")
        self.assertIn("LỖI: không đọc được ảnh", out)
        self.assertIn("--layout", out)
        self.assertNotIn("bi_mat", out)
        for label, argv in (("own entry, 1200 x 850", [os.path.join(self.raw, "0.png"), "--layout", own]),
                            ("no own entry", [small, "--layout", self.layout({"0.png": ENTRY})]),
                            ("no --layout", [small])):
            with self.subTest(label):
                self.assertIn("Nhãn kỹ thuật", self.run_cli(*argv, "--synthetic-debug-console"))


class TestPredictRouting(PredictCase):
    def test_predict_results_stay(self):
        c45 = mock.Mock(leaf_size=lambda H: np.array([100]), predict_proba=lambda H: np.eye(5)[[0]])
        th = {"tau_cnn": 0.0, "tau_c45": 0.0, "leaf_min_n": 0, "tau_stray": 2.0}
        for count in range(6):
            with self.subTest(count=count), \
                    mock.patch.multiple(predict, predict_marks_ensemble=lambda *a: marks(count),
                                        predict_ensemble=lambda *a: np.zeros(1)):
                r = predict.predict_one(os.path.join(self.raw, "0.png"), c45, (None, None), th, {})
                review = count in (0, 4, 5)
                self.assertEqual(r["status"], "PENDING_REVIEW" if review else "AUTO_CLASSIFIED")
                self.assertEqual("[Legal confirmation needed]" in r["reason"], review)


if __name__ == "__main__":
    unittest.main()
