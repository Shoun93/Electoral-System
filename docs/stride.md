# Phân tích STRIDE: tầng sổ cái Hyperledger Fabric

> **Đính chính 2026-12-23 (D-008, B-021, đọc trên `48909f2`): các kết quả "Đạt" không ghi "với stub" là HISTORICAL/UNVERIFIED, trừ dòng Merkle (kiểm bằng unit test).** Chúng nói về lần chạy cũ trên máy phát triển, không có log hay commit, không phải bằng chứng. Trạng thái hiện tại: [release notes](release/RELEASE_NOTES.md).

Phạm vi: chaincode `ballot`, mạng Fabric 3.1.5 (test-network, 3 tổ chức, Raft), kênh `electionchannel`.
Trạng thái: unit test với stub giả trong CI; kết quả trên mạng cục bộ là HISTORICAL/UNVERIFIED. Chưa có PBFT, chưa có kiểm thử nút độc hại.

| Mối đe dọa | Mô tả | Biện pháp trong hệ thống | Kịch bản kiểm thử | Kết quả |
|---|---|---|---|---|
| Spoofing (giả mạo danh tính) | Tổ chức không được phép ghi bản ghi | `requireMSP`: chỉ Org2MSP ghi phiếu | Org1 và Org3 gọi `RecordBallot` | Đạt: bị từ chối `MSP ... không được phép` |
| Spoofing (đúng MSP, sai vai trò) | Danh tính cùng Org2MSP nhưng không có role `counting_officer` | `requireRole` đọc thuộc tính Fabric CA `role`, tách khỏi MSP | `TestRecordBallotRejectsWrongRole` (stub) | Đạt với stub. Chưa kiểm thử với Fabric CA cấp attribute thật |
| Tampering (sửa dữ liệu) | Ghi đè bản ghi đã commit | `putNew`/`putNewPrivate`: khóa đã tồn tại thì từ chối | `TestRecordBallotDuplicatePseudoIDRejected` (stub) | Đạt với stub. Chưa kiểm thử trên mạng Fabric thật |
| Tampering (giả lô, root/count tự đặt) | Client tự gửi root/count cho `CommitBatch` | Đã bỏ tham số root/count; theo thiết kế, `CommitBatch(batchID, setID, refsJSON)` chỉ nhận một đoạn liền nhau của tập đã khóa, đối chiếu `ballotcommit:` và tự tính root/count | `TestCommitBatchRejectsMissingLedgerRecord` (stub) | **`CommitBatch` đang tắt cho đến B03** (`DISABLED_PENDING_B03_Q04`), không đóng được lô nào. Test hiện chỉ xác nhận hàm bị tắt. Chưa kiểm thử trên mạng Fabric thật |
| Tampering (sửa lô Merkle) | Sửa một lá/đổi thứ tự lá | `VerifyBatch` tự tái tính từ bản ghi lô, kiểm lô là đoạn liền nhau của tập đã khóa, không nhận lá từ client; Merkle v2 domain-separated, không nhân đôi lá lẻ | `TestReorderedInputDiffersFromOriginal`, `TestVector5OddLeafNotDuplicated`, `TestH09VerifyBatchStatusAndContiguity` | Đạt: Merkle (unit); `VerifyBatch` đạt với stub. Chưa kiểm thử trên mạng Fabric thật |
| Tampering (sửa private data) | Sửa bản ghi private sau khi ghi | `VerifyBallot` tái tính commit từ private data, so với cam kết công khai | `TestRecordBallotAndVerify` (stub) | Đạt với stub. Chưa kiểm thử trên mạng Fabric thật |
| Repudiation (chối bỏ) | Không truy được ai ghi | `ballotcommit:` lưu MSP ghi; `batch:`/`expectedset:` lưu mã băm định danh | — | Đạt một phần: có MSP và mã băm định danh, chưa có nhật ký riêng |
| Information disclosure (lộ thông tin) | Org không thuộc collection đọc private data | `member_only_read` trên `BallotPrivate` | Chưa thực hiện trên mạng thật | Chưa kiểm thử |
| Information disclosure (lộ thông tin) | Dữ liệu phiếu công khai trên sổ cái | Đã sửa: public state (`ballotcommit:`) chỉ chứa cam kết, không còn `pred`/`conf`/`imageSha256`; `pseudoID` thay thế tên file làm định danh | `TestRecordBallotAndVerify` kiểm public state không chứa `"valid"`/băm ảnh | Đạt với stub. Rủi ro còn lại: suy luận qua thời điểm/metadata giao dịch |
| Denial of service | Nút sập hoặc nghẽn orderer | Raft chịu được sập một số nút, không chịu được nút độc hại | Chưa thực hiện | Chưa kiểm thử. PBFT (SmartBFT) chưa làm |
| Elevation of privilege | Ghi phiếu bằng chữ ký không đủ tổ chức | Endorsement policy `OutOf(2, Org1, Org2, Org3)`; ghi private data thêm `AND(Org2, Org3)` (NOT RUN trên Fabric) | Invoke chỉ endorse qua Org2 | Đạt: giao dịch bị vô hiệu (không có bản ghi `ballot_0004.png`) — **lưu ý**: `ballot_0004.png` là tên kịch bản kiểm thử cũ theo tên file; với thiết kế mới định danh công khai là `pseudoID`, không phải tên file |

## Giới hạn đã biết
- Blockchain chỉ chứng minh bản ghi không bị sửa sau khi commit. Không chứng minh nhãn AI đúng với phiếu giấy.
- Nút độc hại trong orderer và nút độc hại trong peer chưa được kiểm thử. Cần PBFT (SmartBFT, Fabric 3.x) cho phần này.
- Toàn bộ các dòng "Đạt với stub" ở trên chỉ xác nhận logic chaincode qua `go test` với stub giả lập (không có mạng Fabric thật). Không được coi là bằng chứng Fabric private data collection, Fabric CA attribute, hay endorsement thật đã hoạt động đúng.
- `role` (`counting_officer`, `supervisor`) là thuộc tính Fabric CA giả định sẽ được cấp khi enroll danh tính; hạ tầng cấp attribute này **chưa tồn tại** trong repo, chỉ có logic kiểm tra phía chaincode.
