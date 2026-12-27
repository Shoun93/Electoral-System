"""A04-G: training and OOF library functions fail closed. No real training or OOF: every fit is a fake,
data is synthetic, approval flags are opened in memory only."""
import ast
import contextlib
import os
import pathlib
import sys
import unittest
from unittest import mock

import numpy as np

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src")]

import baselines                                                             # noqa: E402
import decision                                                              # noqa: E402
import main                                                                  # noqa: E402
import stray_cnn                                                             # noqa: E402
import train_c45                                                             # noqa: E402
import train_cnn                                                             # noqa: E402
from decision import PolicyNotApprovedError                                  # noqa: E402

FLAGS = ("acceptance_policy_approved", "oof_selection_authorized", "nested_oof_selection_implemented")


def opened(**override):
    """Approved policy with all three flags open, in memory only."""
    d = dict(decision.CFG["decision"], invalid_labels=[1, 2, 3, 4], nfr10_target=0.9, coverage_min=0.1,
             **dict.fromkeys(FLAGS, True))
    d.update(override)
    return mock.patch.dict(decision.CFG, {"decision": d})


def closed():
    """All three flags shut, in memory only: the gate tests must not depend on what config.yaml ships."""
    return opened(**dict.fromkeys(FLAGS, False))


@contextlib.contextmanager
def forbidden(*targets):
    """Replace every (object, name) with a mock and assert that none was called."""
    patches = [mock.patch.object(obj, name) for obj, name in targets]
    mocks = [p.start() for p in patches]
    try:
        yield
    finally:
        for p in patches:
            p.stop()
        called = [name for (_, name), m in zip(targets, mocks) if m.mock_calls]
        if called:
            raise AssertionError(f"called: {called}")


# Arrays are built here, before any patch: np.zeros is itself one of the forbidden targets.
F, Y = np.zeros((10, 8)), np.arange(10) % 5
X, C, M = np.zeros((10, 8, 8), np.float32), np.zeros((10, 5, 4, 4)), np.zeros((10, 5))
S = np.zeros((10, 4, 4), np.float32)
MARK_REAL = ((train_cnn, "MarkCNN"), (train_cnn.torch.optim, "Adam"), (train_cnn.torch, "manual_seed"))
CASES = {
    "train_cnn": (lambda: train_cnn.train_cnn(X, Y, X, Y),
                  ((train_cnn, "BallotCNN"), (train_cnn.torch.optim, "Adam"), (train_cnn.torch, "manual_seed"),
                   (train_cnn.torch, "save"), (train_cnn.os, "makedirs"))),
    "oof_mark_probs": (lambda: train_cnn.oof_mark_probs(C, M, groups=Y, strat=Y, k=2),
                       MARK_REAL + ((train_cnn, "_fit_mark_cnn"), (train_cnn, "predict_marks"),
                                    (train_cnn.np, "zeros"))),
    "oof_stray": (lambda: stray_cnn.oof_stray(S, Y % 2, Y, k=2, epochs=1),
                  ((stray_cnn, "_fit"), (stray_cnn, "predict"), (stray_cnn, "StrayNet"), (stray_cnn.np, "zeros"))),
    "train_c45": (lambda: train_c45.train_c45(F, Y, F, Y, save=False),
                  ((train_c45, "C45Classifier"), (train_c45.json, "dump"))),
    "oof_c45": (lambda: decision.oof_c45(F, Y, Y, {"min_leaf": 3, "cf": 0.25}, k=2),
                ((decision, "C45Classifier"), (decision, "_validate_group_folds"), (decision.np, "zeros"))),
    "train_baselines": (lambda: baselines.train_baselines(F, Y),
                        ((baselines, "DummyClassifier"), (baselines, "GaussianNB"),
                         (baselines, "KNeighborsClassifier"), (baselines, "StandardScaler"),
                         (baselines, "make_pipeline"))),
}


class TestClosedFlagsRefuse(unittest.TestCase):
    def test_t_oof_01_t_oof_05_direct_calls_refused(self):
        for name, (call, targets) in CASES.items():
            with self.subTest(name), closed(), forbidden(*targets), self.assertRaises(PolicyNotApprovedError):
                call()


