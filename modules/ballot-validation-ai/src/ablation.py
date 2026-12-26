"""
Báo cáo so sánh các bộ phân loại (c45_manual, mark_cnn, hybrid, ballot_cnn, baseline; tên nào cũng được).

Hàm thuần trên mảng nhãn: không mô hình, không huấn luyện, không đọc ảnh phiếu. Chỉ dùng cho dữ liệu giả lập;
người gọi chịu trách nhiệm về nguồn mảng. mark_cnn tự nó không có đầu ra 5 lớp: module này không đặt ra quy
tắc nào, người gọi phải đưa nhãn sinh từ một quy tắc đã được viết ra.

    python src/ablation.py input.npz out_dir     # out_dir ngoài git work tree, không ghi đè

input.npz: y_true, groups, partition_role, pred_<tên>, tùy chọn pending_<tên> (bool) và reference (tên).
"""
import argparse
import contextlib
import hashlib
import json
import os
import platform

import numpy as np

import secrets_store as sec
from config import CFG
from decision import _check_group_ids
from evaluate import clopper_pearson_upper
from manifest import file_sha256, lib_versions
from privacy import EVALUATION_LABEL

NOT_COMPUTED = "NOT_COMPUTED_NO_APPROVED_ESTIMAND"
MACRO_F1_RULE = "macro F1: mean over the labels present in y_true or the predictions, in each sample and draw"
ESTIMAND_KEYS = {"name", "error_rows", "denominator_rows", "level", "approval_source"}


def _rows(name, values, n, kind):
    arr = np.asarray(values)
    ok = arr.dtype == bool if kind is bool else np.issubdtype(arr.dtype, np.integer)
    if arr.shape != (n,) or not ok:
        raise ValueError(f"{name} must be a 1-D {kind.__name__} array with {n} rows")
    return arr


def _hash(array):
    return hashlib.sha256(json.dumps(np.asarray(array).tolist()).encode("utf-8")).hexdigest()


def _div(num, den):
    """NaN khi mẫu số bằng 0."""
    return np.divide(num, den, out=np.full(np.shape(num), np.nan), where=np.asarray(den) > 0)


def _metrics(cm):
    """cm (..., K, K), hàng = thực tế. Lớp không có ở cả hai phía bị bỏ khỏi macro F1, như evaluate.summarize."""
    tp = np.diagonal(cm, axis1=-2, axis2=-1)
    true, pred = cm.sum(-1), cm.sum(-2)
    return {"accuracy": _div(tp.sum(-1), true.sum(-1)),
            "macro_f1": np.nanmean(_div(2 * tp, true + pred), axis=-1),
            "recall": _div(tp, true)}


def _selective(totals):
    n, n_auto, wrong = np.moveaxis(totals, -1, 0)
    return {"coverage": _div(n_auto, n), "selective_risk": _div(wrong, n_auto)}


def _summary(value, draws, level):
    """Giá trị điểm và khoảng percentile; lần rút không xác định được (NaN) bị bỏ và được đếm."""
    defined = draws[~np.isnan(draws)]
    if np.isnan(value) or not len(defined):
        return {"value": None, "interval": None, "undefined_draws": int(len(draws) - len(defined))}
    tail = 50 * (1 - level)
    return {"value": float(value), "interval": np.percentile(defined, [tail, 100 - tail]).tolist(),
            "undefined_draws": int(len(draws) - len(defined))}


def _bound(name, estimand, n):
    if estimand is None or name not in estimand["error_rows"]:
        return NOT_COMPUTED
    error = _rows("error_rows", estimand["error_rows"][name], n, bool)
    denom = _rows("denominator_rows", estimand["denominator_rows"].get(name), n, bool)
    if (error & ~denom).any():
        raise ValueError("every error row must be part of the denominator")
    k, total = int(error.sum()), int(denom.sum())
    return {"estimand": estimand["name"], "approval_source": estimand["approval_source"], "level": estimand["level"],
            "errors": k, "denominator": total, "error_rows_sha256": _hash(error),
            "denominator_rows_sha256": _hash(denom),
            "upper_one_sided": clopper_pearson_upper(k, total, estimand["level"]),
            "assumption": "Clopper–Pearson assumes independent rows; several rows of one group are not independent."}


