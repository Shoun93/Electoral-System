"""A04-R3 (findings A-010, A-016): rule results in the run folder, and the Test read registered first.

Integration level with fake models and synthetic data. No real training or OOF. Approval flags are open
only in memory, as in PipelineCase.
"""
import contextlib
import itertools
import json
import os
import random
import tempfile
import unittest
from unittest import mock

import numpy as np

from test_wiring import PipelineCase, main, predict, tree
from test_privacy import N_TEST, FakeRunCase, read_json

import privacy
import reason_codes as rc

FILE = "detections.jsonl"
CODES = ["R03", "R04", "R05", "R06", "R07", "R08", "R10"]
LINE_KEYS = {"evaluation_label", "legal_label", "business_status", "detections"}
DETECTION_KEYS = {"reason_code", "implementation_status", "detection_method", "review_status",
                  "confidence", "rule_version", "status_reason"}
MEASUREMENTS = ("marked_count", "blur_variance", "brightness", "contrast", "evidence_ref", "created_at",
                "ballot_ref")


def read_text(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def read_lines(run_dir):
    return [json.loads(line) for line in read_text(run_dir, FILE).splitlines()]


@contextlib.contextmanager
def captured_fds():
    """stdout and stderr at descriptor level, so that messages printed by C libraries are seen too."""
    result = []
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as sink:
        saved = os.dup(1), os.dup(2)
        try:
            os.dup2(sink.fileno(), 1)
            os.dup2(sink.fileno(), 2)
            with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                yield result
        finally:
            for fd, old in zip((1, 2), saved):
                os.dup2(old, fd)
                os.close(old)
            sink.seek(0)
            result.append(sink.read())


class TestDetectionFile(FakeRunCase):
    def test_ac1_ac2_one_record_per_rule_and_no_automatic_decision(self):
        self.run_main()
        lines = read_lines(self.run_dir)
        self.assertEqual(len(lines), N_TEST)
        for line in lines:
            self.assertEqual(set(line), LINE_KEYS)
            self.assertEqual((line["evaluation_label"], line["legal_label"], line["business_status"]),
                             (privacy.EVALUATION_LABEL, "LEGAL_UNRESOLVED", "PENDING_REVIEW"))
            self.assertEqual([d["reason_code"] for d in line["detections"]], CODES)
            for d in line["detections"]:
                self.assertEqual(set(d), DETECTION_KEYS)
                self.assertEqual((d["review_status"], d["confidence"], d["rule_version"]),
                                 ("REVIEW_REQUIRED", None, rc.RULE_VERSION))
                if d["reason_code"] in ("R03", "R10"):
                    self.assertEqual(d["implementation_status"], "IMPLEMENTED_PENDING_VERIFICATION")
                else:
                    self.assertEqual(d["implementation_status"], "NOT_IMPLEMENTED")
                    self.assertNotEqual(d["detection_method"], "rule")
        status = read_json(self.run_dir, "metrics.json")["rule_status"]
        self.assertEqual(sorted(k for k, v in status["status"].items() if v == "NOT_IMPLEMENTED"),
                         ["R04", "R05", "R06", "R07", "R08", "R09"])
        self.assertEqual(status["owner"], {"R09": "UNRESOLVED"})

    def test_ac3_no_identifier_or_measurement(self):
        self.run_main()
        texts = [read_text(self.run_dir, FILE), read_text(self.run_dir, "log.txt"), self.printed]
        secret = [*self.names, "PHIEU_RIENG", *self.commits,
                  *(e[k] for e in self.entries for k in ("pseudo_id", "salt", "image_sha256"))]
        for text in texts:
            self.assertFalse([v for v in secret if v in text])
            self.assertFalse([v for v in MEASUREMENTS if v in text])

    def test_ac3_order_is_independent_of_input_and_of_other_files(self):
        calls = itertools.count()

        def numbered(gray, p_marks):
            results = rc.ballot_detections(gray, p_marks)
            results[0].confidence = next(calls)              # test-only mark: input position of the ballot
            return results

        self.stubs["ballot_detections"] = numbered
        rng = random.Random(20261224)
        with mock.patch("os.urandom", side_effect=rng.randbytes), \
                mock.patch("random._urandom", side_effect=rng.randbytes):
            self.run_main()
        order = [line["detections"][0]["confidence"] for line in read_lines(self.run_dir)]
        for name, other in self.positions().items():
            with self.subTest(name):
                self.assertEqual(sorted(order), sorted(other))
                self.assertLessEqual(sum(x == y for x, y in zip(order, other)), 8)
                self.assertLessEqual(abs(np.corrcoef(np.argsort(order), np.argsort(other))[0, 1]), 0.35)

    def test_ac7_local_secret_locked_hashed_and_not_exported(self):
        self.run_main()
        path = os.path.join(self.run_dir, FILE)
        if os.name == "posix":
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o400)
        self.assertEqual(privacy.classify("run", FILE), privacy.LOCAL_SECRET)
        self.assertEqual(read_json(self.run_dir, "manifest.json")["artifacts"][FILE], predict.mf.file_sha256(path))
        self.assertNotIn(FILE, [os.path.basename(p) for p in tree(self.export())[1]])


