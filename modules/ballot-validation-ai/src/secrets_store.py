"""
Lưu salt tại chỗ (at-rest) có mã hóa — WP-01 §4.2.

Giới hạn đã biết (PROPOSED, không phải quyết định PM): Phase 1 CHƯA có KMS/HSM thật.
Nếu biến môi trường BALLOT_SALT_KEY (khóa Fernet, base64 urlsafe) được cấp, dùng khóa đó
(đường đi cho production, khóa quản lý ngoài repo). Nếu không, tự sinh khóa và ghi khóa
RA FILE RIÊNG cạnh bản mã, đuôi rõ ràng ".key_PROPOSED_FALLBACK_NOT_KMS" — đây KHÔNG phải
giải pháp quản lý khóa production, chỉ để không lưu salt ở dạng plaintext khi chưa có KMS.
Runbook mã hóa/khôi phục: xem tien-do/wp01-nfr-backup-runbook (project).
"""
import json
import os

from cryptography.fernet import Fernet

FALLBACK_KEY_SUFFIX = ".key_PROPOSED_FALLBACK_NOT_KMS"


def _env_key():
    v = os.environ.get("BALLOT_SALT_KEY")
    return v.encode() if v else None


def encrypt_salts(salts_by_pseudo_id, out_path):
    """Mã hóa map {pseudo_id: salt_hex} và ghi vào out_path (0600).
    Trả về True nếu dùng khóa từ BALLOT_SALT_KEY (production path),
    False nếu phải dùng khóa fallback tự sinh (PROPOSED, cần KMS thật trước production)."""
    key = _env_key()
    used_env_key = key is not None
    if key is None:
        key = Fernet.generate_key()
    token = Fernet(key).encrypt(json.dumps(salts_by_pseudo_id).encode())
    with open(out_path, "wb") as fh:
        fh.write(token)
    os.chmod(out_path, 0o600)
    if not used_env_key:
        key_path = out_path + FALLBACK_KEY_SUFFIX
        with open(key_path, "wb") as fh:
            fh.write(key)
        os.chmod(key_path, 0o600)
    return used_env_key


def decrypt_salts(path):
    """Giải mã lại map {pseudo_id: salt_hex}. Tìm khóa theo thứ tự: BALLOT_SALT_KEY,
    rồi file fallback cạnh bản mã (chỉ đúng khi encrypt_salts đã dùng fallback)."""
    key = _env_key()
    if key is None:
        key_path = path + FALLBACK_KEY_SUFFIX
        with open(key_path, "rb") as fh:
            key = fh.read()
    with open(path, "rb") as fh:
        token = fh.read()
    return json.loads(Fernet(key).decrypt(token).decode())
