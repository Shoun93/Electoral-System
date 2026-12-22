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

import commitment as cm
import merkle

INTEGRATION_SCHEMA_VERSION = "I01a-v1"

# Các khóa bí mật / PII tuyệt đối không được xuất hiện trong payload công khai gửi lên sổ cái.
FORBIDDEN_PUBLIC_KEYS = frozenset({
    "salt", "commitSalt", "commit_salt", "pred", "conf",
    "imageSha256", "image_sha256", "file", "filename", "image_path",
    "pseudoId", "pseudo_id", "voter_id", "name", "dob", "cccd", "cmnd",
})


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
        "order_rule": "lexicographical_asc_lowercase_commit_hex",
        "batch_id": batch_id,
        "set_id": set_id,
        "refs": ordered,
        "count": len(ordered),
        "expected_root_local_only": expected_root,
    }


def verify_batch_parity(batch):
    """Kiểm tra toàn vẹn một object `fabric_batch.json` theo hợp đồng I01a:
      - Không chứa khóa bí mật / PII bị cấm.
      - `refs` hợp lệ (lowercase 64-hex), không trùng, đã sắp đúng thứ tự I01a.
      - `count == len(refs)` và `merkle.root(refs) == expected_root_local_only`.
    """
    if not isinstance(batch, dict):
        raise ValueError("batch phải là dict")
    forbidden = FORBIDDEN_PUBLIC_KEYS.intersection(batch.keys())
    if forbidden:
        raise ValueError(f"fabric_batch chứa trường bí mật/PII bị cấm: {sorted(forbidden)}")
    for req in ("batch_id", "set_id", "refs", "count", "expected_root_local_only"):
        if req not in batch:
            raise ValueError(f"fabric_batch thiếu trường bắt buộc: {req}")

    refs = batch["refs"]
    ordered = canonical_order_refs(refs)
    if list(refs) != ordered:
        raise ValueError("refs không tuân thủ quy tắc thứ tự chuẩn I01a (chưa sắp tăng dần)")
    if batch["count"] != len(ordered):
        raise ValueError(f"count ({batch['count']}) không khớp len(refs) ({len(ordered)})")

    recomputed = merkle.root(ordered)
    if batch["expected_root_local_only"] != recomputed:
        raise ValueError(
            f"expected_root_local_only ({batch['expected_root_local_only']}) "
            f"không khớp merkle.root(refs) ({recomputed})"
        )
    return True
