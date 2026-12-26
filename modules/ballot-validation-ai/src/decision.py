"""Selective-decision metrics with explicit business-policy gates.

No class is implicitly treated as INVALID. No threshold is selected until the
PM-approved policy and the separate OOF authorization are present in config.
"""
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

from c45 import C45Classifier
from config import CFG
from evaluate import VALID_IDX, clopper_pearson_upper
from feature_c45 import hybrid_features


SELECTION_ONLY = "used for selection, not an estimate"
# D-18 (2A): NFR-10 so với screening recall (máy phát hiện HOẶC chuyển duyệt). Automatic recall chỉ để báo, không có mục tiêu.
NFR10_METRIC = "invalid_interception_rate"


class PolicyNotApprovedError(RuntimeError):
    """Raised when code is asked to make a selection under unresolved policy."""


def _as_1d(name, values, dtype=None):
    arr = np.asarray(values, dtype=dtype)
    if arr.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional")
    return arr


def confidences(p_marks, proba):
    p_marks = np.asarray(p_marks, dtype=float)
    proba = np.asarray(proba, dtype=float)
    if p_marks.ndim != 2 or proba.ndim != 2 or len(p_marks) != len(proba):
        raise ValueError("p_marks and proba must be 2-D arrays with equal row counts")
    if not np.isfinite(p_marks).all() or not np.isfinite(proba).all():
        raise ValueError("probabilities must be finite")
    if ((p_marks < 0) | (p_marks > 1)).any() or ((proba < 0) | (proba > 1)).any():
        raise ValueError("probabilities must be in [0, 1]")
    if not np.allclose(proba.sum(axis=1), 1.0, atol=1e-5):
        raise ValueError("each class-probability row must sum to 1")
    return np.maximum(p_marks, 1.0 - p_marks).min(axis=1), proba.max(axis=1)


def is_pending(conf_cnn, conf_c45, tau_cnn, tau_c45, leaf_n=None, leaf_min_n=0, extra=None):
    cc = _as_1d("conf_cnn", conf_cnn, float)
    cd = _as_1d("conf_c45", conf_c45, float)
    if len(cc) != len(cd) or not np.isfinite(cc).all() or not np.isfinite(cd).all():
        raise ValueError("confidence arrays must be finite and have equal length")
    if not (0 <= tau_cnn <= 1 and 0 <= tau_c45 <= 1):
        raise ValueError("thresholds must be in [0, 1]")
    pending = (cc < tau_cnn) | (cd < tau_c45)
    if leaf_n is not None:
        leaves = _as_1d("leaf_n", leaf_n, int)
        if len(leaves) != len(cc) or (leaves < 0).any():
            raise ValueError("leaf_n must be non-negative and match confidence length")
        if leaf_min_n < 0:
            raise ValueError("leaf_min_n must be non-negative")
        pending |= leaves < leaf_min_n
    if extra is not None:                       # cờ bổ sung, ví dụ bộ phát hiện dấu ngoài ô
        flags = _as_1d("extra", extra, bool)
        if len(flags) != len(cc):
            raise ValueError("extra must match confidence length")
        pending |= flags
    return pending


def review_by_mark_count(pred, p_marks):
    """Cờ PENDING_REVIEW cho phiếu có nhãn kỹ thuật valid nhưng số ô có dấu (p > 0.5) ít hơn 1 hoặc nhiều hơn 3.

    [Legal confirmation needed]: hai số 1 và 3 chưa được phê duyệt (A-008), không phải kết luận pháp lý.
    Cờ chỉ được OR vào quyết định chờ duyệt: chuyển phiếu sang PENDING_REVIEW, không bao giờ đưa ra khỏi đó.
    """
    count = (np.asarray(p_marks) > 0.5).sum(axis=1)
    return (np.asarray(pred) == VALID_IDX) & ((count < 1) | (count > 3))


