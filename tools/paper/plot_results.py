#!/usr/bin/env python3
"""Hình cho bài báo, chỉ từ file có sẵn do người dùng đưa; không có chế độ số liệu mẫu.

    python tools/paper/plot_results.py report    report.json       --out THU_MUC_MOI [--lang vi|en]
    python tools/paper/plot_results.py history   cnn_history.json  --out THU_MUC_MOI
    python tools/paper/plot_results.py benchmark benchmark-X.json  --out THU_MUC_MOI

report.json của src/ablation.py, cnn_history.json của main.py, benchmark-*.json của bench.js.
"""
import argparse
import io
import json
import math
import os
import statistics
import sys

LABEL = "đánh giá kỹ thuật trên dữ liệu giả lập"
MARKERS = "osD^vP*X"
HATCHES = ("//", "\\\\", "xx", "..", "++", "--", "oo", "**")
TEXT = {
    "en": {"accuracy": "Accuracy", "macro_f1": "Macro F1", "matrix": "Confusion matrices", "true": "True label",
           "predicted": "Predicted label", "loss": "Mean training loss", "dead": "Share of dead units",
           "epoch": "Epoch", "history": "Ballot CNN training", "metrics": "Accuracy and macro F1 with intervals",
           "benchmark": "Ledger benchmark", "tps": "Committed transactions per second", "latency": "Latency (ms)",
           "batch": "Ballots per expected set", "raft": "Raft, one host test network", "rep": "repetition",
           "median": "median", "failed": "failed", "none": "0 committed", "in": "in {} rep.", "skipped": "sets skipped",
           "sent": "sent",
           "partition": "partition"},
    "vi": {"accuracy": "Độ chính xác", "macro_f1": "Macro F1", "matrix": "Ma trận nhầm lẫn", "true": "Nhãn thực tế",
           "predicted": "Nhãn dự đoán", "loss": "Loss huấn luyện trung bình", "dead": "Tỉ lệ đơn vị chết",
           "epoch": "Epoch", "history": "Huấn luyện CNN toàn phiếu", "metrics": "Độ chính xác và macro F1 kèm khoảng",
           "benchmark": "Benchmark sổ cái", "tps": "Giao dịch đã commit mỗi giây", "latency": "Độ trễ (ms)",
           "batch": "Số phiếu mỗi tập dự kiến", "raft": "Raft, mạng thử nghiệm trên một máy", "rep": "lần lặp",
           "median": "trung vị", "failed": "lỗi", "none": "0 commit", "in": "ở {} lần lặp", "skipped": "tập bị bỏ qua",
           "sent": "đã gửi",
           "partition": "phân vùng"},
}


def _need(condition, what):
    if not condition:
        raise ValueError(f"file refused: {what}")


def _number(value, what, low=0.0, high=math.inf):
    _need(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
          and low <= value <= high, what)


def _check_report(data):
    _need(data.get("evaluation_label") == LABEL, "evaluation_label")
    _need(isinstance(data.get("partition_role"), str) and data["partition_role"].strip(), "partition_role")
    labels, models = data.get("labels"), data.get("models")
    _need(isinstance(labels, list) and labels and isinstance(models, dict) and models, "labels, models")
    _number(data["bootstrap"]["level"], "bootstrap.level", high=1)
    for model in models.values():
        for name in ("accuracy", "macro_f1"):
            metric = model[name]
            _need(isinstance(metric["interval"], list) and len(metric["interval"]) == 2, f"{name} interval")
            for value in [metric["value"]] + metric["interval"]:
                _number(value, name, high=1)
            # Giá trị điểm được phép nằm ngoài khoảng percentile; khoảng đảo ngược thì không vẽ được.
            _need(metric["interval"][0] <= metric["interval"][1], f"{name} interval is reversed")
        matrix = model["confusion_matrix"]
        _need(len(matrix) == len(labels) and all(len(row) == len(labels) for row in matrix), "confusion_matrix")
        for value in (v for row in matrix for v in row):
            _number(value, "confusion_matrix")


def _check_history(data):
    _need(data.get("evaluation_label") == LABEL, "evaluation_label")
    _need(isinstance(data.get("partition_role"), str) and data["partition_role"].strip(), "partition_role")
    _need(isinstance(data.get("epochs"), list) and data["epochs"], "epochs")
    for row in data["epochs"]:
        _number(row["epoch"], "epoch")
        _number(row["train_loss"], "train_loss")
        _number(row["dead_unit_share"], "dead_unit_share", high=1)


