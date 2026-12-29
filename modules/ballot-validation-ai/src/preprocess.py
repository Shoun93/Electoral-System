"""
TIỀN XỬ LÝ ẢNH PHIẾU.
Hai nhánh dùng hai độ phân giải khác nhau:
  * Nhánh C4.5 : nhị phân hóa ở ĐỘ PHÂN GIẢI GỐC.
  * Nhánh CNN  : cùng ảnh nhị phân, thu về SIZE×SIZE, chuẩn hóa [0,1].
Ảnh nhị phân: 1 = mực (chữ, dấu), 0 = nền.
"""
import csv
import hashlib
import importlib.util
import json
import os
import stat
import struct
import tempfile
import warnings
import zipfile
import zlib

import cv2
import numpy as np
from PIL import Image

from config import CFG, MODULE_DIR, abspath
from feature_c45 import extract_features, FEATURE_NAMES

SIZE = CFG["preprocess"]["img_size"]
REPO_ROOT = os.path.abspath(os.path.join(MODULE_DIR, "..", ".."))
GENERATOR_PATH = os.path.join(REPO_ROOT, "dataset", "generate_dataset.py")

# Giới hạn bảo vệ kỹ thuật (chống cạn bộ nhớ), không phải quy tắc về phiếu.
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_IMAGE_PIXELS = 50_000_000


def image_path(raw_dir, name):
    """Đường dẫn thật của ảnh `name` trong raw_dir. Lỗi không chứa tên file."""
    root = os.path.realpath(raw_dir)
    path = os.path.realpath(os.path.join(root, name))
    try:
        inside = not os.path.isabs(name) and os.path.commonpath([root, path]) == root
    except ValueError:                                   # khác ổ đĩa (Windows)
        inside = False
    if not inside:
        raise ValueError("Tên ảnh trong manifest trỏ ra ngoài thư mục ảnh")
    return path


def _tiff_values_fit(path, limit):
    """Nhiều thẻ TIFF cùng trỏ vào một vùng làm bộ giải mã chép vùng đó nhiều lần (vài MiB thành hơn 1 GiB)."""
    with open(path, "rb") as f:
        head = f.read(8)
        if head[:2] not in (b"II", b"MM"):
            return True                                  # không phải TIFF
        order = "<" if head[:2] == b"II" else ">"
        magic, offset = struct.unpack(order + "HI", head[2:])
        if magic != 42:                                  # BigTIFF: không nhận
            return False
        f.seek(offset)
        count = struct.unpack(order + "H", f.read(2))[0]
        sizes = {3: 2, 4: 4, 5: 8, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4}       # các loại còn lại: 1 byte
        tags = struct.iter_unpack(order + "HHI4x", f.read(12 * count))
        return sum(sizes.get(kind, 1) * n for _, kind, n in tags) <= limit


def read_gray(path):
    """Ảnh xám, hoặc None nếu không đọc được hay vượt giới hạn. Không in đường dẫn như cv2.imread."""
    try:
        info = os.stat(path)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_IMAGE_BYTES:
            return None
        if not _tiff_values_fit(path, 2 * info.st_size):
            return None
        # Chỉ đọc header. Giới hạn formats vì Pillow giải mã một số định dạng (ICO) ngay khi mở.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(path, formats=("PNG", "JPEG", "BMP", "TIFF")) as header:
                width, height = header.size
        if width * height > MAX_IMAGE_PIXELS:
            return None
        img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_GRAYSCALE)
    except Exception:                                    # file hỏng gây nhiều loại lỗi khác nhau
        return None
    return img if img is not None and img.size <= MAX_IMAGE_PIXELS else None


def binarize_fullres(img_bgr_or_gray):
    """CLAHE → OTSU ở độ phân giải gốc. Trả về mảng uint8 0/1 (1 = mực)."""
    gray = img_bgr_or_gray
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=CFG["preprocess"]["clahe_clip"], tileGridSize=(8, 8))
    gray = clahe.apply(gray)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return (binary > 0).astype(np.uint8)


def to_cnn_input(binary01):
    """Thu về SIZE×SIZE, float32 [0,1]."""
    resized = cv2.resize(binary01.astype(np.float32), (SIZE, SIZE), interpolation=cv2.INTER_AREA)
    return resized.astype(np.float32)


MARK_SIZE = 48
MARK_MARGIN = 6


