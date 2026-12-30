"""WP-D2: nested group-aware selection. No real training or OOF: C4.5 and stage1 are recording fakes,
data is synthetic, approval flags are opened in memory only."""
import os
import sys
import unittest
from unittest import mock

import numpy as np

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src"), os.path.dirname(os.path.abspath(__file__))]

import decision                                                              # noqa: E402
from decision import PolicyNotApprovedError                                  # noqa: E402
from test_training_gates import FLAGS, closed, forbidden, opened                     # noqa: E402
from test_wiring import three                                                # noqa: E402

N = 120
Y = np.arange(N) // 2 % 5
GROUPS = np.array([f"g{i // 2}" for i in range(N)])
RNG = np.random.default_rng(0)
NOISY = np.where(RNG.random(N) < 0.2, (Y + 1) % 5, Y)          # what the fake classifier "sees"
# column 0 carries the row number, so every fake can record which rows it received
F = np.column_stack([np.arange(N), NOISY, RNG.random(N), np.zeros((N, 5))]).astype(float)
P = three(RNG.random((N, 5)))
FLAG = RNG.random((N, 2)) < 0.2                              # the image rule's (stray, spill) per row
GRID = {"grid_min_leaf": [3, 5], "grid_cf": [0.25], "grid_leaf_min_n": [0, 5]}
KW = dict(k_outer=3, k_inner=2, grid=GRID, seed=7)


class FakeC45:
    fits = []                                                   # rows of every "training"

    def __init__(self, max_depth, min_leaf, cf):
        self.min_leaf = min_leaf

    def fit(self, H, y, class_names=None):
        FakeC45.fits.append((H[:, 0].astype(int), np.array(y)))

    def predict_proba(self, H):
        conf = 0.4 + 0.6 * (H[:, 2] ** self.min_leaf)
        proba = np.repeat(((1 - conf) / 4)[:, None], 5, axis=1)
        proba[np.arange(len(H)), H[:, 1].astype(int)] = conf
        return proba

    def leaf_size(self, H):
        return (H[:, 0].astype(int) % 11)


def stage1_fake(calls):
    def stage1(train_idx, held_idx):
        calls.append((train_idx.copy(), held_idx.copy()))
        return P[train_idx], P[held_idx]
    return stage1


def run(y=Y, flag=FLAG, stage1=None, groups=GROUPS, config=None, **override):
    FakeC45.fits = []
    calls = []
    with opened(tau_step=0.25, **(config or {})), mock.patch.object(decision, "C45Classifier", FakeC45):
        out = decision.nested_group_oof(F, y, groups, flag, stage1 or stage1_fake(calls), **dict(KW, **override))
    return out, calls, list(FakeC45.fits)


