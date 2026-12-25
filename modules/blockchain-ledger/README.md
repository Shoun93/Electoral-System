# Sổ cái blockchain: Hyperledger Fabric

Lưu kết quả phân loại phiếu lên sổ cái Hyperledger Fabric với 3 tổ chức, endorsement chaincode 2-trong-3 (riêng ghi
private data cần cả Org2 và Org3), collection riêng cho dữ liệu nhạy cảm và gốc Merkle cho từng lô (đóng lô đang tắt
cho đến B03).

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

- **Khóa tập không phải là phê duyệt.** `LockExpectedSet` chuyển tập từ PROPOSED sang LOCKED và đòi đúng số lượng, gốc
  Merkle của tập. Chaincode không kiểm được người khóa có lấy hai giá trị này từ nguồn độc lập với sổ cái hay không, nên
  lời khóa không chứng minh Org3 đã duyệt nội dung cuối cùng của tập.
- **Hệ quả:** không đóng được lô nào, nên `VerifyBatch` luôn báo không có lô trên kênh mới. Chưa xác nhận được điểm kiểm
  phiếu không có phiếu. Tập đã khóa nhầm chưa sửa được.
- **Giới hạn:** chốt chặn chỉ nằm trong chaincode. Org1 và Org2 có thể cài một gói chaincode khác không có chốt mà vẫn
  đủ endorsement `OutOf(2, ...)`, hoặc commit một định nghĩa chaincode mới không có chốt (chính sách mặc định MAJORITY).
  Cả hai suy từ tài liệu Fabric, chưa kiểm chứng trong repo này. Vì vậy không khẳng định có kiểm soát kép ở mức triển khai.
  `OutOf(2, ...)` là hai tổ chức ký, không phải hai người phê duyệt. Chaincode chỉ so mã băm định danh chứng thư, không
  chứng minh có hai người khác nhau.
- Bản này cần kênh mới (chaincode sequence 1).

## Quyền đọc nhật ký kiểm toán: Q-06 NOT_IMPLEMENTED

- **Q-06 NOT_IMPLEMENTED.** Chưa có nhật ký kiểm toán giới hạn người đọc. Chaincode không có hàm đọc lịch sử, đọc theo
  dải khóa hay truy vấn tự do. `GetBallotCommit` chỉ trả `commit` và MSP đã ghi; `VerifyBallot` chỉ trả đúng/sai và
  `ListUnbatchedRefs` trả các ref chưa vào lô, cả hai chỉ cho Org2/`counting_officer` và Org3/`supervisor`; `VerifyBatch` chỉ
  trả đúng/sai; `VerifySet` trả trạng thái tập và đúng/sai.
- **Giới hạn ở mức sổ cái (PD-31, PM đã chấp nhận).** `recorderHash` và `approverHash` (mã băm định danh, là bút danh)
  nằm trong public state của `expectedset:<setID>`. Mọi thành viên kênh, kể cả Org1, đọc được chúng, và đọc được chứng
  thư người gửi giao dịch từ block trên peer của mình. Orderer và mọi thành viên kênh còn thấy các đối số công khai của giao dịch. Peer của Org2 và Org3 giữ
  toàn bộ private data của phiếu (`pseudoID`, nhãn, conf, hash ảnh, salt). Chaincode không chặn được các việc này. Suy từ
  tài liệu Fabric và `collections.json`, chưa kiểm trên mạng thật (NOT RUN).
- Q-06 thuộc B04. Bản này chỉ có phần tắt bề mặt đọc (B04-FC); chức năng nhật ký chưa được phép viết.

## Thiết kế

- **Tổ chức (MSP):** `Org1MSP` (ban tổ chức, đăng ký mô hình), `Org2MSP` (tổ kiểm phiếu, ghi kết quả; đóng lô đang tắt), `Org3MSP` (giám sát, khóa expected set, xác minh).
  Chaincode kiểm tra MSP qua `requireMSP`, **và** vai trò nghiệp vụ qua `requireRole` (thuộc tính Fabric CA `role`,
  tách biệt với MSP — hai danh tính cùng MSP có thể khác vai trò). Hạ tầng cấp attribute `role` khi enroll
  **chưa có trong repo**, mới chỉ có logic kiểm tra phía chaincode.
- **Endorsement:** chính sách chaincode `OutOf(2, ...)`, cần 2 trong 3 tổ chức. Tên MSP khớp với test-network của fabric-samples. Với `RecordBallot`, client chỉ được xin endorsement ở peer của Org2 và Org3: yêu cầu gửi tới peer của Org1 sẽ cho peer đó thấy salt, nhãn, độ tin cậy và hash ảnh (dữ liệu transient), và chaincode không chặn được việc này. Điều này suy từ mã và tài liệu Fabric, chưa kiểm trên mạng thật (NOT RUN).
- **Chính sách ghi private data:** chaincode vẫn là `OutOf(2, ...)`; collection `BallotPrivate` đòi
  `AND('Org2MSP.peer','Org3MSP.peer')` (`chaincode/ballot/collections.json`). Vì vậy `RecordBallot` cần cả Org2 và Org3, không
  cần Org1. **Peer của Org2 hoặc Org3 ngừng thì không ghi được phiếu nào.** Suy từ tài liệu Fabric và test stub; NOT RUN
  trên Fabric.
