# Gửi kết quả của mô hình lên mạng Fabric 3 tổ chức, 2027-01-02

**Đánh giá kỹ thuật trên dữ liệu giả lập.** Không phải nghiệm thu, không áp dụng cho bầu cử thật.
The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

Câu hỏi: kết quả của mô hình đóng băng có đi trọn đường từ ảnh, qua cam kết, tới sổ cái ba tổ chức mà không mất, không trùng, không đổi nhãn hay không.
PM cho phép và ký rủi ro trước khi chạy; một agent chạy; một agent khác đếm lại bằng mã riêng.

**Kết quả: PASS** theo năm tiêu chí chốt trước khi chạy. Chạy một lần, không phải chạy lại.

## Điều kiện
- Mã: `c47728f`. Mô hình và ngưỡng đúng [bản đóng băng](../frozen_test_2027-01-02/FREEZE.json). 2500 phiếu giả lập của bộ seed 181120062, **đã xem** ở [lần kiểm một lần](../frozen_test_2027-01-02/RESULT.md).
- Mạng: một máy, 3 tổ chức mỗi tổ chức một peer, một orderer Raft. Là mạng của [hồ sơ này](../fabric_2027-01-02/REPORT.md), được bật lại, không triển khai mới. Không có BFT.
- Mô hình đọc lại 2500 ảnh. Mỗi phiếu có pseudoID và muối mới. Phiếu máy tự nhận mang nhãn kỹ thuật (1899); phiếu chờ duyệt mang `PENDING_REVIEW` (601), như trong `main.py`.
- Gửi theo thứ tự cam kết, 10 luồng; khi ghi phiếu chỉ xin endorsement ở Org2 và Org3. 25 tập, mỗi tập 100 phiếu.

## Kết quả

| Tiêu chí | Client tự kiểm | Agent khác đếm lại |
|---|---|---|
| Nhãn và định tuyến trùng dự đoán đã khóa | 2500/2500 | không đếm lại |
| Cam kết có ở peer Org1, Org2, Org3, do Org2 ghi | 2500, 2500, 2500 | 2500, 2500, 2500 |
| `VerifyBallot` trả `true` ở Org2, Org3 | 2500, 2500 | 2500, 2500 |
| Tập `LOCKED`, đúng danh sách | 25/25 | 25/25; gốc Merkle tự tính khớp 25/25 |
| Gửi lại ảnh đã ghi (pseudoID và muối mới) | bị từ chối | không đếm lại |
| Gửi lại phiếu đã ghi với nhãn khác | bị từ chối; phiếu cũ vẫn `true` | không đếm lại |
| `LockExpectedSet` với gốc sai | bị từ chối | không đếm lại |
| Org1 gọi `VerifyBallot` | bị từ chối | bị từ chối |
| Chiều cao và mã băm khối cuối của ba sổ cái | trùng nhau, 594 lên 895 khối | trùng |

- Ba ca từ chối ở giữa không đếm lại được: thử lại phải gửi giao dịch, và giao dịch bị từ chối khi endorse không vào khối. Mỗi ca chỉ thử một lần.
- Khối 594 đến 894 có 2550 giao dịch, tất cả `VALID`: 2500 `RecordBallot`, 25 `RegisterExpectedBallots`, 25 `LockExpectedSet`.
- Báo cáo kèm, chỉ đúng cho máy này: ghi 2500 phiếu trong 42,4 giây; độ trễ trung vị 148 ms, p95 200 ms; 0 lần gửi lại.

## Chưa chứng minh
- **Mô hình đọc đúng hay không.** Nhãn sai vẫn được ghi đúng như mô hình đọc. Độ chính xác: xem lần kiểm một lần ở trên; ở đây không chấm lại.
- Cam kết nào ứng với ảnh nào: agent đếm lại không kiểm được, vì sổ cái công khai không lộ nhãn hay mã băm ảnh.
- Kết quả của người duyệt: không có trên sổ cái.
- NOT RUN: gửi `fabric_batch.json` do `main.py` tạo (cần mở kho muối với hai người duyệt); `RecordModelAnchor` cho mô hình này; nhiều máy, nhiều orderer, nút độc hại, DoS; ảnh quét thật.
- BLOCKED (B03): `CommitBatch`, nên quy trình trên sổ cái chưa khép kín.
- Kho mã **chưa có** lớp gửi giao dịch. Phép này dùng công cụ riêng của lần đánh giá, hiện chỉ lưu trên máy của nhóm (SHA-256 của danh sách file: `546f56395b401bdf5e7381cac9236bbb6dd87a82216e854d597d8b528641f237`).

## Chữ ký rủi ro WP-07
PM ký ngày 2027-01-02, 15:24 giờ Việt Nam, **trước** khi bật mạng, chỉ cho lần chạy này: máy cá nhân, dữ liệu giả lập, chấp nhận muối và nhãn giả lập
được lưu lâu dài trong `BallotPrivate` ở Org2 và Org3 (L-001 vẫn mở). Chưa có ghi nhận đã xem lại mục 10, 13, 14, 16 của gói như release notes yêu cầu.
Chữ ký không đóng phát hiện nào và không phải nghiệm thu.

## File
`result.json`: kết quả của client, đã bỏ mã tập trên sổ cái. `attempts.log`: mọi lần gọi client.
Không đưa lên kho: muối, danh sách pseudoID và cam kết, mô hình, dữ liệu, khóa.