def screening_report(y, pred, pending, invalid_labels=None, valid_label=VALID_IDX):
    """Report descriptive selective metrics.

    invalid_labels must be an explicit PM-approved iterable of class indices.
    PENDING_REVIEW is reported as referral, never counted as automatic detection.
    """
    y = _as_1d("y", y)
    pred = _as_1d("pred", pred)
    pending = _as_1d("pending", pending, bool)
    if not (len(y) == len(pred) == len(pending)):
        raise ValueError("y, pred and pending must have equal lengths")
    if len(y) == 0:
        raise ValueError("cannot calculate metrics for an empty sample")
    if not np.issubdtype(y.dtype, np.integer) or not np.issubdtype(pred.dtype, np.integer):
        raise ValueError("y and pred must contain integer class indices")

    auto = ~pending
    n_auto = int(auto.sum())
    wrong_auto = auto & (pred != y)
    result = {
        "coverage": round(float(auto.mean()), 4),
        "referral_rate": round(float(pending.mean()), 4),
        "selective_risk": round(float(wrong_auto.sum()) / n_auto, 4) if n_auto else None,
        "selective_risk_cp_upper": (round(clopper_pearson_upper(int(wrong_auto.sum()), n_auto), 4)
                                    if n_auto else None),
        "n": int(len(y)),
        "n_auto": n_auto,
        "n_pending": int(pending.sum()),
        "n_wrong_auto": int(wrong_auto.sum()),
        "selective_risk_denominator": n_auto,
        "invalid_metrics_status": "BLOCKED_POLICY_NOT_APPROVED",
    }

    if invalid_labels is not None:
        invalid_set = {int(label) for label in invalid_labels}
        if not invalid_set or valid_label in invalid_set:
            raise ValueError("invalid_labels must be non-empty and exclude valid_label")
        invalid = np.isin(y, list(invalid_set))
        n_invalid = int(invalid.sum())
        if n_invalid == 0:
            result.update({
                "invalid_metrics_status": "UNDEFINED_NO_INVALID_SAMPLES",
                "n_invalid": 0,
                "automatic_invalid_recall": None,
                "invalid_referral_rate": None,
                "invalid_interception_rate": None,
            })
        else:
            auto_invalid = invalid & auto & (pred != valid_label)
            referred_invalid = invalid & pending
            intercepted_invalid = auto_invalid | referred_invalid
            result.update({
                "invalid_metrics_status": "DESCRIPTIVE_POLICY_SCOPED",
                "n_invalid": n_invalid,
                "automatic_invalid_recall": round(float(auto_invalid.sum()) / n_invalid, 4),
                "invalid_referral_rate": round(float(referred_invalid.sum()) / n_invalid, 4),
                "invalid_interception_rate": round(float(intercepted_invalid.sum()) / n_invalid, 4),
                "invalid_denominator": n_invalid,
                "n_intercepted": int(intercepted_invalid.sum()),
                "pending_counted_as_automatic_detection": False,
            })
    return result


def _approved_acceptance_policy():
    d = CFG.get("decision", {})
    required = ("acceptance_policy_approved", "nfr10_target", "coverage_min",
                "selective_risk_max", "invalid_labels")
    if not all(key in d for key in required):
        return False
    if d["acceptance_policy_approved"] is not True:
        return False
    targets = (d["nfr10_target"], d["coverage_min"], d["selective_risk_max"])
    if any(isinstance(value, bool) or not isinstance(value, (int, float))
           or not np.isfinite(value) or not 0 <= value <= 1 for value in targets):
        return False
    invalid_labels = d["invalid_labels"]
    if not isinstance(invalid_labels, (list, tuple, set)) or not invalid_labels:
        return False
    if any(isinstance(label, bool) or not isinstance(label, int) or label < 0 or label >= len(CFG["labels"])
           for label in invalid_labels):
        return False
    if VALID_IDX in invalid_labels:
        return False
    return True


def _require_oof_authorized():
    d = CFG.get("decision", {})
    if not _approved_acceptance_policy():
        raise PolicyNotApprovedError("PM-approved label and acceptance policy is missing; threshold selection is blocked")
    if d.get("oof_selection_authorized") is not True:
        raise PolicyNotApprovedError("OOF selection requires separate explicit PM authorization")
    if d.get("nested_oof_selection_implemented") is not True:
        raise PolicyNotApprovedError("The nested_oof_selection_implemented flag is not opened; training and OOF are blocked")


