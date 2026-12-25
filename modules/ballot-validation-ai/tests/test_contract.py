"""Kiểm thử hợp đồng I01a cho `fabric_batch.json` (T-CON-01, T-CON-02; I01a-AC-01 đến AC-09).

Chỉ dùng dữ liệu tổng hợp cố định: không kiểm tra đầu ra của pipeline thật (thuộc WP A02).
Mỗi trường hợp chạy qua hai bộ kiểm tra độc lập: `check_contract` (viết tay theo
docs/contracts/fabric_batch.schema.json, không dùng thư viện JSON Schema — Q-6) và
`fabric_integration.verify_batch_parity`.

Chạy: python -m unittest tests/test_contract.py -v
"""
import contextlib
import copy
import hashlib
import io
import itertools
import json
import os
import re
import sys
import unittest
from unittest import mock

MODULE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(MODULE_DIR, "src"))

import commitment as cm                 # noqa: E402
import fabric_integration as fi         # noqa: E402
import merkle                           # noqa: E402

SCHEMA_PATH = os.path.join(MODULE_DIR, "..", "..", "docs", "contracts", "fabric_batch.schema.json")
with open(SCHEMA_PATH, encoding="utf-8") as f:
    SCHEMA = json.load(f)

# Thứ tự đầu vào cố định, chưa sắp xếp.
COMMITS = [hashlib.sha256(f"i01a-fixture-{i}".encode()).hexdigest() for i in range(5)]


def check_contract(artifact):
    """Áp dụng các quy tắc nêu trong file schema; vi phạm thì ValueError."""
    props = SCHEMA["properties"]
    if type(artifact) is not dict:
        raise ValueError("artifact phải là object")
    missing = set(SCHEMA["required"]) - set(artifact)
    if missing:
        raise ValueError(f"thiếu trường: {sorted(missing)}")
    unknown = set(artifact) - set(props)
    if unknown:
        raise ValueError(f"trường không khai báo: {sorted(unknown)}")
    version = artifact["schema_version"]
    if type(version) is not int or version != props["schema_version"]["const"]:
        raise ValueError(f"schema_version không hợp lệ: {version!r}")
    for name in ("batch_id", "set_id"):
        if type(artifact[name]) is not str or not artifact[name]:
            raise ValueError(f"{name} phải là chuỗi không rỗng")
    refs = artifact["refs"]
    if type(refs) is not list or not refs:
        raise ValueError("refs phải là danh sách không rỗng")
    for r in refs:
        # fullmatch: `$` trong Python còn khớp trước ký tự xuống dòng cuối chuỗi.
        if type(r) is not str or not re.fullmatch(props["refs"]["items"]["pattern"], r):
            raise ValueError(f"ref phải là hex chữ thường 64 ký tự: {r!r}")
    if len(set(refs)) != len(refs):
        raise ValueError("ref trùng lặp")
    if refs != sorted(refs):
        raise ValueError("refs vi phạm quy tắc thứ tự I01a")
    if type(artifact["count"]) is not int or artifact["count"] != len(refs):
        raise ValueError("count không khớp len(refs)")
    if "expected_root_local_only" in artifact and artifact["expected_root_local_only"] != merkle.root(refs):
        raise ValueError("expected_root_local_only không khớp merkle.root(refs)")
    return True


def make_artifact(refs=None, **changes):
    """Artifact tổng hợp hợp lệ, không có root; `changes` ghi đè hoặc thêm trường."""
    refs = sorted(COMMITS) if refs is None else refs
    return {"schema_version": 1, "batch_id": "synthetic-batch", "set_id": "set-synthetic-batch",
            "refs": refs, "count": len(refs), **changes}


class ContractCase(unittest.TestCase):
    CHECKS = (check_contract, fi.verify_batch_parity)

    def assert_accepted(self, artifact, label=""):
        for check in self.CHECKS:
            with self.subTest(label, check=check.__name__):
                self.assertTrue(check(artifact))

    def assert_rejected(self, artifact, error, label=""):
        for check in self.CHECKS:
            with self.subTest(label, check=check.__name__):
                with self.assertRaisesRegex(ValueError, error):
                    check(artifact)


