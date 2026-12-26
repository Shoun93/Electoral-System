"""I02: chạy các lệnh kiểm thử có sẵn và ghi kết quả của từng test trong phạm vi phát hành (MSR).

    python tools/evidence/run_msr.py THU_MUC_KET_QUA

Thư mục kết quả phải là thư mục mới, nằm ngoài kho Git. Trong đó có index.md và log gốc; không commit log gốc.
Chỉ dùng dữ liệu giả lập và mô hình giả. Mã thoát khác 0 nếu có test không đạt hoặc thiếu bằng chứng.
NOT RUN không làm hỏng mã thoát, nhưng luôn được liệt kê kèm lý do.
"""
import csv
import fnmatch
import hashlib
import os
import platform
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PYTHON_DIR = "modules/ballot-validation-ai"
GO_DIR = "modules/blockchain-ledger/chaincode/ballot"
# SHA-256 của 130 mã test đã sắp xếp: 122 trong danh mục v2.3.2 + 8 trong phụ lục PM duyệt 2026-12-22
MSR_IDS = "59b72a6fe6d31e717058f0938ef08f214adf9b6bc4c6ef6fade173dba71cef6b"
NOT_RUN = {"T-ACF-07", "T-ACF-10", "T-ACF-11", "T-CI-01", "T-DCF-09", "T-DOC-01", "T-DOC-02", "T-XA-04", "T-XA-12"}
LABEL = "đánh giá kỹ thuật trên dữ liệu giả lập"
SECRET_PATTERNS = ("*.pt", "*.joblib", "*hybrid_c45.json", "*c45_model.json", "*.enc", "results/*", "*/results/*",     # T-SEC-08
                   "*id_rsa*", "*id_dsa*", "*id_ecdsa*", "*id_ed25519*", "*_sk", "*.keyring")
# Từ thường có chứa "key" nhưng không phải khóa. Chỉ bỏ qua trong file văn bản và mã: keyring, keyboard.pem vẫn bị
# báo. Từ lạ cũng bị báo: thà báo nhầm còn hơn để lọt.
TEXT_SUFFIXES = (".md", ".py", ".txt", ".csv")
NOT_KEY = re.compile(r"keyboard|keyring|keyword|monkey|turkey|donkey")


def python_results(text, exit_code):
    """{module.Lớp.test: kết quả}. Rỗng nếu lượt chạy không trọn vẹn: khi đó mọi test đều thiếu bằng chứng."""
    end = re.findall(r"^(?:OK|FAILED)\b.*$", text, re.M)
    if not end or "skipped" in end[-1] or "expected" in end[-1] or (exit_code == 0) != (end[-1] == "OK"):
        return {}
    results = dict.fromkeys(re.findall(r"^test_\w+ \(([\w.]+)\)", text, re.M), "PASS")
    results.update(dict.fromkeys(re.findall(r"^(?:FAIL|ERROR): test_\w+ \(([\w.]+)\)", text, re.M), "FAIL"))
    return results


def go_results(text):
    results = {"go:" + name: result for result, name in re.findall(r"^--- (PASS|FAIL|SKIP): (\w+)", text, re.M)}
    skipped = {"go:" + name for name in re.findall(r"^ +--- SKIP: (\w+)", text, re.M)}      # test con bị bỏ qua, test cha vẫn PASS
    return {k: "SKIP" if k in skipped and r == "PASS" else r for k, r in results.items()}


def tracked_secrets(files, header):
    """Các file đang được Git theo dõi mà T-SEC-08 cấm."""
    return [f for f in files if any(fnmatch.fnmatchcase(f.lower(), p) for p in SECRET_PATTERNS)
            or "key" in (NOT_KEY.sub("_", f.lower()) if f.lower().endswith(TEXT_SUFFIXES) else f.lower())
            or f.startswith("docs/") and f.lower().endswith(".csv") and "file" in [h.strip().lower() for h in header(f)]]


def tracked_names(listing):
    """Tên file trong kết quả `git ls-files -z`."""
    return [name for name in listing.split("\0") if name]


def inside_git_tree(path):
    """`path` (có thể chưa tồn tại), sau khi giải liên kết, nằm trong git work tree hoặc kho Git bare."""
    path = os.path.realpath(path)
    while not os.path.isdir(path):
        path = os.path.dirname(path)
    if subprocess.run(["git", "-C", path, "rev-parse"], capture_output=True).returncode == 0:     # cả kho bare
        return True
    while not os.path.exists(os.path.join(path, ".git")):
        if path == os.path.dirname(path):
            return False
        path = os.path.dirname(path)
    return True


def outcome(tests, results):
    found = [results.get(t, "MISSING") for t in tests]
    return next((r for r in ("FAIL", "SKIP", "MISSING") if r in found), "PASS")