class TestIsolation(unittest.TestCase):
    def test_group_sets_of_every_outer_and_inner_fold_are_disjoint(self):
        seen = []
        real = decision.oof_c45

        def spy(H, y, groups, hp, **kw):
            seen.append((H[:, 0].astype(int), kw.get("splits"), len(FakeC45.fits)))
            out = real(H, y, groups, hp, **kw)
            seen[-1] += (FakeC45.fits[seen[-1][2]:],)
            return out

        with mock.patch.object(decision, "oof_c45", spy):
            out, calls, _ = run()
        self.assertEqual(len(calls), 3)
        self.assertEqual(sorted(np.concatenate([h for _, h in calls]).tolist()), list(range(N)))
        fold = -1
        searched = set()
        for rows, splits, _, fits in seen:
            if splits is None:                                  # inner search: the next outer fold
                train = next(i for i, (tr, _) in enumerate(calls) if np.array_equal(np.sort(tr), np.sort(rows)))
                searched.add(train)
                held = set(GROUPS[calls[train][1]])
                self.assertEqual(len(fits), 2)                  # k_inner
                for fit_rows, _ in fits:
                    self.assertFalse(set(GROUPS[fit_rows]) & held)
                    self.assertFalse(set(GROUPS[fit_rows]) & set(GROUPS[np.setdiff1d(rows, fit_rows)]))
            else:                                               # outer fit
                fold += 1
                (fit_rows, _), = fits
                self.assertEqual(sorted(fit_rows), sorted(calls[fold][0]))
                self.assertFalse(set(GROUPS[fit_rows]) & set(GROUPS[calls[fold][1]]))
        self.assertEqual((fold, searched), (2, {0, 1, 2}))
        for tr, held in calls:
            self.assertFalse(set(GROUPS[tr]) & set(GROUPS[held]))
            self.assertEqual(len(tr) + len(held), N)

    def test_held_labels_change_no_choice_and_no_prediction_of_their_fold(self):
        base, calls, fits = run()
        outer = decision._validate_group_folds(Y, GROUPS, 3, seed=7)
        real = decision._validate_group_folds
        for number, (_, held) in enumerate(outer):
            y, flag = Y.copy(), FLAG.copy()
            y[held], flag[held] = (y[held] + 1) % 5, ~flag[held]      # the flag routes its row, it chooses nothing
            # the outer split is stratified by y, so it is held fixed: only selection and fit are under test
            fixed = lambda yy, g, k, seed=42: outer if len(yy) == N else real(yy, g, k, seed=seed)
            with self.subTest(fold=number), mock.patch.object(decision, "_validate_group_folds", fixed):
                out, _, _ = run(y=y, flag=flag)
                self.assertEqual(out["folds"][number], base["folds"][number])
                np.testing.assert_array_equal(out["pred"][held], base["pred"][held])
                np.testing.assert_array_equal(out["pending"][held][flag[held, 0]], True)
                both = ~flag[held].any(1) & ~FLAG[held].any(1)
                np.testing.assert_array_equal(out["pending"][held][both], base["pending"][held][both])

    def test_result_routing_report_and_determinism(self):
        out, calls, _ = run()
        again, _, _ = run()
        np.testing.assert_array_equal(out["pred"], again["pred"])
        np.testing.assert_array_equal(out["pending"], again["pending"])
        self.assertEqual((out["folds"], out["report"]), (again["folds"], again["report"]))
        self.assertEqual(out["report"]["n"], N)
        np.testing.assert_array_equal(out["pred"], NOISY)
        for chosen, (tr, held) in zip(out["folds"], calls):
            self.assertFalse({"recall_target", "tau_stray"} & set(chosen))
            fake = FakeC45(6, chosen["min_leaf"], 0.25)
            cc, cd = decision.confidences(P[held], fake.predict_proba(F[held]))
            expected = decision.is_pending(
                cc, cd, chosen["tau_cnn"], chosen["tau_c45"], leaf_n=fake.leaf_size(F[held]),
                leaf_min_n=chosen["leaf_min_n"],
                extra=decision.review_flags(NOISY[held], P[held], FLAG[held]))
            np.testing.assert_array_equal(out["pending"][held], expected)


    def test_the_flag_of_a_held_row_sends_it_to_review(self):
        none, _, _ = run(flag=np.zeros((N, 2), int))
        every, _, _ = run(flag=np.ones((N, 2)))                       # 0/1 as int or float is a flag too
        self.assertTrue(every["pending"].all())
        self.assertFalse(none["pending"].all())
        out, calls, _ = run()
        for _, held in calls:
            self.assertTrue(out["pending"][held][FLAG[held, 0]].all())
            self.assertTrue(out["pending"][held][FLAG[held, 1] & (out["pred"][held] == 0)].all())

    def test_the_inner_search_of_a_fold_gets_the_flags_of_its_training_rows(self):
        with mock.patch.object(decision, "_search_grid", wraps=decision._search_grid) as search:
            _, calls, _ = run()
        self.assertEqual(len(search.call_args_list), len(calls))
        for call, (train, _) in zip(search.call_args_list, calls):
            self.assertTrue(FLAG[train].any())
            np.testing.assert_array_equal(call.args[5], FLAG[train])

    def test_the_seed_reaches_every_fold_maker(self):
        seeds = []
        real = decision.oof_c45

        def spy(*args, **kw):
            if kw.get("splits") is None:
                seeds.append(kw.get("seed"))
            return real(*args, **kw)

        with mock.patch.object(decision, "oof_c45", spy):
            run()
        self.assertEqual(set(seeds), {7})

    def test_pooled_report_says_its_bound_is_not_valid_here(self):
        note = run()[0]["report"]["selective_risk_cp_upper_note"]
        for words in ("independent rows", "one fixed model", "not a valid bound"):
            self.assertIn(words, note)


class TestThreeClassBoxes(unittest.TestCase):
    PROBA = np.array([[0.6, 0.4, 0, 0, 0]])

    def test_confidence_is_the_least_sure_box(self):
        p = np.tile([0.05, 0.9, 0.05], (1, 5, 1))
        p[0, 3] = [0.3, 0.45, 0.25]
        cnn, c45 = decision.confidences(p, self.PROBA)
        self.assertEqual((cnn.tolist(), c45.tolist()), ([0.45], [0.6]))

    def test_confidence_refuses_bad_box_probabilities(self):
        good = np.tile([0.2, 0.3, 0.5], (1, 5, 1))
        cases = {"2-D": good[..., 0], "two classes": good[..., :2], "four boxes": good[:, :4],
                 "rows": np.tile(good, (2, 1, 1)), "sum": good * 0.9, "range": good + [0.9, -0.9, 0],
                 "nan": good * np.nan}
        for name, bad in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                decision.confidences(bad, self.PROBA)

    def test_a_strike_still_counts_as_a_mark(self):
        strikes = np.tile([0.1, 0.0, 0.9], (1, 5, 1))
        self.assertEqual(decision.review_by_mark_count([0], strikes).tolist(), [True])
        strikes[0, 3:] = [1, 0, 0]
        self.assertEqual(decision.review_by_mark_count([0], strikes).tolist(), [False])

    def test_review_flags_truth_table(self):
        one_mark, none = three([[0.9, 0, 0, 0, 0]]), three(np.zeros((1, 5)))
        for pred in range(5):
            for p, counted in ((one_mark, False), (none, pred == 0)):
                for stray in (False, True):
                    for spill in (False, True):
                        with self.subTest(pred=pred, counted=counted, stray=stray, spill=spill):
                            out = decision.review_flags([pred], p, [[stray, spill]])
                            self.assertEqual(out.tolist(), [stray or counted or (pred == 0 and spill)])


