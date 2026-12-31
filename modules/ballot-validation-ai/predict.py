"""
NHÃN KỸ THUẬT CỦA ẢNH PHIẾU: nhập đường dẫn ảnh → nhãn hình thái do mô hình dự đoán và lý do.

Đây không phải kết luận nghiệp vụ hay pháp lý: mọi phiếu đều có business_status = PENDING_REVIEW và
legal_label = LEGAL_UNRESOLVED. `status` chỉ là cờ định tuyến của mô hình.

Chạy trong modules/ballot-validation-ai/ (cần một run hoàn tất của main.py trong results/runs/):
    python predict.py                  # chế độ nhập: gõ (hoặc kéo-thả) đường dẫn ảnh, Enter; để trống để thoát
    python predict.py anh.png          # một ảnh
    python predict.py thu_muc/ --csv ../../../electoral-local/ket_qua.csv
    python predict.py anh.png --annotate                                  # thêm ảnh đánh dấu

Màn hình chỉ có số ảnh đã xử lý, số ảnh không đọc được và các trạng thái cố định, không có gì riêng của phiếu nào.
Chi tiết từng ảnh nằm trong file --csv. Chỉ khi có --synthetic-debug-console (chỉ dữ liệu giả lập) mới in nhãn kỹ
thuật + mô tả + lý do của từng ảnh. Chữ in ra và file CSV không có tên file ảnh; ảnh trong thư mục được xử lý theo
thứ tự ngẫu nhiên (A-AC-02). Muốn biết kết quả của một ảnh thì chạy riêng ảnh đó, kèm --csv hoặc
--synthetic-debug-console.
Chỉ khi có --annotate mới lưu ảnh đã đánh dấu vào <results_dir>/annotated/, với tên ngẫu nhiên. Ảnh này chứa vùng thông tin
cá nhân của phiếu giả lập nên là dữ liệu mật (LOCAL_SECRET).
Đích ghi nằm trong git work tree thì bị từ chối. File tạo ra có quyền 0600 và không ghi đè file có sẵn.
Giả định: thẻ cử tri cùng bố cục với bộ sinh dữ liệu (ô ở vị trí mẫu).
"""
import argparse
import contextlib
import csv
import hashlib
import io
import json
import math
import os
import secrets
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

import cv2
import numpy as np
import torch

from config import CFG, abspath
from preprocess import binarize_fullres, crop_boxes, read_gray
from c45 import C45Classifier
from feature_c45 import extract_features, hybrid_features, marked_probs
from train_cnn import MarkCNN, predict_marks_ensemble, DEVICE
from quality_rule import VERSION as QUALITY_VERSION, poor_quality
from stray_rule import RULE_VERSION, TemplateMismatch, load_template, rule_flags
import manifest as mf
import privacy
import secrets_store as sec
from legal_label import LEGAL_UNRESOLVED, assign_legal_label
from decision import confidences, is_pending, review_by_mark_count, review_flags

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
STRAY_REASON = "Có thể có dấu nằm ngoài ô: cần người xác minh."
SPILL_REASON = "Có nét lấn ra ngoài ô: cần người xác minh."
BILEVEL_REASON = "Ảnh chỉ có hai mức sáng (đen trắng) nên hạt ảnh có thể bị đọc thành dấu: cần người xác minh."
GRAIN_REASON = "Ảnh có quá nhiều hạt nhỏ, có thể bị đọc thành dấu: cần người xác minh."
BLUR_REASON = "Ảnh bị mờ nên dấu có thể bị đọc sai: cần người xác minh."
MISMATCH_REASON = "Ảnh không khớp mẫu in hoặc bố cục (layout) nên không kiểm tra được dấu ngoài ô: cần người xem."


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


def load_layouts(path):
    """File --layout đã kiểm tra hết; sai thì dừng. Thông báo không nêu tên hay nội dung trong file."""
    try:
        with open(path, encoding="utf-8") as f:
            layouts = json.load(f)
    except (OSError, ValueError, RecursionError) as e:
        sys.exit(f"Không đọc được file --layout ({type(e).__name__})")

    def box(b):
        if not (isinstance(b, list) and len(b) == 4 and all(type(v) in (int, float) for v in b)):
            return False
        x1, y1, x2, y2 = b
        return 0 <= x1 < x2 <= IMG_W and 0 <= y1 < y2 <= IMG_H       # NaN và vô cực cũng bị loại

    def entry(e):
        return (isinstance(e, dict) and isinstance(e.get("boxes"), list) and len(e["boxes"]) == N_BOX
                and all(map(box, [*e["boxes"], e.get("left_band"), e.get("extra_zone")])))

    if not (isinstance(layouts, dict) and all(map(entry, layouts.values()))):
        sys.exit(f"File --layout sai cấu trúc: mỗi mục cần đúng {N_BOX} boxes, left_band, extra_zone; mỗi ô là "
                 f"[x1, y1, x2, y2] nằm trong {IMG_W} x {IMG_H}")
    return layouts


