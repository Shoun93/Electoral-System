"""legal_label registry — WP-03 (BA v15 §14 item 4).

legal_label (hợp lệ/không hợp lệ theo PHÁP LUẬT) KHÔNG được suy ra từ nhãn hình thái
(valid/blank/erased/wrong_mark/multi_mark) cho tới khi có "labeling handbook" được PM/pháp
lý phê duyệt. Trước khi đó, MỌI phiếu đều UNRESOLVED — đây là an toàn có chủ đích (safe
fallback), không phải lỗi. Module này KHÔNG tự phát minh nội dung pháp lý: nó chỉ cung cấp
hạ tầng registry/versioning/provenance và một cổng chặn (guard) không cho UNRESOLVED/chưa
phê duyệt điều khiển quyết định cuối cùng.
"""
from dataclasses import dataclass

from config import CFG

LEGAL_VALID = "LEGAL_VALID"
LEGAL_INVALID = "LEGAL_INVALID"
LEGAL_UNRESOLVED = "LEGAL_UNRESOLVED"

VALID_LABELS = frozenset({LEGAL_VALID, LEGAL_INVALID, LEGAL_UNRESOLVED})


class LegalLabelNotApprovedError(RuntimeError):
    """Nêu rõ: không có handbook pháp lý được phê duyệt để gán legal_label."""


@dataclass(frozen=True)
class LegalLabelAssignment:
    legal_label: str
    handbook_version: str | None
    handbook_approved: bool  # trạng thái của registry, không nói gì về nhãn
    provenance: str  # vd: "morphological_label:valid", "rule:R09", "manual_review"

    @property
    def label_resolved(self):
        return self.legal_label in (LEGAL_VALID, LEGAL_INVALID)


def _registry():
    return CFG.get("legal_label", {}) or {}


def registry_approved():
    """True chỉ khi PM/pháp lý đã phê duyệt handbook_version cụ thể trong config."""
    reg = _registry()
    return bool(reg.get("approved") is True and reg.get("handbook_version"))


def handbook_version():
    return _registry().get("handbook_version")


def _mapping_state():
    """Vì sao bảng legal_label.label_mapping chưa dùng được. Thiếu khối = bảng rỗng chưa phê duyệt."""
    block = _registry().get("label_mapping", {"version": None, "approved": False, "map": {}})
    if not (isinstance(block, dict) and set(block) == {"version", "approved", "map"}
            and (block["version"] is None or isinstance(block["version"], str))
            and isinstance(block["approved"], bool) and isinstance(block["map"], dict)
            and all(k in CFG["labels"] and isinstance(v, str) and v in VALID_LABELS
                    for k, v in block["map"].items())):
        return "mapping_malformed"
    if not block["map"]:
        return "mapping_not_specified_by_handbook"
    if not block["approved"]:
        return "mapping_not_approved"
    # Kích hoạt một bảng ánh xạ là quyết định pháp lý, thuộc gói việc khác.
    return "mapping_activation_not_implemented"


def assign_legal_label(morphological_label, provenance="morphological_label"):
    """Gán legal_label cho một phiếu.

    LUÔN trả LEGAL_UNRESOLVED, bất kể morphological_label và cấu hình là gì: không suy luận pháp lý từ
    nhãn hình thái, và nội dung ánh xạ (BA v15 §14 item 4) chưa được kích hoạt. provenance ghi lý do.
    """
    approved = registry_approved()
    reason = _mapping_state() if approved else "policy_not_approved"
    return LegalLabelAssignment(LEGAL_UNRESOLVED, handbook_version(), approved, f"{provenance}:{reason}")


def require_resolved_for_decision(assignment: LegalLabelAssignment):
    """Cổng chặn: KHÔNG được dùng legal_label UNRESOLVED/chưa phê duyệt để điều khiển quyết
    định cuối cùng (vd tự động công nhận/loại phiếu). Gọi hàm này trước bất kỳ hành động
    chung cuộc nào dựa trên legal_label; nếu raise, hành động phải rơi về REVIEW_REQUIRED."""
    if not (assignment.handbook_approved is True and assignment.label_resolved):
        raise LegalLabelNotApprovedError(
            "legal_label chưa được phê duyệt/còn UNRESOLVED; không được dùng để quyết định cuối cùng"
        )
    return assignment