def _check_benchmark(data):
    # bench.js không ghi evaluation_label; chỉ từ chối nhãn khác nếu có.
    _need(data.get("evaluation_label", LABEL) == LABEL, "evaluation_label")
    _need(data["environment"]["channel"]["consensusType"] == "etcdraft", "consensusType is not etcdraft")
    _need(isinstance(data.get("runs"), list) and data["runs"], "runs")
    for run in data["runs"]:
        _number(run["batchSize"], "batchSize", low=1)
        _number(run["repetition"], "repetition", low=1)
        _number(run["setsSkipped"], "setsSkipped")
        _need(isinstance(run.get("phases"), dict) and run["phases"], "phases")
        for phase in run["phases"].values():
            _number(phase["committed"], "committed")
            _number(phase["submitted"], "submitted")
            _need(isinstance(phase["failed"], dict), "failed")
            for count in phase["failed"].values():
                _number(count, "failed")
            if phase["committed"]:                      # không commit được gì thì bench.js ghi null
                _number(phase["tps"], "tps")
                for p in ("p50", "p95"):
                    _number(phase["latencyMs"]["total"][p], p)
    pairs = [(run["batchSize"], run["repetition"]) for run in data["runs"]]
    _need(len(pairs) == len(set(pairs)), "repeated (batchSize, repetition)")


CHECKS = {"report": _check_report, "history": _check_history, "benchmark": _check_benchmark}


def load(kind, path):
    """Đọc và kiểm tra một file; NaN, nhãn khác hoặc sai cấu trúc thì ValueError."""
    def refuse(constant):
        raise ValueError(f"file refused: {constant}")

    with open(path, encoding="utf-8") as f:
        data = json.load(f, parse_constant=refuse)
    try:
        CHECKS[kind](data)
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"file refused: wrong structure ({error!r})") from None
    return data


def check_out(path):
    """Thư mục đích phải mới và ngoài mọi git work tree."""
    folder = os.path.realpath(path)
    _need(not os.path.lexists(path), f"{path} exists")
    while folder != os.path.dirname(folder):
        folder = os.path.dirname(folder)
        _need(not os.path.exists(os.path.join(folder, ".git")), f"{path} is inside a Git work tree")


def _report_figures(plt, data, text):
    models, labels = data["models"], data["labels"]
    names = list(models)
    footer = f"{LABEL} — {text['partition']}: {data['partition_role']}"
    fig, axes = plt.subplots(1, 2, figsize=(max(8, 1.6 * len(names)), 4.5), layout="constrained")
    for ax, metric in zip(axes, ("accuracy", "macro_f1")):
        for i, name in enumerate(names):
            value, (low, high) = models[name][metric]["value"], models[name][metric]["interval"]
            ax.bar(i, value, color="white", edgecolor="black", hatch=HATCHES[i % len(HATCHES)])
            ax.errorbar(i, (low + high) / 2, yerr=(high - low) / 2, color="black", capsize=5, fmt="none")
        ax.set_xticks(range(len(names)), names, rotation=30, ha="right")
        ax.set_ylim(0, 1.05)
        ax.set_title(text[metric])
    fig.suptitle(f"{text['metrics']} ({data['bootstrap']['level']})")
    fig.supxlabel(footer, fontsize=8)
    yield "metrics", fig

    columns = min(3, len(names))
    rows = math.ceil(len(names) / columns)
    fig, axes = plt.subplots(rows, columns, figsize=(4.2 * columns, 4 * rows), layout="constrained", squeeze=False)
    for ax in axes.flat[len(names):]:
        ax.axis("off")
    for ax, name in zip(axes.flat, names):
        matrix = models[name]["confusion_matrix"]
        top = max(max(row) for row in matrix) or 1
        ax.imshow(matrix, cmap="Greys", vmin=0, vmax=top)
        for r, row in enumerate(matrix):
            for c, value in enumerate(row):
                ax.text(c, r, value, ha="center", va="center", color="white" if value > top / 2 else "black")
        ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
        ax.set_yticks(range(len(labels)), labels)
        ax.set_xlabel(text["predicted"])
        ax.set_ylabel(text["true"])
        ax.set_title(name)
    fig.suptitle(text["matrix"])
    fig.supxlabel(footer, fontsize=8)
    yield "confusion_matrices", fig


def _history_figures(plt, data, text):
    epochs = [row["epoch"] for row in data["epochs"]]
    fig, axes = plt.subplots(2, 1, figsize=(7, 6), sharex=True, layout="constrained")
    for ax, key, title, style in zip(axes, ("train_loss", "dead_unit_share"), ("loss", "dead"), ("o-", "s--")):
        ax.plot(epochs, [row[key] for row in data["epochs"]], style, color="black")
        ax.set_ylabel(text[title])
        ax.grid(True, linestyle=":")
    axes[1].set_ylim(0, 1)
    axes[1].set_xlabel(text["epoch"])
    axes[1].xaxis.get_major_locator().set_params(integer=True)
    fig.suptitle(text["history"])
    fig.supxlabel(f"{LABEL} — {text['partition']}: {data['partition_role']}", fontsize=8)
    yield "cnn_history", fig


