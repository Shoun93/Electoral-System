"""
I01a — Python ↔ Hyperledger Fabric integration contract & canonical order rule.

Quy tắc sắp xếp chuẩn (I01a order rule):
  - Mọi danh sách commitment `refs` đưa vào `fabric_batch.json`, `RegisterExpectedBallots`,
    và `merkle.root()` đều phải:
      1. Là chuỗi SHA-256 hex chữ thường đúng 64 ký tự (PD-14 strict lowercase).
      2. Không rỗng và không có phần tử trùng lặp.
      3. Được sắp xếp tăng dần theo thứ tự từ điển (lexicographical ascending).
  - Thứ tự tăng dần theo commitment ngẫu nhiên (SHA-256(salt || ...)) vừa đảm bảo tính xác định
    giữa Python và Go chaincode, vừa cắt đứt liên hệ theo vị trí hàng với `predictions.csv` / tên file (A02).

Khớp trực tiếp với modules/blockchain-ledger/chaincode/ballot/main.go:
  - RecordBallot(pseudoID, commit) + transient{"salt": raw_32_bytes, "record": json}
  - RegisterExpectedBallots(setID, refsJSON)
"""
import base64
import json
import secrets

import commitment as cm
import merkle

INTEGRATION_SCHEMA_VERSION = 1   # số nguyên JSON, không phải chuỗi "1"

# Bằng maxSetRefsSyntheticTest và setIDPattern trong main.go; giới hạn là giá trị thử tổng hợp, chưa đo.
MAX_SET_REFS_SYNTHETIC_TEST = 100
SET_ID_PATTERN = r"^set_[0-9a-f]{32}$"

# Danh sách trường đóng của fabric_batch.json (docs/contracts/fabric_batch.schema.json).
REQUIRED_BATCH_FIELDS = frozenset({"schema_version", "batch_id", "set_id", "refs", "count"})
OPTIONAL_BATCH_FIELDS = frozenset({"expected_root_local_only"})


def canonical_order_refs(refs):
    """Chuẩn hóa danh sách commitment theo quy tắc thứ tự I01a:
    strict lowercase 32-byte hex, cấm rỗng, cấm trùng lặp, sắp xếp tăng dần."""
    if not refs:
        raise ValueError("danh sách refs rỗng: lô rỗng phải dùng cơ chế AttestEmptySet")
    validated = []
    seen = set()
    for r in refs:
        cm.validate_hex("ref", r, cm.SHA256_SIZE)
        if r in seen:
            raise ValueError(f"commitment trùng lặp trong cùng lô: {r}")
        seen.add(r)
        validated.append(r)
    validated.sort()
    return validated


