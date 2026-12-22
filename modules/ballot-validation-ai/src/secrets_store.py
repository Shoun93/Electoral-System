"""
A01 — Xử lý bí mật theo cơ chế fail-closed (PD-04 phương án (a), A-AC-01).

Quy tắc bắt buộc (PD-04(a)):
  1. Khóa mã hóa salt CHỈ được cấp qua biến môi trường `BALLOT_SALT_KEY` (khóa Fernet, base64 urlsafe).
     Thiếu hoặc sai định dạng -> DỪNG FAIL-CLOSED (`SecretKeyError`). Tuyệt đối KHÔNG tự sinh khóa
     fallback và KHÔNG ghi file `.key_PROPOSED_FALLBACK_NOT_KMS` cạnh bản mã.
  2. Mọi đường dẫn lưu bản mã salt, kho mở cam kết (opening store), hoặc dữ liệu dẫn xuất bí mật
     PHẢI nằm NGOÀI cây làm việc git (`SecretPathError`, A-AC-01).
  3. Thời hạn lưu trữ (retention) được đánh dấu `UNRESOLVED_PD32` cho đến khi có xác nhận pháp lý PD-32.
  4. Không bao giờ ghi/log khóa thô; metadata chỉ lưu `key_id` (16 ký tự đầu SHA-256 của khóa).
"""
import datetime
import hashlib
import json
import os
import secrets as _py_secrets

from cryptography.fernet import Fernet, InvalidToken

ENV_KEY_VAR = "BALLOT_SALT_KEY"
ENV_SECRETS_DIR_VAR = "BALLOT_SECRETS_DIR"
FALLBACK_KEY_SUFFIX = ".key_PROPOSED_FALLBACK_NOT_KMS"
RETENTION_STATUS_UNRESOLVED = "UNRESOLVED_PD32"
CIPHER_NAME = "fernet-aes128-cbc-hmac-sha256"


class SecretHandlingError(RuntimeError):
    """Lỗi chung của tầng quản lý bí mật A01."""


class SecretKeyError(SecretHandlingError):
    """Thiếu hoặc sai khóa BALLOT_SALT_KEY (fail-closed)."""


class SecretPathError(SecretHandlingError):
    """Đường dẫn lưu bí mật nằm trong git work tree hoặc không hợp lệ (A-AC-01)."""


def _utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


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


def _atomic_write_restricted(out_path, data_bytes):
    """Ghi tệp nguyên tử, quyền 0600 ngay khi tạo. Tệp đích đã tồn tại thì FileExistsError, không ghi đè."""
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, mode=0o700, exist_ok=True)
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
        os.link(tmp_path, out_path)     # khác os.replace: báo lỗi nếu đích đã tồn tại
    finally:
        os.unlink(tmp_path)


def encrypt_json_payload(payload_obj, out_path):
    """Mã hóa một JSON object bất kỳ bằng BALLOT_SALT_KEY và ghi nguyên tử ngoài git work tree.
    Trả về (resolved_path, key_id)."""
    resolved = assert_outside_git_worktree(out_path)
    key = require_env_key()
    raw_bytes = json.dumps(payload_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    token = Fernet(key).encrypt(raw_bytes)
    _atomic_write_restricted(resolved, token)
    return resolved, key_fingerprint(key)


def decrypt_json_payload(path):
    """Giải mã JSON object đã mã hóa bằng BALLOT_SALT_KEY (fail-closed, ngoài git work tree)."""
    resolved = assert_outside_git_worktree(path)
    key = require_env_key()
    with open(resolved, "rb") as fh:
        token = fh.read()
    try:
        plain = Fernet(key).decrypt(token)
    except InvalidToken as exc:
        raise SecretKeyError("Giải mã thất bại: sai khóa BALLOT_SALT_KEY hoặc bản mã đã bị sửa đổi.") from exc
    return json.loads(plain.decode("utf-8"))


def encrypt_salts(salts_by_pseudo_id, out_path, *, run_id=None, write_metadata=True):
    """Mã hóa map {pseudo_id: salt_hex} bằng BALLOT_SALT_KEY (fail-closed) và ghi ngoài git work tree.

    Không sinh khóa fallback; nếu viết metadata thì chỉ ghi thông tin phi bí mật (key_id, cipher,
    retention_status=UNRESOLVED_PD32) vào `<out_path>.meta.json`.
    Trả về dict metadata (truthy) với `used_env_key=True`.
    """
    if not isinstance(salts_by_pseudo_id, dict):
        raise ValueError("salts_by_pseudo_id phải là dict {pseudo_id: salt_hex}")
    # Sắp khóa theo pseudo_id ngẫu nhiên để thứ tự serialize không lộ thứ tự hàng gốc (A02).
    ordered_salts = {str(k): str(v) for k, v in sorted(salts_by_pseudo_id.items())}
    resolved, kid = encrypt_json_payload(ordered_salts, out_path)
    meta = {
        "schema_version": "A01-v1",
        "used_env_key": True,
        "key_source": f"env:{ENV_KEY_VAR}",
        "key_id": kid,
        "cipher": CIPHER_NAME,
        "run_id": run_id,
        "entry_count": len(ordered_salts),
        "created_utc": _utc_now(),
        "retention_status": RETENTION_STATUS_UNRESOLVED,
    }
    if write_metadata:
        meta_path = resolved + ".meta.json"
        _atomic_write_restricted(meta_path, json.dumps(meta, indent=1, sort_keys=True).encode("utf-8"))
    return meta


def decrypt_salts(path):
    """Giải mã lại map {pseudo_id: salt_hex} bằng BALLOT_SALT_KEY (fail-closed)."""
    data = decrypt_json_payload(path)
    if not isinstance(data, dict):
        raise SecretHandlingError("Định dạng bản mã salt không hợp lệ.")
    return data


def detect_legacy_fallback_keys(directory):
    """Quét thư mục tìm các tệp khóa fallback cũ (*.key_PROPOSED_FALLBACK_NOT_KMS) để xử lý thu hồi."""
    found = []
    for root, _, filenames in os.walk(directory):
        for fn in filenames:
            if fn.endswith(FALLBACK_KEY_SUFFIX):
                found.append(os.path.join(root, fn))
    return sorted(found)
