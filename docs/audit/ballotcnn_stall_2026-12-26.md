# `BallotCNN`: cú nhảy loss sau bước Adam đầu, và val_acc 0.200 của lần chạy cũ (WP-D1, 2026-12-26)

**Đọc trước:** bản gốc **cũng đạt** phép thử học năm lớp; chỉ phép thử cú nhảy loss phân biệt được hai bản. Thay đổi này chặn cú nhảy đó, chưa chứng minh được nguyên nhân của 0.200 và chưa chứng minh bản mới học tốt hơn.

**Phạm vi:** chỉ tối ưu module `BallotCNN` trên tối đa 64 ảnh tổng hợp (bộ sinh của repo, 60 ảnh, seed 7, thư mục tạm; thêm tensor dựng tay 5 hoặc 20 ảnh cho phép thử, phép dò cỡ dấu và kiểm tra độc lập), CPU, lr 0.001 theo `config.yaml`, dropout 0.3 cố định trong `train_cnn.py`. Không gọi hàm huấn luyện có cổng, không lưu checkpoint. Kết quả trên tập đầy đủ: **NOT RUN**.

## Nguyên nhân: sụp sau bước Adam đầu đã tái hiện; việc nó gây ra 0.200 của lần chạy cũ là giải thích có cơ sở nhất, chưa chứng minh

Lớp `Linear(50176, 128)` nhận đầu vào đều không âm (sau ReLU và MaxPool). Bước Adam đầu dịch mỗi trọng số khoảng `lr`, nên tổng trên 50.176 đầu vào dịch mạnh cùng một hướng: loss huấn luyện nhảy 1.68 → 28.8 (seed 0), giá trị trước ReLU trung bình tụt đến khoảng −53, tỷ lệ đơn vị chết tăng từ 0.38–0.42 lên 0.91–0.98 sau 20 bước, và ở bước 20 (eval mode) bản gốc chỉ đoán 4, 2 và 1 lớp (seed 0/1/42).

Đầu ra chỉ cố định tuyệt đối khi cả 128 đơn vị đều chết: tỷ lệ chết 1.00 (seed 42, 60 ảnh, 60 bước) cho accuracy đúng 0.20. Khi còn đơn vị sống, bản gốc vẫn có thể học. Kiểm tra độc lập (20 ảnh tổng hợp dễ, 224×224, seed 3/4/5) lặp lại cú nhảy loss (1.6 → 23–35) và tỷ lệ chết 0.84–0.92, nhưng sau 90 bước **cả bản gốc lẫn bản sửa** đạt accuracy 1.0 ở eval mode; ở 25 bước (seed 3/4) bản gốc đạt 0.20 / 0.20 (một lớp), bản sửa 0.70 / 0.20.

**Để kết luận**, lần chạy đầy đủ được cấp phép phải ghi, cho từng epoch và cho cả bản gốc lẫn bản sửa: tỷ lệ đơn vị ReLU chết của lớp 128 và loss huấn luyện. Loss của lần chạy cũ đứng ở ln 5 (`baseline_results.md`), khớp với việc mọi đơn vị đã chết.

| Giả thuyết | Phép đo (một yếu tố mỗi lần) | Kết quả |
|---|---|---|
| Dải giá trị đầu vào | min 0, max 1, trung bình 0.054 | đúng thiết kế; không phải lỗi |
| Nối nhãn sai | đọc mã; bản sửa học đúng 20/20 ảnh sau 80 bước | không |
| lr quá lớn | 1e-4 và 1e-5, 3 seed, 20 bước | nhẹ hơn nhưng accuracy vẫn 0.20 |
| Augmentation | tắt, 3 seed | vẫn chết 0.90–0.95, accuracy 0.20–0.27 |
| Dropout | p = 0, 3 seed | vẫn sụp |
| BatchNorm train/eval | GroupNorm thay BatchNorm; ước lượng lại thống kê BN | GroupNorm vẫn chết 0.99. Thống kê BN trễ gây lệch eval/train khi mới vài chục bước, không gây sụp |
| Batch cuối nhỏ | 20 ảnh, batch 18 + 2, 30 bước | bản gốc vẫn sụp (loss tối đa 35) |
| Dấu quá nhỏ ở 224 | ô khoảng 7×10 px; thử dấu 24×24 | dấu lớn hơn vẫn làm loss nhảy 13–19 |
| **ReLU chết sau bước Adam đầu** | theo dõi theo bước | **tái hiện trên batch nhỏ** |

