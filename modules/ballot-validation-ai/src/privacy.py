"""
A02 — Quyền riêng tư và tính không thể liên kết (Privacy & Unlinkability).

Áp dụng các quyết định PD-06(a) và PD-05(a):
  - PD-06(a):
      * `image_sha256` chỉ nằm trong cam kết và PDC (`BallotPrivate`), KHÔNG nằm trong artifact công khai.
      * Cấm tuyệt đối mọi ánh xạ `filename <-> pseudo_id` (hoặc `filename <-> commit`).
      * `hashchain.json` không chứa bản rõ (`pred`, `conf`, `image_sha256`, `salt`, `file`, `ballot_id` gốc)
        — chỉ ghi `ballot_commitment` theo thứ tự chuẩn I01a (cắt đứt tương quan vị trí hàng với `predictions.csv`).
  - PD-05(a):
      * Giới hạn chỉ xử lý dữ liệu tổng hợp (`SYNTHETIC_RESEARCH_ONLY`) vì ảnh giả lập có các trường định danh
        giả lập cạnh ô đánh dấu (A-006); từ chối fail-closed dữ liệu bầu cử thật cho đến khi có xác nhận pháp lý.
"""
import json
import os

import commitment as cm
import fabric_integration as fi

SYNTHETIC_ORIGIN = "SYNTHETIC_RESEARCH_ONLY"

# Các khóa định danh / tên file không được phép xuất hiện cùng pseudo_id hoặc commit.
IDENTITY_OR_FILE_KEYS = frozenset({
    "file", "filename", "file_name", "image_path", "image_file", "raw_path",
    "voter_id", "voterId", "cccd", "cmnd", "name", "full_name", "dob", "birthdate",
})

LINKING_KEYS = frozenset({
    "pseudo_id", "pseudoId", "commit", "commits", "refs",
})

FORBIDDEN_HASHCHAIN_BALLOT_KEYS = frozenset({
    "pred", "conf", "image_sha256", "imageSha256", "salt", "commitSalt",
    "file", "filename", "ballot_id", "pseudo_id", "pseudoId",
})


class PrivacyPolicyError(RuntimeError):
    """Vi phạm chính sách quyền riêng tư (ví dụ PD-05a synthetic-only)."""


class UnlinkabilityViolationError(PrivacyPolicyError):
    """Phát hiện rò rỉ liên kết filename<->pseudo_id hoặc bản rõ trên artifact công khai (PD-06a)."""


def check_synthetic_only_policy(dataset_origin):
    """Thực thi PD-05(a): chỉ cho phép dữ liệu tổng hợp (`SYNTHETIC_RESEARCH_ONLY`).
    Từ chối fail-closed mọi nguồn dữ liệu bầu cử thật / chưa xác định."""
    if dataset_origin != SYNTHETIC_ORIGIN:
        raise PrivacyPolicyError(
            f"PD-05(a) fail-closed: chỉ cho phép nguồn dữ liệu '{SYNTHETIC_ORIGIN}', "
            f"nhận được {dataset_origin!r} (cần xác nhận pháp lý trước khi dùng phiếu thật)."
        )
    return True


