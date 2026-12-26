"""WP-H: tools/paper/plot_results.py — phần đọc và kiểm tra file, không cần matplotlib. Số liệu giả."""
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(MODULE, "src"), os.path.join(MODULE, "..", "..", "tools", "paper")]

import ablation                                                              # noqa: E402
import plot_results                                                          # noqa: E402
from privacy import EVALUATION_LABEL                                         # noqa: E402


def report():
    y = np.arange(30) % 5
    return ablation.compare(y, np.arange(30) // 2, {"c45_manual": y, "hybrid": (y + (np.arange(30) % 7 == 0)) % 5},
                            "TRAIN_NESTED_OUTER_OOF", reference="c45_manual", n_boot=20)


HISTORY = {"evaluation_label": EVALUATION_LABEL, "partition_role": "VALIDATION", "units": 128,
           "epochs": [{"epoch": e, "train_loss": 1.0 / e, "val_accuracy": 0.5, "dead_unit_share": 0.1} for e in (1, 2)]}


def phase(committed):
    latency = 10.0 if committed else None
    return {"submitted": 10, "committed": committed, "failed": {"endorse:UNAVAILABLE": 10 - committed},
            "tps": 5.0 if committed else 0, "latencyMs": {"total": {"p50": latency, "p95": latency, "p99": latency}}}


BENCHMARK = {"settings": {"sizes": [10]}, "environment": {"channel": {"consensusType": "etcdraft"}},
             "runs": [{"batchSize": 10, "repetition": r, "setsSkipped": 0,
                       "phases": {"RecordBallot": phase(c)}} for r, c in ((1, 9), (2, 0))]}


class TestReaders(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def load(self, kind, value):
        path = os.path.join(self.dir, "in.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(value if isinstance(value, str) else json.dumps(value))
        return plot_results.load(kind, path)

    def test_label_is_the_one_of_the_pipeline(self):
        self.assertEqual(plot_results.LABEL, EVALUATION_LABEL)

    def test_files_of_the_producers_are_accepted(self):
        for kind, value in (("report", report()), ("history", HISTORY), ("benchmark", BENCHMARK)):
            with self.subTest(kind):
                self.assertEqual(self.load(kind, value), json.loads(json.dumps(value)))

    def refused(self, kind, good, edits):
        for name, edit in edits.items():
            value = json.loads(json.dumps(good))
            edit(value)
            with self.subTest(kind=kind, name=name), self.assertRaises(ValueError):
                self.load(kind, value)

    def test_other_label_wrong_structure_and_nan_are_refused(self):
        label = lambda v: v.update(evaluation_label="real election")
        self.refused("report", report(), {
            "label": label, "no label": lambda v: v.pop("evaluation_label"),
            "role": lambda v: v.update(partition_role=" "), "no model": lambda v: v.update(models={}),
            "value": lambda v: v["models"]["hybrid"]["accuracy"].update(value="0.9"),
            "interval": lambda v: v["models"]["hybrid"]["macro_f1"].update(interval=[0.1]),
            "nan": lambda v: v["models"]["hybrid"]["accuracy"].update(value=float("nan")),
            "matrix": lambda v: v["models"]["hybrid"].update(confusion_matrix=[[1]])})
        self.refused("history", HISTORY, {
            "label": label, "no label": lambda v: v.pop("evaluation_label"), "no epoch": lambda v: v.update(epochs=[]),
            "nan loss": lambda v: v["epochs"][0].update(train_loss=float("nan")),
            "share": lambda v: v["epochs"][0].update(dead_unit_share=1.5),
            "missing": lambda v: v["epochs"][1].pop("dead_unit_share")})
        self.refused("benchmark", BENCHMARK, {
            "label": label, "not raft": lambda v: v["environment"]["channel"].update(consensusType="BFT"),
            "no channel": lambda v: v["environment"].pop("channel"), "no runs": lambda v: v.update(runs=[]),
            "no phase": lambda v: v["runs"][0].update(phases={}),
            "no failures field": lambda v: v["runs"][0]["phases"]["RecordBallot"].pop("failed"),
            "latency lost": lambda v: v["runs"][0]["phases"]["RecordBallot"]["latencyMs"]["total"].update(p95=None)})
        for kind in ("report", "history", "benchmark"):
            with self.subTest(kind), self.assertRaises(ValueError):
                self.load(kind, '{"a": Infinity}')

    def test_nan_in_a_field_that_no_figure_reads_is_refused_too(self):
        with self.assertRaisesRegex(ValueError, "NaN"):
            self.load("history", dict(HISTORY, extra=float("nan")))

    def test_output_folder_is_new_and_outside_git(self):
        plot_results.check_out(os.path.join(self.dir, "new"))
        with self.assertRaises(ValueError):
            plot_results.check_out(self.dir)                                 # có sẵn
        os.mkdir(os.path.join(self.dir, ".git"))
        with self.assertRaises(ValueError):
            plot_results.check_out(os.path.join(self.dir, "new"))

    def test_importing_and_checking_do_not_load_matplotlib(self):
        code = "import sys; sys.modules['matplotlib'] = None; sys.path.insert(0, sys.argv[1]); import plot_results"
        done = subprocess.run([sys.executable, "-c", code, os.path.dirname(plot_results.__file__)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        with mock.patch.dict(sys.modules, {"matplotlib": None, "matplotlib.pyplot": None}):
            self.load("history", HISTORY)
            path = os.path.join(self.dir, "in.json")
            with self.assertRaises(ImportError):                             # chỉ lúc vẽ mới cần
                plot_results.main(["history", path, "--out", os.path.join(self.dir, "figures")])
        self.assertFalse(os.path.exists(os.path.join(self.dir, "figures")))


if __name__ == "__main__":
    unittest.main()
