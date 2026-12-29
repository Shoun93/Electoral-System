"""Plain image rule for ink outside the five boxes; its flags only send a ballot to PENDING_REVIEW. No torch here.

Turn the binary ink back to the card's own coordinates (rotation from the box rectangles), erase the grown printed
card and the voter-text areas. Two flags: stray, some remaining piece has enough ink outside the boxes; spill, some
piece spills a little out of its box (decision.review_flags uses it only for a ballot read as valid). A stray
lying on print or on the voter text is therefore not seen. Nothing is learned: per ballot the rule reads only the image
and the layout rectangles. The card is the generator's draw_ballot_template drawn with placeholder voter text, so it
must be drawn with the fonts the data was drawn with.
"""
import importlib.util
import io
import math
import warnings
from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

import cv2
import numpy as np

from preprocess import GENERATOR_PATH, binarize_fullres, image_path, read_gray

RULE_VERSION = 2
# Constants of the rule, chosen on synthetic development data. None of them is an approved threshold.
# Any change to them or to the rule bumps RULE_VERSION: predict.py refuses a run of another version.
PRINT_INK = 200       # template grey below this is printed: keeps text and box outline (110), drops box fill (242)
PRINT_GROW = 2        # px of print removed around the template: covers rotation resampling and scan blur
BOX_MARGIN = 0        # px added around a box before asking whether ink is inside it
BRIDGE = 7            # px square that rejoins one mark cut apart where it crosses a printed outline
SPECK = 8             # px; smaller blobs are dropped first: CLAHE turns blank paper into scattered grain
MARK_MAX = 56         # px, longer side: up to this a piece may be one mark (box is 36); longer pieces are merged marks
MIN_OUTSIDE = 40      # ink px outside the boxes: above most specks and print residue, below most strays
MIN_FRACTION = 0.3    # share of a piece that is outside: above votes and strikes overshooting a box edge
# Spill: a piece of at least SPILL_INK px with at least SPILL_FRACTION of its ink outside its box. Both were chosen
# on synthetic development data and are not approved thresholds.
SPILL_INK = 30
SPILL_FRACTION = 0.05
VALUE_PAD = 20        # px past the dotted line that voter text is assumed to reach
MIN_PRINT_MATCH = 0.5  # printed pixels that must be ink; lower means wrong font or wrong layout
VOTER_FIELDS = ("ho_ten", "ngay_sinh", "gioi_tinh", "noi_cu_tru_1", "noi_cu_tru_2", "so_can_cuoc", "so_the_cu_tri",
                "khu_vuc_bo_phieu", "xa_phuong", "tinh_tp")


class TemplateMismatch(ValueError):
    """The printed card is not found where the layout puts it (other font, layout or image)."""


class Template(NamedTuple):
    printed: np.ndarray   # bool: template ink, not grown
    ignore: np.ndarray    # bool: grown print and voter-text regions, never searched
    boxes: list           # the five boxes, template coordinates
    excluded: list        # voter-text rectangles (x1, y1, x2, y2), template coordinates


def load_generator():
    spec = importlib.util.spec_from_file_location("generate_dataset", GENERATOR_PATH)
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
        raise TemplateMismatch("image does not match the printed template (font or layout)")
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


def rule_flags(gray, boxes, tpl):
    """(stray, spill) of one image."""
    outside, total = components(gray, boxes, tpl).T
    stray = ((outside >= MIN_OUTSIDE) & (outside >= MIN_FRACTION * total)).any()
    spill = ((total >= SPILL_INK) & (outside / total >= SPILL_FRACTION)).any()
    return bool(stray), bool(spill)


def has_stray(gray, boxes, tpl):
    return rule_flags(gray, boxes, tpl)[0]


_SHAPE = (850, 1200)          # the generator's card
THREADS = 6                  # not processes: forking after torch is loaded deadlocks on Linux


def save_template(tpl):
    """The template as the bytes of an .npz file."""
    buffer = io.BytesIO()
    np.savez_compressed(buffer, printed=tpl.printed, ignore=tpl.ignore, boxes=np.asarray(tpl.boxes, np.int64),
                        excluded=np.asarray(tpl.excluded, np.int64).reshape(-1, 4))
    return buffer.getvalue()


def load_template(data):
    """Template from the bytes of save_template. No pickle; any other content raises ValueError."""
    try:
        with np.load(io.BytesIO(data), allow_pickle=False) as stored:
            arrays = {name: stored[name] for name in stored.files}
        if arrays.keys() != set(Template._fields):
            raise ValueError
        printed, ignore, boxes, excluded = (arrays[name] for name in Template._fields)
        x1, y1, x2, y2 = boxes.T
        if not (printed.dtype == ignore.dtype == bool and printed.shape == ignore.shape == _SHAPE
                and boxes.shape == (5, 4) and excluded.ndim == 2 and excluded.shape[1] == 4
                and boxes.dtype.kind == excluded.dtype.kind == "i"
                and ((0 <= x1) & (x1 < x2) & (x2 < _SHAPE[1]) & (0 <= y1) & (y1 < y2) & (y2 < _SHAPE[0])).all()):
            raise ValueError
    except Exception:                                    # a damaged zip or header raises many types
        raise ValueError("not a stray template") from None
    return Template(printed, ignore, [tuple(b) for b in boxes.tolist()], [tuple(r) for r in excluded.tolist()])


def stray_flags(files, raw_dir, layouts, tpl, rows=None):
    """rule_flags of each image, (n, 2) bool, in file order. An error names the row of the manifest, never the file:
    rows are the manifest rows (from 0) of files, by default their positions."""
    def flag(job):
        row, name = job
        where = f"ở dòng {row + 1} của manifest"
        try:
            path = image_path(raw_dir, name)
        except ValueError:
            raise ValueError(f"Tên ảnh {where} trỏ ra ngoài thư mục ảnh") from None
        gray = read_gray(path)
        if gray is None:
            raise ValueError(f"Không đọc được ảnh {where}")
        if gray.shape != _SHAPE:
            raise ValueError(f"Ảnh {where} không đúng cỡ {_SHAPE[1]} x {_SHAPE[0]}")
        try:
            boxes = np.asarray(layouts[str(name)]["boxes"], float)
            if boxes.shape != (5, 4) or not np.isfinite(boxes).all():
                raise ValueError
            boxes = layouts[str(name)]["boxes"]
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"Thiếu hoặc sai ROI của ảnh {where}") from None
        try:
            return rule_flags(gray, boxes, tpl)
        except TemplateMismatch:
            raise ValueError(f"Ảnh {where} không khớp mẫu in hoặc ROI") from None

    # read_gray dùng catch_warnings, không an toàn luồng: lớp ngoài này trả lại cài đặt cảnh báo sau khi pool xong.
    with warnings.catch_warnings(), ThreadPoolExecutor(THREADS) as pool:
        found = list(pool.map(flag, zip(range(len(files)) if rows is None else rows, files)))
    return np.array(found, dtype=bool).reshape(-1, 2)