def load_models():
    """Mô hình và ngưỡng lấy từ cùng một run hoàn tất gần nhất."""
    try:
        run_dir = mf.latest_run_dir(abspath(CFG["results_dir"]))
    except OSError as e:
        sys.exit(f"Chưa có run hoàn tất ({e}). Chạy main.py trước.")
    names = ("models/hybrid_c45.json", "models/mark_cnn.pt", "models/stray_template.npz", "thresholds.json")
    c45_path, mark_path, stray_path, th_path = (os.path.join(run_dir, n) for n in names)
    c45_data, mark_data, stray_data, th_data = _read_verified(run_dir, names)
    th = load_thresholds(th_data, th_path)
    try:
        c45 = C45Classifier.from_dict(json.loads(c45_data))
    except (ValueError, RecursionError) as e:
        sys.exit(f"Không đọc được mô hình C4.5 từ {c45_path} ({type(e).__name__}). Chạy main.py trước.")
    if c45.class_names_ != CFG["labels"]:
        sys.exit(f"{c45_path} có danh sách nhãn khác cấu hình. Chạy main.py trước.")
    marks = _load_ensemble(MarkCNN, mark_data, mark_path)
    try:
        template = load_template(stray_data)
    except ValueError as e:
        sys.exit(f"Không đọc được mẫu in từ {stray_path} ({type(e).__name__}). Chạy main.py trước.")
    return c45, (marks, template), th


def _read_verified(run_dir, names):
    """Đọc mỗi file đúng một lần và đối chiếu mọi SHA-256 với manifest cùng run TRƯỚC khi nạp (A-009).

    Trả về chính các byte đã băm, nên file bị tráo sau đó không có tác dụng.
    Giới hạn: người sửa được cả manifest.json vẫn qua được."""
    for name in names:
        if not os.path.exists(os.path.join(run_dir, name)):
            sys.exit(f"Thiếu {os.path.join(run_dir, name)}. Chạy main.py trước.")
    try:
        with open(os.path.join(run_dir, "manifest.json"), encoding="utf-8") as f:
            artifacts = json.load(f)["artifacts"]
        expected = [artifacts[name] for name in names]
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as e:
        sys.exit(f"Không đọc được hash mô hình từ manifest của {run_dir} ({type(e).__name__}). Không nạp mô hình nào.")
    blobs = []
    for name, digest in zip(names, expected):
        path = os.path.join(run_dir, name)
        with open(path, "rb") as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != digest:
            sys.exit(f"{path} không khớp SHA-256 trong manifest. Không nạp mô hình nào.")
        blobs.append(data)
    return blobs


def _load_ensemble(cls, data, path):
    models = []
    for state in torch.load(io.BytesIO(data), map_location=DEVICE, weights_only=True):
        model = cls()
        model.load_state_dict(state)
        models.append(model.to(DEVICE).eval())
    if not models:
        sys.exit(f"{path} không chứa mô hình nào")
    return models


def load_thresholds(data, path):
    """Thiếu ngưỡng thì dừng: mặc định 0 sẽ tự động phân loại mọi phiếu. Chỉ nhận ngưỡng chọn trên OOF Train."""
    try:
        content = json.loads(data)
        th = {k: content[k] for k in ("tau_cnn", "tau_c45", "leaf_min_n", "stray_rule_version", "quality_rule_version",
                                     "quality_max_specks", "quality_min_edge")}
        if content["threshold_source"] != "OOF_TRAIN_ONLY" \
                or not all(type(v) in (int, float) and math.isfinite(v) for v in th.values()) \
                or not all(0 <= th[k] <= 1 for k in ("tau_cnn", "tau_c45")) or th["leaf_min_n"] < 0 \
                or min(th["quality_max_specks"], th["quality_min_edge"]) < 0 \
                or th["stray_rule_version"] != RULE_VERSION \
                or th["quality_rule_version"] != QUALITY_VERSION:  # cờ Train tính theo phiên bản luật khác
            raise ValueError
        limits = content.get("limits")
        if not (isinstance(limits, dict) and limits.get("met") is True):
            print("CẢNH BÁO: ngưỡng của run này không đạt giới hạn D-18 trên Train, hoặc run không ghi trạng thái đó "
                  "(giới hạn kỹ thuật cho dữ liệu giả lập, không phải nghiệm thu hay kết luận pháp lý).", file=sys.stderr)
        return th
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError) as e:
        sys.exit(f"Không đọc được ngưỡng PENDING_REVIEW từ {path} ({type(e).__name__}). Chạy main.py trước.")


