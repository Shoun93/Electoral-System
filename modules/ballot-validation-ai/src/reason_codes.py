"""BR-07 reason-code detectors + standard result schema — WP-03.

Phạm vi hiện tại (EXECUTION ORDER §6): chỉ cài đặt detector KHÁCH QUAN, có thể tính toán
được mà KHÔNG cần diễn giải pháp lý: R10 (chất lượng ảnh) và R03 (đếm ô được đánh dấu so
với max_candidates cấu hình). R04-R08 là khung giao diện (interface) cho CV/luật tương lai,
R09 là chỉ-kích-hoạt-thủ-công, chưa cài đặt (xem RULE_STATUS, RULE_OWNER), R01/R02 ngoài phạm vi
(Document Validation Module, cần ảnh/khuôn mẫu đầy đủ trang, BA v15 xác nhận chưa có).

Mọi ngưỡng đều lấy từ config (configs/config.yaml, mục reason_codes), KHÔNG hard-code, và
được đánh dấu UNAPPROVED cho tới khi PM/pháp lý duyệt (registry_approved()-tương tự ở
legal_label.py). Thiếu ngưỡng -> REVIEW_REQUIRED/disabled, không phải lỗi (safe fallback).
"""
import datetime as _dt
from dataclasses import dataclass, field

import numpy as np

from config import CFG

REVIEW_REQUIRED = "REVIEW_REQUIRED"
PASS = "PASS"
FLAGGED = "FLAGGED"

RULE_VERSION = "reason_codes_v2"  # tăng khi thay đổi công thức/ngưỡng mặc định/output

# Nguồn duy nhất cho trạng thái cài đặt của từng luật.
RULE_STATUS = {
    "R03": "IMPLEMENTED_PENDING_VERIFICATION",
    "R04": "NOT_IMPLEMENTED",
    "R05": "NOT_IMPLEMENTED",
    "R06": "NOT_IMPLEMENTED",
    "R07": "NOT_IMPLEMENTED",
    "R08": "NOT_IMPLEMENTED",
    "R09": "NOT_IMPLEMENTED",
    "R10": "IMPLEMENTED_PENDING_VERIFICATION",
}
RULE_OWNER = {"R09": "UNRESOLVED"}  # [CẦN PM XÁC NHẬN]


@dataclass
class DetectionResult:
    """Standard result schema (EXECUTION ORDER §6)."""
    ballot_ref: str
    reason_code: str              # "R03", "R10", ...
    detection_method: str         # "rule", "not_implemented", "manual_trigger", ... (CV/legal_label khi dùng)
    confidence: float | None      # None nếu luật nhị phân không có xác suất
    evidence_ref: str             # vd đường dẫn ảnh/feature đã lưu, để tái lập
    review_status: str            # PASS | FLAGGED | REVIEW_REQUIRED
    rule_version: str
    created_at: str
    decision_actor: str = "system:reason_codes"
    detail: dict = field(default_factory=dict)
    implementation_status: str = "NOT_IMPLEMENTED"  # mặc định an toàn


def _now_iso():
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def _reason_cfg():
    return CFG.get("reason_codes", {}) or {}


def _threshold(value):
    # bool là lớp con của int nên sẽ lọt vào phép so sánh như 0/1: coi như thiếu ngưỡng.
    return None if isinstance(value, bool) else value


# --- R10: chất lượng ảnh --------------------------------------------------
# Các chỉ số khách quan, không cần diễn giải pháp lý: độ mờ (Laplacian variance), độ sáng
# trung bình, độ tương phản (std). Ngưỡng UNAPPROVED mặc định -> REVIEW_REQUIRED cho mọi ảnh
# (an toàn), không tự ý coi là PASS khi chưa có ngưỡng được duyệt.
def r10_image_quality(ballot_ref, gray_u8, evidence_ref=""):
    """gray_u8: ảnh xám uint8, shape (H, W)."""
    import cv2

    arr = np.asarray(gray_u8)
    if arr.ndim != 2 or arr.dtype != np.uint8:
        raise ValueError("gray_u8 phải là ảnh xám uint8 2 chiều")
    cfg = _reason_cfg().get("r10", {})
    blur_var = float(cv2.Laplacian(arr, cv2.CV_64F).var())
    brightness = float(arr.mean())
    contrast = float(arr.std())
    metrics = {"blur_variance": round(blur_var, 2), "brightness": round(brightness, 2),
               "contrast": round(contrast, 2)}

    approved = cfg.get("approved") is True
    min_blur = _threshold(cfg.get("min_blur_variance"))
    brightness_range = _threshold(cfg.get("brightness_range"))  # [lo, hi]
    if isinstance(brightness_range, (list, tuple)) and any(isinstance(v, bool) for v in brightness_range):
        brightness_range = None
    min_contrast = _threshold(cfg.get("min_contrast"))

    if not approved or min_blur is None or brightness_range is None or min_contrast is None:
        status = REVIEW_REQUIRED
        detail = {**metrics, "status_reason": "UNAPPROVED_OR_MISSING_THRESHOLD"}
    else:
        lo, hi = brightness_range
        ok = blur_var >= min_blur and lo <= brightness <= hi and contrast >= min_contrast
        status = PASS if ok else FLAGGED
        detail = metrics

    return DetectionResult(
        ballot_ref=ballot_ref, reason_code="R10", detection_method="rule",
        confidence=None, evidence_ref=evidence_ref, review_status=status,
        rule_version=RULE_VERSION, created_at=_now_iso(), detail=detail,
        implementation_status=RULE_STATUS["R10"],
    )


