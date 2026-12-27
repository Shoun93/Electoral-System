"""
CẦU NỐI tới mô hình của dự án ballot-validation-ai: CNN phát hiện dấu theo ô + C4.5 lai + ngưỡng tau.
Dùng chính các hàm của dự án (preprocess, feature_c45, train_cnn, decision); scan.py chỉ lo dò ô và căn chỉnh ảnh.
Mô hình được huấn luyện cho phiếu 5 ô, chọn tối đa 3: chạy `python train_server_models.py` trong ballot-validation-ai/.
CHƯA ĐƯỢC CHẠY THỬ ở nơi soạn mã (không có torch).
"""
import json
from pathlib import Path

import numpy as np

import scan

AI_DIR = Path(__file__).resolve().parent.parent / "ballot-validation-ai"
MODEL_DIR = AI_DIR / "models" / "server"
_m = {}


DEFAULT_TAU = {"tau_cnn": 0.9, "tau_c45": 0.9, "target_met_oof": None, "default": True}


def _find(name):
    """Ưu tiên models/server/ (do train_models.bat tạo), sau đó models/ (do main.py của dự án tạo)."""
    for d in (MODEL_DIR, AI_DIR / "models"):
        if (d / name).exists():
            return d / name
    return None


def available():
    return _find("mark_cnn.pt") is not None and _find("hybrid_c45.joblib") is not None


def notes():
    """Ghi chú hiện ở màn quản lý khi mô hình lấy từ nơi khác hoặc dùng ngưỡng mặc định."""
    out = []
    if _find("tau.json") is None:
        out.append("Ngưỡng chuyển sang chờ xác minh đang là mặc định (0,9), chưa hiệu chỉnh. Chạy calibrate_tau.bat để hiệu chỉnh bằng phiếu có nhãn thật.")
    if _find("hybrid_c45.joblib") is not None and _find("hybrid_c45.joblib").parent != MODEL_DIR:
        out.append("Đang dùng mô hình sẵn có trong ballot-validation-ai\\models.")
    return " ".join(out)


def model_hashes():
    """Mã băm SHA-256 của các tệp mô hình, để neo lên chuỗi như main.py của dự án neo hybrid_c45.joblib."""
    import hashlib
    out = {}
    for f in ("mark_cnn.pt", "hybrid_c45.joblib", "tau.json"):
        p = _find(f)
        out[f.replace(".", "_") + "_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest() if p else "mac_dinh"
    return out


def load():
    if _m:
        return _m
    import joblib
    import torch
    from train_cnn import DEVICE, MarkCNN
    net = MarkCNN(48).to(DEVICE)
    net.load_state_dict(torch.load(_find("mark_cnn.pt"), map_location=DEVICE))
    net.eval()
    t = _find("tau.json")
    _m.update(mark=net, c45=joblib.load(_find("hybrid_c45.joblib")),
              tau=json.loads(t.read_text(encoding="utf-8")) if t else DEFAULT_TAU)
    return _m


def infer(data, tpl, boxes):
    """Chạy chuỗi suy luận của dự án trên một ảnh, CHƯA áp ngưỡng tau.
    Trả về dict: ok, why (nếu không căn được ảnh), pred (chỉ số nhãn), p (xác suất có dấu 5 ô),
    cc (độ chắc CNN = ô kém chắc nhất), cc_box (ô đó), cd (xác suất lá cao nhất của C4.5)."""
    from feature_c45 import extract_features
    from preprocess import binarize_fullres, crop_boxes
    from train_cnn import predict_marks
    aligned, ok, why = scan.align(scan.decode(data), tpl, boxes)
    if not ok:
        return {"ok": False, "why": why or "Không căn chỉnh được ảnh"}
    m = load()
    H, W = tpl.shape
    raw = binarize_fullres(aligned)
    top, bot = boxes[0][1], boxes[-1][3]
    lay = {"boxes": [list(b) for b in boxes], "left_band": (boxes[0][0] - 70, top - 6, boxes[0][0] - 24, bot + 6),
           "extra_zone": (boxes[-1][2] + 15, bot + 25, W - 40, bot + 60)}
    fr = extract_features(raw, lay)
    fa = extract_features(scan.added_ink(aligned, tpl), lay)   # hai vùng ngoài ô đo trên mực thêm vào, bỏ chữ in của mẫu
    F = np.asarray([fr[:6] + fa[6:]], dtype=np.float32)
    p = predict_marks(m["mark"], crop_boxes(raw, boxes)[None])
    Hf = np.hstack([F, np.stack([(p > 0.5).sum(1), p.mean(1), p.max(1)], axis=1)]).astype(np.float64)
    proba = m["c45"].predict_proba(Hf)
    cc = float(np.maximum(p, 1.0 - p).min())          # độ chắc CNN = ô kém chắc nhất
    cd = float(np.asarray(proba).max())                # xác suất lá cao nhất của C4.5
    rd = {}                                      # "lưới an toàn": bộ luật nhìn riêng vào dấu nằm ngoài hoặc lưng chừng ô
    rr = scan.classify(aligned, tpl, boxes, 3, True, "", rd)
    flag = rr["label"] == "wrong_mark" or "Dấu nằm lưng chừng ô" in rr["reasons"]   # dấu gạch xóa nhô ra ngoài ô không tính
    return {"ok": True, "pred": int(proba.argmax(1)[0]), "p": p[0], "cc": cc, "cd": cd, "flag": bool(flag),
            "cc_box": int(np.argmin(np.maximum(p[0], 1 - p[0])))}


def process(data, tpl, boxes, mx):
    from config import CFG
    r = infer(data, tpl, boxes)
    if not r["ok"]:
        return {"label": "blank", "marked": [], "conf": 0.0, "pending": True, "reasons": [r["why"]]}
    t = load()["tau"]
    pend = bool(r["cc"] < t["tau_cnn"] or r["cd"] < t["tau_c45"])      # quy tắc OR như decision.is_pending
    reasons = []
    if r["cc"] < t["tau_cnn"]:
        reasons.append(f"CNN không chắc ô {r['cc_box'] + 1} (độ chắc {r['cc']:.2f} < ngưỡng {t['tau_cnn']:.2f})")
    if r["cd"] < t["tau_c45"]:
        reasons.append(f"C4.5 không chắc (xác suất {r['cd']:.2f} < ngưỡng {t['tau_c45']:.2f})")
    label = CFG["labels"][r["pred"]]
    if t.get("rules_flag") and r["flag"] and label != "wrong_mark":
        pend = True
        reasons.append("Bộ luật thấy dấu nằm ngoài hoặc lưng chừng ô trong khi mô hình kết luận khác, cần người kiểm tra")
    return {"label": label, "marked": [i for i in range(len(r["p"])) if r["p"][i] > 0.5],
            "conf": round(min(r["cc"], r["cd"]), 3), "pending": pend, "reasons": reasons}