def explain(label, marked, left_ink, extra_ink):
    """Lý do bằng tiếng Việt. In ra màn hình nên không nêu ô nào có dấu (T-XA-13)."""
    if label in ("valid", "multi_mark"):
        return f"Phát hiện dấu trong {len(marked)} ô."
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
    """Đường dẫn --csv đã giải symlink. SecretPathError nếu nằm trong git work tree, thiếu thư mục cha, hoặc
    đã tồn tại: không bao giờ ghi đè (quyết định PM 2026-12-22 23:22)."""
    given, path = path, sec.assert_outside_git_worktree(path)
    if not os.path.isdir(os.path.dirname(path)):
        raise sec.SecretPathError(f"Thư mục của --csv không tồn tại: {path}")
    if os.path.lexists(given) or os.path.lexists(path):  # given: cả symlink trỏ vào chỗ chưa có file
        raise sec.SecretPathError(f"Đích --csv đã tồn tại, không ghi đè: {path}")
    return path


def _create_private(path, data):
    """Tạo file mới với quyền 0600. FileExistsError nếu tên đã có, kể cả là symlink. Ghi đủ vào file tạm rồi mới đặt
    tên bằng hard link, nên bị tắt giữa chừng thì chỉ còn file .part, không có `path` dở. Trừ khi hệ thống file không có hard link: ở đó
    vẫn ghi thẳng, bị tắt đúng lúc ghi có thể để lại `path` dở."""
    part = f"{path}.{secrets.token_hex(4)}.part"
    _write_new(part, data)
    try:
        os.link(part, path)                          # khác os.replace: báo lỗi nếu đích đã tồn tại
    except FileExistsError:
        raise
    except OSError:                                  # hệ thống file không có hard link (exFAT, một số ổ mạng)
        _write_new(path, data)
    finally:
        with contextlib.suppress(OSError):           # `path` đã đủ, hoặc lỗi ở trên mới là lỗi cần báo
            os.unlink(part)


def _write_new(path, data):
    """Ghi thẳng vào file mới, quyền 0600. FileExistsError nếu tên đã có. Ghi lỗi thì xóa file dở."""
    # Trên Windows mode "x" đi xuyên qua symlink trỏ vào chỗ chưa có file, nên kiểm tên trước; ở đó vẫn còn một
    # khoảng nhỏ giữa lúc kiểm và lúc mở. Trên POSIX mode "x" đóng khoảng đó.
    if os.path.lexists(path):
        raise FileExistsError(f"Đích đã tồn tại, không ghi đè: {path}")
    f = open(path, "xb", opener=lambda p, flags: os.open(p, flags, 0o600))
    try:
        f.write(data)
        f.close()
    except BaseException:
        with contextlib.suppress(OSError):          # lỗi ghi mới là lỗi cần báo
            f.close()                               # Windows không xóa được file còn mở
        os.unlink(path)
        raise


def annotate(img_gray, layout, p_marks, label, out_path, conflict=False):
    """Vẽ ô có dấu (xanh), ô trống (xám), vùng ngoài ô (cam) và nhãn kỹ thuật (chữ không dấu vì cv2)."""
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
    ok, png = cv2.imencode(".png", vis)
    if not ok:
        sys.exit("Không mã hóa được ảnh đánh dấu; không ghi file")
    _create_private(out_path, png.tobytes())