def _ratios(report):
    """(screening recall, coverage, selective risk) chưa làm tròn, tính lại từ số đếm: số trong báo cáo làm tròn
    4 chữ số, nên 0.97996 đọc thành 0.98 và 0.02004 thành 0.02. Thiếu số đếm thì None."""
    def ratio(count, total):
        return report[count] / report[total] if report.get(count) is not None and report.get(total) else None

    return (ratio("n_intercepted", "invalid_denominator"), ratio("n_auto", "n"),
            ratio("n_wrong_auto", "selective_risk_denominator"))


def _violations(report):
    """(NFR-10, coverage, selective risk) có trượt mục tiêu không. Không tính được thì coi là trượt."""
    d = CFG["decision"]
    recall, coverage, risk = _ratios(report)
    return (recall is None or recall < d["nfr10_target"],
            coverage is None or coverage < d["coverage_min"],
            risk is None or risk > d["selective_risk_max"])


def limits_status(report):
    """Dòng "không đạt" (D-18b): giới hạn D-18 nào bị trượt. Chỉ cho lựa chọn trên Train, không cho Observed Test."""
    missed = [name for name, miss in zip(("screening_recall", "coverage", "selective_risk"), _violations(report))
              if miss]
    head = "KHÔNG ĐẠT: " + ", ".join(missed) if missed else "ĐẠT"
    return {"met": not missed, "missed": missed,
            "text": f"{head} (giới hạn kỹ thuật cho dữ liệu giả lập, không phải nghiệm thu)"}


def feasible(report):
    """Acceptance decision is unavailable until PM policy is approved."""
    return _approved_acceptance_policy() and not any(_violations(report))


def rank(report):
    """Do not rank configurations while policy or OOF authorization is unresolved.

    Feasible (D-18, 3A): highest coverage, then lower selective risk, then higher screening recall.
    Not feasible (D-18b, B2), always below any feasible report: fewer missed limits; then not referring every
    ballot; then screening recall counted only up to nfr10_target; then lower selective risk counted only down
    to selective_risk_max; then higher coverage. A full tie keeps the first configuration of the grid.
    """
    _require_oof_authorized()
    if feasible(report):
        return (2, report["coverage"], -report["selective_risk"], report[NFR10_METRIC])
    d = CFG["decision"]
    recall, coverage, risk = _ratios(report)
    return (0, -sum(_violations(report)), bool(report.get("n_auto")),
            -1.0 if recall is None else min(recall, d["nfr10_target"]),
            -(1.0 if risk is None else max(risk, d["selective_risk_max"])),
            -1.0 if coverage is None else coverage)


def select_tau(y, pred, conf_cnn, conf_c45, leaf_n=None, leaf_min_n=0, step=None, extra=None):
    """Select thresholds only after both policy and OOF approvals are recorded."""
    _require_oof_authorized()
    step = CFG["decision"]["tau_step"] if step is None else step
    if isinstance(step, bool) or not isinstance(step, (int, float)) or not 0 < step <= 1:
        raise ValueError("step must be in (0, 1]")
    grid_cnn = np.round(np.arange(0.5, 1.0 + 1e-9, step), 4)
    grid_c45 = np.round(np.arange(0.0, 1.0 + 1e-9, step), 4)
    best = None
    for tc in grid_cnn:
        for td in grid_c45:
            pending = is_pending(conf_cnn, conf_c45, tc, td, leaf_n, leaf_min_n, extra)
            report = screening_report(y, pred, pending, invalid_labels=CFG["decision"]["invalid_labels"])
            if best is None or rank(report) > rank(best[2]):
                best = (tc, td, report)
    tc, td, report = best
    ok = feasible(report)
    return {"tau_cnn": float(tc), "tau_c45": float(td), "leaf_min_n": int(leaf_min_n),
            "tier": 2 if ok else 0, "target_met_oof": ok, "oof_target_met": ok, "oof": report}


def _check_group_ids(groups):
    if any(value is None or (isinstance(value, (float, np.floating)) and np.isnan(value)) or not str(value).strip()
           for value in groups):
        raise ValueError("group IDs must be non-empty")