## Thay đổi: chặn cú nhảy loss sau bước đầu

Thêm `LayerNorm(128)` giữa `Linear` và `ReLU`. Vị trí dấu được giữ nguyên, vòng huấn luyện không đổi.

| Phương án (20 ảnh, 30 bước, seed 0) | Đơn vị chết | Loss tối đa | Accuracy (eval) |
|---|---|---|---|
| gốc | 0.84 | 18.1 | 0.30 |
| adaptive max/avg pool 7×7, 14×14 | 0.78–0.93 | 2.1–8.9 | 0.20 |
| average pool 1×1 (mất vị trí, không dùng) | 0.51 | 1.6 | 0.20 |
| BatchNorm1d (lỗi khi batch chỉ có 1 ảnh) | 0.39 | 1.5 | 0.20 |
| **LayerNorm trước ReLU** | **0.34** | **1.9** | **0.20** |

Kết quả không nghiêng về bản đã chọn:

- Trên batch nhỏ, bản gốc thường hạ loss **nhanh hơn**. Đo của người review độc lập: phép thử học, 5 seed, loss eval 0.02–0.16 (gốc) so với 0.09–0.43 (mới); ở 25 bước, loss huấn luyện cuối 0.3–1.24 so với 1.59–1.66.
- `LayerNorm` sau `ReLU` cũng hết cú nhảy và đạt accuracy eval cao hơn: 0.70 / 0.60 / 0.65 so với 0.20 / 0.55 / 0.60 khi đặt trước (20 ảnh, 30 bước, seed 0/1/42). Sau khi ước lượng lại thống kê BN thì là 0.90 / 0.80 / 0.70 so với 0.85 / 0.90 / 0.90.
- GroupNorm(4) thay BatchNorm cộng `LayerNorm` đạt 0.90 so với 0.20 của riêng `LayerNorm` (seed 0, 30 bước), chết 0.16.

Giữ thứ tự hiện tại vì đây là thay đổi nhỏ nhất (thêm một lớp) hết cú nhảy với ít đơn vị chết nhất trong các phương án thêm một lớp (đặt sau ReLU: 0.47–0.54, đặt trước: 0.34–0.38). Phép dò ngắn không xếp hạng được accuracy, và phép thử tự động không phân biệt hai thứ tự. Lần chạy đầy đủ được cấp phép nên so sánh cả hai.

60 ảnh, batch 32, có augmentation, 60 bước, seed 0/1/42: gốc đạt accuracy 0.25 / 0.25 / 0.20 (chết 0.98–1.00); bản sửa đạt 0.52 / 0.37 / 0.45 ở eval mode (chết 0.42–0.52); loss còn cao (1.47–1.51).

## Giới hạn

- Phép thử nhỏ không chứng minh chất lượng trên tập đầy đủ, không cho biết số epoch cần thiết hay dấu cỡ 7×10 px có đủ cho độ chính xác tốt. Các mục này **NOT RUN**.
- Trên lô 5 ảnh, bản gốc vẫn đạt phép thử học; phép thử `tests/test_wpd1_ballotcnn.py` phân biệt hai bản bằng cú nhảy loss ở bước đầu (gốc 16–22, giới hạn 3.0).
- Thời gian chạy chẩn đoán: mỗi lần tối ưu từ vài giây đến khoảng 2 phút (60 ảnh, 60 bước: 73–100 giây), tổng cỡ vài chục phút CPU. Mức này vượt "vài giây" mà PM cho phép; số ảnh luôn không quá 64.
- Mã băm của `train_cnn.py` nằm trong khóa cache của tổ hợp mô hình dấu, nên lần chạy được cấp phép kế tiếp sẽ huấn luyện lại `MarkCNN`.
- Checkpoint `BallotCNN` cũ (`cnn_best.pt`) không nạp được vào kiến trúc mới.