class TestRefusals(unittest.TestCase):
    def refused(self, error, **kwargs):
        def stage1(tr, held):
            raise AssertionError("stage1 reached")
        with self.assertRaises(error):
            run(stage1=stage1, **kwargs)
        self.assertEqual(FakeC45.fits, [])

    def test_each_closed_flag_refuses_before_any_work(self):
        for flag in FLAGS:
            with self.subTest(flag), forbidden((decision, "_validate_group_folds"), (decision, "_as_1d")):
                self.refused(PolicyNotApprovedError, config={flag: False})
        with closed(), forbidden((decision, "_as_1d")), self.assertRaises(PolicyNotApprovedError):
            decision.nested_group_oof(F, Y, GROUPS, FLAG, None)          # all flags closed

    def test_missing_policy_values_refused(self):
        for key in ("invalid_labels", "nfr10_target", "coverage_min", "selective_risk_max"):
            with self.subTest(key):
                self.refused(PolicyNotApprovedError, config={key: None})

    def test_bad_data_refused_before_stage1(self):
        rare = Y.copy()
        rare[rare == 4] = 0
        rare[:2] = 4                                             # class 4 lives in one group only
        cases = {"groups missing": dict(groups=None), "blank group": dict(groups=[""] + list(GROUPS[1:])),
                 "too few outer groups": dict(k_outer=61), "too few inner groups": dict(k_inner=50),
                 "class absent": dict(y=np.where(Y == 4, 0, Y)), "class missing in training": dict(y=rare),
                 "flag too short": dict(flag=FLAG[:-1]), "flag 1-D": dict(flag=FLAG[:, 0]),
                 "flag not 0/1": dict(flag=np.where(FLAG, 2, 0)), "flag score": dict(flag=FLAG * 0.5),
                 "flag nan": dict(flag=np.where(FLAG, np.nan, 0)), "flag text": dict(flag=FLAG.astype(str))}
        cases.update({f"empty {key}": dict(grid=dict(GRID, **{key: []})) for key in GRID})
        for name, kwargs in cases.items():
            with self.subTest(name):
                self.refused(ValueError, **kwargs)

    def test_stage1_output_is_checked(self):
        good = lambda tr, held: [P[tr], P[held]]
        for position in range(2):
            for name, change in (("rows", lambda a: a[:-1]), ("nan", lambda a: np.full_like(a, np.nan)),
                                 ("range", lambda a: a + 2), ("box sum", lambda a: a * 0.9)):
                def stage1(tr, held):
                    values = good(tr, held)
                    values[position] = change(values[position])
                    return values
                with self.subTest(position=position, name=name), self.assertRaisesRegex(ValueError, "stage1"):
                    run(stage1=stage1)


class TestExplicitSplits(unittest.TestCase):
    H = np.column_stack([np.arange(8), np.arange(8) % 5, np.zeros(8)])
    G = np.array([f"g{i // 2}" for i in range(8)])

    def call(self, splits, **kw):
        FakeC45.fits = []
        with opened(), mock.patch.object(decision, "C45Classifier", FakeC45):
            return decision.oof_c45(self.H, np.arange(8) % 5, self.G, {"min_leaf": 3, "cf": 0.25},
                                    splits=splits, **kw)

    def test_only_held_rows_get_a_value(self):
        proba, leaf = self.call([(np.arange(6), np.arange(6, 8))])
        self.assertTrue(np.isnan(proba[:6]).all() and np.isfinite(proba[6:]).all())
        self.assertEqual(leaf.tolist(), [-1] * 6 + [6, 7])

    def test_bad_split_refused_before_any_fit(self):
        good = (np.arange(4), np.arange(4, 6))
        for name, splits in (("group leak", [good, ([0, 1, 2], [3])]), ("empty", []),
                             ("empty part", [([0, 1], np.array([], int))]), ("negative", [([0, 1], [-1])]),
                             ("out of range", [([0, 1], [8])]), ("boolean", [(np.arange(8) < 4, np.arange(8) >= 4)]),
                             ("held twice", [good, good])):
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    self.call(splits)
                self.assertEqual(FakeC45.fits, [])
        with self.assertRaises(ValueError):
            self.call([good], k=2)


if __name__ == "__main__":
    unittest.main()
