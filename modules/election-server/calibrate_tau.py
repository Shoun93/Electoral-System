"""
Hiệu chỉnh ngưỡng tau (chuyển sang chờ xác minh) bằng CHÍNH đường chạy của máy chủ trên phiếu có nhãn thật.
Dùng nhãn trong ballot-validation-ai/data/labels/all.csv (chỉ lấy phiếu thuộc tập test) và hàm select_tau của dự án:
chọn tau để bắt được >= 98% phiếu không hợp lệ (NFR-10) mà vẫn tự phân loại nhiều phiếu nhất.
Chạy trong thư mục election-server:
    .venv\\Scripts\\python.exe calibrate_tau.py ..\\..\\mau_phieu_trong.png [số phiếu, mặc định 300] [mục tiêu bắt phiếu không hợp lệ, vd 0.95]
Ghi ballot-validation-ai/models/server/tau.json. Sau đó khởi động lại máy chủ.
"""
import csv
import json
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AI = HERE.parent / "ballot-validation-ai"
sys.path.insert(0, str(AI / "src"))

import numpy as np  # noqa: E402

import bridge  # noqa: E402
import scan  # noqa: E402
from config import CFG  # noqa: E402

if len(sys.argv) < 2:
    sys.exit(__doc__)
n = int(sys.argv[2]) if len(sys.argv) > 2 else 300
target = float(sys.argv[3]) if len(sys.argv) > 3 else float(CFG.get("decision", {}).get("nfr10_target", 0.98))
tpl, boxes = scan.prepare(open(sys.argv[1], "rb").read(), 5)
labels = CFG["labels"]
rows = [r for r in csv.DictReader(open(AI / "data" / "labels" / "all.csv", encoding="utf-8")) if r["split"] == "test"]
random.Random(0).shuffle(rows)
y, pred, cc, cd, flag, fail = [], [], [], [], [], 0
for i, r in enumerate(rows[:n], 1):
    path = AI / "data" / "raw" / r["file"]
    if not path.exists():
        continue
    res = bridge.infer(path.read_bytes(), tpl, boxes)
    y.append(labels.index(r["label"]))
    if res["ok"]:
        pred.append(res["pred"]); cc.append(res["cc"]); cd.append(res["cd"]); flag.append(res.get("flag", False))
    else:                                          # không căn được ảnh: luôn chờ xác minh
        pred.append(0); cc.append(0.0); cd.append(0.0); flag.append(False); fail += 1
    if i % 25 == 0:
        print(f"  đã chạy {i}/{min(n, len(rows))} phiếu…", flush=True)
if len(y) < 20:
    sys.exit("Quá ít phiếu có nhãn để hiệu chỉnh. Kiểm tra data\\raw và data\\labels\\all.csv.")
y, pred, cc, cd, flag = map(np.array, (y, pred, cc, cd, flag))
ok = pred == y
WM = labels.index("wrong_mark")
flag = flag & (pred != WM)                      # lưới an toàn chỉ cần khi mô hình KHÔNG kết luận wrong_mark
print(f"\nSố phiếu: {len(y)} | không căn được ảnh: {fail} | độ chính xác nhãn của mô hình qua đường chạy của máy chủ: {ok.mean():.3f}")
for k, name in enumerate(labels):
    m = y == k
    if m.any():
        print(f"  {name:11s} n={m.sum():3d} đúng={ok[m].mean():.2f} | độ chắc CNN trung vị={np.median(cc[m]):.2f} | xác suất C4.5 trung vị={np.median(cd[m]):.2f}")
print(f"Phiếu có độ chắc CNN < 0,9: {(cc < .9).mean():.0%} | xác suất C4.5 < 0,9: {(cd < .9).mean():.0%} | bộ luật thấy dấu ngoài ô mà mô hình kết luận khác: {flag.mean():.0%} (trong đó phiếu wrong_mark thật: {(flag & (y == WM)).sum()}/{(y == WM).sum()}, phiếu khác: {(flag & (y != WM)).sum()})")
if flag.any():
    print("  cờ theo nhãn thật:", {labels[k]: int((flag & (y == k)).sum()) for k in range(len(labels)) if (flag & (y == k)).any()})


def report(y, pred, pending):
    """Chỉ số như decision.screening_report của dự án (tự cài để không phụ thuộc phiên bản decision.py)."""
    inv = y != 0
    flagged = inv & (pending | (pred != 0))
    auto = ~pending
    return {"invalid_screening_recall": float(flagged.sum()) / max(int(inv.sum()), 1), "coverage": float(auto.mean()),
            "referral_rate": float(pending.mean()), "selective_risk": float((auto & (pred != y)).sum()) / max(int(auto.sum()), 1)}


