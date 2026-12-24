# Sổ cái blockchain: Hyperledger Fabric

Lưu kết quả phân loại phiếu lên sổ cái Hyperledger Fabric với 3 tổ chức, endorsement 2-trong-3,
collection riêng cho dữ liệu nhạy cảm và gốc Merkle cho từng lô (đóng lô đang tắt cho đến B03).

## Trạng thái kiểm thử

| Thành phần | File | Trạng thái |
|---|---|---|
| Cây Merkle (Go, thư viện chuẩn) | `chaincode/ballot/merkle/` | ✅ Đã kiểm thử: `go test ./merkle/` |
| Cây Merkle (Python) | `modules/ballot-validation-ai/src/merkle.py` | ✅ Cùng vector với Go |
| Chaincode (MSP, ghi một lần, private data, verify) | `chaincode/ballot/main.go` | ⚠️ `go vet`, `go test` với stub giả trong CI. Chưa có kiểm thử tự động trên mạng Fabric |
| Collection riêng | `chaincode/ballot/collections.json` | ⚠️ Chưa triển khai |
| Triển khai mạng | `network/deploy.sh` | ⚠️ Chưa chạy |
| Đồng thuận PBFT (SmartBFT) | chưa có | ❌ Chưa làm. Cần cấu hình orderer BFT theo phiên bản Fabric đang dùng |

Các mục ⚠️ chưa được kiểm chứng trên mạng Fabric bằng mã hiện tại.

## Thao tác đang tắt cho đến B03

`CommitBatch` (đóng lô), `AttestEmptySet` (xác nhận tập rỗng) và `ProposeSupersedeExpectedSet` (thay thế tập) luôn trả
lỗi `DISABLED_PENDING_B03_Q04` với mọi danh tính. Không có cờ hay cấu hình nào bật lại.

- **Khóa tập không phải là phê duyệt.** `LockExpectedSet` chỉ chuyển tập từ OPEN sang LOCKED để không thêm ref được nữa.
  Lời khóa không ghi số lượng hay gốc Merkle, nên không chứng minh Org3 đã duyệt nội dung cuối cùng của tập.
- **Hệ quả:** không đóng được lô nào, nên `VerifyBatch` luôn báo không có lô trên kênh mới. Chưa xác nhận được điểm kiểm
  phiếu không có phiếu. Tập đã khóa nhầm chưa sửa được.
- **Giới hạn:** chốt chặn chỉ nằm trong chaincode. Org1 và Org2 có thể cài một gói chaincode khác không có chốt mà vẫn
  đủ endorsement `OutOf(2, ...)`, hoặc commit một định nghĩa chaincode mới không có chốt (chính sách mặc định MAJORITY).
  Cả hai suy từ tài liệu Fabric, chưa kiểm chứng trong repo này. Vì vậy không khẳng định có kiểm soát kép ở mức triển khai.
  `OutOf(2, ...)` là hai tổ chức ký, không phải hai người phê duyệt. Chaincode chỉ so định danh chứng thư, không chứng
  minh có hai người khác nhau.
- Bản này cần kênh mới (chaincode sequence 1).

## Quyền đọc nhật ký kiểm toán: Q-06 NOT_IMPLEMENTED

- **Q-06 NOT_IMPLEMENTED.** Chưa có nhật ký kiểm toán giới hạn người đọc. Chaincode không có hàm đọc lịch sử, đọc theo
  dải khóa hay truy vấn tự do. `GetBallotCommit` chỉ trả `commit` và MSP đã ghi; `VerifyBallot` chỉ trả đúng/sai, và chỉ
  cho Org2/`counting_officer` và Org3/`supervisor`.
- **Giới hạn ở mức sổ cái (PD-31, PM đã chấp nhận).** `recorderId` và `lockedBy` nằm nguyên văn trong public state của
  `expectedset:<setID>`. Mọi thành viên kênh, kể cả Org1, đọc được chúng và chứng thư người gửi giao dịch từ block và
  state của peer mình. Orderer và mọi thành viên kênh còn thấy các đối số công khai của giao dịch. Peer của Org2 và Org3 giữ
  toàn bộ private data của phiếu (`pseudoID`, nhãn, conf, hash ảnh, salt). Chaincode không chặn được các việc này. Suy từ
  tài liệu Fabric và `collections.json`, chưa kiểm trên mạng thật (NOT RUN).
- Q-06 thuộc B04 (đã hoãn).

## Thiết kế

- **Tổ chức (MSP):** `Org1MSP` (ban tổ chức, đăng ký mô hình), `Org2MSP` (tổ kiểm phiếu, ghi kết quả; đóng lô đang tắt), `Org3MSP` (giám sát, khóa expected set, xác minh).
  Chaincode kiểm tra MSP qua `requireMSP`, **và** vai trò nghiệp vụ qua `requireRole` (thuộc tính Fabric CA `role`,
  tách biệt với MSP — hai danh tính cùng MSP có thể khác vai trò). Hạ tầng cấp attribute `role` khi enroll
  **chưa có trong repo**, mới chỉ có logic kiểm tra phía chaincode.