- **Ghi một lần:** `putNew`/`putNewPrivate` không ghi đè khóa đã có, nên bản ghi đã commit không sửa được.
- **Bí mật phiếu (WP-01):** sổ cái công khai chỉ giữ cam kết `ballotcommit:<commit>` (không có `pred`/`conf`/`imageSha256`/
  tên file). Bản ghi đầy đủ chỉ nằm trong collection private `BallotPrivate`, khóa bằng `pseudoID` ngẫu nhiên
  (thay cho tên file — xem `src/commitment.py`). `commit = SHA-256(salt || pseudoID|pred|conf|imageSha256)`,
  `salt` 32 byte do client sinh, không bao giờ đưa vào artifact công khai (`fabric_batch.json`); `RecordBallot`
  tái tính commit từ transient và từ chối nếu không khớp. `VerifyBallot` làm điều tương tự để xác minh độc lập.
- **Tập và lô (B02; đóng lô và xác nhận tập rỗng đang tắt, xem mục trên):**

  | Hàm | Ai gọi | Việc làm |
  |---|---|---|
  | `RegisterExpectedBallots(setID, refsJSON)` | Org2 / `counting_officer` | Đăng ký cả tập một lần: `set_<32 hex>`, ref tăng dần nghiêm ngặt, tối đa 100; một ref thuộc tối đa một tập |
  | `LockExpectedSet(setID, count, root)` | Org3 / `supervisor` | Khóa đúng số lượng và gốc; người khóa khác người đăng ký; mọi ref đã có `ballotcommit` |
  | `RejectExpectedSet(setID)` | Org3 / `supervisor` | Từ chối tập chưa khóa, giải phóng ref; `setID` không dùng lại |
  | `CommitBatch(batchID, setID, refsJSON)` | **đang tắt** | Theo thiết kế: `batch_<32 hex>`, tối đa 20 ref, đoạn liền nhau của tập đã khóa; một tập chia được nhiều lô rời nhau; root và count do chaincode tính |
  | `VerifyBatch(batchID)` | mọi thành viên kênh | Tính lại từ bản ghi lô; kiểm trạng thái tập, ref liền nhau, `refbatch`, `ballotcommit`. `true` không có nghĩa tập đã đóng |
  | `VerifySet(setID)` | mọi thành viên kênh | Trạng thái tập; `verified` chỉ đúng khi tập CLOSED và các lô phủ kín. Chưa hàm nào đóng được tập |
  | `ListUnbatchedRefs(setID)` | Org2 hoặc Org3 (đúng role) | Ref chưa vào lô của tập LOCKED hoặc CLOSED |

  Giới hạn 100 và 20 là giá trị thử tổng hợp, chưa đo. Bản ghi public: `ballotcommit:` (cam kết, MSP ghi), `refowner:`,
  `expectedset:` (refs, count, root, trạng thái, mã băm định danh), `batch:` (setID, refs, count, root, mã băm định danh),
  `refbatch:`, `model:`. Lô 0 phiếu: `AttestEmptySet` đang tắt, chưa hỗ trợ.
- **Giới hạn Q3.22 của B02:** `VerifySet` không nhận ra một bản ghi lô thừa trong một số trường hợp; xem
  [release notes](../../docs/release/RELEASE_NOTES.md) mục 6.
- **Đầu vào:** `RecordBallot` từ chối trường lạ, dữ liệu thừa và `conf` ngoài [0, 1] hoặc quá 4 chữ số thập phân.
  `RecordModelAnchor` chỉ giới hạn theo MSP Org1, chưa theo role.
- **Đối soát ngoại tuyến:** `tools/reconcile_ledger.py <export.json> <report.json> [--max-bytes N]` (mặc định 100 MiB). Công
  cụ tin bản export; `CLEAN` không có nghĩa tập đã đóng hay đã chia lô hết; bản export Fabric thật: NOT RUN.
- **Merkle v2:** domain-separated (`leaf=SHA-256(0x00‖commit)`, `node=SHA-256(0x01‖l‖r)`), lá lẻ cuối đẩy lên không
  nhân đôi (chống `[a,b,c]==[a,b,c,c]`). Lá là commitment hex, không phải chuỗi phân cách `|` như bản cũ.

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

Lệnh trên chưa được kiểm chứng. Pipeline hiện dừng ở khóa phê duyệt. Một lần chạy đã được phê duyệt còn cần `BALLOT_SALT_KEY` và `BALLOT_SECRETS_DIR` ([README module AI](../ballot-validation-ai/README.md), mục 5), lệnh trên chưa truyền hai biến này. `BALLOT_SECRETS_DIR` phải trỏ tới một thư mục được mount và nằm ngoài Git work tree, nếu không kho mở cam kết sẽ mất khi container bị xóa (`--rm`). Cả thư mục này và `results_dir` cần hệ thống file có hard link ([release notes](../../docs/release/RELEASE_NOTES.md) mục 10).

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