def _benchmark_figures(plt, data, text):
    runs = data["runs"]
    sizes = sorted({run["batchSize"] for run in runs})
    repetitions = sorted({run["repetition"] for run in runs})
    phases = list(dict.fromkeys(name for run in runs for name in run["phases"]))
    fig, axes = plt.subplots(len(phases), 2, figsize=(11, 3.4 * len(phases) + 1), layout="constrained", squeeze=False)
    failures = {}
    for (left, right), phase in zip(axes, phases):
        series = [(left, "", lambda p: p["tps"], "-", "black"),
                  (right, "p50 ", lambda p: p["latencyMs"]["total"]["p50"], "-", "black"),
                  (right, "p95 ", lambda p: p["latencyMs"]["total"]["p95"], ":", "none")]                # rỗng: p50 trùng giá trị vẫn thấy
        for ax, prefix, value_of, line, fill in series:
            medians = []
            for x, size in enumerate(sizes):
                values = []
                for run in runs:
                    result = run["phases"].get(phase)
                    if run["batchSize"] != size or not result or not result["committed"]:
                        continue
                    k = repetitions.index(run["repetition"])
                    values.append(value_of(result))
                    ax.plot(x + 0.08 * (k - (len(repetitions) - 1) / 2), values[-1], MARKERS[k % len(MARKERS)],
                            color="black", markerfacecolor=fill,
                            label=f"{prefix}{text['rep']} {run['repetition']}")
                medians.append(statistics.median(values) if values else math.nan)   # chỉ để không nối qua chỗ trống
            ax.plot(range(len(sizes)), medians, line, color="black", label=f"{prefix}{text['median']}")
        for x, size in enumerate(sizes):
            results = [run["phases"][phase] for run in runs if run["batchSize"] == size and phase in run["phases"]]
            notes = []
            failed = sum(sum(r["failed"].values()) for r in results)
            if failed:
                notes.append(f"{text['failed']}: {failed}")
            empty = sum(not r["committed"] for r in results)
            if empty:
                sent = sum(r["submitted"] for r in results if not r["committed"])
                # Dòng ngắn: ghi chú của hai cỡ tập cạnh nhau không đè lên nhau.
                notes += [text["none"], text["in"].format(empty), f"{text['sent']}: {sent}"]
            for ax in (left, right):
                if notes:
                    ax.annotate("\n".join(notes), (x, 0), (0, 4), xycoords=("data", "axes fraction"),
                                textcoords="offset points", ha="center", fontsize=7)
            for r in results:
                for key, count in r["failed"].items():
                    if count:
                        failures[f"{phase} {key}"] = failures.get(f"{phase} {key}", 0) + count
        for ax, title in ((left, "tps"), (right, "latency")):
            ax.set_xticks(range(len(sizes)), sizes)
            ax.set_xlim(-0.5, len(sizes) - 0.5)
            top = ax.dataLim.ymax                       # trục từ 0, chừa chỗ trên điểm cao nhất cho chú giải
            ax.set_ylim(0, top * 1.5 if math.isfinite(top) and top > 0 else 1)
            ax.set_xlabel(text["batch"])
            ax.set_ylabel(text[title])
            ax.set_title(phase)
            unique = dict(zip(*reversed(ax.get_legend_handles_labels())))
            if unique:
                ax.legend(unique.values(), unique.keys(), fontsize=6, ncol=2)
    skipped = sum(run["setsSkipped"] for run in runs)
    listed = "; ".join(f"{key}: {count}" for key, count in failures.items()) or "0"
    fig.suptitle(text["benchmark"])
    fig.supxlabel(f"{LABEL} — {text['raft']}\n{text['failed']}: {listed}; {text['skipped']}: {skipped}", fontsize=8)
    yield "benchmark", fig


FIGURES = {"report": _report_figures, "history": _history_figures, "benchmark": _benchmark_figures}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Figures from report.json, cnn_history.json or benchmark-*.json")
    parser.add_argument("kind", choices=sorted(FIGURES))
    parser.add_argument("input")
    parser.add_argument("--out", required=True, help="new folder outside any Git work tree")
    parser.add_argument("--lang", choices=sorted(TEXT), default="vi")
    args = parser.parse_args(argv)
    data = load(args.kind, args.input)
    check_out(args.out)
    import matplotlib                                   # import trễ: phần đọc và kiểm tra không cần matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    images = {}                 # vẽ hết vào bộ nhớ trước: vẽ lỗi thì không để lại thư mục chặn lần chạy lại
    for name, figure in FIGURES[args.kind](plt, data, TEXT[args.lang]):
        for extension in ("png", "pdf"):
            buffer = io.BytesIO()
            figure.savefig(buffer, format=extension, dpi=300)
            images[f"{name}.{extension}"] = buffer.getvalue()
        plt.close(figure)
    os.mkdir(args.out, 0o700)
    for name, content in images.items():
        with open(os.path.join(args.out, name), "xb") as f:
            f.write(content)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):     # Windows: output chuyển hướng không mặc định là UTF-8
        if hasattr(stream, "reconfigure"):     # None (pythonw) hoặc luồng thay thế (IDLE)
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    main()
