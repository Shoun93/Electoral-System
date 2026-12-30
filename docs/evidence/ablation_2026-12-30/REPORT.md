# Ablation Study trên Train của run 20261230T062111Z-3bee0906

**Đánh giá kỹ thuật trên dữ liệu giả lập, một bộ Train, chỉ mô tả.** Chỉ khớp lại C4.5, không huấn luyện mạng. Chỉ dòng Train được dùng. Hàm đọc dữ liệu của dự án nạp cả 2500 phiếu, kể cả nhãn Observed Test, rồi `prep.py` bỏ các dòng ngoài Train; không số nào của Observed Test được tính hay xem. Bộ 980488002 không được mở. Thiết kế chốt trước: `PROTOCOL.md`, `FROZEN.sha256` (có một sửa đổi trước khi có số).
The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## Bản dựng lại có tin được không
- Cấu hình cuối trùng hoàn toàn với run: cùng cấu hình, cùng 1372/16, cùng bảng đếm đầy đủ.
- Fold ngoài: coverage 0.7840 và risk 0.0124 (17/1372) bằng run thật; interception 0.9971 so với 0.9962; bảng đếm khác ở 14/1750 phiếu. Macro-F1 dựng lại 0.8921, run thật 0.8849: **lạc quan hơn 0.007**.
- **Rò rỉ của cách dựng lại.** Fold của mạng trùng với fold ngoài, nên xác suất dùng để khớp C4.5 luôn đến từ mạng đã học phần held (giao thức ghi "có thể"; đúng ra là luôn luôn). Phiếu held được một mạng đọc, không phải trung bình 5 mạng như run thật. Điều này có thể làm các phương án dùng mạng đẹp hơn so với `no_cnn`.
- Vì vậy chênh lệch macro-F1 cỡ 0.007 trở xuống coi là không phân biệt được.

## Kết quả (gộp fold ngoài, n = 1750; mỗi phương án chọn lại cấu hình trong từng fold)
| Phương án | Coverage ≥ 0.72 | Risk ≤ 0.02 | Interception ≥ 0.98 | D-18 | Macro-F1 trước chuyển duyệt | Fold trong đạt |
|---|---|---|---|---|---|---|
| full | 0.7840 | 0.0124 (17/1372) | 0.9971 | ĐẠT | 0.8921 | 5/5 |
| no_cnn | 0.7269 | 0.0189 (24/1272) | 0.9952 | ĐẠT | 0.8720 | 3/5 |
| no_manual | 0.7469 | 0.0329 (43/1307) | 1.0000 | trượt risk | 0.8004 | 3/5 |
| two_class | 0.7766 | 0.0221 (30/1359) | 0.9971 | trượt risk | 0.8764 | 5/5 |
| no_stray | 0.8949 | 0.0275 (43/1566) | 0.9971 | trượt risk | 0.8926 | 5/5 |
| no_spill | 0.7954 | 0.0237 (33/1392) | 0.9829 | trượt risk | 0.8917 | 5/5 |
| no_image_rules | 0.7537 | 0.0296 (39/1319) | 0.9990 | trượt risk | 0.8898 | 4/5 |
| no_rules | 0.7514 | 0.0281 (37/1315) | 0.9990 | trượt risk | 0.8911 | 4/5 |
| no_count_rule | 0.7846 | 0.0131 (18/1373) | 0.9962 | ĐẠT | 0.8921 | 5/5 |
| no_thresholds | 0.7840 | 0.0124 (17/1372) | 0.9971 | ĐẠT | 0.8921 | 5/5 |

## Chênh lệch với full (bootstrap theo nhóm, ghép cặp, 95%, không hiệu chỉnh bội)
| Phương án | Coverage | Risk | Interception | Macro-F1 |
|---|---|---|---|---|
| no_cnn | −0.057 [−0.069; −0.046] | +0.007 [−0.001; 0.014] | −0.002 [−0.005; 0.000] | −0.020 [−0.029; −0.012] |
| no_manual | −0.037 [−0.047; −0.027] | +0.021 [0.010; 0.031] | +0.003 [0.000; 0.007] | −0.092 [−0.111; −0.073] |
| two_class | −0.007 [−0.012; −0.003] | +0.010 [0.003; 0.017] | 0 | −0.016 [−0.024; −0.008] |
| no_stray | +0.111 [0.098; 0.123] | +0.015 [0.008; 0.023] | 0 | +0.001 [−0.002; 0.003] |
| no_spill | +0.011 [0.004; 0.018] | +0.011 [0.006; 0.018] | −0.014 [−0.022; −0.008] | −0.000 [−0.005; 0.004] |
| no_image_rules | −0.030 [−0.048; −0.013] | +0.017 [0.009; 0.026] | +0.002 [−0.002; 0.006] | −0.002 [−0.009; 0.004] |
| no_rules | −0.033 [−0.050; −0.015] | +0.016 [0.008; 0.025] | +0.002 [−0.002; 0.006] | −0.001 [−0.007; 0.005] |
| no_count_rule | +0.001 [0.000; 0.002] | +0.001 [0.000; 0.002] | −0.001 [−0.003; 0.000] | 0 |
| no_thresholds | 0 | 0 | 0 | 0 |