class TestEachFlagBlocks(unittest.TestCase):
    def test_t_oof_04_one_closed_flag_blocks_both_gates(self):
        for flag in FLAGS:
            for gate in (main._require_pipeline_authorization, decision._require_oof_authorized):
                with self.subTest(flag=flag, gate=gate.__name__), opened(**{flag: False}), \
                        self.assertRaises(PolicyNotApprovedError):
                    gate()

    def test_t_oof_04_all_open_passes_both_gates(self):
        with opened():
            main._require_pipeline_authorization()
            decision._require_oof_authorized()


class TestOofWithFakes(unittest.TestCase):
    """Sample i carries the value i, so the fakes can record which samples each side received."""
    GROUPS = np.array([f"g{i // 2}" for i in range(20)])
    Y = np.arange(20) // 2 % 2

    def check_splits(self, trained, held, k):
        self.assertEqual((len(trained), len(held)), (k, k))
        for tr, va in zip(trained, held):
            self.assertFalse(set(self.GROUPS[tr]) & set(self.GROUPS[va]))
        self.assertEqual(sorted(i for va in held for i in va), list(range(20)))

    def test_t_oof_02_missing_groups_refused(self):
        C, M = np.zeros((20, 5, 1, 1)), np.zeros((20, 5))
        with opened(), forbidden((train_cnn, "_fit_mark_cnn"), (train_cnn, "predict_marks"), *MARK_REAL), \
                self.assertRaisesRegex(ValueError, "requires groups"):
            train_cnn.oof_mark_probs(C, M, k=2, groups=None)

    def test_t_oof_02_oof_mark_probs_splits_by_group(self):
        C = np.broadcast_to(np.arange(20.0)[:, None, None, None], (20, 5, 1, 1))
        trained, held = [], []

        def fit(crops, labels, hp, seed):
            trained.append(np.unique(crops).astype(int).tolist())
            return "fake"

        def predict(model, crops):
            held.append(crops[:, 0, 0, 0].astype(int).tolist())
            return np.zeros((len(crops), 5))

        with opened(), forbidden(*MARK_REAL), mock.patch.object(train_cnn, "_fit_mark_cnn", fit), \
                mock.patch.object(train_cnn, "predict_marks", predict):
            _, models = train_cnn.oof_mark_probs(C, np.zeros((20, 5)), k=2, groups=self.GROUPS, strat=self.Y,
                                                 return_models=True)
        self.assertEqual(models, ["fake", "fake"])
        self.check_splits(trained, held, 2)

    def test_t_oof_02_oof_stray_splits_by_group(self):
        X = np.arange(20, dtype=np.float32)[:, None, None]
        trained, held = [], []

        def fit(crops, labels, seed, epochs):
            trained.append(crops[:, 0, 0].astype(int).tolist())
            return "fake"

        def predict(model, crops):
            held.append(crops[:, 0, 0].astype(int).tolist())
            return np.zeros(len(crops))

        with opened(), forbidden((stray_cnn, "StrayNet"), (stray_cnn.torch.optim, "Adam")), \
                mock.patch.object(stray_cnn, "_fit", fit), mock.patch.object(stray_cnn, "predict", predict):
            _, models = stray_cnn.oof_stray(X, self.Y, self.GROUPS, k=2, epochs=1)
        self.assertEqual(models, ["fake", "fake"])
        self.check_splits(trained, held, 2)


class TestBooleanPolicyNumbers(unittest.TestCase):
    """WP-03: a boolean is not a policy number. All values are synthetic test values, not a policy proposal."""
    NUMBERS = ("nfr10_target", "coverage_min", "selective_risk_max")
    PROPER = {"nfr10_target": 0.5, "coverage_min": 0.5, "selective_risk_max": 0.5, "invalid_labels": [1, 2]}
    BOOLEAN_NUMBERS = [(key, value) for key in NUMBERS for value in (True, False)]
    BOOLEAN_LABELS = [("invalid_labels", labels) for value in (True, False)
                      for labels in ([value], [value, 2, 3], [2, value, 3], [2, 3, value])]

    def test_boolean_number_is_not_approved(self):
        for key, value in self.BOOLEAN_NUMBERS:
            with self.subTest(key=key, value=value), opened(**dict(self.PROPER, **{key: value})):
                self.assertFalse(decision._approved_acceptance_policy())

    def test_boolean_invalid_label_is_not_approved(self):
        for key, value in self.BOOLEAN_LABELS:
            with self.subTest(value=value), opened(**dict(self.PROPER, **{key: value})):
                self.assertFalse(decision._approved_acceptance_policy())

    def test_proper_numbers_stay_approved(self):
        for key in self.NUMBERS:
            for value in (0, 1, 0.5):
                with self.subTest(key=key, value=value), opened(**dict(self.PROPER, **{key: value})):
                    self.assertTrue(decision._approved_acceptance_policy())
        for labels in ([1], [1, 2, 3, 4], [4, 1]):
            with self.subTest(labels=labels), opened(**dict(self.PROPER, invalid_labels=labels)):
                self.assertTrue(decision._approved_acceptance_policy())

    def test_boolean_blocks_the_oof_gate_with_the_other_flags_open(self):
        for key, value in self.BOOLEAN_NUMBERS + self.BOOLEAN_LABELS:
            with self.subTest(key=key, value=value), opened(**dict(self.PROPER, **{key: value})), \
                    self.assertRaises(PolicyNotApprovedError):
                decision._require_oof_authorized()


