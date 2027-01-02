# Kế hoạch: sửa dữ liệu trực tiếp tại peer Org1 (chốt trước khi chạy)

PM cho phép ngày 02/01/2027: "Cho phép chạy thử" (viết kịch bản, dừng peer Org1, sửa bản sao sổ cái của nó). Chỉ phiếu giả lập.
Không đụng sổ cái Org2, Org3, orderer. Sao lưu Org1 trước, khôi phục sau. Seed 20270102. Báo cáo mọi lần chạy.

Kẻ tấn công giả định: có toàn quyền trên ổ đĩa của một peer, không có khóa của tổ chức khác.

## A. Ngoại tuyến, trên bản sao (công cụ của Fabric: `ledgerutil verify`)
| Ca | Cách sửa | Số lần | Kỳ vọng |
|---|---|---|---|
| A0 | Không sửa (đối chứng) | 1 | không báo lỗi |
| A1 | Đổi cam kết của một phiếu trong khối | 30 | ledgerutil báo đúng khối, 30/30 |
| A2 | Lật 1 bit ở vị trí ngẫu nhiên: phần đầu khối, dữ liệu, metadata | 20 mỗi vùng | đầu khối và dữ liệu: báo lỗi; metadata: KHÔNG báo (mã nguồn không kiểm) |
| A3 | Như A1 rồi tính lại toàn bộ mã băm từ đó đến cuối | 10 | ledgerutil KHÔNG báo; so mã băm khối cuối với Org2, Org3 thì lệch, 10/10 |

## B. Trên mạng đang chạy
| Ca | Cách sửa (peer Org1 đã dừng) | Kỳ vọng sau khi bật lại |
|---|---|---|
| B0 | Không sửa: 30 phiếu | ba tổ chức trả giống nhau |
| B1 | World state Org1: 10 phiếu đổi tổ chức ghi, 10 phiếu bị xóa, 10 phiếu giữ nguyên | peer Org1 KHÔNG tự báo; đọc từ Org1 sai 20/20; so với Org2, Org3 thì lộ 20/20; xin Org1 và Org2 cùng ký thì không đủ chữ ký khớp, 20/20; 10 phiếu giữ nguyên bình thường; Org2, Org3 vẫn đúng; mạng vẫn ghi phiếu mới |
| B2 | File khối Org1 sửa thô một phiếu (kiểu A1) | peer chạy tiếp, KHÔNG tự báo; chỉ lộ khi chạy ledgerutil |
| B3 | File khối Org1 sửa và tính lại chuỗi (kiểu A3) | khi có khối mới, peer Org1 từ chối vì mã băm khối trước không khớp |
| B4 | Khôi phục Org1 từ bản sao lưu | bắt kịp độ cao, ba sổ cái trùng mã băm, ledgerutil không báo lỗi |

Kết quả khác kỳ vọng vẫn ghi nguyên. Thử này không phải nút độc hại trong lúc đồng thuận và không chứng minh có BFT.
The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.
