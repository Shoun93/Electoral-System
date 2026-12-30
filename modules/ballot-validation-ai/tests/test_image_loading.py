"""H-05: một đường đọc ảnh có giới hạn và chặn đường dẫn ra ngoài thư mục ảnh. Chỉ dùng ảnh tổng hợp."""
import ast
import builtins
import contextlib
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from unittest import mock

import cv2
import numpy as np

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src"), os.path.dirname(os.path.abspath(__file__))]

import main                                                                  # noqa: E402
import preprocess                                                            # noqa: E402
import stray_rule                                                            # noqa: E402
from test_wiring import PipelineCase, fake_template, write_samples           # noqa: E402
from platform_support import SYMLINKS

BOX = [10, 10, 40, 40]
SECRET = "bi_mat_42"


def png_header(width, height):
    """PNG vài chục byte khai báo width×height, không có dữ liệu điểm ảnh."""
    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00")) + chunk(b"IEND", b""))


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)
    return path


class Folders(unittest.TestCase):
    """raw/ là thư mục ảnh; ảnh ở ngoài nó không được mở."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = os.path.realpath(tmp.name)
        self.raw = os.path.join(self.dir, "raw")
        os.makedirs(os.path.join(self.raw, "a"))
        self.png = cv2.imencode(".png", np.eye(850, 1200, dtype=np.uint8) * 255)[1].tobytes()   # cỡ phiếu
        self.outside = write(os.path.join(self.dir, "x.png"), self.png)
        write(os.path.join(self.raw, "ok.png"), self.png)
        write(os.path.join(self.raw, "a", "sub.png"), self.png)
        self.bad = ("../x.png", self.outside, os.path.join(self.raw, "ok.png"), "a/../../x.png")
        self.links_inside = ()
        if SYMLINKS:
            os.symlink(self.outside, os.path.join(self.raw, "out_link.png"))
            os.symlink(os.path.join(self.raw, "ok.png"), os.path.join(self.raw, "in_link.png"))
            self.bad += ("out_link.png",)
            self.links_inside = ("in_link.png",)

    def manifest(self, name):
        data = dict(preprocess.CFG["data"], raw_dir=self.raw, labels_csv=os.path.join(self.dir, "labels", "all.csv"),
                    boxes_json=os.path.join(self.dir, "boxes.json"), processed_npz=os.path.join(self.dir, "d.npz"))
        os.makedirs(os.path.dirname(data["labels_csv"]), exist_ok=True)
        write_samples(data["labels_csv"], [(n, [], []) for n in dict.fromkeys(("ok.png", name))])
        with open(data["boxes_json"], "w", encoding="utf-8") as f:
            json.dump({name: {"boxes": [BOX] * 5, "left_band": BOX, "extra_zone": BOX}}, f)
        with open(data["labels_csv"], "w", encoding="utf-8") as f:
            f.write(f"file,label,split,group_id,o_co_danh_dau\n{name},blank,train,g0,\n")
        return mock.patch.dict(preprocess.CFG, {"data": data})

    @contextlib.contextmanager
    def outside_never_read(self):
        real_open, real_fromfile = builtins.open, np.fromfile

        seen = []                    # ghi lại rồi mới assert: read_gray bắt mọi Exception

        def check(path):
            if isinstance(path, (str, os.PathLike)) and os.path.realpath(path) == self.outside:
                seen.append(path)

        def spy_open(path, *a, **k):
            check(path)
            return real_open(path, *a, **k)

        def spy_fromfile(path, *a, **k):
            check(path)
            return real_fromfile(path, *a, **k)

        with mock.patch.object(builtins, "open", spy_open), mock.patch.object(np, "fromfile", spy_fromfile):
            try:
                yield
            finally:
                self.assertEqual(seen, [], "file ngoài thư mục ảnh đã được đọc")


class TestPathGuard(Folders):
    def test_every_manifest_caller_refuses_before_reading(self):
        callers = {"image_path": lambda n: preprocess.image_path(self.raw, n),
                   "dataset_key": lambda n: preprocess.dataset_key(),
                   "build_processed": lambda n: preprocess.build_processed(),
                   "stray_flags": lambda n: stray_rule.stray_flags(np.array([n]), self.raw, {}, None)}
        for name in self.bad:
            for caller, call in callers.items():
                with self.subTest(caller, name=name), self.manifest(name), self.outside_never_read(), \
                        self.assertRaises(ValueError) as caught:
                    call(name)
                self.assertNotIn("x.png", str(caught.exception))
                self.assertNotIn(self.dir, str(caught.exception))

    def test_build_processed_guards_its_own_read(self):
        # dataset_key đã từ chối trước; thay nó đi để kiểm tra riêng lượt đọc của build_processed.
        with self.manifest("../x.png"), mock.patch.object(preprocess, "dataset_key", return_value="k"), \
                self.outside_never_read(), self.assertRaises(ValueError):
            preprocess.build_processed()

    def test_other_drive_is_outside(self):
        with mock.patch.object(os.path, "commonpath", side_effect=ValueError(self.outside)), \
                self.assertRaises(ValueError) as caught:
            preprocess.image_path(self.raw, "ok.png")
        self.assertNotIn(self.dir, str(caught.exception))

    def test_names_inside_the_folder_work(self):
        for name in ("ok.png", "a/sub.png", "a/../ok.png", *self.links_inside):
            with self.subTest(name), self.manifest(name):
                self.assertIsNotNone(preprocess.read_gray(preprocess.image_path(self.raw, name)))
                self.assertEqual(len(preprocess.dataset_key()), 64)
                preprocess.build_processed()
                layouts = {name: {"boxes": fake_template().boxes}}
                self.assertEqual(len(stray_rule.stray_flags([name], self.raw, layouts, fake_template())), 1)


class TestPipelineGuard(PipelineCase):
    def test_main_refuses_a_name_outside_the_image_folder(self):
        outside = write(os.path.join(self.dir, "x.png"), b"khong duoc doc")
        data = self.load_dataset.return_value
        data["files"] = data["files"].astype("U64")
        data["files"][30] = "../x.png"                                   # phiếu đầu của Observed Test
        with open(os.path.join(self.dir, "all.csv"), "w", encoding="utf-8") as f:
            f.write("file,n_strays\n" + "".join(f"{n},{i % 2}\n" for i, n in enumerate(data["files"])))
        # Lượt đọc cho detections, và lượt băm ảnh (bỏ lượt trước để tới được nó).
        for label, extra in (("detections", {}), ("image_sha256", {"_detection_line": lambda *a: {}})):
            self.stubs.update(extra)
            real, real_guard, calls = main.sha256_file, main.image_path, []

            def guard(raw_dir, name):                        # 10 lượt đầu là của detections
                calls.append(name)
                if extra and len(calls) <= 10:
                    return os.path.join(raw_dir, "0.png")
                return real_guard(raw_dir, name)

            def spy(path):
                self.assertNotEqual(os.path.realpath(path), os.path.realpath(outside))
                return real(path)

            with self.subTest(label), self.pipeline(), mock.patch.object(main, "sha256_file", spy), \
                    mock.patch.object(main, "image_path", guard), mock.patch.object(main, "read_gray") as read, \
                    self.assertRaisesRegex(ValueError, "ngoài thư mục ảnh"):
                main.main()
            self.assertEqual(read.call_count, 10 if extra else 0)


class TestReadGray(Folders):
    def test_byte_size_limit_refuses_without_reading(self):
        path = os.path.join(self.raw, "ok.png")
        with mock.patch.object(preprocess, "MAX_IMAGE_BYTES", len(self.png) - 1), \
                mock.patch.object(np, "fromfile") as read, mock.patch.object(preprocess.Image, "open") as header:
            self.assertIsNone(preprocess.read_gray(path))
        read.assert_not_called()
        header.assert_not_called()
        empty = write(os.path.join(self.raw, "empty.png"), b"")
        with mock.patch.object(preprocess.Image, "open") as header:
            self.assertIsNone(preprocess.read_gray(empty))
        header.assert_not_called()
        with mock.patch.object(preprocess, "MAX_IMAGE_BYTES", len(self.png)):
            self.assertIsNotNone(preprocess.read_gray(path))

    def test_pixel_limit_refuses_without_decoding(self):
        path = os.path.join(self.raw, "ok.png")                          # 850×1200
        with mock.patch.object(preprocess, "MAX_IMAGE_PIXELS", 850 * 1200 - 1), \
                mock.patch.object(cv2, "imdecode") as decode:
            self.assertIsNone(preprocess.read_gray(path))
        decode.assert_not_called()
        with mock.patch.object(preprocess, "MAX_IMAGE_PIXELS", 850 * 1200):
            self.assertIsNotNone(preprocess.read_gray(path))

    def test_pixel_limit_is_checked_again_after_decoding(self):
        with mock.patch.object(preprocess, "MAX_IMAGE_PIXELS", 850 * 1200 - 1), \
                mock.patch.object(preprocess.Image, "open") as header:
            header.return_value.__enter__.return_value.size = (1, 1)
            self.assertIsNone(preprocess.read_gray(os.path.join(self.raw, "ok.png")))

    def test_pillow_never_decodes(self):
        # Pillow giải mã ICO ngay khi mở file.
        png = cv2.imencode(".png", np.zeros((60, 60), np.uint8))[1].tobytes()
        entry = struct.pack("<BBBBHHII", 60, 60, 0, 0, 1, 8, len(png), 22)
        path = write(os.path.join(self.raw, "i.png"), struct.pack("<HHH", 0, 1, 1) + entry + png)
        from PIL import ImageFile
        with mock.patch.object(ImageFile.ImageFile, "load", side_effect=AssertionError("Pillow đã giải mã")) as load:
            self.assertIsNone(preprocess.read_gray(path))
            for ext in (".png", ".jpg", ".bmp", ".tif"):
                ok = write(os.path.join(self.raw, "h" + ext), cv2.imencode(ext, np.zeros((8, 8), np.uint8))[1])
                self.assertIsNotNone(preprocess.read_gray(ok))
        load.assert_not_called()

    def test_unreadable_files_give_none_and_print_no_path(self):
        jpg = cv2.imencode(".jpg", np.eye(60, dtype=np.uint8) * 255)[1].tobytes()
        files = {"empty": b"", "text": b"not an image", "cut_png": self.png[:len(self.png) // 2],
                 "cut_jpg": jpg[:len(jpg) // 2], "warn": png_header(10000, 10000),    # Pillow cảnh báo
                 "bomb": png_header(60000, 60000)}                                      # Pillow báo lỗi
        paths = [write(os.path.join(self.raw, f"{SECRET}_{k}.png"), v) for k, v in files.items()]
        paths += [os.path.join(self.raw, f"{SECRET}_missing.png"), os.path.join(self.raw, "a")]
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import preprocess\n"
                "print([preprocess.read_gray(p) is None for p in sys.argv[2:]])")
        run = subprocess.run([sys.executable, "-c", code, os.path.join(MODULE, "src"), *paths],
                             capture_output=True, text=True, timeout=120, encoding="utf-8")
        self.assertEqual(run.stdout, f"{[True] * len(paths)}\n", run.stderr)
        for word in (SECRET, self.dir, "Traceback", "Warning"):
            self.assertNotIn(word, run.stderr)

    def test_non_ascii_path_loads(self):
        path = write(os.path.join(self.raw, "phiếu_ảnh.png"), self.png)
        self.assertIsNotNone(preprocess.read_gray(path))

    def test_arrays_are_identical_to_imread(self):
        rng = np.random.default_rng(0)
        for ext in (".png", ".jpg"):
            path = os.path.join(self.raw, "r" + ext)
            cv2.imwrite(path, rng.integers(0, 256, (85, 120, 3), np.uint8))
            np.testing.assert_array_equal(preprocess.read_gray(path), cv2.imread(path, cv2.IMREAD_GRAYSCALE))

    def test_stop_error_gives_the_row_not_the_name(self):
        write(os.path.join(self.raw, f"{SECRET}.png"), b"")
        calls = {"build_processed": preprocess.build_processed,
                 "stray_flags": lambda: stray_rule.stray_flags([f"{SECRET}.png"], self.raw, {}, None)}
        for caller, call in calls.items():
            with self.subTest(caller), self.manifest(f"{SECRET}.png"), self.assertRaises(ValueError) as caught:
                call()
            self.assertIn("dòng 1", str(caught.exception))
            self.assertNotIn(SECRET, str(caught.exception))


class TestUnusableManifestRows(Folders):
    """Lỗi chỉ nêu số dòng của manifest, không nêu tên hay đường dẫn."""

    def rows(self, name, marked=""):
        patch = self.manifest(name)
        with open(os.path.join(self.dir, "labels", "all.csv"), "w", encoding="utf-8") as f:
            f.write(f"file,label,split,group_id,o_co_danh_dau\nok.png,blank,train,g0,\n{name},blank,train,g1,{marked}\n")
        return patch

    def assert_row_error(self, call):
        with self.assertRaises(ValueError) as caught:
            call()
        text = str(caught.exception)
        self.assertIn("dòng 2", text)
        for word in (SECRET, self.dir):
            self.assertNotIn(word, text)

    def test_dataset_key_refuses_an_oversized_file_without_reading_it(self):
        big = write(os.path.join(self.raw, f"{SECRET}.png"), self.png + b"\0")
        real_open = builtins.open

        def spy(path, *a, **k):
            self.assertNotIn(path, (big, os.path.join(self.raw, "ok.png")), "ảnh đã được đọc")
            return real_open(path, *a, **k)

        with self.rows(f"{SECRET}.png"), mock.patch.object(preprocess, "MAX_IMAGE_BYTES", len(self.png)), \
                mock.patch.object(builtins, "open", spy):
            self.assert_row_error(preprocess.dataset_key)
        with self.rows(f"{SECRET}.png"), mock.patch.object(preprocess, "MAX_IMAGE_BYTES", len(self.png) + 1):
            self.assertEqual(len(preprocess.dataset_key()), 64)

    def test_dataset_key_refuses_what_is_no_regular_file(self):
        os.mkdir(os.path.join(self.raw, f"{SECRET}_dir"))
        for name in (f"{SECRET}_missing.png", f"{SECRET}_dir", SECRET * 40):
            with self.subTest(name[:20]), self.rows(name):
                self.assert_row_error(preprocess.dataset_key)

    def test_layout_errors_give_the_row_not_the_name(self):
        name = f"{SECRET}.png"
        write(os.path.join(self.raw, name), self.png)
        good = {"boxes": [BOX] * 5, "left_band": BOX, "extra_zone": BOX}
        cases = {"missing ROI": (None, ""), "wrong boxes": (dict(good, boxes=[]), ""),
                 "index out of range": (good, "9")}
        for label, (layout, marked) in cases.items():
            with self.subTest(label), self.rows(name, marked):
                with open(os.path.join(self.dir, "boxes.json"), "w", encoding="utf-8") as f:
                    json.dump({"ok.png": good, **({name: layout} if layout else {})}, f)
                self.assert_row_error(preprocess.build_processed)


class TestNoImread(unittest.TestCase):
    def test_production_code_does_not_call_imread(self):
        found = [str(path) for path in pathlib.Path(os.path.normpath(MODULE)).rglob("*.py")
                 if "tests" not in path.parts
                 for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig")))
                 if isinstance(node, ast.Attribute) and node.attr == "imread"]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
