"""WP-C: bộ sinh không để lộ nhãn qua nét vẽ, hướng dịch, số ô gạch hay cách chạy.

Ảnh sinh ra là GIẢ LẬP, chỉ ghi vào thư mục tạm. Mẫu phiếu là bản vẽ nghiên cứu của dự án,
KHÔNG phải mẫu phiếu bầu cử chính thức. Cần DejaVu Serif trong /usr/share/fonts.
"""
import collections
import contextlib
import hashlib
import inspect
import io
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import PIL

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATASET = os.path.join(REPO, "dataset")
sys.path.insert(0, DATASET)
import generate_valid as gv  # noqa: E402
from platform_support import SYMLINKS

gd = gv.gd
TEMPLATE_SHA256 = "124fe958d1dea0faea0fddbac9cf713abe417ce07c6a9908abd60add33ca3363"  # hàm ở baseline f804931
FIELDS = ("ho_ten", "ngay_sinh", "gioi_tinh", "noi_cu_tru_1", "noi_cu_tru_2",
          "so_can_cuoc", "so_the_cu_tri", "khu_vuc_bo_phieu", "xa_phuong", "tinh_tp")
N = 100


def _samples(label, diff, n=N, seed=11):
    """n mẫu ĐÃ ĐƯỢC NHẬN (qua oracle) của một nhãn và một mức."""
    random.seed(seed)
    rng = np.random.default_rng(seed)
    _, boxes = gd.draw_ballot_template(gd.CANDIDATE_NAMES, dict.fromkeys(FIELDS, "TEST"))
    stats = collections.Counter()
    out = []
    for _ in range(n):
        marks, case, res = gd._make_sample(label, diff, int(rng.integers(gd.NC)), None, boxes, rng, stats)
        # Bỏ mask (mỗi cái 1 MB): giữ cả nghìn mask làm bộ kiểm thử tốn vài GB.
        out.append(([{"spec": m["spec"], "weight": m["weight"]} for m in marks], case, res))
    return boxes, out


def _strokes(samples, role):
    return [m["spec"] for marks, _, res in samples for m, r in zip(marks, res["roles"])
            if r[0] == role and m["spec"]["render"] == "line"]


def _one_split(a, b):
    """Balanced accuracy cao nhất của một phép chia (ngưỡng hoặc một-giá-trị) giữa hai nhóm."""
    best = 0.5
    for t in set(a) | set(b):
        for test in ((lambda v: v <= t), (lambda v: v == t)):
            gap = np.mean([test(v) for v in a]) - np.mean([test(v) for v in b])
            best = max(best, 0.5 + abs(gap) / 2)
    return float(best)


def _files(root):
    out = {}
    for base, _, names in os.walk(root):
        for name in names:
            with open(os.path.join(base, name), "rb") as stream:
                out[os.path.relpath(os.path.join(base, name), root)] = hashlib.sha256(stream.read()).hexdigest()
    return out


