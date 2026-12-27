"""A02 (A-AC-27): kho mở cam kết. Mọi khóa sinh ngẫu nhiên trong test, dữ liệu giả lập, sổ cái là danh sách giả."""
import contextlib
import datetime
import io
import json
import os
import re
import shutil
import stat
import tempfile
import threading
import unittest
from unittest import mock

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa

from test_privacy import FakeRunCase
from test_wiring import POSIX

import commitment as cm
import fabric_integration as fi
import opening_store as opstore
import privacy
import secrets_store as sec
from hashchain import HashChain
from manifest import file_sha256
from platform_support import SYMLINKS, needs_symlinks

REQUEST = {"reason_code": "SYNTHETIC_AUDIT_VERIFICATION", "case_ref": "CASE-" + "0a" * 16,
           "verifiers": ["OP-0000000a", "OP-0000000b"]}
PAST = datetime.datetime(2020, 1, 1, tzinfo=datetime.timezone.utc)


def commit_of(e):
    return cm.commit_hash(bytes.fromhex(e["salt"]), e["pseudo_id"], e["pred"], float(e["conf"]), e["image_sha256"])


def make_entries(n=20):
    preds = sorted(cm.VALID_PREDS)
    return [{"pseudo_id": cm.new_pseudo_id(), "salt": cm.new_salt().hex(), "pred": preds[i % len(preds)],
             "conf": f"{0.5 + i / 100:.4f}", "image_sha256": f"{i:064x}"} for i in range(n)]


class StoreCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.secrets = os.path.join(self.dir, "secrets")
        os.mkdir(self.secrets, 0o700)
        env = mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": Fernet.generate_key().decode()})
        env.start()
        self.addCleanup(env.stop)
        self.entries = make_entries()
        self.commits = [commit_of(e) for e in self.entries]
        self.run_dir = self.make_run("run-1", self.entries, self.commits)
        self.data_path, self.record_path = opstore.store_paths(self.secrets, "run-1")
        self.log_dir = os.path.join(self.secrets, "custodian_log")

    def make_run(self, run_id, entries, commits, *, chain_commits=None, manifest=None, batch=None, tamper=None,
                 folder=None, secrets=None):
        """Thư mục run nhất quán, trừ những gì tham số cố ý làm sai."""
        run_dir = os.path.join(self.dir, folder or run_id)
        os.mkdir(run_dir, 0o700)          # như run_dir do main() tạo (umask 077)
        batch = dict(fi.build_fabric_batch(commits), **(batch or {}))
        chain = HashChain(difficulty=1)
        chain.add_record({"type": "model_anchor"})
        for c in chain_commits if chain_commits is not None else commits:
            chain.add_ballot_commitment(c, batch_id=batch["batch_id"])
        if tamper:
            tamper(chain)
        chain.save(os.path.join(run_dir, "hashchain.json"))
        with open(os.path.join(run_dir, "fabric_batch.json"), "w", encoding="utf-8") as f:
            json.dump(batch, f)
        data = {"run_id": run_id, "data_origin": privacy.SYNTHETIC_ORIGIN,
                "opening_store_sha256": opstore.write_store(entries, run_id, secrets or self.secrets),
                "artifacts": {"hashchain.json": file_sha256(os.path.join(run_dir, "hashchain.json"))}}
        data.update(manifest or {})
        with open(os.path.join(run_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(data, f)
        return run_dir

    def store(self, run_dir=None, **kwargs):
        return opstore.OpeningStore(run_dir or self.run_dir, self.secrets, **kwargs)

    def verify(self, run_dir=None, ledger=None, **kwargs):
        return self.store(run_dir, **kwargs).verify(self.commits if ledger is None else ledger, **REQUEST)

    def assert_no_secrets(self, text):
        # Giây 20.6400 trùng chuỗi conf "0.6400": bỏ dấu thời gian, và chỉ dấu thời gian đúng định dạng.
        text = re.sub(r'"time": "\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?\+00:00"', "", text)
        for e in self.entries:
            for value in (e["pseudo_id"], e["salt"], e["image_sha256"], e["conf"]):
                self.assertNotIn(value, text)

    def log(self):
        return opstore.read_log(self.log_dir)


class TestFakeRun(FakeRunCase):
    """Kho do main() giả ghi ra."""

    def test_t_os_01_t_os_02_t_os_03_t_os_07(self):
        self.run_main()
        self.assertIn("PENDING_REVIEW", {e["pred"] for e in self.entries})
        printed = io.StringIO()
        with mock.patch.dict(os.environ, self.env), contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            report = opstore.OpeningStore(self.run_dir, self.secrets).verify(self.commits, **REQUEST)
        self.assertEqual(printed.getvalue(), "")
        self.assertTrue(report["ok"])
        self.assertEqual(report["counts"], {"entries": 200, "batch_refs": 200, "chain": 200, "ledger_other": 0})
        self.assertEqual({c["mismatches"] for c in report["checks"].values()}, {0})
        self.assertEqual(set(report["checks"]), {"STORE_DIGEST", "CHAIN_DIGEST", "CHAIN_VERIFY", "CHAIN_COMMITMENTS",
                                                 "MERKLE_ROOT", "BATCH_REFS", "LEDGER"})
        with open(os.path.join(self.run_dir, "log.txt"), encoding="utf-8") as f:
            text = json.dumps(report) + self.printed + f.read()
        for e in self.entries:
            for value in (e["pseudo_id"], e["salt"], e["image_sha256"], e["conf"]):
                self.assertNotIn(value, text)
        for pred in {e["pred"] for e in self.entries}:                  # cả khóa, cả giữa một câu
            self.assertNotIn(pred, json.dumps(report))
        stored = self.read_store()
        self.assertEqual({frozenset(e) for e in stored}, {frozenset(("pseudo_id", "salt", "pred", "conf", "image_sha256"))})
        self.assertNotEqual(stored, self.entries)
        key = lambda e: e["pseudo_id"]                                 # noqa: E731
        self.assertEqual(sorted(stored, key=key), sorted(self.entries, key=key))


class TestReadAndWrite(StoreCase):
    def test_t_os_04_wrong_or_missing_key(self):
        before = sorted(os.listdir(self.secrets))
        for key in (None, "", Fernet.generate_key().decode()):
            with self.subTest(repr(key and "K2")), mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": key or ""}):
                if key is None:
                    del os.environ["BALLOT_SALT_KEY"]
                with self.assertRaises(sec.SecretKeyError) as caught:
                    opstore.read_store(self.data_path, self.record_path, "run-1")
                self.assertIsNone(caught.exception.__context__)
                if key:
                    self.assertNotIn(key, str(caught.exception))
        self.assertEqual(sorted(os.listdir(self.secrets)), before)

    def test_t_os_05_modified_ciphertext(self):
        with open(self.data_path, "rb") as f:
            good = f.read()
        middle = len(good) // 2
        flipped = good[:middle] + (b"A" if good[middle:middle + 1] != b"A" else b"B") + good[middle + 1:]
        for name, data in (("lật byte", flipped), ("cắt", good[:-40]), ("rỗng", b"")):
            with self.subTest(name):
                with open(self.data_path, "wb") as f:
                    f.write(data)
                with self.assertRaises(sec.SecretKeyError):
                    self.verify()

    def rewrite_store(self, change):
        """Mã hóa lại nội dung đã sửa bằng đúng DEK của run."""
        dek = opstore._read_dek(self.record_path, "run-1", opstore.fernet_unwrap(sec.require_env_key()))
        payload = {"schema_version": "1", "run_id": "run-1", "entries": [dict(e) for e in self.entries]}
        change(payload)
        with open(self.data_path, "wb") as f:
            f.write(Fernet(dek).encrypt(json.dumps(payload).encode()))

    def test_t_os_06_schema(self):
        def entry(**values):
            return lambda p: p["entries"][3].update(values)
        cases = {"pseudo_id trùng": lambda p: p["entries"][3].update(pseudo_id=p["entries"][4]["pseudo_id"]),
                 "trường thừa trong entry": entry(filename="a.png"), "trường thừa": lambda p: p.update(note="x"),
                 "thiếu trường": lambda p: p["entries"][3].pop("salt"), "version 1 số": lambda p: p.update(schema_version=1),
                 "version 999": lambda p: p.update(schema_version="999"), "run khác": lambda p: p.update(run_id="run-2"),
                 "conf 1.0001": entry(conf="1.0001"), "conf 0.12": entry(conf="0.12"), "conf số": entry(conf=0.5),
                 "conf xuống dòng": entry(conf="0.5000\n"), "conf chữ số khác": entry(conf="0.٥٠٠٠"),
                 "salt 31 byte": entry(salt="ab" * 31), "salt không hex": entry(salt="zz" * 32),
                 "salt chữ hoa": entry(salt="AB" * 32), "pred lạ": entry(pred="invalid"), "pred danh sách": entry(pred=[]),
                 "entries rỗng": lambda p: p.update(entries=[]), "entries dict": lambda p: p.update(entries={})}
        for name, change in cases.items():
            with self.subTest(name):
                self.rewrite_store(change)
                with self.assertRaises(opstore.OpeningStoreError) as caught, \
                        mock.patch.object(cm, "commit_hash") as compare:
                    self.verify()
                compare.assert_not_called()
                self.assert_no_secrets(str(caught.exception))
        self.rewrite_store(lambda p: None)                            # đối chứng: nội dung đúng thì đọc được
        self.assertEqual(len(opstore.read_store(self.data_path, self.record_path, "run-1")), 20)

    def test_write_refuses_bad_entries_before_writing(self):
        with self.assertRaises(opstore.OpeningStoreError):
            opstore.write_store([dict(self.entries[0], filename="a.png")], "run-9", self.secrets)
        for run_id in ("../x", "a/b", "", None):
            with self.subTest(run_id), self.assertRaises(opstore.OpeningStoreError):
                opstore.write_store(self.entries, run_id, self.secrets)
        self.assertEqual(sorted(os.listdir(self.secrets)), ["keys", "run-1"])
        self.assertEqual(os.listdir(os.path.join(self.secrets, "keys")), ["run-1.dek.json"])

    def test_key_record_holds_no_key(self):
        with open(self.record_path, encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn(os.environ["BALLOT_SALT_KEY"], text)
        dek = opstore._read_dek(self.record_path, "run-1", opstore.fernet_unwrap(sec.require_env_key()))
        self.assertNotIn(dek.decode(), text)

    @POSIX
    def test_t_os_08_t_os_15_written_once_private_outside_git(self):
        before = {p: file_sha256(p) for p in (self.data_path, self.record_path)}
        with self.assertRaises(FileExistsError):
            opstore.write_store(self.entries, "run-1", self.secrets)
        os.rename(self.record_path, self.record_path + ".bak")        # chỉ còn file dữ liệu
        with self.assertRaises(FileExistsError):
            opstore.write_store(self.entries, "run-1", self.secrets)
        self.assertFalse(os.path.exists(self.record_path))
        os.rename(self.record_path + ".bak", self.record_path)
        self.assertEqual({p: file_sha256(p) for p in before}, before)
        for path in before:
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(os.stat(os.path.dirname(path)).st_mode), 0o700)
            self.assertFalse(path.startswith(self.run_dir + os.sep))
        self.assertNotEqual(os.path.dirname(self.data_path), os.path.dirname(self.record_path))
        repo = os.path.join(self.dir, "repo")
        os.makedirs(os.path.join(repo, ".git"))
        for change in ("data_path", "record_path"):
            with self.subTest(change), self.assertRaises(sec.SecretPathError):
                self.store(**{change: os.path.join(repo, "x")})
        for name in ("keys", "run-2") if SYMLINKS else ():            # thư mục con là symlink vào repo
            secrets = os.path.join(self.dir, "secrets-" + name)
            os.mkdir(secrets, 0o700)
            os.symlink(repo, os.path.join(secrets, name))
            with self.subTest(name), self.assertRaises(sec.SecretPathError):
                opstore.write_store(self.entries, "run-2", secrets)
        self.assertEqual(os.listdir(repo), [".git"])

    def test_t_os_15_missing_or_foreign_key_record(self):
        other = make_entries()
        self.make_run("run-2", other, [commit_of(e) for e in other])
        _, foreign = opstore.store_paths(self.secrets, "run-2")
        with open(foreign, encoding="utf-8") as f:
            renamed = dict(json.load(f), run_id="run-1")
        relabelled = os.path.join(self.dir, "relabelled.dek.json")
        with open(relabelled, "w", encoding="utf-8") as f:
            json.dump(renamed, f)
        for path in (os.path.join(self.dir, "none.dek.json"), foreign, relabelled):
            with self.subTest(os.path.basename(path)), self.assertRaises(sec.SecretKeyError):
                self.verify(record_path=path)

    def test_t_os_09_restored_backup(self):
        backup = os.path.join(self.dir, "backup.enc")
        shutil.copy(self.data_path, backup)
        os.unlink(self.data_path)
        with self.assertRaises(FileNotFoundError):
            self.verify()
        os.makedirs(os.path.join(self.dir, "restored"), 0o700)
        restored = os.path.join(self.dir, "restored", "store.enc")
        shutil.copy(backup, restored)
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(restored).st_mode), 0o600)
        self.assertTrue(self.verify(data_path=restored)["ok"])


