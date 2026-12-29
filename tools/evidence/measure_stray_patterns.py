"""Offline measurement: how well a plain image rule sees each of the generator's stray-mark patterns.

Evaluation on synthetic data, not a pipeline decision, not acceptance. Option D of docs/design/stray_flag_fix.md.
Nothing in the pipeline imports this file; it writes one aggregated CSV and no ballot decision.

    python tools/evidence/measure_stray_patterns.py OUT.csv DATA_DIR [DATA_DIR ...] [--font-dir DIR]

The rule itself is modules/ballot-validation-ai/src/stray_rule.py, the same code the pipeline runs.

Per ballot the rule reads only the image and the layout rectangles of data/labels/boxes.json; all.csv is used
afterwards to count. --font-dir must be the fonts the data was drawn with.
"""
import argparse
import collections
import csv
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "modules", "ballot-validation-ai", "src"))
from preprocess import read_gray                                            # noqa: E402
from stray_rule import build_template, has_stray                            # noqa: E402

WORKERS = 4           # processes; the result does not depend on it
Z95 = 1.959963984540054
HEADER = "evaluation on synthetic data, not a pipeline decision, not acceptance"


def wilson(k, n):
    p, z2 = k / n, Z95 * Z95
    mid = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return max(0.0, mid - half), min(1.0, mid + half)


_TEMPLATE = None


def _init(font_dir):
    global _TEMPLATE
    cv2.setNumThreads(1)
    _TEMPLATE = build_template(font_dir)


def _flag(job):
    path, boxes = job
    gray = read_gray(path)
    if gray is None:
        raise ValueError("an image could not be read")
    return has_stray(gray, boxes, _TEMPLATE)


def _load(data_dir):
    """(label, case_type) and (image path, box rectangles) per ballot of one data directory."""
    data = os.path.join(data_dir, "data")
    with open(os.path.join(data, "labels", "boxes.json"), encoding="utf-8") as stream:
        roi = json.load(stream)
    with open(os.path.join(data, "labels", "all.csv"), encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    kinds = [(r["label"], r["case_type"]) for r in rows]
    jobs = [(os.path.join(data, "raw", r["file"]), roi[r["file"]]["boxes"]) for r in rows]
    return kinds, jobs


def report(kinds, flags):
    """Rows (section, name, n, flagged, rate, ci_low, ci_high); rate is recall for strays, else false alarms."""
    by_label, by_case = collections.defaultdict(list), collections.defaultdict(list)
    for (label, case), flag in zip(kinds, flags):
        by_label[label].append(flag)
        by_case[label, case].append(flag)

    def row(section, name, values):
        k, n = sum(values), len(values)
        return (section, name, n, k, "%.4f" % (k / n), "%.4f" % wilson(k, n)[0], "%.4f" % wilson(k, n)[1])

    patterns = {case: v for (_, case), v in by_case.items() if case.startswith("wrong_")}
    out = [row("stray_pattern_recall", case, patterns[case]) for case in sorted(patterns)]
    if patterns:
        out.append(row("stray_total_recall", "wrong_mark", [f for v in patterns.values() for f in v]))
        worst = min(sorted(patterns), key=lambda c: sum(patterns[c]) / len(patterns[c]))
        out.append(row("lowest_pattern_recall", worst, patterns[worst]))
    others = sorted(label for label in by_label if label != "wrong_mark")
    for label in others:
        out.append(row("label_false_alarm", label, by_label[label]))
        out += [row("case_false_alarm", case, by_case[lb, case]) for lb, case in sorted(by_case) if lb == label]
    if others:
        out.append(row("non_stray_total_false_alarm", "all", [f for lb in others for f in by_label[lb]]))
    return out


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=HEADER)
    p.add_argument("out")
    p.add_argument("data_dirs", nargs="+")
    p.add_argument("--font-dir", help="DejaVuSerif fonts the data was drawn with")
    a = p.parse_args(argv)
    if os.path.lexists(a.out):
        raise SystemExit("output already exists; not overwritten")
    kinds, jobs = [], []
    for data_dir in a.data_dirs:
        k, j = _load(data_dir)
        kinds += k
        jobs += j
    with ProcessPoolExecutor(WORKERS, initializer=_init, initargs=(a.font_dir,)) as pool:
        flags = list(pool.map(_flag, jobs, chunksize=8))
    with open(a.out, "x", encoding="utf-8", newline="") as stream:
        stream.write(f"# {HEADER}\n")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("section", "name", "n", "flagged", "rate", "ci95_low", "ci95_high"))
        writer.writerows(report(kinds, flags))
    with open(a.out, encoding="utf-8") as stream:
        sys.stdout.write(stream.read())


if __name__ == "__main__":
    main()
