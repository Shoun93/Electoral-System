# Vì sao phiếu wrong_mark trông giống phiếu valid với bộ phân loại lai (W2)

Ngày 2026-12-27. **Đánh giá kỹ thuật trên dữ liệu giả lập.** Chỉ phân tích: không huấn luyện, không chọn ngưỡng,
không đổi mã mô hình, cấu hình hay bộ sinh.

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## Câu hỏi

Ở lượt BD-03, 42/100 phiếu `wrong_mark` của Observed Test bị đoán là `valid`, 4 là `blank`, 54 đúng. C4.5 nhận 8 đặc
trưng cấu trúc và 3 số từ CNN theo ô; điểm StrayNet chỉ là cờ chuyển duyệt. Ngoài ô, chỉ `left_band_ink` và
`extra_zone_ink` nhìn có chủ đích, trên hai vùng cố định. Loại dấu sai nào không để lại dấu vết?

## Cách làm

4 seed 61001–61004, mỗi seed 100 phiếu mỗi nhãn (2000 phiếu, 400 `wrong_mark`). Không dùng seed 42. `<F>` là thư mục
có `DejaVuSerif.ttf`; `<d>` là thư mục riêng của mỗi seed, ngoài kho Git.

```
python dataset/generate_dataset.py --out <d> --samples-per-class 100 --seed <seed> --font-dir <F>
python tools/evidence/wrong_mark_features.py docs/evidence/W2_wrong_mark_features_2026-12-27.csv \
    <d61001>/data <d61002>/data <d61003>/data <d61004>/data
```

Script dùng đúng `read_gray`, `binarize_fullres`, `extract_features` của dự án. Python 3.14.7, numpy 2.5.3, OpenCV
5.0.0; khác `requirements.lock` (Python 3.11, numpy 2.4.6, opencv-python-headless 5.1.0.95).

"Vượt p99": `left_band_ink` hoặc `extra_zone_ink` lớn hơn phân vị 99 của chính đặc trưng đó trên 800 phiếu `valid` và
`blank` (0.0018 và 0.0027). Đây là thước mô tả trên dữ liệu này, **không phải ngưỡng đề xuất**; 13/800 phiếu sạch vượt.
p99 cũng đổi mạnh giữa các seed (trái 43 lần, 0.00009–0.0040; thêm 21 lần); nó chỉ hơn giá trị lớn nhất ở chỗ, khi gộp
800 phiếu sạch, không phụ thuộc vào một hai phiếu. Tính p99 riêng từng seed thì kết luận không đổi: "giống valid" là 157
thay vì 164 (bốn loại dấu vết yếu 142 thay vì 147), `near` và `far` vượt ở 53 và 52 phiếu.

## Kết quả theo loại (`wrong_mark`)

Số phiếu (tỷ lệ %, khoảng Wilson 95%). "Đếm thừa": `count_ink_boxes` lớn hơn số phiếu bầu `n_votes`. "Giống valid /
blank": không vượt p99 và `count_ink_boxes` là 1–3 / 0. AUC hạng so với `valid`, 0.5 là không phân biệt.

| Loại (case_type) | n | Vượt p99 | Đếm thừa | Giống valid | Giống blank | AUC trái / thêm |
|---|---|---|---|---|---|---|
| easy_left_band | 43 | 43 (100; 92–100) | 0 | 0 | 0 | 1.00 / 0.48 |
| easy_extra_text | 37 | 37 (100; 91–100) | 1 | 0 | 0 | 0.51 / 1.00 |
| hard_near_other_box | 60 | 53 (88; 78–94) | 24 (40; 29–53) | 7 (12; 6–22) | 0 | 1.00 / 0.50 |
| hard_far_from_boxes | 60 | 50 (83; 72–91) | 24 (40; 29–53) | 10 (17; 9–28) | 0 | 0.51 / 0.95 |
| medium_between_boxes | 62 | 0 (0; 0–6) | 0 | 40 (65; 52–75) | 22 (35; 25–48) | 0.52 / 0.52 |
| medium_partial_outside | 58 | 1 (2; 0–9) | 15 (26; 16–38) | 44 (76; 63–85) | 13 (22; 14–35) | 0.53 / 0.52 |
| boundary_partial_20 | 46 | 0 (0; 0–8) | 40 (87; 74–94) | 44 (96; 85–99) | 2 (4; 1–15) | 0.50 / 0.51 |
| boundary_partial_80 | 34 | 3 (9; 3–23) | 0 | 19 (56; 39–71) | 12 (35; 21–52) | 0.64 / 0.48 |
| Tất cả | 400 | 187 (47; 42–52) | 104 (26; 22–31) | 164 (41; 36–46) | 49 (12; 9–16) | 0.65 / 0.62 |