def predict_one(path, c45, cnn, th, layouts, save_annotated=False):
    img = read_gray(path)                    # đường dẫn do người vận hành nhập: không kiểm tra thư mục
    own = layouts.get(os.path.basename(path))
    error = "không đọc được ảnh" if img is None else None
    if error is None and own is not None and img.shape != (IMG_H, IMG_W):
        # thu phóng ảnh sẽ làm ô trong layout lệch chỗ
        error = f"không đọc được ảnh: cỡ ảnh không khớp --layout (cần {IMG_W} x {IMG_H})"
    if error:
        return {"error": error, "technical_label": None, "status": "PENDING_REVIEW",
                "business_status": BUSINESS_STATUS, "legal_label": assign_legal_label(None).legal_label}
    low, high = img.min(), img.max()                     # ảnh một màu: để kiểm tra mẫu in bên dưới từ chối
    bilevel = low < high and not ((img > low) & (img < high)).any()
    resized = img.shape != (IMG_H, IMG_W)
    if resized:
        img = cv2.resize(img, (IMG_W, IMG_H), interpolation=cv2.INTER_AREA)
    layout = default_layout() if own is None else own
    binary = binarize_fullres(img)
    F = np.asarray([extract_features(binary, layout)], dtype=np.float32)
    C = crop_boxes(binary, layout["boxes"])[None]
    mark_models, template = cnn
    p_marks = predict_marks_ensemble(mark_models, C)
    try:
        (stray, spill), mismatch = rule_flags(img, layout["boxes"], template), False
    except TemplateMismatch:                             # không kiểm tra được thì không tự động phân loại
        stray, spill, mismatch = True, True, True
    H = hybrid_features(F, p_marks)
    proba = c45.predict_proba(H)
    k = int(proba.argmax(1)[0])
    cc, cd = confidences(p_marks, proba)
    pend = bool(is_pending(cc, cd, th["tau_cnn"], th["tau_c45"],
                           leaf_n=c45.leaf_size(H), leaf_min_n=th["leaf_min_n"],
                           extra=review_flags([k], p_marks, [[stray, spill]]))[0])
    label = CFG["labels"][k]
    p_marked = marked_probs(p_marks)[0]
    marked = [int(i) for i in np.where(p_marked > 0.5)[0]]
    # Quy tắc 1–3 ô chỉ được chuyển phiếu sang chờ duyệt, không kết luận gì. [Legal confirmation needed]
    conflict = bool(review_by_mark_count([k], p_marks)[0])
    reason = (f"Nhãn kỹ thuật valid nhưng phát hiện {len(marked)} ô có dấu: cần người xác minh. "
              "[Legal confirmation needed]"
              if conflict else explain(label, marked, float(F[0, 6]), float(F[0, 7])))
    if mismatch:
        reason = f"{MISMATCH_REASON} {reason}"
    elif stray and label != "wrong_mark":
        reason = f"{STRAY_REASON} {reason}"
    elif spill and label == "valid":
        reason = f"{SPILL_REASON} {reason}"
    grainy, blurry = poor_quality(img, th, binary)
    for poor, text in ((blurry, BLUR_REASON), (grainy, GRAIN_REASON), (bilevel, BILEVEL_REASON)):
        if poor:                                         # chỉ siết định tuyến, không kết luận gì về phiếu
            pend = True
            reason = f"{text} {reason}"
    if resized:                                          # chỉ siết định tuyến, không kết luận gì về phiếu
        pend = True
        reason = f"Ảnh khác cỡ {IMG_W} x {IMG_H} nên đã co giãn: cần người xác minh. {reason}"
    annotated = ""
    if save_annotated:
        annotated = secrets.token_hex(8) + ".png"            # không bao giờ dùng tên ảnh gốc
        annotate(img, layout, p_marked, label, os.path.join(annotated_dir(), annotated), conflict)
    return {"technical_label": label, "description": DESCRIPTION[label],
            "reason": reason,
            "confidence": round(float(proba[0, k]), 4),
            "status": "PENDING_REVIEW" if pend else "AUTO_CLASSIFIED",
            "business_status": BUSINESS_STATUS, "legal_label": assign_legal_label(label).legal_label,
            "marked_boxes": marked, "annotated": annotated,
            "evaluation_label": privacy.EVALUATION_LABEL}


def show(r):
    if "reason" not in r:
        print(f"\nLỖI: {r['error']}")
        return
    print()
    print(f"  Nhãn kỹ thuật: {r['technical_label']} ({r['description']})")
    print(f"  Lý do        : {r['reason']}")
    print(f"  Tin cậy      : {r['confidence']}  |  định tuyến: {r['status']}")
    print(f"  Nghiệp vụ    : {r['business_status']}  |  pháp lý: {r['legal_label']}")
    print(f"  Phạm vi      : {r['evaluation_label']}")
    if r["annotated"]:
        print(f"  Ảnh đánh dấu : {r['annotated']}")


def report(results, debug, interactive=False):
    """Không có cờ debug thì không in gì riêng của phiếu nào; cũng không in tổng theo nhãn (một ảnh thì tổng là kết quả)."""
    if debug:
        for r in results:
            show(r)
        return
    print(f"\n  Số ảnh đã xử lý      : {len(results)}")
    print(f"  Số ảnh không đọc được: {sum('reason' not in r for r in results)}")
    if any("reason" not in r for r in results):            # một câu cố định, không nêu tên file hay giá trị
        print("  Gợi ý                : ảnh phải là file ảnh đọc được và đúng cỡ được hỗ trợ")
    for r in results:
        if r.get("annotated"):                            # tên ngẫu nhiên, không nói gì về phiếu
            print(f"  Ảnh đánh dấu         : {r['annotated']}")
    print(f"  Nghiệp vụ            : {BUSINESS_STATUS}  |  pháp lý: {LEGAL_UNRESOLVED}")
    print(f"  Phạm vi              : {privacy.EVALUATION_LABEL}")
    source = "" if interactive else "file --csv, hoặc "       # chế độ nhập không ghi CSV
    print(f"  Chi tiết             : {source}chạy lại với --synthetic-debug-console")