class TestUnreadableImage(PipelineCase):
    def test_ac4_review_record_and_no_path_printed(self):
        with open(os.path.join(self.raw, "39.png"), "wb") as f:     # a Test ballot
            f.write(b"not an image")
        with self.pipeline(), captured_fds() as output:
            main.main()
            run_dir = predict.mf.latest_run_dir(self.results)
        r10 = [line["detections"][-1] for line in read_lines(run_dir)]
        bad = [d for d in r10 if d["status_reason"] == "IMAGE_UNREADABLE"]
        self.assertEqual((len(r10), len(bad)), (10, 1))
        self.assertEqual((bad[0]["review_status"], bad[0]["confidence"]), ("REVIEW_REQUIRED", None))
        self.assertNotIn("39.png", output[0])
        self.assertNotIn(self.raw, output[0])


class TestTestReadRegistration(PipelineCase):
    """A-016, part of T-AUD-06."""

    def registry(self):
        return read_json(self.results, "TEST_OBSERVED.json")

    def test_ac5_failed_run_keeps_its_registration(self):
        boom = mock.Mock(side_effect=RuntimeError("boom"))
        for count, name in enumerate(("select_final", "load_dataset", "dataset_key"), 1):
            with self.subTest(name), mock.patch.dict(self.stubs, {name: boom}):
                before = set(os.listdir(os.path.join(self.results, "runs"))) if count > 1 else set()
                with self.pipeline(), self.assertRaisesRegex(RuntimeError, "boom"):
                    main.main()
                (run_id,) = set(os.listdir(os.path.join(self.results, "runs"))) - before
                self.assertEqual(len(self.registry()), count)
                self.assertEqual(self.registry()[-1]["run_id"], run_id)

    def test_ac6_no_test_evaluation_before_the_configuration_is_chosen(self):
        events, seen = [], []

        class Watched(np.ndarray):
            def __getitem__(self, key):
                rows = key[0] if isinstance(key, tuple) else key
                if (np.atleast_1d(np.arange(len(self))[rows]) >= 30).any():     # rows 30..39 are Test
                    events.append("Test labels")
                return np.asarray(self)[key]

        class Model:
            def predict(self, F):
                events.append("predict")
                return np.zeros(len(F), int)

        data = self.load_dataset.return_value
        self.load_dataset.return_value = dict(data, y=data["y"].view(Watched), M=data["M"].view(Watched))
        summarize, predict_cnn = main.summarize, self.stubs["predict_cnn"]

        def record(name, function):
            def wrapper(*args, **kwargs):
                events.append(name)
                return function(*args, **kwargs)
            return wrapper

        def watched(selection):
            def wrapper(*args, **kwargs):
                seen.append(list(events))
                return selection(*args, **kwargs)
            return wrapper

        self.stubs.update({name: watched(self.stubs[name]) for name in ("nested_group_oof", "select_final")},
                          summarize=record("summarize", summarize),
                          predict_cnn=record("predict", predict_cnn),
                          train_baselines=lambda F, y: {"fake": Model()})
        with self.pipeline():
            main.main()
        self.assertEqual(seen, [[], []])
        self.assertLessEqual({"Test labels", "summarize", "predict"}, set(events))
        self.assertEqual(len(self.registry()), 1)


if __name__ == "__main__":
    unittest.main()