def _walk_check_no_map(obj, path="root"):
    if isinstance(obj, dict):
        keys = set(obj.keys())
        if keys & IDENTITY_OR_FILE_KEYS and keys & LINKING_KEYS:
            raise UnlinkabilityViolationError(
                f"Phát hiện ánh xạ bị cấm tại {path}: "
                f"khóa định danh/tệp {sorted(keys & IDENTITY_OR_FILE_KEYS)} đi cùng "
                f"{sorted(keys & LINKING_KEYS)} (PD-06a)."
            )
        for k, v in obj.items():
            _walk_check_no_map(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, item in enumerate(obj):
            _walk_check_no_map(item, f"{path}[{i}]")


def check_no_filename_pseudo_id_map(artifact_obj, known_filenames=None):
    """Kiểm tra đệ quy artifact không chứa ánh xạ `filename <-> pseudo_id` và không rò tên file."""
    _walk_check_no_map(artifact_obj)
    if known_filenames:
        serialized = json.dumps(artifact_obj, ensure_ascii=False, sort_keys=True)
        for fn in known_filenames:
            if not fn:
                continue
            base = os.path.basename(str(fn))
            if base and base in serialized:
                raise UnlinkabilityViolationError(
                    f"Phát hiện tên tệp {base!r} rò rỉ trong artifact công khai/sổ cái (PD-06a)."
                )
    return True


def check_hashchain_no_plaintext(blocks):
    """Thực thi PD-06(a): mọi block phiếu trong `hashchain.json` chỉ mang cam kết (không mang bản rõ)."""
    if not isinstance(blocks, list) or not blocks:
        raise UnlinkabilityViolationError("hashchain rỗng hoặc sai định dạng.")
    for idx, blk in enumerate(blocks):
        data = blk.get("data") if isinstance(blk, dict) else getattr(blk, "data", None)
        if not isinstance(data, dict):
            continue
        if data.get("genesis") is True or data.get("type") == "model_anchor":
            continue
        leaked = FORBIDDEN_HASHCHAIN_BALLOT_KEYS.intersection(data.keys())
        if leaked:
            raise UnlinkabilityViolationError(
                f"Block {idx} trong hashchain chứa trường bản rõ/liên kết bị cấm: {sorted(leaked)} (PD-06a)."
            )
        if data.get("type") != "ballot_commitment" or "commit" not in data:
            raise UnlinkabilityViolationError(
                f"Block {idx} trong hashchain không đúng định dạng 'ballot_commitment'."
            )
        cm.validate_hex(f"block[{idx}].commit", data["commit"], cm.SHA256_SIZE)
    return True


def unlinkable_ballot_records(records):
    """Chuẩn hóa danh sách bản ghi phiếu riêng tư theo A02:
      - Cấm mọi trường tên file / định danh cử tri (PD-06a).
      - Xác thực commit khớp với (salt, pseudo_id, pred, conf, image_sha256).
      - Sắp xếp theo `commit` tăng dần (quy tắc I01a) để cắt đứt tương quan thứ tự hàng gốc.
    """
    cleaned = []
    seen_commits = set()
    seen_pids = set()
    for i, rec in enumerate(records):
        if not isinstance(rec, dict):
            raise ValueError(f"record[{i}] phải là dict")
        forbidden = IDENTITY_OR_FILE_KEYS.intersection(rec.keys())
        if forbidden:
            raise UnlinkabilityViolationError(
                f"record[{i}] chứa trường tên file/PII bị cấm: {sorted(forbidden)} (PD-06a)."
            )
        pseudo_id = cm.validate_hex("pseudo_id", rec["pseudo_id"], cm.PSEUDO_ID_SIZE)
        pred = cm.validate_pred(rec["pred"])
        conf_str = cm.format_conf(rec["conf"])
        image_sha256 = cm.validate_hex("image_sha256", rec["image_sha256"], cm.SHA256_SIZE)
        has_salt = "salt" in rec
        has_salt_hex = "salt_hex" in rec
        if not has_salt and not has_salt_hex:
            raise ValueError(f"record[{i}] thiếu trường 'salt' hoặc 'salt_hex'")

        salt_bytes = None
        if has_salt:
            salt = rec["salt"]
            if isinstance(salt, str):
                cm.validate_hex("salt", salt, cm.SALT_SIZE)
                salt_bytes = bytes.fromhex(salt)
            elif isinstance(salt, (bytes, bytearray)) and len(salt) == cm.SALT_SIZE:
                salt_bytes = bytes(salt)
            else:
                raise ValueError(f"record[{i}].salt phải là 32 byte hoặc hex chữ thường 64 ký tự")

        if has_salt_hex:
            salt_hex_val = rec["salt_hex"]
            if not isinstance(salt_hex_val, str):
                raise ValueError(f"record[{i}].salt_hex phải là chuỗi hex chữ thường 64 ký tự")
            cm.validate_hex("salt_hex", salt_hex_val, cm.SALT_SIZE)
            salt_hex_bytes = bytes.fromhex(salt_hex_val)
            if salt_bytes is not None and salt_hex_bytes != salt_bytes:
                raise ValueError(f"record[{i}]: trường 'salt' và 'salt_hex' không khớp")
            salt_bytes = salt_hex_bytes

        commit = cm.commit_hash(salt_bytes, pseudo_id, pred, float(conf_str), image_sha256)
        if "commit" in rec and rec["commit"] != commit:
            raise ValueError(f"record[{i}].commit không khớp giá trị tái tính")
        if commit in seen_commits:
            raise ValueError(f"commit trùng lặp: {commit}")
        if pseudo_id in seen_pids:
            raise ValueError(f"pseudo_id trùng lặp: {pseudo_id}")
        seen_commits.add(commit)
        seen_pids.add(pseudo_id)
        cleaned.append({
            "commit": commit,
            "pseudo_id": pseudo_id,
            "pred": pred,
            "conf": conf_str,
            "image_sha256": image_sha256,
            "salt_hex": salt_bytes.hex(),
        })
    cleaned.sort(key=lambda r: r["commit"])
    return cleaned


def audit_run_privacy(fabric_batch, hashchain_blocks, known_filenames=None):
    """Kiểm toán tổng hợp A02 + I01a cho các artifact công khai của một lần chạy."""
    fi.verify_batch_parity(fabric_batch)
    check_no_filename_pseudo_id_map(fabric_batch, known_filenames=known_filenames)
    check_hashchain_no_plaintext(hashchain_blocks)
    check_no_filename_pseudo_id_map(hashchain_blocks, known_filenames=known_filenames)
    return {
        "schema_version": "A02-AUDIT-v1",
        "fabric_batch_ok": True,
        "hashchain_no_plaintext_ok": True,
        "no_filename_pseudo_id_map_ok": True,
        "checked_commit_count": fabric_batch["count"],
    }
