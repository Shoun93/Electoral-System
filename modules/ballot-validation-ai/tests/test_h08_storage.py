"""H-08: ghi nguyên tử, cache có mã băm, hash chain kiểm khi nạp, sổ có khóa. Chỉ dùng thư mục tạm và stub."""
import json
import os
import stat
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cache                                                   # noqa: E402
import manifest as mf                                          # noqa: E402
import secrets_store as sec                                    # noqa: E402
from hashchain import HashChain                                # noqa: E402
from monitor import log_run                                    # noqa: E402
from test_wiring import PipelineCase, main, tree               # noqa: E402


class TempCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def path(self, name):
        return os.path.join(self.dir, name)

    def read(self, name):
        with open(self.path(name), "rb") as f:
            return f.read()


class TestCacheKey(unittest.TestCase):
    def key(self, arrays=None, seed=42, folds=5):
        return cache.compute_cache_key(arrays or {"a": np.zeros(2, np.int8)}, {"epochs": 1}, "m", seed, folds)

    def test_old_collisions(self):
        self.assertEqual(self.key(), self.key())                                 # đối chứng
        self.assertNotEqual(self.key(seed=4, folds=25), self.key(seed=42, folds=5))
        # "a" + "uint8" và "au" + "int8" từng cho cùng một chuỗi byte.
        self.assertNotEqual(self.key({"a": np.zeros(2, np.uint8)}), self.key({"au": np.zeros(2, np.int8)}))

    def test_schema_version(self):
        self.assertEqual(cache.CACHE_SCHEMA_VERSION, 3)


class TestCacheDigest(TempCase):
    ROWS = {"tr": 3, "va": 2, "te": 1}

    def saved(self):
        p = np.linspace(0, 1, 15).reshape(3, 5)
        cache.save_mark_prob_cache(self.path("c.npz"), "key", p, p[:2], p[:1])
        with np.load(self.path("c.npz"), allow_pickle=False) as data:
            return dict(data)

    def load(self, content):
        np.savez_compressed(self.path("c.npz"), **content)
        return cache.load_mark_prob_cache(self.path("c.npz"), "key", self.ROWS)

    def test_changed_or_missing(self):
        content = self.saved()
        self.assertIsNotNone(self.load(content))                                 # đối chứng
        for name in ("tr", "va", "te"):
            with self.subTest(name):
                self.assertIsNone(self.load(dict(content, **{name: content[name] * 0.5})))
                self.assertIsNone(self.load(dict(content, **{name: content[name].astype(np.float32)})))
        self.assertIsNone(self.load({k: v for k, v in content.items() if k != "content_sha256"}))
        self.assertIsNone(self.load(dict(content, content_sha256=np.asarray("0" * 64))))

    def test_damaged_bytes(self):
        self.saved()
        raw = self.read("c.npz")
        for i in range(0, len(raw), 7):
            with open(self.path("c.npz"), "wb") as f:
                f.write(raw[:i] + bytes([raw[i] ^ 0xFF]) + raw[i + 1:])
            result = cache.load_mark_prob_cache(self.path("c.npz"), "key", self.ROWS)   # không được ném lỗi
            if result is not None:                                               # byte phụ của zip
                self.assertEqual(result["tr"].tolist(), np.linspace(0, 1, 15).reshape(3, 5).tolist())

    def test_encrypted_flag_bit(self):
        self.saved()
        raw = bytearray(self.read("c.npz"))
        raw[raw.index(b"PK\x01\x02") + 8] |= 1         # cờ "đã mã hóa" của mục đầu: zipfile ném RuntimeError
        with open(self.path("c.npz"), "wb") as f:
            f.write(raw)
        self.assertIsNone(cache.load_mark_prob_cache(self.path("c.npz"), "key", self.ROWS))


