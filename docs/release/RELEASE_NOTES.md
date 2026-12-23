# Release notes, Phase 1, Deliverable A (BẢN NHÁP)

- **Trạng thái:** bản nháp của WP I03, viết trên `main` `48909f2` (2026-12-23). Chưa có bản ứng viên phát hành (RC). Tài liệu này không phải nghiệm thu Phase 1 và không cho phép triển khai.
- **Nhãn của mọi kết quả:** "đánh giá kỹ thuật trên dữ liệu giả lập".
- [LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.
- **Mẫu phiếu:** The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template. Synthetic CCCD numbers use real province codes and may coincide with real numbers (A-028).

Viết tắt nguồn: *Sổ quyết định* = [`FINAL_OPEN_DECISION_REGISTER.md`](../phase1/planning-closure/2026-12-20/FINAL_OPEN_DECISION_REGISTER.md). *Chỉ mục I02* = [`I02_evidence_index.md`](../evidence/I02_evidence_index.md). *README AI* = [`modules/ballot-validation-ai/README.md`](../../modules/ballot-validation-ai/README.md). *README sổ cái* = [`modules/blockchain-ledger/README.md`](../../modules/blockchain-ledger/README.md).

## 1. Có gì trong bản này

| Phần | Nội dung | Mức kiểm chứng |
|---|---|---|
| Khóa và file mật (A01) | Thiếu hoặc sai `BALLOT_SALT_KEY` thì dừng; mọi file mật nằm ngoài kho Git | Unit, static và integration với mô hình giả |
| Riêng tư của kết quả (A02) | Không có tên file ảnh trong kết quả; thứ tự ngẫu nhiên riêng cho từng file; bước xuất có danh sách cho phép; kho mở cam kết | Integration với mô hình giả |
| Tách nhãn kỹ thuật và kết luận (A03, phần MSR) | `predict.py` chỉ đưa ra nhãn kỹ thuật. `business_status` luôn là `PENDING_REVIEW`, `legal_label` luôn là `LEGAL_UNRESOLVED` | Unit với mô hình giả |
| Chống ghi trùng (B01) | Mỗi cam kết thuộc một tập; mỗi hash ảnh khai báo chỉ dùng một lần | Unit với stub giả |
| Tắt đóng lô (B03-FC), bề mặt đọc (B04-FC) | Xem mục 5 và 7 | Unit với stub giả |
| Merkle và đối soát (B05), hợp đồng dữ liệu (I01) | Cùng gốc Merkle ở Go và Python; công cụ đối soát ngoại tuyến | Unit, trên file mẫu |
| Bằng chứng (I02) | 130 test trong phạm vi phát hành: 121 PASS, 9 NOT RUN, 0 FAIL | Chỉ mục I02 |

**Không có trong bản này:** bỏ phiếu trực tuyến, đăng ký và xác thực cử tri (R01, R02), PBFT/SmartBFT, backend, giao diện web, MLOps đầy đủ. File `KND – Hệ thống Bầu cử Điện tử.html` ở gốc kho là bản thiết kế giao diện cũ, có màn hình bỏ phiếu trực tuyến; nó nằm ngoài phạm vi (Q-09, C-003).

**Deliverable B: NOT STARTED** (B-Defer). C-001 và C-002 còn mở: chưa có ứng dụng demo Flask và chưa có tài liệu BA gốc của phần này. Nguồn: Sổ quyết định, PD-01.

## 2. Tiêu chí nghiệm thu và chỉ mục bằng chứng

PASS trong bảng chỉ có nghĩa ở mức ghi kèm. Kết quả từng test, lệnh, môi trường và commit: Chỉ mục I02. Log gốc và biên bản của PM nằm trong kho lưu nội bộ; [`EVIDENCE_INDEX.md`](../phase1/planning-closure/2026-12-20/EVIDENCE_INDEX.md) ghi SHA-256 của chúng.

| Tiêu chí | WP | Trạng thái | Ghi chú |
|---|---|---|---|
| A-AC-01, A-AC-26 | A01 | PASS (unit, static; mô hình giả) | Đã nghiệm thu |
| **A-AC-02** | A02 | **INCOMPLETE** | Điểm (8): giới hạn phải có trong release notes, bản này mới là nháp. Điểm (6): `predict.py` còn in kết quả từng phiếu, xem mục 4. A02 được giữ nghiệm thu ở mức mô hình giả |
| A-AC-27 | A02 | PASS (mô hình giả) | Đã nghiệm thu |
| A-AC-03a | A03 | PASS (unit) | Đã nghiệm thu |
| A-AC-06, A-AC-07 | B01, B03-FC, B05 | PASS (unit) | Chỉ phát hiện trùng khi hash được khai báo giống nhau; không phát hiện ảnh quét lại hay hash khai sai |
| A-AC-12, A-AC-13 | B05 | PASS (unit, file mẫu) | Đã nghiệm thu |
| A-AC-23, A-AC-24 | B03-FC, B04-FC | PASS (unit) | Không có bằng chứng ở mức triển khai |
| **A-AC-15** | I04 | **NOT RUN** | I04 chưa có lệnh bắt đầu |
| **A-AC-18** | A06 | **INCOMPLETE** | Đã có quyết định PD-09 (mục 3). Còn phải kiểm trên RC |
| **A-AC-19** | I01 | **INCOMPLETE** | Chưa có artifact từ pipeline thật; chưa quyết chỗ đặt trường nguồn gốc mô hình |
| **A-AC-20** | I02 | **INCOMPLETE** | Phải chạy lại toàn bộ trên RC |
| **A-AC-21** | I03 | **INCOMPLETE** | Bản này là nháp; mục 9 chưa có phê duyệt của PM |

**9 test NOT RUN:**

| Test | Lý do |
|---|---|
| T-ACF-07, T-ACF-10, T-ACF-11, T-DCF-09 | Cần mạng Fabric thật. PM chấp nhận cho MSR (C-4) |
| T-XA-04, T-XA-12 | Chưa có ngưỡng ô nhỏ của PD-32 `[Legal confirmation needed]`, nên không xuất file chỉ số nào |
| T-DOC-01, T-DOC-02 | Kiểm tài liệu này trên RC |
| T-CI-01 | Cần nhãn RC (I04) |

**Khoảng trống bằng chứng.** Chưa từng chạy: Fabric thật, pipeline thật, mô hình thật, Windows, macOS. Mọi kiểm soát vai trò, private data và endorsement mới có bằng chứng với stub giả (B-015). Test Go chạy trên CI với `go.mod` của kho; lượt chạy tại chỗ dùng bản `go.mod` thay thế. Một số test kiểm ít hơn định nghĩa; cột *Limit* của Chỉ mục I02 ghi các giới hạn đã biết.

## 3. Dữ liệu cũ đã lộ trong lịch sử kho (PD-09; D-001, D-002 còn mở)

- **Commit `ffe6f73`** (2026-10-09) vẫn đi tới được từ `main`. Nó chứa hai mô hình, `predictions.csv` có tên file cạnh nhãn, và `hashchain.json` có tên file, nhãn, độ tin cậy, hash ảnh. Các file bị bỏ khỏi cây ở `57b1777`, không bị bỏ khỏi lịch sử.
- **`docs/audit/known_failures_wrong_mark.csv`** từng có tên file. PR #35 thay cột đó bằng số ngẫu nhiên. Bản cũ vẫn đọc được trong lịch sử, và thứ tự dòng không đổi, nên số ngẫu nhiên không ẩn danh được dữ liệu cũ.
- **Quyết định của PM (2026-12-23 19:39): phương án B.** Giữ nguyên lịch sử, không rewrite, không force-push, ghi giới hạn này. Kho đang công khai. Không biết đã có ai tải chưa.
- **Không nạp** `models/hybrid_c45.joblib` cũ: đây là file pickle, nạp vào là chạy mã trong file.
- Dữ liệu là giả lập. Lần tìm khóa trong lịch sử chỉ là **regex-pattern scan only**: không thấy khóa không có nghĩa là lịch sử không chứa bí mật.

Nguồn: Sổ quyết định, PD-09.

## 4. Màn hình của `predict.py`

- Với từng phiếu, màn hình in **nhãn kỹ thuật, độ tin cậy, lý do và số ô có dấu**. Khi chạy cả thư mục, các dòng này có thể nằm lại trong nhật ký terminal.
- **Với 0 hoặc 5 ô có dấu, con số này làm lộ toàn bộ vị trí đánh dấu trên phiếu.**
- PM chấp nhận hành vi này **chỉ cho đánh giá kỹ thuật trên dữ liệu giả lập** (phương án (a), 2026-12-23 22:14 và 22:25). Quyết định này không coi điểm (6) của A-AC-02 là đạt và không thay cho xác nhận pháp lý của PD-05.
- **Trước khi chạy trên bất kỳ dữ liệu thật nào, bắt buộc xem xét lại và chuyển sang phương án (b):** chỉ in tổng số, chi tiết chỉ xuất qua `--csv`.
- Vẫn giữ: không in tên file ảnh, không kết luận hợp lệ hay không hợp lệ, không nêu ô nào có dấu.

Nguồn: README AI, mục 6; Sổ quyết định, cập nhật thứ mười lăm.

## 5. Thao tác đang tắt và Q-04

`CommitBatch` (đóng lô), `AttestEmptySet` (xác nhận tập rỗng) và `ProposeSupersedeExpectedSet` (thay thế tập) luôn trả lỗi `DISABLED_PENDING_B03_Q04` (PD-30 = b). Hệ quả:
- Không đóng được lô nào trong bản này.
- Chưa xác nhận được điểm kiểm phiếu không có phiếu.
- Tập đã khóa nhầm không sửa được.

Giới hạn:
- **Khóa tập không phải là phê duyệt** nội dung cuối cùng của tập (B-026).
- Chaincode so sánh định danh chứng thư. Việc đó có phải hai người khác nhau hay không phụ thuộc cách quản lý CA. `OutOf(2, …)` là hai tổ chức ký, không phải hai người phê duyệt.
- **Không khẳng định Q-04 ở mức triển khai.** Có hai đường vòng, đều [Unverified for this repo; NOT RUN], suy từ tài liệu Fabric: (1) với chính sách vòng đời mặc định MAJORITY, Org1 và Org2 có thể commit một định nghĩa chaincode không có chốt; (2) mỗi tổ chức tự cài gói chaincode của mình dưới cùng một định nghĩa, nên peer của Org1 và Org2 chạy gói không có chốt vẫn đủ `OutOf(2, …)` mà không cần Org3 hay giao dịch vòng đời nào. Chỉ thêm Org3 vào chính sách LifecycleEndorsement không đóng được đường (2).

Nguồn: README sổ cái; Sổ quyết định, PD-30 và FAB-Q04.

## 6. Giới hạn về riêng tư

- **Thứ tự ngẫu nhiên và các test thống kê không chứng minh bí mật lá phiếu.** Báo cáo ghép cặp cũng không chứng minh là không thể nối dữ liệu.
- Nằm ngoài phạm vi bảo vệ: người giữ ảnh gốc hoặc ảnh đánh dấu (A-006), thành viên private data Org2 và Org3 (B-014, L-001), người vận hành.
- Ảnh phiếu giả lập có thông tin cử tri giả lập nằm cạnh lựa chọn (A-006). PD-05: PM chọn chỉ dùng dữ liệu giả lập; **chưa có xác nhận pháp lý** `[Legal confirmation needed]`.
- Thành viên kênh thấy cặp pseudoID và cam kết, kích thước lô và thứ tự giao dịch. Chưa có lớp gửi giao dịch, nên quy tắc gửi theo thứ tự cam kết chưa kiểm được từ đầu đến cuối. Tập trên sổ cái chỉ có thứ tự đã sắp xếp nếu lớp gửi đăng ký mỗi tập trong một lần gọi đã sắp xếp.
- Hash của private data nằm trong block công khai. Thành viên kênh giữ ảnh có thể xác nhận ảnh đó đã được ghi.
- `cache/*_probs.npz` và `data/processed/dataset.npz` giữ thứ tự đầu vào; chỉ quyền truy cập bảo vệ chúng.
- Mô hình có thể làm lộ dữ liệu huấn luyện, nhất là lá C4.5 có ít mẫu.
- Client gửi `RecordBallot` tới peer của Org1 để xin endorsement sẽ cho peer đó thấy salt, nhãn, độ tin cậy và hash ảnh. Client phải tự chọn đúng peer; chaincode không chặn được.
- `metrics_log.json` và `TEST_OBSERVED.json` không có bảo vệ toàn vẹn (L-006).

**Kho mở cam kết:**
- Token Fernet để lộ thời điểm tạo ở mức lượt chạy.
- Mất kho hoặc bản ghi khóa của một lượt chạy thì không mở lại được các cam kết của lượt đó (`VERIFICATION_UNAVAILABLE`); không có cách dựng lại.
- Theo PD-03 = C, private data trên peer của Org2 và Org3 vẫn giữ salt, nhãn, độ tin cậy và hash ảnh. Hủy khóa tại chỗ vì vậy **không** ngăn được việc mở cam kết.
- Thời hạn lưu và căn cứ pháp lý để mở một phiếu thật: `[Legal confirmation needed]` (PD-32, LB-OPEN). Tài liệu này không đề xuất giá trị nào.

Nguồn: README AI, mục 5 và 6; Sổ quyết định, PD-03, PD-05, PD-32 và cập nhật thứ mười ba.

## 7. Quyền đọc nhật ký kiểm toán (Q-06) và nhật ký trên sổ cái

- **Q-06: NOT_IMPLEMENTED.** Chưa có bản nhật ký giới hạn người đọc (B-009).
- Mọi thành viên kênh và orderer đọc được định danh thô, đối số giao dịch và chứng thư người gửi. PM chấp nhận ở PD-31, phương án (a).
- Lời gọi bị từ chối **không** được ghi lên sổ cái (B-025).

Nguồn: README sổ cái; Sổ quyết định, PD-31.

## 8. Quy tắc nghiệp vụ và mô hình

- R04 đến R08: **NOT_IMPLEMENTED** (chỉ có khung hàm). R03 và R10: `REVIEW_REQUIRED` khi chưa có ngưỡng được duyệt. R09: chưa quyết. Pipeline chưa gọi các quy tắc này.
- `legal_label`: `LEGAL_UNRESOLVED`. Chưa có bảng ánh xạ nào được duyệt. INVALID và BLANK là hai trạng thái riêng.
- **Phase 1 không huấn luyện mô hình, không chạy OOF, không dùng Independent Test.** Ba cờ phê duyệt trong `config.yaml` đều là `false`. Các chỉ số trong `README.md` và `docs/audit` có từ trước Phase 1, trên tập test đã bị xem nhiều lần; chúng không phải bằng chứng nghiệm thu.
- Không có ngưỡng Coverage nào được duyệt.

Nguồn: `modules/ballot-validation-ai/src/reason_codes.py`, `configs/config.yaml`, `docs/audit/phase1_status.md`.

## 9. Phát hiện P0 và P1 còn mở: chờ PM duyệt rủi ro

Chưa phát hiện nào được đóng chính thức. **Cột cuối để trống có chủ đích: chưa có văn bản chấp nhận rủi ro nào do PM ký cho từng phát hiện (PD-23).** Người soạn không điền thay PM. Cột "Biện pháp" chỉ mô tả hiện trạng, không phải đề nghị đóng.

| Phát hiện | Mức | Nội dung ngắn | Biện pháp hiện có | Chấp nhận rủi ro của PM |
|---|---|---|---|---|
| A-001 | P1 | Suy kết luận hợp lệ từ nhãn kỹ thuật | Đã sửa ở A03, nghiệm thu mức unit | [CẦN PM XÁC NHẬN] |
| A-002 | P1 | Thiếu khóa mà vẫn chạy | Đã sửa ở A01 | [CẦN PM XÁC NHẬN] |
| A-003, A-004, A-005 | P1 | Tên file, thứ tự và dữ liệu thô cho nối kết quả với ảnh | Đã sửa ở A02, mức mô hình giả. A-AC-02 còn INCOMPLETE | [CẦN PM XÁC NHẬN] |
| A-006 | P1 | Ảnh phiếu chứa danh tính cạnh lựa chọn | Chỉ dùng dữ liệu giả lập (PD-05). Chưa có xác nhận pháp lý | [CẦN PM XÁC NHẬN] |
| A-009 | P1 | Nạp file mô hình không an toàn | Giảm nhẹ: kiểm hash trước khi nạp. **Chưa loại bỏ hết** | [CẦN PM XÁC NHẬN] |
| B-001 | P1 | Một phiếu có nhiều cam kết | B01, chỉ khi hash ảnh khai báo giống nhau | [CẦN PM XÁC NHẬN] |
| B-002 | P0 | Đếm trùng một phiếu ở nhiều lô | B01: mỗi cam kết chỉ thuộc một tập; đóng lô đang tắt | [CẦN PM XÁC NHẬN] |
| B-003, B-005 | P1 | Quan hệ tập và lô; nối thêm vào tập đang mở | Hoãn sang B02 | [CẦN PM XÁC NHẬN] |
| B-006, B-007, B-026 | P1 | Một người thay thế tập, xác nhận tập rỗng, đóng lô không gắn với bản đã duyệt | Đã tắt ở chaincode (B03-FC). Không bảo đảm ở mức triển khai, mục 5 | [CẦN PM XÁC NHẬN] |
| B-009 | P1 | Không có nhật ký kiểm toán có kiểm soát | Không mở hàm đọc nào (B04-FC); chức năng chưa có | [CẦN PM XÁC NHẬN] |
| B-015 | P1 | Kiểm soát truy cập chưa có bằng chứng trên Fabric | Không có | [CẦN PM XÁC NHẬN] |
| L-001 | P1 | Salt nằm trong private data của Org2 và Org3 | PD-03 = C, chỉ cho dữ liệu nghiên cứu và giả lập. Việc đáp ứng Q-11 chưa được kết luận | [CẦN PM XÁC NHẬN] |
| C-001, C-002 | P0 | Deliverable B và tài liệu BA gốc | NOT STARTED | Ngoài Deliverable A |

## 10. Lưu ý khi triển khai và lỗi tài liệu đã biết

- `main` không được đưa lên kênh nào nếu chưa có lệnh riêng của PM. Khi được phép: dùng **kênh mới**, chaincode `--sequence 1`. Không nâng cấp kênh có dữ liệu cũ.
- `modules/blockchain-ledger/network/deploy.sh` chưa từng được chạy kiểm chứng. Dòng ví dụ cuối script gọi `RecordBallot` theo cú pháp cũ, có tên file và nhãn công khai. **Không dùng ví dụ đó.** I03 chỉ sửa tài liệu nên chưa sửa script.
- `src/preprocess.py` dùng `cv2.imread`, có thể in đường dẫn của ảnh không đọc được.
- Kho không theo dõi file tạm nào trong `demo/`, `tools/` hay `scripts/`; `tools/evidence/` là công cụ của I02.
- Các tuyên bố PASS cũ trong `README.md` và `docs/audit` được đính chính ngày 2026-12-23 (D-008, B-021).

## 11. Checksum

[`SHA256SUMS`](SHA256SUMS) ghi SHA-256 của mã nguồn, dữ liệu kiểm thử, hợp đồng dữ liệu, bằng chứng I02 và chính tài liệu này. Tạo lại trên RC, từ gốc kho:

```bash
git ls-files -z -- .github Dockerfile dataset docs/contracts docs/evidence docs/release/RELEASE_NOTES.md modules testdata tools \
  | xargs -0 sha256sum > docs/release/SHA256SUMS
```

Kiểm tra: `sha256sum --quiet -c docs/release/SHA256SUMS`. Không in gì là khớp.

## 12. Việc còn lại trước khi phát hành

1. PM điền cột cuối của mục 9. `[CẦN PM XÁC NHẬN]`
2. PD-32 và LB-OPEN. `[Legal confirmation needed]`
3. Lệnh bắt đầu I04: tạo RC, chạy CI và chạy lại I02 trên RC, kiểm T-DOC-01, T-DOC-02, T-SEC-08, tạo lại checksum.
4. Quyết định về A-AC-02 điểm (6). Khi còn phương án (a), tiêu chí này không thể PASS nguyên văn. `[CẦN PM XÁC NHẬN]`
