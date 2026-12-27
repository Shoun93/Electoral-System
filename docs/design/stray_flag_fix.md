# Thiết kế: cờ dấu ngoài ô chặn coverage (sau lượt BD-03)

**Đánh giá kỹ thuật trên dữ liệu giả lập.** Không đổi chính sách D-18/B2, ngưỡng nghiệm thu, nhãn hay quyền riêng tư.
The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## 1. Hiện trạng

Số đo do người vận hành chép từ run `20261227T063750Z-44eeebdc` ([hồ sơ](../evidence/RUN_BD03_2026-12-27.md)).

| Quan sát | Số |
|---|---|
| Phiếu bị cờ dấu ngoài ô, OOF Train (một mô hình mỗi phiếu) | 69.3% |
| Phiếu bị cờ, Validation (trung bình 5 mô hình) | 100% |
| Phiếu thật sự có dấu ngoài ô (`wrong_mark`, theo bộ sinh) | 20% |
| Coverage OOF / Observed Test / yêu cầu | 0.281 / 0.0 / 0.72 |

Hai vấn đề:

- **V1, lệch cách chấm.** `tau_stray` chọn trên điểm của một mô hình, rồi áp cho trung bình 5 mô hình.
  Ảnh hưởng validation, Test, phiếu held của fold ngoài và `predict.py`. Vì sao trung bình đẩy 100% phiếu qua ngưỡng
  (một mô hình lệch thang, hay cả năm) chưa đo.
- **V2, StrayNet phân biệt kém.** Ngay trên OOF, khoảng 63% phiếu không có dấu ngoài ô bị cờ (suy từ recall 0.95). Riêng
  việc này giới hạn coverage OOF ở 0.307.

**Sửa V1 không đủ để đạt 0.72.** V2 phải được giải quyết.

## 2. Sửa V1 (đã viết mã, chưa kiểm trên mô hình thật)

`predict_ensemble` (`src/stray_cnn.py`) trả **trung vị** thay cho trung bình. Với 5 mô hình, `trung vị >= tau` tương
đương ít nhất 3 mô hình vượt `tau`, tức cùng thang điểm một mô hình như lúc chọn ngưỡng.

- Một hàm, dùng chung bởi `main.py` và `predict.py`; hai file đó không đổi. Ensemble MarkCNN giữ nguyên.
- `thresholds.json` không đổi cấu trúc. Cache `stray` mất hiệu lực vì khóa cache có hash mã.
- Suy luận bằng run cũ với mã mới cho tỷ lệ cờ khác run cũ.
- Giới hạn: nếu thang điểm của 5 mô hình khác hẳn nhau thì một ngưỡng chung vẫn kém. Phương án thay thế khi đó: mỗi mô
  hình một ngưỡng chọn trên fold held của nó (đổi nhiều hơn: `decision.py`, `thresholds.json`).

**Điều kiện merge:** chạy đoạn dưới trên laptop (chỉ suy luận trên Validation; không huấn luyện, không đọc Test).

```bash
cd ~/Electoral-System/modules/ballot-validation-ai
~/es311/bin/python - <<'PY'
import csv, os, sys
sys.path.insert(0, "src")
import numpy as np, torch
from preprocess import CFG, abspath, split_train_val
from stray_cnn import StrayNet, load_inputs, predict
base = os.path.expanduser("~/electoral-local/results/")
ckpt = base + "runs/20261227T063750Z-44eeebdc/models/stray_cnn.pt"
with np.load(abspath(CFG["data"]["processed_npz"])) as d:          # chỉ đọc
    data = {k: d[k] for k in ("split", "groups", "y", "files")}
files = data["files"][split_train_val(data, seed=42)["val"]]
rows = {r["file"]: r for r in csv.DictReader(open(abspath(CFG["data"]["labels_csv"]), encoding="utf-8"))}
y = np.array([int(rows[str(f)]["n_strays"]) > 0 for f in files])
X = load_inputs(files, abspath(CFG["data"]["raw_dir"]))
P = []
for state in torch.load(ckpt, map_location="cpu", weights_only=True):
    m = StrayNet(); m.load_state_dict(state); P.append(predict(m.eval(), X))
P = np.stack(P); tau = 0.12341123074293137
with np.load(base + "cache/stray_probs.npz") as c:                # đúng phiếu, đúng mô hình của run cũ?
    print("khop cache run:", np.allclose(P.mean(0), c["va"][:, 0], atol=1e-4), "| n =", len(y), "| co stray =", int(y.sum()))
for name, p in [(f"model{i}", p) for i, p in enumerate(P)] + [("mean", P.mean(0)), ("median", np.median(P, 0))]:
    f = p >= tau
    print(f"{name:7s} flagged={f.mean():.3f} recall={f[y].mean():.3f} false_alarm={f[~y].mean():.3f}")
PY
```

Dòng đầu phải là `khop cache run: True`, nếu không thì số đo vô nghĩa. Đạt nếu `median` bị cờ gần mức từng mô hình (không còn 100%) và recall không thấp hơn mức trung bình của 5 mô hình.
Không đạt thì không merge; xét phương án thay thế.

## 3. V2: phương án, chưa viết mã

Nguyên nhân chưa xác định. Giả thuyết theo mã:

1. StrayNet không biết vị trí ô: tích chập bất biến tịnh tiến, lấy max toàn ảnh, vùng nhìn nhỏ (vài chục pixel ảnh
   gốc). Dấu trong ô và ngoài ô trông giống nhau.
2. CLAHE + Otsu rồi max-pool 4×4 có thể biến nhiễu nền thành điểm mực.

| Phương án | Nội dung | Được | Mất |
|---|---|---|---|
| A (đề xuất) | Xóa mực bên trong 5 ô trước khi đưa vào StrayNet; chỉ còn mực ngoài ô | Bài toán đơn giản hơn nhiều; vẫn giữ phần dấu lấn ra ngoài | Phụ thuộc vị trí ô: chạy `predict.py` không kèm `--layout` sẽ sai hơn |
| B | Thêm hai kênh tọa độ vào đầu vào | Không phụ thuộc layout | Mạng vẫn phải tự học vị trí ô từ khoảng 1400 ảnh mỗi fold |
| C | Lọc nhiễu trước max-pool | Rẻ | Có thể xóa nét mảnh 3 đến 5 px |

Kiểm giả thuyết 2 không cần huấn luyện: đếm mực ngoài ô trên phiếu `valid` của Train.

## 4. Kiểm chứng và phép cần có

- Unit: `tests/test_stray_ensemble.py` (đỏ với trung bình, xanh với trung vị). Chưa chứng minh gì về mô hình.
- Đo lại coverage cần một lượt huấn luyện mới: **văn bản PM mới**.
- Observed Test của seed 42 đã được xem. Lượt mới sinh dữ liệu với seed khác; PM chọn seed trước khi chạy.
- Không đổi chính sách sau khi thấy kết quả.

Mẫu văn bản: "Tôi, PM, cho phép <người> chạy một lượt `python main.py` gồm huấn luyện và nested OOF, mã commit <sha>,
máy <máy>, dữ liệu giả lập seed <seed>, hạn <ngày>, chính sách D-18/B2 không đổi."

## 5. Quyết định cần PM

1. Merge sửa V1 sau khi đoạn kiểm đạt.
2. Chọn phương án V2 (đề xuất A).
3. Seed và thời hạn cho lượt mới.
