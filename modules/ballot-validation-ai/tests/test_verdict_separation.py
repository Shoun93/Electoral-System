"""A03-MSR: predict.py và evaluate.summarize chỉ xuất nhãn kỹ thuật (A-AC-03a, T-LBL-*), và mô hình chỉ
được nạp khi khớp manifest của cùng run (A-009: T-FC-08, T-MOD-01..03).

Mô hình giả, ảnh giả, dữ liệu tổng hợp; không huấn luyện, không OOF.
Chạy: python -m unittest tests/test_verdict_separation.py -v
"""
import contextlib
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import cv2
import numpy as np
import torch
from PIL import Image

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src"), os.path.dirname(os.path.abspath(__file__))]

import evaluate         # noqa: E402
import predict          # noqa: E402
import stray_rule       # noqa: E402
from test_wiring import ANY_QUALITY, fake_template, three  # noqa: E402

LABELS = predict.CFG["labels"]
TH = {"tau_cnn": 0.5, "tau_c45": 0.5, "leaf_min_n": 0, "stray_rule_version": stray_rule.RULE_VERSION,
      **ANY_QUALITY}
MODEL_FILES = ("hybrid_c45.json", "mark_cnn.pt", "stray_template.npz")
# Từ và cụm từ kết luận bị cấm trong mọi đầu ra (A-AC-03a). So sánh không phân biệt hoa thường.
VERDICT = r"(?i)hợp lệ|hop le|quy định|tối đa 3|chưa xác định|hợp pháp|valid\?|invalid|không có lỗi|cho phép|sai vị trí"
VERDICT_WORDS = r"(?<!\w)(CÓ|KHÔNG)(?!\w)|:\s*(Có|Không)\s*(\n|$)"

MARKER = []


def set_marker():
    MARKER.append(1)
    return {}


class Payload:
    def __reduce__(self):
        return set_marker, ()


def c45_dict(run_id):
    """Cây một lá; tên đặc trưng mang run_id để biết mô hình của run nào được nạp."""
    return {"max_depth": 0, "min_leaf": 1, "cf": 0.25, "feature_names": [run_id], "class_names": list(LABELS),
            "tree": {"counts": [1, 0, 0, 0, 0], "n": 1, "pred": 0}}


class FakeC45:
    def __init__(self, label):
        self.k = LABELS.index(label)

    def predict_proba(self, H):
        return np.eye(len(LABELS))[[self.k]]

    def leaf_size(self, H):
        return np.array([100])


class TempDirCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.results = os.path.join(self.dir, "results")
        patch = mock.patch.dict(predict.CFG, {"results_dir": self.results,
                                              "data": dict(predict.CFG["data"], origin="SYNTHETIC_RESEARCH_ONLY")})
        patch.start()
        self.addCleanup(patch.stop)


