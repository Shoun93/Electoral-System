"""WP-Q: các lỗi còn lại trước khi chạy trên máy thật. Chỉ mô hình giả và mảng tổng hợp."""
import contextlib
import csv
import importlib.util
import io
import json
import os
import re
import struct
import sys
import tempfile
import unittest
from unittest import mock

import cv2
import numpy as np
from PIL import Image

from test_wiring import ANY_QUALITY, PipelineCase, PredictCase, main, predict, tree, write_samples

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(REPO, "dataset"))
import generate_dataset as gd  # noqa: E402
import preprocess
import secrets_store as sec
from platform_support import needs_symlinks

WARNING = "CẢNH BÁO: ngưỡng của run này"


class TestPreflightStorage(PipelineCase):
    def refused(self, error, **cfg):
        """main() dừng trước khi vào sổ Test và trước khi đọc dữ liệu; không để lại file nào."""
        files = tree(self.dir)[1]
        with self.pipeline(**cfg), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(error) as caught:
            main.main()
        self.load_dataset.assert_not_called()
        self.assertEqual(tree(self.dir)[1], files)
        return str(caught.exception)

    def test_no_hard_links_in_the_results_folder(self):
        with mock.patch.object(os, "link", side_effect=OSError("không hỗ trợ")):
            self.assertIn("hard link", self.refused(sec.SecretPathError))

    def test_no_hard_links_in_the_secrets_folder(self):
        real = os.link

        def link(source, target, **kwargs):
            if os.path.realpath(source).startswith(os.path.realpath(self.secrets)):
                raise OSError("không hỗ trợ")
            return real(source, target, **kwargs)

        with mock.patch.object(os, "link", link):
            self.assertIn(os.path.basename(self.secrets), self.refused(sec.SecretPathError))

    def test_empty_or_missing_inputs(self):
        empty_folder, empty_file = os.path.join(self.dir, "empty"), os.path.join(self.dir, "empty.csv")
        os.mkdir(empty_folder)
        open(empty_file, "w", encoding="utf-8").close()
        for name, value in (("raw_dir", empty_folder), ("raw_dir", empty_folder + "-none"), ("labels_csv", empty_file)):
            with self.subTest(name, value=os.path.basename(value)):
                self.refused(FileNotFoundError, data=dict(self.cfg["data"], **{name: value}))


class TestThresholdStatus(PredictCase):
    def load(self, **extra):
        data = json.dumps(dict(tau_cnn=0.5, tau_c45=0.5, leaf_min_n=0, stray_rule_version=predict.RULE_VERSION, **ANY_QUALITY,
                               threshold_source="OOF_TRAIN_ONLY", **extra))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            th = predict.load_thresholds(data.encode(), "thresholds.json")
        self.assertEqual(set(th), {"tau_cnn", "tau_c45", "leaf_min_n", "stray_rule_version", *ANY_QUALITY})
        return err.getvalue()

    def test_one_warning_when_the_limits_are_missed_or_not_recorded(self):
        for extra in ({}, {"limits": {"met": False}}, {"limits": {"met": "true"}}, {"limits": "ĐẠT"}):
            with self.subTest(extra=extra):
                printed = self.load(**extra)
                self.assertEqual((printed.count(WARNING), printed.count("\n")), (1, 1), printed)

    def test_no_warning_when_the_limits_are_met(self):
        self.assertEqual(self.load(limits={"met": True}), "")


class TestFontNotice(unittest.TestCase):
    def notice(self, path):
        out = io.StringIO()
        with mock.patch.object(gd, "get_font", mock.Mock(return_value=mock.Mock(path=path))), \
                mock.patch.object(gd, "_generate"), contextlib.redirect_stdout(out):
            gd.generate("unused", 1)
        return out.getvalue()

    def test_another_font_is_named_once(self):
        printed = self.notice("C:/Windows/Fonts/times.ttf")
        self.assertEqual(printed.count("\n"), 1, printed)
        self.assertIn("times.ttf", printed)
        self.assertIn("--font-dir", printed)
        self.assertEqual(self.notice("/x/DejaVuSerif.ttf"), "")


def many_tags(extra, blob):
    """TIFF xám 8 x 8 hợp lệ có thêm `extra` thẻ riêng cùng trỏ vào một vùng."""
    base = [(256, 3, 1, 8), (257, 3, 1, 8), (258, 3, 1, 8), (259, 3, 1, 1), (262, 3, 1, 1), (277, 3, 1, 1),
            (278, 3, 1, 8), (279, 4, 1, 64)]
    count = len(base) + 1 + extra
    pixels = 8 + 2 + 12 * count + 4
    tags = base + [(273, 4, 1, pixels)] + [(40000 + i, 7, len(blob), pixels + 64) for i in range(extra)]
    head = b"II*\0" + struct.pack("<IH", 8, count)
    return head + b"".join(struct.pack("<HHII", *t) for t in sorted(tags)) + bytes(4) + b"\x80" * 64 + blob


