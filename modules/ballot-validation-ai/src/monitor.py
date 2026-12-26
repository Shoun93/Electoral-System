"""
MLOPS — GIÁM SÁT:
  * psi()/monitor(): phát hiện lệch phân phối đặc trưng giữa dữ liệu huấn luyện và dữ liệu sản xuất
      PSI = Σ (a − e)·ln(a / e); < 0.1 ổn định, > 0.25 lệch nặng → cân nhắc huấn luyện lại.
  * log_run(): ghi số liệu mỗi lần chạy vào một file JSON (lịch sử thí nghiệm).
  * check_drift(): so sánh số liệu lần chạy mới nhất với trung bình các lần trước; cảnh báo nếu giảm mạnh.
"""
import os

import numpy as np
import pandas as pd

from manifest import append_registry, read_registry

PSI_THRESHOLD = 0.25


def psi(expected, actual, n_bins=10):
    expected, actual = np.asarray(expected, float), np.asarray(actual, float)
    if not expected.size or not actual.size:
        raise ValueError("PSI cần dữ liệu không rỗng")
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, n_bins + 1)))  # bỏ biên trùng
    if len(edges) < 2:
        return 0.0                       # đặc trưng hằng số: không đo được lệch
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.clip(np.histogram(expected, edges)[0] / len(expected), 1e-6, None)
    a = np.clip(np.histogram(actual, edges)[0] / len(actual), 1e-6, None)
    return float(np.sum((a - e) * np.log(a / e)))


def monitor(train_csv, prod_csv):
    tr, pr = (pd.read_csv(p).drop(columns=["label"], errors="ignore") for p in (train_csv, prod_csv))
    if tr.empty or pr.empty:
        raise ValueError("monitor cần dữ liệu: mỗi file ít nhất một dòng và một cột đặc trưng")
    # Thông báo lỗi chỉ nêu tên cột, không nêu giá trị.
    differ = sorted(set(tr.columns) ^ set(pr.columns))
    if differ:
        raise ValueError(f"Hai file khác cột đặc trưng: {', '.join(differ)}")
    for df in (tr, pr):
        for c in df.columns:
            if df[c].dtype.kind not in "iuf" or not np.isfinite(df[c]).all():
                raise ValueError(f"Cột {c} có giá trị không phải số hữu hạn")
    alerts = {c: round(psi(tr[c].values, pr[c].values), 3) for c in tr.columns}
    alerts = {c: v for c, v in alerts.items() if v > PSI_THRESHOLD}
    print(f"DRIFT: {alerts} → cân nhắc huấn luyện lại" if alerts else "Không có drift đáng kể")
    return alerts


def log_run(metrics, path):
    runs = read_registry(path) if os.path.exists(path) else []
    os.makedirs(os.path.dirname(path) or ".", mode=0o700, exist_ok=True)
    return append_registry(path, runs, dict(metrics, run_index=len(runs)))


def check_drift(path, key="hybrid_acc", tol=0.05):
    if "observed_test" in key.lower():      # lời khuyên từ số liệu Test là dùng Test để chọn (OD-16)
        raise ValueError("check_drift không nhận chỉ số của Observed Test")
    runs = read_registry(path)
    past = [r[key] for r in runs[:-1] if key in r]   # lần chạy cũ có thể chưa ghi chỉ số này
    if not past or key not in runs[-1]:
        print("Chưa đủ lịch sử để so sánh.")
        return False
    last = runs[-1][key]
    drop = float(np.median(past)) - last
    warn = drop > tol
    print(f"{key}: lần này={last:.4f}, trung vị trước đó={np.median(past):.4f} → "
          + ("⚠ GIẢM BẤT THƯỜNG, cân nhắc kiểm tra dữ liệu/huấn luyện lại" if warn else "bình thường"))
    return warn