MISSING = object()
APPROVED = dict(decision.CFG["decision"], **dict.fromkeys(FLAGS, True), invalid_labels=[1, 2, 3, 4],
                nfr10_target=0.9, coverage_min=0.1)                          # test values only
UNAPPROVED = [("all flags closed", dict.fromkeys(FLAGS, False))]
UNAPPROVED += [(f, {f: v}) for f in FLAGS for v in (MISSING, False, None, "false", "true", 1)]
UNAPPROVED += [(k, {k: v}) for k, bad in (("nfr10_target", 1.5), ("coverage_min", -0.1), ("selective_risk_max", 2))
               for v in (MISSING, None, bad)]
UNAPPROVED += [("invalid_labels", {"invalid_labels": v}) for v in (MISSING, None, [], [0], [9])]

# entry point: (module, call, operations to stop, in code order; the first one is where a valid approval leads)
TRAINING = {
    "train_cnn": (train_cnn, lambda: train_cnn.train_cnn(X, Y, X, Y),
                  ((train_cnn.torch, "manual_seed"), (train_cnn, "BallotCNN"), (train_cnn.torch.optim, "Adam"),
                   (train_cnn.os, "makedirs"), (train_cnn.torch.Tensor, "backward"), (train_cnn.torch, "save"))),
    "train_c45": (train_c45, lambda: train_c45.train_c45(F, Y, F, Y, model_dir="not-written"),
                  ((train_c45, "C45Classifier"), (train_c45.os, "makedirs"), (train_c45.json, "dump"))),
    "train_baselines": (baselines, lambda: baselines.train_baselines(F, Y),
                        ((baselines, "DummyClassifier"), (baselines, "GaussianNB"), (baselines, "StandardScaler"),
                         (baselines, "KNeighborsClassifier"), (baselines, "make_pipeline"))),
}


class Reached(BaseException):
    """A stopped operation was reached. Not an Exception, so `except Exception` cannot hide it."""


@contextlib.contextmanager
def approval(change):
    """Replace the decision block in memory only. None keeps it as shipped."""
    if change is None:
        d = dict(decision.CFG["decision"])
    else:
        d = {k: v for k, v in dict(APPROVED, **change).items() if v is not MISSING}
    with mock.patch.dict(decision.CFG, {"decision": d}):
        yield d


@contextlib.contextmanager
def stops(targets):
    with contextlib.ExitStack() as stack:
        for obj, name in targets:
            stack.enter_context(mock.patch.object(obj, name, mock.Mock(side_effect=Reached(name))))
        yield


