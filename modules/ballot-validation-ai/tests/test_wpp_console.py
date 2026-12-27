"""WP-P, W-3: điểm vào in được tiếng Việt khi stdout/stderr mặc định là cp1252 (Windows chuyển hướng output)."""
import os
import subprocess
import sys
import unittest

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET = os.path.join(os.path.dirname(os.path.dirname(MODULE)), "dataset")
# Đóng cả ba cờ trong bộ nhớ của tiến trình con trước khi chạy main.py: test này không bao giờ khởi động pipeline.
CLOSED_MAIN = """
import runpy, sys
sys.path.insert(0, "src")
from config import CFG
CFG["decision"].update(acceptance_policy_approved=False, oof_selection_authorized=False,
                       nested_oof_selection_implemented=False)
runpy.run_path("main.py", run_name="__main__")
"""


def run(*args):
    env = dict(os.environ, PYTHONUTF8="0", PYTHONIOENCODING="cp1252", PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run([sys.executable, *args], cwd=MODULE, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=300)
    return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")


# Luồng không có (pythonw, descriptor đóng) hoặc không có reconfigure (IDLE). Gán trong tiến trình con: chạy được trên Windows.
SCRIPT = """
import runpy, sys
sys.argv = [{path!r}, "--help"]
sys.path.insert(0, {folder!r})
runpy.run_path({path!r}, run_name="__main__")
"""


class TestConsoleEncoding(unittest.TestCase):
    def test_scripts_start_without_a_console_stream(self):
        scripts = {"predict.py": 0, os.path.join(DATASET, "generate_dataset.py"): 0,
                   os.path.join(DATASET, "generate_valid.py"): 0, os.path.join("src", "privacy.py"): 1, "main.py": 1}
        for script, expected in scripts.items():
            path = os.path.join(MODULE, script)
            code = CLOSED_MAIN if script == "main.py" else SCRIPT.format(path=path, folder=os.path.dirname(path))
            for stream, value in (("stdout", "None"), ("stderr", "None"), ("stdout", "io.StringIO()")):
                with self.subTest(os.path.basename(script), stream=stream, value=value):
                    got, _, err = run("-c", f"import io, sys\nsys.{stream} = {value}\n{code}")
                    self.assertEqual(got, expected, err)
                    self.assertNotIn("AttributeError", err)
                    if script == "main.py" and stream == "stdout":
                        self.assertIn("PolicyNotApprovedError", err)


    def test_help_of_the_scripts(self):
        for script, text in (("predict.py", "file ảnh hoặc thư mục"),
                             (os.path.join(DATASET, "generate_dataset.py"), "ảnh thẻ cử tri"),
                             (os.path.join(DATASET, "generate_valid.py"), "phiếu hợp lệ")):
            with self.subTest(os.path.basename(script)):
                code, out, err = run(script, "--help")
                self.assertEqual(code, 0, err)
                self.assertIn(text, out)

    def test_tools_print_vietnamese(self):
        repo = os.path.dirname(os.path.dirname(MODULE))
        code, out, err = run(os.path.join(repo, "tools", "paper", "plot_results.py"), "--help")
        self.assertEqual(code, 0, err)
        code, _, err = run(os.path.join(repo, "tools", "evidence", "run_msr.py"))
        self.assertEqual(code, 1, err)
        self.assertIn("bằng chứng", err)
        tool = os.path.join(repo, "modules", "blockchain-ledger", "tools", "reconcile_ledger.py")
        code, _, err = run(tool, __file__, "khong-ghi.json", "--max-bytes", "1")
        self.assertEqual(code, 2, err)
        self.assertIn("export lớn hơn", err)

    def test_usage_of_privacy_on_stderr(self):
        code, _, err = run(os.path.join("src", "privacy.py"))
        self.assertEqual(code, 1, err)
        self.assertIn("Cách dùng", err)

    def test_refusal_of_main(self):
        code, out, err = run("-c", CLOSED_MAIN)
        self.assertEqual(code, 1, err)
        self.assertIn("PolicyNotApprovedError: Pipeline bị khóa", err)
        self.assertNotIn("[run]", out)


if __name__ == "__main__":
    unittest.main()