## Đọc kết quả
Chênh lệch là của cả quy trình chọn: mỗi phương án tự chọn lại ngưỡng, không phải giữ nguyên mọi thứ khác.
- **Đặc trưng thủ công:** bỏ đi thì 40 phiếu `valid` tự nhận bị đọc thành `wrong_mark`. Mạng chỉ nhìn 5 ô nên không thấy mực ngoài ô.
- **Mạng đọc ô:** bỏ đi thì số gộp vẫn đạt cả ba giới hạn nhưng sát ngưỡng, và 2/5 fold trong không tìm được cấu hình đạt; không coi là đạt an toàn. Mạng thêm khoảng 5.7 điểm coverage và xóa phần lẫn `erased`/`multi_mark` (12 lỗi thành 0).
- **Biết loại dấu (ba lớp):** gộp nét gạch với phiếu bầu thì 17 lỗi `erased`/`multi_mark` quay lại và risk vượt 0.02.
- **Cờ dấu ngoài ô:** bỏ đi thì coverage tăng 11 điểm nhưng 28 phiếu `wrong_mark` bị tự nhận thành `blank`.
- **Cờ nét lấn:** bỏ đi thì `wrong_mark` thành `valid` tăng từ 3 lên 18 phiếu.
- **Ngưỡng độ tin cậy không thay được luật ảnh:** khi bỏ cả hai cờ, phép chọn đẩy ngưỡng lên cao, chỉ còn 106/350 phiếu `valid` được tự nhận mà risk vẫn vượt.
- **Hai phần gần như không có tác dụng ở đây:** luật số ô 1–3 (chặn thêm 1 phiếu) và các ngưỡng độ tin cậy trong phương án đầy đủ (không đổi phiếu nào; các phương án khác có dùng ngưỡng).

## Soát độc lập
Một agent khác tính lại cả 10 phương án và bootstrap bằng mã riêng: số khớp. Chạy lại `no_spill` bằng hàm chọn ngưỡng gốc của pipeline: 0 phiếu khác. Các điểm agent nêu đã được sửa trong bản này.

## Giới hạn
- `stats.py` được băm sau khi đã có kết quả của `full`, trước khi có chín phương án còn lại. Đầu ra phép kiểm 1 được lưu ở lần chạy lại `full.json`.
- Fold ngoài dựng gần đúng; một bộ dữ liệu, một seed; chín phép so không hiệu chỉnh.
- `two_class` gộp đầu ra của mạng ba lớp, không phải mạng hai lớp huấn luyện riêng.
- Bộ sinh quyết định loại lỗi nào xuất hiện, nên vai trò của từng luật có thể khác trên phiếu thật. "Không có tác dụng ở đây" không phải lý do để bỏ một lớp an toàn, và "trượt" ở đây không chứng minh một phần là bắt buộc nói chung.

## File
`PROTOCOL.md`, `prep.py`, `stats.py` giữ nguyên bản đã băm trong `FROZEN.sha256`. `arm.py` (chạy từng phương án) **không nằm trong repo**: nó gọi cổng cho phép huấn luyện qua tên module, dạng mà `tests/test_training_gates.py` không cho xuất hiện ở file mới; test được giữ nguyên. Bản đã dùng do PM giữ ngoài repo, mã băm ở khối thứ hai của `FROZEN.sha256`. `stats.json` là đầu ra của chín phép so, `full.json` là phép kiểm bản dựng lại. Ảnh, nhãn, xác suất mạng và dự đoán từng phiếu không nằm trong repo. Hồ sơ của run: [RUN_2026-12-30](../RUN_2026-12-30.md).
