# Đo thử hai đặc trưng mới cho C4.5 (2026-12-29): không đưa vào pipeline

**Chỉ là phép đo trên dữ liệu giả lập.** Pipeline không đổi, không huấn luyện CNN, không dùng Observed Test, không đặt
ngưỡng mới. PM cho phép huấn luyện thử cây C4.5 cho riêng phép đo này.

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## Cách đo

- Mã `13f0adc`. Xác suất ô từ MarkCNN của [lượt 2026-12-29](../evidence/RUN_2026-12-29.md), chỉ suy luận, dùng chung
  cho mọi phương án. Dữ liệu mới, mỗi seed 1750 phiếu: phát triển 65001 đến 65004, đánh giá 66001 đến 66004.
- Hai đặc trưng: (a) cờ của luật dấu ngoài ô; (b) mực ở bốn ô vuông nhỏ ngay ngoài bốn góc ô, để tìm nét gạch chữ X.
- Thiết kế và phương án chính ("cả hai") được khóa trước khi chấm bộ đánh giá; chấm một lần.
- Dùng chính `nested_group_oof` và `select_final` của pipeline. Riêng bước chọn ngưỡng được bỏ các điểm lưới trùng để
  chạy nhanh; tính lại seed 66001 bằng bản gốc cho kết quả trùng khớp.
- Script đo không nằm trong repo.

## Kết quả, gộp bốn bộ đánh giá

Thứ tự: coverage / selective risk / interception. Giới hạn D-18: 0.72 / 0.02 / 0.98.

| Đặc trưng thêm | Fold ngoài | Số bộ đạt cả ba | Mô hình cuối trên phiếu mới | Phiếu không hợp lệ tự đọc thành `valid`, trên phiếu mới |
|---|---|---|---|---|
| Không thêm | 0.6476 / 0.0229 / 0.9936 | 0/4 | 0.7075 / 0.0228 / 0.9943 | 72/12600 |
| Cờ luật | 0.6899 / 0.0222 / 0.9943 | 0/4 | 0.7117 / 0.0234 / 0.9926 | 93/12600 |
| Bốn góc | 0.8070 / 0.0211 / 0.9829 | 2/4 | 0.8084 / 0.0199 / 0.9821 | 226/12600 |
| Cả hai | 0.8119 / 0.0179 / 0.9824 | 4/4 | 0.8138 / 0.0190 / **0.9780** | **277/12600** |

"Phiếu mới" là mô hình chọn trên một bộ, áp lên ba bộ còn lại, nên mỗi phiếu được chấm ba lần.

## Vì sao "4/4" không dùng được

**Đặc trưng bốn góc nhận ra cách vẽ của bộ sinh, không nhận ra nét gạch.** Bộ sinh luôn gạch bằng chữ X vượt ra ngoài
góc ô 4 hoặc 6 px, đúng chỗ đặc trưng này nhìn. Thử các kiểu gạch khác trên cả năm ô, 100 phiếu mỗi kiểu, nhãn hình học
đều là `erased`; mô hình chọn trên seed 66002:

| Kiểu gạch | Không thêm: đoán `erased` | Không thêm: chuyển duyệt | Cả hai: đoán `erased` | Cả hai: chuyển duyệt |
|---|---|---|---|---|
| X vượt góc 4 px (như bộ sinh) | 87 | 81 | 100 | 0 |
| X vượt góc 2 px | 88 | 80 | **3** | 0 |
| X vừa chạm góc | 89 | 80 | **0** | 0 |
| Một đường chéo | 65 | 98 | **0** | 0 |
| Một đường ngang | 60 | 99 | **0** | 0 |
| Hai đường ngang | 85 | 100 | **0** | 0 |
| Nét nguệch ngoạc trong ô | 99 | 1 | **0** | 0 |

Khi sai, phương án "cả hai" đoán `multi_mark` và tự quyết, không chuyển duyệt. Người đo và người soát
độc lập (đều là agent) chạy riêng với hai seed vẽ khác nhau, cùng kết luận; bảng trên là số của người đo.

Các lý do khác:

- Bố cục lệch 1 px theo chiều ngang đưa selective risk từ 0.016 lên 0.048 (seed 66001; chỉ người soát đo).
- Phiếu không hợp lệ tự đọc thành `valid` tăng gần 4 lần so với không thêm.
- Trên phiếu mới, interception gộp là 0.9780, dưới giới hạn. Ở fold ngoài, biên so với giới hạn rất mỏng.
- Ngưỡng tin cậy gần như không còn tác dụng, nên không còn gì để siết khi rủi ro tăng.

## Kết luận

- Không thêm đặc trưng nào. Chỉ thêm cờ luật cũng không đạt bộ nào.
- Bộ sinh hiện chỉ có một kiểu gạch, nên kết quả về `erased` trên dữ liệu này không nói được gì về các kiểu gạch khác.
  Muốn làm tiếp thì đa dạng kiểu gạch trong bộ sinh trước, rồi mới thiết kế đặc trưng. Việc đó cần PM cho phép.
- **Chưa đo:** ảnh quét thật; sai lệch bố cục với các đặc trưng còn lại; huấn luyện lại MarkCNN cùng đặc trưng mới.
