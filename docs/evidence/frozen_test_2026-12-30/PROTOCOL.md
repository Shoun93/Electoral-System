# Kiểm thử trên bộ giả lập mới, mô hình đóng băng (chờ PM ký)

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## Phép này trả lời điều gì
Mô hình **đã đóng băng** của run `20261230T062111Z-3bee0906` có đạt D-18 trên phiếu giả lập chưa ai thấy hay không.

**Không trả lời:** chất lượng trên phiếu thật, trên kiểu gạch lạ, hay khi tỉ lệ lớp khác. Dữ liệu vẫn từ cùng bộ sinh, nên phép này **không gỡ** mục PM-10 (nghiệm thu Independent Test đang BLOCKED vì thiếu nguồn độc lập). Báo cáo gọi nó là "kiểm thử trên bộ giả lập mới", không gọi là nghiệm thu.

## Điều kiện mở
| Điều kiện | Trạng thái |
|---|---|
| Mã đã merge, CI xanh | PASS, `1f3cc81`, 5/5 |
| Fold ngoài đạt cả ba giới hạn | PASS, 0,7840 / 0,0124 / 0,9962 |
| Đóng băng trước khi có dữ liệu | `FREEZE.json` cạnh file này; SHA-256 của nó nằm trong văn bản PM ký |
| PM ký và chọn seed sau khi đóng băng | chờ PM |

Seed phải khác mọi seed đã dùng: 5, 42, 20261229, 20261230, 20261231, mọi số 64001–66004 và 71001–78999.

## Dữ liệu
2.500 phiếu, 500 mỗi nhãn, 500 nhóm, sinh bằng `dataset/generate_dataset.py` của `1f3cc81`, đặt ngoài repo. Dùng **toàn bộ** 2.500 phiếu, bỏ qua cột train/test của bộ sinh.
Cỡ mẫu: nếu risk thật là 0,0124 thì kỳ vọng khoảng 24 lỗi trên 1.960 phiếu tự quyết; cần từ 40 lỗi mới trượt giới hạn 0,02.

## Cách chạy
1. `indep.py predict`: kiểm bản đóng băng, seed và số ảnh; băm toàn bộ bộ dữ liệu; dự đoán mọi ảnh. File nhãn chỉ được băm, **không được đọc nội dung**. Kết quả khóa vào `seal.json`; bước này in `SEAL_SHA`.
2. PM gửi hoặc lưu `SEAL_SHA`.
3. Kiểm dữ liệu trước khi mở nhãn: người soát sinh lại bộ dữ liệu từ seed của PM ở một thư mục khác; mã băm của ảnh, nhãn và `boxes.json` phải trùng với `seal.json`. Bước 1 chỉ khóa dữ liệu từ lúc dự đoán, nên cần bước này để biết dữ liệu chưa bị đổi trước đó.
4. `indep.py score`: chỉ chấm khi mô hình, dữ liệu, nhãn và dự đoán đều đúng như đã khóa. Kết quả ghi vào `result.json`.

Chạy **một lần**, trên GPU đã ghi trong bản đóng băng. Không huấn luyện, không đổi ngưỡng, không đổi mã. Ảnh không đọc được tính là chuyển duyệt. Trong thời gian này không `git pull`, không chạy `main.py`. Mọi lần gọi `predict` và `score`, kể cả lần bị từ chối, được ghi vào `attempts.log`; file này nộp kèm kết quả.

**Quy tắc chạy lại, cố định trước:**
- Đã in kết quả chấm thì kết quả đó **đứng nguyên**, kể cả khi sau đó tìm ra lỗi. Lỗi được ghi cạnh kết quả, không thay kết quả.
- Hỏng trước khi có kết quả chấm (mất điện, đầy đĩa): chạy lại bước đang dở trên **cùng** bộ dữ liệu, cùng seed. Dự đoán chưa kịp khóa được giữ lại dưới tên `predictions.unsealed-*.jsonl`.
- Nếu `indep.py` hỏng nên không chấm được: chỉ được sửa `indep.py`, và PM phải duyệt SHA-256 của bản sửa. Bản sửa chạy với mã đó làm tham số cuối; `FREEZE.json` và file này giữ nguyên; thay đổi được ghi trong báo cáo kết quả. Vẫn dùng cùng seed, cùng dữ liệu và cùng file dự đoán nếu đã có. Mô hình, ngưỡng và module không được đổi.

Script không ngăn được người cố tình xóa file rồi chạy lại; phần đó dựa vào `attempts.log`, `SEAL_SHA` đã gửi và chữ ký.

## Kết luận
So số điểm với D-18: coverage ≥ 0,72; selective risk ≤ 0,02; interception ≥ 0,98. Trượt một giới hạn là KHÔNG ĐẠT. Khoảng bootstrap theo nhóm và số theo lớp chỉ báo cáo kèm, không thêm ngưỡng.
Kết quả nào cũng được ghi lại. Sau khi chấm, bộ này là dữ liệu đã xem.
