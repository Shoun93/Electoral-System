"""W2: đặc trưng C4.5 của phiếu giả lập, gộp theo nhãn và case_type. Chỉ phân tích, không huấn luyện.

    python tools/evidence/wrong_mark_features.py RA.csv THU_MUC_DU_LIEU [THU_MUC_DU_LIEU ...]

Mỗi THU_MUC_DU_LIEU là thư mục data/ do dataset/generate_dataset.py sinh ra (raw/, labels/). Không ghi đè RA.csv.
CSV không có tên file và không có dòng theo từng phiếu.

left_*, extra_*: trung vị và giá trị lớn nhất của dòng đó. over_left, over_extra, over_either: số phiếu vượt giá trị lớn nhất
của các phiếu valid và blank trong cùng dữ liệu. over_p99_*: như trên nhưng so với phân vị 99 của các phiếu đó (giá trị
lớn nhất do vài phiếu quyết định). Cả hai là thước mô tả, không phải ngưỡng đề xuất.
quiet_count*, quiet_p99_count*: số phiếu không vượt ở cả hai vùng theo thước tương ứng, chia theo count_ink_boxes. auc_*: AUC hạng (Mann-Whitney) của dòng
đó so với valid; 0.5 là không phân biệt được, dưới 0.5 là thấp hơn valid.
"""
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                "modules", "ballot-validation-ai", "src"))
from feature_c45 import FEATURE_NAMES, extract_features  # noqa: E402
from preprocess import binarize_fullres, image_path, read_gray  # noqa: E402

CLEAN = ("valid", "blank")


def features(job):
    path, layout = job
    img = read_gray(path)
    if img is None:
        raise ValueError("Không đọc được một ảnh trong thư mục dữ liệu")
    return extract_features(binarize_fullres(img), layout)


def load(folders):
    rows, jobs = [], []
    for folder in folders:
        with open(os.path.join(folder, "labels", "boxes.json"), encoding="utf-8") as f:
            layout = json.load(f)
        with open(os.path.join(folder, "labels", "all.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows.append(r)
                jobs.append((image_path(os.path.join(folder, "raw"), r["file"]), layout[r["file"]]))
    with ProcessPoolExecutor() as pool:
        F = np.asarray(list(pool.map(features, jobs, chunksize=16)))
    return rows, F


def auc(x, ref):
    d = x[:, None] - ref[None, :]
    return float((d > 0).mean() + 0.5 * (d == 0).mean())


def summarize(rows, F):
    label = np.array([r["label"] for r in rows])
    case = np.array([r["case_type"] for r in rows])
    votes = np.array([int(r["n_votes"]) for r in rows])
    count = F[:, FEATURE_NAMES.index("count_ink_boxes")].astype(int)
    left, extra = F[:, FEATURE_NAMES.index("left_band_ink")], F[:, FEATURE_NAMES.index("extra_zone_ink")]
    clean = np.isin(label, CLEAN)
    over_left, over_extra = left > left[clean].max(), extra > extra[clean].max()
    either = over_left | over_extra
    p99_left, p99_extra = np.percentile(left[clean], 99), np.percentile(extra[clean], 99)
    print(f"Phân vị 99 của phiếu valid và blank: left_band {p99_left:.6f}, extra_zone {p99_extra:.6f}")
    high_left, high_extra = left > p99_left, extra > p99_extra
    high = high_left | high_extra
    valid = F[label == "valid"]

    groups = []
    for name in sorted(set(label.tolist())):
        groups.append((name, "ALL", label == name))
        groups += [(name, c, (label == name) & (case == c)) for c in sorted(set(case[label == name].tolist()))]
    out = []
    for name, c, m in groups:
        v, k, quiet, calm = votes[m], count[m], ~either[m], ~high[m]
        row = {"label": name, "case_type": c, "n": int(m.sum()),
               "votes0": int((v == 0).sum()), "votes1_3": int(((v >= 1) & (v <= 3)).sum()),
               "votes4_5": int((v >= 4).sum()),
               "count0": int((k == 0).sum()), "count1_3": int(((k >= 1) & (k <= 3)).sum()),
               "count4_5": int((k >= 4).sum()),
               "count_lt_votes": int((k < v).sum()), "count_eq_votes": int((k == v).sum()),
               "count_gt_votes": int((k > v).sum()),
               "left_median": f"{np.median(left[m]):.6f}", "left_max": f"{left[m].max():.6f}",
               "extra_median": f"{np.median(extra[m]):.6f}", "extra_max": f"{extra[m].max():.6f}",
               "over_left": int(over_left[m].sum()), "over_extra": int(over_extra[m].sum()),
               "over_either": int(either[m].sum()),
               "quiet_count0": int((quiet & (k == 0)).sum()),
               "quiet_count1_3": int((quiet & (k >= 1) & (k <= 3)).sum()),
               "quiet_count4_5": int((quiet & (k >= 4)).sum()),
               "over_p99_left": int(high_left[m].sum()), "over_p99_extra": int(high_extra[m].sum()),
               "over_p99_either": int(high[m].sum()),
               "quiet_p99_count0": int((calm & (k == 0)).sum()),
               "quiet_p99_count1_3": int((calm & (k >= 1) & (k <= 3)).sum()),
               "quiet_p99_count4_5": int((calm & (k >= 4)).sum())}
        row.update({f"auc_{f}": f"{auc(F[m, i], valid[:, i]):.4f}" for i, f in enumerate(FEATURE_NAMES)})
        out.append(row)
    return out


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) < 2:
        print(__doc__)
        return 2
    target, folders = argv[0], argv[1:]
    if os.path.exists(target):
        print("File ra đã tồn tại: không ghi đè.")
        return 1
    rows, F = load(folders)
    table = summarize(rows, F)
    with open(target, "x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    print(f"{len(rows)} phiếu, {len(table)} dòng gộp.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
