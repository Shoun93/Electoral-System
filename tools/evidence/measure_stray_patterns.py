"""Offline measurement: how well a plain image rule sees each of the generator's stray-mark patterns.

Evaluation on synthetic data, not a pipeline decision, not acceptance. Option D of docs/design/stray_flag_fix.md.
Nothing in the pipeline imports this file; it writes one aggregated CSV and no ballot decision.

    python tools/evidence/measure_stray_patterns.py OUT.csv DATA_DIR [DATA_DIR ...] [--font-dir DIR]

Rule: turn the binary ink back to the card's own coordinates (rotation from the box rectangles), erase the grown
printed card and the voter-text areas, and flag the ballot if some remaining piece has enough ink outside the boxes.
A stray lying on print or on the voter text is therefore not seen.

Per ballot the rule reads only the image and the layout rectangles of data/labels/boxes.json; all.csv is used
afterwards to count. The card is the generator's draw_ballot_template drawn with placeholder voter text, so
--font-dir must be the fonts the data was drawn with.
"""
import argparse
import collections
import csv
import importlib.util
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "modules", "ballot-validation-ai", "src"))
from preprocess import binarize_fullres, read_gray                          # noqa: E402

# Constants of this measurement, chosen on synthetic development data. None of them is an approved threshold.
PRINT_INK = 200       # template grey below this is printed: keeps text and box outline (110), drops box fill (242)
PRINT_GROW = 2        # px of print removed around the template: covers rotation resampling and scan blur
BOX_MARGIN = 0        # px added around a box before asking whether ink is inside it
BRIDGE = 7            # px square that rejoins one mark cut apart where it crosses a printed outline
SPECK = 8             # px; smaller blobs are dropped first: CLAHE turns blank paper into scattered grain
MARK_MAX = 56         # px, longer side: up to this a piece may be one mark (box is 36); longer pieces are merged marks
MIN_OUTSIDE = 40      # ink px outside the boxes: above most specks and print residue, below most strays
MIN_FRACTION = 0.3    # share of a piece that is outside: above votes and strikes overshooting a box edge
VALUE_PAD = 20        # px past the dotted line that voter text is assumed to reach
MIN_PRINT_MATCH = 0.5  # printed pixels that must be ink; lower means wrong font or wrong layout
WORKERS = 4           # processes; the result does not depend on it
Z95 = 1.959963984540054

VOTER_FIELDS = ("ho_ten", "ngay_sinh", "gioi_tinh", "noi_cu_tru_1", "noi_cu_tru_2", "so_can_cuoc", "so_the_cu_tri",
                "khu_vuc_bo_phieu", "xa_phuong", "tinh_tp")
HEADER = "evaluation on synthetic data, not a pipeline decision, not acceptance"


class Template(NamedTuple):
    printed: np.ndarray   # bool: template ink, not grown
    ignore: np.ndarray    # bool: grown print and voter-text regions, never searched
    boxes: list           # the five boxes, template coordinates
    excluded: list        # voter-text rectangles (x1, y1, x2, y2), template coordinates


def load_generator():
    spec = importlib.util.spec_from_file_location("generate_dataset", os.path.join(REPO, "dataset",
                                                                                  "generate_dataset.py"))
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    return gen


def build_template(font_dir=None):
    gen = load_generator()
    gen.use_font_dir(font_dir)

    def draw(value):
        img, boxes = gen.draw_ballot_template(gen.CANDIDATE_NAMES, dict.fromkeys(VOTER_FIELDS, value))
        return np.asarray(img.convert("L")), boxes

    blank, boxes = draw("")
    grow = np.ones((2 * PRINT_GROW + 1,) * 2, np.uint8)
    printed = blank < PRINT_INK
    ignore = cv2.dilate(printed.astype(np.uint8), grow).astype(bool)
    # Where a one-letter value changes the drawing is where each row's voter text starts.
    changed = (draw("H")[0] != blank).astype(np.uint8)
    excluded = []
    for x, y, w, h, _ in cv2.connectedComponentsWithStats(cv2.dilate(changed, grow))[2][1:]:
        rect = (int(x) - 2, int(y) - 6, gen.FIELD_DOTS_END + VALUE_PAD, int(y + h) + 8)   # room for accents, tails
        ignore[rect[1]:rect[3], rect[0]:rect[2]] = True
        excluded.append(rect)
    return Template(printed, ignore, boxes, sorted(excluded, key=lambda r: r[1]))


def _centres(boxes):
    b = np.asarray(boxes, float)
    return (b[:, :2] + b[:, 2:]) / 2


def deskew(ink, boxes, tpl):
    """Ink mask moved back to template coordinates by the rigid motion that best maps the box centres."""
    seen, ref = _centres(boxes), _centres(tpl.boxes)
    a, b = seen - seen.mean(0), ref - ref.mean(0)
    t = math.atan2(float((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()), float((a * b).sum()))
    r = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    matrix = np.column_stack([r, ref.mean(0) - r @ seen.mean(0)])
    # Box centres of the data are pixel-edge coordinates; warpAffine indexes pixel centres.
    matrix[:, 2] += r @ [0.5, 0.5] - 0.5
    size = (tpl.printed.shape[1], tpl.printed.shape[0])
    return cv2.warpAffine(ink, matrix, size, flags=cv2.INTER_NEAREST) > 0


def components(gray, boxes, tpl):
    """(ink px outside, ink px) of every connected piece of unprinted ink.

    A piece no longer than MARK_MAX is measured against the one box holding most of it, so a mark between two
    boxes counts as outside. A longer piece is several marks run together (strikes on neighbouring boxes), so only
    its ink outside every box counts.
    """
    ink = deskew(binarize_fullres(gray), boxes, tpl)
    if (ink & tpl.printed).sum() < MIN_PRINT_MATCH * tpl.printed.sum():
        raise ValueError("image does not match the printed template (font or layout)")
    left = (ink & ~tpl.ignore).astype(np.uint8)
    _, blob, stats, _ = cv2.connectedComponentsWithStats(left)
    left[stats[blob, cv2.CC_STAT_AREA] < SPECK] = 0
    n, label = cv2.connectedComponents(cv2.dilate(left, np.ones((BRIDGE, BRIDGE), np.uint8)))
    label = label * left
    total = np.bincount(label.ravel(), minlength=n)
    best, any_box = np.zeros(n, int), np.zeros(label.shape, bool)
    for x1, y1, x2, y2 in tpl.boxes:
        area = slice(y1 - BOX_MARGIN, y2 + BOX_MARGIN + 1), slice(x1 - BOX_MARGIN, x2 + BOX_MARGIN + 1)
        any_box[area] = True
        best = np.maximum(best, np.bincount(label[area].ravel(), minlength=n))
    rows, cols = np.nonzero(label)
    side = np.zeros(n, int)
    for at in (rows, cols):
        low, high = np.full(n, max(label.shape)), np.zeros(n, int)
        np.minimum.at(low, label[rows, cols], at)
        np.maximum.at(high, label[rows, cols], at)
        side = np.maximum(side, high - low + 1)
    inside = np.where(side <= MARK_MAX, best, np.bincount(label[any_box], minlength=n))
    return np.column_stack([total - inside, total])[1:][total[1:] > 0]


def has_stray(gray, boxes, tpl):
    c = components(gray, boxes, tpl)
    return bool(((c[:, 0] >= MIN_OUTSIDE) & (c[:, 0] >= MIN_FRACTION * c[:, 1])).any())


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
