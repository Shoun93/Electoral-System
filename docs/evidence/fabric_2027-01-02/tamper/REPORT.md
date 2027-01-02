# Sửa dữ liệu trực tiếp tại peer Org1: kết quả

Ngày 02/01/2027, mạng thử Fabric 3.1.5, 3 tổ chức, một máy, mã `1f3cc81`. Chỉ phiếu giả lập. Kế hoạch và kỳ vọng chốt trước: `PLAN.md`, `FROZEN.sha256`.
The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

## Kết luận
1. **Sửa dữ liệu phiếu ở một peer không đổi được sổ cái của hai tổ chức kia. Mọi ca sửa phiếu đã thử đều bị phát hiện, nhưng mỗi kiểu sửa cần một phép kiểm khác nhau** (bảng dưới). Sửa metadata của khối thì không phép kiểm nào đã thử phát hiện được.
2. **Peer bị sửa không tự phát hiện ngay.** Phải chủ động đối chiếu giữa các tổ chức; chạy `ledgerutil verify` ở riêng một peer là chưa đủ.
3. Khôi phục từ bản sao lưu được: Org1 bắt kịp, ba sổ cái trùng cả 594 khối.

## A. Ngoại tuyến, trên bản sao sổ cái Org1 (585 khối)
| Ca | `ledgerutil verify` phát hiện | So mã băm khối cuối với Org2, Org3 |
|---|---|---|
| A0 không sửa | 0 lỗi, đúng | trùng |
| A1 đổi cam kết của một phiếu | 30/30, đúng khối cả 30 | không đo |
| A2 lật 1 bit ở đầu khối | 20/20 | không đo |
| A2 lật 1 bit ở dữ liệu | 20/20 | không đo |
| A2 lật 1 bit ở metadata | **0/20** | không đo |
| A3 đổi phiếu rồi tính lại cả chuỗi băm | **0/10** | lệch 10/10 |

## B. Trên mạng đang chạy
| Ca | Trạng thái | Kết quả |
|---|---|---|
| B0 không sửa | PASS | 30/30 phiếu: ba tổ chức trả giống nhau |
| B1 sửa world state: 10 phiếu đổi tổ chức ghi, 10 phiếu bị xóa | PASS | đọc riêng Org1 thì sai 20/20, không có cảnh báo. So với Org2, Org3: lộ 20/20. Xin Org1 và Org2 cùng ký: bị từ chối 20/20. 10 phiếu giữ nguyên vẫn bình thường |
| B2 sửa thô file khối (khối 272) | PASS | peer vẫn chạy và nhận khối mới, không báo gì; `ledgerutil` chỉ đúng khối 272 |
| B3 sửa và tính lại chuỗi băm (từ khối 272) | PASS | khi có khối mới, peer Org1 từ chối vì `PreviousHash` không khớp; không nhận thêm khối nào |
| B4 khôi phục | PASS | ba sổ cái trùng cả 594 khối, `ledgerutil` không báo lỗi; 30/30 phiếu giống nhau |

- PASS nghĩa là đúng kỳ vọng đã chốt, gồm cả các kỳ vọng "không tự phát hiện".
- Trong B1, B2 và B3, Org2 và Org3 vẫn ghi được phiếu mới, 3/3 mỗi ca.
- Sau B1, `ledgerutil` báo "No error": công cụ không kiểm world state.
- B4, phép xin Org1 và Org2 cùng ký: lần 1 được 0/30, lần 2 21/30, lần 3 30/30. Lỗi lần 1 là chưa tìm thấy peer Org1 vì nó vừa bật lại; không có lỗi lệch dữ liệu.

## Nên làm khi vận hành
Cần cả ba phép, định kỳ, vì không phép nào thay được phép khác:
- `ledgerutil verify` ở từng peer: bắt sửa thô file khối (A1, B2). So mã băm khối **không** bắt được ca này, vì đầu khối không đổi.
- So mã băm khối cùng độ cao giữa ba tổ chức: bắt ca tính lại cả chuỗi (A3, B3).
- So world state giữa ba tổ chức: bắt ca B1 (Fabric có `ledgerutil compare` cho snapshot, chưa thử).

 Khi đọc kết quả quan trọng, hỏi ít nhất hai tổ chức.

## Giới hạn
- Chỉ một peer bị sửa. Hai tổ chức cùng thông đồng, nút độc hại lúc đồng thuận, BFT: NOT RUN hoặc NOT_IMPLEMENTED.
- B2 và B3 mỗi ca một lần. Chưa sửa dữ liệu riêng (private data) ở Org2, Org3. Chưa thử sửa cờ hợp lệ của giao dịch trong metadata có chủ đích.
- Thử này chứng minh bản ghi không sửa lén được, không chứng minh nhãn AI đúng.
- Ba script `.sh` là bản đã chạy, chỉ thay đường dẫn máy cá nhân. Chúng cần `~/fabric-env.sh` (các biến `REPO`, `FABRIC_SAMPLES`, `TEST_NETWORK`, `PATH`) và phải chạy `0-build.sh` trước (build `statetamper`, lấy bản sao sổ cái Org2, Org3). `3-restore.sh` chép kết quả đè lên `raw/`. Hai lần đọc lại ở B4 chạy bằng `node probe.js read control.txt raw/B4-lan2.json` (và `-lan3`). **Chúng dừng peer và ghi đè sổ cái Org1: chỉ dùng trên mạng thử.** Log đầy đủ của peer không đưa vào kho; có trích đoạn `raw/B3-org1-excerpt.txt` và `raw/console_excerpt.txt`. Phần "không báo gì" của B1, B2 dựa vào việc tìm từ khóa trong log đầy đủ.
- Một agent khác đã đối chiếu các số với dữ liệu thô ngày 2027-01-02; chưa ai chạy lại thử nghiệm.
