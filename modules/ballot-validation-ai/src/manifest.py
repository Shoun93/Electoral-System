"""
MANIFEST VÀ ARTIFACT THEO RUN.
  results/runs/<run_id>/{manifest.json, metrics.json, predictions.csv, oof_predictions.csv, log.txt, ...}
  - run_id duy nhất; thư mục tạo bằng exist_ok=False (trùng → lỗi, không ghi đè).
  - Mọi file ghi bằng mode "x" (exclusive).
  - Run có Test: đăng ký vào results/TEST_OBSERVED.json (chỉ thêm, không sửa). Observed Test không bao giờ
    được coi là đánh giá độc lập.
  - Sau khi ghi artifact Test: bỏ quyền ghi (0600 → 0400) và locked = True.
  - results/latest_run.txt trỏ tới run hoàn tất gần nhất; predict.py nạp mô hình và ngưỡng từ đó.
"""
import contextlib
import datetime
import hashlib
import importlib.metadata
import json
import os
import secrets
import subprocess
import sys

import secrets_store as sec
from config import CFG, MODULE_DIR


def new_run_id():
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{ts}-{secrets.token_hex(4)}"


def create_run_dir(results_dir, run_id):
    path = os.path.join(results_dir, "runs", run_id)
    os.makedirs(path, exist_ok=False)          # FileExistsError nếu trùng run_id
    return path


