# Release notes, Phase 1, Deliverable A (BẢN NHÁP)

- **Trạng thái:** bản nháp của WP I03, cập nhật ngày 2026-12-24 trên nhánh PR #52 (nền `main` `0ef20ed`, sau các PR #43–#51 và cập nhật B05/I02 tại `26bf763`). Chưa có bản ứng viên phát hành (RC). Tài liệu này không phải nghiệm thu Phase 1 và không cho phép triển khai.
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
| Merkle và đối soát (B05), hợp đồng dữ liệu (I01) | Cùng gốc Merkle ở Go và Python; cả hai siết hex chữ thường 64 ký tự (PD-14) với 44 vector hợp lệ + 1 vector lá trùng + 12 vector từ chối dùng chung; công cụ đối soát ngoại tuyến | Unit, trên file mẫu; T-CON-01 có phần integration với mô hình giả |
| Bằng chứng (I02) | 130 test MSR (121 PASS, 9 NOT RUN, 0 FAIL) và 265 test bổ sung ngoài MSR-130 (265 PASS, 0 FAIL), chạy trên GitHub Actions Linux CI (run `51527596381`, đúng `go.mod` và `requirements.lock` gốc) | Chỉ mục I02 |
| Củng cố hậu-MSR đã hợp nhất vào `main` (`0ef20ed`) | `B021` (PR #44: sửa ví dụ `deploy.sh`, đường dẫn `electoral-local/` và lưu ý Docker/peer); `A04-G` (PR #45: cổng fail-closed ở hàm thư viện huấn luyện/OOF); `A05-L` (PR #46: chuỗi băm cho `metrics_log.json` và `TEST_OBSERVED.json`); `A04-R1/R2/R3` (PR #47–#49: trạng thái quy tắc trung thực, test R10 trên ảnh giống phiếu, nối quy tắc vào pipeline và đăng ký lần đọc Test trước khi chạy); `WP-06A` (PR #50: khóa `requirements.lock`, hạn chế quyền CI, container user `10001`, rà phụ thuộc); `A05-P` (PR #51: C4.5 dạng JSON thay pickle, `weights_only=True` cho mọi `torch.load`, tách `thresholds.json` có kiểm tra nguồn gốc OOF và neo hai sổ đăng ký vào manifest) | Unit và static trong cùng lượt chạy CI (`265` test ngoài MSR-130 PASS); chưa có nghiệm thu chính thức riêng của PM |

**Không có trong bản này:** bỏ phiếu trực tuyến, đăng ký và xác thực cử tri (R01, R02), PBFT/SmartBFT, backend, giao diện web, MLOps đầy đủ. File `KND – Hệ thống Bầu cử Điện tử.html` ở gốc kho là bản thiết kế giao diện cũ, có màn hình bỏ phiếu trực tuyến; nó nằm ngoài phạm vi (Q-09, C-003).

**Deliverable B: NOT STARTED** (B-Defer). C-001 và C-002 còn mở: chưa có ứng dụng demo Flask và chưa có tài liệu BA gốc của phần này. Nguồn: Sổ quyết định, PD-01.

## 2. Tiêu chí nghiệm thu và chỉ mục bằng chứng

PASS trong bảng chỉ có nghĩa ở mức ghi kèm. Kết quả từng test, lệnh, môi trường và commit: Chỉ mục I02. Log gốc và biên bản của PM nằm trong kho lưu nội bộ; [`EVIDENCE_INDEX.md`](../phase1/planning-closure/2026-12-20/EVIDENCE_INDEX.md) ghi SHA-256 của chúng.

| Tiêu chí | WP | Trạng thái | Ghi chú |
|---|---|---|---|
| A-AC-01, A-AC-26 | A01 | PASS (unit, static; mô hình giả) | Đã nghiệm thu |
| **A-AC-02** | A02 | **INCOMPLETE** | Điểm (8): giới hạn phải có trong release notes, bản này mới là nháp. Điểm (6): `predict.py` còn in kết quả từng phiếu, xem mục 4. A02 được giữ nghiệm thu ở mức mô hình giả |
| A-AC-27 | A02 | PASS (unit và integration với mô hình giả) | Đã nghiệm thu |
| A-AC-03a | A03 | PASS (unit) | Đã nghiệm thu |
| A-AC-06, A-AC-07 | B01, B03-FC, B05 | PASS (unit) | Chỉ phát hiện trùng khi hash được khai báo giống nhau; không phát hiện ảnh quét lại hay hash khai sai |
| A-AC-12, A-AC-13 | B05 | PASS (unit, file mẫu) | Đã nghiệm thu |
| A-AC-23, A-AC-24 | B03-FC, B04-FC | PASS (unit) | Không có bằng chứng ở mức triển khai |
| **A-AC-15** | I04 | **NOT RUN** | I04 chưa có lệnh bắt đầu |
| **A-AC-18** | A06 | **INCOMPLETE** | Đã có quyết định PD-09 (mục 3). Còn phải kiểm trên RC |
| **A-AC-19** | I01 | **INCOMPLETE** | Chưa có artifact từ pipeline thật; chưa quyết chỗ đặt trường nguồn gốc mô hình |
| **A-AC-20** | I02 | **INCOMPLETE** | Phải chạy lại toàn bộ trên RC |
| **A-AC-21** | I03 | **INCOMPLETE** | Bản này là nháp; mục 9 chưa có phê duyệt của PM |

**Tiêu chí ngoài phạm vi MSR, không được tính là đạt:**

| Tiêu chí | Trạng thái |
|---|---|
| **A-AC-05** (A04-G) | **INCOMPLETE (chưa nghiệm thu PM).** PR #45 đã bổ sung cổng fail-closed cho các hàm thư viện `train_cnn`, `train_c45`, `oof_mark_probs`, `oof_stray` và `baselines` (`test_training_gates.py`, 6/6 PASS trên CI), xem mục 8 |
| **A-AC-16** (WP-06A, chuỗi cung ứng) | **INCOMPLETE.** PR #50 đã khóa `requirements.lock` (kèm SHA-256 cho 24 gói), hạn chế quyền CI, chạy container bằng user `10001` (`test_supply_chain.py`, 2/2 PASS trên CI), nhưng còn 9 điểm mở trong [`dependency_review_2026-12-24.md`](../audit/dependency_review_2026-12-24.md): thiếu hash của `torch`, thiếu digest 3 base image, chưa rà CVE Go, Go 1.21 hết hỗ trợ, Pillow GHSA-rr9w-vmjp-9cg9, chưa chạy build/start container |
| A-AC-04, A-AC-08, A-AC-09, A-AC-10, A-AC-11 | Hoãn |
| A-AC-03b, phần còn lại của A-AC-17 | Phần dự phòng, chưa làm |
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

**Khoảng trống bằng chứng.** Mã hiện tại chưa chạy trên Fabric thật, với pipeline thật, mô hình thật, Windows hay macOS. Các lần chạy được nhắc trong tài liệu cũ là HISTORICAL/UNVERIFIED. Kiểm tra vai trò và việc ghi private data mới có bằng chứng với stub giả. **Chính sách endorsement, tranh chấp MVCC và việc giới hạn peer nào giữ private data chưa có bằng chứng nào** (B-015). Lượt chạy I02 mới nhất trên GitHub Actions Linux CI (run `51527596381`) đã chạy cả Python và Go với đúng `requirements.lock` và `go.mod` cam kết trong kho (không còn phải dùng `GOFLAGS=-modfile` thay thế). Một số test kiểm ít hơn định nghĩa; cột *Limit* của Chỉ mục I02 ghi các giới hạn đã biết (giới hạn chữ hoa ở `T-MRK-01` đã được đóng sau B05 PD-14).

Nguồn: Chỉ mục I02; Sổ quyết định; `M01_scope_and_exclusions.md` của gói kế hoạch v2.3.2 (kho lưu nội bộ).

## 3. Dữ liệu cũ đã lộ trong lịch sử kho (PD-09; D-001, D-002 còn mở)

- **Commit `ffe6f73`** (2026-10-09) vẫn đi tới được từ `main`. Nó chứa hai mô hình, `predictions.csv` có tên file cạnh nhãn, và `hashchain.json` có tên file, nhãn, độ tin cậy, hash ảnh, cùng `fabric_batch.json` và hai file chỉ số. Các file bị bỏ khỏi cây ở `57b1777`, không bị bỏ khỏi lịch sử.
- **`docs/audit/known_failures_wrong_mark.csv`** từng có tên file. PR #35 thay cột đó bằng số ngẫu nhiên. Bản cũ vẫn đọc được trong lịch sử, và thứ tự dòng không đổi, nên số ngẫu nhiên không ẩn danh được dữ liệu cũ.
- **Quyết định của PM (2026-12-23 19:39): phương án B.** Giữ nguyên lịch sử, không rewrite, không force-push, ghi giới hạn này. Kho đang công khai. Không biết đã có ai tải chưa.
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

Nguồn: README sổ cái; `modules/blockchain-ledger/network/deploy.sh:12`; Sổ quyết định, PD-30 và FAB-Q04.

## 6. Giới hạn về riêng tư

- **Thứ tự ngẫu nhiên và các test thống kê không chứng minh bí mật lá phiếu.** Báo cáo ghép cặp cũng không chứng minh là không thể nối dữ liệu.
- Nằm ngoài phạm vi bảo vệ: người giữ ảnh gốc hoặc ảnh đánh dấu (A-006), thành viên private data Org2 và Org3 (B-014, L-001), người vận hành.
- Ảnh phiếu giả lập có thông tin cử tri giả lập nằm cạnh lựa chọn (A-006). PD-05: PM chọn chỉ dùng dữ liệu giả lập; **chưa có xác nhận pháp lý** `[Legal confirmation needed]`.
- Thành viên kênh thấy cặp pseudoID và cam kết, kích thước lô và thứ tự giao dịch. Chưa có lớp gửi giao dịch, nên quy tắc gửi theo thứ tự cam kết chưa kiểm được từ đầu đến cuối. Tập trên sổ cái chỉ có thứ tự đã sắp xếp nếu lớp gửi đăng ký mỗi tập trong một lần gọi đã sắp xếp.
- Hash của private data nằm trong block mà mọi thành viên kênh đọc được. Thành viên kênh giữ ảnh có thể xác nhận ảnh đó đã được ghi và tìm ra giao dịch, pseudoID và cam kết của nó. Nhãn thì không lộ theo đường này, vì salt không công khai. Suy từ mã và tài liệu Fabric, NOT RUN.
- `cache/*_probs.npz` và `processed/dataset.npz` (trong `electoral-local/`, ngoài kho Git) giữ thứ tự đầu vào; chỉ quyền truy cập bảo vệ chúng.
- Mô hình có thể làm lộ dữ liệu huấn luyện, nhất là lá C4.5 có ít mẫu.
- Client gửi `RecordBallot` tới peer của Org1 để xin endorsement sẽ cho peer đó thấy salt, nhãn, độ tin cậy và hash ảnh. Client phải tự chọn đúng peer; chaincode không chặn được.
- `metrics_log.json` và `TEST_OBSERVED.json` đã được bổ sung chuỗi băm cục bộ (PR #46, `A05-L`) và neo vào `manifest.json` của từng run để phát hiện xóa/sửa bản ghi ở các lượt chạy sau (PR #51, `A05-P`, `L-006`). Tuy nhiên đây vẫn là kiểm tra cục bộ (một thực thể có quyền ghi toàn bộ thư mục có thể viết lại cả sổ đăng ký lẫn manifest nếu không có neo ngoài) và mới kiểm ở mức unit/mô hình giả.

**Kho mở cam kết:**
- Token Fernet để lộ thời điểm tạo ở mức lượt chạy.
- Mất kho hoặc bản ghi khóa của một lượt chạy thì không mở lại được các cam kết của lượt đó từ kho tại chỗ. **Mất `BALLOT_SALT_KEY` thì mất mọi lượt chạy có khóa còn được bọc bằng khóa đó.** Không có cách dựng lại. Hồ sơ ghi trạng thái `VERIFICATION_UNAVAILABLE`; chương trình không tự in trạng thái này.
- Theo PD-03 = C, private data trên peer của Org2 và Org3 vẫn giữ salt, nhãn, độ tin cậy và hash ảnh. Hủy khóa tại chỗ vì vậy **không** ngăn được việc mở cam kết.
- Thời hạn lưu và căn cứ pháp lý để mở một phiếu thật: `[Legal confirmation needed]` (PD-32, LB-OPEN). Tài liệu này không đề xuất giá trị nào.

Nguồn: README AI, mục 5 và 6; Sổ quyết định, PD-03, PD-05, PD-32 và cập nhật thứ mười ba.

## 7. Quyền đọc nhật ký kiểm toán (Q-06) và nhật ký trên sổ cái

- **Q-06: NOT_IMPLEMENTED.** Chưa có bản nhật ký giới hạn người đọc (B-009).
- Mọi thành viên kênh và orderer đọc được định danh thô, đối số giao dịch và chứng thư người gửi. PM chấp nhận ở PD-31, phương án (a).
- Lời gọi bị chaincode từ chối khi xin endorsement **không** được ghi lên sổ cái (B-025).

Nguồn: README sổ cái; Sổ quyết định, PD-31.

## 8. Quy tắc nghiệp vụ và mô hình

- R04 đến R08: **NOT_IMPLEMENTED** (chỉ có khung hàm). R03 và R10: `REVIEW_REQUIRED` khi chưa có ngưỡng được duyệt. R09: chưa quyết. Các hàm khung R04 đến R08 trả `REVIEW_REQUIRED` kèm trạng thái quy tắc trung thực (`A04-R1`, PR #47); đó không phải kết quả phát hiện (A-011). R10 đã có kiểm thử mức unit trên ảnh giống phiếu (`A04-R2`, PR #48, A-027). Pipeline đã nối các quy tắc này và ghi nhận lần đọc Observed Test trước khi chạy (`A04-R3`, PR #49), nhưng toàn bộ vẫn ở mức unit/mô hình giả và chưa có ngưỡng được phê duyệt.
- `predict.py` còn quy tắc 1–3 ô và các ngưỡng viết sẵn chưa được duyệt (A-008); chúng chỉ chuyển phiếu sang chờ duyệt hoặc chọn câu lý do. `[Legal confirmation needed]`
- `legal_label`: `LEGAL_UNRESOLVED`. Chưa có bảng ánh xạ nào được duyệt. INVALID và BLANK là hai trạng thái riêng.
- **Phase 1 không huấn luyện mô hình, không chạy OOF, không dùng Independent Test.** Ba cờ phê duyệt trong `config.yaml` đều là `false`. Các chỉ số trong `README.md` và `docs/audit` có từ trước Phase 1, trên tập test đã bị xem nhiều lần; chúng không phải bằng chứng nghiệm thu.
- **A-AC-05 (A04-G, A-018): đã bổ sung mã mức unit, chưa nghiệm thu PM.** PR #45 đã gắn cổng fail-closed trực tiếp vào các hàm thư viện `train_cnn`, `train_c45`, `oof_mark_probs`, `oof_stray` và `baselines` (`test_training_gates.py`, 6/6 PASS trên CI). **Vẫn cấm gọi huấn luyện/OOF khi chưa có văn bản phê duyệt của PM.**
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
| A-009 | P1 | Nạp file mô hình không an toàn | Giảm nhẹ sâu hơn ở A05-P (PR #51, mức unit): C4.5 chuyển từ `.joblib` pickle sang JSON có kiểm tra lược đồ (`hybrid_c45.json`); mọi `torch.load` dùng `weights_only=True`; `predict.py` đọc từng file một lần, kiểm SHA-256 toàn bộ mô hình và `thresholds.json` so với `manifest.json` trước khi nạp từ bộ nhớ. **Còn lại:** ai sửa được đồng thời cả `manifest.json` và các file mô hình trên đĩa vẫn vượt qua được khi chưa có neo ngoài (`RecordModelAnchor` trên Fabric chưa chạy thực tế); các file cũ ở lịch sử `ffe6f73` vẫn là pickle (mục 3) | [CẦN PM XÁC NHẬN] |
| B-001 | P1 | Một phiếu có nhiều cam kết | B01, chỉ khi hash ảnh khai báo giống nhau | [CẦN PM XÁC NHẬN] |
| B-002 | P0 | Đếm trùng một phiếu ở nhiều lô | B01: mỗi cam kết chỉ thuộc một tập (mức unit, stub giả). Đóng lô đang tắt nên chưa có lô nào để đếm. Cùng một phiếu khai hash ảnh khác nhau thì vẫn có thể có hai cam kết (xem B-001) | [CẦN PM XÁC NHẬN] |
| B-003, B-005 | P1 | Quan hệ tập và lô; nối thêm vào tập đang mở | Hoãn sang B02 | [CẦN PM XÁC NHẬN] |
| B-006, B-007, B-026 | P1 | Một người thay thế tập, xác nhận tập rỗng, đóng lô không gắn với bản đã duyệt | Đã tắt ở chaincode (B03-FC). Không bảo đảm ở mức triển khai, mục 5 | [CẦN PM XÁC NHẬN] |
| B-009 | P1 | Không có nhật ký kiểm toán có kiểm soát | Không mở hàm đọc nào (B04-FC); chức năng chưa có | [CẦN PM XÁC NHẬN] |
| B-015 | P1 | Kiểm soát truy cập chưa có bằng chứng trên Fabric | Không có | [CẦN PM XÁC NHẬN] |
| L-001 | P1 | Salt nằm trong private data của Org2 và Org3 | PD-03 = C, chỉ cho dữ liệu nghiên cứu và giả lập. Việc đáp ứng Q-11 chưa được kết luận | [CẦN PM XÁC NHẬN] |
| C-001, C-002 | P0 | Deliverable B và tài liệu BA gốc | NOT STARTED | Ngoài Deliverable A |

Nguồn: sổ phát hiện M00 và ma trận truy vết M01 của gói v2.3.2 (kho lưu nội bộ); Sổ quyết định.

## 10. Lưu ý khi triển khai và lỗi tài liệu đã biết

- `main` không được đưa lên kênh nào nếu chưa có lệnh riêng của PM. Khi được phép: dùng **kênh mới**, chaincode `--sequence 1`. Không nâng cấp kênh có dữ liệu cũ.
- `modules/blockchain-ledger/network/deploy.sh` chưa từng được chạy kiểm chứng. Dòng ví dụ `RecordBallot` cuối script đã được cập nhật trong PR #44 (`docs/b021-remainder`), nhưng toàn bộ script vẫn là **NOT RUN** trên mạng Fabric thật.
- `src/preprocess.py` và `src/stray_cnn.py` dùng `cv2.imread`, có thể in đường dẫn của ảnh không đọc được.
- Kho không theo dõi file tạm nào trong `demo/`, `tools/` hay `scripts/`; `tools/evidence/` là công cụ của I02.
- Các tuyên bố PASS cũ trong `README.md`, `docs/stride.md` và `docs/audit` được đính chính ngày 2026-12-23 (D-008, B-021).
- Lệnh Docker trong `README.md` và README sổ cái đã được sửa đường dẫn kết quả sang `electoral-local/` và ghi rõ lưu ý về `BALLOT_SALT_KEY`, `BALLOT_SECRETS_DIR` cùng peer endorsement trong PR #44 (`docs/b021-remainder`), nhưng vẫn **chưa từng được build hoặc chạy kiểm chứng**. Từ PR #50 (`WP-06A`), container chạy bằng user `10001`, nên các thư mục mount `/electoral-local` và `BALLOT_SECRETS_DIR` cần quyền sở hữu/0700 phù hợp trước mọi lần chạy được phê duyệt (xem [`dependency_review_2026-12-24.md`](../audit/dependency_review_2026-12-24.md), Open points #8). Pipeline hiện đang khóa nên lệnh này chưa tạo ra kết quả nào.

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