class TestTrainingGate(unittest.TestCase):
    """Only the refusals in the r1 and r3 tests prove that training is blocked."""

    def assert_refused_by_the_gate(self, entry, call):
        try:                                        # assertRaises would drop the traceback
            call()
        except PolicyNotApprovedError as error:
            tb, codes = error.__traceback__, []
            while tb:
                codes.append(tb.tb_frame.f_code)
                tb = tb.tb_next
        else:
            self.fail("not refused")
        # raised by the real gate, which the entry point itself called
        self.assertEqual(codes[-2:], [entry.__code__, decision._require_oof_authorized.__code__])

    def test_r1_every_unapproved_state_is_refused_by_the_real_gate(self):
        self.assertEqual(len(UNAPPROVED), 33)       # so that no state can disappear unnoticed
        for name, (module, call, targets) in TRAINING.items():
            for label, change in UNAPPROVED:
                with self.subTest(name, state=label, change=change), approval(change), stops(targets):
                    self.assert_refused_by_the_gate(getattr(module, name), call)

    def test_r2_valid_approval_reaches_the_first_training_operation(self):
        # A control only, not proof of blocking.
        for name, (_, call, targets) in TRAINING.items():
            with self.subTest(name), approval({}), stops(targets):
                with self.assertRaises(Reached) as caught:
                    call()
                self.assertEqual(caught.exception.args, (targets[0][1],))

    def test_r3_withdrawn_approval_is_refused_at_the_next_call(self):
        for name, (module, call, targets) in TRAINING.items():
            for flag in FLAGS:
                with self.subTest(name, withdrawn=flag), approval({}) as d, stops(targets):
                    with self.assertRaises(Reached) as caught:      # set-up, not proof of blocking
                        call()
                    self.assertEqual(caught.exception.args, (targets[0][1],))
                    d[flag] = False
                    self.assert_refused_by_the_gate(getattr(module, name), call)

    def test_r4_the_pipeline_calls_the_gated_functions(self):
        # Not proof of blocking: it only ties the pipeline to the functions that r1 calls.
        for name, (module, _, _) in TRAINING.items():
            with self.subTest(name):
                self.assertIs(getattr(main, name), getattr(module, name))

    def test_r5_training_operations_exist_only_behind_the_gate(self):
        # A static search for new paths, not proof of blocking. A new legitimate use must be listed here by a person.
        operations = {"fit", "partial_fit", "fit_transform", "fit_predict", "cross_val_predict", "cross_val_score",
                      "cross_validate", "learning_curve", "validation_curve", "permutation_test_score",
                      "backward", "optim", "_fit", "_fit_mark_cnn"}
        gate = "_require_oof_authorized"
        src = "modules/ballot-validation-ai/src/"
        gated = {src + p for p in ("train_cnn.py:train_cnn", "train_cnn.py:oof_mark_probs", "train_c45.py:train_c45",
                                   "baselines.py:train_baselines", "decision.py:oof_c45", "stray_cnn.py:oof_stray")}
        helpers = {src + "train_cnn.py:_fit_mark_cnn", src + "stray_cnn.py:_fit"}   # accepted without a gate
        found, not_first, replaced = set(), [], []
        root = pathlib.Path(__file__).resolve().parents[3]
        for path in sorted(root.rglob("*.py")):
            file = path.relative_to(root)
            if file.parts[:3] == ("modules", "ballot-validation-ai", "tests") \
                    or {"venv", ".venv", ".git", "site-packages"} & set(file.parts):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            owner = dict.fromkeys(ast.walk(tree), f"{file.as_posix()}:<module>")
            for top in tree.body:
                if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    place = f"{file.as_posix()}:{top.name}"
                    for statement in top.body:      # decorators and default values run at import: not part of it
                        owner.update(dict.fromkeys(ast.walk(statement), place))
                    if place in gated:
                        first = next(s for s in top.body
                                     if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)))
                        if ast.unparse(first) != gate + "()":
                            not_first.append(place)
            allowed = set()                         # the only places where the gate's name may stand
            for node in ast.walk(tree):             # parents come before their children
                used = {getattr(node, "attr", None), getattr(node, "id", None)}
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    used.add(node.value)            # getattr(model, "fit")
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    used |= {p for a in node.names for p in a.name.split(".")}
                    used |= set((getattr(node, "module", "") or "").split("."))
                if used & operations:
                    found.add(owner[node])
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    allowed.add(node.func)
                if isinstance(node, ast.ImportFrom) and (node.module, node.level) == ("decision", 0):
                    allowed.update(a for a in node.names if a.asname is None)
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and file.as_posix() == src + "decision.py":
                    allowed.add(node)
                names = [value for _, value in ast.iter_fields(node)]       # every way to write or bind a name
                if isinstance(node, (ast.Global, ast.Nonlocal)):
                    names += node.names
                if gate in names and node not in allowed:
                    replaced.append(owner[node])
        self.assertEqual(found, gated | helpers)
        self.assertEqual(not_first, [])
        self.assertEqual(replaced, [])


if __name__ == "__main__":
    unittest.main()