class TestVerification(StoreCase):
    def test_t_os_11_one_broken_check_per_variant(self):
        extra, altered = make_entries(1)[0], dict(self.entries[0], conf="0.1234")
        replaced = [altered, *self.entries[1:]]
        root = {"batch_id": "x-" + "0" * 16, "expected_root_local_only": "0" * 64}
        def tamper(chain):
            chain.blocks[1].nonce += 1
        def recorded(entries):
            """Chuỗi, gốc và sổ cái khớp với kho; chỉ refs của lô còn theo commitment cũ."""
            commits = [commit_of(e) for e in entries]
            good = fi.build_fabric_batch(commits)
            return dict(entries=entries, chain_commits=commits, ledger=commits,
                        batch={k: good[k] for k in ("batch_id", "expected_root_local_only")})
        first, new = self.commits[0], commit_of(extra)
        cases = {
            "v1": (dict(manifest={"opening_store_sha256": "0" * 64}), "STORE_DIGEST", 1, []),
            "v2": (dict(manifest={"artifacts": {"hashchain.json": "0" * 64}}), "CHAIN_DIGEST", 1, []),
            "v3": (dict(tamper=tamper), "CHAIN_VERIFY", 1, []),
            "v4": (dict(chain_commits=[new, *self.commits[1:]]), "CHAIN_COMMITMENTS", 2, [first, new]),
            "v4-lặp": (dict(chain_commits=[first, *self.commits]), "CHAIN_COMMITMENTS", 1, [first]),
            "v5": (dict(batch=root), "MERKLE_ROOT", 1, []),
            "v5-chỉ batch_id": (dict(batch={"batch_id": root["batch_id"]}), "MERKLE_ROOT", 1, []),
            "v6": (recorded(replaced), "BATCH_REFS", 2, [first, commit_of(altered)]),
            "v7": (recorded(self.entries[1:]), "BATCH_REFS", 1, [first]),
            "v8": (recorded([*self.entries, extra]), "BATCH_REFS", 1, [new]),
            "v9": (dict(ledger=self.commits[1:]), "LEDGER", 1, [first]),
        }
        for number, (name, (change, code, count, commitments)) in enumerate(cases.items()):
            with self.subTest(name):
                change = dict(change)
                ledger = change.pop("ledger", self.commits)
                run_dir = self.make_run(f"variant-{number}", change.pop("entries", self.entries), self.commits, **change)
                report = self.verify(run_dir, ledger)
                self.assertFalse(report["ok"])
                self.assertEqual([c for c, r in report["checks"].items() if not r["ok"]], [code])
                self.assertEqual(report["checks"][code],
                                 {"ok": False, "mismatches": count, "commitments": sorted(commitments)})
                self.assert_no_secrets(json.dumps(report))
        self.assertTrue(self.verify(ledger=self.commits + [new])["ok"])   # sổ cái có thêm phiếu của lô khác

    def assert_only_failed(self, report, code, count, commitments):
        self.assertFalse(report["ok"])
        self.assertEqual([c for c, r in report["checks"].items() if not r["ok"]], [code])
        self.assertEqual(report["checks"][code], {"ok": False, "mismatches": count, "commitments": commitments})
        self.assert_no_secrets(json.dumps(report))

    def test_batch_refs_in_another_order(self):
        refs = sorted(self.commits)
        for name, other in (("đảo", refs[::-1]), ("đổi chỗ hai ref", [refs[1], refs[0], *refs[2:]])):
            with self.subTest(name):
                run_dir = self.make_run("order-" + str(len(os.listdir(self.dir))), self.entries, self.commits,
                                        batch={"refs": other})
                self.assert_only_failed(self.verify(run_dir), "BATCH_REFS", 1, [])
        self.assertTrue(self.verify()["ok"])

    def test_batch_without_expected_root(self):
        path = os.path.join(self.run_dir, "fabric_batch.json")
        with open(path, encoding="utf-8") as f:
            batch = json.load(f)
        del batch["expected_root_local_only"]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(batch, f)
        self.assert_only_failed(self.verify(), "MERKLE_ROOT", 1, [])

    def test_ledger_repeats_and_other_batches(self):
        first, other = self.commits[0], commit_of(make_entries(1)[0])
        for name, extra, repeated in (("của lô này", [first], first), ("của lô khác", [other, other], other)):
            with self.subTest(name):
                self.assert_only_failed(self.verify(ledger=self.commits + extra), "LEDGER", 1, [repeated])
        for ledger, count in ((self.commits, 0), (self.commits + [other], 1), (iter(self.commits + [other]), 1)):
            report = self.verify(ledger=ledger)
            self.assertTrue(report["ok"])
            self.assertEqual(report["counts"]["ledger_other"], count)

    def test_open_ballot_checks_the_digest_before_decrypting(self):
        self.assertEqual(self.store().open_ballot(self.commits[0], **REQUEST)["commit"], self.commits[0])
        for name, data in (("không giải mã được", b"x"), ("rỗng", b"")):
            with open(self.data_path, "wb") as f:
                f.write(data)
            with self.subTest(name), mock.patch.object(opstore, "read_store") as read, \
                    self.assertRaisesRegex(opstore.OpeningRefused, "^STORE_DIGEST$"):
                self.store().open_ballot(self.commits[0], **REQUEST)
            read.assert_not_called()
            self.assertEqual(self.log()[-1]["code"], "STORE_DIGEST")
        os.unlink(self.data_path)
        with self.assertRaises(FileNotFoundError):
            self.store().open_ballot(self.commits[0], **REQUEST)
        self.assertEqual(self.log()[-1]["code"], "STORE_NOT_READABLE")

    def test_two_entries_with_one_commitment(self):
        with mock.patch.object(cm, "commit_hash", return_value="ab" * 32), \
                self.assertRaises(opstore.OpeningStoreError) as caught:
            self.verify()
        self.assert_no_secrets(str(caught.exception))
        self.assertNotIn("ab" * 32, str(caught.exception))
        self.assertTrue(self.verify()["ok"])


