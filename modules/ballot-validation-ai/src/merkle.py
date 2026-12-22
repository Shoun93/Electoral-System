"""
Cây Merkle cho một lô phiếu. v2 — domain-separated, không nhân đôi lá lẻ.
Phải khớp với modules/blockchain-ledger/chaincode/ballot/merkle/merkle.go:
  leaf = SHA-256(0x00 || commitment_32byte)
  node = SHA-256(0x01 || left || right)
  số nút lẻ ở một tầng: nút cuối đẩy lên tầng sau, không băm lại, không nhân đôi.
  không có lá nào: lỗi (lô rỗng dùng cơ chế xác nhận riêng, không qua Merkle).
Lá là commitment hex (SHA-256) của từng phiếu, không phải bản ghi phiếu thô
(tránh lỗi ký tự phân cách "|" trong chuỗi trước đây).
"""
import hashlib
import re

LEAF_TAG = b"\x00"
NODE_TAG = b"\x01"
_LOWER_HEX_64_RE = re.compile(r"[0-9a-f]{64}")


def _leaf(commit_hex):
    if not isinstance(commit_hex, str) or not _LOWER_HEX_64_RE.fullmatch(commit_hex):
        raise ValueError("lá Merkle phải là chuỗi SHA-256 hex chữ thường 64 ký tự (PD-14)")
    return hashlib.sha256(LEAF_TAG + bytes.fromhex(commit_hex)).digest()


def root(leaves_hex):
    if not leaves_hex:
        raise ValueError("danh sách lá rỗng: lô rỗng phải dùng cơ chế xác nhận riêng, không qua Merkle")
    level = [_leaf(h) for h in leaves_hex]
    while len(level) > 1:
        nxt = []
        i = 0
        while i + 1 < len(level):
            nxt.append(hashlib.sha256(NODE_TAG + level[i] + level[i + 1]).digest())
            i += 2
        if i < len(level):
            nxt.append(level[i])
        level = nxt
    return level[0].hex()
