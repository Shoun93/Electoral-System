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
    approved: bool
    provenance: str  # vd: "morphological_label:valid", "rule:R09", "manual_review"


def _registry():
    return CFG.get("legal_label", {}) or {}


def registry_approved():
    """True chỉ khi PM/pháp lý đã phê duyệt handbook_version cụ thể trong config."""
    reg = _registry()
    return bool(reg.get("approved") is True and reg.get("handbook_version"))


def handbook_version():
    return _registry().get("handbook_version")


def assign_legal_label(morphological_label, provenance="morphological_label"):
    """Gán legal_label cho một phiếu.

    An toàn theo mặc định: nếu chưa phê duyệt handbook, LUÔN trả LEGAL_UNRESOLVED, bất kể
    morphological_label là gì — không suy luận pháp lý từ nhãn hình thái khi chưa có căn cứ.
    """
    if not registry_approved():
        return LegalLabelAssignment(LEGAL_UNRESOLVED, handbook_version(), False,
                                     provenance + ":policy_not_approved")
    # Hạ tầng đã sẵn sàng để ánh xạ, nhưng NỘI DUNG ánh xạ (label hình thái nào -> legal_label
    # nào) là quyết định pháp lý, chưa được PM cung cấp trong phạm vi Phase 1 (BA v15 §14 item 4).
    # Vì vậy vẫn trả UNRESOLVED có chú thích rõ, không tự suy diễn ánh xạ.
    return LegalLabelAssignment(LEGAL_UNRESOLVED, handbook_version(), False,
                                 provenance + ":mapping_not_specified_by_handbook")


def require_resolved_for_decision(assignment: LegalLabelAssignment):
    """Cổng chặn: KHÔNG được dùng legal_label UNRESOLVED/chưa phê duyệt để điều khiển quyết
    định cuối cùng (vd tự động công nhận/loại phiếu). Gọi hàm này trước bất kỳ hành động
    chung cuộc nào dựa trên legal_label; nếu raise, hành động phải rơi về REVIEW_REQUIRED."""
    if not assignment.approved or assignment.legal_label == LEGAL_UNRESOLVED:
        raise LegalLabelNotApprovedError(
            "legal_label chưa được phê duyệt/còn UNRESOLVED; không được dùng để quyết định cuối cùng"
        )
    return assignment
