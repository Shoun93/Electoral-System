# Kiểm thử một lần trên bộ giả lập mới, cấu hình có luật chất lượng ảnh (chờ PM ký)

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## Phép này trả lời điều gì
Mô hình **đã đóng băng** của run `20270102T045546Z-cfca9865`, gồm cả luật chuyển duyệt ảnh mờ và nhiễu (PR #115), có đạt D-18 trên phiếu giả lập chưa ai thấy hay không.

**Không trả lời:** chất lượng trên phiếu thật, trên ảnh mờ hay nhiễu nặng hơn mức bộ sinh tạo ra, trên kiểu gạch lạ, hay khi tỉ lệ lớp khác. Dữ liệu vẫn từ cùng bộ sinh, nên phép này **không gỡ** mục PM-10 (nghiệm thu Independent Test đang BLOCKED vì thiếu nguồn độc lập). Báo cáo gọi nó là "kiểm thử trên bộ giả lập mới", không gọi là nghiệm thu.

## Quan hệ với lần kiểm ngày 30/12/2026
- Lần đó kiểm cấu hình **chưa có** luật, trên bộ seed 980488002, và ĐẠT. Kết quả đó đứng nguyên. Phép này không thay nó.
- Bốn file mô hình của hai lượt trùng mã băm. Thứ mới là ba luật chuyển duyệt của PR #115: nhiều hạt nhỏ, ảnh mờ, và ảnh chỉ có hai mức sáng.
- Hai ngưỡng (800 hạt; độ sắc nét 2,93) được chọn trên phiếu giả lập khác (các seed 9902xx) và đã khóa trong mã trước khi có giao thức này.
- Công cụ được chạy thử trên ảnh của bộ 980488002, là dữ liệu đã xem, với seed giả 999999999 ghi vào `rules.json`. Số của lần chạy thử không phải kết quả và không dùng để sửa mô hình hay ngưỡng.

## Điều kiện mở
| Điều kiện | Trạng thái |
|---|---|
| Mã đã merge, CI xanh | PASS, `c47728f`, 5/5 (đọc lại khi khóa) |
| Fold ngoài đạt cả ba giới hạn | PASS, 0,7571 / 0,0091 / 0,9962 |
| Đóng băng trước khi có dữ liệu | `FREEZE.json` cạnh file này; PM ký SHA-256 của nó |
| PM ký và chọn seed sau khi đóng băng | chờ PM |

Seed: một số nguyên **đúng 9 chữ số** do PM tự chọn, khác 980488002 và 999999999. `indep.py` từ chối seed không đủ 9 chữ số và seed 980488002; số 999999999 do người chạy kiểm. Trừ hai số này, mọi seed đã dùng trong dự án đều ngắn hơn 9 chữ số.

## Dữ liệu
2.500 phiếu, 500 mỗi nhãn, 500 nhóm, sinh bằng `dataset/generate_dataset.py` của `c47728f` (bộ sinh không đổi từ `1f3cc81`), đặt ngoài repo. Dùng **toàn bộ** 2.500 phiếu, bỏ qua cột train/test của bộ sinh.
Cỡ mẫu: nếu đúng như fold ngoài thì kỳ vọng khoảng 1.893 phiếu tự nhận và 17 phiếu sai; với chừng đó phiếu tự nhận, từ 38 phiếu sai mới trượt giới hạn 0,02. Coverage trượt nếu dưới 1.800 phiếu tự nhận.

## Cách chạy
1. `indep.py predict`: kiểm bản đóng băng, seed và số ảnh; băm toàn bộ bộ dữ liệu; dự đoán mọi ảnh. File nhãn chỉ được băm, **không được đọc nội dung**. Kết quả khóa vào `seal.json`; bước này in `SEAL_SHA`.
2. `SEAL_SHA` được gửi cho PM trước khi chấm.
3. Kiểm dữ liệu trước khi mở nhãn: người soát sinh lại bộ dữ liệu từ seed của PM ở một thư mục khác; mã băm của ảnh, nhãn và `boxes.json` phải trùng với `seal.json`.
4. `indep.py score`: chỉ chấm khi mô hình, dữ liệu, nhãn và dự đoán đều đúng như đã khóa. Kết quả ghi vào `result.json`.

Chạy **một lần**, trên GPU đã ghi trong bản đóng băng. Không huấn luyện, không đổi ngưỡng, không đổi mã. Ảnh không đọc được tính là chuyển duyệt. Trong thời gian này không `git pull`, không chạy `main.py`. Mọi lần gọi `predict` và `score`, kể cả lần bị từ chối, được ghi vào `attempts.log`; file này nộp kèm kết quả.

**Quy tắc chạy lại, cố định trước:**
- Seed PM gửi là seed duy nhất của phép này. Từ lần `predict` đầu tiên qua được bước kiểm bản đóng băng, seed và số ảnh, không bỏ bộ, không đổi seed, không đổi thư mục; `indep.py` ghi seed, thư mục và mã băm dữ liệu vào `STARTED.json` và từ chối bộ khác. Nếu không chấm được thì báo cáo là chưa có kết quả, kèm seed. Mọi seed và mọi `attempts.log` đều được báo cáo.
- Đã ghi `result.json` hoặc đã in kết quả chấm thì kết quả đó **đứng nguyên**, kể cả khi sau đó tìm ra lỗi. Lỗi được ghi cạnh kết quả, không thay kết quả.
- Hỏng trước khi có kết quả chấm (mất điện, đầy đĩa): chạy lại bước đang dở trên **cùng** bộ dữ liệu, cùng seed. Dự đoán chưa kịp khóa được giữ lại dưới tên `predictions.unsealed-*.jsonl`.
- Nếu `indep.py` hỏng nên không chấm được: chỉ được sửa `indep.py`, và PM phải duyệt SHA-256 của bản sửa. Bản sửa chạy với mã đó làm tham số cuối; `FREEZE.json` và file này giữ nguyên; thay đổi được ghi trong báo cáo kết quả. Vẫn dùng cùng seed, cùng dữ liệu và cùng file dự đoán nếu đã có. Mô hình, ngưỡng và module không được đổi.

Script không ngăn được người cố tình xóa file (kể cả `STARTED.json`) hoặc chép công cụ sang chỗ khác rồi chạy lại; phần đó dựa vào `attempts.log`, `SEAL_SHA` đã gửi và chữ ký.

## Kết luận
So số điểm của cấu hình **có luật** với D-18: coverage ≥ 0,72; selective risk ≤ 0,02; interception ≥ 0,98. Trượt một giới hạn là KHÔNG ĐẠT. Khoảng bootstrap theo nhóm và số theo lớp chỉ báo cáo kèm, không thêm ngưỡng.

Báo cáo kèm, không tham gia kết luận: cũng các phiếu đó nếu tắt hai ngưỡng hạt nhỏ và độ sắc nét, và số phiếu hai ngưỡng này chuyển thêm cho người duyệt. Luật ảnh hai mức sáng vẫn bật; ảnh của bộ sinh là ảnh xám nên không kích hoạt nó. Dù phần này cao hay thấp, kết luận vẫn theo cấu hình có luật, và không dùng nó để bỏ hay chỉnh luật trên chính bộ này.

Kết quả nào cũng được ghi lại. Sau khi chấm, bộ này là dữ liệu đã xem.
