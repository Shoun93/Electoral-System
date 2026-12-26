"""
HASH-CHAIN (chuỗi khối giáo dục, MỘT node) để ghi kết quả phân loại:
  * Mỗi block: index, timestamp, data, prev_hash, nonce, hash (SHA-256, Proof-of-Work nhẹ)
  * Mỗi phiếu là một block chỉ chứa cam kết (PD-06a): không có nhãn, độ tin cậy, hash ảnh hay tên file
  * verify(): băm lại toàn chuỗi; phát hiện nếu nội dung bị sửa hoặc liên kết bị đứt
LƯU Ý: đây KHÔNG phải Hyperledger Fabric/PBFT. Chỉ là mô hình băm để kiểm thử logic toàn vẹn.
"""
import hashlib
import json
import time

import secrets_store as sec


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


_FIELDS = {"index", "timestamp", "data", "prev_hash", "nonce", "difficulty", "hash"}


class Block:
    def __init__(self, index, data, prev_hash, difficulty, timestamp=None, nonce=0, hash_=None):
        self.index = index
        self.timestamp = time.time() if timestamp is None else timestamp
        self.data = data
        self.prev_hash = prev_hash
        self.difficulty = difficulty
        self.nonce = nonce
        self.hash = hash_ if hash_ is not None else self.mine()

    def compute_hash(self):
        payload = json.dumps({"index": self.index, "timestamp": self.timestamp, "data": self.data,
                              "prev_hash": self.prev_hash, "nonce": self.nonce},
                             sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
        return hashlib.sha256(payload).hexdigest()

    def mine(self):
        while True:
            h = self.compute_hash()
            if h.startswith("0" * self.difficulty):
                return h
            self.nonce += 1

    def to_dict(self):
        return {"index": self.index, "timestamp": self.timestamp, "data": self.data,
                "prev_hash": self.prev_hash, "nonce": self.nonce, "difficulty": self.difficulty,
                "hash": self.hash}


class HashChain:
    def __init__(self, difficulty=3):
        self.difficulty = difficulty
        self.blocks = [Block(0, {"genesis": True}, "0", difficulty)]

    def add_record(self, data):
        blk = Block(len(self.blocks), data, self.blocks[-1].hash, self.difficulty)
        self.blocks.append(blk)
        return blk

    def add_ballot_commitment(self, commit, batch_id=None):
        """Ghi block phiếu chỉ chứa cam kết (A02 / PD-06a): không mang pred/conf/image_sha256/tên file."""
        payload = {"type": "ballot_commitment", "commit": commit}
        if batch_id is not None:
            payload["batch_id"] = batch_id
        return self.add_record(payload)

    def validate(self):
        """Trả về (True, None) nếu hợp lệ; (False, chỉ số block lỗi) nếu có sửa đổi/đứt liên kết."""
        # ponytail: không phát hiện được cắt đuôi chuỗi hay đào lại toàn bộ; cần neo hash cuối ra ngoài (Fabric).
        if not self.blocks:
            return False, 0
        prev_hash = "0"
        for i, b in enumerate(self.blocks):
            try:
                computed = b.compute_hash()
            except ValueError:          # NaN/Infinity trong file đã nạp
                return False, i
            if (b.index != i or b.prev_hash != prev_hash or b.difficulty != self.difficulty
                    or not b.hash.startswith("0" * self.difficulty) or computed != b.hash):
                return False, i
            prev_hash = b.hash
        return True, None

    def verify(self):
        return self.validate()[0]

    def tamper(self, idx, key, new_value):
        """Dùng để DEMO: giả lập kẻ gian sửa dữ liệu của block idx."""
        self.blocks[idx].data[key] = new_value

    def save(self, path):
        """Ghi nguyên tử; không ghi đè file đã có."""
        text = json.dumps([b.to_dict() for b in self.blocks], ensure_ascii=False, indent=1)
        sec._atomic_write_restricted(path, text.encode("utf-8"))

    @classmethod
    def load(cls, path, min_difficulty=1, check=True):
        """ValueError nếu file không phải một chuỗi đúng cấu trúc, độ khó thấp hơn min_difficulty, hoặc (check=True)
        chuỗi không verify được. check=False chỉ bỏ bước verify, cho báo cáo đối chiếu cần nạp cả chuỗi đã hỏng."""
        with open(path, encoding="utf-8") as f:
            items = json.load(f)
        if not isinstance(items, list) or not items:
            raise ValueError("hashchain: không phải danh sách block, hoặc rỗng")
        for d in items:
            if not (isinstance(d, dict) and set(d) == _FIELDS and isinstance(d["data"], dict)
                    and isinstance(d["prev_hash"], str) and isinstance(d["hash"], str)):
                raise ValueError("hashchain: block sai trường hoặc sai kiểu")
            if type(d["difficulty"]) is not int or not min_difficulty <= d["difficulty"] <= 64:  # SHA-256: 64 ký tự
                raise ValueError("hashchain: difficulty không hợp lệ hoặc thấp hơn mức tối thiểu")
        first = items[0]["data"]
        if set(first) != {"genesis"} or first["genesis"] is not True:
            raise ValueError("hashchain: block đầu không phải genesis")
        chain = cls.__new__(cls)        # không đào block genesis thừa
        chain.difficulty = items[0]["difficulty"]
        chain.blocks = [Block(d["index"], d["data"], d["prev_hash"], d["difficulty"],
                              timestamp=d["timestamp"], nonce=d["nonce"], hash_=d["hash"])
                        for d in items]
        if check and not chain.verify():
            raise ValueError("hashchain: chuỗi không verify được")
        return chain
