# Đo luật xử lý ảnh trên tám kiểu dấu ngoài ô (W1)

**Đánh giá kỹ thuật trên dữ liệu giả lập.** Mục đích: đo xem một luật xử lý ảnh đơn giản thấy được từng kiểu dấu ngoài
ô của bộ sinh đến đâu (phương án D, [stray_flag_fix.md](../design/stray_flag_fix.md) mục 3).
**Chỉ đo**: không nối vào pipeline, không ra quyết định nào, không duyệt hay đề xuất ngưỡng; StrayNet, C4.5 và
`config.yaml` không đổi.
The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## 1. Luật

1. `binarize_fullres`, rồi xoay mực về tọa độ thẻ theo tâm năm ô trong `boxes.json`.
2. Xóa phần in của `draw_ballot_template` (nới 2 px) và vùng chữ cử tri; bỏ đốm dưới 8 px; nối các mảnh cách dưới 7 px.
3. Mảnh có cạnh dài không quá 56 px: phần ngoài là phần không nằm trong ô chứa nhiều mực nhất của mảnh.
4. Mảnh dài hơn (nhiều nét dính nhau): phần ngoài là phần không nằm trong ô nào.
5. Cờ phiếu khi có một mảnh với ít nhất 40 px ngoài ô và phần ngoài chiếm ít nhất 30%.

Hằng số là của phép đo này, chọn trên seed phát triển 62001, 62002 qua 4 vòng chỉnh, so theo recall trừ báo nhầm.

## 2. Cách chạy

Công cụ: [measure_stray_patterns.py](../../tools/evidence/measure_stray_patterns.py), commit `9625961`, SHA-256
`0f57323d7ebe3d4ae36595432dedc30a0a062b7a5a549f86ad4986facffdd87d`. Chạy đúng một lần trên seed 63001 đến 63008
(mỗi seed 500 phiếu, tổng 4000, sinh sau commit). `<F>` là thư mục font DejaVu, `<d>` là thư mục riêng cho mỗi seed.

```bash
python dataset/generate_dataset.py --out <d> --samples-per-class 100 --seed <seed> --font-dir <F>
python tools/evidence/measure_stray_patterns.py eval.csv <d63001> ... <d63008> --font-dir <F>
```
Kết quả: [W1_stray_patterns_eval_2026-12-28.csv](../evidence/W1_stray_patterns_eval_2026-12-28.csv), SHA-256
`f5adaaab5427d1a08c85b86f2c997c6ef1e5f365c1fb4747be443f80274b5d30`.

Môi trường (venv của phiên làm việc) **khác** `requirements.lock`: Python 3.14.7; numpy 2.5.3 (lock 2.4.6);
opencv-python-headless 5.0.0.93 (lock 5.1.0.95); pillow 12.3.0 (lock 13.0.0). Chưa chạy lại đúng phiên bản trong lock.

## 3. Kết quả

`partial_20` / `partial_80`: 20% / 80% mực nằm ngoài ô. Cột "Phát triển" là 62001, 62002, lạc quan vì hằng số chọn
trên chính dữ liệu đó.

| Kiểu dấu (`wrong_...`) | n | Thấy | Recall | Wilson 95% | Phát triển |
|---|---|---|---|---|---|
| boundary_partial_20 | 81 | 1 | 0.0123 | 0.0022 – 0.0667 | 0.0476 |
| boundary_partial_80 | 79 | 77 | 0.9747 | 0.9123 – 0.9930 | 0.8947 |
| easy_extra_text | 81 | 81 | 1.0000 | 0.9547 – 1.0000 | 1.0000 |
| easy_left_band | 79 | 79 | 1.0000 | 0.9536 – 1.0000 | 1.0000 |
| hard_far_from_boxes | 113 | 113 | 1.0000 | 0.9671 – 1.0000 | 1.0000 |
| hard_near_other_box | 127 | 126 | 0.9921 | 0.9567 – 0.9986 | 1.0000 |
| medium_between_boxes | 116 | 109 | 0.9397 | 0.8807 – 0.9705 | 0.9000 |
| medium_partial_outside | 124 | 123 | 0.9919 | 0.9557 – 0.9986 | 1.0000 |
| **Tổng `wrong_mark`** | 800 | 709 | 0.8862 | 0.8624 – 0.9064 | 0.8750 |

Tổng phụ thuộc tỷ lệ trộn các kiểu. **Con số tổng che việc `partial_20` chỉ thấy 1/81.**

| Phiếu không có dấu ngoài ô | n | Cờ nhầm | Tỷ lệ | Wilson 95% |
|---|---|---|---|---|
| blank | 800 | 35 | 0.0437 | 0.0316 – 0.0602 |
| erased | 800 | 10 | 0.0125 | 0.0068 – 0.0229 |
| multi_mark | 800 | 15 | 0.0187 | 0.0114 – 0.0307 |
| valid | 800 | 17 | 0.0213 | 0.0133 – 0.0338 |
| **Tổng** | 3200 | 77 | 0.0241 | 0.0193 – 0.0300 |

Mốc so sánh `model0` (StrayNet, Validation của BD-03, n=250): recall 0.880, báo nhầm 0.050. Dữ liệu và n khác, nên
đây **không** phải bằng chứng luật này tốt hơn. Mốc này cũng không phải ngưỡng nghiệm thu.

## 4. Giới hạn

- Luật dùng chính bản vẽ của bộ sinh, cùng font, tọa độ ô chính xác. Đây là trường hợp thuận lợi, không nói gì về ảnh
  quét thật. Chưa đo ảnh bị che, co giãn hay méo xiên.
- Không tìm trên phần in và vùng chữ cử tri (x đến 540, y 233 đến 643). Bộ sinh không vẽ kiểu nào vào vùng chữ, nên
  recall không nói gì về dấu ở đó.
- Xóa phần in làm mất trung bình mực của dấu ngoài ô: 52% (between_boxes), 32% (partial_20), 29% (partial_80), 26%
  (partial_outside). Số do người rà soát độc lập đo trên seed phát triển.
- Bước chặn sai font có tác dụng cho cả lượt chạy, không kiểm chắc từng ảnh. Khoảng Wilson coi các phiếu là độc lập.
- Seed 63001 đến 63008 đã dùng. Không dùng lại để chọn bất cứ điều gì.

## 5. Kết luận

Trên 4000 phiếu giả lập của cùng bộ sinh, luật thấy bảy trong tám kiểu với recall từ 0.9397 đến 1.0000, gần như không
thấy `partial_20` (1/81), tổng recall 0.8862 và báo nhầm 0.0241. Kết quả chỉ mô tả luật này trên bản vẽ này. Nó không
phải nghiệm thu và chưa đủ để thay thành phần nào.
Chưa biết, và PM cần trước khi quyết về phương án D:

- Có chấp nhận bỏ sót dấu 20% ngoài ô không (bộ sinh coi đó là dấu sai).
- Luật làm gì trên ảnh quét thật, và trên dấu đè lên chữ in hay vùng chữ cử tri.
- Coverage và các chỉ số nghiệm thu nếu luật được dùng trong pipeline: chưa đo, vì chưa nối.