class TestI01aContract(ContractCase):
    def test_schema_file_states_the_approved_fields_t_con_01(self):
        props = SCHEMA["properties"]
        self.assertIs(SCHEMA["additionalProperties"], False)
        self.assertEqual(set(SCHEMA["required"]), {"schema_version", "batch_id", "set_id", "refs", "count"})
        self.assertEqual(set(props) - set(SCHEMA["required"]), {"expected_root_local_only"})
        self.assertEqual(props["schema_version"]["type"], "integer")
        self.assertIs(type(props["schema_version"]["const"]), int)
        self.assertEqual(props["schema_version"]["const"], 1)
        self.assertEqual(props["count"]["type"], "integer")
        self.assertEqual((props["refs"]["minItems"], props["refs"]["uniqueItems"]), (1, True))
        for item in (props["refs"]["items"], props["expected_root_local_only"]):
            self.assertEqual((item["type"], item["minLength"], item["maxLength"], item["pattern"]),
                             ("string", 64, 64, "^[0-9a-f]{64}$"))
        self.assertIn("UNDECIDED — DEFERRED TO SEPARATE APPROVED WP (T-LBL-05)", SCHEMA["description"])

    def test_ac_01_valid_artifact_accepted_t_con_01(self):
        self.assert_accepted(make_artifact(), "không có root")
        self.assert_accepted(make_artifact(expected_root_local_only=merkle.root(sorted(COMMITS))), "có root")

    def test_ac_01_wrong_types_rejected(self):
        for name in ("batch_id", "set_id"):
            for bad in ("", 7, None):
                self.assert_rejected(make_artifact(**{name: bad}), name, f"{name}={bad!r}")
        # Object JSON có khóa là ref đã sắp xếp: có thể giấu dữ liệu trong giá trị.
        self.assert_rejected(make_artifact(refs=dict.fromkeys(sorted(COMMITS), "x")), "refs", "refs là object")
        self.assert_rejected([], "phải là", "artifact không phải object")

    def test_ac_01_builder_output_meets_contract_t_con_01(self):
        batch = fi.build_fabric_batch(COMMITS)
        self.assertEqual(set(batch), set(SCHEMA["properties"]))
        self.assertIn('"schema_version": 1,', json.dumps(batch))
        self.assert_accepted(json.loads(json.dumps(batch)))

    def test_ac_02_version_mandatory(self):
        artifact = make_artifact()
        del artifact["schema_version"]
        self.assert_rejected(artifact, "schema_version", "thiếu")
        for bad in ("1", 1.0, True, None, 0, 2, 999, "I01a-v1"):
            self.assert_rejected(make_artifact(schema_version=bad), "schema_version", repr(bad))

    def test_ac_03_undeclared_field_rejected_t_con_02(self):
        for name in ("salt", "salt_hex", "image_sha256", "imageSha256", "filename", "file_name", "path",
                     "index", "position", "row", "pseudo_id", "timestamp", "order_rule", "foo"):
            self.assert_rejected(make_artifact(**{name: "x"}), name, name)

    def test_ac_04_ref_format_exact_t_con_01(self):
        good = sorted(COMMITS)[0]
        bad_refs = {
            "63 ký tự": good[:-1], "65 ký tự": good + "0", "không phải hex": "g" + good[1:],
            "tiền tố 0x": "0x" + good, "0x đủ 64 ký tự": "0x" + good[2:],
            "khoảng trắng đầu": " " + good, "khoảng trắng cuối": good + " ",
            "số": int(good, 16), "chữ hoa": "AB" * 32, "hoa thường lẫn": "aB" * 32,
            "64 ký tự + xuống dòng": good + "\n", "63 ký tự + xuống dòng": good[:-1] + "\n",
        }
        for label, bad in bad_refs.items():
            # Một ref duy nhất: lỗi chỉ có thể đến từ định dạng, không từ thứ tự.
            self.assert_rejected(make_artifact(refs=[bad]), "hex chữ thường", label)
            with self.subTest(label, check="canonical_order_refs"):
                with self.assertRaises(ValueError):
                    fi.canonical_order_refs([bad])
            with self.subTest(label, check="build_register_expected_ballots_args"):
                with self.assertRaises(ValueError):
                    fi.build_register_expected_ballots_args("set-synthetic", [bad])

    def test_ac_04_validate_hex_rejects_trailing_newline_n_15(self):
        with self.assertRaises(ValueError):
            cm.validate_hex("pseudo_id", "a" * 31 + "\n", cm.PSEUDO_ID_SIZE)
        with self.assertRaises(ValueError):
            cm.commit_hash(b"k" * 32, "a" * 31 + "\n", "valid", 0.9, "cd" * 32)

    def test_ac_05_count_and_size_t_con_01(self):
        self.assert_accepted(make_artifact(refs=COMMITS[:1]), "1 ref")
        self.assert_rejected(make_artifact(refs=[]), "rỗng", "0 ref")
        for bad in (4, 6, "5", -5, 5.5, 5.0, None):
            self.assert_rejected(make_artifact(count=bad), "count", repr(bad))
        self.assert_rejected(make_artifact(refs=COMMITS[:1], count=True), "count", "True với 1 ref")

    def test_ac_06_order_rule_enforced_t_con_01(self):
        asc = sorted(COMMITS)
        swapped = [asc[1], asc[0], *asc[2:]]
        self.assertNotEqual(COMMITS, asc)
        self.assert_accepted(make_artifact(refs=asc), "tăng dần")
        for label, refs in (("đảo ngược", asc[::-1]), ("đổi chỗ hai phần tử", swapped), ("thứ tự đầu vào", COMMITS)):
            self.assert_rejected(make_artifact(refs=refs), "quy tắc thứ tự", label)
        for label, low, high in (("khác ký tự cuối", "0" * 63 + "1", "0" * 63 + "2"),
                                 ("chữ số trước chữ cái", "9" + "f" * 63, "a" + "0" * 63)):
            self.assert_accepted(make_artifact(refs=[low, high]), label)
            self.assert_rejected(make_artifact(refs=[high, low]), "quy tắc thứ tự", label)

    def test_ac_07_duplicate_refs_rejected(self):
        self.assert_rejected(make_artifact(refs=sorted(COMMITS + COMMITS[:1])), "trùng lặp")

    def test_ac_08_ordering_deterministic(self):
        asc = sorted(COMMITS[:4])
        root = merkle.root(asc)
        input_order_roots = set()
        for perm in itertools.permutations(COMMITS[:4]):
            self.assertEqual(fi.canonical_order_refs(perm), asc)
            batch = fi.build_fabric_batch(perm)
            self.assertEqual((batch["refs"], batch["expected_root_local_only"]), (asc, root))
            args = fi.build_register_expected_ballots_args(batch["set_id"], perm)["args"]
            self.assertEqual(json.loads(args[1]), asc)
            input_order_roots.add(merkle.root(list(perm)))
        self.assertGreater(len(input_order_roots), 1)

    def test_ac_09_stated_root_matches_sorted_refs(self):
        root = merkle.root(sorted(COMMITS))
        self.assert_accepted(make_artifact(expected_root_local_only=root), "root đúng")
        altered = ("1" if root[0] == "0" else "0") + root[1:]
        for label, bad in (("root của danh sách chưa sắp", merkle.root(COMMITS)), ("root bị sửa", altered),
                           ("chữ hoa", root.upper()), ("xuống dòng cuối", root + "\n"), ("null", None)):
            self.assert_rejected(make_artifact(expected_root_local_only=bad), "expected_root_local_only", label)