def _check_splits(splits, groups):
    """Cách chia do người gọi đưa vào: kiểm tra toàn bộ trước lần fit đầu tiên."""
    _check_group_ids(groups)
    checked, held = [], np.zeros(len(groups), dtype=int)
    for pair in splits:
        train_idx, held_idx = (np.asarray(part) for part in pair)
        for part in (train_idx, held_idx):
            if part.ndim != 1 or not len(part) or not np.issubdtype(part.dtype, np.integer) \
                    or part.min() < 0 or part.max() >= len(groups):
                raise ValueError("splits must hold non-empty 1-D arrays of row indices")
        if set(groups[train_idx].astype(str)) & set(groups[held_idx].astype(str)):
            raise ValueError("Group leakage in the given split")
        np.add.at(held, held_idx, 1)
        checked.append((train_idx, held_idx))
    if not checked or held.max() > 1:
        raise ValueError("splits must be non-empty and hold every row at most once")
    return checked


def _validate_group_folds(y, groups, k, seed=42):
    y = _as_1d("y", y)
    # object: list lẫn NaN và chuỗi không bị đổi thành chuỗi "nan" trước khi kiểm tra
    groups = _as_1d("groups", groups, object)
    if len(y) != len(groups) or len(y) == 0:
        raise ValueError("y and groups must be non-empty and have equal length")
    _check_group_ids(groups)
    unique_groups = np.unique(groups.astype(str))
    if not isinstance(k, int) or k < 2 or len(unique_groups) < k:
        raise ValueError(f"Need at least {k} distinct groups for {k}-fold OOF; found {len(unique_groups)}")
    # Validate actual generated folds rather than assuming n_groups >= k*k.
    splitter = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=seed)
    try:
        splits = list(splitter.split(np.zeros(len(y)), y, groups.astype(str)))
    except ValueError as exc:
        raise ValueError(f"Cannot construct StratifiedGroupKFold({k}): {exc}") from exc
    coverage = np.zeros(len(y), dtype=int)
    all_classes = set(np.unique(y).tolist())
    for fold, (train_idx, held_idx) in enumerate(splits):
        if not len(train_idx) or not len(held_idx):
            raise ValueError(f"Fold {fold} has an empty partition")
        if set(groups[train_idx].astype(str)) & set(groups[held_idx].astype(str)):
            raise ValueError(f"Group leakage in fold {fold}")
        missing_train = all_classes - set(np.unique(y[train_idx]).tolist())
        if missing_train:
            raise ValueError(f"Fold {fold} training partition misses classes: {sorted(missing_train)}")
        coverage[held_idx] += 1
    if not np.all(coverage == 1):
        raise ValueError("OOF folds must predict every sample exactly once")
    return splits


def oof_c45(H, y, groups, hp, k=None, seed=42, splits=None):
    """splits (tùy chọn): các cặp (train_idx, held_idx) không trùng nhóm, thay cho k fold. Khi đó chỉ dòng held
    có giá trị; dòng khác có proba = NaN và leaf_n = -1."""
    _require_oof_authorized()
    if splits is not None and k is not None:
        raise ValueError("give either k or splits")
    k = CFG["decision"]["cv_folds"] if k is None else k
    H, y, groups = np.asarray(H), _as_1d("y", y), _as_1d("groups", groups, object)
    if H.ndim != 2 or len(H) != len(y) or len(y) != len(groups):
        raise ValueError("H, y and groups must have consistent sample dimensions")
    splits = _validate_group_folds(y, groups, k, seed=seed) if splits is None else _check_splits(splits, groups)
    proba = np.full((len(y), len(CFG["labels"])), np.nan)
    leaf_n = np.full(len(y), -1, dtype=int)          # chỉ đọc dòng held: argmax không từ chối NaN
    for fold, (tr_i, va_i) in enumerate(splits):
        if set(groups[tr_i].astype(str)) & set(groups[va_i].astype(str)):
            raise ValueError(f"Group leakage in OOF fold {fold}")
        clf = C45Classifier(max_depth=CFG["c45"]["max_depth"], min_leaf=hp["min_leaf"], cf=hp["cf"])
        clf.fit(H[tr_i], y[tr_i], class_names=CFG["labels"])
        fold_proba = clf.predict_proba(H[va_i])
        if fold_proba.shape != (len(va_i), len(CFG["labels"])):
            raise ValueError(f"Unexpected probability shape in fold {fold}")
        proba[va_i] = fold_proba
        leaf_n[va_i] = clf.leaf_size(H[va_i])
    predicted = proba[np.concatenate([va_i for _, va_i in splits])]
    if not np.isfinite(predicted).all() or not np.allclose(predicted.sum(axis=1), 1.0, atol=1e-5):
        raise ValueError("OOF predictions contain missing or invalid probabilities")
    return proba, leaf_n


