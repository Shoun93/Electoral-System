"""
Commitment-Opening Store (A-AC-27, LB-OPEN, A01/A02).

Kho lưu trữ cục bộ được mã hóa để mở đơn lẻ một cam kết phiếu (`commit` -> `{pseudo_id, pred,
conf, image_sha256, salt_hex}`) nhằm đối chiếu/kiểm toán khi có yêu cầu hợp lệ.

Các chốt kiểm soát bắt buộc:
  1. Mã hóa tại chỗ bằng `BALLOT_SALT_KEY` (A01 fail-closed) và lưu NGOÀI cây làm việc git (A-AC-01).
  2. Không bao giờ lưu tên tệp ảnh (`filename`) hay thông tin cử tri (PD-06a).
  3. LB-OPEN (phương án (b) mặc định): chặn fail-closed mọi yêu cầu mở cam kết trên dữ liệu bầu cử thật
     (`OpeningPolicyError`). Chỉ cho phép phạm vi `SYNTHETIC_RESEARCH_ONLY` với danh sách mã lý do đóng.
  4. Bàn giao 2 người (two-person handover / dual control): yêu cầu `requester_id != approver_id`
     và vai trò tách biệt (`requester_role != approver_role`), kèm mã hồ sơ mờ `case_ref` (`CASE-...`)
     không chứa PII.
  5. Tự xác minh mật mã (`commitment.verify_commit`) trước khi trả kết quả mở cam kết.
  6. Nhật ký kiểm toán chỉ-thêm có nối chuỗi SHA-256 (`<store>.audit.jsonl`) ghi cả lần `APPROVED`
     và `DENIED`, tuyệt đối không ghi `salt`, `pred`, `conf`, `image_sha256`, hay `pseudo_id`.
"""
import datetime
import hashlib
import json
import os
import re

import commitment as cm
import privacy
import secrets_store as sec

STORE_SCHEMA_VERSION = "A02-OPENING-v1"
SYNTHETIC_DATA_SCOPE = privacy.SYNTHETIC_ORIGIN
LEGAL_BASIS_STATUS = "LB_OPEN_UNRESOLVED_SYNTHETIC_ONLY"

# Danh sách mã lý do đóng cho phạm vi nghiên cứu dữ liệu tổng hợp.
SYNTHETIC_REASON_CODES = frozenset({
    "SYNTHETIC_AUDIT_VERIFICATION",
    "SYNTHETIC_REPRODUCIBILITY_CHECK",
    "SYNTHETIC_DISPUTE_SIMULATION",
})

# Mã hồ sơ mờ: không chấp nhận tên file, email, khoảng trắng hoặc PII thô.
OPAQUE_CASE_REF_RE = re.compile(r"^CASE-[A-Za-z0-9_-]{8,64}$")

ALLOWED_HANDOVER_ROLES = frozenset({"counting_officer", "supervisor", "auditor"})

FORBIDDEN_AUDIT_KEYS = frozenset({
    "salt", "salt_hex", "commitSalt", "pred", "conf", "image_sha256", "imageSha256",
    "pseudo_id", "pseudoId", "file", "filename",
})


class OpeningStoreError(RuntimeError):
    """Lỗi chung của Commitment-Opening Store."""


class OpeningPolicyError(OpeningStoreError):
    """Yêu cầu mở cam kết bị chặn bởi chính sách LB-OPEN hoặc mã lý do/hồ sơ không hợp lệ."""


class DualControlError(OpeningStoreError):
    """Vi phạm nguyên tắc bàn giao 2 người (two-person handover)."""


class AuditLogTamperError(OpeningStoreError):
    """Phát hiện sửa đổi, xóa dòng hoặc rò rỉ bí mật trong nhật ký mở cam kết."""


