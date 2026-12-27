# Vì sao phiếu wrong_mark trông giống phiếu valid với bộ phân loại lai (W2)

Ngày 2026-12-27. **Đánh giá kỹ thuật trên dữ liệu giả lập.** Chỉ phân tích: không huấn luyện, không chọn ngưỡng,
không đổi mã mô hình, cấu hình hay bộ sinh.

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## Câu hỏi

Ở lượt BD-03, 42/100 phiếu `wrong_mark` của Observed Test bị đoán là `valid`, 4 bị đoán là `blank`, 54 đúng. C4.5 nhận 8
đặc trưng cấu trúc và 3 số tổng hợp từ CNN theo ô. Điểm StrayNet chỉ là cờ chuyển duyệt, không vào C4.5. Ngoài ô, chỉ
`left_band_ink` và `extra_zone_ink` nhìn có chủ đích, trên hai vùng cố định. Loại dấu sai nào không để lại dấu vết?

## Cách làm

4 seed 61001–61004, mỗi seed 100 phiếu mỗi nhãn (2000 phiếu, trong đó 400 `wrong_mark`). Không dùng seed 42.
`<F>` là thư mục có `DejaVuSerif.ttf`; `<d>` là thư mục riêng của mỗi seed, ngoài kho Git.

```
python dataset/generate_dataset.py --out <d> --samples-per-class 100 --seed <seed> --font-dir <F>
python tools/evidence/wrong_mark_features.py docs/evidence/W2_wrong_mark_features_2026-12-27.csv \
    <d61001>/data <d61002>/data <d61003>/data <d61004>/data
```

Script dùng đúng `read_gray`, `binarize_fullres`, `extract_features` của dự án. Máy chạy Python 3.14.7, numpy 2.5.3,
OpenCV 5.0.0; khác `requirements.lock` (Python 3.11, numpy 2.4.6, opencv-python-headless 5.1.0.95).

"Vượt vùng" nghĩa là `left_band_ink` hoặc `extra_zone_ink` lớn hơn giá trị lớn nhất của 800 phiếu `valid` và `blank`
(0.0081 và 0.0199). Đây là thước mô tả trên chính dữ liệu này, **không phải ngưỡng đề xuất**.

## Kết quả theo loại (`wrong_mark`)

Số phiếu (tỷ lệ %, khoảng Wilson 95%). "Đếm thừa": `count_ink_boxes` lớn hơn số phiếu bầu thật `n_votes`. "Giống
valid / blank": không vượt vùng và `count_ink_boxes` là 1–3 / 0. AUC là AUC hạng so với `valid`, 0.5 là không phân biệt.

| Loại (case_type) | n | Vượt vùng | Đếm thừa | Giống valid | Giống blank | AUC trái / thêm |
|---|---|---|---|---|---|---|
| easy_left_band | 43 | 43 (100; 92–100) | 0 (0; 0–8) | 0 | 0 | 1.00 / 0.48 |
| easy_extra_text | 37 | 33 (89; 75–96) | 1 (3; 0–14) | 1 (3; 0–14) | 3 (8; 3–21) | 0.51 / 1.00 |
| hard_near_other_box | 60 | 4 (7; 3–16) | 24 (40; 29–53) | 56 (93; 84–97) | 0 | 1.00 / 0.50 |
| hard_far_from_boxes | 60 | 0 (0; 0–6) | 24 (40; 29–53) | 60 (100; 94–100) | 0 | 0.51 / 0.95 |
| medium_between_boxes | 62 | 0 (0; 0–6) | 0 (0; 0–6) | 40 (65; 52–75) | 22 (35; 25–48) | 0.52 / 0.52 |
| medium_partial_outside | 58 | 0 (0; 0–6) | 15 (26; 16–38) | 45 (78; 65–86) | 13 (22; 14–35) | 0.53 / 0.52 |
| boundary_partial_20 | 46 | 0 (0; 0–8) | 40 (87; 74–94) | 44 (96; 86–99) | 2 (4; 1–15) | 0.50 / 0.51 |
| boundary_partial_80 | 34 | 0 (0; 0–10) | 0 (0; 0–10) | 21 (62; 45–76) | 13 (38; 24–55) | 0.64 / 0.48 |
| Tất cả | 400 | 80 (20; 16–24) | 104 (26; 22–31) | 267 (67; 62–71) | 53 (13; 10–17) | 0.65 / 0.62 |

- Số phiếu bầu thật của `wrong_mark` là 0 (143 phiếu) hoặc 1–2 (257 phiếu). Không phiếu nào có 3.
- `total_ink`, `edge_density`, `noise_level`: với sáu loại `between`, `partial_*`, `near`, `far`, AUC từ 0.46 đến 0.59,
  tức gần như không có tín hiệu. `extra_text` có `edge_density` 0.71 và `noise_level` 0.73. Đủ 8 đặc trưng ở file CSV.
