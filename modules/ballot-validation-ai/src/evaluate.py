"""
ĐÁNH GIÁ: báo cáo 5 lớp nhãn kỹ thuật + ma trận nhầm lẫn.
Không gộp các nhãn thành hai nhóm: định nghĩa INVALID chưa được PM phê duyệt, BLANK là trạng thái riêng.
"""
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from config import CFG

VALID_IDX = CFG["labels"].index("valid")   # vị trí của "valid" trong CFG["labels"]


def summarize(name, y_true, y_pred):
    labels = CFG["labels"]
    K = len(labels)
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    cm = confusion_matrix(y_true, y_pred, labels=range(K))

    print(f"\n===== {name} =====")
    print(classification_report(y_true, y_pred, labels=range(K), target_names=labels, zero_division=0))
    print("Ma trận nhầm lẫn (hàng = thực tế, cột = dự đoán):")
    print(" " * 12 + " ".join(f"{l[:9]:>9s}" for l in labels))
    for i, row in enumerate(cm):
        print(f"{labels[i]:>12s}" + " ".join(f"{v:>9d}" for v in row))
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "confusion_matrix": cm.tolist(),
    }


def clopper_pearson_upper(k, n, conf=0.95):
    """
    Cận trên Clopper–Pearson MỘT PHÍA, công thức exact: beta.ppf(conf, k+1, n-k).
    Hàm DUY NHẤT trong dự án (decision.py dùng lại). n ≤ 0 → None (mẫu số bằng 0, hiển thị N/A).
    k ≥ n → 1.0.
    """
    from scipy.stats import beta
    if n <= 0:
        return None
    if k >= n:
        return 1.0
    return float(beta.ppf(conf, k + 1, n - k))


def _ratio(num, den):
    return None if den <= 0 else num / den


def blank_report(y, pred, pending, invalid_labels):
    """D-18 (1A): phiếu có nhãn kỹ thuật blank được đếm riêng, không nằm trong tập INVALID."""
    blank = CFG["labels"].index("blank")
    rows = np.asarray(y) == blank
    pred, pend = np.asarray(pred), np.asarray(pending, dtype=bool)
    auto = rows & ~pend
    counts = {"pending": rows & pend, "auto_blank": auto & (pred == blank), "auto_valid": auto & (pred == VALID_IDX),
              "auto_other": auto & (pred != blank) & (pred != VALID_IDX)}
    counts = {name: int(mask.sum()) for name, mask in counts.items()}
    n = int(rows.sum())
    return {"technical_label": "blank", "part_of_invalid_set": blank in {int(i) for i in invalid_labels}, "n": n,
            **{f"n_{name}": k for name, k in counts.items()},
            **{f"rate_{name}": None if not n else round(k / n, 4) for name, k in counts.items()}}


def stray_rule_report(has_stray, flags):
    """Flag of the stray rule against the generator's labels. Reporting only; a rate with no denominator is None."""
    truth, flag = np.asarray(has_stray, bool), np.asarray(flags, bool)
    n, n_flagged = int(truth.sum()), int((truth & flag).sum())
    m, m_flagged = int((~truth).sum()), int((~truth & flag).sum())
    def rate(k, total):
        return None if not total else round(k / total, 4)

    return {"n_with_stray": n, "n_flagged_with_stray": n_flagged, "recall": rate(n_flagged, n),
            "n_without_stray": m, "n_flagged_without_stray": m_flagged, "false_alarm": rate(m_flagged, m)}


def mark_box_report(truth, p_marks, threshold=0.5):
    """D-18 (6A): CNN dấu chỉ báo ở mức ô "có dấu"; không quy đổi ra 5 nhãn."""
    truth, marked = np.asarray(truth).astype(bool), np.asarray(p_marks) > threshold
    hit = int((truth & marked).sum())
    rounded = lambda v: None if v is None else round(float(v), 4)
    return {"level": "box", "threshold": threshold, "n_boxes": int(truth.size),
            "accuracy": rounded((truth == marked).mean()), "precision": rounded(_ratio(hit, int(marked.sum()))),
            "recall": rounded(_ratio(hit, int(truth.sum())))}


def invalid_to_valid_report(y, pred, pending, invalid_labels=None, labels=None):
    """
    Invalid → Valid Auto (BA v15 mục 3.4). KHÔNG nhầm với Selective Risk.
      N_inv_to_valid = #(phiếu không hợp lệ, AUTO_ACCEPT, pred = valid)
      R1 = N_inv_to_valid / N_invalid        (mẫu số: tổng phiếu không hợp lệ)
      R2 = N_inv_to_valid / N_AUTO_ACCEPT    (mẫu số: tổng phiếu tự động chấp nhận)
    invalid_labels phải được PM phê duyệt; thiếu thì trả trạng thái BLOCKED, không suy diễn.
    Nhãn hiện có là nhãn hình thái, KHÔNG phải legal_label: kết quả chỉ để mô tả.
    Nhãn loại trừ lẫn nhau nên Σ_k accept_k = N_inv_to_valid → Σ R2_k = R2.
    Tổng R1 KHÔNG được tính bằng Σ R1_k (mẫu số khác nhau).
    """
    if invalid_labels is None:
        return {"status": "BLOCKED_POLICY_NOT_APPROVED"}
    labels = labels or CFG["labels"]
    invalid = sorted({int(i) for i in invalid_labels})
    if not invalid or VALID_IDX in invalid or invalid[0] < 0 or invalid[-1] >= len(labels):
        raise ValueError("invalid_labels phải khác rỗng, trong phạm vi và không chứa valid")
    y, pred, pend = np.asarray(y), np.asarray(pred), np.asarray(pending, dtype=bool)
    accept = (~pend) & (pred == VALID_IDX)
    inv = np.isin(y, invalid)
    n_inv, n_acc = int(inv.sum()), int(accept.sum())
    k = int((inv & accept).sum())
    per = {}
    for idx in invalid:
        m = y == idx
        n_k, ka = int(m.sum()), int((m & accept).sum())
        per[labels[idx]] = {"n": n_k, "auto_accept": ka,
                            "R1": _ratio(ka, n_k), "CP_upper_R1": clopper_pearson_upper(ka, n_k),
                            "R2": _ratio(ka, n_acc), "CP_upper_R2": clopper_pearson_upper(ka, n_acc)}
    return {"status": "DESCRIPTIVE_MORPHOLOGY_LABELS",
            "N_inv_to_valid": k, "N_invalid": n_inv, "N_AUTO_ACCEPT": n_acc,
            "R1": _ratio(k, n_inv), "CP_upper_R1": clopper_pearson_upper(k, n_inv),
            "R2": _ratio(k, n_acc), "CP_upper_R2": clopper_pearson_upper(k, n_acc),
            "sum_by_label_equals_total": sum(v["auto_accept"] for v in per.values()) == k,
            "by_label": per}
