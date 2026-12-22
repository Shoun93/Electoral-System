"""
Mã cam kết (commitment) của một phiếu, dùng cho RecordBallot trên chaincode (WP-01).
Phải khớp với phép tính commit trong modules/blockchain-ledger/chaincode/ballot/main.go
(hàm computeCommit): commit = SHA-256(salt || canonical(pseudoID, pred, conf, imageSha256)).

pseudoID thay cho tên file làm định danh công khai của phiếu (tránh lộ liên kết file<->phiếu).
salt là bí mật: chỉ lưu cục bộ (không đưa vào bất kỳ artifact nào được chia sẻ/đẩy lên sổ cái),
vì pred/conf/imageSha256 là các trường có thể đoán được — không có salt, "commit" có thể bị dò ngược.
"""
import hashlib
import hmac
import math
import os
import re

SALT_SIZE = 32          # byte, phải khớp saltSize trong main.go
PSEUDO_ID_SIZE = 16      # byte -> 32 ký tự hex
SHA256_SIZE = 32         # byte -> 64 ký tự hex

# Khớp validPred trong modules/blockchain-ledger/chaincode/ballot/main.go
VALID_PREDS = frozenset({"valid", "blank", "erased", "wrong_mark", "multi_mark", "PENDING_REVIEW"})

_LOWER_HEX_RE = re.compile(r"[0-9a-f]+")


def validate_hex(name, value, nbytes):
    """Kiểm tra chuỗi hex chữ thường đúng số byte (PD-14 lowercase strict)."""
    if not isinstance(value, str) or len(value) != nbytes * 2 or not _LOWER_HEX_RE.fullmatch(value):
        raise ValueError(f"{name} phải là hex chữ thường đúng {nbytes} byte ({nbytes * 2} ký tự)")
    return value


def validate_pred(pred):
    """Kiểm tra nhãn nằm trong tập đóng validPred của chaincode."""
    if not isinstance(pred, str) or pred not in VALID_PREDS:
        raise ValueError(f"nhãn {pred!r} không thuộc tập hợp lệ {sorted(VALID_PREDS)}")
    return pred


def format_conf(conf):
    """Định dạng độ tin cậy %.4f trong [0, 1], khớp fmt.Sprintf('%.4f', confF) bên Go."""
    if isinstance(conf, bool):
        raise ValueError("conf không được là bool")
    val = float(conf)
    if not math.isfinite(val) or not (0.0 <= val <= 1.0):
        raise ValueError(f"conf {conf!r} phải là số hữu hạn trong [0, 1]")
    return f"{val:.4f}"


def new_pseudo_id():
    return os.urandom(PSEUDO_ID_SIZE).hex()


def new_salt():
    return os.urandom(SALT_SIZE)


def canonical(pseudo_id, pred, conf, image_sha256):
    """Thứ tự trường cố định. pseudo_id/image_sha256 là hex chữ thường, pred thuộc tập nhãn đóng,
    conf định dạng 4 chữ số thập phân cố định — không trường nào có thể chứa ký tự '|',
    nên không có nhập nhằng phân cách."""
    validate_hex("pseudo_id", pseudo_id, PSEUDO_ID_SIZE)
    validate_pred(pred)
    conf_str = format_conf(conf)
    validate_hex("image_sha256", image_sha256, SHA256_SIZE)
    return f"{pseudo_id}|{pred}|{conf_str}|{image_sha256}".encode("utf-8")


def commit_hash(salt, pseudo_id, pred, conf, image_sha256):
    if not isinstance(salt, (bytes, bytearray)) or len(salt) != SALT_SIZE:
        raise ValueError(f"salt phải là bytes dài đúng {SALT_SIZE} byte")
    return hashlib.sha256(bytes(salt) + canonical(pseudo_id, pred, conf, image_sha256)).hexdigest()


def verify_commit(expected_commit, salt, pseudo_id, pred, conf, image_sha256):
    """Đối chiếu hằng thời gian (constant-time) giữa expected_commit và commit tái tính."""
    validate_hex("expected_commit", expected_commit, SHA256_SIZE)
    computed = commit_hash(salt, pseudo_id, pred, conf, image_sha256)
    return hmac.compare_digest(computed, expected_commit)