def compare(y_true, groups, predictions, role, pending=None, reference=None, estimand=None,
            n_boot=2000, level=0.95, seed=42):
    """Số liệu của từng bộ phân loại, khoảng percentile bootstrap THEO NHÓM và chênh lệch ghép cặp so với reference.

    estimand (chỉ khi đã được phê duyệt): {name, approval_source, level, error_rows: {tên: mảng bool},
    denominator_rows: {tên: mảng bool}}. Module không tự đặt ước lượng hay ngưỡng đích.
    """
    labels, K = CFG["labels"], len(CFG["labels"])
    y = np.asarray(y_true)
    n = len(y) if y.ndim == 1 else 0
    y = _rows("y_true", y, n, int)
    groups = np.asarray(groups, object)
    if groups.shape != (n,) or not n:
        raise ValueError("groups must match y_true and be non-empty")
    _check_group_ids(groups)
    ids, group_of = np.unique(groups.astype(str), return_inverse=True)
    pending = pending or {}
    if len(ids) < 2:
        raise ValueError("a bootstrap over groups needs at least 2 groups")
    if not predictions or set(pending) - set(predictions) or (reference is not None and reference not in predictions):
        raise ValueError("need predictions; pending and reference must name one of them")
    if not isinstance(role, str) or not role.strip():
        raise ValueError("the role of the partition is required")
    if not 0 < level < 1 or not isinstance(n_boot, int) or n_boot < 1:
        raise ValueError("level must be in (0, 1) and n_boot a positive integer")
    if estimand is not None:
        if set(estimand) != ESTIMAND_KEYS or not 0 < estimand["level"] < 1 \
                or not all(str(estimand[k] or "").strip() for k in ("name", "approval_source")) \
                or set(estimand["error_rows"]) - set(predictions):
            raise ValueError(f"estimand must have exactly {sorted(ESTIMAND_KEYS)} and name known predictions")
    if (y < 0).any() or (y >= K).any():
        raise ValueError("labels must be class indices")

    # ponytail: ma trận (n_boot, số nhóm), khoảng 500 MB ở 10 000 nhóm và 2000 lần rút; lớn hơn thì chia khối.
    rng = np.random.default_rng(seed)
    drawn = rng.integers(len(ids), size=(n_boot, len(ids)))
    times = np.stack([np.bincount(row, minlength=len(ids)) for row in drawn])      # (B, G)

    def resample(per_row):
        """Cộng theo nhóm, rồi trả về (tổng trên mẫu gốc, tổng của từng lần rút)."""
        per_group = np.zeros((len(ids),) + per_row.shape[1:])
        np.add.at(per_group, group_of, per_row)
        return per_group.sum(0), np.tensordot(times, per_group, axes=1)

    models, scores = {}, {}
    hashes = {"y_true": _hash(y), "groups": _hash(groups.astype(str))}
    for name in sorted(predictions):
        pred = _rows(name, predictions[name], n, int)
        if (pred < 0).any() or (pred >= K).any():
            raise ValueError("labels must be class indices")
        onehot = np.zeros((n, K, K))
        onehot[np.arange(n), y, pred] = 1
        cm, boot_cm = resample(onehot)
        point, boot = _metrics(cm), _metrics(boot_cm)
        scores[name] = point, boot
        hashes[f"pred_{name}"] = _hash(pred)
        models[name] = {
            **{m: _summary(point[m], boot[m], level) for m in ("accuracy", "macro_f1")},
            "recall": {label: _summary(point["recall"][i], boot["recall"][:, i], level)
                       for i, label in enumerate(labels)},
            "confusion_matrix": cm.astype(int).tolist(),
            "clopper_pearson": _bound(name, estimand, n)}
        if name in pending:
            flags = _rows(f"pending_{name}", pending[name], n, bool)
            hashes[f"pending_{name}"] = _hash(flags)
            total, boot_total = resample(np.stack([np.ones(n), ~flags, ~flags & (pred != y)], axis=1).astype(float))
            point, boot = _selective(total), _selective(boot_total)
            models[name]["selective"] = {"n_pending": int(flags.sum()),
                                         **{m: _summary(point[m], boot[m], level) for m in point}}

    differences = {}
    for name in models:
        if reference is None or name == reference:
            continue
        (point, boot), (base, base_boot) = scores[name], scores[reference]
        differences[name] = {m: _summary(point[m] - base[m], boot[m] - base_boot[m], level)
                             for m in ("accuracy", "macro_f1")}
        differences[name]["recall"] = {
            label: _summary(point["recall"][i] - base["recall"][i], boot["recall"][:, i] - base_boot["recall"][:, i],
                            level) for i, label in enumerate(labels)}
    return {"evaluation_label": EVALUATION_LABEL, "partition_role": role,
            "use": "descriptive only, not for selection" if "test" in role.casefold() else "descriptive",
            "bootstrap": {"unit": "group", "method": "percentile", "seed": seed, "draws": n_boot, "level": level},
            "macro_f1_rule": MACRO_F1_RULE, "n_rows": n, "n_groups": len(ids), "labels": labels, "reference": reference,
            "models": models, "differences": differences, "input_sha256": hashes,
            "versions": {"python": platform.python_version(), **lib_versions(["numpy", "scipy"])}}


def _cell(metric):
    if metric["value"] is None:
        return "N/A"
    low, high = metric["interval"]
    return f"{metric['value']:.4f} [{low:.4f}, {high:.4f}]"


def _line(text):
    """Tên và vai trò do người gọi đặt: không được tạo thêm dòng."""
    return " ".join(str(text).splitlines())


