"""
NHÃN KỸ THUẬT CỦA ẢNH PHIẾU: nhập đường dẫn ảnh → nhãn hình thái do mô hình dự đoán và lý do.

Đây không phải kết luận nghiệp vụ hay pháp lý: mọi phiếu đều có business_status = PENDING_REVIEW và
legal_label = LEGAL_UNRESOLVED. `status` chỉ là cờ định tuyến của mô hình.

Chạy trong modules/ballot-validation-ai/ (cần một run hoàn tất của main.py trong results/runs/):
    python predict.py                  # chế độ nhập: gõ (hoặc kéo-thả) đường dẫn ảnh, Enter; để trống để thoát
    python predict.py anh.png          # một ảnh
    python predict.py thu_muc/ --csv ../../../electoral-local/ket_qua.csv

Với mỗi ảnh: in nhãn kỹ thuật + mô tả + lý do bằng tiếng Việt, và lưu ảnh đã đánh dấu vào <results_dir>/annotated/.
Đích ghi nằm trong git work tree thì bị từ chối. File tạo ra có quyền 0600; ảnh đánh dấu cũ không bị ghi đè.
Giả định: thẻ cử tri cùng bố cục với bộ sinh dữ liệu (ô ở vị trí mẫu).
"""
import argparse
import csv
import io
import itertools
import json
import os
import secrets
import stat
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

import cv2
import joblib
import numpy as np
import torch

from config import CFG, abspath
from preprocess import binarize_fullres, crop_boxes
from feature_c45 import extract_features
from train_cnn import MarkCNN, predict_marks_ensemble, DEVICE
from stray_cnn import StrayNet, maxpool_input, predict_ensemble
import manifest as mf
import secrets_store as sec
from legal_label import assign_legal_label
from decision import confidences, is_pending

IMG_W, IMG_H = 1200, 850
BOX_X1, BOX_X2, BOX_SIZE = 671, 707, 36
CAND_Y0, CAND_STEP, NAME_X, N_BOX = 370, 43, 722, 5
EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")

# Mô tả hình thái (tiếng Việt) của từng nhãn kỹ thuật, không phải kết luận về phiếu
DESCRIPTION = {
    "valid": "Dấu nằm trong ô",
    "blank": "Không phát hiện dấu trong ô",
    "erased": "Nhiều ô bị gạch hoặc xóa",
    "wrong_mark": "Dấu ngoài ô hoặc có chữ ghi thêm",
    "multi_mark": "Nhiều ô có dấu",
}
# Chưa có bảng ánh xạ nhãn kỹ thuật → nghiệp vụ được phê duyệt nên mọi phiếu đều chờ duyệt.
BUSINESS_STATUS = "PENDING_REVIEW"
LEFT_BAND_THR, EXTRA_ZONE_THR = 0.011, 0.022   # ngưỡng lấy từ luật C4.5 trong README