class TestWrapKeys(unittest.TestCase):
    def test_only_rsa_keys_of_2048_bits_or_more(self):
        good = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        short = rsa.generate_private_key(public_exponent=65537, key_size=1024)
        other = ed25519.Ed25519PrivateKey.generate()
        for wrap, keys in ((opstore.public_wrap, (short.public_key(), other.public_key(), good, None, b"k")),
                           (opstore.private_unwrap, (short, other, good.public_key(), None, b"k"))):
            for key in keys:
                with self.subTest(wrap.__name__, key=type(key).__name__), \
                        self.assertRaises(sec.SecretKeyError) as caught:
                    wrap(key)
                self.assertNotIn("b'", str(caught.exception))
        dek = Fernet.generate_key()
        kek_id, wrapped = opstore.public_wrap(good.public_key())(dek)
        self.assertEqual(opstore.private_unwrap(good)(kek_id, wrapped), dek)


class TestFailedWrite(StoreCase):
    def write_failing(self, run_id):
        """Ghi file dữ liệu thất bại; lỗi đầu tiên phải là lỗi được ném ra."""
        real, first = sec._atomic_write_restricted, OSError("disk")

        def write(path, data):
            if path.endswith(opstore.DATA_NAME):
                raise first
            real(path, data)
        with mock.patch.object(sec, "_atomic_write_restricted", side_effect=write), \
                self.assertRaises(OSError) as caught:
            opstore.write_store(self.entries, run_id, self.secrets)
        self.assertIs(caught.exception, first)

    def test_key_record_of_this_call_is_removed(self):
        records = os.path.join(self.secrets, "keys")
        self.write_failing("run-2")
        self.assertEqual(os.listdir(records), ["run-1.dek.json"])
        opstore.write_store(self.entries, "run-2", self.secrets)        # đối chứng: gọi lại thì ghi được
        real = os.unlink

        def unlink(path):
            if path.endswith(".dek.json"):
                raise PermissionError
            real(path)
        with mock.patch.object(opstore.os, "unlink", side_effect=unlink):
            try:
                self.write_failing("run-3")                           # dọn không được: vẫn là lỗi đầu tiên
            except PermissionError:
                self.fail("lỗi dọn dẹp che mất lỗi đầu tiên")

    def test_key_record_stays_when_the_data_file_is_in_place(self):
        real, first = sec._atomic_write_restricted, OSError("sau os.link")

        def write(path, data):
            real(path, data)
            if path.endswith(opstore.DATA_NAME):
                raise first
        with mock.patch.object(sec, "_atomic_write_restricted", side_effect=write), \
                self.assertRaises(OSError) as caught:
            opstore.write_store(self.entries, "run-2", self.secrets)
        self.assertIs(caught.exception, first)
        self.assertEqual(len(opstore.read_store(*opstore.store_paths(self.secrets, "run-2"), "run-2")), 20)

    def test_interrupted_write(self):
        real = sec._atomic_write_restricted
        for run_id, placed in (("run-2", False), ("run-3", True)):
            def write(path, data):
                if placed or not path.endswith(opstore.DATA_NAME):
                    real(path, data)
                if path.endswith(opstore.DATA_NAME):
                    raise KeyboardInterrupt
            with self.subTest(placed=placed), mock.patch.object(sec, "_atomic_write_restricted", side_effect=write), \
                    self.assertRaises(KeyboardInterrupt):
                opstore.write_store(self.entries, run_id, self.secrets)
            paths = opstore.store_paths(self.secrets, run_id)
            self.assertEqual([os.path.exists(p) for p in paths], [placed, placed])

    def test_earlier_key_record_is_never_touched(self):
        os.unlink(self.data_path)                                     # còn lại bản ghi khóa của lần ghi trước
        before = file_sha256(self.record_path)
        with self.assertRaises(FileExistsError):
            opstore.write_store(self.entries, "run-1", self.secrets)
        self.assertEqual(file_sha256(self.record_path), before)

    def test_reading_the_store_is_logged(self):
        self.verify()
        with mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": Fernet.generate_key().decode()}), \
                self.assertRaises(sec.SecretKeyError):
            self.verify()
        os.unlink(os.path.join(self.run_dir, "hashchain.json"))        # kho đã được giải mã rồi mới lỗi
        with self.assertRaises(FileNotFoundError):
            self.verify()
        done, failed, late = self.log()
        self.assertEqual((late["event"], late["code"]), ("REFUSED", "STORE_NOT_READABLE"))
        self.assertEqual({k: done[k] for k in ("event", "run_id", "ok", "verifier")},
                         {"event": "BULK_VERIFICATION", "run_id": "run-1", "ok": True, "verifier": REQUEST["verifiers"]})
        self.assertEqual((failed["event"], failed["code"]), ("REFUSED", "STORE_NOT_READABLE"))


class TestSingleOpening(StoreCase):
    def test_t_os_14_shows_and_logs_the_minimum(self):
        entry = self.entries[7]
        opened = self.store().open_ballot(self.commits[7], **REQUEST)
        self.assertEqual(opened, {"commit": self.commits[7], "pred": entry["pred"], "conf": entry["conf"]})
        (logged,) = self.log()
        self.assertEqual({k: v for k, v in logged.items() if k != "time"},
                         {"reason_code": REQUEST["reason_code"], "case_ref": REQUEST["case_ref"], "commit": self.commits[7],
                          "verifier": REQUEST["verifiers"]})
        age = datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(logged["time"])
        self.assertLess(abs(age), datetime.timedelta(minutes=5))
        self.assert_no_secrets(json.dumps(logged))

    def test_t_os_14_refusals_never_repeat_the_input(self):
        ok = dict(REQUEST, commit=self.commits[0])
        private = "Nguyen Van A 079012345678"
        cases = [("REASON_CODE_NOT_ALLOWED", dict(reason_code=v)) for v in (None, "", private)]
        cases += [("CASE_REF_NOT_VALID", dict(case_ref=v)) for v in
                  (None, "", private, "CASE-NguyenVanA", "CASE-079012345678", REQUEST["case_ref"] + "\n")]
        cases += [("TWO_VERIFIERS_REQUIRED", dict(verifiers=v)) for v in
                  (None, [], ["OP-0000000a"], ["OP-0000000a"] * 2, ["OP-0000000a", private], "OP-0000000a", [["x"], ["y"]],
                   ["OP-0000000a", "OP-0000000b", "OP-0000000c"])]
        cases += [("COMMITMENT_NOT_IN_STORE", dict(commit=v)) for v in (private, "0" * 64, None, [], self.entries[0]["pseudo_id"])]
        for code, change in cases:
            with self.subTest(code, **{k: repr(v) for k, v in change.items()}):
                with self.assertRaises(opstore.OpeningRefused) as caught:
                    self.store().open_ballot(**dict(ok, **change))
                self.assertEqual(str(caught.exception), code)
                self.assertEqual({k: v for k, v in self.log()[-1].items() if k != "time"}, {"event": "REFUSED", "code": code})
        self.assertEqual(len(self.log()), len(cases))
        self.assertNotIn("Nguyen", json.dumps(self.log()))
        self.assert_no_secrets(json.dumps(self.log()))

    def test_only_synthetic_runs_and_matching_stores_open(self):
        for number, (origin, digest, code) in enumerate(((None, None, "NOT_SYNTHETIC_DATA"), ("REAL_ELECTION", None, "NOT_SYNTHETIC_DATA"),
                                                        (privacy.SYNTHETIC_ORIGIN, "0" * 64, "STORE_DIGEST"))):
            change = {"data_origin": origin, **({"opening_store_sha256": digest} if digest else {})}
            run_dir = self.make_run(f"origin-{number}", self.entries, self.commits, manifest=change)
            with self.subTest(code), self.assertRaisesRegex(opstore.OpeningRefused, code):
                self.store(run_dir).open_ballot(self.commits[0], **REQUEST)

    def test_nothing_is_shown_when_the_log_cannot_be_written(self):
        with mock.patch.object(opstore, "log_event", side_effect=OSError), self.assertRaises(OSError):
            self.store().open_ballot(self.commits[0], **REQUEST)