def _warn_default_boxes():
    print("CẢNH BÁO: dùng ô mặc định (không có --layout, hoặc --layout thiếu mục). Ảnh sinh ra bị xoay tới 3 độ "
          "nên ô có thể lệch: dùng --layout boxes.json.", file=sys.stderr, flush=True)


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("input", nargs="?", help="file ảnh hoặc thư mục; bỏ trống để nhập tay")
    ap.add_argument("--layout", help="boxes.json (khóa theo tên file) nếu có")
    ap.add_argument("--csv", help="ghi kết quả ra CSV ngoài git work tree; file đã tồn tại thì bị từ chối")
    ap.add_argument("--annotate", action="store_true", help="lưu ảnh đã đánh dấu vào <results_dir>/annotated/")
    ap.add_argument("--synthetic-debug-console", action="store_true",
                    help="in chi tiết từng phiếu ra màn hình; chỉ cho dữ liệu giả lập")
    a = ap.parse_args()
    if a.csv is not None and a.input is None:
        sys.exit("--csv cần đường dẫn ảnh hoặc thư mục: chế độ nhập không ghi CSV")
    try:                                                 # trước khi nạp mô hình và trước mọi thao tác ghi
        privacy.check_synthetic_only_policy(CFG["data"].get("origin"))      # không khai báo cũng bị từ chối
        if a.annotate:
            annotated_dir()
        csv_path = csv_target(a.csv) if a.csv is not None else None
    except (sec.SecretPathError, privacy.PrivacyPolicyError) as e:
        sys.exit(str(e))

    if a.input is not None and not os.path.lexists(a.input):   # liên kết gãy: tính là ảnh không đọc được
        sys.exit("Không tìm thấy ảnh hoặc thư mục đầu vào.")      # không nêu tên file

    layouts = load_layouts(a.layout) if a.layout is not None else {}
    c45, cnn, th = load_models()

    if a.input is None:                                  # chế độ nhập tay
        warned = False
        print("Nhập đường dẫn ảnh (hoặc kéo-thả file vào đây), Enter để kiểm tra; để trống để thoát.")
        while True:
            try:
                p = input("\nẢnh > ").strip().strip('"').strip("'")
            except (EOFError, KeyboardInterrupt):
                break
            if not p:
                break
            if not os.path.isfile(p):
                print("Không tìm thấy file.")
                continue
            if not warned and os.path.basename(p) not in layouts:
                _warn_default_boxes()
                warned = True
            report([predict_one(p, c45, cnn, th, layouts, a.annotate)], a.synthetic_debug_console, interactive=True)
        return

    if os.path.isdir(a.input):
        paths = privacy.shuffled(os.path.join(a.input, f) for f in os.listdir(a.input) if f.lower().endswith(EXTS))
    else:
        paths = [a.input]
    if not paths:
        sys.exit(f"Không có ảnh {', '.join(EXTS)} trong {a.input}")
    if any(os.path.basename(p) not in layouts for p in paths):
        _warn_default_boxes()
    # Xáo lần nữa: thời điểm đọc của file nguồn vẫn lộ thứ tự xử lý.
    results = privacy.shuffled(predict_one(p, c45, cnn, th, layouts, a.annotate) for p in paths)
    report(results, a.synthetic_debug_console)
    if csv_path:
        ok = [r for r in results if "reason" in r]
        text = io.StringIO(newline="")
        w = csv.DictWriter(text, fieldnames=["technical_label", "description", "reason", "confidence", "status",
                                             "business_status", "legal_label", "marked_boxes", "annotated",
                                             "evaluation_label"])
        w.writeheader()
        w.writerows(ok)
        try:
            _create_private(csv_path, text.getvalue().encode("utf-8"))
        except FileExistsError:                          # xuất hiện sau lần kiểm tra ở đầu main()
            sys.exit(f"Đích --csv đã tồn tại, không ghi đè: {csv_path}")
        print("\nĐã ghi", csv_path)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):     # Windows: output chuyển hướng không mặc định là UTF-8
        if hasattr(stream, "reconfigure"):     # None (pythonw) hoặc luồng thay thế (IDLE)
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    main()