def _utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _event_hash(entry_without_hash):
    canonical = json.dumps(entry_without_hash, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _read_audit_entries(audit_log_path):
    if not os.path.exists(audit_log_path):
        return []
    entries = []
    with open(audit_log_path, encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise AuditLogTamperError(f"Dòng {line_no} nhật ký mở cam kết không phải JSON hợp lệ.") from exc
    return entries


def verify_audit_log(audit_log_path):
    """Xác minh toàn vẹn chuỗi băm của nhật ký mở cam kết và bảo đảm không rò rỉ bí mật."""
    entries = _read_audit_entries(audit_log_path)
    prev_hash = "0" * 64
    for expected_seq, entry in enumerate(entries):
        leaked = FORBIDDEN_AUDIT_KEYS.intersection(entry.keys())
        if leaked:
            raise AuditLogTamperError(
                f"Nhật ký mở cam kết dòng {expected_seq + 1} chứa trường bí mật bị cấm: {sorted(leaked)}"
            )
        if entry.get("seq") != expected_seq:
            raise AuditLogTamperError(f"Sai số thứ tự seq tại dòng {expected_seq + 1}: {entry.get('seq')}")
        if entry.get("prev_hash") != prev_hash:
            raise AuditLogTamperError(f"Đứt liên kết prev_hash tại seq={expected_seq}")
        recorded_hash = entry.get("event_hash")
        body = {k: v for k, v in entry.items() if k != "event_hash"}
        if recorded_hash != _event_hash(body):
            raise AuditLogTamperError(f"event_hash không khớp tại seq={expected_seq} (dữ liệu đã bị sửa)")
        prev_hash = recorded_hash
    return len(entries)


def _append_audit_event(audit_log_path, *, commit, case_ref, requester_id, requester_role,
                        approver_id, approver_role, reason_code, data_scope, outcome, detail=""):
    resolved_log = sec.assert_outside_git_worktree(audit_log_path)
    existing = _read_audit_entries(resolved_log)
    if existing:
        verify_audit_log(resolved_log)
        prev_hash = existing[-1]["event_hash"]
        seq = len(existing)
    else:
        prev_hash = "0" * 64
        seq = 0

    body = {
        "seq": seq,
        "utc": _utc_now(),
        "commit": str(commit),
        "case_ref": str(case_ref),
        "requester_id": str(requester_id),
        "requester_role": str(requester_role),
        "approver_id": str(approver_id),
        "approver_role": str(approver_role),
        "reason_code": str(reason_code),
        "data_scope": str(data_scope),
        "outcome": outcome,
        "detail": detail,
        "retention_status": sec.RETENTION_STATUS_UNRESOLVED,
        "prev_hash": prev_hash,
    }
    entry = dict(body, event_hash=_event_hash(body))
    parent = os.path.dirname(resolved_log)
    if parent:
        os.makedirs(parent, mode=0o700, exist_ok=True)
    with open(resolved_log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True, separators=(",", ":")) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    try:
        os.chmod(resolved_log, 0o600)
    except OSError:
        pass
    return entry


class CommitmentOpeningStore:
    """Kho mở cam kết được mã hóa theo từng run (A01 + A02 + LB-OPEN)."""

    def __init__(self, store_path, audit_log_path=None):
        self.store_path = sec.assert_outside_git_worktree(store_path)
        self.meta_path = self.store_path + ".meta.json"
        self.audit_log_path = sec.assert_outside_git_worktree(
            audit_log_path if audit_log_path is not None else self.store_path + ".audit.jsonl"
        )

    @classmethod
    def create(cls, store_path, records, *, run_id=None, data_scope=SYNTHETIC_DATA_SCOPE, audit_log_path=None):
        """Khởi tạo và mã hóa kho mở cam kết ngoài git work tree từ danh sách bản ghi phiếu."""
        privacy.check_synthetic_only_policy(data_scope)
        cleaned = privacy.unlinkable_ballot_records(records)
        indexed = {
            r["commit"]: {
                "pseudo_id": r["pseudo_id"],
                "pred": r["pred"],
                "conf": r["conf"],
                "image_sha256": r["image_sha256"],
                "salt_hex": r["salt_hex"],
            }
            for r in cleaned
        }
        store = cls(store_path, audit_log_path=audit_log_path)
        payload = {
            "schema_version": STORE_SCHEMA_VERSION,
            "data_scope": data_scope,
            "run_id": run_id,
            "entries": indexed,
        }
        _, kid = sec.encrypt_json_payload(payload, store.store_path)
        meta = {
            "schema_version": STORE_SCHEMA_VERSION,
            "data_scope": data_scope,
            "legal_basis_status": LEGAL_BASIS_STATUS,
            "run_id": run_id,
            "entry_count": len(indexed),
            "key_id": kid,
            "cipher": sec.CIPHER_NAME,
            "created_utc": _utc_now(),
            "retention_status": sec.RETENTION_STATUS_UNRESOLVED,
        }
        sec._atomic_write_restricted(store.meta_path, json.dumps(meta, indent=1, sort_keys=True).encode("utf-8"))
        return store

    def open_commitment(self, commit, *, requester_id, requester_role, approver_id, approver_role,
                        case_ref, reason_code, data_scope=SYNTHETIC_DATA_SCOPE):
        """Mở đơn lẻ một cam kết phiếu với bàn giao 2 người, mã hồ sơ mờ và kiểm toán nối chuỗi."""
        def _deny(exc_cls, msg):
            _append_audit_event(
                self.audit_log_path,
                commit=commit, case_ref=case_ref,
                requester_id=requester_id, requester_role=requester_role,
                approver_id=approver_id, approver_role=approver_role,
                reason_code=reason_code, data_scope=data_scope,
                outcome="DENIED", detail=msg,
            )
            raise exc_cls(msg)

        # 1. LB-OPEN fail-closed: chặn mở cam kết dữ liệu bầu cử thật.
        if data_scope != SYNTHETIC_DATA_SCOPE:
            _deny(
                OpeningPolicyError,
                f"LB-OPEN fail-closed: từ chối mở cam kết ngoài phạm vi '{SYNTHETIC_DATA_SCOPE}' "
                f"(nhận được {data_scope!r}; thiếu căn cứ pháp lý được phê duyệt).",
            )

        # 2. Kiểm tra mã cam kết hợp lệ (lowercase 64-hex).
        try:
            cm.validate_hex("commit", commit, cm.SHA256_SIZE)
        except ValueError as exc:
            _deny(OpeningPolicyError, str(exc))

        # 3. Kiểm tra mã hồ sơ mờ (không chứa PII / tên file).
        if not isinstance(case_ref, str) or not OPAQUE_CASE_REF_RE.match(case_ref):
            _deny(
                OpeningPolicyError,
                "case_ref phải theo định dạng mã hồ sơ mờ 'CASE-<8..64 ký tự [A-Za-z0-9_-]>' (không chứa PII).",
            )

        # 4. Kiểm tra mã lý do thuộc danh sách đóng.
        if reason_code not in SYNTHETIC_REASON_CODES:
            _deny(
                OpeningPolicyError,
                f"reason_code {reason_code!r} không thuộc danh sách đóng {sorted(SYNTHETIC_REASON_CODES)}.",
            )

        # 5. Kiểm tra bàn giao 2 người (dual control).
        req_id = str(requester_id or "").strip()
        app_id = str(approver_id or "").strip()
        if not req_id or not app_id or req_id == app_id:
            _deny(DualControlError, "Yêu cầu bàn giao 2 người: requester_id và approver_id phải khác nhau và không rỗng.")
        if requester_role not in ALLOWED_HANDOVER_ROLES or approver_role not in ALLOWED_HANDOVER_ROLES:
            _deny(
                DualControlError,
                f"Vai trò bàn giao không hợp lệ (chỉ chấp nhận {sorted(ALLOWED_HANDOVER_ROLES)}).",
            )
        if requester_role == approver_role:
            _deny(DualControlError, "Yêu cầu tách biệt vai trò: requester_role và approver_role phải khác nhau.")

        # 6. Giải mã kho (A01 fail-closed) và tra cứu duy nhất 1 cam kết.
        payload = sec.decrypt_json_payload(self.store_path)
        if payload.get("data_scope") != SYNTHETIC_DATA_SCOPE:
            _deny(OpeningPolicyError, "Kho mở cam kết không thuộc phạm vi dữ liệu tổng hợp.")
        entries = payload.get("entries", {})
        if commit not in entries:
            _deny(OpeningStoreError, f"Không tìm thấy cam kết {commit} trong kho mở cam kết.")

        entry = entries[commit]
        salt_bytes = bytes.fromhex(entry["salt_hex"])
        if not cm.verify_commit(commit, salt_bytes, entry["pseudo_id"], entry["pred"],
                                float(entry["conf"]), entry["image_sha256"]):
            _deny(OpeningStoreError, f"Xác minh mật mã thất bại: dữ liệu giải mã không khớp commit {commit}.")

        # 7. Ghi nhật ký kiểm toán APPROVED (không chứa bí mật).
        _append_audit_event(
            self.audit_log_path,
            commit=commit, case_ref=case_ref,
            requester_id=req_id, requester_role=requester_role,
            approver_id=app_id, approver_role=approver_role,
            reason_code=reason_code, data_scope=data_scope,
            outcome="APPROVED", detail="single_ballot_commitment_opened_and_verified",
        )
        return {
            "commit": commit,
            "pseudo_id": entry["pseudo_id"],
            "pred": entry["pred"],
            "conf": entry["conf"],
            "image_sha256": entry["image_sha256"],
            "salt_hex": entry["salt_hex"],
            "verified": True,
            "data_scope": data_scope,
            "case_ref": case_ref,
        }

    def verify_audit_trail(self):
        """Xác minh toàn vẹn chuỗi nhật ký kiểm toán của kho này."""
        return verify_audit_log(self.audit_log_path)
