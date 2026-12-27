"""
A01 — Xử lý bí mật theo cơ chế fail-closed (PD-04 phương án (a), A-AC-01).

Quy tắc bắt buộc (PD-04(a)):
  1. Khóa mã hóa salt CHỈ được cấp qua biến môi trường `BALLOT_SALT_KEY` (khóa Fernet, base64 urlsafe).
     Thiếu hoặc sai định dạng -> DỪNG FAIL-CLOSED (`SecretKeyError`). Tuyệt đối KHÔNG tự sinh khóa
     fallback và KHÔNG ghi file `.key_PROPOSED_FALLBACK_NOT_KMS` cạnh bản mã.
  2. Mọi đường dẫn lưu bản mã salt, kho mở cam kết (opening store), hoặc dữ liệu dẫn xuất bí mật
     PHẢI nằm NGOÀI cây làm việc git (`SecretPathError`, A-AC-01).
  3. Thời hạn lưu trữ (retention) chưa được quy định (PD-32): opening_store.erase() từ chối khi thiếu thời hạn.
  4. Không bao giờ ghi/log khóa thô; bản ghi khóa chỉ lưu `kek_id` (16 ký tự đầu SHA-256 của khóa).
Kho mở cam kết dùng các hàm này nằm ở opening_store.py.
"""
import contextlib
import hashlib
import os
import secrets as _py_secrets
import time

from cryptography.fernet import Fernet

ENV_KEY_VAR = "BALLOT_SALT_KEY"
ENV_SECRETS_DIR_VAR = "BALLOT_SECRETS_DIR"
_REPLACE_RETRY_DELAYS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.3)    # giây, tổng khoảng 1 giây


class SecretHandlingError(RuntimeError):
    """Lỗi chung của tầng quản lý bí mật A01."""


class SecretKeyError(SecretHandlingError):
    """Thiếu hoặc sai khóa BALLOT_SALT_KEY (fail-closed)."""


class SecretPathError(SecretHandlingError):
    """Đường dẫn lưu bí mật nằm trong git work tree hoặc không hợp lệ (A-AC-01)."""


def _is_inside_git_worktree(path):
    """Trả về True nếu `path` (sau khi giải symlink) nằm bên trong bất kỳ git work tree nào."""
    real = os.path.realpath(os.path.abspath(path))
    cur = real if os.path.isdir(real) else os.path.dirname(real)
    while True:
        git_marker = os.path.join(cur, ".git")
        if os.path.exists(git_marker):
            return True
        parent = os.path.dirname(cur)
        if parent == cur:
            return False
        cur = parent


def assert_outside_git_worktree(path):
    """Từ chối (fail-closed) mọi đường dẫn bí mật nằm bên trong git work tree (A-AC-01)."""
    if not isinstance(path, (str, os.PathLike)) or not str(path).strip():
        raise SecretPathError("Đường dẫn lưu bí mật không được rỗng.")
    resolved = os.path.realpath(os.path.abspath(os.fspath(path)))
    if _is_inside_git_worktree(resolved):
        raise SecretPathError(
            f"Từ chối ghi/đọc bí mật bên trong git work tree (A-AC-01 / PD-04): {resolved}"
        )
    return resolved


def resolve_secrets_dir(secrets_dir=None):
    """Xác định thư mục lưu bí mật ngoài git work tree (từ tham số hoặc BALLOT_SECRETS_DIR).
    Fail-closed nếu không cấu hình hoặc nằm trong git work tree."""
    raw = secrets_dir if secrets_dir is not None else os.environ.get(ENV_SECRETS_DIR_VAR)
    if not raw or not str(raw).strip():
        raise SecretPathError(
            f"Chưa cấu hình thư mục bí mật ngoài repo ({ENV_SECRETS_DIR_VAR}) — A01 fail-closed."
        )
    return ensure_private_dir(assert_outside_git_worktree(raw))