def default_layout():
    """Bố cục mẫu (ảnh chưa xoay), cùng công thức với dataset/generate_dataset.py."""
    boxes = []
    for i in range(N_BOX):
        yc = CAND_Y0 + i * CAND_STEP
        boxes.append([BOX_X1, yc - BOX_SIZE // 2, BOX_X2, yc + BOX_SIZE // 2])
    top, bottom = boxes[0][1] - 6, boxes[-1][3] + 6
    return {"boxes": boxes,
            "left_band": [BOX_X1 - 70, top, BOX_X1 - 24, bottom],
            "extra_zone": [NAME_X, boxes[-1][3] + 25, IMG_W - 40, boxes[-1][3] + 60]}


def hybrid_features(F, p_marks):
    cnn = np.stack([(p_marks > 0.5).sum(1), p_marks.mean(1), p_marks.max(1)], axis=1)
    return np.hstack([F, cnn]).astype(np.float64)


def load_models():
    """Mô hình và ngưỡng lấy từ cùng một run hoàn tất gần nhất."""
    try:
        run_dir = mf.latest_run_dir(abspath(CFG["results_dir"]))
    except OSError as e:
        sys.exit(f"Chưa có run hoàn tất ({e}). Chạy main.py trước.")
    c45_path, mark_path, stray_path = (os.path.join(run_dir, "models", n)
                                       for n in ("hybrid_c45.joblib", "mark_cnn.pt", "stray_cnn.pt"))
    for p in (c45_path, mark_path, stray_path):
        if not os.path.exists(p):
            sys.exit(f"Thiếu {p}. Chạy main.py trước.")
    _check_model_hashes(run_dir, (c45_path, mark_path, stray_path))
    th = load_thresholds(os.path.join(run_dir, "metrics.json"))
    return joblib.load(c45_path), (_load_ensemble(MarkCNN, mark_path), _load_ensemble(StrayNet, stray_path)), th


def _check_model_hashes(run_dir, paths):
    """Đối chiếu SHA-256 của mọi mô hình với manifest cùng run TRƯỚC khi nạp file đầu tiên (A-009).

    Chỉ giảm thiểu, không loại bỏ A-009: joblib vẫn unpickle file khớp hash, người sửa được cả manifest
    vẫn qua được, file bị tráo giữa lúc băm và lúc nạp không bị phát hiện, và metrics.json (chứa ngưỡng)
    không được kiểm tra."""
    try:
        with open(os.path.join(run_dir, "manifest.json"), encoding="utf-8") as f:
            artifacts = json.load(f)["artifacts"]
        expected = [artifacts[f"models/{os.path.basename(p)}"] for p in paths]
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit(f"Không đọc được hash mô hình từ manifest của {run_dir} ({e!r}). Không nạp mô hình nào.")
    for p, digest in zip(paths, expected):
        if mf.file_sha256(p) != digest:
            sys.exit(f"{p} không khớp SHA-256 trong manifest. Không nạp mô hình nào.")


def _load_ensemble(cls, path):
    models = []
    for state in torch.load(path, map_location=DEVICE, weights_only=True):
        model = cls()
        model.load_state_dict(state)
        models.append(model.to(DEVICE if cls is MarkCNN else "cpu").eval())
    if not models:
        sys.exit(f"{path} không chứa mô hình nào")
    return models


def load_thresholds(path):
    """Thiếu ngưỡng thì dừng: mặc định 0 sẽ tự động phân loại mọi phiếu."""
    try:
        with open(path, encoding="utf-8") as f:
            sel = json.load(f)["hybrid_selective_observed_test"]
        return {k: sel[k] for k in ("tau_cnn", "tau_c45", "leaf_min_n", "tau_stray")}
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit(f"Không đọc được ngưỡng PENDING_REVIEW từ {path} ({e!r}). Chạy main.py trước.")


def explain(label, marked, left_ink, extra_ink):
    """Lý do cụ thể bằng tiếng Việt."""
    n = len(marked)
    names = ", ".join(f"đại biểu {i + 1}" for i in marked)
    if label in ("valid", "multi_mark"):
        return f"Phát hiện dấu trong {n} ô ({names})."
    if label == "blank":
        return "Không phát hiện dấu nào trong 5 ô."
    if label == "erased":
        return "Phát hiện nét gạch/xóa phủ nhiều ô trong danh sách."
    parts = []
    if left_ink > LEFT_BAND_THR:
        parts.append("có dấu ở dải bên trái ô (không nằm trong ô)")
    if extra_ink > EXTRA_ZONE_THR:
        parts.append("có chữ/nét ghi thêm dưới danh sách")
    return "; ".join(parts).capitalize() + "." if parts else \
        "Dấu nằm ngoài ô hoặc có ghi thêm (mô hình không xác định được vị trí cụ thể)."


def annotated_dir():
    """Thư mục ảnh đánh dấu, đã giải symlink. SecretPathError nếu nằm trong git work tree hoặc người khác vào được."""
    path = sec.assert_outside_git_worktree(abspath(os.path.join(CFG["results_dir"], "annotated")))
    return sec.ensure_private_dir(path) if os.path.isdir(path) else path


def csv_target(path):
    """Đường dẫn --csv đã giải symlink. SecretPathError nếu nằm trong git work tree, thiếu thư mục cha, hoặc trỏ vào
    thứ có sẵn mà không phải file .csv ghi được: os.replace xóa được cả artifact đã khóa và opening store."""
    path = sec.assert_outside_git_worktree(path)
    if not os.path.isdir(os.path.dirname(path)):
        raise sec.SecretPathError(f"Thư mục của --csv không tồn tại: {path}")
    if os.path.exists(path):
        mode = os.stat(path).st_mode
        if not (path.lower().endswith(".csv") and stat.S_ISREG(mode) and mode & stat.S_IWUSR):
            raise sec.SecretPathError(f"Không thay {path}: không phải file .csv ghi được.")
    return path


def _create_private(path, data):
    """Tạo file mới với quyền 0600. FileExistsError nếu tên đã có, kể cả là symlink."""
    with open(path, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
        f.write(data)


def annotate(img_gray, layout, p_marks, label, out_path, conflict=False):
    """Vẽ ô có dấu (xanh), ô trống (xám), vùng ngoài ô (cam) và nhãn kỹ thuật (chữ không dấu vì cv2).

    Trả về đường dẫn đã ghi: nếu out_path đã có thì thêm _2, _3... vào tên."""
    vis = cv2.cvtColor(img_gray, cv2.COLOR_GRAY2BGR)
    for i, b in enumerate(layout["boxes"]):
        on = p_marks[i] > 0.5
        col = (0, 160, 0) if on else (150, 150, 150)
        cv2.rectangle(vis, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), col, 3 if on else 1)
        cv2.putText(vis, f"{p_marks[i]:.2f}", (int(b[0]) - 60, int((b[1] + b[3]) / 2) + 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, col, 2)
    for key in ("left_band", "extra_zone"):
        b = layout[key]
        cv2.rectangle(vis, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 140, 255), 1)
    # Một màu cho mọi nhãn: màu không được mang ý nghĩa kết luận.
    cv2.putText(vis, f"NHAN KY THUAT: {label}" + (" - CAN XAC MINH" if conflict else ""), (20, IMG_H - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 1.1, (160, 80, 0), 3)
    sec.ensure_private_dir(os.path.dirname(out_path))
    data = cv2.imencode(".png", vis)[1].tobytes()
    stem, ext = os.path.splitext(out_path)
    for n in itertools.count(2):
        try:
            _create_private(out_path, data)
            return out_path
        except FileExistsError:
            out_path = f"{stem}_{n}{ext}"


def predict_one(path, c45, cnn, th, layouts):
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return {"file": os.path.basename(path), "error": "không đọc được ảnh", "technical_label": None,
                "status": "PENDING_REVIEW", "business_status": BUSINESS_STATUS,
                "legal_label": assign_legal_label(None).legal_label}
    if img.shape != (IMG_H, IMG_W):
        img = cv2.resize(img, (IMG_W, IMG_H), interpolation=cv2.INTER_AREA)
    layout = layouts.get(os.path.basename(path), default_layout())
    binary = binarize_fullres(img)
    F = np.asarray([extract_features(binary, layout)], dtype=np.float32)
    C = crop_boxes(binary, layout["boxes"])[None]
    mark_models, stray_models = cnn
    p_marks = predict_marks_ensemble(mark_models, C)
    p_stray = predict_ensemble(stray_models, maxpool_input(binary)[None])
    H = hybrid_features(F, p_marks)
    proba = c45.predict_proba(H)
    k = int(proba.argmax(1)[0])
    cc, cd = confidences(p_marks, proba)
    pend = bool(is_pending(cc, cd, th["tau_cnn"], th["tau_c45"],
                           leaf_n=c45.leaf_size(H), leaf_min_n=th["leaf_min_n"],
                           extra=p_stray >= th["tau_stray"])[0])
    label = CFG["labels"][k]
    marked = [int(i) for i in np.where(p_marks[0] > 0.5)[0]]
    # Quy tắc 1–3 ô chỉ được chuyển phiếu sang chờ duyệt, không kết luận gì. [Legal confirmation needed]
    conflict = label == "valid" and not 1 <= len(marked) <= 3
    pend = pend or conflict
    name = os.path.splitext(os.path.basename(path))[0]
    out_img = annotate(img, layout, p_marks[0], label, os.path.join(annotated_dir(), name + "_ketqua.png"), conflict)
    return {"file": os.path.basename(path), "technical_label": label, "description": DESCRIPTION[label],
            "reason": (f"Nhãn kỹ thuật valid nhưng phát hiện {len(marked)} ô có dấu: cần người xác minh. "
                       "[Legal confirmation needed]"
                       if conflict else explain(label, marked, float(F[0, 6]), float(F[0, 7]))),
            "confidence": round(float(proba[0, k]), 4),
            "status": "PENDING_REVIEW" if pend else "AUTO_CLASSIFIED",
            "business_status": BUSINESS_STATUS, "legal_label": assign_legal_label(label).legal_label,
            "marked_boxes": marked, "annotated": out_img}


def show(r):
    if "reason" not in r:
        print(f"[{r['file']}] LỖI: {r['error']}")
        return
    print(f"\n=== {r['file']} ===")
    print(f"  Nhãn kỹ thuật: {r['technical_label']} ({r['description']})")
    print(f"  Lý do        : {r['reason']}")
    print(f"  Tin cậy      : {r['confidence']}  |  định tuyến: {r['status']}")
    print(f"  Nghiệp vụ    : {r['business_status']}  |  pháp lý: {r['legal_label']}")
    print(f"  Ảnh đánh dấu : {r['annotated']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?", help="file ảnh hoặc thư mục; bỏ trống để nhập tay")
    ap.add_argument("--layout", help="boxes.json (khóa theo tên file) nếu có")
    ap.add_argument("--csv", help="ghi kết quả ra CSV ngoài git work tree, thay file .csv cũ cùng tên")
    a = ap.parse_args()
    try:                                                 # trước khi nạp mô hình và trước mọi thao tác ghi
        annotated_dir()
        csv_path = csv_target(a.csv) if a.csv is not None else None
    except sec.SecretPathError as e:
        sys.exit(str(e))

    layouts = {}
    if a.layout:
        with open(a.layout, encoding="utf-8") as f:
            layouts = json.load(f)
    c45, cnn, th = load_models()

    if a.input is None:                                  # chế độ nhập tay
        print("Nhập đường dẫn ảnh (hoặc kéo-thả file vào đây), Enter để kiểm tra; để trống để thoát.")
        while True:
            p = input("\nẢnh > ").strip().strip('"').strip("'")
            if not p:
                break
            if not os.path.isfile(p):
                print("Không tìm thấy file.")
                continue
            show(predict_one(p, c45, cnn, th, layouts))
        return

    if os.path.isdir(a.input):
        paths = sorted(os.path.join(a.input, f) for f in os.listdir(a.input) if f.lower().endswith(EXTS))
    else:
        paths = [a.input]
    if not paths:
        sys.exit(f"Không có ảnh {', '.join(EXTS)} trong {a.input}")
    results = [predict_one(p, c45, cnn, th, layouts) for p in paths]
    for r in results:
        show(r)
    if csv_path:
        ok = [r for r in results if "reason" in r]
        text = io.StringIO(newline="")
        w = csv.DictWriter(text, fieldnames=["file", "technical_label", "description", "reason", "confidence",
                                             "status", "business_status", "legal_label", "marked_boxes",
                                             "annotated"])
        w.writeheader()
        w.writerows(ok)
        tmp = f"{csv_path}.{secrets.token_hex(6)}.tmp"   # ghi file mới 0600 rồi thay, không giữ quyền của file cũ
        try:
            _create_private(tmp, text.getvalue().encode("utf-8"))
            os.replace(tmp, csv_path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        print("\nĐã ghi", csv_path)


if __name__ == "__main__":
    main()