def write_exclusive(path, text):
    with open(path, "x", encoding="utf-8") as f:
        f.write(text)


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def config_sha256():
    return hashlib.sha256(json.dumps(CFG, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def lib_versions(names):
    out = {}
    for name in names:
        try:
            out[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            out[name] = None
    return out


def git_info():
    def run(args):
        return subprocess.run(["git", *args], cwd=MODULE_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=30)
    try:
        commit = run(["rev-parse", "HEAD"]).stdout.strip() or None
        dirty = bool(run(["status", "--porcelain"]).stdout.strip()) if commit else None
    except (OSError, subprocess.SubprocessError):
        return {"git_commit": None, "git_dirty": None}
    return {"git_commit": commit, "git_dirty": dirty}


class RegistryIntegrityError(RuntimeError):
    """Sổ (TEST_OBSERVED.json, metrics_log.json) sai định dạng hoặc đứt chuỗi prev_sha256."""


def _entries_sha256(entries):
    text = json.dumps(entries, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_registry(path):
    """Đọc và kiểm chuỗi: prev_sha256 của một mục là SHA-256 của mọi mục đứng trước nó.
    Mục không có trường này (file cũ) chỉ được nằm ở đầu.

    Giới hạn: không có mốc neo ngoài file thì KHÔNG phát hiện được việc xóa các mục mới nhất, sửa mục
    cuối cùng (chưa mục nào băm nó), hay viết lại toàn bộ với mã băm mới."""
    name = os.path.basename(path)
    try:
        with open(path, encoding="utf-8") as f:
            entries = json.load(f)
        if not isinstance(entries, list):
            raise RegistryIntegrityError(f"{name}: không phải danh sách JSON")
        chained = False
        # ponytail: băm lại toàn bộ phần đầu cho mỗi mục, O(n²); đổi cách băm khi sổ lên tới hàng nghìn mục.
        for i, entry in enumerate(entries):
            if not isinstance(entry, dict):
                raise RegistryIntegrityError(f"{name}: mục {i} không phải đối tượng JSON")
            if "prev_sha256" in entry:
                if entry["prev_sha256"] != _entries_sha256(entries[:i]):
                    raise RegistryIntegrityError(f"{name}: mục {i} không khớp các mục đứng trước")
                chained = True
            elif chained:
                raise RegistryIntegrityError(f"{name}: mục {i} thiếu prev_sha256")
    except ValueError:      # JSON hoặc UTF-8 hỏng; "from None" để lỗi không mang theo nội dung file
        raise RegistryIntegrityError(f"{name}: không đọc được JSON UTF-8") from None
    return entries


@contextlib.contextmanager
def _folder_lock(folder):
    """Khóa tư vấn flock trên chính thư mục (không tạo file mới). Ngoài POSIX thì không khóa."""
    if os.name != "posix":
        yield
        return
    import fcntl
    fd = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def append_registry(path, entries, entry):
    """Ghi nguyên tử entries (kết quả của read_registry) cùng một mục mới, và trả về danh sách mới.
    entries của người gọi không bị sửa.

    Dưới khóa thư mục, sổ được đọc lại: nếu không còn bằng entries thì RegistryIntegrityError, nên hai người ghi
    không làm mất mục của nhau mà không báo lỗi. Windows không có khóa: ở đó mỗi lúc chỉ được một run."""
    new = [*entries, dict(entry, prev_sha256=_entries_sha256(entries))]
    data = json.dumps(new, ensure_ascii=False, indent=1).encode("utf-8")
    folder = sec.ensure_private_dir(os.path.dirname(os.path.abspath(path)))
    with _folder_lock(folder):
        current = read_registry(path) if os.path.exists(path) else []
        if _entries_sha256(current) != _entries_sha256(entries):       # so băm: NaN != NaN
            raise RegistryIntegrityError(f"{os.path.basename(path)}: đã thay đổi kể từ lần đọc")
        sec._atomic_write_restricted(path, data, overwrite=True)
    return new


METRICS_LOG = "metrics_log.json"
ANCHORED = ("TEST_OBSERVED.json", METRICS_LOG)


def _anchored_entries(results_dir, name):
    path = os.path.join(results_dir, name)
    return read_registry(path) if os.path.exists(path) else []


def registry_anchor(results_dir):
    """Mốc neo ghi vào manifest: số mục và mã băm của từng sổ tại thời điểm run hoàn tất."""
    anchor = {}
    for name in ANCHORED:
        entries = _anchored_entries(results_dir, name)
        anchor[name] = {"count": len(entries), "sha256": _entries_sha256(entries)}
    return anchor


def check_registry_anchor(results_dir):
    """So hai sổ với mốc neo của mọi run có manifest, không phụ thuộc latest_run.txt. Manifest cũ không có
    mốc thì bỏ qua; manifest không đọc được thì từ chối. Hai sổ luôn được đọc, nên sổ hỏng bị từ chối cả khi
    chưa có mốc nào, tức là trước khi huấn luyện.

    Vẫn không phát hiện được: xóa thư mục run hoặc manifest của nó; người sửa cả manifest lẫn sổ; các mục
    thêm sau run hoàn tất gần nhất."""
    runs = os.path.join(results_dir, "runs")
    marks = []
    for run_id in sorted(os.listdir(runs)) if os.path.isdir(runs) else []:
        path = os.path.join(runs, run_id, "manifest.json")
        if not os.path.lexists(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                manifest = json.load(f)
            if not isinstance(manifest, dict):
                raise ValueError
            if "registry_anchor" in manifest:
                marks += [(n, manifest["registry_anchor"][n]["count"], manifest["registry_anchor"][n]["sha256"])
                          for n in ANCHORED]
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            raise RegistryIntegrityError(f"runs/{run_id}/manifest.json: mốc neo của sổ không đọc được") from None
    registries = {name: _anchored_entries(results_dir, name) for name in ANCHORED}
    for name, count, digest in marks:
        entries = registries[name]
        if type(count) is not int or not 0 <= count <= len(entries) or _entries_sha256(entries[:count]) != digest:
            raise RegistryIntegrityError(f"{name}: không khớp mốc neo của một run đã hoàn tất")


def check_registries_before_anchor(results_dir, registered):
    """Ngay trước khi neo: sổ Test vẫn bắt đầu bằng đúng các mục run này đã đọc và mục của chính nó
    (registered), và hai sổ vẫn khớp mọi mốc cũ."""
    if read_test_registry(results_dir)[:len(registered)] != registered:
        raise RegistryIntegrityError("TEST_OBSERVED.json: bị thay đổi trong lúc chạy")
    check_registry_anchor(results_dir)


def _registry_path(results_dir):
    return os.path.join(results_dir, "TEST_OBSERVED.json")


def read_test_registry(results_dir):
    p = _registry_path(results_dir)
    return read_registry(p) if os.path.exists(p) else []


def register_test_read(results_dir, run_id, commit):
    """Chỉ THÊM mục mới. Không sửa mục cũ. Trả về sổ sau khi thêm."""
    return append_registry(_registry_path(results_dir), read_test_registry(results_dir),
                    {"run_id": run_id, "commit": commit,
                     "utc": datetime.datetime.now(datetime.timezone.utc).isoformat()})


@contextlib.contextmanager
def tee_log(path):
    """Ghi stdout ra cả màn hình lẫn log.txt (mode exclusive)."""
    f = open(path, "x", encoding="utf-8")
    real = sys.stdout

    class _Tee:
        def write(self, s):
            real.write(s)
            f.write(s)

        def flush(self):
            real.flush()
            f.flush()

    sys.stdout = _Tee()
    try:
        yield
    finally:
        sys.stdout = real
        f.close()


def lock_artifacts(paths):
    for p in paths:
        os.chmod(p, os.stat(p).st_mode & 0o444)     # chỉ bỏ quyền, không mở thêm cho ai


def write_manifest(run_dir, manifest):
    """Ghi nguyên tử: run bị giết giữa chừng không để lại manifest.json dở. Không ghi đè file đã có."""
    sec._atomic_write_restricted(os.path.join(run_dir, "manifest.json"),
                                 json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8"))


def write_latest(results_dir, run_id):
    sec._atomic_write_restricted(os.path.join(results_dir, "latest_run.txt"), run_id.encode("utf-8"), overwrite=True)


def latest_run_dir(results_dir):
    """FileNotFoundError nếu chưa có run nào hoàn tất hoặc latest_run.txt không chỉ tới một thư mục run."""
    try:
        with open(os.path.join(results_dir, "latest_run.txt"), encoding="utf-8") as f:
            run_id = f.read().strip()
    except UnicodeDecodeError:
        raise FileNotFoundError("latest_run.txt không phải UTF-8") from None
    if run_id in ("", ".", "..") or os.path.basename(run_id) != run_id:
        raise FileNotFoundError("latest_run.txt không chứa tên một thư mục run")
    path = os.path.join(results_dir, "runs", run_id)
    if not os.path.isfile(os.path.join(path, "manifest.json")):
        raise FileNotFoundError(f"Run '{run_id}' không có manifest.json")
    return path
