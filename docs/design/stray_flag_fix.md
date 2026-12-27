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
  Ảnh hưởng Test, phiếu held của fold ngoài và `predict.py`. Điểm validation được tính và lưu cache nhưng không quyết
  định nào dùng; con số 100% ở bảng cho thấy trung bình cờ thế nào. Tỷ lệ cờ trên Test chưa đo. Vì sao trung bình đẩy
  phiếu qua ngưỡng (một mô hình lệch thang, hay cả năm) cũng chưa đo.
- **V2, StrayNet phân biệt kém.** Ngay trên OOF, khoảng 63% phiếu không có dấu ngoài ô bị cờ (suy từ recall 0.95). Riêng
  việc này giới hạn coverage OOF ở 0.307.

**Sửa V1 không đủ để đạt 0.72.** V2 phải được giải quyết.

## 2. Sửa V1 (đã merge, PR #98)

`predict_ensemble` (`src/stray_cnn.py`) trả **trung vị trên** thay cho trung bình: phiếu bị cờ khi và chỉ khi ít nhất
một nửa số mô hình vượt `tau` (5 mô hình: ít nhất 3; số chẵn mà hòa thì cờ, tức chuyển người xem). Cùng thang điểm một
mô hình như lúc chọn ngưỡng.

- Một hàm, dùng chung bởi `main.py` và `predict.py`; hai file đó không đổi. Ensemble MarkCNN giữ nguyên.
- `thresholds.json` không đổi cấu trúc. Cache `stray` mất hiệu lực vì khóa cache có hash mã.
- Suy luận bằng run cũ với mã mới cho tỷ lệ cờ khác run cũ.
- Giới hạn: nếu thang điểm của 5 mô hình khác hẳn nhau thì một ngưỡng chung vẫn kém. Phương án thay thế khi đó: mỗi mô
  hình một ngưỡng chọn trên fold held của nó (đổi nhiều hơn: `decision.py`, `thresholds.json`).

**Điều kiện merge:** chạy đoạn dưới trên laptop (chỉ suy luận trên Validation; không huấn luyện; không ghi gì; không dùng ảnh, điểm hay nhãn Test để tính).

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

Dòng đầu phải là `khop cache run: True`, nếu không thì số đo vô nghĩa. Đề xuất tiêu chí đạt (PM chốt): `median` bị cờ
ít hơn `mean`, và recall của `median` không thấp hơn mô hình có recall thấp nhất trong `model0..4`. Không đạt thì không
merge; xét phương án thay thế.

## 3. V2: kết quả đo sau khi merge và phương án

Số do người vận hành chạy trên máy của mình và chép lại: chỉ suy luận, 250 phiếu Validation (50 phiếu có dấu ngoài ô),
mô hình của run BD-03, cache khớp run cũ. Ngưỡng chung `tau` = 0.1234.

| Mô hình | AUC | Cờ ở `tau` | Recall | Báo nhầm | Báo nhầm ở ngưỡng riêng (recall 0.95) |
|---|---|---|---|---|---|
| model0 | 0.924 | 0.216 | 0.880 | 0.050 | 0.995 |
| model1 | 0.754 | 0.628 | 0.920 | 0.555 | 0.565 |
| model2 | 0.626 | 1.000 | 1.000 | 1.000 | 0.910 |
| model3 | 0.696 | 0.620 | 0.920 | 0.545 | 0.565 |
| model4 | 0.558 | 1.000 | 1.000 | 1.000 | 0.955 |
| trung bình điểm (cũ) | | 1.000 | 1.000 | 1.000 | |
| trung vị (PR #98) | | 0.680 | 1.000 | 0.600 | |

Tiêu chí merge ở mục 2 đạt: trung vị cờ ít hơn trung bình, recall không thấp hơn mô hình thấp nhất.

Kết luận:

- Phần lớn mô hình phân biệt kém (AUC 0.56 đến 0.75). Mỗi mô hình một ngưỡng **không** giải quyết được.
- `model0` khá hơn hẳn, nên đầu vào và kiến trúc hiện tại không phải là không học được. Không chọn riêng `model0` theo
  các số này.
- Ở `model0`, điểm trung vị của phiếu sạch bằng đúng ngưỡng riêng (0.0259): một số phiếu có dấu lạ nhận điểm không
  cao hơn phiếu sạch. Giả thuyết (chưa kiểm): max toàn ảnh rơi vào chữ in giống nhau trên mọi thẻ, che các dấu yếu hơn.
- Vì sao huấn luyện ra kết quả chênh nhau như vậy chưa xác định.

| Phương án | Nội dung | Được | Mất |
|---|---|---|---|
| D (đề xuất thử trước) | Thay StrayNet bằng luật xử lý ảnh: trừ phần in sẵn và ruột ô, đo mực còn lại | Không cần huấn luyện; kiểm được bằng unit test; giải thích được vì sao cờ | Phải căn độ xoay; dấu đè lên chữ in bị bỏ sót; chưa biết có đạt không |
| E | Giữ StrayNet: xóa phần in cố định ở đầu vào, sửa cách huấn luyện | Giữ thiết kế CNN | Mỗi lần thử cần văn bản PM cho phép huấn luyện |

Mốc so sánh cho D: `model0` (recall 0.880, báo nhầm 0.050). Phát triển D trên dữ liệu giả lập sinh mới với seed riêng,
không dùng Validation và Test của seed 42 để chỉnh. Không phương án nào sửa `draw_ballot_template`.

## 4. Kiểm chứng và phép cần có

- Unit: `tests/test_stray_ensemble.py` (đỏ với trung bình, xanh với trung vị). Chưa chứng minh gì về mô hình.
- Đo lại coverage cần một lượt huấn luyện mới: **văn bản PM mới**.
- Observed Test của seed 42 đã được xem. Lượt mới sinh dữ liệu với seed khác; PM chọn seed trước khi chạy.
- Không đổi chính sách sau khi thấy kết quả.

Mẫu văn bản: "Tôi, PM, cho phép <người> chạy một lượt `python main.py` gồm huấn luyện và nested OOF, mã commit <sha>,
máy <máy>, dữ liệu giả lập seed <seed>, hạn <ngày>, chính sách D-18/B2 không đổi."

## 5. Quyết định cần PM

1. Cho phép làm phương án D (chỉ viết mã và đo, không huấn luyện), hay đi thẳng E.
2. Seed và thời hạn cho lượt chạy mới.