- **Endorsement:** `OutOf(2, ...)`, cần 2 trong 3 tổ chức. Tên MSP khớp với test-network của fabric-samples. Với `RecordBallot`, client chỉ được xin endorsement ở peer của Org2 và Org3: yêu cầu gửi tới peer của Org1 sẽ cho peer đó thấy salt, nhãn, độ tin cậy và hash ảnh (dữ liệu transient), và chaincode không chặn được việc này. Điều này suy từ mã và tài liệu Fabric, chưa kiểm trên mạng thật (NOT RUN).
- **Ghi một lần:** `putNew`/`putNewPrivate` không ghi đè khóa đã có, nên bản ghi đã commit không sửa được.
- **Bí mật phiếu (WP-01):** sổ cái công khai chỉ giữ cam kết `ballotcommit:<commit>` (không có `pred`/`conf`/`imageSha256`/
  tên file). Bản ghi đầy đủ chỉ nằm trong collection private `BallotPrivate`, khóa bằng `pseudoID` ngẫu nhiên
  (thay cho tên file — xem `src/commitment.py`). `commit = SHA-256(salt || pseudoID|pred|conf|imageSha256)`,
  `salt` 32 byte do client sinh, không bao giờ đưa vào artifact công khai (`fabric_batch.json`); `RecordBallot`
  tái tính commit từ transient và từ chối nếu không khớp. `VerifyBallot` làm điều tương tự để xác minh độc lập.
- **Toàn vẹn lô (WP-02, PM-04; đóng lô và xác nhận tập rỗng đang tắt, xem mục trên):**
  `RegisterExpectedBallots`/`LockExpectedSet` tạo "expected set" —
  danh sách commitment dự kiến của một lô, khóa bởi Org3/`supervisor`. Theo thiết kế (đang tắt), `CommitBatch(batchID, setID)` **không nhận**
  root/count từ client: tự đọc expected set đã khóa, đối chiếu từng ref với `ballotcommit:` trên sổ cái (thiếu một ref
  là từ chối cả lô), rồi mới tự tính root/count. `VerifyBatch(batchID)` tái tính lại từ dữ liệu sổ cái, không nhận lá
  từ client. Lô 0 phiếu: `AttestEmptySet` đang tắt, chưa hỗ trợ.
- **Merkle v2:** domain-separated (`leaf=SHA-256(0x00‖commit)`, `node=SHA-256(0x01‖l‖r)`), lá lẻ cuối đẩy lên không
  nhân đôi (chống `[a,b,c]==[a,b,c,c]`). Lá là commitment hex, không phải chuỗi phân cách `|` như bản cũ.
- Thiết kế đầy đủ, phương án đã cân nhắc và câu hỏi còn mở: `tien-do/wp01-wp02-ke-hoach-2026-11-28.md` và
  `tien-do/wp01-wp02-revision-round1-2026-11-28.md` trong project.

## Chạy (khi có môi trường Docker)

```bash
cd modules/ballot-validation-ai && python main.py         # đang khóa; khi mở khóa tạo electoral-local/results/runs/<run_id>/fabric_batch.json
cd ../blockchain-ledger/chaincode/ballot && go test ./...    # kiểm thử chaincode và Merkle
FABRIC_SAMPLES=~/fabric-samples ../../network/deploy.sh    # cần mạng 3 tổ chức đã lên
```

Trước khi dùng thật, hãy kiểm tra lại đường dẫn trong `deploy.sh` theo phiên bản fabric-samples.

## Chạy trên Docker

Pipeline (Python) chạy trong container:

```bash
# từ thư mục gốc repo electoral-system
docker build -t ballot-ai .
mkdir -p ../electoral-local
docker run --rm -v "$PWD/../electoral-local:/electoral-local" ballot-ai
```

Lệnh trên chưa được kiểm chứng. Pipeline hiện dừng ở khóa phê duyệt. Một lần chạy đã được phê duyệt còn cần `BALLOT_SALT_KEY` và `BALLOT_SECRETS_DIR` ([README module AI](../ballot-validation-ai/README.md), mục 5), lệnh trên chưa truyền hai biến này. `BALLOT_SECRETS_DIR` phải trỏ tới một thư mục được mount và nằm ngoài Git work tree, nếu không kho mở cam kết sẽ mất khi container bị xóa (`--rm`).

Mạng Fabric dùng `test-network` của fabric-samples (cần Docker, Go và Fabric binary):

```bash
curl -sSLO https://raw.githubusercontent.com/hyperledger/fabric/main/scripts/install-fabric.sh
bash install-fabric.sh docker samples binary          # tải fabric-samples + image + binary
cd fabric-samples/test-network
./network.sh up createChannel -c electionchannel -ca   # mạng 2 tổ chức (Org1, Org2)
./addOrg3/addOrg3.sh up -c electionchannel -ca        # thêm Org3 (cần để đủ 3 tổ chức)
cd /path/to/electoral-system/modules/blockchain-ledger
FABRIC_SAMPLES=$HOME/fabric-samples ./network/deploy.sh   # triển khai chaincode, chạy một lần
```

Lưu ý: `deploy.sh` giả định `electionchannel` và thư mục `organizations/` của test-network; chưa kiểm thử trên máy thật.