def crop_boxes(binary, boxes):
    """Cắt crop quanh các ô đánh dấu từ ảnh nhị phân gốc."""
    if np.asarray(binary).ndim != 2 or not boxes:
        raise ValueError("binary phải là ảnh 2-D và boxes không được rỗng")
    height, width = binary.shape
    out = []
    for box in boxes:
        if len(box) != 4:
            raise ValueError("Mỗi box phải có dạng (x1, y1, x2, y2)")
        x1, y1, x2, y2 = box
        x1, y1 = max(int(round(x1)) - MARK_MARGIN, 0), max(int(round(y1)) - MARK_MARGIN, 0)
        x2, y2 = min(int(round(x2)) + MARK_MARGIN, width), min(int(round(y2)) + MARK_MARGIN, height)
        if x2 <= x1 or y2 <= y1:
            raise ValueError(f"Box không hợp lệ: {box}")
        patch = binary[y1:y2, x1:x2].astype(np.float32)
        out.append(cv2.resize(patch, (MARK_SIZE, MARK_SIZE), interpolation=cv2.INTER_AREA))
    return np.stack(out).astype(np.float32)


def generate_synthetic_ballots():
    """Gọi bộ sinh dữ liệu ở thư mục dataset/ của repo; chỉ được gọi theo lệnh chạy pipeline."""
    spec = importlib.util.spec_from_file_location("generate_dataset", GENERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Không thể nạp bộ sinh dữ liệu giả lập")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    gen.generate(out_root=MODULE_DIR)


def samples_path():
    """metadata/samples.jsonl của cùng bộ dữ liệu, cạnh thư mục chứa labels_csv: nguồn nhãn từng ô."""
    data_dir = os.path.dirname(os.path.dirname(abspath(CFG["data"]["labels_csv"])))
    path = os.path.join(data_dir, "metadata", "samples.jsonl")
    if not os.path.isfile(path):
        raise FileNotFoundError("Thiếu metadata/samples.jsonl của bộ dữ liệu (cần cho nhãn từng ô)")
    return path


def _read_oracles():
    """{tên ảnh: các oracle của ảnh đó} từ samples.jsonl. Lỗi không mang nội dung file."""
    found = {}
    path = samples_path()
    try:
        with open(path, encoding="utf-8") as stream:
            for line in stream:
                entry = json.loads(line)
                found.setdefault(entry["file"], []).append(entry.get("oracle"))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        raise ValueError("Không đọc được metadata/samples.jsonl: mỗi dòng phải là JSON có file và oracle") from None
    return found


def _box_targets(oracles, marked, n_boxes, number):
    """Nhãn từng ô của một dòng manifest: 0 trống, 1 phiếu bầu, 2 nét gạch (nét gạch thắng)."""
    if len(oracles) != 1:
        raise ValueError(f"samples.jsonl thiếu hoặc trùng mục của ảnh ở dòng {number} của manifest")
    oracle = oracles[0]
    lists = [oracle.get(k) for k in ("votes", "struck")] if isinstance(oracle, dict) else [None]
    if not all(isinstance(v, list) and all(type(i) is int and 0 <= i < n_boxes for i in v) for v in lists):
        raise ValueError(f"oracle trong samples.jsonl không hợp lệ ở dòng {number} của manifest")
    votes, struck = lists
    if set(votes) | set(struck) != marked:
        raise ValueError(f"oracle trong samples.jsonl không khớp o_co_danh_dau ở dòng {number} của manifest")
    return [2 if k in struck else int(k in votes) for k in range(n_boxes)]


def dataset_key():
    """SHA-256 của nhãn, ROI, samples.jsonl, ảnh gốc, cấu hình, mã tiền xử lý: đổi thứ nào thì cache hết hiệu lực."""
    h = hashlib.sha256(json.dumps([CFG["labels"], CFG["preprocess"], CFG["features"]], sort_keys=True).encode())
    labels_csv = abspath(CFG["data"]["labels_csv"])
    with open(labels_csv, encoding="utf-8") as f:
        raw = [image_path(abspath(CFG["data"]["raw_dir"]), r["file"]) for r in csv.DictReader(f)]
    for number, p in enumerate(raw, 1):                  # trước khi băm: không đọc file không dùng được
        if not os.path.isfile(p) or os.path.getsize(p) > MAX_IMAGE_BYTES:
            raise ValueError(f"Không đọc được ảnh ở dòng {number} của manifest")
    src = os.path.dirname(os.path.abspath(__file__))
    code = [os.path.join(src, n) for n in ("preprocess.py", "feature_c45.py")]
    for p in [labels_csv, abspath(CFG["data"]["boxes_json"]), samples_path(), *code, *raw]:
        with open(p, "rb") as f:
            h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def build_processed():
    """Đọc ảnh gốc → đặc trưng C4.5 (ở độ phân giải gốc) + ảnh CNN 224×224 → một file .npz."""
    out = abspath(CFG["data"]["processed_npz"])
    key = dataset_key()
    if os.path.exists(out):
        try:
            with np.load(out, allow_pickle=False) as d:
                if "source_key" in d.files and str(d["source_key"]) == key:
                    return out
        except (OSError, ValueError, EOFError, zipfile.BadZipFile, zlib.error) as e:
            print(f"Cache tiền xử lý không đọc được ({type(e).__name__}): dựng lại.", flush=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    labels = CFG["labels"]
    with open(abspath(CFG["data"]["labels_csv"]), encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    with open(abspath(CFG["data"]["boxes_json"]), encoding="utf-8") as stream:
        layout = json.load(stream)
    oracles = _read_oracles()

    X, F, C, M, y, split, files, groups = [], [], [], [], [], [], [], []
    for number, row in enumerate(rows, 1):
        img = read_gray(image_path(abspath(CFG["data"]["raw_dir"]), row["file"]))
        if img is None:
            raise ValueError(f"Không đọc được ảnh ở dòng {number} của manifest")
        binary = binarize_fullres(img)
        if row["file"] not in layout:
            raise ValueError(f"Thiếu ROI cho ảnh ở dòng {number} của manifest")
        lay = layout[row["file"]]
        boxes = lay.get("boxes")
        if not isinstance(boxes, list) or not boxes:
            raise ValueError(f"ROI boxes không hợp lệ ở dòng {number} của manifest")
        F.append(extract_features(binary, lay))
        X.append(to_cnn_input(binary))
        C.append(crop_boxes(binary, boxes))
        try:
            marked = {int(c) for c in row["o_co_danh_dau"].split("|") if c != ""}
        except ValueError:                               # lỗi của int() in cả giá trị ô
            raise ValueError(f"o_co_danh_dau không hợp lệ ở dòng {number} của manifest") from None
        if any(index < 0 or index >= len(boxes) for index in marked):
            raise ValueError(f"Chỉ số ô đánh dấu ngoài phạm vi ở dòng {number} của manifest")
        M.append(_box_targets(oracles.get(row["file"], []), marked, len(boxes), number))
        if row["label"] not in labels:
            raise ValueError(f"Nhãn không được khai báo ở dòng {number} của manifest")
        y.append(labels.index(row["label"]))
        split.append(row["split"])
        files.append(row["file"])
        groups.append(row["group_id"])
    if not rows:
        raise ValueError("Manifest dữ liệu rỗng")
    handle, partial = tempfile.mkstemp(dir=os.path.dirname(out), suffix=".npz")    # đuôi .npz: numpy giữ tên
    os.close(handle)
    try:
        np.savez_compressed(partial, X=np.stack(X), F=np.asarray(F, dtype=np.float32),
                            C=np.stack(C), M=np.asarray(M, dtype=np.int64),
                            y=np.asarray(y), split=np.asarray(split), files=np.asarray(files),
                            groups=np.asarray(groups), feature_names=np.asarray(FEATURE_NAMES),
                            source_key=np.asarray(key))
        os.replace(partial, out)                 # bị ngắt giữa chừng thì không để lại cache dở
    finally:
        if os.path.exists(partial):
            os.remove(partial)
    print(f"Tiền xử lý {len(rows)} phiếu → {out}")
    return out


def load_dataset():
    """Trả về các mảng dữ liệu; cache tiền xử lý được tạo lại nếu nguồn đã đổi."""
    path = build_processed()
    with np.load(path, allow_pickle=False) as stored:
        required = ("X", "F", "C", "M", "y", "split", "files", "groups")
        missing = [key for key in required if key not in stored.files]
        if missing:
            raise ValueError(f"Processed dataset thiếu trường: {missing}")
        return {key: stored[key] for key in required}


def _validated_group_ids(values, name):
    groups = np.asarray(values, dtype=object)
    if groups.ndim != 1 or len(groups) == 0:
        raise ValueError(f"{name} phải là mảng 1-D không rỗng")
    cleaned = []
    for index, value in enumerate(groups):
        if value is None or (isinstance(value, (float, np.floating)) and np.isnan(value)):
            raise ValueError(f"{name}[{index}] rỗng")
        value = str(value).strip()
        if not value:
            raise ValueError(f"{name}[{index}] rỗng")
        cleaned.append(value)
    return np.asarray(cleaned, dtype=str)


def check_group_disjoint(train_groups, val_groups):
    """Dừng nếu group_id rỗng hoặc xuất hiện ở cả hai partition."""
    train = _validated_group_ids(train_groups, "train_groups")
    val = _validated_group_ids(val_groups, "val_groups")
    overlap = set(train.tolist()) & set(val.tolist())
    if overlap:
        raise ValueError(f"Group overlap Train/Validation: {len(overlap)} group")
    return 0


def split_train_val(data, seed=42):
    """Tách Validation theo group_id; giữ nguyên Test và kiểm tra leakage cả ba partition."""
    from sklearn.model_selection import GroupShuffleSplit

    required = ("split", "groups", "y")
    missing = [key for key in required if key not in data]
    if missing:
        raise ValueError(f"Thiếu trường dữ liệu: {missing}")

    split = np.asarray(data["split"])
    y = np.asarray(data["y"])
    if split.ndim != 1 or y.ndim != 1 or len(split) == 0:
        raise ValueError("split và y phải là mảng 1-D không rỗng")
    groups = _validated_group_ids(data["groups"], "groups")
    if not (len(split) == len(y) == len(groups)):
        raise ValueError("split, y và groups phải có cùng số phần tử")

    split = split.astype(str)
    unknown = sorted(set(split.tolist()) - {"train", "test"})
    if unknown:
        raise ValueError(f"Cột split có {len(unknown)} giá trị khác train và test")
    tr_idx = np.flatnonzero(split == "train")
    te_idx = np.flatnonzero(split == "test")
    if len(tr_idx) == 0 or len(te_idx) == 0:
        raise ValueError("Cần có cả Train và Test không rỗng")
    if len(np.unique(groups[tr_idx])) < 2:
        raise ValueError("Cần ít nhất 2 group trong Train để tách Validation")

    train_test_overlap = set(groups[tr_idx]) & set(groups[te_idx])
    if train_test_overlap:
        raise ValueError(
            f"Group leakage Train/Test: {len(train_test_overlap)} group"
        )

    val_fraction = CFG["data"]["val_fraction"]
    if not isinstance(val_fraction, (int, float)) or not np.isfinite(val_fraction) or not 0 < val_fraction < 1:
        raise ValueError("data.val_fraction phải nằm trong khoảng (0, 1)")

    splitter = GroupShuffleSplit(n_splits=1, test_size=float(val_fraction), random_state=int(seed))
    try:
        train_local, val_local = next(splitter.split(tr_idx, y[tr_idx], groups[tr_idx]))
    except ValueError as exc:
        raise ValueError(f"Không thể tạo group-aware Train/Validation split: {exc}") from exc

    tr_out, va_idx = tr_idx[train_local], tr_idx[val_local]
    if len(tr_out) == 0 or len(va_idx) == 0:
        raise ValueError("Train hoặc Validation rỗng sau khi tách")
    check_group_disjoint(groups[tr_out], groups[va_idx])
    check_group_disjoint(groups[tr_out], groups[te_idx])
    check_group_disjoint(groups[va_idx], groups[te_idx])

    if len(np.unique(np.concatenate([tr_out, va_idx]))) != len(tr_idx):
        raise RuntimeError("Train/Validation không bảo toàn chính xác tập Train gốc")
    if not np.array_equal(np.sort(np.concatenate([tr_out, va_idx])), np.sort(tr_idx)):
        raise RuntimeError("Train/Validation không bao phủ đúng tập Train gốc")
    if not np.array_equal(te_idx, np.flatnonzero(split == "test")):
        raise RuntimeError("Tập Test đã bị thay đổi trong quá trình split")

    val_classes = np.unique(y[va_idx])
    train_classes = np.unique(y[tr_out])
    all_classes = np.unique(y)
    missing_train_classes = sorted(set(all_classes.tolist()) - set(train_classes.tolist()))
    if missing_train_classes:
        raise ValueError(
            f"Train partition misses classes after group split: {missing_train_classes}. "
            "Do not auto-reduce or silently change the split; review group/class feasibility."
        )
    missing_val_classes = sorted(set(all_classes.tolist()) - set(val_classes.tolist()))
    checks = {
        "nonempty_group_ids": True,
        "train_val_disjoint": True,
        "train_test_disjoint": True,
        "val_test_disjoint": True,
        "train_partition_preserved": True,
        "test_partition_unchanged": True,
    }
    meta = {
        "method": "GroupShuffleSplit",
        "seed": int(seed),
        "validation_fraction_of_train_groups": float(val_fraction),
        "validation_purpose": "model-selection validation (không phải Independent Test)",
        "n_train": int(len(tr_out)),
        "n_val": int(len(va_idx)),
        "n_test": int(len(te_idx)),
        "n_train_groups": int(len(np.unique(groups[tr_out]))),
        "n_val_groups": int(len(np.unique(groups[va_idx]))),
        "n_test_groups": int(len(np.unique(groups[te_idx]))),
        "group_overlap_train_val": 0,
        "group_overlap_train_test": 0,
        "group_overlap_val_test": 0,
        "leakage_checks": checks,
        "leakage_check": "PASS" if all(checks.values()) else "FAIL",
        "train_class_counts": {str(c): int(n) for c, n in zip(*np.unique(y[tr_out], return_counts=True))},
        "val_class_counts": {str(c): int(n) for c, n in zip(*np.unique(y[va_idx], return_counts=True))},
        "train_missing_classes": missing_train_classes,
        "val_missing_classes": missing_val_classes,
    }
    return {"train": tr_out, "val": va_idx, "test": te_idx, "meta": meta}