def grid_search(H, y, groups, p_marks, grid=None, extra=None, seed=42):
    """Legacy flat-OOF selection is intentionally disabled.

    Reusing the same OOF predictions to tune hyperparameters/thresholds and report
    performance is selection-biased. Its search now runs only inside the outer
    training rows of nested_group_oof.
    """
    raise PolicyNotApprovedError(
        "Flat OOF grid search is disabled: use nested_group_oof and select_final."
    )


def _search_grid(H, y, groups, p_marks, grid, extra, seed, k=None):
    """Chọn min_leaf, cf, leaf_min_n và hai ngưỡng tin cậy trên OOF của đúng các dòng được đưa vào."""
    best = None
    for min_leaf in grid["grid_min_leaf"]:
        for cf in grid["grid_cf"]:
            proba, leaf_n = oof_c45(H, y, groups, {"min_leaf": min_leaf, "cf": cf}, k=k, seed=seed)
            cc, cd = confidences(p_marks, proba)
            flags = review_by_mark_count(proba.argmax(1), p_marks)
            if extra is not None:
                flags = flags | np.asarray(extra, bool)
            for leaf_min_n in grid["grid_leaf_min_n"]:
                result = select_tau(y, proba.argmax(1), cc, cd, leaf_n=leaf_n, leaf_min_n=leaf_min_n,
                                    extra=flags)
                result.update(min_leaf=min_leaf, cf=cf)
                if best is None or rank(result["oof"]) > rank(best["oof"]):
                    best = result
    if best is None:
        raise ValueError("Selection grid is empty")
    return best


def _select_over_targets(H, y, groups, p_marks, stray, has_stray, grid, recall_targets, seed, k=None):
    """Với mỗi recall mục tiêu: ngưỡng cờ dấu ngoài ô rồi _search_grid; giữ cấu hình có rank cao nhất."""
    from stray_cnn import stray_threshold           # import trễ: stray_cnn import module này

    best = None
    for target in recall_targets:
        tau_stray = stray_threshold(stray, has_stray, target)
        candidate = _search_grid(H, y, groups, p_marks, grid, stray >= tau_stray, seed, k=k)
        candidate.update(recall_target=target, tau_stray=tau_stray)
        if best is None or rank(candidate["oof"]) > rank(best["oof"]):
            best = candidate
    if best is None:
        raise ValueError("Selection grid is empty")
    return best


def select_final(H, y, groups, p_marks, stray, has_stray, seed=42):
    """The deployed configuration: the procedure of one outer fold, run once on all training rows.

    Its "oof" report chose the configuration, so it is optimistic: used for selection, not an estimate.
    The only estimate is the pooled report of nested_group_oof.
    """
    _require_oof_authorized()
    stray, has_stray = _as_1d("stray", stray, float), _as_1d("has_stray", has_stray, bool)
    best = _select_over_targets(H, y, groups, p_marks, stray, has_stray, CFG["decision"],
                                CFG["stray_cnn"]["recall_targets"], seed)
    return dict(best, use=SELECTION_ONLY)


def _checked_stage1(output, n_train, n_held):
    """(p_marks_train, p_marks_held, stray_train, stray_held): đúng số dòng, hữu hạn, trong [0, 1]."""
    output = tuple(np.asarray(a, dtype=float) for a in output)
    shapes = ((n_train, 5), (n_held, 5), (n_train,), (n_held,))          # 5 ô đánh dấu
    if len(output) != len(shapes) or any(
            a.shape != shape or not np.isfinite(a).all() or (a < 0).any() or (a > 1).any()
            for a, shape in zip(output, shapes)):
        raise ValueError(f"stage1 must return four finite probability arrays in [0, 1] with shapes {shapes}")
    return output