def go_source(name):
    path = os.path.join(MODULE_DIR, "..", "blockchain-ledger", "chaincode", "ballot", name)
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestPlanRegistration(unittest.TestCase):
    """Chia một lô thành các tập mà sổ cái nhận (A-AC-19)."""

    @staticmethod
    def batch(n):
        return fi.build_fabric_batch([hashlib.sha256(f"plan-{i}".encode()).hexdigest() for i in range(n)])

    def go_value(self, name, pattern):
        found = re.search(pattern, go_source(name))
        self.assertIsNotNone(found, f"không tìm thấy trong {name}: {pattern}")
        return found.group(1)

    def test_fewest_sets_of_nearly_equal_size(self):
        for n, sets in ((1, 1), (100, 1), (101, 2), (200, 2), (201, 3), (500, 5)):
            with self.subTest(n=n):
                sizes = [s["count"] for s in fi.plan_registration(self.batch(n))["sets"]]
                self.assertEqual((len(sizes), sum(sizes)), (sets, n))
                self.assertLessEqual(max(sizes), 100)
                self.assertLessEqual(max(sizes) - min(sizes), 1)

    def test_parts_give_the_refs_of_the_file_and_nothing_is_output(self):
        for n in (1, 101, 500):
            with self.subTest(n=n):
                batch = self.batch(n)
                before, out = copy.deepcopy(batch), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), \
                        mock.patch("builtins.open", side_effect=AssertionError("không được mở file")), \
                        self.assertNoLogs(level=1):
                    plan = fi.plan_registration(batch)
                self.assertEqual((out.getvalue(), batch), ("", before))
                self.assertEqual(set(plan), {"local_set_id", "sets"})
                self.assertEqual(plan["local_set_id"], batch["set_id"])
                self.assertEqual([r for s in plan["sets"] for r in s["refs"]], batch["refs"])
                for s in plan["sets"]:
                    self.assertEqual(s, fi.build_register_expected_ballots_args(s["args"][0], s["refs"]))

    def test_set_ids_are_random_and_carry_nothing(self):
        batch = self.batch(500)
        first, second = ([s["args"][0] for s in fi.plan_registration(batch)["sets"]] for _ in range(2))
        self.assertEqual(len(set(first + second)), 10)
        for set_id in first + second:
            self.assertRegex(set_id, fi.SET_ID_PATTERN)
            for leak in (batch["expected_root_local_only"], batch["set_id"], batch["batch_id"]):
                self.assertNotIn(leak, set_id)
        # Số đếm ngắn có thể trùng ngẫu nhiên trong hex: chứng minh ID chỉ là đầu ra của nguồn ngẫu nhiên.
        with mock.patch("secrets.token_hex", side_effect=[c * 32 for c in "abcde"]) as token:
            ids = [s["args"][0] for s in fi.plan_registration(batch)["sets"]]
        self.assertEqual(ids, ["set_" + c * 32 for c in "abcde"])
        self.assertEqual(token.call_args_list, [mock.call(16)] * 5)

    def test_wrong_file_is_refused_without_a_plan(self):
        good = self.batch(3)
        for label, change, error in (("thứ tự", {"refs": good["refs"][::-1]}, "quy tắc thứ tự"),
                                     ("count", {"count": 2}, "count"),
                                     ("root", {"expected_root_local_only": "0" * 64}, "expected_root_local_only"),
                                     ("version", {"schema_version": 2}, "schema_version")):
            with self.subTest(label), mock.patch("secrets.token_hex") as token:
                with self.assertRaisesRegex(ValueError, error):
                    fi.plan_registration({**good, **change})
                token.assert_not_called()

    def test_limit_and_pattern_equal_main_go(self):
        self.assertEqual(fi.MAX_SET_REFS_SYNTHETIC_TEST,
                         int(self.go_value("main.go", r"maxSetRefsSyntheticTest\s*=\s*(\d+)")))
        self.assertEqual(fi.SET_ID_PATTERN,
                         self.go_value("main.go", r"setIDPattern\s*=\s*regexp\.MustCompile\(`([^`]*)`\)"))

    def test_go_fixtures_are_verbatim_python_output(self):
        batch = fi.build_fabric_batch([hashlib.sha256(str(i).encode()).hexdigest() for i in range(3)])
        constant = r"const %s = `([^`]*)`"
        self.assertEqual(json.dumps(batch, indent=1), self.go_value("contract_test.go", constant % "pythonBatch"))
        plan = self.go_value("contract_test.go", constant % "pythonPlan")
        token = json.loads(plan)["sets"][0]["args"][0].removeprefix("set_")
        with mock.patch("secrets.token_hex", return_value=token):
            self.assertEqual(json.dumps(fi.plan_registration(batch), indent=1), plan)


if __name__ == "__main__":
    unittest.main()
