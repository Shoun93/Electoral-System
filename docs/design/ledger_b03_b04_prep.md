# Chuẩn bị B03 và B04 bằng hàm thuần

**Trạng thái: DESIGN ONLY for the live chaincode; helpers unit-tested; Fabric NOT RUN.**

Gói `modules/blockchain-ledger/chaincode/ballot/b03prep` chỉ dùng thư viện chuẩn, không dùng stub, không đọc hay ghi sổ cái. `main.go` **không import** gói này; một test kiểm điều đó và kiểm rằng chốt chặn cùng ba hàm bị tắt còn nguyên văn như ở `f804931`. `CommitBatch`, `AttestEmptySet` và `ProposeSupersedeExpectedSet` vẫn trả `DISABLED_PENDING_B03_Q04`.

## 1. Đã có gì

| Hàm | Làm gì |
|---|---|
| `StrayBatches` | Q3.22: tìm bản ghi lô mà `refbatch` không đỡ trọn (ref trỏ lô khác hoặc không trỏ đâu, ref ngoài tập, ref nằm trong hai lô, lô khai tập khác, lô rỗng) |
| `Propose`, `Approve`, `Reject` | CLOSE, EMPTY, SUPERSEDE: kiểm điều kiện lúc đề xuất và kiểm lại lúc phê duyệt; `payloadHash` trên JSON chính tắc; mỗi đề xuất quyết định một lần |
| `RedactHistory`, `AllowedAuditKey` | B04: chỉ trả `txId`, `clientTimestamp`, `isDelete`, `recordStatus`, `valueSha256`; giới hạn số mục do người gọi đưa vào và báo có bị cắt |

## 2. Chưa nối vào đâu, và phần người nối phải làm

- Không có hàm chaincode, khóa, sự kiện hay quyền mới. Gói không kiểm MSP và role.
- Người gọi phải đọc mọi khóa mà điều kiện phụ thuộc, kể cả khóa không tồn tại; khóa không đưa vào được hiểu là không có. Người gọi phải ghi đề xuất một lần, dựng bản ghi tập (kể cả Merkle root của tập mới), ghi và xóa `refowner`. Đề xuất đưa vào `Approve` phải được đọc từ sổ cái theo ID của nó, không bao giờ lấy từ client, vì `payloadHash` không gồm người đề xuất.
- `StrayBatches` cần MỌI bản ghi lô liên quan. Chaincode hiện không liệt kê được lô của một tập. Muốn sửa trên sổ cái cần một danh sách lô của tập: một khóa public mới do `CommitBatch` ghi, hoặc đọc theo dải khóa (quy tắc hiện hành cấm). Cả hai cần PM duyệt (D-14). Hàm không kiểm `count`, `root` hay ref chưa vào lô nào.
- CLOSE theo bảng điều kiện chỉ đòi mọi ref có `refbatch`, chưa gọi `StrayBatches`.
- Bản ghi tập chưa lưu `personId` của người ghi tập, nên người phê duyệt chỉ được so với người ghi tập bằng mã băm định danh. Ghi tập bằng một chứng thư rồi phê duyệt bằng chứng thư khác của cùng người thì gói không phát hiện.
- Quy tắc bằng nhau trong mã không chứng minh là hai người. Chỉ CA cấp và bảo đảm `personId` duy nhất mới làm được điều đó. Không được khẳng định kiểm soát hai người ở mức triển khai.

## 3. Quyết định còn mở

| Mã | Câu hỏi bằng lời | Trong gói |
|---|---|---|
| D-13.1 | CA có cấp và bảo đảm một `personId` ngẫu nhiên, duy nhất cho mỗi người không? Dạng của nó là gì? | `Rules.CAUniquePersonID`, không mặc định; false thì không phê duyệt. Dạng `person_` + 32 hex chỉ là giả định |
| D-13.2 | Danh sách mã lý do khi thay thế tập là gì? Mã không được gợi nhãn hay nội dung phiếu | `Rules.ReasonCodes`, không mặc định; rỗng thì không thay thế được |
| D-13.3 | Danh sách nối `setID` với đơn vị kiểm phiếu do ai giữ, ở dạng nào, ai đọc, chống sửa ra sao? | Không xử lý |
| D-13.4 | Vai trò được ghi neo mô hình (`model_registrar`) ứng với MSP và thuộc tính chứng thư nào? | Không xử lý |
| D-14 | Có chấp nhận khóa public mới (hay đọc theo dải) để sửa Q3.22 trên sổ cái không? | Chỉ có hàm kiểm |

Giới hạn số ref của một tập (`Rules.MaxSetRefs`) cũng không có mặc định. Dạng ID đề xuất không còn mở: biên bản quyết định đã chốt `prop_` + 32 hex chữ thường ngẫu nhiên (câu 3.16).

## 4. Lời gọi thất bại mà sổ cái không ghi (B-025, PD-13 = b)

| Trường hợp | Có trên sổ cái? | Xem ở đâu |
|---|---|---|
| Bị từ chối lúc endorsement (sai role, sai quy tắc) | Không | Chỉ log của client và peer |
| Đã ordering nhưng không hợp lệ (xung đột phiên bản, chính sách endorsement) | Có trong block, mang mã không hợp lệ; state không đổi | Công cụ đọc block; không thấy qua lịch sử khóa |
| Lỗi ở client hoặc gateway | Không | Log của client hoặc gateway |

Các dòng trên suy từ luồng giao dịch của Fabric, NOT RUN trên mạng. Không tài liệu nào được nói mọi lời gọi bị từ chối đều được ghi lại.

## 5. Giới hạn của phần B04

`RedactHistory` chỉ lọc dữ liệu được đưa vào. `clientTimestamp` do client khai, không phải bằng chứng thời gian. `txId` vẫn dẫn tới block có chứng thư và đối số; `valueSha256` xác nhận được một giá trị đoán. Thành viên kênh vẫn giữ block và state public trên peer của mình. Khi nối vào chaincode, client chỉ được evaluate, không submit.

## 6. NOT RUN

Mạng Fabric, history database, xung đột đọc và ghi giữa phê duyệt và `CommitBatch`. Trên máy có Fabric: `bash modules/blockchain-ledger/network/deploy.sh`, sau khi phần nối vào chaincode được PM duyệt và viết xong. Unit test của gói: `go test -count=1 ./b03prep` trong thư mục chaincode.
