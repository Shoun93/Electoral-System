"""A05-L: chuỗi prev_sha256 cho TEST_OBSERVED.json và metrics_log.json.
Mọi ca chạy cho cả hai sổ, chỉ dùng thư mục tạm."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import manifest as mf                                          # noqa: E402
from monitor import check_drift, log_run                       # noqa: E402

MARK = "SECRET-CONTENT-MARK"


class Registry:
    """Một sổ: file, hàm thêm mục thứ n, và mọi hàm đọc."""

    def __init__(self, d, name):
        self.d, self.name = d, name
        self.path = os.path.join(d, name)

    def add(self, n):
        if self.name == "TEST_OBSERVED.json":
            mf.register_test_read(self.d, f"RUN-{n}", MARK)
        else:
            log_run({"run_id": f"RUN-{n}", "note": MARK, "hybrid_acc": 0.9}, self.path)

    def readers(self):
        if self.name == "TEST_OBSERVED.json":
            return [lambda: mf.read_test_registry(self.d)]
        return [lambda: check_drift(self.path)]

    def load(self):
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def dump(self, entries):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(entries, f)

    def raw(self):
        with open(self.path, "rb") as f:
            return f.read()


def edited(entries, i, key):
    out = [dict(e) for e in entries]
    out[i][key] = "EDITED"
    return out


class TestRegistryChain(unittest.TestCase):
    def each(self):
        for name in ("TEST_OBSERVED.json", "metrics_log.json"):
            with self.subTest(registry=name), tempfile.TemporaryDirectory() as d:
                yield Registry(d, name)

    def chain(self, reg, count=3):
        for n in range(count):
            reg.add(n)
        return reg.load()

    def assert_rejected(self, reg, index=None):
        """Mọi hàm đọc và hàm thêm đều dừng; byte của file giữ nguyên."""
        before = reg.raw()
        for call in [*reg.readers(), lambda: reg.add(99)]:
            with self.assertRaises(mf.RegistryIntegrityError) as ctx:
                call()
            message = str(ctx.exception)
            self.assertIn(reg.name, message)
            for leaked in (MARK, "RUN-", "EDITED", reg.d):
                self.assertNotIn(leaked, message)
            if index is not None:
                self.assertIn(f"mục {index}", message)
        self.assertEqual(reg.raw(), before)
        self.assertEqual(os.listdir(reg.d), [reg.name])

    def test_each_entry_hashes_all_earlier_entries(self):
        for reg in self.each():
            entries = self.chain(reg)
            for i, entry in enumerate(entries):
                self.assertEqual(entry["prev_sha256"], mf._entries_sha256(entries[:i]))
            for read in reg.readers():
                read()
        # Dạng canonical được cố định: file đã ghi phải đọc được mãi.
        self.assertEqual(mf._entries_sha256([{"b": "ô", "a": 1}]),
                         hashlib.sha256('[{"a":1,"b":"ô"}]'.encode("utf-8")).hexdigest())

    def test_ac1_ac2_edited_earlier_entry(self):
        for reg in self.each():
            entries = self.chain(reg)
            for i in (0, 1):
                for key in entries[i]:
                    reg.dump(edited(entries, i, key))
                    self.assert_rejected(reg)

    def test_ac1_ac2_deleted_swapped_inserted(self):
        for reg in self.each():
            a, b, c = self.chain(reg)
            for index, damaged in [(0, [b, c]), (1, [a, c]), (0, [b, a, c]), (1, [a, c, b]),
                                   (1, [a, a, b, c]), (1, [a, {"run_id": "EDITED"}, b, c]),
                                   (3, [a, b, c, {"run_id": "EDITED"}])]:
                reg.dump(damaged)
                self.assert_rejected(reg, index)

    def test_ac3_old_file_without_field(self):
        for reg in self.each():
            old = [{"run_id": "RUN-A", "note": MARK}, {"run_id": "RUN-B", "note": MARK}]
            reg.dump(old)
            for read in reg.readers():
                read()
            reg.add(0)
            reg.add(1)
            entries = reg.load()
            self.assertEqual(entries[:2], old)
            self.assertEqual(entries[2]["prev_sha256"], mf._entries_sha256(old))
            for read in reg.readers():
                read()
            for damaged in (edited(entries, 0, "note"), edited(entries, 1, "note"), entries[1:]):
                reg.dump(damaged)
                self.assert_rejected(reg)

    def test_ac4_field_removed_after_start(self):
        for reg in self.each():
            entries = self.chain(reg)
            for i in (1, 2):
                damaged = [dict(e) for e in entries]
                del damaged[i]["prev_sha256"]
                reg.dump(damaged)
                self.assert_rejected(reg, i)

    def test_ac1_ac2_not_a_list_of_objects(self):
        for reg in self.each():
            for content in (b'{"note": "EDITED"}', b'"EDITED"', b"null", b"", b'[{"note": "EDITED"',
                            b"\xff\xfe", b'[{"note": "\\ud800"}, {"prev_sha256": "EDITED"}]'):
                with open(reg.path, "wb") as f:
                    f.write(content)
                self.assert_rejected(reg)
            for index, damaged in [(0, ["EDITED"]), (1, [{}, ["EDITED"]]), (0, [None])]:
                reg.dump(damaged)
                self.assert_rejected(reg, index)

    def test_ac5_failed_write_keeps_old_file(self):
        for reg in self.each():
            self.chain(reg, 2)
            before = reg.raw()
            with mock.patch("os.replace", side_effect=OSError("disk")), self.assertRaises(OSError):
                reg.add(2)
            self.assertEqual(reg.raw(), before)

    def test_ac6_known_limit_deleted_newest_entry_is_not_detected(self):
        for reg in self.each():
            reg.dump(self.chain(reg)[:-1])
            for read in reg.readers():
                read()
            reg.add(3)
            self.assertEqual(len(reg.load()), 3)

    def test_ac8_return_values(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "new", "metrics_log.json")
            old = os.umask(0o077)      # như main(): thư mục log_run tạo mới phải riêng tư thì sổ mới được ghi
            self.addCleanup(os.umask, old)
            self.assertEqual(log_run({"hybrid_acc": 0.9}, path),
                             [{"hybrid_acc": 0.9, "run_index": 0, "prev_sha256": mf._entries_sha256([])}])
            self.assertFalse(check_drift(path))
            self.assertEqual([r["run_index"] for r in log_run({"hybrid_acc": 0.9}, path)], [0, 1])
            self.assertFalse(check_drift(path))
            log_run({"hybrid_acc": 0.5}, path)
            self.assertTrue(check_drift(path))
            with self.assertRaises(FileNotFoundError):
                check_drift(os.path.join(d, "missing.json"))


if __name__ == "__main__":
    unittest.main()
