# Sổ cái blockchain: Hyperledger Fabric

Lưu kết quả phân loại phiếu lên sổ cái Hyperledger Fabric với 3 tổ chức, endorsement chaincode 2-trong-3 (riêng ghi
private data cần cả Org2 và Org3), collection riêng cho dữ liệu nhạy cảm và gốc Merkle cho từng lô (đóng lô đang tắt
cho đến B03).

## Trạng thái kiểm thử

| Thành phần | File | Trạng thái |
|---|---|---|
| Cây Merkle (Go, thư viện chuẩn) | `chaincode/ballot/merkle/` | ✅ Đã kiểm thử: `go test ./merkle/` |
| Cây Merkle (Python) | `modules/ballot-validation-ai/src/merkle.py` | ✅ Cùng vector với Go |
| Chaincode (MSP, ghi một lần, private data, verify) | `chaincode/ballot/main.go` | ⚠️ `go vet`, `go test` với stub giả trong CI. Đã chạy tay trên mạng Fabric ngày 2027-01-02 ([hồ sơ](../../docs/evidence/fabric_2027-01-02/REPORT.md)); chưa có kiểm thử tự động trên mạng |
| Collection riêng | `chaincode/ballot/collections.json` | ⚠️ Đã triển khai 2027-01-02; chưa kiểm riêng chính sách ghi `AND`, chưa kiểm Org1 không giữ private data |
| Hàm chuẩn bị B03, B04, Q3.22 | `chaincode/ballot/b03prep/` | ⚠️ Unit test. Chaincode không import; chưa hoạt động ([thiết kế](../../docs/design/ledger_b03_b04_prep.md)) |
| Triển khai mạng (cách cũ, gói mã Go) | `network/deploy.sh` | ⚠️ Chưa chạy |
| Triển khai CCaaS | `network/deploy_ccaas.sh`, `network/ccaas/` | ✅ Đã chạy 2027-01-02, một lần, `sequence 1` ([hồ sơ](../../docs/evidence/fabric_2027-01-02/REPORT.md)). Nâng cấp và chạy lại sau lần dở dang: NOT RUN |
| Đo hiệu năng và kịch bản lỗi | `benchmark/` | ✅ Đã chạy 2027-01-02: lượt đo và 4 ca lỗi ([hồ sơ](../../docs/evidence/fabric_2027-01-02/REPORT.md)). CI chỉ chạy `node --test` với gateway giả (job `node-tests`) |
| Gửi kết quả của mô hình | không có | ❌ NOT_IMPLEMENTED: chưa có lớp gửi giao dịch. Một lần đánh giá ngày 2027-01-02 đã gửi 2500 phiếu giả lập bằng công cụ riêng: PASS ([hồ sơ](../../docs/evidence/fabric_model_2027-01-02/REPORT.md)) |
| Đồng thuận PBFT / SmartBFT | `network/bft/`, `../ballot-validation-ai/src/pbft.py` | ⚠️ Đã cấu hình SmartBFT 4 orderer cho Fabric 3.1.5 (**NOT RUN** trên mạng Fabric thật); mô phỏng PBFT 3 pha cục bộ bằng Python có unit test (`test_pbft.py`) |

Các mục ⚠️ chưa được kiểm chứng đủ trên mạng Fabric; phần còn thiếu ghi ở từng dòng.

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
  cần Org1. **Peer của Org2 hoặc Org3 ngừng thì không ghi được phiếu nào.** Đã thấy trên Fabric
  ngày 2027-01-02 khi dừng từng peer; chưa kiểm riêng chính sách collection.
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
  [release notes](../../docs/release/RELEASE_NOTES.md) mục 6. Hàm `b03prep.StrayBatches` tìm được bản ghi đó nhưng
  không giao dịch nào gọi nó, nên giới hạn vẫn còn.
- **Đầu vào:** `RecordBallot` từ chối trường lạ, dữ liệu thừa và `conf` ngoài [0, 1] hoặc quá 4 chữ số thập phân.
  `RecordModelAnchor` chỉ giới hạn theo MSP Org1, chưa theo role.
- **Đối soát ngoại tuyến:** `tools/reconcile_ledger.py <export.json> <report.json> [--max-bytes N]` (mặc định 100 MiB). Công
  cụ tin bản export; `CLEAN` không có nghĩa tập đã đóng hay đã chia lô hết; bản export Fabric thật: NOT RUN.
