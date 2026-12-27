"""
Huấn luyện và LƯU mô hình cho máy chủ election-server (CNN theo ô + C4.5 lai + ngưỡng tau).
Cách dễ nhất: nhấp đúp train_models.bat (tự cài thư viện AI, chép file này sang ballot-validation-ai rồi chạy).
Hoặc chép file này vào modules/ballot-validation-ai/ rồi chạy trong thư mục đó:  python train_server_models.py
Kết quả ghi vào models/server/. Không huấn luyện CNN toàn ảnh (không học được). Chạy CPU có thể mất khá lâu.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

import joblib
import numpy as np
import torch

from config import CFG, abspath
from decision import confidences, oof_c45_proba, select_tau
from feature_c45 import FEATURE_NAMES
from preprocess import generate_synthetic_ballots, load_dataset, split_train_val
from train_c45 import train_c45
from train_cnn import oof_mark_probs, predict_marks, train_mark_cnn

NAMES = FEATURE_NAMES + ["cnn_count_marked", "cnn_mean_prob", "cnn_max_prob"]


def hybrid(F, p):
    return np.hstack([F, np.stack([(p > 0.5).sum(1), p.mean(1), p.max(1)], axis=1)]).astype(np.float64)


def main():
    if not os.path.exists(abspath(CFG["data"]["labels_csv"])):
        generate_synthetic_ballots()
    d = load_dataset()
    idx = split_train_val(d)
    tr, va = idx["train"], idx["val"]
    F, C, M, y, G = d["F"], d["C"], d["M"], d["y"], d["groups"]
    p_tr = oof_mark_probs(C[tr], M[tr], groups=G[tr], strat=y[tr])
    mark = train_mark_cnn(C[tr], M[tr])
    p_va = predict_marks(mark, C[va])
    H_tr, H_va = hybrid(F[tr], p_tr), hybrid(F[va], p_va)
    c45 = train_c45(H_tr, y[tr], H_va, y[va], feature_names=NAMES, save=False)
    proba = oof_c45_proba(H_tr, y[tr], G[tr])
    cc, cd = confidences(p_tr, proba)
    tau = select_tau(y[tr], proba.argmax(1), cc, cd)
    out = abspath(os.path.join("models", "server"))
    os.makedirs(out, exist_ok=True)
    torch.save(mark.state_dict(), os.path.join(out, "mark_cnn.pt"))
    joblib.dump(c45, os.path.join(out, "hybrid_c45.joblib"))
    with open(os.path.join(out, "tau.json"), "w", encoding="utf-8") as f:
        json.dump(tau, f, ensure_ascii=False, indent=1)
    print("Đã lưu mô hình vào", out, "| tau:", tau["tau_cnn"], tau["tau_c45"], "| đạt NFR-10 trên OOF:", tau["target_met_oof"])


if __name__ == "__main__":
    main()
