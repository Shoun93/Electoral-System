"""Kiểm thử đơn vị (không cần dữ liệu lớn). Chạy:  python -m unittest discover -s tests -v"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import traceback
import unittest
from unittest import mock

import numpy as np
from cryptography.fernet import Fernet

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from c45 import C45Classifier, pessimistic_errors            # noqa: E402
from hashchain import HashChain                                # noqa: E402
from monitor import psi                                        # noqa: E402
from merkle import root as merkle_root                         # noqa: E402
import opening_store as opstore                                # noqa: E402
import secrets_store as sec                                    # noqa: E402
from commitment import commit_hash                              # noqa: E402
from preprocess import check_group_disjoint, split_train_val  # noqa: E402
from platform_support import SYMLINKS, relative


class TestC45(unittest.TestCase):
    def test_learns_threshold_rule(self):
        rng = np.random.default_rng(0)
        X = rng.uniform(0, 10, size=(300, 2))
        y = (X[:, 0] > 6).astype(int)                       # luật: x0 > 6 → lớp 1
        clf = C45Classifier(max_depth=3, min_leaf=5, cf=0.25).fit(X, y, ["a", "b"], ["no", "yes"])
        self.assertGreaterEqual((clf.predict(X) == y).mean(), 0.97)
        rules = clf.export_rules()
        self.assertTrue(any("a" in cond for cond, *_ in rules))

    def test_predict_proba_rows_sum_to_one(self):
        rng = np.random.default_rng(1)
        X = rng.normal(size=(200, 3))
        y = rng.integers(0, 3, 200)
        clf = C45Classifier(max_depth=4, min_leaf=5).fit(X, y)
        np.testing.assert_allclose(clf.predict_proba(X).sum(1), 1.0, atol=1e-9)

    def test_pessimistic_error_is_upper_bound(self):
        for N, E in [(10, 0), (50, 5), (200, 40)]:
            self.assertGreaterEqual(pessimistic_errors(N, E, 0.25), E)


class TestHashChain(unittest.TestCase):
    def test_valid_chain_verifies(self):
        c = HashChain(difficulty=2)
        for i in range(5):
            c.add_ballot_commitment(f"{i:064x}")
        self.assertTrue(c.verify())

    def test_tamper_is_detected(self):
        c = HashChain(difficulty=2)
        for i in range(5):
            c.add_ballot_commitment(f"{i:064x}")
        c.tamper(3, "commit", "f" * 64)
        ok, bad = c.validate()
        self.assertFalse(ok)
        self.assertEqual(bad, 3)

    def test_save_load_roundtrip(self):
        c = HashChain(difficulty=2)
        c.add_ballot_commitment("a" * 64)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "chain.json")
            c.save(p)
            self.assertTrue(HashChain.load(p).verify())


class TestPSI(unittest.TestCase):
    def test_identical_distributions_near_zero(self):
        rng = np.random.default_rng(2)
        a = rng.normal(size=5000)
        self.assertLess(abs(psi(a, a)), 1e-3)

    def test_shifted_distribution_large(self):
        rng = np.random.default_rng(3)
        self.assertGreater(psi(rng.normal(0, 1, 5000), rng.normal(2, 1, 5000)), 0.25)

    def test_constant_feature_does_not_crash(self):
        self.assertEqual(psi(np.zeros(100), np.zeros(50)), 0.0)


class TestMerkle(unittest.TestCase):
    def _leaves(self, *chars):
        import hashlib
        return [hashlib.sha256(c.encode()).hexdigest() for c in chars]

    def test_vector_matches_go(self):
        # Cùng vector với chaincode/ballot/merkle/merkle_test.go (TestVector3)
        self.assertEqual(merkle_root(self._leaves("a", "b", "c")),
                         "cac3d448d4e20a2ad5eae1f500e63c2a7f9217cd14572ba7fd22e26dc1ec2648")

    def test_single_leaf_is_not_itself(self):
        # Domain separation: gốc một lá phải khác chính lá đó (TestVector1 bên Go).
        leaves = self._leaves("a")
        got = merkle_root(leaves)
        self.assertNotEqual(got, leaves[0])
        self.assertEqual(got, "a23bd5b06da9048238a65b3f1d9d0b9e15fae3dde262688e6489aa4c763d1820")

    def test_four_and_five_leaves_match_go(self):
        self.assertEqual(merkle_root(self._leaves("a", "b", "c", "d")),
                         "3baac34fdbf4f2297a37c0613822d0c48efdcd6602ca7a4f48ceb31339ffb3d5")
        self.assertEqual(merkle_root(self._leaves("a", "b", "c", "d", "e")),
                         "4dc1abc938a0141a3c7cd1fed88948c35c4452e7e8aff9b1503eb5100a2c77b3")

    def test_odd_leaf_not_duplicated(self):
        a, b, c = self._leaves("a", "b", "c")
        self.assertNotEqual(merkle_root([a, b, c]), merkle_root([a, b, c, c]))

    def test_empty_batch_rejected(self):
        with self.assertRaises(ValueError):
            merkle_root([])

    def test_reordered_input_differs(self):
        a, b, c = self._leaves("a", "b", "c")
        self.assertNotEqual(merkle_root([a, b, c]), merkle_root([c, b, a]))

    def test_invalid_encoding_rejected(self):
        with self.assertRaises(ValueError):
            merkle_root(["zz"])


class TestCommitment(unittest.TestCase):
    def test_vector_matches_go(self):
        # Cùng vector với TestComputeCommitMatchesPython trong main_test.go
        salt = b"k" * 32
        got = commit_hash(salt, "ab" * 16, "valid", 0.9823, "cd" * 32)
        self.assertEqual(got, "cbb6bef131f0adf80dd5a53b9d458a0ea9ac09900675af50479834b432be790a")


def _fixture(n_groups=60, n_test_groups=10):
    """Fixture tổng hợp: mỗi group có đúng 5 mẫu (1/lớp), không dùng dữ liệu thật."""
    groups, y, split = [], [], []
    for g in range(n_groups):
        for label in range(5):
            groups.append(f"g{g:04d}")
            y.append(label)
            split.append("test" if g >= n_groups - n_test_groups else "train")
    return {"groups": np.array(groups), "y": np.array(y), "split": np.array(split)}


class TestSecretsStore(unittest.TestCase):
    """A01 (A-AC-01). Mọi khóa đều sinh ngẫu nhiên trong test."""
    ENTRIES = [{"pseudo_id": f"{i:032x}", "salt": "ab" * 32, "pred": "valid", "conf": "0.9000",
                "image_sha256": "cd" * 32} for i in range(3)]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.path, self.key_record = opstore.store_paths(self.dir, "run-1")
        env = mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": Fernet.generate_key().decode()})
        env.start()
        self.addCleanup(env.stop)

    def write(self, secrets_dir=None):
        return opstore.write_store(self.ENTRIES, "run-1", secrets_dir or self.dir)

    def read(self):
        return sorted(opstore.read_store(self.path, self.key_record, "run-1"), key=lambda e: e["pseudo_id"])

    def files(self):
        return sorted(os.path.join(root, n) for root, _, names in os.walk(self.dir) for n in names)

    def assert_refused(self, error=sec.SecretKeyError):
        with self.assertRaises(error) as caught:
            self.write()
        self.assertEqual(os.listdir(self.dir), [])
        return "".join(traceback.format_exception(caught.exception))

    def test_t_fc_01_key_unset(self):
        del os.environ["BALLOT_SALT_KEY"]
        self.assert_refused()

    def test_t_fc_02_t_fc_12_key_empty_or_blank(self):
        for key in ("", "   "):
            with self.subTest(repr(key)), mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": key}):
                self.assert_refused()

    def test_t_fc_03_t_fc_09_malformed_key_is_not_echoed(self):
        for key in ("not-a-fernet-key-XYZ", "khóa-không-ascii-ÿ"):
            with self.subTest(key), mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": key}):
                text = self.assert_refused()
                self.assertNotIn(key, text)
                self.assertNotIn("\\xf3", text)                 # không lộ từng ký tự của khóa
                self.assertNotIn("codec can't encode", text)

    def test_malformed_key_not_kept_in_exception_chain(self):
        with mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": "khóa"}), self.assertRaises(sec.SecretKeyError) as caught:
            sec.require_env_key()
        self.assertIsNone(caught.exception.__context__)

    def test_t_fc_05_fallback_key_file_is_ignored(self):
        self.write()
        fallback = self.path + ".key_PROPOSED_FALLBACK_NOT_KMS"
        with open(fallback, "w", encoding="utf-8") as f:
            f.write(os.environ.pop("BALLOT_SALT_KEY"))
        with mock.patch("builtins.open", side_effect=open) as spy, self.assertRaises(sec.SecretKeyError):
            self.read()
        self.assertNotIn(fallback, [str(c.args[0]) for c in spy.call_args_list])

    def test_t_fc_07_exclusive_create_and_mode(self):
        old = os.umask(0)                                    # quyền phải đúng dù umask lỏng
        try:
            self.write()
        finally:
            os.umask(old)
        if os.name == "posix":
            self.assertEqual({os.stat(path).st_mode & 0o777 for path in self.files()}, {0o600})
        with open(self.path, "rb") as f:
            before = f.read()
        names = self.files()
        with self.assertRaises(FileExistsError):
            self.write()
        with open(self.path, "rb") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual(self.files(), names)                     # không sót file tạm

    def test_t_fc_07_existing_file_is_never_replaced(self):
        path = os.path.join(self.dir, "one")
        sec._atomic_write_restricted(path, b"first")
        with self.assertRaises(FileExistsError):
            sec._atomic_write_restricted(path, b"second")
        with open(path, "rb") as f:
            self.assertEqual(f.read(), b"first")
        self.assertEqual(os.listdir(self.dir), ["one"])

    def test_t_fc_10_path_inside_git_work_tree_refused(self):
        repo, link = os.path.join(self.dir, "repo"), os.path.join(self.dir, "link")
        os.makedirs(os.path.join(repo, ".git"))
        os.makedirs(os.path.join(repo, "sub"))
        inside = {"trực tiếp": repo, "..": os.path.join(self.dir, "x", "..", "repo"), **relative(repo)}
        if SYMLINKS:
            os.symlink(os.path.join(repo, "sub"), link)      # .git không nhìn thấy được qua link
            inside["symlink"] = link
        for name, path in inside.items():
            with self.subTest(name), self.assertRaises(sec.SecretPathError):
                self.write(path)
        self.assertEqual(sorted(os.listdir(repo)), [".git", "sub"])
        self.assertEqual(os.listdir(os.path.join(repo, "sub")), [])
        self.write()
        self.assertEqual(self.read(), self.ENTRIES)

    @unittest.skipUnless(os.name == "posix", "quyền POSIX")
    def test_existing_loose_directory_is_refused_not_changed(self):
        loose = os.path.join(self.dir, "shared")
        os.mkdir(loose)
        os.chmod(loose, 0o755)
        with self.assertRaises(sec.SecretPathError):
            sec.resolve_secrets_dir(loose)
        self.assertEqual(os.stat(loose).st_mode & 0o777, 0o755)
        created = sec.resolve_secrets_dir(os.path.join(self.dir, "new"))
        self.assertEqual(os.stat(created).st_mode & 0o777, 0o700)

    def test_t_ls_05_configured_paths(self):
        from config import CFG, MODULE_DIR, abspath
        if subprocess.run(["git", "rev-parse"], cwd=MODULE_DIR, capture_output=True).returncode:
            self.skipTest("không chạy trong git checkout")
        for path in (CFG["results_dir"], CFG["data"]["processed_npz"]):
            sec.assert_outside_git_worktree(abspath(path))
        for name in ("raw_dir", "labels_csv", "boxes_json"):          # dữ liệu đầu vào tổng hợp
            path = abspath(CFG["data"][name])
            with self.subTest(name):
                self.assertEqual(subprocess.run(["git", "check-ignore", "-q", path], cwd=MODULE_DIR).returncode, 0)
                tracked = subprocess.run(["git", "ls-files", "--", path], cwd=MODULE_DIR, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual((tracked.returncode, tracked.stdout), (0, ""))


class TestGroupSplit(unittest.TestCase):
    def setUp(self):
        self.d = _fixture()

    def test_no_group_overlap_and_mapping(self):
        out = split_train_val(self.d, seed=42)
        tr, va, te = out["train"], out["val"], out["test"]
        self.assertEqual(len(set(self.d["groups"][tr]) & set(self.d["groups"][va])), 0)
        self.assertTrue(set(tr).isdisjoint(va))
        self.assertTrue(all(self.d["split"][i] == "train" for i in tr))
        self.assertTrue(all(self.d["split"][i] == "train" for i in va))
        self.assertTrue(all(self.d["split"][i] == "test" for i in te))
        self.assertEqual(len(tr) + len(va), int((self.d["split"] == "train").sum()))

    def test_same_seed_same_split(self):
        a, b = split_train_val(self.d, seed=42), split_train_val(self.d, seed=42)
        for k in ("train", "val", "test"):
            np.testing.assert_array_equal(a[k], b[k])

    def test_different_seed_can_differ(self):
        base = split_train_val(self.d, seed=1)["val"]
        self.assertTrue(any(not np.array_equal(base, split_train_val(self.d, seed=s)["val"]) for s in range(2, 8)))

    def test_meta_records_method_and_purpose(self):
        m = split_train_val(self.d, seed=42)["meta"]
        self.assertEqual(m["method"], "GroupShuffleSplit")
        self.assertEqual(m["group_overlap_train_val"], 0)
        self.assertEqual(m["leakage_check"], "PASS")
        self.assertIn("model-selection validation", m["validation_purpose"])
        self.assertIn("không phải Independent Test", m["validation_purpose"])

    def test_overlap_is_rejected(self):
        with self.assertRaises(ValueError):
            check_group_disjoint(["g0001", "g0002"], ["g0002"])

    def test_empty_group_id_is_rejected(self):
        d = _fixture()
        d["groups"] = d["groups"].copy()
        d["groups"][0] = " "
        with self.assertRaises(ValueError):
            split_train_val(d, seed=42)



class TestDecision(unittest.TestCase):
    def test_pending_is_referral_not_automatic_detection(self):
        from decision import screening_report
        y = np.array([1, 2, 3, 0, 0])
        pred = np.array([0, 2, 0, 0, 0])
        pend = np.array([False, False, True, False, False])
        r = screening_report(y, pred, pend, invalid_labels=[1, 2, 3])
        self.assertAlmostEqual(r["automatic_invalid_recall"], 1 / 3, places=4)
        self.assertAlmostEqual(r["invalid_referral_rate"], 1 / 3, places=4)
        self.assertAlmostEqual(r["invalid_interception_rate"], 2 / 3, places=4)
        self.assertFalse(r["pending_counted_as_automatic_detection"])
        self.assertEqual(r["n_auto"], 4)
        self.assertAlmostEqual(r["referral_rate"], 1 / 5, places=4)
        self.assertAlmostEqual(r["selective_risk"], 1 / 4, places=4)

    def test_or_rule(self):
        from decision import is_pending
        p = is_pending(np.array([0.99, 0.6]), np.array([0.99, 0.99]), tau_cnn=0.9, tau_c45=0.9)
        self.assertEqual(p.tolist(), [False, True])
        p = is_pending(np.array([0.99]), np.array([0.5]), tau_cnn=0.9, tau_c45=0.9)
        self.assertEqual(p.tolist(), [True])

    def test_select_tau_is_blocked_until_policy_and_oof_approval(self):
        from decision import PolicyNotApprovedError, select_tau
        from test_training_gates import closed
        with closed(), self.assertRaises(PolicyNotApprovedError):
            select_tau(np.array([0, 1]), np.array([0, 1]),
                       np.array([0.99, 0.99]), np.array([0.99, 0.99]), step=0.01)

    def test_acceptance_is_blocked_without_pm_policy(self):
        from decision import feasible
        self.assertFalse(feasible({"coverage": 1.0, "selective_risk": 0.0}))

    def test_no_auto_gives_undefined_selective_risk(self):
        from decision import screening_report
        r = screening_report(np.array([1, 2]), np.array([1, 2]), np.array([True, True]))
        self.assertIsNone(r["selective_risk"])
        self.assertEqual(r["coverage"], 0.0)


class TestLeafRule(unittest.TestCase):
    def test_small_leaf_forces_pending(self):
        from decision import is_pending
        p = is_pending(np.array([0.99, 0.99]), np.array([0.99, 0.99]), 0.5, 0.5,
                       leaf_n=np.array([5, 60]), leaf_min_n=10)
        self.assertEqual(p.tolist(), [True, False])

    def test_leaf_size_counts_training_samples(self):
        rng = np.random.default_rng(2)
        X = rng.uniform(0, 10, size=(200, 1))
        y = (X[:, 0] > 5).astype(int)
        clf = C45Classifier(max_depth=2, min_leaf=5, cf=0.25).fit(X, y, ["a"], ["no", "yes"])
        n = clf.leaf_size(X)
        self.assertTrue((n >= 5).all())
        self.assertLessEqual(n.max(), 200)


class TestRegressions(unittest.TestCase):
    def test_edge_density_no_uint8_overflow(self):
        from feature_c45 import extract_features
        b = np.zeros((20, 20), np.uint8)
        b[:, :10] = 1                                        # một biên dọc: 20 chỗ chuyển 1→0
        box = [0, 0, 20, 20]
        F = extract_features(b, {"boxes": [box] * 5, "left_band": box, "extra_zone": box})
        self.assertAlmostEqual(F[4], 20 / 400)

    def test_chain_rejects_bad_index_difficulty_and_empty(self):
        c = HashChain(difficulty=2)
        c.add_ballot_commitment("a" * 64)
        c.blocks[1].index = 7
        c.blocks[1].hash = c.blocks[1].mine()
        self.assertEqual(c.validate(), (False, 1))
        c = HashChain(difficulty=2)
        b = c.add_ballot_commitment("a" * 64)
        b.difficulty = 0
        self.assertEqual(c.validate(), (False, 1))
        c.blocks = []
        self.assertFalse(c.verify())

    def test_monitor_handles_missing_key_and_empty_input(self):
        from monitor import check_drift, log_run
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "log.json")
            log_run({"old": 1.0}, p)
            log_run({"acc": 0.9}, p)
            self.assertFalse(check_drift(p, key="acc"))
        with self.assertRaises(ValueError):
            psi(np.arange(10), [])

    def test_dataset_cache_invalidates_when_sources_change(self):
        import json
        from unittest import mock

        import cv2
        import preprocess
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, "labels"))
            os.mkdir(os.path.join(d, "metadata"))
            with open(os.path.join(d, "metadata", "samples.jsonl"), "w", encoding="utf-8") as f:
                f.write('{"file": "a.png", "oracle": {"votes": [], "struck": []}}\n')
            data = dict(preprocess.CFG["data"], raw_dir=d, labels_csv=os.path.join(d, "labels", "all.csv"),
                        boxes_json=os.path.join(d, "boxes.json"), processed_npz=os.path.join(d, "d.npz"))
            box = [10, 10, 40, 40]
            with open(data["boxes_json"], "w", encoding="utf-8") as f:
                json.dump({"a.png": {"boxes": [box] * 5, "left_band": box, "extra_zone": box}}, f)
            with open(data["labels_csv"], "w", encoding="utf-8") as f:
                f.write("file,label,split,group_id,o_co_danh_dau\na.png,blank,train,g0,\n")
            img = os.path.join(d, "a.png")
            cv2.imwrite(img, np.full((60, 60), 255, np.uint8))
            with mock.patch.dict(preprocess.CFG, {"data": data}):
                first = preprocess.load_dataset()
                cv2.imwrite(img, np.eye(60, dtype=np.uint8) * 255)
                second = preprocess.load_dataset()
                self.assertFalse(np.array_equal(first["X"], second["X"]))


class TestMonitorInput(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def run_monitor(self, train, prod):
        from monitor import monitor
        paths = [os.path.join(self.dir, n) for n in ("train.csv", "prod.csv")]
        for path, text in zip(paths, (train, prod)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        with contextlib.redirect_stdout(io.StringIO()):
            return monitor(*paths)

    def test_column_order_and_label_column_are_free(self):
        self.assertEqual(self.run_monitor("a,b,label\n1,5,x\n2,6,y\n", "b,a\n5,1\n6,2\n"), {})

    def test_bad_input_names_the_column_and_no_value(self):
        good = "a,b\n1,2\n3,4\n"
        for name, bad, column in (("thiếu cột", "a\n777\n", "b"), ("thừa cột", "a,b,c_extra\n777,2,3\n", "c_extra"),
                                  ("chữ", "a,b\n1,SECRET777\n", "b"), ("trống", "a,b\n777,\n", "b"),
                                  ("vô cực", "a,b\ninf,777\n", "a"), ("bool", "a,b\n777,True\n", "b")):
            for train, prod in ((good, bad), (bad, good)):
                with self.subTest(name), self.assertRaises(ValueError) as caught:
                    self.run_monitor(train, prod)
                self.assertRegex(str(caught.exception), rf"\b{column}\b")
                self.assertNotIn("777", str(caught.exception))

    def test_no_row_or_no_feature_is_refused(self):
        good = "a\n1\n"
        for bad in ("a\n", "label\nx\n"):
            for train, prod in ((good, bad), (bad, good), (bad, bad)):
                with self.subTest(train=train, prod=prod), self.assertRaisesRegex(ValueError, "dữ liệu"):
                    self.run_monitor(train, prod)


if __name__ == "__main__":
    unittest.main()