def _quiet(func, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return func(*args, **kwargs)


class TestSameStrokes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # hard: "slash" chỉ khoảng 1% số nét, nên 100 phiếu thì hai vai có đủ cùng bộ hình hay không là may rủi.
        cls.data = {(label, d): _samples(label, d, 600 if d == "hard" else N)[1]
                    for d in gd.DIFFS for label in ("valid", "wrong_mark")}

    def test_width_alpha_and_shape_do_not_tell_stray_from_vote(self):
        for diff in gd.DIFFS:
            votes = _strokes(self.data["valid", diff], "vote")
            strays = _strokes(self.data["wrong_mark", diff], "stray")
            for key in ("width", "alpha", "shape"):
                with self.subTest(diff=diff, key=key):
                    a, b = [s[key] for s in votes], [s[key] for s in strays]
                    self.assertEqual(set(a), set(b))
                    self.assertLessEqual(_one_split(a, b), 0.60)
            with self.subTest(diff=diff, key="scale"):
                self.assertLessEqual(_one_split([round(s["s"], 1) for s in votes],
                                                [round(s["s"], 1) for s in strays]), 0.60)

    def test_width_and_alpha_together_per_sheet(self):
        # Trung bình cả phiếu (đúng như cột mark_thickness, mark_opacity).
        for diff in gd.DIFFS:
            for key in ("mark_thickness", "mark_opacity"):
                with self.subTest(diff=diff, key=key):
                    a, b = [[v for v in (gd._mark_metadata(m, r, [(0, 0, 1, 1)])[key]
                                         for m, _, r in self.data[label, diff]) if v is not None]
                            for label in ("valid", "wrong_mark")]
                    self.assertLessEqual(_one_split(a, b), 0.60)

    def test_number_of_marks_follows_the_votes(self):
        for diff in gd.DIFFS:
            a, b = [[sum(r[0] in ("vote", "stray") for r in res["roles"])
                     for _, _, res in self.data[label, diff]] for label in ("valid", "wrong_mark")]
            with self.subTest(diff=diff):
                self.assertLessEqual(_one_split(a, b), 0.60)

    def test_corrective_strike_is_as_frequent_in_both_labels(self):
        a, b = [[len(res["struck"]) for _, _, res in self.data[label, "hard"]] for label in ("valid", "wrong_mark")]
        for struck in (a, b):
            self.assertTrue(0.25 <= np.mean(struck) <= 0.55 and set(struck) == {0, 1}, np.mean(struck))
        self.assertLessEqual(_one_split(a, b), 0.60)

    def test_extra_text_is_not_one_typed_look(self):
        boxes, samples = _samples("wrong_mark", "easy")
        texts = [s for s in (m["spec"] for marks, _, _ in samples for m in marks) if s["render"] == "text"]
        zone = gd.layout_shapes(boxes)[1]
        for t in texts:   # mực nằm trọn trong vùng ghi thêm
            rows, cols = np.nonzero(gd._render(t)["mask"])
            self.assertTrue(zone[0] <= cols.min() and cols.max() < zone[2] and
                            zone[1] <= rows.min() and rows.max() < zone[3], (t, cols.min(), rows.min(), rows.max()))
        for key in ("size", "angle", "alpha"):
            self.assertGreater(len({t[key] for t in texts}), 2, key)
        self.assertGreater(len({t["pos"][0] for t in texts}), 10)
        self.assertGreater(len({t["pos"][1] for t in texts}), 10)
        forms = {"plus" if t["text"].startswith("+ ") else "initials" if t["text"].endswith(".") else
                 "note" if t["text"].startswith(gd.EXTRA_NOTES) else "name" for t in texts}
        self.assertEqual(forms, {"plus", "name", "note", "initials"})
        # Tên ghi thêm không thể trùng cử tri (tên riêng lấy từ danh sách khác) hay ứng viên.
        self.assertFalse(set(gd.EXTRA_GIVEN) & set(gd.FIRST_MALE + gd.FIRST_FEMALE))
        for t in texts:
            self.assertFalse(any(name in t["text"] for name in gd.CANDIDATE_NAMES), t["text"])


class TestShiftsAndErasure(unittest.TestCase):
    def test_boundary_shifts_go_in_two_dimensions(self):
        for label, role, windows in (("valid", "vote", [(.93, .98)]), ("multi_mark", "vote", [(.93, .98)]),
                                     ("wrong_mark", "stray", [(.78, .82), (.18, .22)])):
            boxes, samples = _samples(label, "boundary", 40)
            if role == "stray":
                specs = _strokes(samples, role)
            else:  # phiếu bầu cũng có độ lệch nhỏ: lấy đúng dấu bị dịch ra mép
                specs = [marks[0 if label == "valid" else -1]["spec"] for marks, _, _ in samples]
            shifts = [(s["box"], s) for s in specs]
            with self.subTest(label):
                self.assertEqual(len(shifts), 40)
                self.assertEqual({(s["dx"] > 0, s["dy"] > 0) for _, s in shifts if s["dx"] and s["dy"]},
                                 {(True, True), (True, False), (False, True), (False, False)})
                self.assertGreater(np.mean([abs(s["dy"]) > 1 for _, s in shifts]), 0.5)
                for i, spec in shifts:
                    ratio = gd._inside_ratio(gd._render(spec), boxes[i])
                    self.assertTrue(any(lo <= ratio <= hi for lo, hi in windows), ratio)
                self.assertGreater(len({s["shape"] for _, s in shifts}), 3)

    def test_partly_outside_stray_does_not_land_in_another_box(self):
        boxes, samples = _samples("wrong_mark", "boundary", 200)
        strays = _strokes(samples, "stray")
        self.assertEqual(gd.STRAY_OTHER_MAX, 0.20)   # ghim giá trị: nới quy tắc vẽ phải sửa cả kiểm thử
        for spec in strays:
            mark = gd._render(spec)
            for i, box in enumerate(boxes):
                if i != spec["box"]:
                    self.assertLessEqual(gd._inside_ratio(mark, box), gd.STRAY_OTHER_MAX)
        for near, far in ((0.0, 0.5), (0.5, 1.0)):   # hai ca: 80% ngoài ô và 20% ngoài ô
            case = [s for s in strays if near < gd._inside_ratio(gd._render(s), boxes[s["box"]]) <= far]
            quadrants = collections.Counter((s["dx"] > 0, s["dy"] > 0) for s in case)
            self.assertEqual(len(quadrants), 4)
            self.assertGreaterEqual(min(quadrants.values()), 0.10 * len(case), quadrants)
            angles = sorted(math.atan2(s["dy"], s["dx"]) for s in case)
            gaps = np.diff(angles + [angles[0] + 2 * math.pi])
            self.assertLess(max(gaps), math.pi / 2)   # hướng đứng hiếm (chỉ từ ô đầu, ô cuối)

    def test_boundary_mark_count_varies(self):
        for label, counts in (("valid", {1, 2, 3}), ("multi_mark", {4, 5})):
            _, samples = _samples(label, "boundary", 24)
            self.assertEqual({len(res["votes"]) for _, _, res in samples}, counts, label)

    def test_erased_boundary_strikes_four_boxes_in_half_of_the_sheets(self):
        _, samples = _samples("erased", "boundary", 80)
        counts = collections.Counter(len(res["struck"]) for _, _, res in samples)
        self.assertEqual(set(counts), {4, 5})
        self.assertTrue(25 <= counts[4] <= 55, counts)
        four = [res for _, _, res in samples if len(res["struck"]) == 4]
        self.assertEqual({res["label"] for res in four}, {"erased"})
        self.assertEqual({i for res in four for i in range(gd.NC) if i not in res["struck"]}, set(range(gd.NC)))
        for marks, _, res in samples:   # ô không bị gạch phải để trống
            if len(res["struck"]) == 4:
                free = (set(range(gd.NC)) - set(res["struck"])).pop()
                self.assertNotIn(("vote", free), res["roles"])
                self.assertEqual(res["votes"], [])
        self.assertEqual(gd.STRIKE_COUNT, 4)

    def test_oracle_docstring_says_what_the_erase_hint_is(self):
        self.assertIn('hint="erase"', gd.oracle.__doc__)


def _strikes(marks):
    """Spec của các nét gạch theo ô (không tính đường kẻ cả phiếu ở erased_easy)."""
    return [m["spec"] for m in marks if m["spec"]["hint"] == "erase" and m["spec"]["box"] is not None]


def _outside_ink(spec, box):
    """Mực nằm ngoài ô, tính cả đường viền là trong ô (PIL vẽ viền tới x2, y2)."""
    mark = gd._render(spec)
    return mark["weight"] - gd._ink_in(mark["mask"], (box[0], box[1], box[2] + 1, box[3] + 1))


class TestStrikeStyles(unittest.TestCase):
    WINDOWS = {"easy": (.35, .6), "medium": (.25, .4), "hard": (.3, .6), "boundary": (.2, .25)}

    @classmethod
    def setUpClass(cls):
        runs = {d: _samples("erased", d, 80) for d in gd.DIFFS}
        cls.boxes = runs["easy"][0]
        cls.erased = {d: run[1] for d, run in runs.items()}

    def test_every_style_appears_at_every_level_with_a_fair_share(self):
        pooled = collections.Counter()
        for diff, samples in self.erased.items():
            counts = collections.Counter(_strikes(marks)[0]["shape"] for marks, _, _ in samples)
            pooled += counts
            with self.subTest(diff):
                self.assertEqual(set(counts), set(gd.STRIKE_STYLES))
                self.assertTrue(all(0.07 <= c / len(samples) <= 0.35 for c in counts.values()), counts)
        for style, count in pooled.items():   # 320 phiếu: lệch quá 1/5 ± 0.07 là kiểu bị loại âm thầm
            self.assertTrue(0.13 <= count / sum(pooled.values()) <= 0.27, (style, pooled))

    def test_one_sheet_has_one_style(self):
        for diff, samples in self.erased.items():
            with self.subTest(diff):
                self.assertEqual({len({s["shape"] for s in _strikes(marks)}) for marks, _, _ in samples}, {1})

    def test_style_does_not_tell_the_label(self):
        groups = [[s["shape"] for marks, _, res in _samples(label, "hard", 300)[1] if res["struck"]
                   for s in _strikes(marks)] for label in ("valid", "wrong_mark")]
        groups.append([_strikes(marks)[0]["shape"] for d in gd.DIFFS for marks, _, _ in self.erased[d]])
        for group in groups:
            self.assertGreater(len(group), 90)
            self.assertEqual(set(group), set(gd.STRIKE_STYLES))
        for i, j in ((0, 1), (0, 2), (1, 2)):
            self.assertLessEqual(_one_split(groups[i], groups[j]), 0.60, (i, j))

    def test_counting_boxes_crossed_at_the_edge_no_longer_finds_every_erased_sheet(self):
        crossed = [len({s["box"] for s in _strikes(marks) if _outside_ink(s, self.boxes[s["box"]]) > 2})
                   for samples in self.erased.values() for marks, _, _ in samples]
        self.assertGreater(np.mean([c < 4 for c in crossed]), 0.20)
        self.assertGreater(np.mean([c >= 4 for c in crossed]), 0.20)

    def test_crosses_reach_the_box_edge_and_small_vote_shapes_stay_inside(self):
        crosses = [s for samples in self.erased.values() for marks, _, _ in samples for s in _strikes(marks)
                   if s["shape"] in ("x", "diagonal")]
        self.assertGreater(len(crosses), 100)
        for spec in crosses:
            x1, y1, x2, y2 = self.boxes[spec["box"]]
            for x, y in (p for pl in spec["polylines"] for p in (pl[0], pl[-1])):
                self.assertTrue((x <= x1 or x >= x2) and (y <= y1 or y >= y2), (spec, x, y))
                self.assertTrue(x1 - 6 <= x <= x2 + 6 and y1 - 6 <= y <= y2 + 6, (spec, x, y))
        for label in ("valid", "wrong_mark"):
            boxes, samples = _samples(label, "medium", 60)
            seen = set()
            for role in ("vote", "stray"):
                for spec in _strokes(samples, role):
                    seen.add((role, spec["shape"]))
                    if role == "vote" and spec["shape"] in ("x", "hand_x", "slash"):
                        x1, y1, x2, y2 = boxes[spec["box"]]
                        for x, y in (p for pl in spec["polylines"] for p in pl):
                            self.assertTrue(x1 < x - spec["dx"] < x2 and y1 < y - spec["dy"] < y2, spec)
            role = "vote" if label == "valid" else "stray"
            self.assertLessEqual({(role, "hand_x"), (role, "long_tick")}, seen)

    def test_single_strikes_fill_the_level_window(self):
        widest = {"line": 11, "diagonal": 8}     # một nét: cửa sổ thấp hơn, bề rộng còn giống nét bút
        corrected = _samples("valid", "hard", 40)[1]
        for diff, window, samples in [(d, self.WINDOWS[d], self.erased[d]) for d in gd.DIFFS] \
                + [("corrected", (.35, .6), corrected)]:
            for marks, _, res in samples:
                for spec in _strikes(marks):
                    box = self.boxes[spec["box"]]
                    fill = gd._ink_in(gd._render(spec)["mask"], box) / gd._area(box)
                    low, high = (.20, .30) if spec["shape"] in widest and window[0] > .20 else window
                    self.assertTrue(low <= fill <= high, (diff, spec, fill))
                    self.assertLessEqual(spec["width"], widest.get(spec["shape"], 14), (diff, spec))
                for i in res["struck"]:
                    self.assertGreaterEqual(res["struck_ink"][i], gd.STRIKE_INK)


class TestRunContract(unittest.TestCase):
    def test_template_is_byte_identical(self):
        source = inspect.getsource(gd.draw_ballot_template).encode("utf-8")
        self.assertEqual(hashlib.sha256(source).hexdigest(), TEMPLATE_SHA256)

    def test_same_seed_same_files_in_two_processes_and_valid_set_is_disjoint(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            for out in (first, second):
                subprocess.run([sys.executable, os.path.join(DATASET, "generate_dataset.py"),
                                "--samples-per-class", "2", "--out", out], check=True, capture_output=True)
            files = _files(first)
            self.assertEqual(files, _files(second))
            with open(os.path.join(first, "data", "metadata", "rules.json"), encoding="utf-8") as stream:
                rules = json.load(stream)
            self.assertEqual(rules["version"], "4.0")
            self.assertEqual((rules["pillow"], rules["numpy"]), (PIL.__version__, np.__version__))
            for weight, bold in (("regular", False), ("bold", True)):
                with open(gd.get_font(20, bold).path, "rb") as stream:
                    digest = hashlib.sha256(stream.read()).hexdigest()
                self.assertEqual(rules["fonts"][weight],
                                 {"file": os.path.basename(gd.get_font(20, bold).path), "sha256": digest})
            with tempfile.TemporaryDirectory() as third:
                _quiet(gv.generate_valid, third, n=2)
                valid = _files(third)
                images = {h for p, h in files.items() if p.startswith(os.path.join("data", "raw"))}
                self.assertFalse(images & set(valid.values()))
            self.assertEqual(gv.VALID_SEED, 1042)

    def test_data_with_content_is_refused_before_any_write(self):
        for sub in ("raw", "labels", "metadata", "preview", "valid_500"):
            with self.subTest(sub), tempfile.TemporaryDirectory() as out:
                os.makedirs(os.path.join(out, "data", sub))
                with open(os.path.join(out, "data", sub, "keep.txt"), "w", encoding="utf-8") as stream:
                    stream.write("old")
                with self.assertRaises(FileExistsError):
                    _quiet(gd.generate, out, 4)
                self.assertEqual(list(_files(out)), [os.path.join("data", sub, "keep.txt")])
                self.assertEqual(os.listdir(os.path.join(out, "data")), [sub])

    def test_file_or_broken_link_in_place_of_a_sub_folder_is_refused_before_any_write(self):
        for kind in ("file", "broken link") if SYMLINKS else ("file",):
            with self.subTest(kind), tempfile.TemporaryDirectory() as out:
                data = os.path.join(out, "data")
                os.makedirs(data)
                if kind == "file":
                    open(os.path.join(data, "preview"), "w", encoding="utf-8").close()
                else:
                    os.symlink(os.path.join(out, "nowhere"), os.path.join(data, "preview"))
                with self.assertRaises(FileExistsError):
                    _quiet(gd.generate, out, 2)
                self.assertEqual(os.listdir(data), ["preview"])

    def test_mark_size_is_not_a_feature(self):
        self.assertIn("mark_size", gd.FORBIDDEN_FEATURES)

    def test_font_dir_uses_exactly_its_two_files(self):
        font = gd.get_font(20).path
        if os.name == "nt" and not os.path.basename(font).startswith("DejaVu"):
            self.skipTest("máy Windows không có font DejaVu")
        dejavu = os.path.dirname(font)
        with tempfile.TemporaryDirectory() as fonts, tempfile.TemporaryDirectory() as out:
            shutil.copy(os.path.join(dejavu, "DejaVuSerif.ttf"), fonts)
            with self.assertRaises(FileNotFoundError):
                _quiet(gd.generate, out, 4, font_dir=fonts)
            self.assertEqual(os.listdir(out), [])
            # File có đúng tên nhưng không nạp được: không được lặng lẽ lấy font hệ thống cùng tên.
            with open(os.path.join(fonts, "DejaVuSerif-Bold.ttf"), "wb") as stream:
                stream.write(b"junk")
            with self.assertRaises(OSError):
                _quiet(gd.generate, out, 4, font_dir=fonts)
            self.assertEqual(os.listdir(out), [])
            shutil.copy(os.path.join(dejavu, "DejaVuSerif-Bold.ttf"), fonts)
            argv = ["generate_dataset.py", "--samples-per-class", "2", "--out", out, "--font-dir", fonts]
            with mock.patch.object(sys, "argv", argv):
                _quiet(gd._cli)
            self.assertNotEqual(os.path.dirname(gd.get_font(20).path), fonts)   # generate đã trả lại
            with open(os.path.join(out, "data", "metadata", "rules.json"), encoding="utf-8") as stream:
                self.assertEqual(sorted(f["file"] for f in json.load(stream)["fonts"].values()),
                                 ["DejaVuSerif-Bold.ttf", "DejaVuSerif.ttf"])
            try:
                gd.use_font_dir(fonts)
                self.assertEqual([os.path.dirname(gd.get_font(20, b).path) for b in (False, True)], [fonts, fonts])
            finally:
                gd.use_font_dir(None)


if __name__ == "__main__":
    unittest.main()