def nested_group_oof(F, y, groups, has_stray, stage1, k_outer=None, k_inner=None, grid=None,
                     recall_targets=None, seed=42):
    """Nested group-aware selection. Locked: needs the approved policy and all three flags.

    stage1(train_idx, held_idx) -> (p_marks_train, p_marks_held, stray_train, stray_held): inner OOF
    probabilities for the training rows, and predictions of mark and stray models trained on the training
    rows only for the held rows. The caller must use labels of train_idx only and must split the inner OOF of
    both models by groups[train_idx]; this function passes indices and can verify neither, only shapes and range.
    F are the 8 structural features (nothing learned), has_stray the stray labels per row.
    For each outer fold the stray threshold, C4.5 parameters and all thresholds come from the outer
    training rows. Labels of held rows are used only to stratify the outer split, in the class check and for
    the pooled report; no choice inside a fold reads them.

    Limits: the report estimates the selection procedure, not one final model (every outer fold may choose
    differently). Inside one outer fold C4.5 is trained on inner OOF probabilities whose models saw other
    inner folds (usual stacking); this affects the choice, not the outer estimate.
    selective_risk_cp_upper (pooled and inner_oof) assumes independent rows and one fixed model: it is not a
    valid bound here.
    """
    _require_oof_authorized()
    d = CFG["decision"]
    k_outer = d["cv_folds"] if k_outer is None else k_outer
    k_inner = d["cv_folds"] if k_inner is None else k_inner
    grid = d if grid is None else grid
    recall_targets = CFG["stray_cnn"]["recall_targets"] if recall_targets is None else recall_targets
    if not all(len(values) for values in (grid["grid_min_leaf"], grid["grid_cf"], grid["grid_leaf_min_n"],
                                          recall_targets)):
        raise ValueError("Selection grid is empty")
    F, y = np.asarray(F, dtype=float), _as_1d("y", y)
    groups, has_stray = _as_1d("groups", groups, object), _as_1d("has_stray", has_stray)
    if F.ndim != 2 or not len(F) == len(y) == len(groups) == len(has_stray):
        raise ValueError("F, y, groups and has_stray must have consistent sample dimensions")
    if not np.issubdtype(y.dtype, np.integer) or set(y.tolist()) != set(range(len(CFG["labels"]))):
        raise ValueError("y must hold integer class indices and every class")
    if not np.isin(has_stray, (0, 1)).all():
        raise ValueError("has_stray must be boolean")
    has_stray = has_stray.astype(bool)
    # Mọi fold ngoài và trong được dựng trước, để dữ liệu thiếu bị từ chối trước khi gọi stage1.
    outer = _validate_group_folds(y, groups, k_outer, seed=seed)
    for train_idx, _ in outer:
        _validate_group_folds(y[train_idx], groups[train_idx], k_inner, seed=seed)
        if not has_stray[train_idx].any():
            raise ValueError("an outer training part has no stray sample")
    pred, pending = np.full(len(y), -1, dtype=int), np.zeros(len(y), dtype=bool)
    folds = []
    for fold, (train_idx, held_idx) in enumerate(outer):
        p_train, p_held, stray_train, stray_held = _checked_stage1(
            stage1(train_idx.copy(), held_idx.copy()), len(train_idx), len(held_idx))
        H_train = hybrid_features(F[train_idx], p_train)
        H = np.empty((len(y), H_train.shape[1]))
        H[train_idx], H[held_idx] = H_train, hybrid_features(F[held_idx], p_held)
        best = _select_over_targets(H_train, y[train_idx], groups[train_idx], p_train, stray_train,
                                    has_stray[train_idx], grid, recall_targets, seed, k=k_inner)
        best.update(fold=fold, inner_oof=best.pop("oof"))
        proba, leaf_n = oof_c45(H, y, groups, {"min_leaf": best["min_leaf"], "cf": best["cf"]},
                                splits=[(train_idx, held_idx)])
        cc, cd = confidences(p_held, proba[held_idx])
        pred[held_idx] = proba[held_idx].argmax(1)
        pending[held_idx] = is_pending(
            cc, cd, best["tau_cnn"], best["tau_c45"], leaf_n=leaf_n[held_idx], leaf_min_n=best["leaf_min_n"],
            extra=(stray_held >= best["tau_stray"]) | review_by_mark_count(pred[held_idx], p_held))
        folds.append(best)
    report = screening_report(y, pred, pending, invalid_labels=d["invalid_labels"])
    report["selective_risk_cp_upper_note"] = (
        "assumes independent rows and one fixed model; rows share groups and folds use different models, "
        "so it is not a valid bound here")
    return {"pred": pred, "pending": pending, "folds": folds, "report": report, "splits": outer}