class TestLog(StoreCase):
    @POSIX
    def test_files_are_private_from_creation(self):
        old = os.umask(0)
        try:
            self.store().open_ballot(self.commits[0], **REQUEST)
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(os.stat(self.log_dir).st_mode), 0o700)
        for name in os.listdir(self.log_dir):
            self.assertEqual(stat.S_IMODE(os.stat(os.path.join(self.log_dir, name)).st_mode), 0o600)

    def test_concurrent_openings_keep_one_chain(self):
        errors = []

        def work():
            try:
                for commit in self.commits[:8]:
                    self.store().open_ballot(commit, **REQUEST)
            except Exception as e:                                    # noqa: BLE001
                errors.append(e)
        threads = [threading.Thread(target=work) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(len(self.log()), 32)

    def test_other_files_in_the_folder_do_not_block_the_log(self):
        self.store().open_ballot(self.commits[0], **REQUEST)
        for name in ("ghi chu.json", "00000001.json.tmp.ab"):
            with open(os.path.join(self.log_dir, name), "w", encoding="utf-8") as f:
                f.write("x")
        self.store().open_ballot(self.commits[1], **REQUEST)
        self.assertEqual(len(self.log()), 2)

    @needs_symlinks
    def test_log_inside_a_git_work_tree_is_refused(self):
        repo = os.path.join(self.dir, "repo")
        os.makedirs(os.path.join(repo, ".git"))
        os.chmod(repo, 0o700)                                         # để chỉ phép kiểm git work tree từ chối
        os.symlink(repo, self.log_dir)
        with self.assertRaises(sec.SecretPathError):
            self.store().open_ballot(self.commits[0], **REQUEST)
        self.assertEqual(os.listdir(repo), [".git"])

    def test_changes_and_gaps_are_detected(self):
        for commit in self.commits[:3]:
            self.store().open_ballot(commit, **REQUEST)
        names = sorted(os.listdir(self.log_dir))
        first = os.path.join(self.log_dir, names[0])
        with open(first, "rb") as f:
            good = f.read()
        os.unlink(first)
        with self.assertRaises(opstore.OpeningStoreError):
            self.log()
        self.store().open_ballot(self.commits[3], **REQUEST)          # vẫn ghi tiếp được sau chỗ trống
        with open(first, "wb") as f:
            f.write(good.replace(b"CASE-0a", b"CASE-0b"))
        with self.assertRaises(opstore.OpeningStoreError):
            self.log()
        with open(first, "wb") as f:
            f.write(good)
        self.assertEqual(len(self.log()), 4)


class TestCustody(StoreCase):
    WHY = {k: REQUEST[k] for k in ("reason_code", "case_ref")}

    def setUp(self):
        super().setUp()
        self.new_record = os.path.join(self.dir, "custodian", "run-1.dek.json")
        self.signers = {who: ed25519.Ed25519PrivateKey.generate() for who in REQUEST["verifiers"]}
        self.backup = os.path.join(self.dir, "backup.dek.json")
        self.data_backup = os.path.join(self.dir, "backup.enc")
        shutil.copy(self.record_path, self.backup)
        shutil.copy(self.data_path, self.data_backup)
        self.before = {p: file_sha256(p) for p in (self.data_path, os.path.join(self.run_dir, "manifest.json"),
                                                   os.path.join(self.run_dir, "hashchain.json"))}

    def rewrap(self, wrap, path=None, signers=None, run_dir=None, **change):
        self.store(run_dir).rewrap(wrap, path or self.new_record, signers or self.signers, **{**self.WHY, **change})

    def hand_over(self):
        """Bàn giao cho bên giữ khóa. Trả về kho mở bằng khóa riêng của họ."""
        custodian = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.rewrap(opstore.public_wrap(custodian.public_key()))
        return self.store(record_path=self.new_record, unwrap=opstore.private_unwrap(custodian))

    def retire(self, new, copies=None, ledger=None, store=None, **change):
        (store or self.store()).retire_key_record(new, [self.backup] if copies is None else copies,
                                                  self.commits if ledger is None else ledger, **{**REQUEST, **change})

    def erase(self, keys=None, data=None, store=None, **change):
        (store or self.store()).erase([self.backup] if keys is None else keys, [self.data_backup] if data is None else data,
                                      **{**REQUEST, "retention_until": PAST, **change})

    def refused(self, code):
        return self.assertRaisesRegex(opstore.OpeningRefused, f"^{code}$")

    def assert_unchanged(self):
        self.assertEqual({p: file_sha256(p) for p in self.before}, self.before)

    def assert_nothing_deleted(self):
        for path in (self.record_path, self.backup, self.data_path, self.data_backup):
            self.assertTrue(os.path.exists(path), path)

    def test_t_os_13_handover(self):
        new = self.hand_over()
        old_digest = file_sha256(self.record_path)
        self.assertTrue(os.path.exists(self.record_path))
        with mock.patch.dict(os.environ):
            del os.environ["BALLOT_SALT_KEY"]                         # bên giữ khóa không cần khóa của người vận hành
            self.assertTrue(new.verify(self.commits, **REQUEST)["ok"])
        self.retire(new)
        self.assertFalse(os.path.exists(self.record_path) or os.path.exists(self.backup))
        self.assertTrue(new.verify(self.commits, **REQUEST)["ok"])
        with self.assertRaises(sec.SecretKeyError):
            self.verify()
        self.assert_unchanged()
        signed = self.log()[0]
        self.assertEqual((signed["old_key_record_sha256"], signed["new_key_record_sha256"]),
                         (old_digest, file_sha256(self.new_record)))
        signatures = signed.pop("signatures")
        self.assertEqual(sorted(signatures), REQUEST["verifiers"])
        for who, s in signatures.items():
            key = self.signers[who].public_key()
            self.assertEqual(s["public_key"], key.public_bytes(opstore.Encoding.Raw, opstore.PublicFormat.Raw).hex())
            key.verify(bytes.fromhex(s["signature"]), opstore._canonical(signed))

    def test_key_rotation(self):
        new_key = Fernet.generate_key()
        self.rewrap(opstore.fernet_wrap(new_key))
        self.retire(self.store(record_path=self.new_record, unwrap=opstore.fernet_unwrap(new_key)))
        with mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": new_key.decode()}):
            self.assertTrue(self.verify(record_path=self.new_record)["ok"])
        self.assert_unchanged()

    @unittest.skipUnless(os.name == "posix", "quyền POSIX")
    def test_rewrap_into_loose_folder_is_refused_before_the_statement(self):
        folder = os.path.dirname(self.new_record)
        os.mkdir(folder)
        os.chmod(folder, 0o755)
        wrap = opstore.fernet_wrap(Fernet.generate_key())
        with self.assertRaises(sec.SecretPathError):
            self.rewrap(wrap)
        self.assertEqual([e for e in self.log() if e.get("event") == "KEY_REWRAPPED"], [])
        self.assertEqual(os.listdir(folder), [])
        os.chmod(folder, 0o700)                                       # đối chứng
        self.rewrap(wrap)
        self.assertTrue(os.path.isfile(self.new_record))
        self.assertEqual([e["event"] for e in self.log() if e.get("event") == "KEY_REWRAPPED"], ["KEY_REWRAPPED"])

    def test_rewrap_refusals_write_nothing(self):
        a, b = REQUEST["verifiers"]
        wrap = opstore.fernet_wrap(Fernet.generate_key())
        cases = [("TWO_VERIFIERS_REQUIRED", dict(signers=s)) for s in (
            {a: self.signers[a]}, {a: self.signers[a], b: self.signers[a]}, {a: self.signers[a], "Nguyen": self.signers[b]})]
        cases += [("REASON_CODE_NOT_ALLOWED", dict(reason_code="x")), ("CASE_REF_NOT_VALID", dict(case_ref="x"))]
        cases += [("KEY_RECORD_LOCATION", dict(path=os.path.join(d, "k.dek.json"))) for d in (
            self.run_dir, os.path.join(self.run_dir, "sub"), os.path.dirname(self.data_path))]
        for code, change in cases:
            with self.subTest(code, change=sorted(change)), self.refused(code):
                self.rewrap(wrap, **change)
        repo = os.path.join(self.dir, "repo")
        os.makedirs(os.path.join(repo, ".git"))
        with self.assertRaises(sec.SecretPathError):
            self.rewrap(wrap, path=os.path.join(repo, "k.dek.json"))
        with self.assertRaises(FileExistsError):
            self.rewrap(wrap, path=self.backup)
        with mock.patch.dict(os.environ, {"BALLOT_SALT_KEY": Fernet.generate_key().decode()}), \
                self.assertRaises(sec.SecretKeyError):
            self.rewrap(wrap)
        self.assertEqual(self.log()[-1]["code"], "STORE_NOT_READABLE")
        with mock.patch.object(opstore, "log_event", side_effect=OSError), self.assertRaises(OSError):
            self.rewrap(wrap)                                         # không ghi được nhật ký thì không có khóa mới
        self.assertFalse([e for e in self.log() if e["event"] == "KEY_REWRAPPED"])
        self.assertFalse(os.path.exists(self.new_record) or os.path.exists(os.path.join(repo, "k.dek.json")))

    def test_custody_actions_need_synthetic_data(self):
        real = self.make_run("run-real", self.entries, self.commits, manifest={"data_origin": "REAL_ELECTION"})
        with self.refused("NOT_SYNTHETIC_DATA"):
            self.rewrap(opstore.fernet_wrap(Fernet.generate_key()), run_dir=real)
        with self.refused("NOT_SYNTHETIC_DATA"):
            self.retire(self.store(real), store=self.store(real))
        with self.refused("NOT_SYNTHETIC_DATA"):
            self.erase([], [], store=self.store(real))

    def test_t_os_16_old_record_kept_when_the_new_one_fails(self):
        new = self.hand_over()
        with open(self.new_record, encoding="utf-8") as f:
            record = json.load(f)
        with open(self.new_record, "w", encoding="utf-8") as f:
            json.dump(dict(record, wrapped_dek=record["wrapped_dek"][::-1]), f)
        for name, ledger in (("bản ghi hỏng", self.commits), ("đối chiếu sai", self.commits[1:])):
            with self.subTest(name), self.refused("NEW_KEY_RECORD_NOT_VERIFIED"):
                self.retire(new, ledger=ledger)
            self.assertEqual((self.log()[-1]["event"], self.log()[-1]["run_id"]), ("INCIDENT", "run-1"))
            with open(self.new_record, "w", encoding="utf-8") as f:                     # lần sau: bản ghi đúng, sổ cái thiếu một phiếu
                json.dump(record, f)
        self.assert_nothing_deleted()
        self.assertTrue(self.verify()["ok"])

    def test_retire_refusals_delete_nothing(self):
        new = self.hand_over()
        for path in (self.data_path, self.new_record, os.path.join(self.run_dir, "manifest.json")):
            with self.subTest(os.path.basename(path)), self.refused("NOT_A_COPY"):
                self.retire(new, [self.backup, path])
        with self.refused("COPY_NOT_FOUND"):                          # đường dẫn gõ sai là một bản sao chưa bị hủy
            self.retire(new, [self.backup, self.backup + "x"])
        with self.refused("NO_SIGNED_REWRAP"):
            self.retire(self.store())
        for change, code in ((dict(verifiers=["OP-0000000a"]), "TWO_VERIFIERS_REQUIRED"), (dict(reason_code="x"), "REASON_CODE_NOT_ALLOWED")):
            with self.refused(code):
                self.retire(new, **change)
        self.assert_nothing_deleted()
        self.assert_unchanged()

    def test_retire_checks_both_signatures(self):
        new = self.hand_over()
        event = self.log()[0]
        shutil.rmtree(self.log_dir)
        a, b = REQUEST["verifiers"]
        signed = event["signatures"]
        for name, signatures in (("không chữ ký", {}), ("một chữ ký", {a: signed[a]}), ("một khóa hai lần", {a: signed[a], b: signed[a]}),
                                 ("viết hoa để giả hai khóa", {a: signed[a], b: {k: v.upper() for k, v in signed[a].items()}}),
                                 ("không phải dict", None), ("thiếu trường", {a: {}, b: {}}), ("chữ ký sai", {a: signed[a], b: dict(signed[b], signature="00" * 64)})):
            opstore.log_event(self.log_dir, dict(event, signatures=signatures))
            with self.subTest(name), self.refused("NO_SIGNED_REWRAP"):
                self.retire(new)
        opstore.log_event(self.log_dir, dict(event, case_ref="CASE-" + "ff" * 16))      # nội dung bị đổi sau khi ký
        with self.refused("NO_SIGNED_REWRAP"):
            self.retire(new)
        self.assert_nothing_deleted()
        opstore.log_event(self.log_dir, event)
        self.retire(new)

    def test_retire_refuses_another_store_with_the_same_run_id(self):
        self.hand_over()
        other = make_entries(3)
        secrets = os.path.join(self.dir, "secrets-other")
        os.mkdir(secrets, 0o700)
        run_dir = self.make_run("run-1", other, [commit_of(e) for e in other], folder="other", secrets=secrets)
        with self.refused("NOT_THE_SAME_RUN"):
            self.retire(opstore.OpeningStore(run_dir, secrets), ledger=[commit_of(e) for e in other])
        self.assert_nothing_deleted()

    def test_t_os_10_erase_one_run(self):
        entries2 = make_entries()
        commits2 = [commit_of(e) for e in entries2]
        run2 = self.make_run("run-2", entries2, commits2)
        before2 = {p: file_sha256(p) for p in (os.path.join(run2, n) for n in os.listdir(run2))}
        future = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
        for until in (None, future):
            with self.subTest(str(until)), self.refused("RETENTION_NOT_ENDED"):
                self.erase(retention_until=until)
        for keys, data in (([self.backup, os.path.join(self.run_dir, "manifest.json")], []), ([], [opstore.store_paths(self.secrets, "run-2")[0]])):
            with self.refused("NOT_A_COPY"):
                self.erase(keys, data)
        with self.refused("COPY_NOT_FOUND"):
            self.erase([self.backup + "x"])
        with self.refused("TWO_VERIFIERS_REQUIRED"):
            self.erase(verifiers=["OP-0000000a"] * 2)
        self.assertTrue(self.verify()["ok"])
        self.assert_nothing_deleted()
        manifest, chain = (os.path.join(self.run_dir, n) for n in ("manifest.json", "hashchain.json"))
        self.erase()
        self.assertFalse([p for p in (self.data_path, self.record_path, self.backup, self.data_backup) if os.path.exists(p)])
        self.assertEqual({p: file_sha256(p) for p in (manifest, chain)}, {p: self.before[p] for p in (manifest, chain)})
        started, erased = self.log()[-2:]
        self.assertEqual((started["event"], erased["event"], erased["run_id"]), ("RUN_ERASED_STARTED", "RUN_ERASED", "run-1"))
        self.assertIn(self.before[self.data_path], erased["sha256"])
        with self.assertRaises(sec.SecretKeyError):
            self.verify()
        with self.refused("COPY_NOT_FOUND"):                          # đã hủy xong thì không "hủy" lần nữa
            self.erase()
        self.assertTrue(self.verify(run2, commits2)["ok"])
        self.assertEqual({p: file_sha256(p) for p in before2}, before2)

    def test_erase_refused_while_another_key_record_is_alive(self):
        new_key = Fernet.generate_key()
        self.rewrap(opstore.fernet_wrap(new_key))
        with self.refused("ANOTHER_KEY_RECORD_EXISTS"):
            self.erase()
        self.assert_nothing_deleted()
        new = self.store(record_path=self.new_record, unwrap=opstore.fernet_unwrap(new_key))
        with self.refused("ANOTHER_KEY_RECORD_EXISTS"):               # nhìn từ bản ghi mới, bản ghi cũ còn sống
            self.erase([], store=new)
        self.erase([self.backup, self.new_record])                    # khai đủ mọi bản ghi khóa thì hủy được
        self.assertFalse(os.path.exists(self.new_record) or os.path.exists(self.record_path))

    def test_erase_after_the_old_record_was_retired(self):
        new = self.hand_over()
        self.retire(new)
        self.erase([], store=new)
        self.assertFalse(os.path.exists(self.new_record) or os.path.exists(self.data_path))

    def test_erase_can_declare_a_record_that_no_longer_exists(self):
        self.rewrap(opstore.fernet_wrap(Fernet.generate_key()))
        lost = file_sha256(self.new_record)
        os.unlink(self.new_record)
        with self.refused("ANOTHER_KEY_RECORD_EXISTS"):
            self.erase()
        for wrong in ("Nguyen Van A 079012345678", "0" * 64, None):
            with self.subTest(wrong), self.refused("NOT_A_KNOWN_KEY_RECORD"):
                self.erase(declared_destroyed=[lost, wrong])
        self.assertNotIn("Nguyen", json.dumps(self.log()))
        self.erase(declared_destroyed=[lost])
        self.assertEqual(self.log()[-1]["declared_destroyed"], [lost])

    def test_a_record_that_still_exists_cannot_be_declared_destroyed(self):
        in_keys = os.path.join(os.path.dirname(self.record_path), "run-1-new.dek.json")
        self.rewrap(opstore.fernet_wrap(Fernet.generate_key()), path=in_keys)
        for digest in (file_sha256(in_keys), file_sha256(self.record_path)):
            with self.refused("KEY_RECORD_STILL_EXISTS"):
                self.erase(declared_destroyed=[digest])
        self.assert_nothing_deleted()

    def test_failed_write_of_the_new_record_is_logged(self):
        with mock.patch.object(sec, "_atomic_write_restricted", side_effect=self.fail_on(self.new_record)), \
                self.assertRaises(OSError):
            self.rewrap(opstore.fernet_wrap(Fernet.generate_key()))
        self.assertEqual([e["event"] for e in self.log()], ["KEY_REWRAPPED", "KEY_RECORD_NOT_WRITTEN"])
        self.erase()                                                  # bản ghi chưa từng tồn tại không chặn việc hủy

    def test_interruption_after_the_new_record_is_in_place(self):
        real = sec._atomic_write_restricted

        def write(path, data):
            real(path, data)
            if path == self.new_record:
                raise KeyboardInterrupt
        with mock.patch.object(sec, "_atomic_write_restricted", write), self.assertRaises(KeyboardInterrupt):
            self.rewrap(opstore.fernet_wrap(Fernet.generate_key()))
        self.assertTrue(os.path.exists(self.new_record))
        with self.refused("ANOTHER_KEY_RECORD_EXISTS"):
            self.erase()

    @staticmethod
    def fail_on(target):
        real = sec._atomic_write_restricted

        def write(path, data):
            if path == target:
                raise OSError("đĩa đầy")
            real(path, data)
        return write

    def interrupted(self, action, after):
        """Chạy action nhưng dừng đột ngột sau `after` lần xóa."""
        real, count = os.unlink, [0]

        def unlink(path, *a, **k):
            if str(path).endswith((".enc", ".dek.json")):
                if count[0] == after:
                    raise KeyboardInterrupt
                count[0] += 1
            real(path, *a, **k)
        with mock.patch.object(opstore.os, "unlink", unlink), self.assertRaises(KeyboardInterrupt):
            action()

    def test_interrupted_erase_can_be_finished(self):
        self.interrupted(self.erase, after=2)                         # hai bản ghi khóa bị hủy trước dữ liệu
        self.assertFalse(os.path.exists(self.record_path) or os.path.exists(self.backup))
        self.assertTrue(os.path.exists(self.data_path) and os.path.exists(self.data_backup))
        self.assertEqual(self.log()[-1]["event"], "RUN_ERASED_STARTED")
        self.erase()
        self.assertFalse([p for p in (self.data_path, self.record_path, self.backup, self.data_backup) if os.path.exists(p)])
        self.assertEqual([e["event"] for e in self.log()], ["RUN_ERASED_STARTED"] * 2 + ["RUN_ERASED"])

    def test_resumed_erase_cannot_drop_a_copy(self):
        self.rewrap(opstore.fernet_wrap(Fernet.generate_key()))
        self.interrupted(lambda: self.erase([self.backup, self.new_record]), after=1)
        left = [p for p in (self.new_record, self.backup, self.record_path, self.data_backup) if os.path.exists(p)]
        for keys, data in (([], []), ([self.backup + "x", self.new_record], None), ([self.backup, self.new_record], [])):
            with self.subTest(keys=len(keys), data=data), self.refused("ALL_COPIES_OF_THE_FIRST_CALL_REQUIRED"):
                self.erase(keys, data)
        with self.refused("COPY_NOT_FOUND"):                          # bản sao khai thêm mà gõ sai
            self.erase([self.backup, self.new_record, self.backup + "x"])
        self.assertEqual([p for p in left if not os.path.exists(p)], [])
        self.erase([self.backup, self.new_record])
        self.assertFalse([p for p in left if os.path.exists(p)])

    def test_copies_in_their_default_place_must_be_declared(self):
        new = self.hand_over()
        by_copy = self.store(record_path=self.backup, data_path=self.data_backup)
        with self.refused("UNDECLARED_COPY"):
            self.retire(new, [], store=by_copy)
        for keys, data in (([], [self.data_path]), ([self.record_path], [])):
            with self.refused("UNDECLARED_COPY"):
                self.erase([self.new_record, *keys], data, store=by_copy)
        self.assert_nothing_deleted()
        self.erase([self.new_record, self.record_path], [self.data_path], store=by_copy)
        self.assertFalse([p for p in (self.record_path, self.backup, self.data_path, self.data_backup) if os.path.exists(p)])

    def test_resumed_erase_with_another_record_path(self):
        third = os.path.join(self.dir, "third.dek.json")
        shutil.copy(self.record_path, third)
        self.interrupted(self.erase, after=1)
        with self.refused("ALL_COPIES_OF_THE_FIRST_CALL_REQUIRED"):
            self.erase([], store=self.store(record_path=third))
        self.erase([self.backup, self.record_path], store=self.store(record_path=third))
        self.assertFalse([p for p in (third, self.record_path, self.backup, self.data_path) if os.path.exists(p)])

    def test_custodian_folder_without_the_operator_keys(self):
        new = self.hand_over()
        self.retire(new)
        secrets = os.path.join(self.dir, "custodian-secrets")
        os.mkdir(secrets, 0o700)
        store = opstore.OpeningStore(self.run_dir, secrets, data_path=self.data_backup, record_path=self.new_record)
        self.erase([], [self.data_path], store=store)
        self.assertFalse(os.path.exists(self.new_record) or os.path.exists(self.data_path))

    def test_resumed_erase_sees_a_record_made_in_between(self):
        self.interrupted(self.erase, after=0)
        self.rewrap(opstore.fernet_wrap(Fernet.generate_key()))
        with self.refused("ANOTHER_KEY_RECORD_EXISTS"):
            self.erase()
        self.assert_nothing_deleted()
        self.erase([self.backup, self.new_record])
        self.assertFalse(os.path.exists(self.new_record))

    def test_resumed_retire_cannot_drop_a_copy(self):
        new = self.hand_over()
        self.interrupted(lambda: self.retire(new), after=1)
        with self.refused("ALL_COPIES_OF_THE_FIRST_CALL_REQUIRED"):
            self.retire(new, [])
        self.assertEqual(self.log()[-1]["code"], "ALL_COPIES_OF_THE_FIRST_CALL_REQUIRED")
        self.retire(new)
        self.assertFalse(os.path.exists(self.record_path) or os.path.exists(self.backup))

    def test_interrupted_retire_can_be_finished(self):
        new = self.hand_over()
        self.interrupted(lambda: self.retire(new), after=1)
        self.retire(new)
        self.assertFalse(os.path.exists(self.record_path) or os.path.exists(self.backup))
        self.assertEqual([e["event"] for e in self.log()][-3:], ["KEY_RECORD_DESTROYED_STARTED"] * 2 + ["KEY_RECORD_DESTROYED"])
        self.assertTrue(new.verify(self.commits, **REQUEST)["ok"])

    def test_nothing_is_deleted_when_the_log_cannot_be_written(self):
        new = self.hand_over()
        with mock.patch.object(opstore, "log_event", side_effect=OSError):
            for action in (lambda: self.retire(new), lambda: self.erase([self.backup, self.new_record])):
                with self.assertRaises(OSError):
                    action()
        self.assert_nothing_deleted()


if __name__ == "__main__":
    unittest.main()