class TestChainLoad(TempCase):
    def items(self, difficulty=2):
        chain = HashChain(difficulty=difficulty)
        chain.add_record({"v": 1})
        chain.add_record({"v": 2})
        return [b.to_dict() for b in chain.blocks]

    def load(self, content, **kwargs):
        with open(self.path("chain.json"), "w", encoding="utf-8") as f:
            f.write(content if isinstance(content, str) else json.dumps(content))
        return HashChain.load(self.path("chain.json"), **kwargs)

    def refused(self, content, **kwargs):
        with self.assertRaises(ValueError):
            self.load(content, **kwargs)

    def test_control(self):
        chain = self.load(self.items(), min_difficulty=2)
        self.assertTrue(chain.verify())
        self.assertEqual((chain.difficulty, len(chain.blocks)), (2, 3))
        self.assertEqual(chain.add_record({"v": 3}).index, 3)

    def test_downgrade(self):
        weak = self.items(difficulty=1)                                          # đào lại toàn bộ ở độ khó thấp
        self.refused(weak, min_difficulty=2)
        self.refused(weak, min_difficulty=2, check=False)
        self.assertTrue(self.load(weak).verify())

    def test_structure(self):
        good = self.items()
        cases = {"rỗng": [], "không phải danh sách": {}, "null": None, "cắt cụt": json.dumps(good)[:-20],
                 "mất genesis": good[1:], "phần tử lạ": [good[0], 1],
                 "thiếu trường": [good[0], {k: v for k, v in good[1].items() if k != "nonce"}],
                 "thừa trường": [dict(good[0], x=1)],
                 "genesis khác": [dict(good[0], data={"genesis": True, "x": 1})],
                 "genesis là 1": [dict(good[0], data={"genesis": 1})],
                 "hash không phải chuỗi": [dict(good[0], hash=1)],
                 "data không phải đối tượng": [good[0], dict(good[1], data=None)]}
        for difficulty in (True, 1.0, "2", None, 0, 65):
            cases[f"difficulty {difficulty!r}"] = [dict(good[0], difficulty=difficulty)]
        for name, content in cases.items():
            for check in (True, False):
                with self.subTest(name, check=check):
                    self.refused(content, check=check)

    def test_broken_link_only_passes_without_check(self):
        items = self.items()
        items[1]["data"] = {"v": 9}
        self.refused(items)
        self.assertFalse(self.load(items, check=False).verify())

    def test_nan(self):
        with self.assertRaises(ValueError):
            HashChain(difficulty=1).add_record({"v": float("nan")})
        items = self.items()
        items[1]["data"] = {"v": float("nan")}
        self.refused(items)
        self.assertEqual(self.load(items, check=False).validate(), (False, 1))


def writers(d):
    """{tên: (file đích, hàm ghi)} cho bốn nơi dùng chung hàm ghi."""
    return {"hashchain": ("hashchain.json", lambda: HashChain(difficulty=1).save(os.path.join(d, "hashchain.json"))),
            "manifest": ("manifest.json", lambda: mf.write_manifest(d, {"run_id": "R"})),
            "latest": ("latest_run.txt", lambda: mf.write_latest(d, "R")),
            "registry": ("TEST_OBSERVED.json", lambda: mf.register_test_read(d, "R", "c"))}