def build_record_ballot_payload(pseudo_id, pred, conf, image_sha256, salt):
    """Tạo payload gọi `RecordBallot(pseudoID, commit)` khớp `main.go`.

    Trả về dict gồm:
      - function: "RecordBallot"
      - args: [pseudo_id, commit]  (public)
      - transient: {"salt": base64(salt), "record": base64(json)}  (chỉ đi qua transient -> PDC)
      - commit: chuỗi commitment hex chữ thường 64 ký tự
    """
    cm.validate_hex("pseudo_id", pseudo_id, cm.PSEUDO_ID_SIZE)
    cm.validate_pred(pred)
    conf_str = cm.format_conf(conf)
    cm.validate_hex("image_sha256", image_sha256, cm.SHA256_SIZE)
    if not isinstance(salt, (bytes, bytearray)) or len(salt) != cm.SALT_SIZE:
        raise ValueError(f"salt phải là bytes dài đúng {cm.SALT_SIZE} byte")

    commit = cm.commit_hash(salt, pseudo_id, pred, float(conf_str), image_sha256)
    record_obj = {
        "pred": pred,
        "conf": conf_str,
        "imageSha256": image_sha256,
    }
    record_bytes = json.dumps(record_obj, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return {
        "schema_version": INTEGRATION_SCHEMA_VERSION,
        "function": "RecordBallot",
        "args": [pseudo_id, commit],
        "transient": {
            "salt": base64.b64encode(bytes(salt)).decode("ascii"),
            "record": base64.b64encode(record_bytes).decode("ascii"),
        },
        "commit": commit,
    }


def build_register_expected_ballots_args(set_id, refs):
    """Tạo đối số [setID, refsJSON] cho `RegisterExpectedBallots` theo quy tắc thứ tự I01a."""
    if not isinstance(set_id, str) or not set_id.strip():
        raise ValueError("set_id không được rỗng")
    ordered = canonical_order_refs(refs)
    return {
        "schema_version": INTEGRATION_SCHEMA_VERSION,
        "function": "RegisterExpectedBallots",
        "args": [set_id, json.dumps(ordered, separators=(",", ":"))],
        "refs": ordered,
        "count": len(ordered),
    }


def build_fabric_batch(commits, batch_prefix="observed-test", set_prefix="set-"):
    """Tạo cấu trúc `fabric_batch.json` chuẩn I01a (công khai, không chứa bí mật hay PII).

    Áp dụng `canonical_order_refs` trước khi tính `expected_root_local_only = merkle.root(ordered)`.
    """
    ordered = canonical_order_refs(commits)
    expected_root = merkle.root(ordered)
    batch_id = f"{batch_prefix}-{len(ordered)}-{expected_root[:16]}"
    set_id = f"{set_prefix}{batch_id}"
    return {
        "schema_version": INTEGRATION_SCHEMA_VERSION,
        "batch_id": batch_id,
        "set_id": set_id,
        "refs": ordered,
        "count": len(ordered),
        "expected_root_local_only": expected_root,
    }


def plan_registration(batch):
    """Chia các ref của một `fabric_batch.json` thành ít tập nhất mà sổ cái nhận, mỗi tập một ID ngẫu nhiên mới.

    Trả về {"local_set_id": set_id trong file, "sets": [kết quả build_register_expected_ballots_args, ...]}.
    Hàm không ghi, log, in hay xuất gì. Người gọi giữ danh sách nối ID cục bộ với các ID trên sổ cái; nơi lưu
    chưa được quyết định (D-13.3), và danh sách này không bao giờ được đưa vào file có thể chia sẻ.
    Chưa chia lô tối đa 20 ref, vì CommitBatch còn bị tắt cho đến B03.
    Khóa một tập cần gốc của đúng các ref trong tập đó; `expected_root_local_only` tính trên cả file nên chỉ khớp khi có một tập.
    """
    verify_batch_parity(batch)
    refs = batch["refs"]
    n = -(-len(refs) // MAX_SET_REFS_SYNTHETIC_TEST)
    # Phần liền nhau của danh sách đã sắp, cỡ lệch nhau tối đa một: không lộ thứ tự đầu vào.
    cuts = [len(refs) * i // n for i in range(n + 1)]
    return {
        "local_set_id": batch["set_id"],
        "sets": [build_register_expected_ballots_args(f"set_{secrets.token_hex(16)}", refs[start:end])
                 for start, end in zip(cuts, cuts[1:])],
    }


def verify_batch_parity(batch):
    """Kiểm tra toàn vẹn một object `fabric_batch.json` theo hợp đồng I01a:
      - Đủ trường bắt buộc và không có trường nào ngoài danh sách đóng.
      - `schema_version` là số nguyên 1; `batch_id`, `set_id` là chuỗi không rỗng.
      - `refs` hợp lệ (lowercase 64-hex), không trùng, đã sắp đúng thứ tự I01a.
      - `count == len(refs)`; nếu có `expected_root_local_only` thì bằng `merkle.root(refs)`.
    """
    if not isinstance(batch, dict):
        raise ValueError("batch phải là dict")
    missing = REQUIRED_BATCH_FIELDS - batch.keys()
    if missing:
        raise ValueError(f"fabric_batch thiếu trường bắt buộc: {sorted(missing)}")
    unknown = batch.keys() - REQUIRED_BATCH_FIELDS - OPTIONAL_BATCH_FIELDS
    if unknown:
        raise ValueError(f"fabric_batch chứa trường không khai báo: {sorted(unknown, key=str)}")
    version = batch["schema_version"]
    # type() thay vì ==: True và 1.0 đều bằng 1 trong Python.
    if type(version) is not int or version != INTEGRATION_SCHEMA_VERSION:
        raise ValueError(f"schema_version phải là số nguyên {INTEGRATION_SCHEMA_VERSION}, nhận được {version!r}")
    for name in ("batch_id", "set_id"):
        if not isinstance(batch[name], str) or not batch[name]:
            raise ValueError(f"{name} phải là chuỗi không rỗng")

    refs = batch["refs"]
    if not isinstance(refs, list):
        raise ValueError("refs phải là danh sách")
    ordered = canonical_order_refs(refs)
    if refs != ordered:
        raise ValueError("refs không tuân thủ quy tắc thứ tự chuẩn I01a (chưa sắp tăng dần)")
    if type(batch["count"]) is not int or batch["count"] != len(ordered):
        raise ValueError(f"count ({batch['count']!r}) không khớp len(refs) ({len(ordered)})")

    if "expected_root_local_only" in batch:
        recomputed = merkle.root(ordered)
        if batch["expected_root_local_only"] != recomputed:
            raise ValueError(
                f"expected_root_local_only ({batch['expected_root_local_only']}) "
                f"không khớp merkle.root(refs) ({recomputed})"
            )
    return True