def select_tau(y, pred, conf_cnn, conf_c45, target, step=0.01, margin=0.01):
    """Lưới (tau_cnn, tau_c45): đạt bắt phiếu không hợp lệ >= target. Trong các lựa chọn tự phân loại chỉ kém mức cao nhất
    tối đa `margin` (1 điểm %), lấy ngưỡng CAO NHẤT (thận trọng nhất) để còn biên an toàn khi gặp phiếu khác với phiếu hiệu chỉnh.
    Không đạt target thì lấy lựa chọn bắt nhiều phiếu không hợp lệ nhất."""
    cands = []
    for tc in np.round(np.arange(0.5, 1.0 + 1e-9, step), 4):
        for td in np.round(np.arange(0.0, 1.0 + 1e-9, step), 4):
            cands.append((tc, td, report(y, pred, (conf_cnn < tc) | (conf_c45 < td))))
    feas = [c for c in cands if c[2]["invalid_screening_recall"] >= target]
    if feas:
        best = max(c[2]["coverage"] for c in feas)
        tc, td, r = max((c for c in feas if c[2]["coverage"] >= best - margin), key=lambda c: (c[0] + c[1], c[2]["coverage"]))
    else:
        tc, td, r = max(cands, key=lambda c: (c[2]["invalid_screening_recall"], c[2]["coverage"]))
    return {"tau_cnn": float(tc), "tau_c45": float(td), "target_met_oof": bool(feas), "oof": r}


def line(tag, t):
    r = t["oof"]
    print(f"  {tag:38s} tau_cnn={t['tau_cnn']:<4} tau_c45={t['tau_c45']:<4} | đạt mục tiêu: {'có' if t['target_met_oof'] else 'KHÔNG'} | tự phân loại {r['coverage']:.0%} | bắt phiếu không hợp lệ {r['invalid_screening_recall']:.1%} | sai trong phiếu tự phân loại {r['selective_risk']:.1%}")


tau_a = select_tau(y, pred, cc, cd, target=target)                       # chỉ dùng độ tin cậy của mô hình
tau_b = select_tau(y, pred, np.where(flag, 0.0, cc), cd, target=target)  # thêm lưới an toàn: phiếu bị cờ luôn chờ xác minh
print("\nSo sánh hai cách:")
line("A. chỉ ngưỡng của mô hình", tau_a)
line("B. thêm lưới an toàn của bộ luật", tau_b)
use_flag = tau_b["oof"]["coverage"] > tau_a["oof"]["coverage"] + 0.01
tau = tau_b if use_flag else tau_a
tau["rules_flag"] = bool(use_flag)
print(f"\nChọn: {'B (có lưới an toàn)' if use_flag else 'A (chỉ ngưỡng của mô hình)'} | tau_cnn={tau['tau_cnn']} tau_c45={tau['tau_c45']}")
n_inv = int((y != 0).sum())
miss = int(round((1 - tau["oof"]["invalid_screening_recall"]) * n_inv))
print(f"\nLưu ý thống kê: trên {n_inv} phiếu không hợp lệ có {miss} phiếu lọt. " + (
    f"Khi sót 0 phiếu, với độ tin cậy 95% tỉ lệ sót thật chỉ chắc chắn dưới khoảng {3 / max(n_inv, 1):.1%} (không phải 0%)." if miss == 0 else
    "Con số này chỉ là ước lượng từ mẫu hiệu chỉnh."))
print("\nĐánh đổi giữa mục tiêu bắt phiếu không hợp lệ và tỉ lệ tự phân loại (cùng cách đã chọn):")
for tg in (0.90, 0.95, 0.98, 0.99):
    line(f"mục tiêu bắt >= {tg:.0%}", select_tau(y, pred, np.where(flag, 0.0, cc) if use_flag else cc, cd, target=tg))
if ok.mean() < 0.8:
    print("\nCẢNH BÁO: độ chính xác thấp. Mô hình có thể không khớp với ảnh qua đường chạy này; hãy gửi kết quả cho người hỗ trợ trước khi dùng.")
out = AI / "models" / "server"
out.mkdir(parents=True, exist_ok=True)
tau.update(calibrated_on=int(len(y)), source="calibrate_tau.py (đường chạy của máy chủ)", target_used=target)
(out / "tau.json").write_text(json.dumps(tau, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"\nĐã ghi {out / 'tau.json'}. Hãy khởi động lại máy chủ.")