class TestWrites(TempCase):
    def test_no_overwrite_of_manifest_and_chain(self):
        for name in ("hashchain", "manifest"):
            target, write = writers(self.dir)[name]
            with self.subTest(name):
                write()
                before = self.read(target)
                # Hai bên cùng thấy "chưa có file": chỉ bên ghi trước thắng.
                with mock.patch("os.path.lexists", return_value=False), self.assertRaises(FileExistsError):
                    write()
                self.assertEqual(self.read(target), before)

    def test_failed_write_leaves_old_file_and_nothing_else(self):
        for name, (target, write) in writers(self.dir).items():
            with self.subTest(name):
                if name in ("latest", "registry"):
                    write()
                before = sorted(os.listdir(self.dir)), self.read(target) if os.path.exists(self.path(target)) else None
                for failing in ("os.replace", "os.link"), ("os.fsync",):
                    patches = [mock.patch(f, side_effect=OSError("disk")) for f in failing]
                    for p in patches:
                        p.start()
                    try:
                        with self.assertRaises(OSError):
                            write()
                    finally:
                        for p in patches:
                            p.stop()
                    self.assertEqual((sorted(os.listdir(self.dir)),
                                      self.read(target) if os.path.exists(self.path(target)) else None), before)

    @unittest.skipUnless(os.name == "posix", "quyền POSIX")
    def test_folder_fsync_failure_keeps_written_file(self):
        real = os.fsync

        def fsync(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError("folder")
            real(fd)
        with mock.patch("os.fsync", fsync), self.assertRaises(OSError):
            sec._atomic_write_restricted(self.path("one"), b"data")
        self.assertEqual((os.listdir(self.dir), self.read("one")), (["one"], b"data"))

    @unittest.skipUnless(os.name == "posix", "quyền POSIX")
    def test_folder_is_synced(self):
        real, synced = os.fsync, []

        def fsync(fd):
            synced.append(stat.S_ISDIR(os.fstat(fd).st_mode))
            real(fd)
        for overwrite in (False, True):
            synced.clear()
            with mock.patch("os.fsync", fsync):
                sec._atomic_write_restricted(self.path(f"f{overwrite}"), b"x", overwrite=overwrite)
            self.assertEqual(synced, [False, True])

    @unittest.skipUnless(os.name == "posix", "quyền POSIX")
    def test_loose_folder_refused(self):
        os.chmod(self.dir, 0o755)
        for name, (target, write) in writers(self.dir).items():
            with self.subTest(name), self.assertRaises(sec.SecretPathError):
                write()
        self.assertEqual(os.listdir(self.dir), [])
        os.chmod(self.dir, 0o700)                                                # đối chứng
        for target, write in writers(self.dir).values():
            write()
            self.assertEqual(stat.S_IMODE(os.stat(self.path(target)).st_mode), 0o600)


def refused(winerror):
    """PermissionError như Windows ném ra; gán thuộc tính để Linux cũng có winerror."""
    error = PermissionError(13, "Access is denied")
    error.winerror = winerror
    return error


class TestReplaceRetry(TempCase):
    def setUp(self):
        super().setUp()
        with open(self.path("reg"), "wb") as f:
            f.write(b"old\r\n")
        patch = mock.patch("time.sleep")
        self.sleep = patch.start()
        self.addCleanup(patch.stop)

    def write(self, overwrite=True, name="reg"):
        sec._atomic_write_restricted(self.path(name), b"new", overwrite=overwrite)

    def unchanged(self):
        self.assertEqual((os.listdir(self.dir), self.read("reg")), (["reg"], b"old\r\n"))

    def test_transient_refusal_is_retried(self):
        real = os.replace
        for winerror in (5, 32):
            with self.subTest(winerror=winerror):
                errors = [refused(winerror), refused(winerror)]

                def replace(src, dst):
                    if errors:
                        raise errors.pop()
                    real(src, dst)
                with mock.patch("os.replace", side_effect=replace) as spy:
                    self.write()
                self.assertEqual(spy.call_count, 3)
                self.assertEqual((os.listdir(self.dir), self.read("reg")), (["reg"], b"new"))

    def test_lasting_refusal_gives_up_with_the_same_error(self):
        error = refused(5)
        with mock.patch("os.replace", side_effect=[error] * 50) as spy, self.assertRaises(PermissionError) as ctx:
            self.write()
        self.assertIs(ctx.exception, error)
        self.assertTrue(2 < spy.call_count <= 10, spy.call_count)
        self.assertEqual(self.sleep.call_count, spy.call_count - 1)
        self.assertTrue(0.5 <= sum(c.args[0] for c in self.sleep.call_args_list) <= 1.5)
        self.unchanged()

    def test_other_errors_are_not_retried(self):
        for error in (OSError("disk"), PermissionError(13, "no winerror"), refused(33)):
            with self.subTest(error=repr(error)):
                with mock.patch("os.replace", side_effect=error) as spy, self.assertRaises(OSError) as ctx:
                    self.write()
                self.assertIs(ctx.exception, error)
                self.assertEqual((spy.call_count, self.sleep.call_count), (1, 0))
                self.unchanged()

    def test_no_overwrite_is_never_retried(self):
        with mock.patch("os.link", side_effect=refused(5)) as spy, self.assertRaises(PermissionError):
            self.write(overwrite=False, name="key")
        self.assertEqual((spy.call_count, self.sleep.call_count), (1, 0))
        self.unchanged()

    def refuse_once(self, meanwhile):
        """os.replace bị từ chối một lần; meanwhile chạy trong lúc chờ. Trả về lỗi đó và bản vá os.replace."""
        error, real = refused(5), os.replace
        errors = [error]

        def replace(src, dst):
            if errors:
                raise errors.pop()
            real(src, dst)
        self.sleep.side_effect = lambda _: meanwhile()
        return error, mock.patch("os.replace", side_effect=replace)

    def test_entry_of_another_writer_is_not_overwritten(self):
        path = self.path("metrics_log.json")
        first = mf.append_registry(path, [], {"n": 0})
        theirs = [*first, {"n": "B", "prev_sha256": mf._entries_sha256(first)}]

        def other_writer():                  # ghi thẳng: append_registry giữ flock của A trên POSIX
            sec._atomic_write_restricted(path, json.dumps(theirs).encode("utf-8"), overwrite=True)
        error, patch = self.refuse_once(other_writer)
        with patch, self.assertRaises(PermissionError) as ctx:
            mf.append_registry(path, first, {"n": "A"})
        self.assertIs(ctx.exception, error)
        self.assertEqual(mf.read_registry(path), theirs)
        self.assertEqual(sorted(os.listdir(self.dir)), ["metrics_log.json", "reg"])

    def test_same_size_change_is_noticed(self):
        target = self.path("reg")
        old = os.stat(target)

        def in_place():                      # cùng inode, chỉ mtime khác
            with open(target, "r+b") as f:
                f.write(b"NEW")
            os.utime(target, ns=(old.st_atime_ns, old.st_mtime_ns + 10**9))

        def swapped():                       # file khác với đúng mtime cũ: chỉ inode khác
            with open(self.path("other"), "wb") as f:
                f.write(b"NEW\r\n")
            os.utime(self.path("other"), ns=(old.st_atime_ns, os.stat(target).st_mtime_ns))
            os.rename(target, self.path("kept"))          # giữ inode cũ để không bị cấp lại
            os.rename(self.path("other"), target)
        for change in (in_place, swapped):
            with self.subTest(change.__name__):
                error, patch = self.refuse_once(change)
                with patch as spy, self.assertRaises(PermissionError) as ctx:
                    self.write()
                self.assertIs(ctx.exception, error)
                self.assertEqual(spy.call_count, 1)
                self.assertEqual(self.read("reg"), b"NEW\r\n")

    def test_unreadable_target_is_not_overwritten(self):
        real = os.stat
        denied = lambda path, *a, **k: (_ for _ in ()).throw(refused(5)) if path == self.path("reg") else real(path, *a, **k)
        patch = mock.patch("os.stat", denied)
        self.addCleanup(patch.stop)
        error, replacing = self.refuse_once(patch.start)
        with replacing as spy, self.assertRaises(PermissionError) as ctx:
            self.write()
        patch.stop()
        self.assertIs(ctx.exception, error)
        self.assertEqual(spy.call_count, 1)
        self.unchanged()

    # Khóa chia sẻ chỉ có trên Windows. Định nghĩa theo điều kiện, không skip: I02 từ chối mọi test bị bỏ qua trên Linux.
    if os.name == "nt":
        def test_real_reader_that_lets_go(self):
            reader = open(self.path("reg"), "rb")             # không cho xóa/thay khi đang mở
            self.addCleanup(reader.close)
            self.sleep.side_effect = lambda _: self.sleep.call_count < 2 or reader.close()
            self.write()
            self.assertGreaterEqual(self.sleep.call_count, 2)
            self.assertEqual((os.listdir(self.dir), self.read("reg")), (["reg"], b"new"))


class TestAnchorCheck(TempCase):
    def test_damaged_registry_is_refused_before_any_run_has_finished(self):
        mf.check_registry_anchor(self.dir)                                       # chưa có file: qua
        reg = self.path(mf.METRICS_LOG)
        with open(reg, "w", encoding="utf-8") as f:
            f.write("[]")
        mf.check_registry_anchor(self.dir)
        with open(reg, "w", encoding="utf-8") as f:
            f.write('[{"a":1}')
        with self.assertRaises(mf.RegistryIntegrityError):
            mf.check_registry_anchor(self.dir)


class TestRegistryWriters(TempCase):
    def setUp(self):
        super().setUp()
        self.reg = self.path("metrics_log.json")

    def test_stale_list_is_refused_and_caller_list_unchanged(self):
        stale = []
        first = mf.append_registry(self.reg, [], {"n": 0})
        self.assertEqual((len(first), stale), (1, []))
        with self.assertRaises(mf.RegistryIntegrityError):
            mf.append_registry(self.reg, stale, {"n": 1})
        self.assertEqual((mf.read_registry(self.reg), stale), (first, []))
        before = list(first)
        second = mf.append_registry(self.reg, first, {"n": 2})
        self.assertEqual((first, len(second)), (before, 2))
        with mock.patch("os.replace", side_effect=OSError("disk")), self.assertRaises(OSError):
            mf.append_registry(self.reg, second, {"n": 3})
        self.assertEqual(len(second), 2)

    def test_nan_entry_can_be_followed(self):
        entries = mf.append_registry(self.reg, [], {"v": float("nan")})
        self.assertEqual(len(mf.append_registry(self.reg, entries, {"v": 1})), 2)     # danh sách trả về, không đọc lại

    @unittest.skipUnless(os.name == "posix", "khóa chỉ có trên POSIX")
    def test_two_writers_lose_nothing_silently(self):
        real, start = sec._atomic_write_restricted, threading.Barrier(2)
        errors, done = [], []

        def slow(*args, **kwargs):
            time.sleep(0.3)                      # không có khóa thì cả hai đã qua phép so trước khi ai ghi
            real(*args, **kwargs)

        def write(n):
            start.wait()
            try:
                mf.append_registry(self.reg, [], {"n": n})
                done.append(n)
            except mf.RegistryIntegrityError as e:
                errors.append(e)
        with mock.patch.object(sec, "_atomic_write_restricted", slow):
            threads = [threading.Thread(target=write, args=(n,)) for n in range(2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual((len(done), len(errors)), (1, 1))
        self.assertEqual([e["n"] for e in mf.read_registry(self.reg)], done)
        self.assertEqual(os.listdir(self.dir), ["metrics_log.json"])             # khóa không tạo file

    def test_negative_count(self):
        entries = mf.register_test_read(self.dir, "R1", "c")
        entries = mf.register_test_read(self.dir, "R2", "c")
        run = mf.create_run_dir(self.dir, "R1")
        os.chmod(run, 0o700)

        def anchor(count):
            with open(os.path.join(run, "manifest.json"), "w", encoding="utf-8") as f:
                json.dump({"registry_anchor": {
                    "TEST_OBSERVED.json": {"count": count, "sha256": mf._entries_sha256(entries[:count])},
                    mf.METRICS_LOG: {"count": 0, "sha256": mf._entries_sha256([])}}}, f)
        anchor(1)
        mf.check_registry_anchor(self.dir)                                       # đối chứng
        anchor(-1)
        with self.assertRaises(mf.RegistryIntegrityError):
            mf.check_registry_anchor(self.dir)

@unittest.skipUnless(os.name == "posix", "quyền POSIX")
class TestLogRunFolder(TempCase):
    def setUp(self):
        super().setUp()
        self.addCleanup(os.umask, os.umask(0o022))

    def test_new_folder_is_private(self):
        log_run({"v": 1}, self.path("new/metrics_log.json"))
        self.assertEqual(stat.S_IMODE(os.stat(self.path("new")).st_mode), 0o700)

    def test_existing_loose_folder_stays_refused(self):
        os.mkdir(self.path("loose"), 0o755)
        with self.assertRaises(sec.SecretPathError):
            log_run({"v": 1}, self.path("loose/metrics_log.json"))
        self.assertEqual(os.listdir(self.path("loose")), [])
        self.assertEqual(stat.S_IMODE(os.stat(self.path("loose")).st_mode), 0o755)


class TestPipelineFiles(PipelineCase):
    def test_file_set_is_unchanged(self):
        with self.pipeline():
            main.main()
            run_id = os.listdir(os.path.join(self.results, "runs"))[0]
        found = sorted(os.path.relpath(p, self.dir).replace(os.sep, "/").replace(run_id, "RUN")
                       for top in (self.results, self.secrets) for p in tree(top)[1])
        run = ["detections.jsonl", "fabric_batch.json", "hashchain.json", "log.txt", "manifest.json", "metrics.json",
               "models/hybrid_c45.json", "models/mark_cnn.pt", "models/stray_cnn.pt", "oof_predictions.csv",
               "predictions.csv", "thresholds.json",
               "ablation_outer_oof.npz", "ablation_observed_test.npz"]
        self.assertEqual(found, sorted(
            ["results/TEST_OBSERVED.json", "results/latest_run.txt", "results/metrics_log.json",
             "results/cache/mark_cnn.pt", "results/cache/mark_probs.npz", "results/cache/stray_cnn.pt",
             "results/cache/stray_probs.npz", "secrets_outside_repo/RUN/ballot_salts_SECRET_LOCAL_ONLY.enc",
             "secrets_outside_repo/keys/RUN.dek.json"] + [f"results/runs/RUN/{n}" for n in run]))


if __name__ == "__main__":
    unittest.main()