- `n_votes` của `wrong_mark` là 0 (143 phiếu) hoặc 1–2 (257 phiếu).
- `total_ink`, `edge_density`, `noise_level`: sáu loại trừ hai loại `easy` có AUC 0.46–0.59, gần như không có tín hiệu.
  `extra_text` có 0.71 (`edge_density`) và 0.73 (`noise_level`). Đủ 8 đặc trưng ở file CSV.
- **partial_20 (80% mực trong ô):** 40/46 bị đếm thêm một ô, trông như `valid` có thêm một phiếu bầu.
  **partial_80 (20% trong ô):** 0/34 bị đếm.
- Đếm thừa ở `near` và `far` **không** do dấu sai: khoảng 40% phiếu ở hai loại này (24/60 mỗi loại) có gạch
  sửa một phiếu bầu; ô bị gạch còn mực nhưng không nằm trong `n_votes` (`valid` có gạch sửa cũng vậy, 41/41). Các loại `partial_*` không có gạch sửa.

## Kết luận

**Đã chứng minh trên dữ liệu này**

- Bốn loại hầu như không để lại dấu vết ở hai vùng: `between_boxes`, `partial_outside`, `partial_20` (AUC 0.50–0.53), và
  `partial_80` chỉ để lại yếu (trái 0.64; 3/34 vượt p99).
- `far_from_boxes` và `near_other_box` **có** dấu vết rõ nhưng nhỏ (AUC 0.95 và 0.995; 83% và 88% vượt p99). Vùng ghi
  thêm tên (y khoảng 585–620) chồng lên chỗ vẽ dấu `far` (y 600–640).
- Hai loại `easy` để lại dấu vết rõ (80/80 vượt p99).
- `count_ink_boxes` tính dấu partial_20 như một ô được đánh.

**Suy luận (chưa đo)**

- Bốn loại trên chiếm 147/164 phiếu "giống valid" và có thể góp phần lớn vào 42 phiếu của BD-03. `near` và `far` không
  tính chắc được vào hay ra: còn tùy C4.5 cắt hai đặc trưng vùng ở đâu.
- MarkCNN học ô có phiếu bầu hoặc bị gạch là "đánh" (`o_co_danh_dau`); ô chỉ chứa dấu sai là "không đánh". Nếu CNN học
  đúng thế, `cnn_count_marked` lệch 1 so với `count_ink_boxes` ở partial_20. Chưa biết cây có dùng độ lệch này không.
- BD-03 chỉ đoán `blank` 4%, thấp hơn 12% "giống blank". Các phiếu này có thể vẫn khác `blank` ở mật độ ô hoặc xác suất
  CNN. Chưa kiểm.

**Chưa biết**

- 42 phiếu cụ thể của BD-03 **chưa được xem** (thư mục run là dữ liệu riêng). Mọi liên hệ với chúng là suy luận.
- C4.5 của BD-03 cắt đặc trưng nào, ở đâu.
- Vì sao một số phiếu sạch có mực trong hai vùng. 13 phiếu sạch vượt p99 thuộc nhiều `case_type` (`valid` và `blank`,
  nhiều mức khó), không riêng một loại. Nguyên nhân chưa kiểm.

## Giới hạn

Một bộ sinh, một mẫu thẻ; không nói gì về phiếu thật. Khoảng Wilson coi các phiếu là độc lập. AUC xét từng đặc trưng
riêng. Dữ liệu 4 seed này khác dữ liệu của BD-03.

## Nếu muốn đổi mô hình

Tài liệu này không đổi và không đề xuất đổi. Quyết định như vậy cần: chốt loại dấu nào phải tự phát hiện; phép của PM cho
phiên bản mô hình và lượt huấn luyện mới; chọn đặc trưng, ngưỡng chỉ trên Train/OOF; dữ liệu kiểm mới.
