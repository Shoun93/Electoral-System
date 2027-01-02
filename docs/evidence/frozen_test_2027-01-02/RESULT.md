# Kiểm thử một lần trên bộ giả lập mới, cấu hình có luật chất lượng ảnh: ĐẠT ba giới hạn D-18

**Đánh giá kỹ thuật trên dữ liệu giả lập.** Không phải nghiệm thu. Dữ liệu từ cùng bộ sinh với dữ liệu huấn luyện, nên phép này không gỡ PM-10: nghiệm thu Independent Test vẫn BLOCKED vì thiếu nguồn độc lập.

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

Mô hình: run `20270102T045546Z-cfca9865`, commit `c47728f` ([hồ sơ huấn luyện](../RUN_2027-01-02.md)). Dữ liệu: 2500 phiếu giả lập 4.0, 500 mỗi nhãn, 500 nhóm, seed 181120062 do PM chọn sau khi đóng băng.

| Giới hạn | Kết quả | Khoảng bootstrap theo nhóm 95% (chỉ báo cáo) | |
|---|---|---|---|
| Coverage ≥ 0.72 | 0.7596 (1899/2500) | 0.7508 đến 0.7680 | ĐẠT |
| Selective risk ≤ 0.02 | 0.0100 (19/1899) | 0.0058 đến 0.0147 | ĐẠT |
| Invalid Interception ≥ 0.98 | 0.9933 (1490/1500) | 0.9893 đến 0.9973 | ĐẠT |

| Lớp (500 phiếu mỗi lớp) | Đọc đúng trước chuyển duyệt | Tự động nhận | Sai |
|---|---|---|---|
| `valid` | 498 | 470 | 1, thành `wrong_mark` |
| `blank` | 488 | 484 | 5, thành `wrong_mark` |
| `erased` | 500 | 436 | 0 |
| `wrong_mark` | 278 | 29 | 12 (9 thành `valid`, 3 thành `blank`) |
| `multi_mark` | 499 | 480 | 1, thành `valid` |

- 19 phiếu sai nằm ở 19 nhóm; 12 phiếu thuộc mức khó `boundary`. Không có ảnh lỗi.
- Trước khi chuyển duyệt, accuracy 0.9052 (2263/2500). Mô hình đọc 196/500 phiếu `wrong_mark` thành `valid`; bước chuyển duyệt chặn 187.
- **Điểm yếu:** 10 phiếu không hợp lệ được tự động nhận thành `valid`; [lần 30/12](../frozen_test_2026-12-30/RESULT.md) là 2 trên một bộ khác. Trong 29 phiếu `wrong_mark` được tự động nhận, 12 phiếu sai. Giới hạn chung vẫn đạt vì lớp này hầu như luôn được chuyển duyệt.
- Số được đếm lại từ file dự đoán và nhãn bằng mã riêng, không dùng mã dự án, ra cùng số.

## Cùng các phiếu đó, tắt hai ngưỡng hạt nhỏ và độ sắc nét (báo cáo kèm, không tham gia kết luận)

| | Có luật | Tắt hai ngưỡng |
|---|---|---|
| Tự động nhận / sai | 1899 / 19 | 1969 / 24 |
| Coverage; risk; interception | 0.7596; 0.0100; 0.9933 | 0.7876; 0.0122; 0.9933 |

Luật chuyển thêm 70 phiếu cho người duyệt: 5 phiếu máy đọc sai, 65 phiếu máy vốn đọc đúng. Luật không chặn thêm phiếu không hợp lệ nào bị đọc thành `valid`.

## Trình tự (UTC, ngày 2027-01-02)

| Giờ | Việc |
|---|---|
| 06:13:01 | Đóng băng (`FREEZE.json`, SHA-256 `5b73f5d0f2475d346ee466f72fcd7dee0a62da127a9ffd13885239dbdb0301f9`) |
| trước 06:13:21 | PM ký giao thức với mã trên |
| trước 06:13:46 | PM gửi seed; lúc đó chưa có dữ liệu |
| 06:14:03 đến 06:17:25 | Sinh dữ liệu |
| 06:17:25 | `predict` lần đầu dừng trước khi dự đoán, xem mục Sự cố |
| 06:17:58 đến 06:26:57 | Dự đoán và khóa (`seal.json`, SHA-256 `c9eafda7af46e7b4549af73d8e6f2f2e183012d0dc30b9fde59cf5b0779d2f6a`), gửi PM trước khi chấm |
| trước 06:27:43 | Một agent khác sinh lại dữ liệu từ seed: ảnh, nhãn và `boxes.json` trùng mã băm |
| 06:27:43 đến 06:27:58 | Chấm (`result.json`, SHA-256 `f39e5ffa5c3b539554e584af4bedf3b1e19ac6f228b925c4e6be33f51860c766`) |

## Sự cố

`predict` được gọi hai lần. Lần đầu dừng ở bước đọc thư mục vì người chạy đưa thừa một cấp `data` cho bộ sinh. Lúc đó chưa phiếu nào được dự đoán. Thư mục được chuyển về đúng chỗ, không sinh lại và không sửa file; mã băm dữ liệu sau đó trùng với bộ do agent khác sinh lại. `score` chạy một lần. Không sửa mã, mô hình hay ngưỡng.

## Giới hạn

Không cho biết chất lượng trên ảnh quét thật, ảnh mờ hay nhiễu nặng hơn mức bộ sinh tạo ra, kiểu gạch ngoài bộ sinh, tỉ lệ lớp khác, hay phiếu không biết trước vị trí ô. Bộ này từ nay là dữ liệu đã xem.

## File

- `PROTOCOL.md`: giao thức, giữ nguyên bản đã ký, nên phần trạng thái trong đó là lúc chưa chạy.
- `indep.py`: công cụ đã dùng. `FREEZE.json` khóa mã băm của `indep.py` và `PROTOCOL.md`; không sửa ba file này.
- `attempts.log`: mọi lần gọi, gồm lần `predict` dừng sớm.
- File dự đoán (SHA-256 `d5b1955146f6387da2b48d690b441de3e9ee53c7c7e1cfc492b2c197ee169461`), ảnh, nhãn và mô hình không nằm trong repo. Ảnh và nhãn sinh lại được: `dataset/generate_dataset.py --seed 181120062 --samples-per-class 500` ở commit `c47728f`.
