# Release notes, Phase 1, Deliverable A (BẢN NHÁP)

- **Trạng thái:** bản nháp của WP I03, cập nhật trên `main` `035ff6a` (2026-12-24, sau pull request #44 đến #52). Chưa có bản ứng viên phát hành (RC). Tài liệu này không phải nghiệm thu Phase 1 và không cho phép triển khai.
- **Không sẵn sàng phát hành.** PM quyết định ngày 2026-12-24 08:30: không công bố hoặc phát hành Phase 1 như một bản sẵn sàng phát hành khi các cổng P0/P1 và pháp lý/bảo mật bắt buộc còn mở. Một bản chụp phục vụ nghiên cứu chỉ có thể được xem xét nếu ghi rõ là chưa sẵn sàng phát hành. Nguồn: Sổ quyết định, cập nhật thứ mười bảy.
- **Nhãn của mọi kết quả:** "đánh giá kỹ thuật trên dữ liệu giả lập".
- [LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.
- **Mẫu phiếu:** The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template. Synthetic CCCD numbers use real province codes and may coincide with real numbers (A-028).

Viết tắt nguồn: *Sổ quyết định* = [`FINAL_OPEN_DECISION_REGISTER.md`](../phase1/planning-closure/2026-12-20/FINAL_OPEN_DECISION_REGISTER.md). *Chỉ mục I02* = [`I02_evidence_index.md`](../evidence/I02_evidence_index.md). *README AI* = [`modules/ballot-validation-ai/README.md`](../../modules/ballot-validation-ai/README.md). *README sổ cái* = [`modules/blockchain-ledger/README.md`](../../modules/blockchain-ledger/README.md).

## 1. Có gì trong bản này

| Phần | Nội dung | Mức kiểm chứng |
|---|---|---|
| Khóa và file mật (A01) | Thiếu hoặc sai `BALLOT_SALT_KEY` thì dừng; mọi file mật nằm ngoài kho Git | Unit, static và integration với mô hình giả |
| Riêng tư của kết quả (A02) | Không có tên file ảnh trong kết quả; thứ tự ngẫu nhiên riêng cho từng file; bước xuất có danh sách cho phép; kho mở cam kết | Unit và integration với mô hình giả |
| Tách nhãn kỹ thuật và kết luận (A03, phần MSR) | `predict.py` chỉ đưa ra nhãn kỹ thuật. `business_status` luôn là `PENDING_REVIEW`, `legal_label` luôn là `LEGAL_UNRESOLVED` | Unit với mô hình giả |
| Chống ghi trùng (B01) | Mỗi cam kết thuộc một tập; mỗi hash ảnh khai báo chỉ dùng một lần | Unit với stub giả |
| Tắt đóng lô (B03-FC), bề mặt đọc (B04-FC) | Xem mục 5 và 7 | Unit với stub giả |
| Merkle và đối soát (B05), hợp đồng dữ liệu (I01) | Cùng gốc Merkle ở Go và Python; từ #52 cả hai chỉ nhận hex chữ thường 64 ký tự, với vector dùng chung (44 hợp lệ, 1 lá trùng, 12 bị từ chối); công cụ đối soát ngoại tuyến | Unit, trên file mẫu; T-CON-01 có phần integration với mô hình giả |
| Bằng chứng (I02) | 130 test trong phạm vi phát hành, chạy trên `c0010c8`, chạy lại trên `48909f2`, `0ef20ed` và `035ff6a`: 121 PASS, 9 NOT RUN, 0 FAIL | Chỉ mục I02. Bản công khai ghi lượt CI `51527596381` trên commit merge `62f9999` của pull request #52, với `go.mod` và `requirements.lock` cam kết trong kho |
| Cổng chặn huấn luyện và OOF (A04-G) | Các hàm huấn luyện và OOF công khai từ chối chạy khi thiếu một trong ba cờ, xem mục 8 | Unit |
| Trạng thái luật (A04-R) | Trạng thái luật ghi đúng mức cài đặt; pipeline ghi kết quả luật; R10 được thử trên một trang phiếu giả lập | Unit và integration với mô hình giả |
| Mô hình và sổ đăng ký (A05) | Mô hình C4.5 dạng JSON; kiểm trước khi nạp; chuỗi băm và mốc neo cho hai sổ đăng ký; kiểm drift không dùng Observed Test | Unit và integration với mô hình giả |
| Chuỗi cung ứng (WP-06A, chưa đủ) | Khóa gói Python của CI và image gốc; hạn chế quyền CI và container, xem mục 10 | Unit, static và CI. Không dựng image nào |

**Không có trong bản này:** bỏ phiếu trực tuyến, đăng ký và xác thực cử tri (R01, R02), PBFT/SmartBFT, backend, giao diện web, MLOps đầy đủ. File `KND – Hệ thống Bầu cử Điện tử.html` ở gốc kho là bản thiết kế giao diện cũ, có màn hình bỏ phiếu trực tuyến; nó nằm ngoài phạm vi (Q-09, C-003).

**Deliverable B: NOT STARTED** (B-Defer). C-001 và C-002 còn mở: chưa có ứng dụng demo Flask và chưa có tài liệu BA gốc của phần này. Ngày 2026-12-24 PM xác nhận: Deliverable B nằm ngoài phạm vi nghiệm thu Phase 1 hiện tại cho đến khi tài liệu BA gốc được cung cấp và PM cho phép mở lại. Đây là hoãn, không phải đóng. Nguồn: Sổ quyết định, PD-01.

### Bốn trạng thái, không gộp vào nhau

*Đã merge* là mã đã vào `main`. *CI đạt* là lượt CI #125 trên `035ff6a` thành công (trước đó: #122 trên `0ef20ed`); CI chỉ kiểm định dạng và `go vet`, kiểm gói cài đặt, chạy test Python và Go và, từ #52, chạy bộ I02. *Xác minh kỹ thuật* ghi kèm mức. *Đóng chính thức* là quyết định đóng phát hiện của PM: **chưa có phát hiện nào được đóng.** Không gói nào đã được thử trên Fabric thật, GPU, dữ liệu thật hay bằng cách dựng container.

| Gói (pull request) | Đã merge | CI đạt | Xác minh kỹ thuật | Đóng chính thức |
|---|---|---|---|---|
| A01, A02, A03-MSR, B01, B05, B03-FC, B04-FC, I01a, I01b, I02 | Có | Có | Unit hoặc mô hình giả, dữ liệu giả lập (mục 2). PM đã nghiệm thu gói ở mức đó (A02 với A-AC-02 INCOMPLETE; I02 với A-AC-20 INCOMPLETE) | Không |
| I03 (#42) | Có | Có | Chỉ kiểm văn bản; bản nháp, A-AC-21 INCOMPLETE. PM chưa nghiệm thu | Không |
| DOC-1 (#44) | Có | Có | Chỉ kiểm văn bản; các lệnh chưa chạy | Không |
| A04-G (#45), A04-R1 (#47), A05-L (#46) | Có | Có | Unit, dữ liệu giả lập | Không |
| A04-R2 (#48) | Có | Có | Unit, một trang phiếu giả lập | Không |
| A04-R3 (#49), A05-P (#51) | Có | Có | Unit và integration, mô hình giả | Không |
| WP-06A (#50) | Có | Có | Một phần: unit, static và CI (A-AC-16 INCOMPLETE) | Không |
| Cập nhật B05 và I02 (#52) | Có | Có | Unit, dữ liệu giả lập. Không có ghi nhận PM nghiệm thu (mục 5) | Không |

Các gói I03, DOC-1, A04, A05 và WP-06A chưa được PM nghiệm thu. PM chấp nhận việc merge #49 đến #51 (2026-12-24 10:34); việc đó không đóng phát hiện nào.

## 2. Tiêu chí nghiệm thu và chỉ mục bằng chứng

PASS trong bảng chỉ có nghĩa ở mức ghi kèm. Kết quả từng test, lệnh, môi trường và commit: Chỉ mục I02. Log gốc và biên bản của PM nằm trong kho lưu nội bộ; [`EVIDENCE_INDEX.md`](../phase1/planning-closure/2026-12-20/EVIDENCE_INDEX.md) ghi SHA-256 của chúng.

| Tiêu chí | WP | Trạng thái | Ghi chú |
|---|---|---|---|
| A-AC-01, A-AC-26 | A01 | PASS (unit, static; mô hình giả) | Đã nghiệm thu |
| **A-AC-02** | A02 | **INCOMPLETE** | Điểm (8): giới hạn phải có trong release notes, bản này mới là nháp. Điểm (6): `predict.py` còn in kết quả từng phiếu, xem mục 4. A02 được giữ nghiệm thu ở mức mô hình giả |
| A-AC-27 | A02 | PASS (unit và integration với mô hình giả) | Đã nghiệm thu |
| A-AC-03a | A03 | PASS (unit) | Đã nghiệm thu |
| **A-AC-04** | A04-R | **INCOMPLETE** | Trạng thái luật và việc ghi kết quả đạt với mô hình giả. Còn thiếu: quy tắc 1–3 ô vẫn viết sẵn trong `predict.py` (A-008); T-LBL-13 chưa có test vì chờ quyết định về INVALID và BLANK `[Legal confirmation needed]`. PM chưa nghiệm thu |
| **A-AC-05** | A04-G | **INCOMPLETE** | Cổng chặn đạt ở mức unit. Tiêu chí không cho phép test mở cờ rồi chạy hàm huấn luyện thật, nhưng bộ test còn làm việc này (mục 8). PM chưa nghiệm thu |
| **A-AC-16** | WP-06A | **INCOMPLETE** | `test_supply_chain.py` 2/2 PASS. Thiếu hash của torch, digest image và kiểm lỗ hổng Go (mục 10) |
| A-AC-17 | A05 | PASS (mô hình giả, dữ liệu giả lập) | PM chưa nghiệm thu. Phải chạy lại trên RC |
| A-AC-06, A-AC-07 | B01, B03-FC, B05 | PASS (unit) | Chỉ phát hiện trùng khi hash được khai báo giống nhau; không phát hiện ảnh quét lại hay hash khai sai |
| A-AC-12, A-AC-13 | B05 | PASS (unit, file mẫu) | Đã nghiệm thu trước #52; thay đổi của #52 chưa có ghi nhận nghiệm thu |
| A-AC-23, A-AC-24 | B03-FC, B04-FC | PASS (unit) | Không có bằng chứng ở mức triển khai |
| **A-AC-15** | I04 | **NOT RUN** | I04 chưa có lệnh bắt đầu |
| **A-AC-18** | A06 | **INCOMPLETE** | Đã có quyết định PD-09 (mục 3). Còn phải kiểm trên RC |
| **A-AC-19** | I01 | **INCOMPLETE** | Chưa có artifact từ pipeline thật; chưa quyết chỗ đặt trường nguồn gốc mô hình |
| **A-AC-20** | I02 | **INCOMPLETE** | Phải chạy lại toàn bộ trên RC |
| **A-AC-21** | I03 | **INCOMPLETE** | Bản này là nháp; mục 9 chưa có phê duyệt của PM |

A-AC-04, A-AC-05, A-AC-16 và A-AC-17 không thuộc phạm vi MSR ban đầu; PM cho phép làm các gói này hoặc chúng được làm theo chỉ thị ngày 2026-12-24.

**Tiêu chí ngoài phạm vi MSR, không được tính là đạt:**

| Tiêu chí | Trạng thái |
|---|---|
| A-AC-08, A-AC-09, A-AC-10, A-AC-11 | Hoãn. PM quyết định (2026-12-24) bỏ T-AUD-04 khỏi Phase 1 |
| A-AC-03b | Phần dự phòng, chưa làm |
| A-AC-14 | Bị chặn: cần máy chạy Fabric |
| A-AC-22 | B07 không nằm trong bản này (PD-03 = C) |
| A-AC-25, A-AC-28 | Không áp dụng: chỉ dùng cho phương án PM không chọn |

PD-23 = B′, không phải C: không WP nào bị loại theo A02-X, nên không có thao tác nào bị tắt bằng `DISABLED_PENDING_A02`.

**9 test NOT RUN:**

| Test | Lý do |
|---|---|
| T-ACF-07, T-ACF-10, T-ACF-11, T-DCF-09 | Cần mạng Fabric thật. PM chấp nhận cho MSR (C-4) |
| T-XA-04, T-XA-12 | Chưa có ngưỡng ô nhỏ của PD-32 `[Legal confirmation needed]`, nên không xuất file chỉ số nào |
| T-DOC-01, T-DOC-02 | Kiểm tài liệu này trên RC |
| T-CI-01 | Cần nhãn RC (I04) |

Danh sách 130 test của I02 không gồm các test mới của A04, A05 và WP-06A. Lượt CI `51527596381` chạy thêm 265 test ngoài 130 test đó, tất cả PASS. Bộ test Python có 319 test OK trên bản sao sạch của `035ff6a` (mô hình giả, dữ liệu giả lập).

**Khoảng trống bằng chứng.** Mã hiện tại chưa chạy trên Fabric thật, với pipeline thật, mô hình thật, Windows hay macOS. Các lần chạy được nhắc trong tài liệu cũ là HISTORICAL/UNVERIFIED. Kiểm tra vai trò và việc ghi private data mới có bằng chứng với stub giả. **Chính sách endorsement, tranh chấp MVCC và việc giới hạn peer nào giữ private data chưa có bằng chứng nào** (B-015). CI chạy test Go và bộ I02 với `go.mod` và `requirements.lock` của kho; lượt chạy tại chỗ dùng bản `go.mod` thay thế. Một số test kiểm ít hơn định nghĩa; cột *Limit* của Chỉ mục I02 ghi các giới hạn đã biết. Giới hạn về hex chữ hoa của T-MRK-01 không còn từ #52.

Nguồn: Chỉ mục I02; Sổ quyết định; `M01_scope_and_exclusions.md` của gói kế hoạch v2.3.2 (kho lưu nội bộ).

## 3. Dữ liệu cũ đã lộ trong lịch sử kho (PD-09; D-001, D-002 còn mở)

- **Commit `ffe6f73`** (2026-10-09) vẫn đi tới được từ `main`. Nó chứa hai mô hình, `predictions.csv` có tên file cạnh nhãn, và `hashchain.json` có tên file, nhãn, độ tin cậy, hash ảnh, cùng `fabric_batch.json` và hai file chỉ số. Các file bị bỏ khỏi cây ở `57b1777`, không bị bỏ khỏi lịch sử.
- **`docs/audit/known_failures_wrong_mark.csv`** từng có tên file. PR #35 thay cột đó bằng số ngẫu nhiên. Bản cũ vẫn đọc được trong lịch sử, và thứ tự dòng không đổi, nên số ngẫu nhiên không ẩn danh được dữ liệu cũ.
- **Quyết định của PM (2026-12-23 19:39): phương án B.** Giữ nguyên lịch sử, không rewrite, không force-push, ghi giới hạn này. Kho đang công khai. Không biết đã có ai tải chưa. PM xác nhận bản ghi quyết định này ngày 2026-12-24 08:30.
- **Không nạp hai mô hình cũ** `models/hybrid_c45.joblib` và `models/cnn_best.pt`: cả hai dùng pickle, nạp vào có thể chạy mã trong file.
- Dữ liệu là giả lập. Lần tìm khóa trong lịch sử chỉ là **regex-pattern scan only**: không thấy khóa không có nghĩa là lịch sử không chứa bí mật.

Nguồn: Sổ quyết định, PD-09.

## 4. Màn hình của `predict.py`

- Với từng phiếu, màn hình in **nhãn kỹ thuật, độ tin cậy và lý do**. Với nhãn `valid` và `multi_mark`, lý do có **số ô có dấu**; nhãn `blank` nói rõ không có dấu. Khi chạy cả thư mục, các dòng này có thể nằm lại trong nhật ký terminal.
- **Với 0 hoặc 5 ô có dấu, con số này làm lộ toàn bộ vị trí đánh dấu trên phiếu.**
- PM chấp nhận hành vi này **chỉ cho đánh giá kỹ thuật trên dữ liệu giả lập** (phương án (a), 2026-12-23 22:14 và 22:25). Quyết định này không coi điểm (6) của A-AC-02 là đạt và không thay cho xác nhận pháp lý của PD-05.
- **Trước khi chạy trên bất kỳ dữ liệu thật nào, bắt buộc xem xét lại và chuyển sang phương án (b):** chỉ in tổng số, chi tiết chỉ xuất qua `--csv`.
- Vẫn giữ: không in tên file ảnh, không kết luận hợp lệ hay không hợp lệ, không nêu ô nào có dấu.

Nguồn: README AI, mục 6; Sổ quyết định, cập nhật thứ mười lăm và mười sáu.

## 5. Thao tác đang tắt và Q-04

`CommitBatch` (đóng lô), `AttestEmptySet` (xác nhận tập rỗng) và `ProposeSupersedeExpectedSet` (thay thế tập) luôn trả lỗi `DISABLED_PENDING_B03_Q04` (PD-30 = b). Hệ quả:
- Không đóng được lô nào trong bản này.
- Chưa xác nhận được điểm kiểm phiếu không có phiếu.
- Tập đăng ký nhầm hoặc khóa nhầm không sửa được. Các cam kết trong tập đó không đăng ký lại được ở tập khác.
- Ghi lại cùng một ảnh, ví dụ khi chạy lại pipeline, bị từ chối. Chưa có đường sửa.

Giới hạn:
- **Khóa tập không phải là phê duyệt** nội dung cuối cùng của tập (B-026).
- Chaincode chỉ so định danh chứng thư của người đăng ký đầu tiên với người khóa; người nối thêm vào tập không được so (B-005). Việc đó có phải hai người khác nhau hay không phụ thuộc cách quản lý CA. `OutOf(2, …)` là hai tổ chức ký, không phải hai người phê duyệt.
- **Không khẳng định Q-04 ở mức triển khai.** Có hai đường vòng, đều [Unverified for this repo; NOT RUN], suy từ tài liệu Fabric: (1) với chính sách vòng đời mặc định MAJORITY, Org1 và Org2 có thể commit một định nghĩa chaincode không có chốt; (2) mỗi tổ chức tự cài gói chaincode của mình dưới cùng một định nghĩa, nên peer của Org1 và Org2 chạy gói không có chốt vẫn đủ `OutOf(2, …)` mà không cần Org3 hay giao dịch vòng đời nào. Chỉ thêm Org3 vào chính sách LifecycleEndorsement không đóng được đường (2).

Hai bản ghi thiết kế cho B02, B03 và B04 chưa được PM phê duyệt. Chưa được phép viết mã cho ba gói này, và các thao tác đóng vẫn tắt (PM, 2026-12-24).

Pull request #52 đã thay đổi ba file được bảo vệ. `merkle/merkle_test.go` thuộc B05, và PD-02 của B05 bao gồm vector dùng chung và các ca bị từ chối trong file này; hồ sơ không nói quyền đó có còn áp dụng sau khi B05 được nghiệm thu hay không. Với `merkle/merkle.go` và `.github/workflows/phase1-tests.yml`, hồ sơ dự án không có quyết định cấp PD-02 hay lệnh bắt đầu cho thay đổi này, và PD-14 = (a), ghi ngày 2026-12-22, giữ nguyên `merkle.go`. Thay đổi làm `merkle.Root` từ chối hex không phải chữ thường; nó chặt hơn, và test đạt. Chỉ thị của PM lúc 10:34 nói rằng chưa có mã sổ cái nào được phép viết. Đề nghị PM xác nhận sau hoặc yêu cầu hoàn lại `[CẦN PM XÁC NHẬN]`. Đây không phải mã của B02, B03 hay B04; `main.go` không đổi và các thao tác đóng vẫn tắt.

Nguồn: README sổ cái; `modules/blockchain-ledger/network/deploy.sh:12`; Sổ quyết định, PD-30 và FAB-Q04.

## 6. Giới hạn về riêng tư

- **Thứ tự ngẫu nhiên và các test thống kê không chứng minh bí mật lá phiếu.** Báo cáo ghép cặp cũng không chứng minh là không thể nối dữ liệu.
- Nằm ngoài phạm vi bảo vệ: người giữ ảnh gốc hoặc ảnh đánh dấu (A-006), thành viên private data Org2 và Org3 (B-014, L-001), người vận hành.
- Ảnh phiếu giả lập có thông tin cử tri giả lập nằm cạnh lựa chọn (A-006). PD-05: PM chọn chỉ dùng dữ liệu giả lập; **chưa có xác nhận pháp lý** `[Legal confirmation needed]`.
- Thành viên kênh thấy cặp pseudoID và cam kết, kích thước lô và thứ tự giao dịch. Chưa có lớp gửi giao dịch, nên quy tắc gửi theo thứ tự cam kết chưa kiểm được từ đầu đến cuối. Tập trên sổ cái chỉ có thứ tự đã sắp xếp nếu lớp gửi đăng ký mỗi tập trong một lần gọi đã sắp xếp.
- Hash của private data nằm trong block mà mọi thành viên kênh đọc được. Thành viên kênh giữ ảnh có thể xác nhận ảnh đó đã được ghi và tìm ra giao dịch, pseudoID và cam kết của nó. Nhãn thì không lộ theo đường này, vì salt không công khai. Suy từ mã và tài liệu Fabric, NOT RUN.
- `cache/*_probs.npz` và `processed/dataset.npz` (trong `electoral-local/`, ngoài kho Git) giữ thứ tự đầu vào; chỉ quyền truy cập bảo vệ chúng.
- Mô hình có thể làm lộ dữ liệu huấn luyện, nhất là lá C4.5 có ít mẫu. File JSON của mô hình ghi số mẫu theo nhãn ở mỗi nút.
- Client gửi `RecordBallot` tới peer của Org1 để xin endorsement sẽ cho peer đó thấy salt, nhãn, độ tin cậy và hash ảnh. Client phải tự chọn đúng peer; chaincode không chặn được.
- `detections.jsonl` (kết quả luật của các phiếu Observed Test) được phân loại `LOCAL_SECRET`. File không có định danh phiếu và có thứ tự ngẫu nhiên riêng, nên không truy được kết quả luật từ một cam kết.

**Hai sổ đăng ký `TEST_OBSERVED.json` và `metrics_log.json` (D-007, L-006):**
- Mỗi mục mới lưu SHA-256 của mọi mục trước nó. Manifest của mỗi lượt chạy hoàn tất neo số mục và mã băm của hai sổ; lượt chạy sau so lại trước khi ghi.
- **Không phát hiện được:** thay đổi của người sửa được cả manifest; việc xóa thư mục của một lượt chạy (hoặc manifest của nó); thay đổi đối với các mục thêm sau lượt chạy hoàn tất gần nhất.
- Mỗi lúc chỉ được chạy một lượt. Phải giữ bản sao lưu của cả hai file sổ: mục đã mất không dựng lại được.

**Kho mở cam kết:**
- Token Fernet để lộ thời điểm tạo ở mức lượt chạy.
- Mất kho hoặc bản ghi khóa của một lượt chạy thì không mở lại được các cam kết của lượt đó từ kho tại chỗ. **Mất `BALLOT_SALT_KEY` thì mất mọi lượt chạy có khóa còn được bọc bằng khóa đó.** Không có cách dựng lại. Hồ sơ ghi trạng thái `VERIFICATION_UNAVAILABLE`; chương trình không tự in trạng thái này.
- Theo PD-03 = C, private data trên peer của Org2 và Org3 vẫn giữ salt, nhãn, độ tin cậy và hash ảnh. Hủy khóa tại chỗ vì vậy **không** ngăn được việc mở cam kết.
- Thời hạn lưu và căn cứ pháp lý để mở một phiếu thật: `[Legal confirmation needed]` (PD-32, LB-OPEN). Tài liệu này không đề xuất giá trị nào.

Nguồn: README AI, mục 5 và 6; Sổ quyết định, PD-03, PD-05, PD-32 và cập nhật thứ mười ba.

## 7. Quyền đọc nhật ký kiểm toán (Q-06) và nhật ký trên sổ cái

- **Q-06: NOT_IMPLEMENTED.** Chưa có bản nhật ký giới hạn người đọc (B-009).
- Mọi thành viên kênh và orderer đọc được định danh thô, đối số giao dịch và chứng thư người gửi. PM chấp nhận ở PD-31, phương án (a).
- **Sổ cái không ghi đầy đủ các lời gọi thất bại** (B-025; PM chọn PD-13 = (b) ngày 2026-12-24, không xây gateway):

| Trường hợp | Có trên sổ cái không | Xem được ở đâu |
|---|---|---|
| Bị từ chối khi xin endorsement (sai vai trò, vi phạm luật) | Không | Chỉ log của client và peer |
| Đã được xếp thứ tự rồi bị đánh dấu không hợp lệ (xung đột phiên bản, chính sách endorsement) | Nằm trong block với mã không hợp lệ, không đổi trạng thái | Công cụ đọc block |
| Lỗi ở client hoặc gateway | Không | Log của client hoặc gateway |

Bảng này suy từ luồng giao dịch của Fabric, NOT RUN trên mạng thật.

Nguồn: README sổ cái; Sổ quyết định, PD-31 và cập nhật thứ mười bảy.

## 8. Quy tắc nghiệp vụ và mô hình

- **R04 đến R09: NOT_IMPLEMENTED.** R04 đến R08 chỉ có khung hàm trả `REVIEW_REQUIRED`; đó không phải kết quả phát hiện (A-011). R09 không có detector. R10 có test trên một trang phiếu giả lập (A-027).
- R03 và R10: `REVIEW_REQUIRED` khi chưa có ngưỡng được duyệt. R03 không đưa ra độ tin cậy.
- `main.py` ghi R03, R04 đến R08 và R10 vào `detections.jsonl` cho các phiếu Observed Test. Với cấu hình hiện tại, mọi kết quả đều là `REVIEW_REQUIRED`, và pipeline đang khóa nên không tạo file này. `predict.py` không hiển thị kết quả luật. Pipeline đăng ký lần đọc Observed Test trước khi đọc dữ liệu (A-016).
- `predict.py` còn quy tắc 1–3 ô và các ngưỡng viết sẵn chưa được duyệt (A-008); chúng chỉ chuyển phiếu sang chờ duyệt hoặc chọn câu lý do. `[Legal confirmation needed]`
- `legal_label`: `LEGAL_UNRESOLVED`. Chưa có bảng ánh xạ nào được duyệt. INVALID và BLANK là hai trạng thái riêng.
- **Phase 1 không huấn luyện mô hình, không chạy OOF, không dùng Independent Test.** Ngoại lệ trong bộ test: một số test huấn luyện mô hình rất nhỏ trên số ngẫu nhiên, với cờ mở tạm trong bộ nhớ. Ba cờ phê duyệt trong `config.yaml` đều là `false`. Các chỉ số trong `README.md` và `docs/audit` có từ trước Phase 1, trên tập test đã bị xem nhiều lần; chúng không phải bằng chứng nghiệm thu.
- **A-AC-05 (A-018):** các hàm huấn luyện và OOF công khai (`train_cnn`, `train_c45`, `train_baselines`, `oof_mark_probs`, `oof_stray`) và các hàm chọn cấu hình trong `decision.py` từ chối chạy khi thiếu một trong ba cờ. Hàm riêng (`_fit`, `_fit_mark_cnn`) và lớp `C45Classifier` không kiểm cờ. Phần cổng chặn đạt ở mức unit (`test_training_gates.py` 6/6 PASS), nhưng tiêu chí còn **INCOMPLETE**: `tests/test_wiring.py` chạy `train_c45` và `train_baselines` thật, và `tests/test_model_provenance.py` chạy `train_c45` thật, trên số ngẫu nhiên với cờ mở trong bộ nhớ. Tiêu chí không cho phép việc này. Phải sửa các test, hoặc PM chấp nhận ngoại lệ `[CẦN PM XÁC NHẬN]`, rồi chạy lại trên bản ứng viên phát hành. **Cấm gọi trực tiếp các hàm huấn luyện khi chưa có văn bản của PM.**
- `src/c45.py` là một **biến thể của C4.5, không phải C4.5 Release 8**; các điểm khác được ghi ở đầu file.
- Kiểm drift nay dùng độ chính xác out-of-fold trên Train, không dùng giá trị Observed Test (A-017). `metrics.json` vẫn ghi `acceptance_feasible` tính trên Observed Test, đánh dấu không phải kết quả nghiệm thu; PM chưa quyết định có giữ trường này hay không.
- Không có ngưỡng Coverage nào được duyệt.

Nguồn: `modules/ballot-validation-ai/src/reason_codes.py`, `configs/config.yaml`, `docs/audit/phase1_status.md`.

## 9. Phát hiện P0 và P1 còn mở: chờ PM duyệt rủi ro

Chưa phát hiện nào được đóng chính thức. **Cột cuối để trống có chủ đích: chưa có văn bản chấp nhận rủi ro nào do PM ký cho từng phát hiện (PD-23).** Người soạn không điền thay PM. Cột "Biện pháp" chỉ mô tả hiện trạng, không phải đề nghị đóng.

**Theo quy tắc phát hành của gói kế hoạch (M02, mục 6), bản này chưa thể được ghi là sẵn sàng phát hành:** B-002 (P0) và A-003, A-004, A-005 còn mở; Q-04 và Q-06 mới chỉ tắt, chưa được chứng minh ở mức triển khai. Chấp nhận rủi ro ở cột cuối không tự gỡ quy tắc này. L-001 có chặn phát hành hay không: [CẦN PM XÁC NHẬN].

| Phát hiện | Mức | Nội dung ngắn | Biện pháp hiện có | Chấp nhận rủi ro của PM |
|---|---|---|---|---|
| A-001 | P1 | Suy kết luận hợp lệ từ nhãn kỹ thuật | Phần MSR đã sửa ở A03, nghiệm thu mức unit; phần còn lại của A03 chưa làm | [CẦN PM XÁC NHẬN] |
| A-002 | P1 | Thiếu khóa mà vẫn chạy | Đã sửa ở A01 | [CẦN PM XÁC NHẬN] |
| A-003, A-004, A-005 | P1 | Tên file, thứ tự và dữ liệu thô cho nối kết quả với ảnh | Đã sửa ở A02, mức mô hình giả. A-AC-02 còn INCOMPLETE | [CẦN PM XÁC NHẬN] |
| A-006 | P1 | Ảnh phiếu chứa danh tính cạnh lựa chọn | Chỉ dùng dữ liệu giả lập (PD-05). Chưa có xác nhận pháp lý | [CẦN PM XÁC NHẬN] |
| A-009 | P1 | Nạp file mô hình không an toàn | Giảm nhẹ: mô hình C4.5 lưu dạng JSON và được kiểm cấu trúc khi đọc. `predict.py` đọc mỗi file mô hình và `thresholds.json` đúng một lần, so SHA-256 của chính các byte đó với manifest cùng lượt chạy rồi mới dùng; `thresholds.json` phải khai `threshold_source` là `OOF_TRAIN_ONLY`; file `.pt` nạp với `weights_only=True`. **Còn lại:** ai sửa được cả `manifest.json` thì vẫn qua được; `latest_run.txt` không được bảo vệ, nên có thể bị trỏ sang lượt chạy khác; checkpoint trong `results/cache` được dùng lại nếu khóa cache khớp, và người sửa được cả hai file cache thì qua được bước này. File `.joblib` (pickle) cũ còn trong lịch sử ở `ffe6f73` (mục 3). Mức kiểm chứng: mô hình giả | [CẦN PM XÁC NHẬN] |
| B-001 | P1 | Một phiếu có nhiều cam kết | B01, chỉ khi hash ảnh khai báo giống nhau | [CẦN PM XÁC NHẬN] |
| B-002 | P0 | Đếm trùng một phiếu ở nhiều lô | B01: mỗi cam kết chỉ thuộc một tập (mức unit, stub giả). Đóng lô đang tắt nên chưa có lô nào để đếm. Cùng một phiếu khai hash ảnh khác nhau thì vẫn có thể có hai cam kết (xem B-001) | [CẦN PM XÁC NHẬN] |
| B-003, B-005 | P1 | Quan hệ tập và lô; nối thêm vào tập đang mở | Hoãn sang B02 | [CẦN PM XÁC NHẬN] |
| B-006, B-007, B-026 | P1 | Một người thay thế tập, xác nhận tập rỗng, đóng lô không gắn với bản đã duyệt | Đã tắt ở chaincode (B03-FC). Không bảo đảm ở mức triển khai, mục 5 | [CẦN PM XÁC NHẬN] |
| B-009 | P1 | Không có nhật ký kiểm toán có kiểm soát | Không mở hàm đọc nào (B04-FC); chức năng chưa có | [CẦN PM XÁC NHẬN] |
| B-015 | P1 | Kiểm soát truy cập chưa có bằng chứng trên Fabric | Không có | [CẦN PM XÁC NHẬN] |
| L-001 | P1 | Salt nằm trong private data của Org2 và Org3 | PD-03 = C, chỉ cho dữ liệu nghiên cứu và giả lập; PM xác nhận lại ngày 2026-12-24 và giữ L-001 là rủi ro riêng tư còn lại. Việc đáp ứng Q-11 chưa được kết luận | [CẦN PM XÁC NHẬN] |
| C-001, C-002 | P0 | Deliverable B và tài liệu BA gốc | NOT STARTED | Ngoài Deliverable A |

Nguồn: sổ phát hiện M00 và ma trận truy vết M01 của gói v2.3.2 (kho lưu nội bộ); Sổ quyết định.

## 10. Lưu ý khi triển khai và lỗi tài liệu đã biết

- `main` không được đưa lên kênh nào nếu chưa có lệnh riêng của PM. Khi được phép: dùng **kênh mới**, chaincode `--sequence 1`. Không nâng cấp kênh có dữ liệu cũ.
- `modules/blockchain-ledger/network/deploy.sh` chưa từng được chạy kiểm chứng. Ví dụ `RecordBallot` sai cú pháp ở cuối script đã được thay bằng lời nhắc đọc README (#44).
- `src/preprocess.py` và `src/stray_cnn.py` dùng `cv2.imread`, có thể in đường dẫn của ảnh không đọc được.
- Kho không theo dõi file tạm nào trong `demo/`, `tools/` hay `scripts/`; `tools/evidence/` là công cụ của I02.
- Các tuyên bố PASS cũ trong `README.md`, `docs/stride.md` và `docs/audit` được đính chính ngày 2026-12-23 (D-008, B-021).
- Lệnh Docker trong `README.md` và README sổ cái đã sửa đường mount sang `electoral-local/`, nhưng **chưa từng được chạy**; README cũng nêu `BALLOT_SALT_KEY`, `BALLOT_SECRETS_DIR` và việc chọn peer endorsement. `Dockerfile` khai user 10001, nên thư mục mount vào `/electoral-local` phải cho user đó ghi được; `results`, `processed` và thư mục `BALLOT_SECRETS_DIR` phải thuộc user đó với quyền 0700. Lệnh trong README chưa bảo đảm điều này. Pipeline đang khóa nên lệnh hiện không tạo ra kết quả nào.
- File mô hình của các lượt chạy cũ (`.joblib`) không đọc được nữa.

### Chuỗi cung ứng (A-020, A-021, D-004 đến D-006)

**Đã khóa:** CI và `Dockerfile` gốc cài các gói Python từ `requirements.lock` (phiên bản và SHA-256, 24 gói), còn torch cài riêng ở phiên bản `2.16.0+cpu`. Các GitHub Action được ghim theo commit, quyền của token CI là chỉ đọc. Hai image khai user 10001. `.dockerignore` và `.gitignore` có thêm mẫu loại file bí mật.

**Còn mở** (A-AC-16 vì vậy **INCOMPLETE**):
1. torch chưa có hash, vì không truy cập được chỉ mục của PyTorch. Phải đóng trước khi dùng dữ liệu thật.
2. Thiếu digest của ba image gốc `python:3.11-slim`, `golang:1.21-alpine`, `alpine:3.19`.
3. Kiểm lỗ hổng của các module Go: **NOT RUN**.
4. Theo chính sách phát hành của Go (không đọc lại được khi rà), Go 1.21 không còn nhận bản sửa; CI dùng đúng 1.21.0.
5. Pillow 13.0.0 có GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940), lúc rà chưa có bản sửa; mã trong kho không gọi `ImageMath`.
6. Chưa khóa: bản vá của Python 3.11, pip, setuptools, gói apt `fonts-dejavu-core`, nhãn `ubuntu-latest`. `requirements.txt` chỉ có cận dưới, nên cài tại chỗ bằng file này không bị khóa.
7. Chưa dựng hay chạy image nào. Workflow mới đã chạy đạt trên pull request #50 (lúc viết bản rà soát thì chưa chạy).
8. Container: xem lưu ý về user 10001 ở trên; phải giải quyết trước một lượt chạy được phê duyệt trong container.
9. Image chaincode build từ thư mục của nó, nên `.dockerignore` ở gốc không bảo vệ nó: một khóa đặt nhầm trong thư mục đó sẽ bị chép vào tầng build.

Chi tiết: [`docs/audit/dependency_review_2026-12-24.md`](../audit/dependency_review_2026-12-24.md).

Nguồn: README sổ cái; `modules/blockchain-ledger/network/deploy.sh`; `configs/config.yaml`; Sổ quyết định.

## 11. Checksum

[`SHA256SUMS`](SHA256SUMS) ghi SHA-256 của mã nguồn, dữ liệu kiểm thử, hợp đồng dữ liệu, bằng chứng I02 và chính tài liệu này. Không gồm: `README.md` ở gốc, `docs/audit`, `docs/phase1`, `docs/stride.md`, file HTML ở gốc kho, `.gitignore`, `.dockerignore` và chính `SHA256SUMS`. Checksum không phải chữ ký: người sửa được kho cũng sửa được danh sách này. Tạo lại trên RC, từ gốc kho:

```bash
git ls-files -z -- .github Dockerfile dataset docs/contracts docs/evidence docs/release/RELEASE_NOTES.md modules testdata tools \
  | xargs -0 sha256sum > docs/release/SHA256SUMS
```

Kiểm tra: `sha256sum --quiet -c docs/release/SHA256SUMS`. Không in gì là khớp.

## 12. Việc còn lại trước khi phát hành

1. PM điền cột cuối của mục 9. `[CẦN PM XÁC NHẬN]`
2. PM quyết định cách xử lý các phát hiện đang chặn phát hành (mục 9). `[CẦN PM XÁC NHẬN]`
3. PD-32 và LB-OPEN. `[Legal confirmation needed]`
4. Lệnh bắt đầu I04: tạo RC, chạy CI và chạy lại I02 trên RC, kiểm T-DOC-01, T-DOC-02, T-SEC-08, tạo lại checksum.
5. Quyết định về A-AC-02 điểm (6). Khi còn phương án (a), tiêu chí này không thể PASS nguyên văn. `[CẦN PM XÁC NHẬN]`
6. Trước khi viết mã sổ cái: phê duyệt hai bản ghi thiết kế; trả lời câu 3.2 (mã người duy nhất do tổ chức cấp chứng thư cấp), 3.4 (danh sách cố định các mã lý do khi thay thế một tập) và 3.5 (ánh xạ vai trò `model_registrar`); cấp PD-02 cho các file của sổ cái; trả lời câu 3.16 đến 3.20 (mã lô, danh sách gắn setID với đơn vị kiểm phiếu, thay đổi test, quy tắc chia đơn vị). `[CẦN PM XÁC NHẬN]`
7. Câu 11 (nâng phiên bản Go) và câu 12 (giữ hay bỏ `acceptance_feasible`). `[CẦN PM XÁC NHẬN]`
8. Đóng các điểm mở của chuỗi cung ứng (mục 10).
9. Máy chạy Fabric: hiện không có, nên các test Fabric vẫn NOT RUN (PM, 2026-12-24).
10. Xác nhận sau hoặc yêu cầu hoàn lại thay đổi file được bảo vệ của #52 (mục 5). `[CẦN PM XÁC NHẬN]`