def extra_summary(results, mapped):
    """Nhóm các test đã chạy ngoài danh mục 130 mã MSR theo module để ghi nhận đầy đủ mà không phá MSR_IDS."""
    groups = {}
    for name, status in sorted(results.items()):
        if name in mapped or name in ("temp-files", "tracked-files"):
            continue
        group = "go" if name.startswith("go:") else name.split(".", 1)[0]
        counts = groups.setdefault(group, {"PASS": 0, "FAIL": 0, "SKIP": 0})
        if status in counts:
            counts[status] += 1
    return groups


def self_check():
    log = "test_a (test_x.T.test_a) ... ok\ntest_b (test_x.T.test_b)\nMô tả ... ok\n\nRan 2 tests in 1s\n\n"
    assert python_results(log + "OK\n", 0) == {"test_x.T.test_a": "PASS", "test_x.T.test_b": "PASS"}
    assert python_results(log + "FAIL: test_b (test_x.T.test_b) (k=1)\nFAILED (failures=1)\n", 1)["test_x.T.test_b"] == "FAIL"
    assert python_results(log + "OK (skipped=1)\n", 0) == python_results(log, 0) == python_results(log + "OK\n", 1) == {}
    assert go_results("--- PASS: TestA (0.00s)\n    --- FAIL: TestA/x\n--- SKIP: TestB\n") == {"go:TestA": "PASS", "go:TestB": "SKIP"}
    assert go_results("--- PASS: TestA (0.00s)\n    --- SKIP: TestA/x (0.00s)\n") == {"go:TestA": "SKIP"}
    files = ["a/main.py", "a/mô_hình.PT", "my_Key.txt", "a/results/x.txt", "docs/a.csv", "docs/b.csv"]
    assert tracked_secrets(files, lambda f: ["File"] if "a.csv" in f else ["id"]) == files[1:5]
    found = ["a.key", "x.key_PROPOSED_FALLBACK_NOT_KMS", "my_Key.txt", "apikey.txt", "h/id_rsa", "msp/priv_sk",
             "keyring.gpg", "etc/ceph/keyring", "keyboard.pem"]
    assert tracked_secrets(found + ["keyboard.md", "monkey.py", "test_keyring_docs.md"], lambda f: []) == found
    assert tracked_names("a\0b c\0") == ["a", "b c"]
    assert inside_git_tree(os.path.join(ROOT, "chưa", "có")) == os.path.exists(os.path.join(ROOT, ".git"))
    assert outcome(["a", "b"], {"a": "PASS"}) == "MISSING" and outcome(["a"], {"a": "PASS"}) == "PASS"
    assert extra_summary({"m1.C.test_a": "PASS", "m2.C.test_b": "PASS", "go:TestX": "PASS", "temp-files": "PASS"},
                         {"m1.C.test_a"}) == {"go": {"PASS": 1, "FAIL": 0, "SKIP": 0}, "m2": {"PASS": 1, "FAIL": 0, "SKIP": 0}}


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], check=True, capture_output=True,
                          encoding="utf-8", errors="replace").stdout


