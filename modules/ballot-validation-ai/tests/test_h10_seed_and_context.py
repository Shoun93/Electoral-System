"""H-10: bộ sinh phiếu hợp lệ tách seed, và ngữ cảnh build của image chaincode.

Ảnh sinh ra là GIẢ LẬP, chỉ ghi vào thư mục tạm. Mẫu phiếu là bản vẽ nghiên cứu của dự án,
KHÔNG phải mẫu phiếu bầu cử chính thức. Không build image: phần .dockerignore chỉ đọc mẫu.
"""
import contextlib
import glob
import hashlib
import inspect
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATASET = os.path.join(REPO, "dataset")
CHAINCODE = os.path.join(REPO, "modules", "blockchain-ledger", "chaincode", "ballot")
sys.path.insert(0, DATASET)
import generate_valid as gv  # noqa: E402

SECRETS = ("server.key", "keys/server.key.bak", "priv_sk", "tls/ca.pem", "tls/ca.crt", "ca.cer", "ca.der",
           "user.p12", "user.pfx", "data.enc", "MY_SECRET.txt", ".env", "merkle/.env.local", "wallet/admin.id",
           "wallets/admin.id", "organizations/peer/tls/a.txt", "msp/signcerts/a.txt", "crypto/keystore/a",
           "electoral-local/a", ".git/config", "a.zip", "b/a.tar", "a.tar.gz", "a.tgz", "a.gz", "a.7z", "a.rar",
           "a.bz2", "a.xz")


def _records(base_dir):
    with open(os.path.join(base_dir, "metadata", "samples.jsonl"), encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def _file_hash(path):
    with open(path, "rb") as stream:
        return hashlib.sha256(stream.read()).hexdigest()


def _generate(out, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return gv.generate_valid(out, n=5, **kwargs)


def _excluded(path, patterns):
    """Cách Docker khớp mẫu: `**/` là mọi độ sâu, `*` không qua dấu `/`, khớp thư mục thì loại cả cây."""
    parts = path.split("/")
    for pattern in patterns:
        regex = re.escape(pattern).replace(r"\*\*/", "(?:.*/)?").replace(r"\*", "[^/]*")
        if any(re.fullmatch(regex, "/".join(parts[:i])) for i in range(1, len(parts) + 1)):
            return True
    return False


class TestValidGenerator(unittest.TestCase):
    def test_default_seed_differs_from_main_generator(self):
        self.assertEqual(gv.VALID_SEED, 1042)
        self.assertNotEqual(gv.VALID_SEED, gv.gd.RANDOM_SEED)
        self.assertEqual(inspect.signature(gv.generate_valid).parameters["seed"].default, gv.VALID_SEED)

    def test_hash_per_record_and_same_seed_same_files(self):
        # Chạy dòng lệnh không có --seed và gọi hàm với seed 1042 phải ra cùng ảnh.
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            subprocess.run([sys.executable, os.path.join(DATASET, "generate_valid.py"), "--n", "5", "--out", first],
                           check=True, capture_output=True)
            hashes = []
            for base in (os.path.join(first, "data", "valid_5"), _generate(second, seed=1042)):
                records = _records(base)
                self.assertEqual(len(records), 5)
                for record in records:
                    self.assertEqual(record.get("image_sha256"),
                                     _file_hash(os.path.join(base, "raw", record["file"])))
                hashes.append([record["image_sha256"] for record in records])
            self.assertEqual(hashes[0], hashes[1])

    def test_non_empty_target_is_refused_before_any_write(self):
        with tempfile.TemporaryDirectory() as out:
            base = os.path.join(out, "data", "valid_5")
            os.makedirs(base)
            with open(os.path.join(base, "keep.txt"), "w", encoding="utf-8") as stream:
                stream.write("old")
            with self.assertRaises(FileExistsError):
                _generate(out)
            self.assertEqual(os.listdir(base), ["keep.txt"])

    def test_empty_target_is_accepted(self):
        with tempfile.TemporaryDirectory() as out:
            os.makedirs(os.path.join(out, "data", "valid_5"))
            self.assertEqual(len(_records(_generate(out))), 5)


class TestChaincodeBuildContext(unittest.TestCase):
    def setUp(self):
        path = os.path.join(CHAINCODE, ".dockerignore")
        self.assertTrue(os.path.isfile(path), "chaincode .dockerignore is missing")
        with open(path, encoding="utf-8") as stream:
            self.patterns = [line.strip() for line in stream if line.strip() and not line.startswith("#")]

    def test_secrets_archives_and_git_are_excluded(self):
        self.assertEqual([p for p in SECRETS if not _excluded(p, self.patterns)], [])
        self.assertEqual([p for p in self.patterns if p.startswith("!")], [])

    def test_vendor_folder_is_excluded(self):
        # Thư mục vendor còn lại sẽ mất gói `msp` vì mẫu **/msp, làm build lỗi: loại cả thư mục.
        self.assertTrue(_excluded("vendor/modules.txt", self.patterns))

    def test_build_files_are_kept(self):
        needed = [os.path.relpath(p, CHAINCODE).replace(os.sep, "/")
                  for p in glob.glob(os.path.join(CHAINCODE, "**", "*.go"), recursive=True)]
        needed = [p for p in needed if not p.startswith("vendor/")]
        needed += ["go.mod", "go.sum"]
        self.assertTrue(any(p.startswith("merkle/") for p in needed))
        self.assertEqual([p for p in needed if _excluded(p, self.patterns)], [])


if __name__ == "__main__":
    unittest.main()
