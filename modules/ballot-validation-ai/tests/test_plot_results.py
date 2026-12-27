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
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        with mock.patch.dict(sys.modules, {"matplotlib": None, "matplotlib.pyplot": None}):
            self.load("history", HISTORY)
            path = os.path.join(self.dir, "in.json")
            with self.assertRaises(ImportError):                             # chỉ lúc vẽ mới cần
                plot_results.main(["history", path, "--out", os.path.join(self.dir, "figures")])
        self.assertFalse(os.path.exists(os.path.join(self.dir, "figures")))


class TestRefusedBeforeDrawing(unittest.TestCase):
    setUp, load, refused = TestReaders.setUp, TestReaders.load, TestReaders.refused

    def test_what_cannot_be_drawn_is_refused_by_the_reader(self):
        self.refused("report", report(), {
            "reversed interval": lambda v: v["models"]["hybrid"]["accuracy"].update(interval=[0.9, 0.1]),
            "no bootstrap": lambda v: v.pop("bootstrap"),
            "no level": lambda v: v["bootstrap"].pop("level")})
        self.refused("benchmark", BENCHMARK, {
            "repeated pair": lambda v: v["runs"][1].update(repetition=1)})

    def test_a_point_value_outside_its_percentile_interval_is_accepted(self):
        value = json.loads(json.dumps(report()))
        value["models"]["hybrid"]["accuracy"].update(value=1.0, interval=[0.2, 0.4])
        self.load("report", value)

    def test_a_failed_drawing_leaves_no_folder_to_block_a_rerun(self):
        path, out = os.path.join(self.dir, "in.json"), os.path.join(self.dir, "figures")
        self.load("history", HISTORY)
        figure, matplotlib = mock.MagicMock(), mock.MagicMock()
        matplotlib.pyplot.subplots.return_value = (figure, [mock.MagicMock(), mock.MagicMock()])
        figure.savefig.side_effect = RuntimeError("fake drawing failed")
        with mock.patch.dict(sys.modules, {"matplotlib": matplotlib, "matplotlib.pyplot": matplotlib.pyplot}):
            with self.assertRaisesRegex(RuntimeError, "fake drawing failed"):
                plot_results.main(["history", path, "--out", out])
            self.assertFalse(os.path.exists(out))
            figure.savefig.side_effect = lambda target, **kwargs: target.write(b"picture")
            plot_results.main(["history", path, "--out", out])
        self.assertEqual(sorted(os.listdir(out)), ["cnn_history.pdf", "cnn_history.png"])


class TestBenchmarkTexts(unittest.TestCase):
    """plt là giả: chỉ xem chữ và kiểu điểm được yêu cầu vẽ."""

    def draw(self, lang="en"):
        axes = [[mock.MagicMock(), mock.MagicMock()]]
        for ax in axes[0]:
            ax.dataLim.ymax = 10.0
            ax.get_legend_handles_labels.return_value = ([], [])
        plt, figure = mock.MagicMock(), mock.MagicMock()
        plt.subplots.return_value = (figure, axes)
        list(plot_results._benchmark_figures(plt, BENCHMARK, plot_results.TEXT[lang]))
        return axes[0], figure

    def test_failures_and_empty_runs_are_written_on_the_figure(self):
        for lang, note, footer in (
                ("en", "failed: 11\n0 committed\nin 1 rep.\nsent: 10",
                 "failed: RecordBallot endorse:UNAVAILABLE: 11; sets skipped: 0"),
                ("vi", "lỗi: 11\n0 commit\nở 1 lần lặp\nđã gửi: 10",
                 "lỗi: RecordBallot endorse:UNAVAILABLE: 11; tập bị bỏ qua: 0")):
            with self.subTest(lang):
                axes, figure = self.draw(lang)
                for ax in axes:
                    self.assertEqual([call.args[0] for call in ax.annotate.call_args_list], [note])
                self.assertEqual(figure.supxlabel.call_args.args[0].split("\n")[1], footer)

    def test_p95_marker_does_not_hide_p50(self):
        (_, latency), _ = self.draw()
        fills = {call.kwargs["label"].split()[0]: call.kwargs["markerfacecolor"]
                 for call in latency.plot.call_args_list if "markerfacecolor" in call.kwargs}
        self.assertEqual(fills, {"p50": "black", "p95": "none"})


if __name__ == "__main__":
    unittest.main()
