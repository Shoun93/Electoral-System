import os
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import stray_cnn                                                             # noqa: E402

TAU = 0.12


class TestStrayEnsemble(unittest.TestCase):
    """The threshold is chosen on single-model scores, so a ballot is flagged when at least half the models flag it."""

    def flags(self, per_model):
        scores = np.array(per_model, np.float32)                             # (models, ballots)
        with mock.patch.object(stray_cnn, "predict", lambda m, X: scores[m]):
            return (stray_cnn.predict_ensemble(range(len(scores)), None) >= TAU).tolist()

    def test_one_high_model_does_not_flag_the_ballot(self):
        self.assertEqual(self.flags([[0.01], [0.01], [0.01], [0.01], [0.99]]), [False])

    def test_tie_flags_the_ballot(self):
        self.assertEqual(self.flags([[0.0], [0.0], [0.13], [0.13]]), [True])

    def test_flag_means_at_least_half_of_the_models_flag(self):
        rng = np.random.default_rng(0)
        for k in (1, 2, 4, 5):
            scores = (rng.random((k, 200)) * 2 * TAU).astype(np.float32)
            self.assertEqual(self.flags(scores), ((scores >= TAU).sum(axis=0) * 2 >= k).tolist(), k)

if __name__ == "__main__":
    unittest.main()