- **Merkle v2:** domain-separated (`leaf=SHA-256(0x00‖commit)`, `node=SHA-256(0x01‖l‖r)`), lá lẻ cuối đẩy lên không
  nhân đôi (chống `[a,b,c]==[a,b,c,c]`). Lá là commitment hex, không phải chuỗi phân cách `|` như bản cũ.

## Chạy (khi có môi trường Docker)

```bash
cd modules/ballot-validation-ai && python main.py         # huấn luyện thật, cần văn bản PM cho phép; tạo electoral-local/results/runs/<run_id>/fabric_batch.json
cd ../blockchain-ledger/chaincode/ballot && go test ./...    # kiểm thử chaincode và Merkle
FABRIC_SAMPLES=~/fabric-samples ../../network/deploy.sh    # cần mạng 3 tổ chức đã lên
```

Trước khi dùng thật, hãy kiểm tra lại đường dẫn trong `deploy.sh` theo phiên bản fabric-samples.

## Đồng thuận và endorsement

- **Raft** (`etcdraft`, đang dùng theo test-network trong lượt chạy 2027-01-02) chịu được orderer **ngừng** khi còn đa số, không chịu được orderer
  **độc hại** ([ordering_service.md][ord]). test-network mặc định chỉ có một orderer, nên orderer đó ngừng là mạng ngừng ghi.
- **SmartBFT** có từ Fabric 3.0 ([ordering_service.md][ord]; cấu hình mẫu bốn node trong [bft_configuration.md][bft]). Repo đã thêm bộ cấu hình và script 4 orderer tại [`network/bft/`](network/bft/) (kèm kiểm tra tĩnh `test_bft_config.py`), nhưng **NOT RUN** trên mạng Fabric 3.1.5 thật.
- **PBFT cục bộ** đã được mô phỏng 3 pha (PRE_PREPARE / PREPARE / COMMIT + VIEW_CHANGE / NEW_VIEW, MAC HMAC-SHA256) tại `modules/ballot-validation-ai/src/pbft.py` kèm unit test `tests/test_pbft.py`. Đây không phải triển khai mạng đa máy hay SmartBFT của Fabric.
- `OutOf(2, ...)` và `AND(...)` là **chính sách endorsement** (tổ chức nào phải ký kết quả giao dịch), không phải đồng
  thuận: chúng không sắp thứ tự giao dịch.

| Bài báo được viết | Bài báo không được viết |
|---|---|
| Thiết kế dùng Hyperledger Fabric; lượt chạy 2027-01-02 dùng orderer Raft | Lượt chạy Fabric 2027-01-02 đạt đồng thuận PBFT hoặc BFT, hay chịu được orderer độc hại |
| Chaincode yêu cầu endorsement theo chính sách `OutOf`/`AND` (test stub) | Endorsement nhiều tổ chức là đồng thuận BFT |
| Đã viết script CCaaS, client đo và kịch bản lỗi, **chưa chạy** | Bất kỳ số TPS, độ trễ, kích thước world state hay kết quả chịu lỗi nào |
| Đã viết cấu hình SmartBFT 4 orderer (**NOT RUN** trên Fabric thật) và mô phỏng PBFT cục bộ (có unit test) | Nguyên mẫu đã kiểm chứng SmartBFT trên mạng Fabric thật |

Bảng này viết trước lượt chạy 2027-01-02, nên dòng thứ ba không còn đúng với hiện trạng. Việc đưa số đo mới vào bài báo chờ PM quyết định.

## Triển khai CCaaS

Quy trình dưới đây đã chạy ngày 2027-01-02 ([hồ sơ](../../docs/evidence/fabric_2027-01-02/REPORT.md)).

Chaincode chạy thành server riêng khi có `CHAINCODE_SERVER_ADDRESS` và `CORE_CHAINCODE_ID_NAME`; kết nối peer–chaincode
**không TLS** (`tls_required: false`), nên salt và nhãn (transient) đi dạng rõ trên mạng Docker. Chỉ dùng dữ liệu tổng hợp.
Gói chaincode là `metadata.json` (`type: ccaas`) và `code.tar.gz` chứa `connection.json` ([cc_service.md][ccs],
[builder][build] có sẵn trong [image peer][img] và khai trong [core.yaml][core]).