class TestTiffTags(unittest.TestCase):
    def read(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.tif")
            with open(path, "wb") as f:
                f.write(data)
            return preprocess.read_gray(path)

    def test_tags_that_repeat_one_area_are_refused_before_decoding(self):
        with mock.patch.object(preprocess.Image, "open", side_effect=AssertionError("decoded")) as opened:
            self.assertIsNone(self.read(many_tags(50, b"x" * 65536)))
        opened.assert_not_called()

    def test_bigtiff_is_refused(self):
        # BigTIFF 8 x 8 xám hợp lệ: Pillow đọc được, nên chỉ phép kiểm này chặn nó.
        data = io.BytesIO()
        Image.new("L", (8, 8), 128).save(data, "TIFF", big_tiff=True)
        self.assertEqual(data.getvalue()[2:4], b"+\0")
        self.assertIsNone(self.read(data.getvalue()))

    def test_ordinary_tiff_still_loads(self):
        image = np.arange(64 * 48, dtype=np.uint8).reshape(48, 64)
        for data in (cv2.imencode(".tif", image)[1].tobytes(), many_tags(1, b"x" * 100)):
            self.assertIsNotNone(self.read(data))


class TestManifestCellsAreNotPrinted(unittest.TestCase):
    def test_split_and_group_values(self):
        data = {"split": np.array(["train", "train", "BI_MAT"]), "y": np.zeros(3, int),
                "groups": np.array(["g1", "g2", "g3"])}
        with self.assertRaises(ValueError) as caught:
            preprocess.split_train_val(data)
        self.assertNotIn("BI_MAT", str(caught.exception))
        for call in (lambda: preprocess.check_group_disjoint(["BI_MAT"], ["BI_MAT"]),
                     lambda: preprocess.split_train_val({"split": np.array(["train", "train", "test"]),
                                                         "y": np.zeros(3, int),
                                                         "groups": np.array(["BI_MAT", "g2", "BI_MAT"])})):
            with self.assertRaises(ValueError) as caught:
                call()
            self.assertNotIn("BI_MAT", str(caught.exception))

    def test_label_and_marked_box_values(self):
        with tempfile.TemporaryDirectory() as folder:
            cv2.imwrite(os.path.join(folder, "0.png"), np.full((850, 1200), 255, np.uint8))
            os.mkdir(os.path.join(folder, "labels"))
            labels, boxes = os.path.join(folder, "labels", "all.csv"), os.path.join(folder, "boxes.json")
            write_samples(labels, [("0.png", [], [])])
            with open(boxes, "w", encoding="utf-8") as f:
                json.dump({"0.png": {"boxes": [[10, 10, 40, 40]] * 5, "left_band": [10, 10, 40, 40],
                                     "extra_zone": [10, 10, 40, 40]}}, f)
            data = dict(preprocess.CFG["data"], raw_dir=folder, labels_csv=labels, boxes_json=boxes,
                        processed_npz=os.path.join(folder, "out", "d.npz"))
            for label, marked in (("BI_MAT", ""), ("blank", "BI_MAT")):
                with open(labels, "w", encoding="utf-8") as f:
                    f.write(f"file,label,split,group_id,o_co_danh_dau\n0.png,{label},train,g0,{marked}\n")
                with self.subTest(label), mock.patch.dict(preprocess.CFG, {"data": data}), \
                        self.assertRaisesRegex(ValueError, "dòng 1") as caught:
                    preprocess.build_processed()
                self.assertNotIn("BI_MAT", str(caught.exception))


class TestBoxTargets(unittest.TestCase):
    """Nhãn từng ô: 0 trống, 1 phiếu bầu, 2 nét gạch, từ metadata/samples.jsonl."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = self.dir = tmp.name
        for sub in ("raw", "labels"):
            os.mkdir(os.path.join(d, sub))
        for name in ("bi_mat_a.png", "bi_mat_b.png"):
            cv2.imwrite(os.path.join(d, "raw", name), np.full((850, 1200), 255, np.uint8))
        boxes, self.labels = os.path.join(d, "boxes.json"), os.path.join(d, "labels", "all.csv")
        box = [10, 10, 40, 40]
        entry = {"boxes": [box] * 5, "left_band": box, "extra_zone": box}
        with open(boxes, "w", encoding="utf-8") as f:
            json.dump({"bi_mat_a.png": entry, "bi_mat_b.png": entry}, f)
        with open(self.labels, "w", encoding="utf-8") as f:
            f.write("file,label,split,group_id,o_co_danh_dau\n"
                    "bi_mat_a.png,blank,train,g0,\nbi_mat_b.png,erased,test,g1,0|2|3\n")
        self.good = [("bi_mat_a.png", [], []), ("bi_mat_b.png", [0, 2], [2, 3])]
        self.samples = write_samples(self.labels, self.good)
        data = dict(preprocess.CFG["data"], raw_dir=os.path.join(d, "raw"), labels_csv=self.labels, boxes_json=boxes,
                    processed_npz=os.path.join(d, "out", "d.npz"))
        patch = mock.patch.dict(preprocess.CFG, {"data": data})
        patch.start()
        self.addCleanup(patch.stop)

    def load(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return preprocess.load_dataset()

    def refused(self, error=ValueError, words="dòng 2 "):
        with self.assertRaises(error) as caught:
            self.load()
        text = str(caught.exception)
        self.assertIn(words, text)
        self.assertNotIn("bi_mat", text)
        self.assertIsNone(caught.exception.__cause__)
        self.assertTrue(caught.exception.__suppress_context__ or caught.exception.__context__ is None)

    def test_strike_wins_over_vote(self):
        M = self.load()["M"]
        self.assertEqual((M.dtype, M.tolist()), (np.dtype(np.int64), [[0] * 5, [1, 0, 2, 2, 0]]))

    def test_a_row_without_exactly_one_entry_is_refused(self):
        for name, entries in (("none", self.good[:1]), ("two", self.good + self.good[1:])):
            with self.subTest(name):
                write_samples(self.labels, entries)
                self.refused()

    def test_a_bad_oracle_is_refused(self):
        cases = {"bool": ([True], [2, 3]), "float": ([0.0, 2], [3]), "text": (["BI_MAT"], [0, 2, 3]),
                 "range": ([5], [0, 2, 3]), "negative": ([-1], [0, 2, 3]), "not a list": (0, [2, 3]),
                 "missing box": ([0], [2]), "extra box": ([0, 1, 2], [3])}
        for name, (votes, struck) in cases.items():
            with self.subTest(name):
                write_samples(self.labels, [self.good[0], ("bi_mat_b.png", votes, struck)])
                self.refused()
        for name, line in (("no oracle", {"file": "bi_mat_b.png"}), ("oracle list", {"file": "bi_mat_b.png",
                           "oracle": []}), ("no struck", {"file": "bi_mat_b.png", "oracle": {"votes": [0, 2, 3]}})):
            with self.subTest(name):
                write_samples(self.labels, self.good[:1])
                with open(self.samples, "a", encoding="utf-8") as f:
                    f.write(json.dumps(line) + "\n")
                self.refused()

    def test_a_missing_or_unreadable_file_is_refused(self):
        for name, data in (("not json", b"{bi_mat"), ("not utf-8", b"\xff\xfe"), ("not an object", b"[1]\n"),
                           ("no file name", b'{"oracle": {}}\n'), ("file not text", b'{"file": ["bi_mat"]}\n')):
            with self.subTest(name):
                with open(self.samples, "wb") as f:
                    f.write(data)
                self.refused(words="samples.jsonl")
        os.remove(self.samples)
        self.refused(FileNotFoundError, words="samples.jsonl")

    def test_changing_the_file_rebuilds_the_cache(self):
        first = preprocess.dataset_key()
        self.load()
        write_samples(self.labels, [self.good[0], ("bi_mat_b.png", [3], [0, 2])])
        self.assertNotEqual(preprocess.dataset_key(), first)
        self.assertEqual(self.load()["M"][1].tolist(), [2, 0, 2, 1, 0])


class TestProcessedCache(unittest.TestCase):
    """M1: cache tiền xử lý ghi nguyên tử; cache đọc không được thì dựng lại."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = tmp.name
        self.out = os.path.join(d, "processed", "dataset.npz")
        raw = os.path.join(d, "raw")
        os.mkdir(raw)
        cv2.imwrite(os.path.join(raw, "0.png"), np.full((850, 1200), 255, np.uint8))
        os.mkdir(os.path.join(d, "labels"))
        boxes, labels = os.path.join(d, "boxes.json"), os.path.join(d, "labels", "all.csv")
        self.labels, self.samples = labels, write_samples(labels, [("0.png", [], [])])
        box = [10, 10, 40, 40]
        with open(boxes, "w", encoding="utf-8") as f:
            json.dump({"0.png": {"boxes": [box] * 5, "left_band": box, "extra_zone": box}}, f)
        with open(labels, "w", encoding="utf-8") as f:
            f.write("file,label,split,group_id,o_co_danh_dau\n0.png,blank,train,g0,\n")
        data = dict(preprocess.CFG["data"], raw_dir=raw, labels_csv=labels, boxes_json=boxes, processed_npz=self.out)
        patch = mock.patch.dict(preprocess.CFG, {"data": data})
        patch.start()
        self.addCleanup(patch.stop)

    def load(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            data = preprocess.load_dataset()
        self.assertEqual(len(data["y"]), 1)
        self.assertEqual(os.listdir(os.path.dirname(self.out)), ["dataset.npz"])
        return out.getvalue()

    def test_an_unreadable_cache_is_rebuilt_with_one_line(self):
        self.load()
        self.assertEqual(self.load(), "")
        with open(self.out, "rb") as f:
            whole = f.read()
        for name, content in (("cắt cụt", whole[:len(whole) // 2]), ("rỗng", b""), ("không phải zip", b"abc")):
            with self.subTest(name):
                with open(self.out, "wb") as f:
                    f.write(content)
                printed = self.load()
                self.assertEqual(printed.count("Cache tiền xử lý không đọc được"), 1, printed)
                self.assertEqual(self.load(), "")

    def test_nothing_is_left_after_a_failed_write(self):
        def half(target, **arrays):
            with contextlib.ExitStack() as stack:
                f = stack.enter_context(open(target, "wb")) if isinstance(target, str) else target
                f.write(b"PK half")
            raise OSError("đĩa đầy")

        with mock.patch.object(np, "savez_compressed", half), self.assertRaises(OSError), \
                contextlib.redirect_stdout(io.StringIO()):
            preprocess.build_processed()
        self.assertEqual(os.listdir(os.path.dirname(self.out)), [])


class TestPredictWarnings(PredictCase):
    """M2, M3."""
    BOXES = "ô mặc định"

    def run_both(self, *argv):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            out = self.run_cli(*argv, "--csv", self.csv)
        with open(self.csv, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        os.remove(self.csv)
        return err.getvalue(), rows

    def layout(self, names):
        path = os.path.join(self.dir, "boxes.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({name: predict.default_layout() for name in names}, f)
        return path

    def test_one_line_when_default_boxes_are_used(self):
        names = os.listdir(self.raw)
        self.assertEqual(self.run_both(self.raw, "--layout", self.layout(names))[0], "")
        for argv in ((self.raw,), (self.raw, "--layout", self.layout(names[2:]))):
            with self.subTest(len(argv)):
                printed = self.run_both(*argv)[0]
                self.assertEqual((printed.count(self.BOXES), printed.count("\n")), (1, 1), printed)
                self.assertNotIn(".png", printed)
                self.assertNotIn(self.dir, printed)

    def test_interactive_mode_warns_once(self):
        image = os.path.join(self.raw, "0.png")
        err = io.StringIO()
        with mock.patch("builtins.input", side_effect=[image, image, ""]), contextlib.redirect_stderr(err):
            self.run_cli()
        self.assertEqual(err.getvalue().count(self.BOXES), 1, err.getvalue())

    def test_another_size_is_routed_to_review(self):
        same = os.path.join(self.raw, "0.png")
        self.assertEqual(self.run_both(same)[1][0]["status"], "AUTO_CLASSIFIED")
        other = os.path.join(self.dir, "other.png")
        for shape in ((425, 600), (850, 1201), (1700, 2400)):
            with self.subTest(shape):
                cv2.imwrite(other, np.full(shape, 255, np.uint8))
                row = self.run_both(other)[1][0]
                self.assertEqual((row["status"], row["technical_label"]), ("PENDING_REVIEW", "valid"))
                self.assertIn("co giãn", row["reason"])


class TestRunLog(PipelineCase):
    """M4, L2, L3."""

    def log(self):
        runs = os.path.join(self.results, "runs")
        with open(os.path.join(runs, os.listdir(runs)[0], "log.txt"), encoding="utf-8") as f:
            return f.read()

    def run_main(self, error=None):
        check = self.assertRaises(error) if error else contextlib.nullcontext()
        with self.pipeline(), contextlib.redirect_stdout(io.StringIO()), check as caught:
            main.main()
        return caught

    def test_start_and_end_of_stages_ensembles_and_outer_folds(self):
        fake = self.stubs["nested_group_oof"]

        def nested(F, y, groups, stray_flag, stage1, seed=42):
            rows = np.arange(len(y))
            for k in range(2):
                stage1(rows[k::2], rows[1 - k::2])
            return fake(F, y, groups, stray_flag, stage1, seed=seed)

        self.stubs["nested_group_oof"] = nested
        self.run_main()
        text = self.log()
        for name in ("tiền xử lý", "baseline và C4.5 đối chứng", "CNN toàn ảnh", "ensemble CNN theo ô",
                     "luật dấu ngoài ô", "fold ngoài 1", "fold ngoài 2", "chọn cấu hình"):
            with self.subTest(name):
                self.assertEqual(len(re.findall(rf"\[bước\] {re.escape(name)}: bắt đầu\n", text)), 1, text)
                self.assertEqual(len(re.findall(rf"\[bước\] {re.escape(name)}: xong sau \d+\.\d s\n", text)), 1, text)

    def test_the_traceback_reaches_the_log_without_the_message(self):
        secret = "phieu-bi-mat-0.png " + self.env["BALLOT_SALT_KEY"]

        def fail():
            raise FileNotFoundError(secret)

        self.load_dataset.side_effect = fail
        caught = self.run_main(FileNotFoundError)
        self.assertEqual(str(caught.exception), secret)
        text = self.log()
        self.assertIn("Traceback", text)
        self.assertIn("FileNotFoundError", text)
        self.assertRegex(text, r'File "main\.py", line \d+, in _run\n    \S')
        self.assertNotIn("phieu-bi-mat", text)
        self.assertNotIn(self.env["BALLOT_SALT_KEY"], text)

    def test_the_device_is_said_at_the_start(self):
        self.run_main()
        self.assertIn(f"[run] thiết bị: {main.DEVICE}\n", self.log())

    def test_an_interrupt_is_logged_and_still_reaches_the_caller(self):
        self.load_dataset.side_effect = KeyboardInterrupt
        self.run_main(KeyboardInterrupt)
        text = self.log()
        self.assertIn("Traceback", text)
        self.assertTrue(text.endswith("KeyboardInterrupt\n"), text)

    def test_a_missing_commit_is_said_once(self):
        for commit, count in ((None, 1), ("a" * 40, 0)):
            with self.subTest(commit), mock.patch.object(main.mf, "git_info",
                                                         return_value={"git_commit": commit, "git_dirty": None}):
                self.run_main()
                runs = os.path.join(self.results, "runs")
                last = max(os.listdir(runs), key=lambda n: os.path.getmtime(os.path.join(runs, n, "log.txt")))
                with open(os.path.join(runs, last, "log.txt"), encoding="utf-8") as f:
                    self.assertEqual(f.read().count("không đọc được commit Git"), count)

    def test_bad_n_strays_stops_right_after_the_data(self):
        with open(self.cfg["data"]["labels_csv"], encoding="utf-8") as f:
            good = f.read()
        for name, content in (("không phải số", good.replace("0.png,0", "0.png,x7Q")),
                              ("thiếu dòng", good.replace("0.png,0\n", "", 1)),
                              ("thiếu cột", good.replace("n_strays", "other"))):
            with self.subTest(name):
                with open(self.cfg["data"]["labels_csv"], "w", encoding="utf-8") as f:
                    f.write(content)
                caught = self.run_main(ValueError)
                self.assertIn("n_strays", str(caught.exception))
                self.assertNotIn("x7Q", str(caught.exception))
                self.assertNotIn(".png", str(caught.exception))
                self.assertEqual((self.calls, self.c45_calls), ([], []))


class TestReconcileReportName(unittest.TestCase):
    @needs_symlinks
    def test_dangling_symlink_is_never_written_even_if_open_follows_it(self):
        path = os.path.join(REPO, "modules", "blockchain-ledger", "tools", "reconcile_ledger.py")
        spec = importlib.util.spec_from_file_location("reconcile_ledger", path)
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(REPO, "testdata", "ledger_export_b02.json")
            link, outside = os.path.join(folder, "report.json"), os.path.join(folder, "outside")
            os.symlink(outside, link)
            real_open = open

            def follow(name, *args, **kwargs):                       # như mode "x" trên Windows
                return real_open(os.path.realpath(name), *args, **kwargs)

            err = io.StringIO()
            with mock.patch.object(tool, "open", follow, create=True), contextlib.redirect_stderr(err), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(tool.main([source, link]), 2, err.getvalue())
            self.assertFalse(os.path.exists(outside))
            self.assertTrue(os.path.islink(link))


if __name__ == "__main__":
    unittest.main()
