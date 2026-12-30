# Ablation trên Train của run 20261230T062111Z-3bee0906 (chốt trước khi xem số)

PM cho phép ngày 2026-12-30: chỉ khớp lại C4.5, không huấn luyện mạng nào. Không đọc nhãn hay kết quả của Observed Test và bộ 980488002. Kết quả chỉ mô tả vai trò từng thành phần; không dùng để đổi mô hình, ngưỡng hay giới hạn.
The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## Dữ liệu và cách dựng lại
1750 phiếu Train, mã `1f3cc81`, seed 42, cùng 5 fold ngoài, cùng lưới, cùng luật chọn D-18b. Mỗi phương án được **chọn lại cấu hình từ đầu** trong từng fold.
Run không lưu đầu ra mạng của từng fold ngoài, nên ở đây dùng dự đoán OOF của mạng trên toàn Train. Xác suất của mỗi phiếu đến từ mạng chưa thấy nhóm của phiếu đó, nhưng xác suất của phần khớp C4.5 đến từ mạng có thể đã thấy nhóm ở phần held. Vì vậy đây là bản **gần đúng** của nested CV.

## Kiểm trước
1. `select_final` dựng lại phải trùng số đếm và cấu hình cuối của run (1372 tự nhận, 16 sai, min_leaf 5, cf 0,25), và bảng đếm nhãn × dự đoán × chuyển duyệt × hai cờ phải trùng `oof_predictions.csv`. Không trùng thì dừng.
2. Phương án đầy đủ dựng lại được so với fold ngoài thật (0,7840 / 0,0124 / 0,9962) bằng số gộp và bảng đếm nhãn × dự đoán × chuyển duyệt. Độ lệch này được báo cáo; chênh lệch giữa các phương án nhỏ hơn độ lệch này thì coi là không phân biệt được.

## Phương án
| Tên | Thay đổi |
|---|---|
| full | như pipeline |
| no_cnn | C4.5 chỉ có 8 đặc trưng thủ công; bỏ luật đếm ô và ngưỡng của mạng |
| no_manual | C4.5 chỉ có 6 cột từ mạng |
| two_class | gộp "nét gạch" vào "phiếu bầu" ở đầu ra mạng (mô phỏng mạng chỉ biết có dấu hay không; mạng không huấn luyện lại) |
| no_stray | bỏ cờ dấu ngoài ô |
| no_spill | bỏ cờ nét lấn |
| no_image_rules | bỏ cả hai cờ ảnh |
| no_count_rule | bỏ luật số ô 1–3 |
| no_thresholds | cố định tau 0,5/0 và leaf_min_n 0 |
| no_rules | bỏ cả hai cờ ảnh và luật số ô, chỉ còn ngưỡng độ tin cậy |

## Số đo
Gộp fold ngoài: coverage, selective risk, interception và trạng thái D-18; macro-F1 trước khi chuyển duyệt; lỗi tự nhận theo loại. Chênh lệch với `full`: bootstrap theo nhóm, ghép cặp, 2000 lần, seed 42, khoảng phân vị 95%. Chín phép so không hiệu chỉnh bội, nên chỉ mô tả. Báo cáo đủ cả 10 phương án.

## Sửa đổi
Trước khi có số của bất kỳ phương án nào: bản đầu định so từng phiếu với fold ngoài thật. File của run được xáo thứ tự và đổi mã nhóm để bảo vệ quyền riêng tư, nên đổi sang so bảng đếm; phép kiểm 1 thêm bảng đếm đầy đủ.
