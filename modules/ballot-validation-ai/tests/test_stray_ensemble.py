import os
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import stray_cnn                                                             # noqa: E402

TAU = 0.12


class TestStrayEnsemble(unittest.TestCase):
    """The threshold is chosen on single-model scores, so the ensemble flag must be the models' majority vote."""

    def flags(self, per_model):
        scores = np.array(per_model, np.float32)                             # (models, ballots)
        with mock.patch.object(stray_cnn, "predict", lambda m, X: scores[m]):
            return (stray_cnn.predict_ensemble(range(len(scores)), None) >= TAU).tolist()

    def test_one_high_model_does_not_flag_the_ballot(self):
        self.assertEqual(self.flags([[0.01], [0.01], [0.01], [0.01], [0.99]]), [False])

    def test_flag_equals_majority_of_the_per_model_flags(self):
        scores = np.random.default_rng(0).random((5, 200)) ** 4
        self.assertEqual(self.flags(scores), ((scores.astype(np.float32) >= TAU).sum(axis=0) >= 3).tolist())


if __name__ == "__main__":
    unittest.main()