class TestVerdictSeparation(TempDirCase):
    def setUp(self):
        super().setUp()
        self.img = os.path.join(self.dir, "synthetic.png")
        cv2.imwrite(self.img, np.full((850, 1200), 255, np.uint8))

    def predict_one(self, label, n_marked, stray=False, path=None, spill=False):
        """Trả về (bản ghi, mọi chữ vẽ lên ảnh)."""
        marks = three([[0.99] * n_marked + [0.01] * (5 - n_marked)])
        with mock.patch.object(predict, "predict_marks_ensemble", lambda *a: marks), \
                mock.patch.object(predict, "rule_flags", mock.Mock(side_effect=stray) if isinstance(stray, Exception)\
                    else lambda *a: (stray, spill)), \
                mock.patch.object(cv2, "putText", wraps=cv2.putText) as put:
            r = predict.predict_one(path or self.img, FakeC45(label), (None, None), TH, {}, save_annotated=True)
        return r, " ".join(str(c.args[1]) for c in put.call_args_list)

    def assert_no_verdict(self, text):
        self.assertNotRegex(text, VERDICT)
        self.assertNotRegex(text, VERDICT_WORDS)

    def assert_unresolved(self, r):
        self.assertEqual(r["business_status"], "PENDING_REVIEW")
        self.assertEqual(r["legal_label"], "LEGAL_UNRESOLVED")
        self.assertNotIn("valid", r)

    CASES = (("valid", 1), ("valid", 4), ("valid", 0), ("blank", 0), ("erased", 5), ("wrong_mark", 0),
             ("multi_mark", 4))

    def test_t_lbl_01_no_verdict_in_any_output(self):
        for label, n in self.CASES:
            with self.subTest(label=label, n_marked=n):
                r, drawn = self.predict_one(label, n)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    predict.show(r)
                self.assert_unresolved(r)
                self.assertEqual(r["technical_label"], label)
                self.assertIn(r["status"], ("AUTO_CLASSIFIED", "PENDING_REVIEW"))
                self.assertIn(label, drawn)
                for text in (out.getvalue(), drawn, " ".join(map(str, [*r.keys(), *r.values()]))):
                    self.assert_no_verdict(text)

    def test_t_lbl_01_csv_and_console_of_cli(self):
        out = io.StringIO()
        for label, n in self.CASES:
            path = os.path.join(self.dir, f"{label}-{n}.csv")
            marks = three([[0.99] * n + [0.01] * (5 - n)])
            with self.subTest(label=label, n_marked=n), \
                    mock.patch.object(predict, "load_models", lambda: (FakeC45(label), (None, None), TH)), \
                    mock.patch.object(predict, "predict_marks_ensemble", lambda *a: marks), \
                    mock.patch.object(predict, "rule_flags", lambda *a: (False, False)), \
                    mock.patch.object(sys, "argv", ["predict.py", self.img, "--csv", path, "--synthetic-debug-console"]), \
                    contextlib.redirect_stdout(out):
                predict.main()
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                rows = list(csv.DictReader(io.StringIO(text)))
                self.assertEqual(len(rows), 1)
                self.assert_unresolved(rows[0])
                self.assertEqual(rows[0]["technical_label"], label)
                self.assert_no_verdict(text)
        self.assert_no_verdict(out.getvalue())

    def test_t_ls_07_existing_csv_is_refused(self):
        path = os.path.join(self.dir, "out.csv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("cũ")
        with mock.patch.object(predict, "load_models") as load, \
                mock.patch.object(sys, "argv", ["predict.py", self.img, "--csv", path]), \
                self.assertRaisesRegex(SystemExit, "đã tồn tại.*out.csv"):
            predict.main()
        load.assert_not_called()                                     # dừng trước khi nạp mô hình
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "cũ")
        self.assertFalse(os.path.exists(self.results))

    def test_t_lbl_01_interactive_mode(self):
        out = io.StringIO()
        with mock.patch.object(predict, "load_models", lambda: (FakeC45("valid"), (None, None), TH)), \
                mock.patch.object(predict, "predict_marks_ensemble", lambda *a: three(np.full((1, 5), 0.01))), \
                mock.patch.object(predict, "rule_flags", lambda *a: (False, False)), \
                mock.patch.object(sys, "argv", ["predict.py", "--synthetic-debug-console"]), \
                mock.patch("builtins.input", side_effect=["missing.png", self.img, ""]), \
                contextlib.redirect_stdout(out):
            predict.main()
        self.assertIn("LEGAL_UNRESOLVED", out.getvalue())
        self.assert_no_verdict(out.getvalue())

    def test_t_lbl_01_help_and_docs_state_no_verdict(self):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["predict.py", "-h"]), contextlib.redirect_stdout(out), \
                self.assertRaises(SystemExit):
            predict.main()
        self.assert_no_verdict(out.getvalue())

    def test_unreadable_image_is_also_unresolved(self):
        r, _ = self.predict_one("valid", 1, path=os.path.join(self.dir, "missing.png"))
        self.assert_unresolved(r)
        self.assertIsNone(r["technical_label"])
        self.assertEqual(r["status"], "PENDING_REVIEW")

    def test_t_lbl_02_blank_never_counted_as_invalid(self):
        y = np.arange(len(LABELS))
        with mock.patch.dict(predict.CFG["decision"], {"invalid_labels": None}), \
                contextlib.redirect_stdout(io.StringIO()):
            m = evaluate.summarize("synthetic", y, y)
        self.assertFalse([k for k in m if "invalid" in k])
        self.assertEqual(set(m), {"accuracy", "macro_f1", "confusion_matrix"})
        self.assertEqual(m["confusion_matrix"], np.eye(len(LABELS), dtype=int).tolist())
        self.assertEqual(evaluate.invalid_to_valid_report(y, y, np.zeros(len(y)), None),
                         {"status": "BLOCKED_POLICY_NOT_APPROVED"})

    def test_t_lbl_03a_registry_approved_without_mapping_stays_pending(self):
        with mock.patch.dict(predict.CFG, {"legal_label": {"approved": True, "handbook_version": "synthetic-1"}}):
            for label, n in self.CASES:
                with self.subTest(label=label, n_marked=n):
                    self.assert_unresolved(self.predict_one(label, n)[0])

    def test_t_lbl_04_unusable_mapping_stays_pending(self):
        table = {"valid": "ACCEPTED", "blank": "INVALID"}
        for name, mapping in (("không có version", {"approved": True, "map": table}),
                              ("chưa phê duyệt", {"approved": False, "version": "1", "map": table})):
            with self.subTest(name), mock.patch.dict(predict.CFG, {"label_mapping": mapping}):
                for label, n in self.CASES:
                    self.assert_unresolved(self.predict_one(label, n)[0])

    def test_t_lbl_08_auto_classified_valid_is_not_a_verdict(self):
        r, _ = self.predict_one("valid", 2)
        self.assertEqual(r["status"], "AUTO_CLASSIFIED")
        self.assert_unresolved(r)

    def test_t_lbl_09_annotation_text(self):
        gray = np.full((850, 1200), 255, np.uint8)
        for label in LABELS:
            for conflict in (True, False):
                with self.subTest(label=label, conflict=conflict), \
                        mock.patch.object(cv2, "putText") as put:
                    predict.annotate(gray, predict.default_layout(), np.zeros(5), label,
                                     os.path.join(self.dir, "a", f"{label}-{conflict}.png"), conflict)
                    self.assert_no_verdict(" ".join(str(c.args[1]) for c in put.call_args_list))

    def test_t_lbl_09_colour_does_not_encode_a_verdict(self):
        gray = np.full((850, 1200), 255, np.uint8)
        colours = set()
        for label in LABELS:
            with mock.patch.object(cv2, "putText") as put:
                predict.annotate(gray, predict.default_layout(), np.zeros(5), label,
                                 os.path.join(self.dir, "a", f"{label}.png"))
                colours.add(put.call_args_list[-1].args[5])
        self.assertEqual(len(colours), 1)

    def test_t_lbl_10_summarize_prints_no_verdict(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            evaluate.summarize("synthetic", [0, 1, 2, 3, 4], [0, 1, 1, 0, 4])
        self.assert_no_verdict(out.getvalue())

    def test_t_lbl_11_conflict_routes_to_review(self):
        for n in (0, 4, 5):
            with self.subTest(n_marked=n):
                r, _ = self.predict_one("valid", n)
                self.assertEqual(r["status"], "PENDING_REVIEW")
                self.assert_unresolved(r)
                self.assertIn("[Legal confirmation needed]", r["reason"])
                self.assertNotRegex(r["reason"], VERDICT)
        # Cờ pending của mô hình vẫn giữ nguyên tác dụng.
        self.assertEqual(self.predict_one("valid", 2, stray=True)[0]["status"], "PENDING_REVIEW")

    def test_the_stray_flag_sends_the_ballot_to_review_and_says_why(self):
        for label, n in self.CASES:
            with self.subTest(label=label, n_marked=n):
                r, _ = self.predict_one(label, n, stray=True)
                self.assertEqual(r["status"], "PENDING_REVIEW")
                self.assertEqual(r["reason"].startswith(predict.STRAY_REASON), label != "wrong_mark")
                self.assert_no_verdict(r["reason"])
        r, _ = self.predict_one("valid", 2)
        self.assertNotIn(predict.STRAY_REASON, r["reason"])

    def test_an_image_that_does_not_match_the_template_is_never_auto_classified(self):
        for label, n in self.CASES:
            with self.subTest(label=label, n_marked=n):
                r, _ = self.predict_one(label, n, stray=predict.TemplateMismatch("x"))
                self.assertEqual(r["status"], "PENDING_REVIEW")
                self.assertTrue(r["reason"].startswith(predict.MISMATCH_REASON))
                self.assert_no_verdict(r["reason"])

    def test_a_spill_refers_only_a_valid_ballot_and_says_why(self):
        for label, n in self.CASES:
            with self.subTest(label=label, n_marked=n):
                base, _ = self.predict_one(label, n)
                r, _ = self.predict_one(label, n, spill=True)
                self.assertEqual(r["status"], "PENDING_REVIEW" if label == "valid" else base["status"])
                self.assertEqual(r["reason"], f"{predict.SPILL_REASON} {base['reason']}" if label == "valid"
                                 else base["reason"])
                self.assert_no_verdict(r["reason"])
        self.assertEqual(predict.SPILL_REASON, "Có nét lấn ra ngoài ô: cần người xác minh.")
        both, _ = self.predict_one("valid", 1, stray=True, spill=True)      # một câu, không phải hai
        self.assertTrue(both["reason"].startswith(predict.STRAY_REASON))
        self.assertNotIn(predict.SPILL_REASON, both["reason"])

    def test_a_black_and_white_image_is_never_auto_classified(self):
        """Ảnh 1-bit, kể cả đã lưu lại thành 8-bit: hạt (dithering) bị đọc thành dấu với độ tin cậy cao."""
        grey = np.tile(np.linspace(0, 255, 1200).astype(np.uint8), (850, 1))
        dithered = Image.fromarray(grey).convert("1")
        images = {"1bit.png": dithered, "1bit.bmp": dithered, "1bit.tif": dithered, "8bit.png": dithered.convert("L"),
                  "rgb.png": dithered.convert("RGB"), "small.png": dithered.resize((600, 425), Image.NEAREST)}
        for name, image in images.items():
            path = os.path.join(self.dir, name)
            image.save(path)
            for label, n in self.CASES:
                with self.subTest(name, label=label, n_marked=n):
                    r, _ = self.predict_one(label, n, path=path)
                    self.assertEqual(r["status"], "PENDING_REVIEW")
                    self.assertIn(predict.BILEVEL_REASON, r["reason"])
                    self.assertEqual(r["technical_label"], label)
                    self.assert_unresolved(r)
                    self.assert_no_verdict(r["reason"])
        path = os.path.join(self.dir, "grey.png")
        Image.fromarray(grey).save(path)
        r, _ = self.predict_one("valid", 2, path=path)
        self.assertEqual(r["status"], "AUTO_CLASSIFIED")
        self.assertNotIn(predict.BILEVEL_REASON, r["reason"])

    def test_the_real_rule_refuses_a_blank_page(self):
        tpl = stray_rule.build_template()
        r = predict.predict_one(self.img, FakeC45("valid"), ([predict.MarkCNN().to(predict.DEVICE).eval()], tpl), TH, {})
        self.assertEqual(r["status"], "PENDING_REVIEW")
        self.assertIn(predict.MISMATCH_REASON, r["reason"])


class TestModelIntegrity(TempDirCase):
    def make_run(self, run_id="run-1"):
        """Run giả đã hoàn tất: ba file mô hình nạp được, thresholds.json và manifest.json khớp hash."""
        run = os.path.join(self.results, "runs", run_id)
        os.makedirs(os.path.join(run, "models"))
        with open(self.path(run, "hybrid_c45.json"), "w", encoding="utf-8") as f:
            json.dump(c45_dict(run_id), f)
        torch.save([predict.MarkCNN().state_dict()], self.path(run, "mark_cnn.pt"))
        with open(self.path(run, "stray_template.npz"), "wb") as f:
            f.write(stray_rule.save_template(fake_template()))
        with open(os.path.join(run, "thresholds.json"), "w", encoding="utf-8") as f:
            json.dump(dict(TH, threshold_source="OOF_TRAIN_ONLY"), f)
        self.write_manifest(run)
        with open(os.path.join(self.results, "latest_run.txt"), "w", encoding="utf-8") as f:
            f.write(run_id)
        return run

    @staticmethod
    def path(run, name):
        return os.path.join(run, "models", name)

    def write_manifest(self, run, **changes):
        artifacts = {f"models/{n}": predict.mf.file_sha256(self.path(run, n)) for n in MODEL_FILES}
        artifacts["thresholds.json"] = predict.mf.file_sha256(os.path.join(run, "thresholds.json"))
        with open(os.path.join(run, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump({"artifacts": artifacts, **changes}, f)

    def edit_manifest(self, run, edit):
        path = os.path.join(run, "manifest.json")
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        edit(m)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(m, f)

    def assert_refused_before_load(self, message="(?i)manifest"):
        with mock.patch.object(predict.C45Classifier, "from_dict") as c45, mock.patch.object(torch, "load") as tl:
            with self.assertRaisesRegex(SystemExit, message):
                predict.load_models()
        c45.assert_not_called()
        tl.assert_not_called()

    def test_matching_run_loads(self):
        self.make_run()
        c45, (marks, tpl), th = predict.load_models()
        self.assertEqual((c45.to_dict(), len(marks), tpl.boxes, th), (c45_dict("run-1"), 1, fake_template().boxes, TH))

    def test_t_fc_08_changed_byte_in_any_model(self):
        for i, name in enumerate(MODEL_FILES):
            with self.subTest(name):
                run = self.make_run(f"run-{i}")
                with open(self.path(run, name), "r+b") as f:
                    f.seek(-1, os.SEEK_END)
                    last = f.read(1)[0]
                    f.seek(-1, os.SEEK_END)
                    f.write(bytes([last ^ 1]))
                self.assert_refused_before_load()

    def test_t_fc_08_swapped_files(self):
        run = self.make_run()
        a, b = self.path(run, "mark_cnn.pt"), self.path(run, "stray_template.npz")
        os.rename(a, a + ".x")
        os.rename(b, a)
        os.rename(a + ".x", b)
        self.assert_refused_before_load()

    def test_t_fc_08_models_of_an_older_run(self):
        old, new = self.make_run("run-old"), self.make_run("run-new")
        for name in MODEL_FILES:
            shutil.copyfile(self.path(old, name), self.path(new, name))
        self.assert_refused_before_load()

    def test_t_mod_01_code_in_checkpoint_is_not_run(self):
        real = torch.load
        for i, name in enumerate(("mark_cnn.pt",)):
            with self.subTest(name):
                run = self.make_run(f"run-{i}")
                torch.save([Payload()], self.path(run, name))
                self.write_manifest(run)
                MARKER.clear()
                real(self.path(run, name), weights_only=False)      # đối chứng: payload có tác dụng thật
                self.assertEqual(MARKER, [1])
                MARKER.clear()
                with mock.patch.object(torch, "load", side_effect=real) as spy, self.assertRaises(Exception):
                    predict.load_models()
                self.assertEqual(MARKER, [])
                self.assertTrue(spy.call_args_list)
                self.assertTrue(all(c.kwargs.get("weights_only") is True for c in spy.call_args_list))

    def test_t_mod_02_joblib_hash_mismatch(self):
        run = self.make_run()
        self.edit_manifest(run, lambda m: m["artifacts"].update({"models/hybrid_c45.json": "0" * 64}))
        self.assert_refused_before_load()

    def test_t_mod_03_missing_entry_block_or_manifest(self):
        for i, name in enumerate(MODEL_FILES):
            with self.subTest(name):
                run = self.make_run(f"run-{i}")
                self.edit_manifest(run, lambda m: m["artifacts"].pop(f"models/{name}"))
                self.assert_refused_before_load()
        for i, (label, edit) in enumerate((("không có artifacts", lambda m: m.pop("artifacts")),
                                           ("artifacts sai kiểu", lambda m: m.update(artifacts=["models"])),
                                           ("hash null", lambda m: m["artifacts"].update(
                                               {"models/mark_cnn.pt": None})))):
            with self.subTest(label):
                self.edit_manifest(self.make_run(f"run-block-{i}"), edit)
                self.assert_refused_before_load()
        with self.subTest("manifest hỏng"):
            with open(os.path.join(self.make_run("run-bad"), "manifest.json"), "w", encoding="utf-8") as f:
                f.write("{")
            self.assert_refused_before_load()
        with self.subTest("không có manifest"):
            os.remove(os.path.join(self.make_run("run-none"), "manifest.json"))
            self.assert_refused_before_load()

    def test_torch_floor_in_requirements(self):
        with open(os.path.join(MODULE, "requirements.txt"), encoding="utf-8") as f:
            self.assertIn("torch>=2.6", f.read().split())


if __name__ == "__main__":
    unittest.main()