# --- R03: số ô được đánh dấu vượt max_candidates (gạch thừa) --------------
# p_marks: xác suất mỗi ô được đánh dấu (đã có sẵn trong pipeline, xem main.py hybrid_features).
# "Được đánh dấu" = p_marks[i] >= mark_threshold (ngưỡng nhị phân hóa xác suất thành quyết
# định ô có dấu hay không — khác với ngưỡng pháp lý/legal_label).
def r03_overvote(ballot_ref, p_marks, evidence_ref=""):
    arr = np.asarray(p_marks, dtype=float)
    if arr.ndim != 1 or not np.isfinite(arr).all() or ((arr < 0) | (arr > 1)).any():
        raise ValueError("p_marks phải là mảng 1 chiều xác suất hữu hạn trong [0,1]")
    cfg = _reason_cfg().get("r03", {})
    approved = cfg.get("approved") is True
    mark_threshold = _threshold(cfg.get("mark_threshold"))
    max_candidates = _threshold(cfg.get("max_candidates"))
    marked_count = None
    if mark_threshold is not None:
        marked_count = int((arr >= mark_threshold).sum())

    if not approved or max_candidates is None or mark_threshold is None:
        status = REVIEW_REQUIRED
        detail = {"marked_count": marked_count, "status_reason": "UNAPPROVED_OR_MISSING_THRESHOLD"}
    else:
        status = FLAGGED if marked_count > max_candidates else PASS
        detail = {"marked_count": marked_count, "max_candidates": max_candidates,
                  "mark_threshold": mark_threshold}

    return DetectionResult(
        ballot_ref=ballot_ref, reason_code="R03", detection_method="rule",
        confidence=None, evidence_ref=evidence_ref,
        review_status=status, rule_version=RULE_VERSION, created_at=_now_iso(), detail=detail,
        implementation_status=RULE_STATUS["R03"],
    )


# --- R04-R08: khung giao diện (chưa cài đặt luật, cần thiết kế CV riêng) --
# Mỗi hàm trả REVIEW_REQUIRED tường minh, không fabricate một kết quả tự động mà PM
# chưa duyệt thiết kế. Giữ cùng result schema để pipeline/audit xử lý đồng nhất.
def _not_yet_designed(ballot_ref, reason_code, evidence_ref=""):
    return DetectionResult(
        ballot_ref=ballot_ref, reason_code=reason_code, detection_method="not_implemented",
        confidence=None, evidence_ref=evidence_ref, review_status=REVIEW_REQUIRED,
        rule_version=RULE_VERSION, created_at=_now_iso(),
        detail={"status_reason": "DETECTOR_NOT_YET_DESIGNED_PM_CV_INPUT_REQUIRED"},
        implementation_status=RULE_STATUS[reason_code],
    )


def r04_stub(ballot_ref, evidence_ref=""):
    return _not_yet_designed(ballot_ref, "R04", evidence_ref)


def r05_stub(ballot_ref, evidence_ref=""):
    return _not_yet_designed(ballot_ref, "R05", evidence_ref)


def r06_stub(ballot_ref, evidence_ref=""):
    return _not_yet_designed(ballot_ref, "R06", evidence_ref)


def r07_stub(ballot_ref, evidence_ref=""):
    return _not_yet_designed(ballot_ref, "R07", evidence_ref)


def r08_stub(ballot_ref, evidence_ref=""):
    return _not_yet_designed(ballot_ref, "R08", evidence_ref)


# --- Kết quả của mọi luật cho một phiếu (main.py ghi vào detections.jsonl) ----
def ballot_detections(gray_u8, p_marks):
    """R03, R04-R08, R10 theo đúng thứ tự này; R09 không có detector. gray_u8 = None khi không đọc được ảnh.

    ballot_ref để trống: kết quả của pipeline không được nối được với phiếu."""
    stubs = (r04_stub, r05_stub, r06_stub, r07_stub, r08_stub)
    if gray_u8 is None:
        r10 = DetectionResult(
            ballot_ref="", reason_code="R10", detection_method="rule", confidence=None, evidence_ref="",
            review_status=REVIEW_REQUIRED, rule_version=RULE_VERSION, created_at=_now_iso(),
            detail={"status_reason": "IMAGE_UNREADABLE"}, implementation_status=RULE_STATUS["R10"])
    else:
        r10 = r10_image_quality("", gray_u8)
    return [r03_overvote("", p_marks), *(stub("") for stub in stubs), r10]