Fabric 3.1.6 phát hành ngày 2026-12-17, có gia cố bảo mật ([nguồn](https://newreleases.io/project/github/hyperledger/fabric/release/v3.1.6), đọc 2026-12-27); PM chưa quyết định phiên bản (BD-05), các lệnh trong README này giữ 3.1.5.

Cần: Linux, Docker, GNU tar, `jq` (`addOrg3.sh` dùng), Fabric 3.1.5 binary và image, fabric-samples. Lệnh chạy từ đầu:

```bash
export REPO=/path/to/Electoral-System FABRIC_SAMPLES=$HOME/fabric-samples
export TN=$FABRIC_SAMPLES/test-network
cd "$HOME"
curl -sSLO https://raw.githubusercontent.com/hyperledger/fabric/v3.1.5/scripts/install-fabric.sh
bash install-fabric.sh --fabric-version 3.1.5 docker samples binary
# fabric-samples không có tag v3.x, nên lấy đúng commit đã đối chiếu
git -C "$FABRIC_SAMPLES" checkout 5789681b4f4d24e58fa40f19a69f5496892374b6
cd "$TN"
./network.sh up createChannel -c electionchannel -ca
(cd addOrg3 && ./addOrg3.sh up -c electionchannel -ca)
"$REPO/modules/blockchain-ledger/network/deploy_ccaas.sh"      # đối số tùy chọn: sequence, mặc định 1
```

- Script cài một gói riêng cho mỗi tổ chức (địa chỉ container khác nhau, nên package ID khác nhau). Không dùng mẫu
  `{{.peername}}` như [deployCCAAS.sh][dep], vì [compose của Org3][org3] khai `peername` là `peer0org1`.
- Nâng cấp: chạy với sequence kế tiếp. Chạy lại cùng sequence sau lần dở dang (hoặc sau khi đã commit) thì bước đã làm
  được bỏ qua: phê duyệt trùng nội dung bị Fabric từ chối với thông báo riêng ([lifecycle.go][lc]), container đang dừng
  được `docker start`. Container khác image hay package ID thì script dừng. Mới thử với `peer`/`docker` giả.
- Script không xóa gì của mạng. Container chaincode cũ còn lại; người vận hành tự dọn.
- Sau khi stop/start peer hoặc khởi động lại máy, kiểm tra container `ballot-ccaas-org*` còn chạy.

## Đo hiệu năng và kịch bản lỗi

Đã chạy ngày 2027-01-02; kết quả và giới hạn ở [hồ sơ](../../docs/evidence/fabric_2027-01-02/REPORT.md).

Client Node (>= 22.12) dùng `@hyperledger/fabric-gateway` 1.13.0, khóa phiên bản trong `package-lock.json`. Gọi chương
trình `peer` cho mỗi giao dịch sẽ đo cả thời gian khởi động chương trình. Bảng [tương thích][compat] của thư viện ghi
Fabric 2.4.4+ được hỗ trợ, chỉ kiểm thử với 2.5. Lượt 2027-01-02 chạy được với 3.1.5.

Chaincode đòi thuộc tính `role` trong chứng thư. Đăng ký hai danh tính (tự đặt mật khẩu, không commit):

```bash
export PATH=$FABRIC_SAMPLES/bin:$PATH
P=$TN/organizations/peerOrganizations
read -rs OFFICER_PW; read -rs SUPERVISOR_PW
CA2=$TN/organizations/fabric-ca/org2/ca-cert.pem
FABRIC_CA_CLIENT_HOME=$P/org2.example.com fabric-ca-client register --caname ca-org2 --id.name officer1 \
  --id.secret "$OFFICER_PW" --id.type client --id.attrs 'role=counting_officer:ecert' --tls.certfiles "$CA2"
fabric-ca-client enroll -u "https://officer1:$OFFICER_PW@localhost:8054" --caname ca-org2 \
  -M "$P/org2.example.com/users/officer1@org2.example.com/msp" --tls.certfiles "$CA2"
CA3=$TN/addOrg3/fabric-ca/org3/tls-cert.pem
FABRIC_CA_CLIENT_HOME=$P/org3.example.com fabric-ca-client register --caname ca-org3 --id.name supervisor1 \
  --id.secret "$SUPERVISOR_PW" --id.type client --id.attrs 'role=supervisor:ecert' --tls.certfiles "$CA3"
fabric-ca-client enroll -u "https://supervisor1:$SUPERVISOR_PW@localhost:11054" --caname ca-org3 \
  -M "$P/org3.example.com/users/supervisor1@org3.example.com/msp" --tls.certfiles "$CA3"
```

```bash
cd "$REPO/modules/blockchain-ledger/benchmark"
npm ci && npm test
export TEST_NETWORK=$TN
node bench.js --out "$HOME/ballot-bench"                   # --sizes --sets --repetitions --warmup --concurrency --seed
node faults.js --case org2-down --stop-container peer0.org2.example.com --out "$HOME/ballot-bench"
node faults.js --case org3-down --stop-container peer0.org3.example.com --out "$HOME/ballot-bench"
node faults.js --case org1-read --out "$HOME/ballot-bench"
node faults.js --case org2-only --out "$HOME/ballot-bench"
```

- **"Batch size" 10, 20, 50, 100 là số phiếu trong một expected set** (RecordBallot, RegisterExpectedBallots,
  LockExpectedSet). Đo `CommitBatch` **BLOCKED (B03)**: hàm đang tắt và giới hạn của nó là 20.
- Đầu ra JSON theo từng run và từng hàm: submitted, committed, lỗi theo mã; TPS trên số đã commit; p50/p95/p99
  (nearest rank, chỉ giao dịch đã commit) của endorse, submit-to-commit, tổng; kích thước thư mục LevelDB trước/sau
  (`du`, gồm mọi kênh, không phải kích thước logic); warm-up, concurrency, seed, run ID, CPU, image, và cấu hình khối
  đọc từ kênh bằng [`GetChannelConfig`][cscc]. Thư mục `--out` phải ở ngoài Git.
- **Số mặc định bị chặn bởi thời gian cắt khối, không phải năng lực sổ cái.** test-network đặt `BatchTimeout` 2 giây và
  `MaxMessageCount` 10 ([configtx.yaml][ctx]). Client gửi vòng kín, nên khi `--concurrency` (mặc định 5) nhỏ hơn
  `MaxMessageCount`, khối chỉ được cắt khi hết `BatchTimeout`: độ trễ và TPS khi đó phản ánh cấu hình này. Chọn
  `--concurrency` >= `maxMessageCount` (và `--sets` >= giá trị đó cho Register/Lock), chạy vài mức và ghi rõ mức đã dùng.
  Cấu hình khối đang áp dụng trên kênh được ghi vào đầu ra (`environment.channel`).
- Salt của bản ghi thử suy từ seed và run ID (không bí mật): chỉ dùng cho dữ liệu tổng hợp.
- Lỗi ở bước `submit` hoặc `commit-status` nghĩa là **không biết** giao dịch có commit hay không.

| Case | Mong đợi (PASS) | Ghi chú |
|---|---|---|
| `org2-down` | `RecordBallot` không commit khi peer Org2 dừng | gateway là peer Org3 |
| `org3-down` | `RecordBallot` không commit khi peer Org3 dừng | gateway là peer Org2 |
| `org2-only` | `RecordBallot` chỉ được Org2 endorse không commit | PASS chỉ khi mã commit là `ENDORSEMENT_POLICY_FAILURE`; gateway không kiểm chính sách khi client chỉ định tổ chức |
| `org1-read` | `VerifyBallot` của Org1 bị từ chối, của Org3 trả `true` | Là kiểm tra MSP/role **trong chaincode**; không kiểm `memberOnlyRead` của collection |

Mỗi case ghi `observed` và `verdict`. Trước khi gây lỗi, một lần ghi đối chứng phải thành công; nếu không, hoặc kết quả
không rõ, verdict là `INCONCLUSIVE`. Với hai case dừng peer, PASS chỉ khi giao dịch bị đánh dấu `ENDORSEMENT_POLICY_FAILURE` ở bước commit, hoặc endorsement lỗi
gắn với tổ chức đã dừng (không tìm được peer, endorsement của tổ chức đó lỗi, hoặc private data không phát tán được).
PASS ở hai case này không phải phép kiểm riêng cho chính sách endorsement. Không có `--stop-container`, client in lệnh `docker stop/start` và chờ Enter. Nếu ngắt client khi một peer đang dừng, tự chạy `docker start` cho peer đó.

**`org1-read` không chứng minh Org1 không đọc được collection `BallotPrivate`**; bằng chứng cần có là peer Org1 chỉ giữ
hash. Cách kiểm (NOT RUN): dựng mạng mới khác với mạng đo, thêm `-s couchdb` vào cả `network.sh up` và `addOrg3.sh up`,
triển khai, ghi vài phiếu, rồi liệt kê database của CouchDB Org1 (cổng 5984) và Org2 (7984, đối chứng). Tên database suy
từ [couchdbutil.go][couch]:

```bash
DB='electionchannel_ballot$$p$ballot$private'        # giá trị; bản hash có $$h thay cho $$p
for port in 5984 7984; do curl -s -u admin "http://localhost:$port/_all_dbs"; echo; curl -s -u admin "http://localhost:$port/${DB//\$/%24}"; echo; done
```

Mong đợi: cả hai có database `$$h`; Org2 có database `$$p` với `doc_count` > 0; Org1 không có database `$$p` hoặc
`doc_count` bằng 0. Phép này không kiểm kho private data ngoài state database.

Nguồn (mã và tài liệu trên GitHub, Fabric `v3.1.5`; fabric-samples ở commit `5789681`; chưa đối chiếu bằng mạng thật) là các liên kết trong những mục trên.

[ord]: https://github.com/hyperledger/fabric/blob/v3.1.5/docs/source/orderer/ordering_service.md
[bft]: https://github.com/hyperledger/fabric/blob/v3.1.5/docs/source/bft_configuration.md
[ccs]: https://github.com/hyperledger/fabric/blob/v3.1.5/docs/source/cc_service.md
[build]: https://github.com/hyperledger/fabric/blob/v3.1.5/ccaas_builder/cmd/build/main.go
[img]: https://github.com/hyperledger/fabric/blob/v3.1.5/images/peer/Dockerfile
[core]: https://github.com/hyperledger/fabric/blob/v3.1.5/sampleconfig/core.yaml
[cscc]: https://github.com/hyperledger/fabric/blob/v3.1.5/core/scc/cscc/configure.go
[dep]: https://github.com/hyperledger/fabric-samples/blob/5789681b4f4d24e58fa40f19a69f5496892374b6/test-network/scripts/deployCCAAS.sh
[org3]: https://github.com/hyperledger/fabric-samples/blob/5789681b4f4d24e58fa40f19a69f5496892374b6/test-network/addOrg3/compose/compose-org3.yaml
[lc]: https://github.com/hyperledger/fabric/blob/v3.1.5/core/chaincode/lifecycle/lifecycle.go
[ctx]: https://github.com/hyperledger/fabric-samples/blob/5789681b4f4d24e58fa40f19a69f5496892374b6/test-network/configtx/configtx.yaml
[couch]: https://github.com/hyperledger/fabric/blob/v3.1.5/core/ledger/kvledger/txmgmt/statedb/statecouchdb/couchdbutil.go
[compat]: https://github.com/hyperledger/fabric-gateway/blob/v1.13.0/docs/compatibility.md

## Chạy trên Docker

Pipeline AI (Python) chạy trong container: lệnh và giới hạn ở [README gốc](../../README.md#3-chạy-bằng-docker), mục 3 (**NOT RUN**).

Mạng Fabric dùng `test-network` của fabric-samples (cần Docker, Go và Fabric binary):

```bash
cd "$HOME"
curl -sSLO https://raw.githubusercontent.com/hyperledger/fabric/v3.1.5/scripts/install-fabric.sh
bash install-fabric.sh --fabric-version 3.1.5 docker samples binary          # tải fabric-samples + image + binary
# fabric-samples không có tag v3.x, nên lấy đúng commit đã đối chiếu
git -C "$HOME/fabric-samples" checkout 5789681b4f4d24e58fa40f19a69f5496892374b6
cd "$HOME/fabric-samples/test-network"
./network.sh up createChannel -c electionchannel -ca   # mạng 2 tổ chức (Org1, Org2)
(cd addOrg3 && ./addOrg3.sh up -c electionchannel -ca)   # thêm Org3 (cần để đủ 3 tổ chức)
cd /path/to/electoral-system/modules/blockchain-ledger
FABRIC_SAMPLES=$HOME/fabric-samples ./network/deploy.sh   # triển khai chaincode, chạy một lần
```

Lưu ý: `deploy.sh` giả định `electionchannel` và thư mục `organizations/` của test-network; chưa kiểm thử trên máy thật.