def markdown(report):
    labels = report["labels"]
    boot = report["bootstrap"]
    caption = f"*{report['evaluation_label']} — partition: {_line(report['partition_role'])}*"
    lines = [f"# Comparison report: {report['evaluation_label']}", "",
             f"Partition: {_line(report['partition_role'])} ({report['use']}). Rows: {report['n_rows']}, "
             f"groups: {report['n_groups']}. Intervals: {boot['level']} percentile, bootstrap over groups, "
             f"{boot['draws']} draws, seed {boot['seed']}.", "", report["macro_f1_rule"] + "."]

    def table(title, header, rows):
        safe = [[_line(c).replace("|", "\\|") for c in row] for row in [header] + rows]
        lines.extend(["", f"## {_line(title)}", "", caption, "", "| " + " | ".join(safe[0]) + " |",
                      "|---" * len(header) + "|"] + ["| " + " | ".join(row) + " |" for row in safe[1:]])

    models = report["models"]
    table("Overall", ["model", "accuracy", "macro F1"],
          [[n, _cell(m["accuracy"]), _cell(m["macro_f1"])] for n, m in models.items()])
    table("Recall per label", ["model"] + labels,
          [[n] + [_cell(m["recall"][label]) for label in labels] for n, m in models.items()])
    for name, model in models.items():
        table(f"Confusion matrix: {name} (rows = true)", ["true / predicted"] + labels,
              [[label] + row for label, row in zip(labels, model["confusion_matrix"])])
    selective = [[n, m["selective"]["n_pending"], _cell(m["selective"]["coverage"]),
                  _cell(m["selective"]["selective_risk"])] for n, m in models.items() if "selective" in m]
    if selective:
        table("Pending review", ["model", "pending rows", "coverage", "selective risk"], selective)
    if report["differences"]:
        table(f"Paired difference: model minus {report['reference']}", ["model", "accuracy", "macro F1"] + labels,
              [[n, _cell(d["accuracy"]), _cell(d["macro_f1"])] + [_cell(d["recall"][label]) for label in labels]
               for n, d in report["differences"].items()])
    table("One-sided Clopper–Pearson upper bound", ["model", "estimand", "errors / denominator", "level", "bound",
                                                    "approval"],
          [[n, b["estimand"], f"{b['errors']} / {b['denominator']}", b["level"],
            "N/A" if b["upper_one_sided"] is None else f"{b['upper_one_sided']:.4f}", b["approval_source"]]
           if isinstance(b, dict) else [n, b, "", "", "", ""]
           for n, b in ((n, m["clopper_pearson"]) for n, m in models.items())])
    if any(isinstance(m["clopper_pearson"], dict) for m in models.values()):
        lines.extend(["", "The bound assumes independent rows; several rows of one group are not independent."])
    return "\n".join(lines) + "\n"


def write(report, out_dir):
    """report.json và report.md, quyền 0600, không ghi đè."""
    out_dir = sec.ensure_private_dir(sec.assert_outside_git_worktree(out_dir))
    files = {"report.json": json.dumps(report, sort_keys=True, ensure_ascii=False, indent=1),
             "report.md": markdown(report)}
    paths = [os.path.join(out_dir, name) for name in files]
    if any(os.path.lexists(path) for path in paths):
        raise FileExistsError(f"report already exists in {out_dir}")
    written = []
    try:
        for path, text in zip(paths, files.values()):
            written.append((path, text.encode("utf-8")))
            sec._atomic_write_restricted(*written[-1])
    except BaseException as error:           # một nửa cặp file sẽ chặn lần chạy lại
        if isinstance(error, FileExistsError):
            written.pop()                    # file của người khác, không xóa
        for path, data in written:            # chỉ xóa file chứa đúng và đủ các byte lần gọi này ghi
            with contextlib.suppress(FileNotFoundError):
                with open(path, "rb") as f:
                    ours = f.read() == data
                if ours:
                    os.unlink(path)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description="Comparison report from label arrays")
    parser.add_argument("input")
    parser.add_argument("out_dir")
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--level", type=float, default=0.95)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    with np.load(args.input, allow_pickle=False) as data:
        unknown = [k for k in data.files if k not in ("y_true", "groups", "partition_role", "reference")
                   and not k.startswith(("pred_", "pending_"))]
        missing = [k for k in ("y_true", "groups", "partition_role") if k not in data.files]
        if unknown or missing:
            raise ValueError(f"unknown arrays {unknown}, missing arrays {missing}")
        named = lambda prefix: {k[len(prefix):]: data[k] for k in data.files if k.startswith(prefix)}
        report = compare(data["y_true"], data["groups"], named("pred_"), str(data["partition_role"]),
                         pending=named("pending_"),
                         reference=str(data["reference"]) if "reference" in data.files else None,
                         n_boot=args.n_boot, level=args.level, seed=args.seed)
    report["input_sha256"]["file"] = file_sha256(args.input)
    write(report, args.out_dir)


if __name__ == "__main__":
    main()
