"""
Mã cam kết (commitment) của một phiếu, dùng cho RecordBallot trên chaincode (WP-01).
Phải khớp với phép tính commit trong modules/blockchain-ledger/chaincode/ballot/main.go
(hàm computeCommit): commit = SHA-256(salt || canonical(pseudoID, pred, conf, imageSha256)).

pseudoID thay cho tên file làm định danh công khai của phiếu (tránh lộ liên kết file<->phiếu).
salt là bí mật: chỉ lưu cục bộ (không đưa vào bất kỳ artifact nào được chia sẻ/đẩy lên sổ cái),
vì pred/conf/imageSha256 là các trường có thể đoán được — không có salt, "commit" có thể bị dò ngược.
"""
import os

SALT_SIZE = 32          # byte, phải khớp saltSize trong main.go
PSEUDO_ID_SIZE = 16      # byte -> 32 ký tự hex


def new_pseudo_id():
    return os.urandom(PSEUDO_ID_SIZE).hex()


def new_salt():
    return os.urandom(SALT_SIZE)


def canonical(pseudo_id, pred, conf, image_sha256):
    """Thứ tự trường cố định. pseudo_id/image_sha256 là hex, pred thuộc tập nhãn đóng,
    conf định dạng 4 chữ số thập phân cố định — không trường nào có thể chứa ký tự '|',
    nên không có nhập nhằng phân cách."""
    return f"{pseudo_id}|{pred}|{conf:.4f}|{image_sha256}".encode("utf-8")


def commit_hash(salt, pseudo_id, pred, conf, image_sha256):
    import hashlib
    return hashlib.sha256(salt + canonical(pseudo_id, pred, conf, image_sha256)).hexdigest()