def ensure_private_dir(path):
    """Tạo thư mục 0700. Thư mục có sẵn mà nhóm/người khác truy cập được thì từ chối, không tự đổi quyền."""
    os.makedirs(path, mode=0o700, exist_ok=True)
    if os.name == "posix" and os.stat(path).st_mode & 0o077:
        raise SecretPathError(f"Thư mục {path} cho phép người dùng khác truy cập: cần quyền 0700.")
    return path


def require_env_key():
    """Đọc và xác thực khóa Fernet từ BALLOT_SALT_KEY. Fail-closed nếu thiếu hoặc không hợp lệ."""
    raw = os.environ.get(ENV_KEY_VAR)
    if raw is None or not raw.strip():
        raise SecretKeyError(
            f"Biến môi trường {ENV_KEY_VAR} chưa được đặt — A01 fail-closed (không dùng khóa fallback)."
        )
    try:
        key_bytes = raw.strip().encode("ascii")
        Fernet(key_bytes)
    except ValueError:
        key_bytes = None    # raise ngoài khối except: lỗi gốc chứa khóa, không được nối vào chuỗi lỗi
    if key_bytes is None:
        raise SecretKeyError(f"{ENV_KEY_VAR} không phải khóa Fernet hợp lệ (base64 urlsafe 32 byte).")
    return key_bytes


def key_fingerprint(key_bytes):
    """Trả về dấu vân tay không bí mật (16 hex đầu SHA-256) dùng cho metadata/kiểm toán."""
    return hashlib.sha256(key_bytes).hexdigest()[:16]


def _stamp(path):
    """Dấu nhận biết file đích: None nếu chưa có; không đọc được thì một giá trị không bằng bất cứ gì."""
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return None
    except OSError:
        return object()
    return st.st_mtime_ns, st.st_size, st.st_ino


def _replace(src, dst):
    """os.replace, thử lại khi Windows từ chối tạm thời; hết lượt hoặc thấy đích đã đổi thì ném nguyên lỗi đó."""
    before = _stamp(dst)
    for delay in _REPLACE_RETRY_DELAYS:
        try:
            return os.replace(src, dst)
        except PermissionError as error:
            if getattr(error, "winerror", None) not in (5, 32):     # POSIX không có winerror: không thử lại
                raise
            time.sleep(delay)
            if _stamp(dst) != before:
                raise
    os.replace(src, dst)


def _atomic_write_restricted(out_path, data_bytes, overwrite=False):
    """Hàm ghi nguyên tử duy nhất: file tạm 0600 tên ngẫu nhiên, fsync, đặt vào đích, fsync thư mục (POSIX).

    overwrite=False: đích đã tồn tại thì FileExistsError, không ghi đè. Thư mục cha phải riêng tư (0700).
    Lỗi trước khi đặt vào đích thì file cũ còn nguyên; fsync thư mục lỗi thì file mới vẫn nằm ở đích.
    Windows: os.link cần hệ file có hard link (NTFS), và không fsync thư mục.
    Riêng khi overwrite=True, os.replace bị Windows từ chối (WinError 5 hoặc 32) được thử lại trong khoảng 1 giây,
    và thôi thử khi thấy đích đã đổi; phép kiểm này chỉ thu hẹp, không đóng khe hở giữa hai người ghi (không thay khóa)."""
    parent = os.path.dirname(os.path.abspath(out_path))
    ensure_private_dir(parent)
    tmp_path = f"{out_path}.tmp.{_py_secrets.token_hex(6)}"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    fd = os.open(tmp_path, flags, 0o600)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data_bytes)
            fh.flush()
            os.fsync(fh.fileno())
        if overwrite:
            _replace(tmp_path, out_path)
        else:
            os.link(tmp_path, out_path)     # khác os.replace: báo lỗi nếu đích đã tồn tại
    finally:
        with contextlib.suppress(FileNotFoundError):    # os.replace đã mang file tạm đi
            os.unlink(tmp_path)
    if os.name == "posix":
        fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
