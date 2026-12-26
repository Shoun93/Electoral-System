"""I02: bộ chạy bằng chứng tools/evidence/run_msr.py (thư mục kết quả, mã hóa, tên file bí mật)."""
import ast
import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest
import uuid
from unittest import mock
from platform_support import SYMLINKS

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
RUNNER = os.path.join(REPO, "tools", "evidence", "run_msr.py")
_spec = importlib.util.spec_from_file_location("run_msr", RUNNER)
msr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(msr)


class TestOutputFolder(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = temp.name

    def _main(self, out):
        # Coi như kho sạch; nếu không bị từ chối thì dừng ngay, không chạy cả bộ test.
        with mock.patch.object(msr, "git", return_value=""), \
                mock.patch.object(msr.csv, "DictReader", side_effect=AssertionError("output folder accepted")):
            msr.main(out)

    def test_git_work_tree_is_refused_before_anything_is_created(self):
        other = os.path.join(self.temp, "other")
        subprocess.run(["git", "init", "-q", other], check=True, capture_output=True)
        link = os.path.join(self.temp, "link")
        os.mkdir(os.path.join(other, "sub"))
        refused = [os.path.join(other, "new")]
        if SYMLINKS:
            os.symlink(os.path.join(other, "sub"), link)    # trỏ vào giữa kho: chỉ thấy .git sau khi giải liên kết
            refused.append(os.path.join(link, "via_link"))
        in_repo = os.path.join(REPO, "msr_out_" + uuid.uuid4().hex)
        self.addCleanup(shutil.rmtree, in_repo, True)
        for new in (in_repo, *refused):
            with self.subTest(new), self.assertRaises(SystemExit):
                self._main(os.path.join(new, "out"))
            self.assertFalse(os.path.lexists(new), "created before the refusal")

    def test_bare_repository_and_linked_work_tree_are_refused(self):
        bare, tree = os.path.join(self.temp, "bare"), os.path.join(self.temp, "tree")
        subprocess.run(["git", "init", "-q", "--bare", bare], check=True, capture_output=True)
        os.mkdir(tree)
        with open(os.path.join(tree, ".git"), "w", encoding="utf-8") as stream:     # .git là file, như worktree phụ
            stream.write(f"gitdir: {self.temp}/da_xoa\n")    # trỏ hỏng: git không nhận, dấu .git vẫn tính
        for parent in (bare, tree):
            new = os.path.join(parent, "new")
            with self.subTest(parent), self.assertRaises(SystemExit):
                self._main(os.path.join(new, "out"))
            self.assertFalse(os.path.lexists(new), "created before the refusal")

    def test_existing_folder_is_refused(self):
        with self.assertRaises(FileExistsError):
            self._main(self.temp)


class TestRunnerDetails(unittest.TestCase):
    def test_every_text_subprocess_decodes_utf8_with_replacement(self):
        with open(RUNNER, encoding="utf-8") as stream:
            tree = ast.parse(stream.read())
        calls = [{k.arg: getattr(k.value, "value", None) for k in node.keywords} for node in ast.walk(tree)
                 if isinstance(node, ast.Call) and ast.unparse(node.func) == "subprocess.run"]
        text = [c for c in calls if {"text", "encoding", "universal_newlines", "errors"} & set(c)]
        self.assertEqual(len(text), 3)
        for call in text:
            self.assertEqual((call.get("encoding"), call.get("errors")), ("utf-8", "replace"))

    def test_empty_names_are_dropped(self):
        self.assertEqual(msr.tracked_names("a\0b c\0"), ["a", "b c"])

    def test_secret_names(self):
        secret = ["server.key", "a/x.key_PROPOSED_FALLBACK_NOT_KMS", "my_Key.txt", "keys/a.txt", "apikey.txt",
                  "serverKey.pem", "monkey_key.txt", "home/id_rsa", "id_ed25519.bak", "msp/priv_sk", "gpg/sec.keyring",
                  "home/id_dsa", "home/id_ecdsa", "keyring.gpg", "etc/ceph/keyring", "keyboard.pem", "monkeys.p12",
                  "keystore.txt", "keywords.pem"]
        other = ["keyboard.md", "a/monkey.py", "test_keyring_docs.md", "keyword_list.txt", "turkey.csv", "donkey.md"]
        self.assertEqual(msr.tracked_secrets(secret + other, lambda f: []), secret)


if __name__ == "__main__":
    unittest.main()
