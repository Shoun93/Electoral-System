"""Đọc, sửa, tính lại chuỗi băm của blockfile Fabric 3.1.5 (định dạng theo block_serialization.go)."""
import hashlib, re
def varint(b, i):
    n = s = 0
    while True:
        c = b[i]; i += 1; n |= (c & 127) << s; s += 7
        if c < 128: return n, i
def parse(b):
    out, i = [], 0
    while i < len(b):
        n, i = varint(b, i); end = i + n; k = {}
        k["num"], j = varint(b, i); k["header"] = [i, 0]
        l, j = varint(b, j); k["dh"] = (j, j + l); j += l
        l, j = varint(b, j); k["ph"] = (j, j + l); j += l
        k["header"][1] = j; c, j = varint(b, j); k["tx"] = []; d0 = j
        for _ in range(c): l, j = varint(b, j); k["tx"].append((j, j + l)); j += l
        k["data"] = [d0, j]; c, j = varint(b, j); m0 = j; k["meta_items"] = []
        for _ in range(c): l, j = varint(b, j); k["meta_items"].append((j, j + l)); j += l
        k["meta"] = [m0, j]; assert j == end; out.append(k); i = end
    return out
def der_len(n): return bytes([n]) if n < 128 else bytes([0x81, n])
def header_hash(num, ph, dh):
    v = num.to_bytes(num.bit_length() // 8 + 1, "big"); o = lambda t, x: bytes([t]) + der_len(len(x)) + x
    return hashlib.sha256(o(0x30, o(2, v) + o(4, ph) + o(4, dh))).digest()
def hh(b, k): return header_hash(k["num"], bytes(b[slice(*k["ph"])]), bytes(b[slice(*k["dh"])]))
def data_hash(b, k): return hashlib.sha256(b"".join(bytes(b[x:y]) for x, y in k["tx"])).digest()
def check(b, B):
    bad, prev = [], None
    for k in B:
        if data_hash(b, k) != b[slice(*k["dh"])] or (prev and prev != b[slice(*k["ph"])]): bad.append(k["num"])
        prev = hh(b, k)
    return bad
def commits(b, B):
    """(khối, cam kết) của các giao dịch RecordBallot; bỏ khối 16 (giao dịch bị loại)."""
    out = []
    for k in B:
        for x, y in k["tx"]:
            t = bytes(b[x:y])
            if b"RecordBallot" in t and k["num"] != 16: out.append((k["num"], re.search(rb"ballotcommit:([0-9a-f]{64})", t)[1].decode()))
    return out
def forge(b, k, old, new):
    """Đổi cam kết ở mọi chỗ trong dữ liệu khối; giữ nguyên độ dài."""
    x, y = k["data"]; seg = bytes(b[x:y]); assert seg.count(old.encode()) > 0; b[x:y] = seg.replace(old.encode(), new.encode())
def rechain(b, B, start):
    for k in B[start:]:
        if k["num"] == start: b[slice(*k["dh"])] = data_hash(b, k)
        else: b[slice(*k["ph"])] = prev
        prev = hh(b, k)
