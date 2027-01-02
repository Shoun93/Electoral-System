# Release notes, Phase 1, Deliverable A (BẢN NHÁP)

- **Trạng thái:** bản nháp của WP I03, cập nhật ngày 2026-12-27 cho `main` `524a47c` (sau pull request #72 đến #89). Các gói WP-B (#72), WP-C (#73), WP-D1 (#74), WP-D2 (#75), WP-E1 (#76), WP-E2 (#77), WP-F (#78), WP-G (#79), WP-I (#82), WP-H (#83), WP-J (#84), WP-K (#85) và WP-L (#87) đã merge; **PM chưa nghiệm thu**. PM đã ký rủi ro (WP-07, mục 9; #80). Bản ứng viên RC1 đã được gắn tag, **not release-ready** (mục 1). Tài liệu này không phải nghiệm thu Phase 1 và không cho phép triển khai.
- **Không sẵn sàng phát hành.** PM quyết định ngày 2026-12-24 08:30: không công bố hoặc phát hành Phase 1 như một bản sẵn sàng phát hành khi các cổng P0/P1 và pháp lý/bảo mật bắt buộc còn mở. Một bản chụp phục vụ nghiên cứu chỉ có thể được xem xét nếu ghi rõ là chưa sẵn sàng phát hành. Nguồn: Sổ quyết định, cập nhật thứ mười bảy.
- **Nhãn của mọi kết quả:** "đánh giá kỹ thuật trên dữ liệu giả lập".
- [LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.
- **Mẫu phiếu:** The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template. Synthetic CCCD numbers use real province codes and may coincide with real numbers (A-028).

Viết tắt nguồn: *Sổ quyết định* = [`FINAL_OPEN_DECISION_REGISTER.md`](../phase1/planning-closure/2026-12-20/FINAL_OPEN_DECISION_REGISTER.md). *Chỉ mục I02* = [`I02_evidence_index.md`](../evidence/I02_evidence_index.md). *README AI* = [`modules/ballot-validation-ai/README.md`](../../modules/ballot-validation-ai/README.md). *README sổ cái* = [`modules/blockchain-ledger/README.md`](../../modules/blockchain-ledger/README.md).

## Cập nhật 2027-01-02: chaincode đã chạy trên mạng Fabric cục bộ

Mục này thay cho các câu bên dưới nói `deploy_ccaas.sh`, client đo, kịch bản lỗi hoặc ghi phiếu trên Fabric là NOT RUN, kể cả đoạn "Khoảng trống bằng chứng" ở mục 2. Kết quả: [hồ sơ](../evidence/fabric_2027-01-02/REPORT.md).

- Một máy, 3 tổ chức, một orderer Raft, chỉ dữ liệu giả lập. PM triển khai và chạy đo.
- PASS: triển khai CCaaS; 5.400/5.400 phiếu được ghi; 4 ca quyền và lỗi; ba sổ cái trùng nhau.
- Chính sách endorsement: giao dịch chỉ có Org2 ký bị loại (`ENDORSEMENT_POLICY_FAILURE`). Chưa tách riêng chính sách `AND(Org2, Org3)` của collection. B-015 vì vậy **vẫn mở**.
- Sửa dữ liệu tại một peer: không đổi được sổ cái của hai tổ chức kia. Mọi ca sửa phiếu đã thử đều bị phát hiện, nhưng cần nhiều phép kiểm; sửa metadata của khối thì không phép nào đã thử phát hiện được. Peer bị sửa **không** tự báo ngay.
- Gửi kết quả của mô hình đóng băng (2500 phiếu giả lập, 25 tập) lên cùng mạng đó: PASS, một lần ([hồ sơ](../evidence/fabric_model_2027-01-02/REPORT.md)). Dùng công cụ riêng của lần đánh giá; kho chưa có lớp gửi giao dịch. Gửi `fabric_batch.json` do `main.py` tạo: NOT RUN.
- Vẫn NOT RUN: tranh chấp MVCC, Org1 không giữ private data, nút độc hại, DoS, nhiều máy, các test T-ACF-07, T-ACF-10, T-ACF-11, T-DCF-09, `deploy.sh`. PBFT, SmartBFT: NOT_IMPLEMENTED. Đóng lô: BLOCKED (B03).
- Trạng thái tiêu chí và phát hiện ở các mục dưới không đổi; PM chưa nghiệm thu.

## Cập nhật 2026-12-27: cờ mở trên `main` và kết quả lượt BD-03

Mục này thay cho các câu bên dưới nói pipeline đang khóa, ba cờ `false` hoặc lượt chạy đầy đủ NOT RUN. Các câu đó mô tả
`main` trước PR #95.

- PM thu hồi quyết định giữ ba cờ `false` trên `main`; PR #95 mở ba cờ và điền D-18. `main.py` trên `main` huấn luyện thật.
- Một lượt được phép (mã `9a0b432`, dữ liệu giả lập) hoàn tất, **KHÔNG ĐẠT coverage** (0.0 trên Observed Test,
  0.2811 trên OOF Train dùng để chọn; yêu cầu 0.72): [hồ sơ](../evidence/RUN_BD03_2026-12-27.md). Lượt mới nhất: dòng PR #115 ở bảng dưới.

## 1. Có gì trong bản này

| Phần | Nội dung | Mức kiểm chứng |
|---|---|---|
| Khóa và file mật (A01) | Thiếu hoặc sai `BALLOT_SALT_KEY` thì dừng; mọi file mật nằm ngoài kho Git | Unit, static và integration với mô hình giả |
| Riêng tư của kết quả (A02) | Không có tên file ảnh trong kết quả; thứ tự ngẫu nhiên riêng cho từng file; bước xuất có danh sách cho phép; kho mở cam kết | Unit và integration với mô hình giả |
| Tách nhãn kỹ thuật và kết luận (A03, phần MSR) | Nhãn mà `predict.py` đưa ra (CSV, ảnh, cờ debug) chỉ là nhãn kỹ thuật. `business_status` luôn là `PENDING_REVIEW`, `legal_label` luôn là `LEGAL_UNRESOLVED` | Unit với mô hình giả |
| Chống ghi trùng (B01) | Mỗi cam kết thuộc một tập; mỗi hash ảnh khai báo chỉ dùng một lần | Unit với stub giả |
| Nhiều lô rời nhau cho một tập (B02) | Đăng ký cả tập một lần, khóa đúng số lượng và gốc, chia lô là đoạn liền nhau, `VerifyBatch` và `VerifySet`. Đóng lô vẫn tắt | Unit với stub giả |
| Tắt đóng lô (B03-FC), bề mặt đọc (B04-FC) | Xem mục 5 và 7 | Unit với stub giả |
| Merkle và đối soát (B05), hợp đồng dữ liệu (I01) | Cùng gốc Merkle ở Go và Python; từ #52 cả hai chỉ nhận hex chữ thường 64 ký tự, với vector dùng chung (44 hợp lệ, 1 lá trùng, 12 bị từ chối); công cụ đối soát ngoại tuyến đọc định dạng bản ghi của B02 | Unit, trên file mẫu; T-CON-01 có phần integration với mô hình giả |
| Bằng chứng (I02) | 130 test trong phạm vi phát hành, chạy trên `c0010c8`, chạy lại trên `48909f2`, `0ef20ed`, `035ff6a`, `3cef7c1` và `9183552`: 121 PASS, 9 NOT RUN, 0 FAIL | Chỉ mục I02. Bản công khai ghi lượt CI `51527596381` trên commit merge `62f9999` của pull request #52, với `go.mod` và `requirements.lock` cam kết trong kho |
| Cổng chặn huấn luyện và OOF (A04-G) | Các hàm huấn luyện và OOF công khai từ chối chạy khi thiếu một trong ba cờ, xem mục 8 | Unit |
| Trạng thái luật (A04-R) | Trạng thái luật ghi đúng mức cài đặt; pipeline ghi kết quả luật; R10 được thử trên một trang phiếu giả lập | Unit và integration với mô hình giả |
| Mô hình và sổ đăng ký (A05) | Mô hình C4.5 dạng JSON; kiểm trước khi nạp; chuỗi băm và mốc neo cho hai sổ đăng ký; kiểm drift không dùng Observed Test | Unit và integration với mô hình giả |
| Chuỗi cung ứng (WP-06A, chưa đủ) | Khóa gói Python của CI và image gốc; hạn chế quyền CI và container, xem mục 10 | Unit, static và CI. Không dựng image nào |
| Gia cố (#61, #63 đến #70) | Đọc ảnh có giới hạn; kiểm kho mở cam kết, file xuất, chuỗi băm, cache và sổ; quy tắc fold và seed; kiểm đầu vào chaincode; chính sách ghi private data | Unit, mô hình giả và stub giả. Không chạy huấn luyện, Fabric hay Docker |

### Các gói ngày 2026-12-26 (đã cài đặt, chờ PM nghiệm thu)

| Gói | Có gì mới | Mức kiểm chứng và giới hạn |
|---|---|---|
| WP-B (#72) | `predict.py` mặc định không in gì riêng của phiếu (mục 4). Phê duyệt nhãn pháp lý tách thành `handbook_approved` và `label_resolved`; bảng ánh xạ có phiên bản, để trống (mặc định trong mã), nên mọi nhãn vẫn `LEGAL_UNRESOLVED`. R03 và R10 coi ngưỡng NaN, vô cực, không phải số hoặc ngoài khoảng là thiếu | Unit và mô hình giả |
| WP-C (#73) | Dữ liệu phiên bản 3.0: phiếu bầu và dấu ngoài ô dùng chung nét; chữ ghi thêm nằm trong vùng của nó; từ chối ghi vào thư mục đã có dữ liệu; `--font-dir` | Unit, ảnh giả lập nhỏ. Bộ đủ 2500 ảnh và mô hình trên 3.0: **NOT RUN** |
| WP-D1 (#74) | `LayerNorm(128)` trong `BallotCNN`, chặn cú nhảy loss sau bước Adam đầu. Checkpoint `BallotCNN` cũ không nạp được | Chỉ tối ưu module trên tối đa 64 ảnh tổng hợp. Chưa chứng minh nguyên nhân của 0.200 cũ; lượt đầy đủ: **NOT RUN** ([chẩn đoán](../audit/ballotcnn_stall_2026-12-26.md)) |
| WP-D2 (#75) | `nested_group_oof` (`src/decision.py`) và báo cáo so sánh `src/ablation.py`. Lúc merge, `main.py` chưa nối hàm này (nối ở WP-H, hàng dưới) | Stub và mảng tổng hợp. **Khóa bằng ba cờ; chưa chạy trên dữ liệu của dự án** |
| WP-E1 (#76) | Gói Go `b03prep`: hàm thuần cho B03, B04 và Q3.22; chaincode không import ([thiết kế](../design/ledger_b03_b04_prep.md)) | Unit. Fabric: **NOT RUN** |
| WP-E2 (#77) | `network/deploy_ccaas.sh`, client đo và kịch bản lỗi trong `modules/blockchain-ledger/benchmark/` ([README sổ cái](../../modules/blockchain-ledger/README.md)) | `shellcheck`, test tĩnh và test Node với gateway giả (job `node-tests` từ WP-O). Fabric: **NOT RUN**, không có số đo |
| WP-F (#78) | `Dockerfile` gốc hai giai đoạn, `.dockerignore` gốc, [lệnh đọc hash và digest còn thiếu](../audit/supply_chain_pins_pending.md); `run_msr.py` từ chối thư mục kết quả trong mọi kho Git và bắt thêm tên file bí mật | Unit và test tĩnh. `docker build`: **NOT RUN** |
| WP-H (sau RC1) | `main.py` chọn cấu hình bằng `nested_group_oof` và `select_final`; ghi `ablation_outer_oof.npz`, `ablation_observed_test.npz`, `cnn_history.json`; script vẽ hình `tools/paper/plot_results.py` | Hàm giả và mảng tổng hợp. **Vẫn khóa bằng ba cờ; chưa bao giờ chạy.** Lượt đầy đủ: **NOT RUN**. Không nằm trong RC1 |
| WP-K (sau RC1) | Phép chọn theo chính sách D-18 (mục 8): NFR-10 so với screening recall, ưu tiên coverage khi đã đạt, so ngưỡng trên tỉ số chưa làm tròn; thêm báo cáo `blank`, Invalid → Valid của fold ngoài, CNN dấu ở mức ô | Mảng tổng hợp và mô hình giả. **Vẫn khóa, chưa chạy; `config.yaml` mới có `selective_risk_max: 0.02`** |
| WP-L (sau RC1) | Thứ tự D-18b (B2) khi trượt giới hạn; dòng `ĐẠT`/`KHÔNG ĐẠT` trong `metrics.json` và trên màn hình | Mảng tổng hợp và mô hình giả. **Vẫn khóa; chưa chạy** |
| WP-O (sau RC1) | `.gitattributes` (checkout dùng LF); CI kiểm `SHA256SUMS` đủ file và đúng hash; job `node-tests` và `windows-tests`; test bỏ phần symlink, FIFO hoặc bash khi Windows không có | Unit test trên Windows: xem job `windows-tests` của pull request. **Pipeline và `main.py` trên Windows: NOT RUN.** Trên Windows còn bỏ các test quyền POSIX, bốn test script bash và test font khi không có DejaVu. W-1 đến W-3 phát hiện ở gói này, sửa ở WP-P (mục 10) |
| WP-P (sau RC1) | Sửa W-1 (`predict.py` đóng file rồi mới xóa file dở), W-2 (từ chối tên đã có, kể cả symlink trỏ vào chỗ chưa có file), W-3 (các script đặt stdout, stderr là UTF-8) | Unit và chạy script con dưới cp1252 trên Linux; trên Windows xem job `windows-tests` của pull request. **Pipeline và `main.py` trên Windows: NOT RUN** (test chỉ chạy `main.py` đến chỗ từ chối) |
| WP-Q (sau RC1) | Sửa trước khi chạy trên máy thật: thử hard link và đầu vào trước khi vào sổ Test; `predict.py` cảnh báo khi ngưỡng trượt D-18 hoặc khi dùng ô mặc định, ảnh khác cỡ luôn `PENDING_REVIEW`; cache tiền xử lý ghi nguyên tử và tự dựng lại khi hỏng; `main.py` in thời gian từng bước và ghi traceback (không kèm thông báo) vào `log.txt`; giới hạn tag TIFF; thông báo lỗi không in giá trị ô manifest; tài liệu cài đặt, khóa và Docker (mục 10) | Unit và mô hình giả trên Linux; trên Windows xem job `windows-tests` của pull request. **Lượt chạy thật, Docker, Fabric, GPU: NOT RUN.** Ba cờ giữ `false` |
| WP-R (sau RC1) | Sửa trước lượt chạy thử: job `i02-evidence` **đỏ trên `234755f`** vì một test thêm ở PR #106 bị bỏ qua trên Linux (nay chỉ định nghĩa test đó trên Windows); `network/deploy.sh` được commit với quyền chạy; `main.py` từ chối sổ hỏng trước khi huấn luyện, kể cả khi chưa có lượt nào hoàn tất; tắt TF32 để GPU tính float32 như CPU; README thêm yêu cầu driver cho GPU và mục Google Colab | Unit test trên Linux và Windows. Cổng CUDA đạt 6/6 với torch `2.13.0+cu129` trên RTX 4050 Laptop (không huấn luyện), dung sai không đổi. Cổng với `2.16.0+cu132`, lượt chạy trên Colab, lượt chạy thật: **NOT RUN** |
| WP-S (sau RC1) | Cờ dấu ngoài ô: StrayNet được thay bằng luật xử lý ảnh `src/stray_rule.py` (PM cho phép ngày 2026-12-29); một lượt đầy đủ huấn luyện 31 mạng thay vì 61. **Không tương thích ngược:** `thresholds.json` bỏ `tau_stray`, thêm `stray_rule_version`; run có `stray_template.npz` thay `stray_cnn.pt`; `predict.py` từ chối run cũ; cấu hình bỏ khối `stray_cnn` ([thiết kế, mục 6](../design/stray_flag_fix.md)) | Lượt 2026-12-28 với StrayNet: KHÔNG ĐẠT coverage ([hồ sơ](../evidence/RUN_2026-12-28.md)). Mã mới: unit test. Lượt 2026-12-29 với luật: vẫn **KHÔNG ĐẠT** ở fold ngoài, coverage 0.6394, selective risk 0.0286 ([hồ sơ](../evidence/RUN_2026-12-29.md)) |
| WP-T (sau RC1) | Dữ liệu phiên bản 4.0: nét gạch có năm kiểu (chữ X, chéo, một vạch, nhiều vạch, dích dắc), mỗi phiếu một kiểu, độ vượt mép ô thay đổi; thêm hai hình dấu `hand_x`, `long_tick`. Mẫu phiếu, định nghĩa nhãn và giới hạn D-18 giữ nguyên (PM cho phép ngày 2026-12-29). **Không so sánh được với 3.0** | Unit test. Đo C4.5 trên bốn bộ 4.0 (seed 73001 đến 73004), dùng MarkCNN đã huấn luyện trên 3.0: **KHÔNG ĐẠT** D-18 ở fold ngoài của cả bốn bộ (gộp: coverage 0.6551, risk 0.0334, interception 0.9910). Huấn luyện đầy đủ trên 4.0: xem dòng WP-U. Số đo C4.5 này lưu ngoài kho, chưa có hồ sơ trong `docs/evidence/`. Hạn chế: 78% phiếu `erased` vẫn có từ 4 ô bị nét vượt mép hơn 1 px, các lớp khác gần như không (24/5600); nét gạch đơn dày từ khoảng 7 px, dày hơn phiếu bầu (3 đến 6 px) |
| WP-U (sau RC1) | Mạng đọc ô trả ba lớp (trống, phiếu bầu, nét gạch); thêm một điều kiện chuyển duyệt: đọc là valid nhưng có mảnh mực từ 30 px với ít nhất 5% nằm ngoài ô (PM cho phép ngày 2026-12-29). **Không tương thích ngược (BREAKING):** run và mô hình tạo trước đó không nạp được (`stray_rule_version` 2); huấn luyện cần `metadata/samples.jsonl`; `oof_predictions.csv` thêm cột `spill_flag`; C4.5 có 14 cột. Giới hạn: mạng chỉ học các kiểu nét gạch có trong dữ liệu huấn luyện | IMPLEMENTED — PENDING VERIFICATION (chờ PM nghiệm thu). Unit test. Lượt đầy đủ 2026-12-30 (`20261230T062111Z-3bee0906`, dữ liệu 4.0): **ĐẠT** D-18 ở fold ngoài, coverage 0.7840, selective risk 0.0124, interception 0.9962 ([hồ sơ](../evidence/RUN_2026-12-30.md)). Mô hình đóng băng, kiểm một lần trên 2500 phiếu giả lập mới: **ĐẠT**, 0.7744 / 0.0083 / 0.9987 ([kết quả](../evidence/frozen_test_2026-12-30/RESULT.md)). Chỉ dữ liệu giả lập; **PM chưa nghiệm thu**, Independent Test vẫn BLOCKED (PM-10). Lượt trước đó với thiết kế cũ (`20261229T090811Z-2b152cc8`): KHÔNG ĐẠT |
| PR #115 (sau RC1) | Luật `src/quality_rule.py`: ảnh có hơn 800 mảng mực nhỏ hơn 8 px hoặc độ sắc nét dưới 2.93 thì chuyển `PENDING_REVIEW`; không đổi nhãn. **Không tương thích ngược (BREAKING):** `predict.py` từ chối run tạo trước đó; `thresholds.json` thêm `quality_rule_version`, `quality_max_specks`, `quality_min_edge`; `oof_predictions.csv` thêm cột `quality_flag` | IMPLEMENTED — PENDING VERIFICATION (chờ PM nghiệm thu). Unit test. Lượt đầy đủ 2027-01-02 (`20270102T045546Z-cfca9865`, cùng dữ liệu và mô hình với lượt 2026-12-30): **ĐẠT** D-18 ở fold ngoài, coverage 0.7571, selective risk 0.0091, interception 0.9962 ([hồ sơ](../evidence/RUN_2027-01-02.md)). Mô hình đóng băng có luật này, kiểm một lần trên 2500 phiếu giả lập mới (seed 181120062): **ĐẠT**, 0.7596 / 0.0100 / 0.9933 ([kết quả](../evidence/frozen_test_2027-01-02/RESULT.md)). Ảnh quét thật: **NOT RUN**. Ngưỡng chọn trên dữ liệu giả lập, không phải ngưỡng nghiệm thu |

### Bản ứng viên RC1 (2026-12-26): NOT release-ready, chỉ dữ liệu giả lập

- Annotated tag `phase1-line-a-rc1` trên commit `d35c67735ece0ce1e0144cd61055755ab99731f6` (merge của #80), tạo theo lệnh bằng văn bản của PM. Không có GitHub release.
- WP-08: 12 phép kiểm trên đúng commit đó; 526 test Python, I02 121 PASS, 0 FAIL, 9 NOT RUN; lượt CI `51907490798`. Review độc lập: PASS WITH FINDINGS. WP-08 cũng kiểm T-DOC-01 (đạt, có ghi chú), T-DOC-02 và T-SEC-08. Trạng thái tiêu chí ở mục 2 không được nâng.
- T-CI-01 dựa trên lượt CI đó, PM chấp nhận, vì tag không tự khởi chạy workflow.
- Bó bằng chứng giữ nội bộ, SHA-256 `57b5c719c65808af0676b176b3e4569cb3f7a863bfdc057d93e63b2844ab3552`.
- Tag không nghiệm thu gói việc nào và không đóng phát hiện nào.
- `main` đã đi tiếp sau commit được gắn tag: đến `524a47c` là các pull request #81 đến #89, trong đó có thay đổi mã (WP-H, WP-J, WP-K, WP-L; mục 1 và 8). Mã của bản ứng viên là mã ở commit được gắn tag, không phải `main`. Bản release notes này mới hơn tag.

**Không có trong bản này:** bỏ phiếu trực tuyến, đăng ký và xác thực cử tri (R01, R02), PBFT/SmartBFT, backend, giao diện web, MLOps đầy đủ. File `KND – Hệ thống Bầu cử Điện tử.html` ở gốc kho là bản thiết kế giao diện cũ, có màn hình bỏ phiếu trực tuyến; nó nằm ngoài phạm vi (Q-09, C-003).

**`modules/election-server` đã bị xóa khỏi `main` (#57).** Bản còn trong lịch sử Git không được triển khai, trình diễn hay dùng cho bất kỳ cuộc bầu cử nào. Pull request #86 và #88 đã đưa module này trở lại `main`; #89 xóa lại ngày 2026-12-27 theo quyết định của PM (BD-01). Pull request #94 lại đưa module trở lại; gói W3 xóa lần nữa theo BD-01.

**Review trên `main`:** theo chủ kho, từ ngày 2026-12-27 việc merge vào `main` cần một review duyệt (BD-02). Đây là cài đặt trên GitHub, không kiểm được từ nội dung kho.

**Deliverable B: NOT STARTED** (B-Defer). C-001 và C-002 còn mở: chưa có ứng dụng demo Flask và chưa có tài liệu BA gốc của phần này. Ngày 2026-12-24 PM xác nhận: Deliverable B nằm ngoài phạm vi nghiệm thu Phase 1 hiện tại cho đến khi tài liệu BA gốc được cung cấp và PM cho phép mở lại. Đây là hoãn, không phải đóng. Nguồn: Sổ quyết định, PD-01.

### Bốn trạng thái, không gộp vào nhau

*Đã merge* là mã đã vào `main`. *CI đạt* là [lượt CI #163](https://github.com/Shoun93/Electoral-System/actions/runs/51862883643) trên `3cef7c1` thành công; CI chỉ kiểm định dạng và `go vet`, kiểm gói cài đặt, chạy test Python và Go và, từ #52, chạy bộ I02. *Xác minh kỹ thuật* ghi kèm mức. *Đóng chính thức* là quyết định đóng phát hiện của PM: **chưa có phát hiện nào được đóng.** Không gói nào đã được thử trên Fabric thật, GPU, dữ liệu thật hay bằng cách dựng container.

| Gói (pull request) | Đã merge | CI đạt | Xác minh kỹ thuật | Đóng chính thức |
|---|---|---|---|---|
| A01, A02, A03-MSR, B01, B05, B03-FC, B04-FC, I01a, I01b, I02 | Có | Có | Unit hoặc mô hình giả, dữ liệu giả lập (mục 2). PM đã nghiệm thu gói ở mức đó (A02 với A-AC-02 INCOMPLETE; I02 với A-AC-20 INCOMPLETE) | Không |
| I03 (#42) | Có | Có | Chỉ kiểm văn bản; bản nháp, A-AC-21 INCOMPLETE. PM chưa nghiệm thu | Không |
| DOC-1 (#44) | Có | Có | Chỉ kiểm văn bản; các lệnh chưa chạy | Không |
| A04-G (#45), A04-R1 (#47), A05-L (#46) | Có | Có | Unit, dữ liệu giả lập | Không |
| A04-R2 (#48) | Có | Có | Unit, một trang phiếu giả lập | Không |
| A04-R3 (#49), A05-P (#51) | Có | Có | Unit và integration, mô hình giả | Không |
| WP-06A (#50) | Có | Có | Một phần: unit, static và CI (A-AC-16 INCOMPLETE) | Không |
| Cập nhật B05 và I02 (#52) | Có | Có | Unit, dữ liệu giả lập. PM phê chuẩn sau merge (mục 5) | Không |
| DOC-2 (#53), cập nhật checksum (#58) | Có | Có | Chỉ kiểm văn bản và checksum | Không |
| A04-T (#54) | Có | Có | Unit; chỉ sửa test (mục 8) | Không |
| B02 (#55, #56) | Có | Có | Unit với stub giả | Không |
| Xóa `election-server` (#57) | Có | Có | Chỉ xóa file | Không |
| WP-01 (#59), WP-02 (#60) | Có | Có | Unit, file mẫu và stub giả | Không |
| WP-03 (#61), WP-04 (#62), WP-05 (#63), WP-05B (#64) | Có | Có | Unit, mô hình giả | Không |
| Gia cố: ảnh (#65), kho và file xuất (#66), quyết định và fold (#67), lưu trữ (#68), chaincode (#69), bộ sinh valid và ngữ cảnh build (#70) | Có | Có | Unit, mô hình giả hoặc stub giả | Không |
| WP-B (#72), WP-C (#73), WP-D1 (#74), WP-D2 (#75), WP-E1 (#76), WP-E2 (#77), WP-F (#78) | Xem #72 đến #78 | Xem #72 đến #78 | Unit, stub hoặc mô hình giả, dữ liệu giả lập (bảng ở mục 1). PM chưa nghiệm thu | Không |

Các gói I03, DOC-1, A04, A05, WP-06A, B02, các gói từ #53 đến #70, WP-B đến WP-F, WP-H, WP-J, WP-K và WP-L chưa được PM nghiệm thu. PM chấp nhận việc merge #49 đến #51 (2026-12-24 10:34); việc đó không đóng phát hiện nào.

## 2. Tiêu chí nghiệm thu và chỉ mục bằng chứng

PASS trong bảng chỉ có nghĩa ở mức ghi kèm. Kết quả từng test, lệnh, môi trường và commit: Chỉ mục I02. Log gốc và biên bản của PM nằm trong kho lưu nội bộ; [`EVIDENCE_INDEX.md`](../phase1/planning-closure/2026-12-20/EVIDENCE_INDEX.md) ghi SHA-256 của chúng.

| Tiêu chí | WP | Trạng thái | Ghi chú |
|---|---|---|---|
| A-AC-01, A-AC-26 | A01 | PASS (unit, static; mô hình giả) | Đã nghiệm thu |
| **A-AC-02** | A02 | **INCOMPLETE** | Điểm (8): giới hạn phải có trong release notes, bản này mới là nháp. Điểm (6): từ WP-B, `predict.py` chỉ in kết quả từng phiếu khi có cờ `--synthetic-debug-console`, xem mục 4; đạt hay không chờ PM. A02 được giữ nghiệm thu ở mức mô hình giả |
| A-AC-27 | A02 | PASS (unit và integration với mô hình giả) | Đã nghiệm thu |
| A-AC-03a | A03 | PASS (unit) | Đã nghiệm thu |
| **A-AC-04** | A04-R | **INCOMPLETE** | Trạng thái luật và việc ghi kết quả đạt với mô hình giả. Còn thiếu: hai số 1 và 3 của quy tắc số ô chưa được phê duyệt (A-008, mục 8); T-LBL-13 chưa có test vì chờ quyết định về INVALID và BLANK `[Legal confirmation needed]`. PM chưa nghiệm thu |
| **A-AC-05** | A04-G, A04-T | **INCOMPLETE** | #54 đã bỏ việc test mở cờ rồi chạy hàm huấn luyện thật. Chỉ các ca từ chối R1 và R3 chứng minh cổng chặn (mục 8). Phải chạy lại trên RC. PM chưa nghiệm thu |
| **A-AC-16** | WP-06A | **INCOMPLETE** | `test_supply_chain.py` 5/5 PASS. Hash torch và digest ba image đã ghim (2026-12-27). Còn: `docker build` NOT RUN, kiểm lỗ hổng Go NOT RUN, Go 1.21 hết hỗ trợ (mục 10) |
| A-AC-17 | A05 | PASS (mô hình giả, dữ liệu giả lập) | PM chưa nghiệm thu. Phải chạy lại trên RC |
| A-AC-06, A-AC-07 | B01, B03-FC, B05 | PASS (unit) | Chỉ phát hiện trùng khi hash được khai báo giống nhau; không phát hiện ảnh quét lại hay hash khai sai |
| A-AC-12 | B05 | PASS (unit, file mẫu) | Đã nghiệm thu trước #52; thay đổi của #52 được PM phê chuẩn (mục 5) |
| A-AC-13 | B05, WP-01 | PASS (unit, file mẫu theo bản ghi B02; `test_merkle_vectors.py`, `contract_test.go`) | PM chưa nghiệm thu bản đọc bản ghi B02. `CLEAN` không có nghĩa tập đã đóng, đầy đủ hay đúng trên sổ cái thật (mục 6) |
| A-AC-23, A-AC-24 | B03-FC, B04-FC | PASS (unit) | Không có bằng chứng ở mức triển khai |
| **A-AC-15** | I04 | **NOT RUN** | Tag RC1 đã tạo theo lệnh PM (mục 1); trạng thái tiêu chí chờ PM |
| **A-AC-18** | A06 | **INCOMPLETE** | Đã có quyết định PD-09 (mục 3). Còn phải kiểm trên RC |
| **A-AC-19** | I01, WP-02 | **INCOMPLETE** | `set_id` trong `fabric_batch.json` chỉ là ID cục bộ. `plan_registration` chia ref thành các tập và cấp ID ngẫu nhiên cho sổ cái; chưa nơi nào lưu danh sách nối hai loại ID (câu 3.17). Chưa có artifact từ pipeline thật; chưa quyết chỗ đặt trường nguồn gốc mô hình |
| **A-AC-20** | I02 | **INCOMPLETE** | Phải chạy lại toàn bộ trên RC |
| **A-AC-21** | I03 | **INCOMPLETE** | Bản này là nháp; mục 9 chưa có phê duyệt của PM |

A-AC-04, A-AC-05, A-AC-16 và A-AC-17 không thuộc phạm vi MSR ban đầu; PM cho phép làm các gói này hoặc chúng được làm theo chỉ thị ngày 2026-12-24.

**Tiêu chí ngoài phạm vi MSR, không được tính là đạt:**

| Tiêu chí | Trạng thái |
|---|---|
| A-AC-08 | **INCOMPLETE**. B02 đã merge (#55, #56), mức unit với stub giả. Đóng lô đang tắt; giới hạn 100 ref mỗi tập và 20 ref mỗi lô là giá trị thử tổng hợp, chưa đo |
| A-AC-09, A-AC-10, A-AC-11 | Hoãn. PM quyết định (2026-12-24) bỏ T-AUD-04 khỏi Phase 1 |
| A-AC-03b | Đã cài đặt (WP-B), chờ PM nghiệm thu: hai trường `handbook_approved` và `label_resolved`, bảng ánh xạ để trống; mọi phiếu vẫn `LEGAL_UNRESOLVED` |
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
| T-CI-01 | Cần nhãn RC (I04). Với RC1: dựa trên lượt CI `51907490798`, PM chấp nhận (mục 1) |

Danh sách 130 test của I02 không gồm các test mới của A04, A05, WP-06A, B02 và các gói sau đó; chúng chạy trong cùng lượt nhưng ngoài bảng. Trên bản sao sạch của `9183552` (2026-12-26): 526 test Python OK, I02 121 PASS, 9 NOT RUN, 0 FAIL (mô hình giả, dữ liệu giả lập). Trên `46e5014` (cùng cây mã với `1ca5ea4`): 526 test Python, 121 PASS, 0 FAIL, 9 NOT RUN, lượt CI `51902397851`. [Chỉ mục I02](../evidence/I02_evidence_index.md) đã cam kết vẫn là bản của `62f9999`.

**Khoảng trống bằng chứng.** Mã hiện tại chưa chạy trên Fabric thật, với pipeline thật, mô hình thật hay macOS; pipeline và `main.py` trên Windows: NOT RUN; kết quả unit test trên Windows xem ở job `windows-tests` của pull request. Các lần chạy được nhắc trong tài liệu cũ là HISTORICAL/UNVERIFIED. Kiểm tra vai trò và việc ghi private data mới có bằng chứng với stub giả. **Chính sách endorsement, tranh chấp MVCC và việc giới hạn peer nào giữ private data chưa có bằng chứng nào** (B-015). CI chạy test Go và bộ I02 với `go.mod` và `requirements.lock` của kho; lượt chạy tại chỗ dùng bản `go.mod` thay thế. Image Docker, GPU, huấn luyện, OOF, dữ liệu 3.0 đủ bộ, script CCaaS và client đo trên Fabric đều **NOT RUN** (riêng cổng CUDA đã đo với bản torch thay thế, xem WP-R ở mục 1); job `node-tests` chỉ chạy test Node với gateway giả. Một số test kiểm ít hơn định nghĩa; cột *Limit* của Chỉ mục I02 ghi các giới hạn đã biết. Giới hạn về hex chữ hoa của T-MRK-01 không còn từ #52.

Nguồn: Chỉ mục I02; Sổ quyết định; `M01_scope_and_exclusions.md` của gói kế hoạch v2.3.2 (kho lưu nội bộ).

## 3. Dữ liệu cũ đã lộ trong lịch sử kho (PD-09; D-001, D-002 còn mở)

- **Commit `ffe6f73`** (2026-10-09) vẫn đi tới được từ `main`. Nó chứa hai mô hình, `predictions.csv` có tên file cạnh nhãn, và `hashchain.json` có tên file, nhãn, độ tin cậy, hash ảnh, cùng `fabric_batch.json` và hai file chỉ số. Các file bị bỏ khỏi cây ở `57b1777`, không bị bỏ khỏi lịch sử.
- **`docs/audit/known_failures_wrong_mark.csv`** từng có tên file. PR #35 thay cột đó bằng số ngẫu nhiên. Bản cũ vẫn đọc được trong lịch sử, và thứ tự dòng không đổi, nên số ngẫu nhiên không ẩn danh được dữ liệu cũ.
- **Quyết định của PM (2026-12-23 19:39): phương án B.** Giữ nguyên lịch sử, không rewrite, không force-push, ghi giới hạn này. Kho đang công khai. Không biết đã có ai tải chưa. PM xác nhận bản ghi quyết định này ngày 2026-12-24 08:30.
- **Không nạp hai mô hình cũ** `models/hybrid_c45.joblib` và `models/cnn_best.pt`: cả hai dùng pickle, nạp vào có thể chạy mã trong file.
- Dữ liệu là giả lập. Lần tìm khóa trong lịch sử chỉ là **regex-pattern scan only**: không thấy khóa không có nghĩa là lịch sử không chứa bí mật.
- **`Pic_interface.docx`:** file đã được bỏ khỏi cây ở #43 nhưng vẫn đọc được trong lịch sử công khai từ commit `e11a601`. Metadata của file chứa tên một người. PM quyết định (2026-12-26): không rewrite history, không force-push, để giữ chuỗi SHA của bằng chứng; biện pháp khác chỉ xét khi có yêu cầu riêng.

Nguồn: Sổ quyết định, PD-09 và cập nhật thứ mười tám.

## 4. Màn hình của `predict.py`

- **Mặc định (từ WP-B):** màn hình chỉ có số ảnh đã xử lý, số ảnh không đọc được, các trạng thái cố định `PENDING_REVIEW` và `LEGAL_UNRESOLVED`, nhãn đánh giá, chỗ xem chi tiết, một câu gợi ý cố định khi có ảnh không đọc được và tên ngẫu nhiên của ảnh đánh dấu. Không có nhãn, độ tin cậy, lý do, số ô có dấu hay tổng theo nhãn.
- **Chi tiết** nằm trong file `--csv` và ảnh `--annotate`. Chế độ nhập tay không ghi CSV; `--csv` không kèm đường dẫn ảnh bị từ chối. File `--csv` không có dòng cho ảnh không đọc được.
- **`--synthetic-debug-console`** (chỉ chạy khi `data.origin` đúng là `SYNTHETIC_RESEARCH_ONLY`) in **nhãn kỹ thuật, độ tin cậy và lý do** của từng phiếu, gồm **số ô có dấu**. **Với 0 hoặc 5 ô có dấu, con số này làm lộ toàn bộ vị trí đánh dấu trên phiếu.** Các dòng này có thể nằm lại trong nhật ký terminal.
- Ngày 2026-12-23 (22:14 và 22:25) PM chấp nhận việc in chi tiết **chỉ cho đánh giá kỹ thuật trên dữ liệu giả lập** (phương án (a)) và quyết định rằng trước khi chạy trên bất kỳ dữ liệu thật nào, bắt buộc xem xét lại và chuyển sang phương án (b). Màn hình mặc định mới không in cả tổng theo nhãn. PM chưa nghiệm thu thay đổi này; nó không thay cho xác nhận pháp lý của PD-05.
- Vẫn giữ: không in tên file ảnh, không kết luận hợp lệ hay không hợp lệ, không nêu ô nào có dấu.
- Còn lại: với file PNG hỏng, chính OpenCV in một dòng lỗi của nó.

Nguồn: README AI, mục 6; `predict.py`; Sổ quyết định, cập nhật thứ mười lăm và mười sáu.

## 5. Thao tác đang tắt và Q-04

`CommitBatch` (đóng lô), `AttestEmptySet` (xác nhận tập rỗng) và `ProposeSupersedeExpectedSet` (thay thế tập) luôn trả lỗi `DISABLED_PENDING_B03_Q04` (PD-30 = b). Hệ quả:
- Không đóng được lô nào trong bản này.
- Chưa xác nhận được điểm kiểm phiếu không có phiếu.
- Tập đã khóa nhầm không sửa được, và các cam kết trong đó không đăng ký lại được ở tập khác. Tập chưa khóa thì Org3 từ chối được (`RejectExpectedSet`), các ref được giải phóng, `setID` không dùng lại.
- Ghi lại cùng một ảnh, ví dụ khi chạy lại pipeline, bị từ chối. Chưa có đường sửa.

Giới hạn:
- **Khóa tập không phải là phê duyệt** nội dung cuối cùng của tập (B-026).
- Mỗi tập được đăng ký một lần, trong một lần gọi, và không nối thêm được. Khi khóa, chaincode so mã băm định danh của người đăng ký với người khóa. Hai định danh khác nhau có phải hai người khác nhau hay không phụ thuộc cách quản lý CA. `OutOf(2, …)` là hai tổ chức ký, không phải hai người phê duyệt.
- **Không khẳng định Q-04 ở mức triển khai.** Có hai đường vòng, đều [Unverified for this repo; NOT RUN], suy từ tài liệu Fabric: (1) với chính sách vòng đời mặc định MAJORITY, Org1 và Org2 có thể commit một định nghĩa chaincode không có chốt; (2) mỗi tổ chức tự cài gói chaincode của mình dưới cùng một định nghĩa, nên peer của Org1 và Org2 chạy gói không có chốt vẫn đủ `OutOf(2, …)` mà không cần Org3 hay giao dịch vòng đời nào. Chỉ thêm Org3 vào chính sách LifecycleEndorsement không đóng được đường (2).

**Ghi private data (#69).** Chính sách của chaincode vẫn là `OutOf(2, …)`; riêng collection `BallotPrivate` đòi `AND('Org2MSP.peer','Org3MSP.peer')`. Vì vậy `RecordBallot` cần cả Org2 và Org3 ký; không cần Org1, và client vẫn không được xin endorsement ở peer Org1 (mục 6). **Cái giá: peer của Org2 hoặc của Org3 ngừng thì không ghi được phiếu nào.** Suy từ tài liệu Fabric và test với stub giả; **NOT RUN trên Fabric**, chưa được chứng minh.

Thiết kế B02 đã được PM phê duyệt và B02 đã merge (#55, #56). Thiết kế B03 và B04 chưa được phê duyệt. WP-E1 chỉ thêm hàm thuần trong `b03prep`, chaincode không import; chưa được nối vào giao dịch nào. Các thao tác đóng vẫn tắt. PM quyết định ngày 2026-12-26 (D-14): B03 và B04 **ngoài phạm vi Tuyến A của Phase 1**.

Pull request #52 đã thay đổi ba file được bảo vệ (`merkle/merkle.go`, `merkle/merkle_test.go`, `.github/workflows/phase1-tests.yml`). Ngày 2026-12-25 PM phê chuẩn sau merge cho đúng commit `035ff6a`, và sửa PD-14 thành: cả Go và Python chỉ nhận hex chữ thường 64 ký tự. Việc phê chuẩn không cho phép thay đổi nào sau đó.

Nguồn: README sổ cái; `modules/blockchain-ledger/network/deploy.sh:12`; `chaincode/ballot/collections.json`; Sổ quyết định, PD-30 và FAB-Q04; quyết định PM ngày 2026-12-25 (kho lưu nội bộ).

## 6. Giới hạn về riêng tư

- **Thứ tự ngẫu nhiên và các test thống kê không chứng minh bí mật lá phiếu.** Báo cáo ghép cặp cũng không chứng minh là không thể nối dữ liệu.
- Nằm ngoài phạm vi bảo vệ: người giữ ảnh gốc hoặc ảnh đánh dấu (A-006), thành viên private data Org2 và Org3 (B-014, L-001), người vận hành.
- Ảnh phiếu giả lập có thông tin cử tri giả lập nằm cạnh lựa chọn (A-006). PD-05: PM chọn chỉ dùng dữ liệu giả lập; **chưa có xác nhận pháp lý** `[Legal confirmation needed]`.
- Thành viên kênh thấy cặp pseudoID và cam kết, kích thước lô và thứ tự giao dịch. Chaincode từ chối danh sách ref không tăng dần nghiêm ngặt, nên thứ tự trong một tập hay một lô không mang thứ tự nhập. Thứ tự các giao dịch `RecordBallot` thì chưa có lớp gửi giao dịch nào bảo đảm, chưa kiểm được từ đầu đến cuối.
- Hash của private data nằm trong block mà mọi thành viên kênh đọc được. Thành viên kênh giữ ảnh có thể xác nhận ảnh đó đã được ghi và tìm ra giao dịch, pseudoID và cam kết của nó. Nhãn thì không lộ theo đường này, vì salt không công khai. Suy từ mã và tài liệu Fabric, NOT RUN.
- `cache/*_probs.npz` và `processed/dataset.npz` (trong `electoral-local/`, ngoài kho Git) giữ thứ tự đầu vào; chỉ quyền truy cập bảo vệ chúng.
- Mô hình có thể làm lộ dữ liệu huấn luyện, nhất là lá C4.5 có ít mẫu. File JSON của mô hình ghi số mẫu theo nhãn ở mỗi nút.
- Client gửi `RecordBallot` tới peer của Org1 để xin endorsement sẽ cho peer đó thấy salt, nhãn, độ tin cậy và hash ảnh. Client phải tự chọn đúng peer; chaincode không chặn được.
- Từ WP-H: `ablation_outer_oof.npz` và `ablation_observed_test.npz` (nhãn, dự đoán, mã nhóm ngẫu nhiên riêng cho từng file, thứ tự dòng ngẫu nhiên) là `LOCAL_SECRET`; `cnn_history.json` là `AUDIT_RESTRICTED`.
- `detections.jsonl` (kết quả luật của các phiếu Observed Test) được phân loại `LOCAL_SECRET`. File không có định danh phiếu và có thứ tự ngẫu nhiên riêng, nên không truy được kết quả luật từ một cam kết.

**Giới hạn của đối chiếu (#66):**
- **`ledger_other`:** khi đối chiếu kho của một lượt chạy với sổ cái (`src/opening_store.py`), cam kết thiếu hoặc lặp trên sổ cái thì không đạt. Cam kết khác trên sổ cái chỉ được đếm ở `counts.ledger_other`, vì sổ cái chứa nhiều lô. **Do đó một cam kết thừa nằm ngay trong tập của chính lượt chạy này không bị từ chối.** Muốn đóng lỗ hổng này phải có danh sách lưu sẵn nối lượt chạy với các tập trên sổ cái; chưa có, chờ PM quyết định (câu 3.17).
- **Q3.22 (giới hạn đã nêu của B02, PM 2026-12-25):** `VerifySet` không nhận ra một bản ghi lô thừa liệt kê ref của tập, khi `refbatch` của ref đó trỏ tới một lô hợp lệ khác có chứa nó. Không hàm nào của B02 ghi được bản ghi như vậy. Công cụ đối soát ngoại tuyến báo lệch trường hợp này trên bản export. WP-E1 có hàm `b03prep.StrayBatches` tìm bản ghi lô thừa, nhưng không giao dịch nào gọi nó, nên giới hạn vẫn còn. Đây không phải chấp nhận cho B03, và không thay cho kiểm chứng trên Fabric thật.
- Công cụ đối soát tin bản export, từ chối file lớn hơn `--max-bytes` (mặc định 100 MiB). Chưa kiểm bản export nào của mạng Fabric thật.

**Cache và chuỗi băm (#68):**
- Cache xác suất CNN (schema 3) có SHA-256 của nội dung: phát hiện file hỏng, không chống được người sửa file. Cache cũ không được dùng lại. `configs/config.yaml` còn ghi `cache.schema_version: 2`, không mã nào đọc trường này.
- Chuỗi băm cũ có block neo mô hình thiếu `evaluation_label` bị bước kiểm riêng tư từ chối.
- Khóa chống hai tiến trình cùng ghi sổ đăng ký chỉ có trên POSIX.

**Hai sổ đăng ký `TEST_OBSERVED.json` và `metrics_log.json` (D-007, L-006):**
- Mỗi mục mới lưu SHA-256 của mọi mục trước nó. Manifest của mỗi lượt chạy hoàn tất neo số mục và mã băm của hai sổ; lượt chạy sau so lại trước khi ghi.
- **Không phát hiện được:** thay đổi của người sửa được cả manifest; việc xóa thư mục của một lượt chạy (hoặc manifest của nó); thay đổi đối với các mục thêm sau lượt chạy hoàn tất gần nhất.
- Mỗi lúc chỉ được chạy một lượt (Windows không có khóa ghi sổ). Phải giữ bản sao lưu của cả hai file sổ: mục đã mất không dựng lại được.

**Kho mở cam kết:**
- Token Fernet để lộ thời điểm tạo ở mức lượt chạy.
- Mất kho hoặc bản ghi khóa của một lượt chạy thì không mở lại được các cam kết của lượt đó từ kho tại chỗ. **Mất `BALLOT_SALT_KEY` thì mất mọi lượt chạy có khóa còn được bọc bằng khóa đó.** Không có cách dựng lại. Hồ sơ ghi trạng thái `VERIFICATION_UNAVAILABLE`; chương trình không tự in trạng thái này.
- Theo PD-03 = C, private data trên peer của Org2 và Org3 vẫn giữ salt, nhãn, độ tin cậy và hash ảnh. Hủy khóa tại chỗ vì vậy **không** ngăn được việc mở cam kết.
- Thời hạn lưu và căn cứ pháp lý để mở một phiếu thật: `[Legal confirmation needed]` (PD-32, LB-OPEN). Tài liệu này không đề xuất giá trị nào.

Nguồn: README AI, mục 5 và 6; Sổ quyết định, PD-03, PD-05, PD-32 và cập nhật thứ mười ba.

## 7. Quyền đọc nhật ký kiểm toán (Q-06) và nhật ký trên sổ cái

- **Q-06: NOT_IMPLEMENTED.** Chưa có bản nhật ký giới hạn người đọc (B-009).
- Mọi thành viên kênh và orderer đọc được chứng thư người gửi (định danh thô) và đối số giao dịch. Trong public state của tập và lô chỉ có mã băm định danh; đó là bút danh, không phải ẩn danh. PM chấp nhận việc đọc được này ở PD-31, phương án (a).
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
- **Quy tắc số ô (A-008):** phiếu có nhãn kỹ thuật `valid` mà có 0 hoặc hơn 3 ô có dấu bị chuyển sang chờ duyệt. Một hàm trong `src/decision.py`, dùng chung cho `main.py` và `predict.py`; nó không đưa ra kết luận nào. **Hai số 1 và 3 chưa được phê duyệt** `[Legal confirmation needed]`. `predict.py` còn hai ngưỡng viết sẵn chỉ để chọn câu lý do.
- R03 và R10 coi `true`/`false` là thiếu ngưỡng; chính sách nghiệm thu cũng không nhận `true`/`false` làm số (#61, #64). Từ WP-B, ngưỡng `NaN`, vô cực, không phải số hoặc ngoài khoảng có nghĩa được coi là thiếu; số đo không xác định cũng cho `REVIEW_REQUIRED`, không bao giờ `PASS`.
- Hai bước CNN theo fold dùng cùng cách chia fold theo nhóm như C4.5, seed bằng seed của lượt chạy cộng số fold, và dừng nếu phần huấn luyện của một fold thiếu một lớp. Mới kiểm bằng mô hình giả.
- Nested group-aware OOF (WP-D2, WP-H): **`main.py` đã được nối**: nó ước lượng quy trình chọn bằng `nested_group_oof`, rồi chọn cấu hình bằng `select_final` trước khi đọc nhãn Test. Trạng thái trước PR #95 (nay đã chạy, xem dòng WP-U và PR #115 ở mục 1): vẫn khóa bằng cùng ba cờ và **chưa bao giờ chạy** trên dữ liệu của dự án; với cấu hình hiện tại `main()` dừng ngay đầu, trước khi đọc dữ liệu. Lượt chạy đầy đủ: **NOT RUN**. Còn thiếu trước một lượt chạy: văn bản của PM cho phép huấn luyện/OOF, người được chỉ định chạy, cổng CUDA nếu chạy trên GPU, dữ liệu 3.0; người có thẩm quyền điền chính sách D-18 (dưới đây) và mở ba cờ. Theo mã, một lượt đầy đủ khi cache trống huấn luyện 31 mạng nơ-ron (`BallotCNN` 1, MarkCNN 30; trước WP-S là 61, gồm 30 StrayNet); cổng CUDA cho cả hai mạng (`tests/cuda_gate.py`): đạt 6/6 ngày 2026-12-29 với torch `2.13.0+cu129` trên RTX 4050 Laptop, với bản ghim `2.16.0+cu132` **NOT RUN**; cổng phải đạt trên máy GPU trước lượt chạy thật. Một lần `_search_grid` trên 1750 dòng (`oof_c45` giả) mất 111 giây, và người rà soát độc lập đo `select_tau` chậm hơn khoảng hai đến ba lần; phép chọn gồm 6 lần. Thời gian toàn lượt với mã sau WP-U: 25 phút 30 giây (RTX 4050 Laptop, lượt 2026-12-30). Chi tiết: README AI, mục 4.
- `legal_label`: `LEGAL_UNRESOLVED`. Chưa có bảng ánh xạ nào được duyệt. INVALID và BLANK là hai trạng thái riêng.
- **Phase 1 không huấn luyện mô hình, không chạy OOF, không dùng Independent Test.** Bộ test không chạy hàm huấn luyện có cổng, baseline hay OOF trên dữ liệu của dự án; `test_wpd1_ballotcnn.py` tối ưu riêng module `BallotCNN` trên 5 ảnh tổng hợp (không ghi checkpoint), và chẩn đoán WP-D1 đã tối ưu module này trên tối đa 64 ảnh tổng hợp; `C45Classifier.fit` chạy trong test của thuật toán (`test_units.py`) và để dựng mô hình nhỏ cho test nạp mô hình (`test_model_provenance.py`), đều trên số ngẫu nhiên. Một số test mở cờ tạm trong bộ nhớ, với hàm giả hoặc dừng trước bước huấn luyện. Ba cờ phê duyệt trong `config.yaml` đều là `false`. Các chỉ số trong `README.md` và `docs/audit` có từ trước Phase 1, trên tập test đã bị xem nhiều lần, bằng dữ liệu phiên bản 2.0 và mã cũ hơn; chúng không phải bằng chứng nghiệm thu và không so sánh được với dữ liệu 3.0.
- **A-AC-05 (A-018):** các hàm huấn luyện và OOF công khai (`train_cnn`, `train_c45`, `train_baselines`, `oof_mark_probs`) và các hàm chọn cấu hình trong `decision.py` từ chối chạy khi thiếu một trong ba cờ. Hàm riêng (`_fit_mark_cnn`) và lớp `C45Classifier` không kiểm cờ. Trong `tests/test_training_gates.py`, **chỉ các ca từ chối của R1 và R3 chứng minh cổng chặn**; R2, R4, R5 và các test dùng hàm giả thì không. R5 là tìm tĩnh: không phát hiện một công tắc mới ngay trong cổng, hay một script khác mở cờ trong bộ nhớ. Tiêu chí còn **INCOMPLETE** và phải chạy lại trên RC. **Cấm gọi trực tiếp các hàm huấn luyện khi chưa có văn bản của PM.**
- `src/c45.py` là một **biến thể của C4.5, không phải C4.5 Release 8**; các điểm khác được ghi ở đầu file.
- Kiểm drift nay dùng độ chính xác out-of-fold trên Train, không dùng giá trị Observed Test (A-017). Trường `acceptance_feasible` đã bị bỏ khỏi `metrics.json` (#63); thư mục của các lượt chạy cũ vẫn còn trường này.
- **Chính sách kỹ thuật D-18 (WP-K). PM quyết định ngày 2026-12-26 cho dữ liệu giả lập; không phải kết luận pháp lý, không phải nghiệm thu mô hình; `config.yaml` mới có `selective_risk_max: 0.02`, còn `invalid_labels`, `nfr10_target`, `coverage_min` là null và các cờ đóng:** tập sàng lọc kỹ thuật `erased`, `wrong_mark`, `multi_mark` (`blank` báo riêng); NFR-10 là Invalid Interception Rate (máy phát hiện hoặc chuyển duyệt) ≥ 0.98, automatic recall chỉ báo; Coverage ≥ 0.72 (PM chọn, không có nguồn khác); selective risk ≤ 0.02 trên giá trị điểm; khi đạt đủ thì ưu tiên coverage, rồi risk thấp, rồi screening recall (khi không đạt, D-18b phương án B2, PM quyết định ngày 2026-12-26 cho dữ liệu giả lập: ít giới hạn bị trượt hơn, rồi không chuyển duyệt mọi phiếu, rồi screening recall chỉ tính đến 0.98, rồi selective risk thấp hơn chỉ tính đến 0.02, rồi coverage; báo cáo ghi rõ `KHÔNG ĐẠT` cho lựa chọn cuối, từng fold ngoài và ước lượng gộp, không ghi cho Observed Test; run vẫn hoàn tất và `predict.py` không hiển thị trạng thái này; khi recall 0.98 hoặc giới hạn risk chỉ đạt được bằng cách chuyển duyệt phần lớn phiếu, coverage được chọn có thể gần 0, vì recall và risk đứng trước coverage (B2); mới đo bằng xác suất tự đặt); estimand là chênh lệch macro-F1 mô hình lai trừ C4.5 thủ công trên OOF vòng ngoài, bootstrap theo nhóm, 2000 lần, seed 42, mức 0.95; CNN dấu chỉ báo ở mức ô. `business_status` vẫn `PENDING_REVIEW`, `legal_label` vẫn `LEGAL_UNRESOLVED`. Coverage 0.80 và 0.34 không được duyệt.

Nguồn: `modules/ballot-validation-ai/src/reason_codes.py`, `configs/config.yaml`, `docs/audit/phase1_status.md`.

## 9. Phát hiện P0 và P1 còn mở: rủi ro PM đã ký (WP-07)

Chưa phát hiện nào được đóng chính thức. Cột "Biện pháp" chỉ mô tả hiện trạng, không phải đề nghị đóng.

PM ký ngày 2026-12-26: gói WP-07 bản 2 (`WP-07_RISK_SIGNATURE_PACKAGE_R2.md`, SHA-256 `e3cc07aa19eccdd2a7906b1491f7213afd5543ad79a4aa40e373e6f54b3a5708`). Số mục ở cột cuối là số mục trong gói.

- **A:** chấp nhận phần rủi ro còn lại theo mục 2 của gói. **T:** vẫn phải xử lý tiếp, việc đã có trong kế hoạch.
- Điều kiện: chỉ dữ liệu giả lập. Không triển khai lên kênh Fabric nào. Chỉ có hiệu lực cho RC của Tuyến A.
- Hết hiệu lực khi một trong ba việc bắt đầu: dùng dữ liệu thật, triển khai Fabric, hoặc Tuyến B.
- Mã trong `main.py`, `predict.py`, `src/` hoặc `chaincode/` đổi sau `1ca5ea4` thì phải xem lại các mục liên quan. WP-H, WP-J, WP-K, WP-L, WP-P và WP-Q đổi `main.py`, `predict.py` và `src/` sau RC1: với bất kỳ ứng viên nào sau RC1, **mục 10, 13, 14 và 16 phải được xem lại**.
- Triển khai Fabric làm chữ ký hết hiệu lực, nên PM yêu cầu chỉ chạy đo trên Fabric sau khi chốt RC1. Chữ ký có hiệu lực cho ứng viên Tuyến A theo các điều kiện của gói, và hết hiệu lực khi bắt đầu triển khai Fabric, dùng dữ liệu thật hoặc sang Tuyến B; mã đổi thì phải xem lại các mục bị ảnh hưởng.
- **Ký lại 2027-01-02:** chữ ký cũ đã hết hiệu lực do một kênh thử dựng ngày 2026-12-31. PM ký lại chỉ cho lần triển khai Fabric ngày 2027-01-02, trên máy cá nhân, chỉ dữ liệu giả lập; chữ ký có sau khi triển khai ([hồ sơ](../evidence/fabric_2027-01-02/REPORT.md)). Chưa có ghi nhận đã xem lại mục 10, 13, 14, 16.
- **Ký thêm 2027-01-02:** PM ký trước khi chạy, chỉ cho lần gửi kết quả mô hình lên mạng thử đó, trên máy cá nhân, chỉ dữ liệu giả lập ([hồ sơ](../evidence/fabric_model_2027-01-02/REPORT.md)). Mục 10, 13, 14, 16 vẫn chưa có ghi nhận đã xem lại.
- Chữ ký không đóng phát hiện nào. Nó không nghiệm thu gói việc nào hay Phase 1. Nó không phải kết luận pháp lý.

**Theo quy tắc phát hành của gói kế hoạch (M02, mục 6), bản này chưa thể được ghi là sẵn sàng phát hành:** B-002 (P0) và A-003, A-004, A-005 còn mở; Q-04 và Q-06 mới chỉ tắt, chưa được chứng minh ở mức triển khai. Chấp nhận rủi ro ở cột cuối không tự gỡ quy tắc này. L-001 (PM, 2026-12-26): không chặn RC1 của Tuyến A, nhưng **chặn phát hành thật và dữ liệu thật**; vẫn mở (PD-03 = C so với Q-11) đến WP-17 hoặc quyết định mới.

| Phát hiện | Mức | Nội dung ngắn | Biện pháp hiện có | Chấp nhận rủi ro của PM |
|---|---|---|---|---|
| A-001 | P1 | Suy kết luận hợp lệ từ nhãn kỹ thuật | Phần MSR đã sửa ở A03, nghiệm thu mức unit; phần dự phòng (A-AC-03b) đã cài đặt ở WP-B, PM chưa nghiệm thu | A, chỉ dữ liệu giả lập (mục 10). PM ký 2026-12-26 `[Legal confirmation needed]` |
| A-002 | P1 | Thiếu khóa mà vẫn chạy | Đã sửa ở A01 | A (mục 11). PM ký 2026-12-26 |
| A-003, A-004, A-005 | P1 | Tên file, thứ tự và dữ liệu thô cho nối kết quả với ảnh | Đã sửa ở A02, mức mô hình giả. A-AC-02 còn INCOMPLETE | A-003: A (mục 12); A-004: A (mục 13); A-005: A, T (mục 14). PM ký 2026-12-26 |
| A-006 | P1 | Ảnh phiếu chứa danh tính cạnh lựa chọn | Chỉ dùng dữ liệu giả lập (PD-05). Chưa có xác nhận pháp lý | A, chỉ dữ liệu giả lập, không bao giờ cho dữ liệu thật (mục 15). PM ký 2026-12-26 `[Legal confirmation needed]` |
| A-009 | P1 | Nạp file mô hình không an toàn | Giảm nhẹ: mô hình C4.5 lưu dạng JSON và được kiểm cấu trúc khi đọc. `predict.py` đọc mỗi file mô hình và `thresholds.json` đúng một lần, so SHA-256 của chính các byte đó với manifest cùng lượt chạy rồi mới dùng; `thresholds.json` phải khai `threshold_source` là `OOF_TRAIN_ONLY`; file `.pt` nạp với `weights_only=True`. **Còn lại:** ai sửa được cả `manifest.json` thì vẫn qua được; `latest_run.txt` không được bảo vệ, nên có thể bị trỏ sang lượt chạy khác; checkpoint trong `results/cache` được dùng lại nếu khóa cache khớp, và người sửa được cả hai file cache thì qua được bước này (SHA-256 nội dung cache chỉ phát hiện file hỏng). File `.joblib` (pickle) cũ còn trong lịch sử ở `ffe6f73` (mục 3). Mức kiểm chứng: mô hình giả | A, T (mục 16). PM ký 2026-12-26 |
| B-001 | P1 | Một phiếu có nhiều cam kết | B01, chỉ khi hash ảnh khai báo giống nhau | A (mục 2). PM ký 2026-12-26 |
| B-002 | P0 | Đếm trùng một phiếu ở nhiều lô | B01: mỗi cam kết chỉ thuộc một tập (mức unit, stub giả). Đóng lô đang tắt nên chưa có lô nào để đếm. Cùng một phiếu khai hash ảnh khác nhau thì vẫn có thể có hai cam kết (xem B-001) | A, T (mục 1). PM ký 2026-12-26 |
| B-003, B-005 | P1 | Quan hệ tập và lô; nối thêm vào tập đang mở | B02 (mức unit, stub giả): tập đăng ký một lần, không nối thêm; lô là đoạn liền nhau, rời nhau của tập đã khóa. Đóng lô đang tắt; giới hạn Q3.22 (mục 6) | B-003: A, T (mục 3); B-005: A, T (mục 4). PM ký 2026-12-26 |
| B-006, B-007, B-026 | P1 | Một người thay thế tập, xác nhận tập rỗng, đóng lô không gắn với bản đã duyệt | Đã tắt ở chaincode (B03-FC). Không bảo đảm ở mức triển khai, mục 5 | B-006: A, T (mục 5); B-007: A, T (mục 6); B-026: A, T (mục 7). PM ký 2026-12-26 |
| B-009 | P1 | Không có nhật ký kiểm toán có kiểm soát | Không mở hàm đọc nhật ký nào (B04-FC); chức năng chưa có | A, T (mục 8). PM ký 2026-12-26 |
| B-015 | P1 | Kiểm soát truy cập chưa có bằng chứng trên Fabric | Không có | A (mục 9). PM ký 2026-12-26 |
| L-001 | P1 | Salt nằm trong private data của Org2 và Org3 | PD-03 = C, chỉ cho dữ liệu nghiên cứu và giả lập; PM xác nhận lại ngày 2026-12-24 và giữ L-001 là rủi ro riêng tư còn lại. Ngày 2026-12-26 PM quyết định: coi là đáp ứng Q-11 chỉ cho dữ liệu giả lập; PM đã ký chấp nhận rủi ro L-001 ngày 2026-12-26 (WP-07 mục 17). Xem lại trước dữ liệu thật `[Legal confirmation needed]` | A (mục 17). PM ký 2026-12-26 |
| C-001, C-002 | P0 | Deliverable B và tài liệu BA gốc | NOT STARTED | Ngoài Deliverable A |

Nguồn: sổ phát hiện M00 và ma trận truy vết M01 của gói v2.3.2 (kho lưu nội bộ); Sổ quyết định.

## 10. Lưu ý khi triển khai và lỗi tài liệu đã biết

- `main` không được đưa lên kênh nào nếu chưa có lệnh riêng của PM. Khi được phép: dùng **kênh mới**, chaincode `--sequence 1`. Không nâng cấp kênh có dữ liệu cũ.
- `modules/blockchain-ledger/network/deploy.sh` chưa từng được chạy kiểm chứng. Ví dụ `RecordBallot` sai cú pháp ở cuối script đã được thay bằng lời nhắc đọc README (#44).
- Ảnh chỉ được đọc qua một hàm (`read_gray` trong `src/preprocess.py`, #65): từ chối file hơn 20 MiB hoặc hơn 50 triệu pixel (giới hạn kỹ thuật, không phải quy tắc về phiếu), chỉ nhận PNG, JPEG, BMP, TIFF, không in đường dẫn. `predict.py` không còn đọc WebP, GIF, PGM, JPEG 2000. Từ WP-Q: TIFF có tổng dung lượng giá trị tag của IFD đầu lớn hơn 2 lần cỡ file, hoặc BigTIFF, bị từ chối; thông báo lỗi khi đọc manifest nêu số dòng, không in giá trị ô. Pipeline và `main.py` trên Windows: NOT RUN.
- **Đã sửa ở WP-Q:**
  - `main.py` thử hard link ở `results_dir` và `BALLOT_SECRETS_DIR`, kiểm thư mục ảnh và manifest không rỗng, trước khi vào sổ Observed Test và trước khi đọc dữ liệu.
  - Cache `dataset.npz` ghi qua file tạm rồi đổi tên; cache đọc không được thì dựng lại và in một dòng.
  - `predict.py`: một dòng cảnh báo khi run không đạt giới hạn D-18 (hoặc không ghi trạng thái), một dòng khi dùng ô mặc định; ảnh khác cỡ 1200 x 850 vẫn được xử lý nhưng luôn `PENDING_REVIEW` (chỉ siết định tuyến, không có nghĩa nghiệp vụ hay pháp lý).
  - `main.py`: dòng thời gian cho từng bước, ensemble và fold ngoài; lỗi không bắt được ghi loại lỗi và dòng mã vào `log.txt`, không ghi thông báo (A02); cảnh báo khi không đọc được commit Git; cột `n_strays` được kiểm ngay sau khi đọc dữ liệu.
  - Unit test và `run_msr.py`, `reconcile_ledger.py`, `plot_results.py` không còn cần `PYTHONUTF8=1`; job `windows-tests` bỏ biến này. `reconcile_ledger.py` kiểm tên report trước khi mở.
- **Windows, W-1 đến W-3: đã sửa ở WP-P.** Phần còn lại: với W-2 và report của `reconcile_ledger.py`, trên Windows còn một khoảng nhỏ giữa lúc kiểm tên và lúc mở file. Mã gọi trực tiếp hàm của thư viện không tự đặt encoding cho stdout.
- Bản clone trên Windows tạo trước WP-O không tự đổi sang LF (`git status` vẫn sạch): hãy clone lại.
- Trên Windows không có DejaVu, `dataset/generate_dataset.py` dùng Times New Roman, nên ảnh khác ảnh sinh bằng DejaVu, trừ khi chỉ `--font-dir` tới thư mục có font DejaVu.
- **`results_dir` và `BALLOT_SECRETS_DIR` phải nằm trên hệ thống file hỗ trợ hard link.** Từ WP-Q `main.py` thử trước khi chạy. Thư mục run và thư mục cha mới tạo có quyền riêng tư (0700). Tiến trình bị giết giữa link và unlink để lại file `*.tmp.*`; nếu file đó nằm trong thư mục run thì `export_shareable` từ chối run đó. NFS, mất điện: NOT RUN; pipeline trên Windows: NOT RUN, quyền 0700 không được kiểm trên Windows.
- `network/deploy_ccaas.sh` (CCaaS) và client đo, kịch bản lỗi trong `benchmark/`: đã chạy trên mạng Fabric cục bộ ngày 2027-01-02 ([hồ sơ](../evidence/fabric_2027-01-02/REPORT.md)). Kết nối peer–chaincode không TLS, chỉ cho dữ liệu tổng hợp. `addOrg3.sh` phải chạy bên trong thư mục `addOrg3/`. Chỉ cấu hình Raft; không khẳng định BFT hay PBFT.
- `dataset/generate_dataset.py` (phiên bản 4.0) từ chối thư mục `data/` đã có nội dung. Dữ liệu 4.0 không so sánh được với 3.0 và 2.0.
- `dataset/generate_valid.py`: seed mặc định 1042, từ chối thư mục đích không rỗng, `samples.jsonl` ghi `image_sha256` của từng ảnh.
- Kho không theo dõi file tạm nào trong `demo/`, `tools/` hay `scripts/`; `tools/evidence/` là công cụ của I02.
- Các tuyên bố PASS cũ trong `README.md`, `docs/stride.md` và `docs/audit` được đính chính ngày 2026-12-23 (D-008, B-021).
- Lệnh Docker (từ WP-Q: một chỗ, [README gốc](../../README.md) mục 3; volume có tên cho `/electoral-local`, `data/` mount chỉ đọc, hai biến truyền theo tên) **chưa từng được chạy**. Image chỉ chạy CPU, không có `git` nên run không ghi commit, không chứa `data/`. Pipeline đang khóa nên lệnh hiện không tạo ra kết quả nào.
- File mô hình của các lượt chạy cũ (`.joblib`) không đọc được nữa.

### Chuỗi cung ứng (A-020, A-021, D-004 đến D-006)

**Đã khóa:** CI và `Dockerfile` gốc cài các gói Python từ `requirements.lock` (phiên bản và SHA-256, 24 gói), còn torch `2.16.0+cpu` cài riêng từ `requirements-torch.lock` (có hash SHA-256, cho Python 3.11 trên Linux x86-64 và Windows x86-64). Mọi dòng `FROM` của hai `Dockerfile` ghim base image theo digest (đọc ngày 2026-12-27). Các GitHub Action được ghim theo commit, quyền của token CI là chỉ đọc. Hai image khai user 10001. `.dockerignore` và `.gitignore` có thêm mẫu loại file bí mật. `Dockerfile` gốc (WP-F) có hai giai đoạn và chỉ chép file chạy cùng `dataset/`; `.dockerignore` gốc loại dữ liệu, mô hình, khóa và Git.

**Còn mở** (A-AC-16 vì vậy **INCOMPLETE**):
1. Hash của torch đã ghim (2026-12-27): bản CPU trong CI và `Dockerfile` gốc. Giới hạn: chỉ kiểm bằng `pip download` trên hai wheel đã tải, chưa chạy lệnh cài từ chỉ mục; lệnh cài torch cho GPU trong README không ghim hash.
2. Digest của `python:3.11-slim`, `golang:1.21-alpine`, `alpine:3.19` đã ghim (2026-12-27), nhưng `docker build` của `Dockerfile` gốc **NOT RUN** (image chaincode đã build ngày 2027-01-02). Image ghim digest không còn tự nhận bản vá bảo mật của base image; phải thay digest có chủ ý ([cách thay](../audit/supply_chain_pins_pending.md)).
3. Kiểm lỗ hổng của các module Go: **NOT RUN**.
4. Go 1.21 hết được hỗ trợ từ 2024-08-13 (theo endoflife.date, đọc 2026-12-26; `go.dev` không truy cập được); CI dùng đúng 1.21.0. Go 1.24 cũng đã hết hỗ trợ (2026-02-10), nên WP-F không đề xuất chuyển sang 1.24; `go.mod` không đổi.
5. Pillow 13.0.0 có GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940), lúc rà chưa có bản sửa; mã trong kho không gọi `ImageMath`.
6. Chưa khóa: bản vá của Python 3.11, pip, setuptools, gói apt `fonts-dejavu-core`, nhãn `ubuntu-latest`. `requirements.txt` chỉ có cận dưới, nên cài tại chỗ bằng file này không bị khóa.
7. Image của `Dockerfile` gốc chưa dựng; image chaincode đã dựng và chạy ngày 2027-01-02. Workflow mới đã chạy đạt trên pull request #50 (lúc viết bản rà soát thì chưa chạy).
8. Container: xem lưu ý về user 10001 và dữ liệu ở trên; phải giải quyết và kiểm trên image thật trước một lượt chạy được phê duyệt trong container.
9. Thư mục chaincode có `.dockerignore` riêng (#70), loại khóa, chứng chỉ, `.env`, ví, vật liệu MSP, file nén, `vendor`. File bí mật mang tên khác (ví dụ `id_rsa`, `prod.env`) không bị loại. Mới kiểm mẫu bằng test; image chaincode đã build ngày 2027-01-02 nhưng chưa kiểm nội dung image. `.dockerignore` gốc cũng vậy: trong `src/`, file chưa được Git theo dõi tên như `id_rsa`, `prod.env` hay `x.pkl` vẫn vào image.

Chi tiết: [`docs/audit/dependency_review_2026-12-24.md`](../audit/dependency_review_2026-12-24.md).

Nguồn: README sổ cái; `modules/blockchain-ledger/network/deploy.sh`; `configs/config.yaml`; Sổ quyết định.

## 11. Checksum

[`SHA256SUMS`](SHA256SUMS) ghi SHA-256 của mã nguồn, dữ liệu kiểm thử, hợp đồng dữ liệu, bằng chứng I02 và chính tài liệu này. Không gồm: `README.md` ở gốc, `docs/audit`, `docs/design`, `docs/phase1`, `docs/stride.md`, file HTML ở gốc kho, `.gitignore`, `.dockerignore` và chính `SHA256SUMS`. Checksum không phải chữ ký: người sửa được kho cũng sửa được danh sách này. Tạo lại trên RC, từ gốc kho:

```bash
git ls-files -z -- .github Dockerfile dataset docs/contracts docs/evidence docs/release/RELEASE_NOTES.md modules testdata tools \
  | xargs -0 sha256sum > docs/release/SHA256SUMS
```

Tạo lại trên Linux hoặc WSL2 (trên Git Bash, kết quả chưa được kiểm).

Kiểm tra: `sha256sum --quiet -c docs/release/SHA256SUMS`. Không in gì là khớp.

Job `unit-tests` của CI chạy lại lệnh tạo ở trên rồi `git diff --exit-code docs/release/SHA256SUMS`, nên bắt được cả file thiếu trong danh sách, mục cũ và hash sai (`-c` chỉ kiểm các file đã liệt kê).

## 12. Việc còn lại trước khi phát hành

1. Đã xong: PM ký 17 mục rủi ro ngày 2026-12-26 (WP-07, mục 9).
2. PM quyết định cách xử lý các phát hiện đang chặn phát hành (mục 9). `[CẦN PM XÁC NHẬN]`
3. PD-32 và LB-OPEN. `[Legal confirmation needed]`
4. Đã xong cho RC1: chạy CI và I02, kiểm T-DOC-01, T-DOC-02, T-SEC-08 và checksum trên commit được gắn tag (mục 1).
5. Quyết định về A-AC-02 điểm (6). Từ WP-B chi tiết từng phiếu chỉ in khi có cờ `--synthetic-debug-console`; PM quyết định điểm này đạt hay chưa. `[CẦN PM XÁC NHẬN]`
6. B02: thiết kế đã được duyệt, PD-02 cho B02 đã cấp và đã dùng (#55, #56). B03 và B04 ngoài phạm vi Tuyến A (mục 5). Các câu sau vẫn mở cho lần làm sau, trước khi nối vào chaincode (WP-E1 mới có hàm thuần): trả lời câu 3.2 (mã người duy nhất do tổ chức cấp chứng thư cấp), 3.4 (danh sách cố định các mã lý do khi thay thế một tập), 3.5 (ánh xạ vai trò `model_registrar`), 3.17 (danh sách nối `setID` với đơn vị kiểm phiếu); phê duyệt bản sửa mới của thiết kế; cấp PD-02. `[CẦN PM XÁC NHẬN]`
7. Câu 11 (nâng phiên bản Go) còn mở `[CẦN PM XÁC NHẬN]`. Câu 12 đã quyết: bỏ `acceptance_feasible` (#63).
8. Đóng các điểm mở của chuỗi cung ứng (mục 10).
9. Máy chạy Fabric: từ 2027-01-02 có mạng thử trên máy cá nhân của PM; các test Fabric của I02 vẫn NOT RUN.

**RC1 đã được gắn tag** (mục 1). Ứng viên sau cần xem lại các mục rủi ro mà mã đổi đụng tới.

**Thứ tự:** sau khi PM ký danh sách rủi ro (WP-07) mới đến I04: tạo bản ứng viên phát hành ghi rõ "not release-ready"; chỉ gắn tag khi PM có văn bản cho đúng commit đó.
