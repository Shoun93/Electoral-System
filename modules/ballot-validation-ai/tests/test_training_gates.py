"""A04-G: training and OOF library functions fail closed. No real training or OOF: every fit is a fake,
data is synthetic, approval flags are opened in memory only."""
import contextlib
import os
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


class TestShippedConfigRefuses(unittest.TestCase):
    def test_t_oof_01_t_oof_05_direct_calls_refused(self):
        for name, (call, targets) in CASES.items():
            with self.subTest(name), forbidden(*targets), self.assertRaises(PolicyNotApprovedError):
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


if __name__ == "__main__":
    unittest.main()