- **Dấu nằm phần lớn trong ô (partial_20, 80% mực trong ô):** 40/46 phiếu bị đếm thêm đúng một ô. Phiếu trông như
  `valid` có thêm một phiếu bầu. **partial_80 (20% trong ô):** 0/34 bị đếm; ô đó không vượt mật độ 0.15.
- Ở hai loại `hard` (`near`, `far`), "đếm thừa" 40% **không** do dấu sai: mức `hard` có gạch sửa một phiếu bầu, ô bị gạch
  vẫn có mực nhưng không còn trong `n_votes`. Phiếu `valid` có gạch sửa cũng vậy (41/41). Các loại `partial_*` không có
  gạch sửa, nên phần đếm thừa ở đó là do dấu sai.

## Kết luận

**Đã chứng minh trên dữ liệu này**

- Năm loại `far_from_boxes`, `between_boxes`, `partial_outside`, `partial_20`, `partial_80` không phiếu nào vượt vùng
  (0/260). Hai loại `easy` vượt vùng ở 76/80 phiếu. `near_other_box` chỉ 4/60.
- Với `between_boxes`, `partial_outside`, `partial_20`, hai đặc trưng vùng và ba đặc trưng toàn ảnh gần như không khác
  `valid` (AUC 0.46–0.56). `partial_80` cũng vậy, trừ `left_band_ink` (0.64).
- `count_ink_boxes` tính dấu partial_20 như một ô được đánh.

**Suy luận (chưa đo)**

- Năm loại và phiếu `near_other_box` góp phần lớn vào 42 phiếu BD-03 bị đoán là `valid`.
- MarkCNN học nhãn ô từ `o_co_danh_dau`, gồm ô có phiếu bầu và ô bị gạch; ô chỉ chứa dấu sai được gán "không đánh". Nếu
  CNN học đúng như vậy, `cnn_count_marked` không tính dấu partial_20 và lệch 1 so với `count_ink_boxes`. C4.5 có thể dùng
  độ lệch này qua hai đặc trưng đó. Chưa đo CNN có thực sự làm vậy, cũng chưa biết cây có dùng độ lệch này không.
- Chỉ 4% bị đoán là `blank`, thấp hơn 13% "giống blank" ở bảng. Số "giống blank" chỉ xét số ô đếm được và hai vùng.
  Các phiếu này có thể vẫn khác `blank` ở mật độ ô hoặc xác suất CNN (dấu chạm ô nhưng chưa đủ 0.15), nên C4.5 không
  xếp chúng vào `blank`. Chưa kiểm.

**Khác với dự đoán ban đầu**

- `far_from_boxes` **không** nằm ngoài cả hai vùng. Vùng ghi thêm tên (y khoảng 585–620) chồng lên chỗ vẽ dấu (y
  600–640). AUC 0.95, trung vị 0.0086 so với 0 ở phiếu sạch. Không phiếu nào vượt giá trị lớn nhất của phiếu sạch.
- `near_other_box` cũng có tín hiệu (AUC 0.995) nhưng ít khi vượt thước đó. Lượt thử nhỏ thấy 35/36 phiếu nhóm còn lại
  vượt; ở đây là 80/140. Thước "giá trị lớn nhất" bị vài phiếu sạch kéo lên, nên "không vượt" **không** có nghĩa là
  "không có tín hiệu": cây quyết định có thể cắt ở giá trị thấp hơn.

**Chưa biết**

- 42 phiếu cụ thể của BD-03 **chưa được xem** (thư mục run là dữ liệu riêng). Mọi liên hệ với chúng là suy luận.
- C4.5 của BD-03 đã cắt ở đặc trưng nào; CNN trả xác suất gì trên ô có dấu sai.
- Vì sao một số phiếu sạch có mực trong hai vùng.

## Giới hạn

Một bộ sinh, một mẫu thẻ; kết quả không nói gì về phiếu thật. Khoảng Wilson coi các phiếu là độc lập. AUC xét từng đặc
trưng riêng, không xét kết hợp. Dữ liệu 4 seed này khác dữ liệu của BD-03.

## Nếu muốn đổi mô hình

Tài liệu này không đổi và không đề xuất đổi. Một quyết định như vậy cần: chốt loại dấu nào phải tự phát hiện; phép của
PM cho phiên bản mô hình và lượt huấn luyện mới; chọn đặc trưng và ngưỡng chỉ trên Train/OOF; dữ liệu kiểm mới, vì
Observed Test đã được xem.
