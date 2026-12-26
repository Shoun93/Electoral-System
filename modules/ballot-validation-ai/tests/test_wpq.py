"""WP-Q: các lỗi còn lại trước khi chạy trên máy thật. Chỉ mô hình giả và mảng tổng hợp."""
import contextlib
import importlib.util
import io
import json
import os
import struct
import sys
import tempfile
import unittest
from unittest import mock

import cv2
import numpy as np

from test_wiring import PipelineCase, PredictCase, main, predict, tree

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
        data = json.dumps(dict(tau_cnn=0.5, tau_c45=0.5, leaf_min_n=0, tau_stray=0.5,
                               threshold_source="OOF_TRAIN_ONLY", **extra))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            th = predict.load_thresholds(data.encode(), "thresholds.json")
        self.assertEqual(set(th), {"tau_cnn", "tau_c45", "leaf_min_n", "tau_stray"})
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
            labels, boxes = os.path.join(folder, "all.csv"), os.path.join(folder, "boxes.json")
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