def main(out):
    self_check()
    out = os.path.abspath(out)
    if git("status", "--porcelain"):
        sys.exit("Kho Git có thay đổi chưa commit: kết quả sẽ không gắn được với một commit.")
    if inside_git_tree(out):        # trước khi tạo bất cứ thứ gì
        sys.exit("Thư mục kết quả nằm trong kho Git.")
    os.makedirs(out)
    with open(os.path.join(ROOT, "tools", "evidence", "msr_tests.csv"), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if hashlib.sha256("\n".join(sorted(r["test_id"] for r in rows)).encode()).hexdigest() != MSR_IDS \
            or {r["test_id"] for r in rows if r["not_run_reason"]} != NOT_RUN:
        sys.exit("msr_tests.csv thiếu, thừa hoặc trùng test, hoặc có NOT RUN ngoài danh sách đã chấp nhận.")
    commit, temp = git("rev-parse", "HEAD").strip(), os.path.join(out, "tmp")
    os.mkdir(temp)
    commands, logs = [], {}

    def run(name, folder, *command, **env):
        done = subprocess.run(command, cwd=os.path.join(ROOT, folder), env={**os.environ, **env},
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace")
        logs[name] = (f"$ cd {folder} && {' '.join(command)}\n# commit {commit}\n# exit code {done.returncode}\n"
                      f"# --- stdout\n{done.stdout}\n# --- stderr\n{done.stderr}")
        commands.append([name, folder, " ".join(["python", *command[1:]] if command[0] == sys.executable else command),
                         done.returncode])
        return done

    python = run("python.log", PYTHON_DIR, sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v",
                 TMPDIR=temp, TEMP=temp, TMP=temp)
    gofmt = run("gofmt.log", GO_DIR, "gofmt", "-l", ".")
    vet = run("govet.log", GO_DIR, "go", "vet", "./...")
    go = run("go.log", GO_DIR, "go", "test", "-count=1", "-v", "./...")
    tracked = run("tracked-files.log", ".", "git", "ls-files", "-z")

    def header(path):
        with open(os.path.join(ROOT, path), encoding="utf-8-sig", newline="") as f:
            return next(csv.reader(f), [])

    left = [n for _, _, names in os.walk(temp) for n in names if n.endswith(".enc") or ".key" in n]      # T-FC-11
    forbidden = tracked_secrets(tracked_names(tracked.stdout), header)
    results = {**python_results(python.stderr, python.returncode), **go_results(go.stdout),
               "temp-files": "FAIL" if left else "PASS", "tracked-files": "FAIL" if forbidden else "PASS"}
    logs["tracked-files.log"] += f"\n# T-SEC-08, forbidden: {forbidden}\n# T-FC-11, left in the temporary folder: {left}\n"

    for row in rows:
        row["result"] = "NOT RUN" if row["not_run_reason"] else outcome(row["tests"].split() or [""], results)
    mapped = {t for row in rows for t in row["tests"].split()}
    extras = extra_summary(results, mapped)
    count = {r: sum(row["result"] == r for row in rows) for r in ("PASS", "FAIL", "SKIP", "MISSING", "NOT RUN")}
    checks_ok = not any(c[-1] for c in commands) and not gofmt.stdout and vet.returncode == 0

    lines = ["# I02: evidence index of the release-scope tests", "", f"**{LABEL}**", "",
             f"- Commit: `{commit}`",
             f"- Environment: {platform.system()} {platform.machine()}, Python {platform.python_version()}, "
             + subprocess.run(["go", "version"], capture_output=True, encoding="utf-8", errors="replace").stdout.strip()
             + (f", `GOFLAGS={os.environ['GOFLAGS']}`" if os.environ.get("GOFLAGS") else ""),
             *(["- Limit: `GOFLAGS` replaces the committed `go.mod` for the Go commands. Compare with the CI run of the same commit."]
               if "-modfile" in os.environ.get("GOFLAGS", "") else []),
             "- Data: synthetic data and fake models only. No training, no OOF, no real Fabric network.",
             f"- Result: {len(rows)} tests: " + ", ".join(f"{n} {r}" for r, n in count.items()) + ".",
             f"- Commands and formatting: {'OK' if checks_ok else '**FAILED**: this run is not evidence'}.",
             "", "## Commands", "", "| Log | Folder | Command | Exit code | SHA-256 of the log |", "|---|---|---|---|---|"]
    for name, folder, command, code in commands:
        data = logs[name].encode("utf-8")
        with open(os.path.join(out, name), "wb") as f:
            f.write(data)
        lines.append(f"| `{name}` | `{folder}` | `{command}` | {code} | `{hashlib.sha256(data).hexdigest()}` |")
    lines += ["", "## Not run", "", "| Test | WP | Reason |", "|---|---|---|"]
    lines += [f"| {r['test_id']} | {r['wp']} | {r['not_run_reason']} |" for r in rows if r["result"] == "NOT RUN"]
    lines += ["", "## Executed", "", "Tests with the prefix `go:` are in `go.log`. `tracked-files` and `temp-files` are checks of the "
              "runner (`tracked-files.log`). All others are in `python.log`.", "",
              "| Test | WP | Level | Result | Executed as | Limit |", "|---|---|---|---|---|---|"]
    lines += [f"| {r['test_id']} | {r['wp']} | {r['level']} | {r['result']} | {'<br>'.join(f'`{t}`' for t in r['tests'].split())} | {r['limit']} |"
              for r in rows if r["result"] != "NOT RUN"]
    if extras:
        extra_total = sum(sum(c.values()) for c in extras.values())
        lines += ["", "## Additional executed tests (outside MSR-130)", "",
                  f"These {extra_total} tests ran in the same `python.log` / `go.log` execution outside the locked 130-test MSR table (e.g. post-MSR work packages).",
                  "", "| Module | Total | PASS | FAIL | SKIP |", "|---|---|---|---|---|"]
        lines += [f"| `{mod}` | {c['PASS'] + c['FAIL'] + c['SKIP']} | {c['PASS']} | {c['FAIL']} | {c['SKIP']} |"
                  for mod, c in sorted(extras.items())]
    with open(os.path.join(out, "index.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(count, "checks OK" if checks_ok else "checks FAILED")
    return 0 if checks_ok and not count["FAIL"] + count["SKIP"] + count["MISSING"] else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):     # Windows: output chuyển hướng không mặc định là UTF-8
        if hasattr(stream, "reconfigure"):     # None (pythonw) hoặc luồng thay thế (IDLE)
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
