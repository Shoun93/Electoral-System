# Kiểm thử một lần trên bộ giả lập mới, mô hình đóng băng: ĐẠT ba giới hạn D-18

**Đánh giá kỹ thuật trên dữ liệu giả lập.** Không phải nghiệm thu. Dữ liệu từ cùng bộ sinh với dữ liệu huấn luyện, nên phép này
không gỡ PM-10: nghiệm thu Independent Test vẫn BLOCKED vì thiếu nguồn độc lập.

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

Mô hình: run `20261230T062111Z-3bee0906` ([hồ sơ huấn luyện](../RUN_2026-12-30.md)). Dữ liệu: 2500 phiếu giả lập 4.0, 500 mỗi
nhãn, 500 nhóm, seed 980488002 do PM chọn sau khi đóng băng.

| Giới hạn | Kết quả | Khoảng bootstrap theo nhóm 95% (chỉ báo cáo) | |
|---|---|---|---|
| Coverage ≥ 0.72 | 0.7744 (1936/2500) | 0.7668 đến 0.7816 | ĐẠT |
| Selective risk ≤ 0.02 | 0.0083 (16/1936) | 0.0042 đến 0.0129 | ĐẠT |
| Invalid Interception ≥ 0.98 | 0.9987 (1498/1500) | 0.9967 đến 1.0000 | ĐẠT |

| Lớp (500 phiếu mỗi lớp) | Tự động nhận | Sai |
|---|---|---|
| `valid` | 479 | 2, thành `wrong_mark` |
| `blank` | 485 | 11, thành `wrong_mark` |
| `erased` | 460 | 0 |
| `wrong_mark` | 12 | 3 (2 thành `valid`, 1 thành `blank`) |
| `multi_mark` | 500 | 0 |

- 16 phiếu sai nằm ở 15 nhóm; 11 phiếu thuộc mức khó `boundary`. Không có ảnh lỗi.
- Trước khi chuyển duyệt, accuracy 0.8992. Mô hình đọc 211/500 phiếu `wrong_mark` thành `valid`; bước chuyển duyệt chặn 209.
- Ba giới hạn được đếm lại từ file dự đoán và nhãn bằng mã riêng, ra cùng số.

## Trình tự (UTC, ngày 2026-12-30)

| Giờ | Việc |
|---|---|
| 07:16 | Đóng băng (`FREEZE.json`, SHA-256 `ec4a8c633d54aff5d2d4f4ab69355527901c7eb4bc15a9c0923e233c15580062`) |
| trước 07:36:30 | PM ký giao thức với mã trên |
| trước 07:38:28 | PM gửi seed; lúc đó chưa có dữ liệu |
| 07:38:28 đến 07:41:53 | Sinh dữ liệu |
| 07:41:53 đến 07:44:18 | Dự đoán và khóa (`seal.json`, SHA-256 `d3961683c482432902b67c49d11a4c13fb70aa66fa14a886cdf4da8009fc5774`), gửi PM trước khi chấm |
| trước 07:48:17 | Một agent khác sinh lại dữ liệu từ seed: ảnh, nhãn và `boxes.json` trùng mã băm |
| 07:48:17 đến 07:48:22 | Chấm (`result.json`, SHA-256 `90400a537c3f4f838773b40fb5751735ba32867f3b337397c9e128e3b0395cd9`) |

`predict` và `score` mỗi lệnh chạy một lần (`attempts.log`), không sửa mã giữa chừng. Bộ dữ liệu này từ nay là dữ liệu đã xem.

## File

- `PROTOCOL.md`: giao thức, giữ nguyên bản đã ký, nên phần trạng thái trong đó là lúc chưa chạy.
- `indep.py`: công cụ đã dùng. `FREEZE.json` khóa mã băm của `indep.py` và `PROTOCOL.md`; không sửa hai file này.
- File dự đoán (SHA-256 `e3b23dc2a2879466e2b1e94e9afc3eb8aebb56d51c3f0137729ee6ed6a3b247c`), ảnh, nhãn và mô hình không nằm trong
  repo. Ảnh và nhãn sinh lại được: `dataset/generate_dataset.py --seed 980488002 --samples-per-class 500` ở commit `1f3cc81`.

## Giới hạn

Không cho biết chất lượng trên ảnh quét thật, kiểu gạch ngoài bộ sinh, tỉ lệ lớp khác, hay phiếu không biết trước vị trí ô. Trong
một phép đo thử trước đó (lưu ngoài repo), khi không học kiểu gạch nguệch ngoạc, 23/44 phiếu `erased` kiểu đó được tự động nhận bị sai.
