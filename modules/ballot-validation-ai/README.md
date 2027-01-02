# Ballot Validation AI — Phase 1

Module nghiên cứu phân loại phiếu bầu bằng CNN phát hiện dấu theo ô + C4.5,
kèm đánh giá selective classification và hash-chain cục bộ.
`main.py` đã nối phép chọn nested group-aware OOF. Một lượt đầy đủ trên dữ liệu giả lập (2026-12-27) hoàn tất và
**KHÔNG ĐẠT coverage**: [hồ sơ lượt chạy](../../docs/evidence/RUN_BD03_2026-12-27.md). Các lượt đến
2026-12-29 dùng thiết kế cũ (mạng đọc ô chỉ báo có dấu hay không) và đều **KHÔNG ĐẠT**. Lượt 2026-12-30 (mạng ba lớp,
thêm luật nét lấn ra ngoài ô, chưa có luật ảnh mờ và nhiễu) **ĐẠT** ba giới hạn kỹ thuật D-18 ở fold ngoài: [hồ sơ](../../docs/evidence/RUN_2026-12-30.md).
Mô hình đóng băng của lượt đó cũng ĐẠT trong một lần kiểm trên bộ giả lập mới: [kết quả](../../docs/evidence/frozen_test_2026-12-30/RESULT.md).
Lượt mới nhất, 2027-01-02, thêm luật chuyển duyệt ảnh mờ và nhiễu và vẫn **ĐẠT** ở fold ngoài: [hồ sơ](../../docs/evidence/RUN_2027-01-02.md).
Mô hình đóng băng có luật này cũng **ĐẠT** trong một lần kiểm trên một bộ giả lập mới khác: [kết quả](../../docs/evidence/frozen_test_2027-01-02/RESULT.md).
Tất cả chỉ trên dữ liệu giả lập, không phải nghiệm thu.

> **Trạng thái:** đã có Phase 1 safeguards; ba cờ huấn luyện đã mở trên `main` (mục 4),
> nên `predict.py` chỉ chạy được khi đã có một run hoàn tất trong `results_dir` (mục 5). Đây là demo nghiên cứu trên dữ liệu giả lập; không phải hệ thống kiểm phiếu
> đã được nghiệm thu. Observed Test đã được sử dụng trong quá trình phát triển,
> chỉ được báo cáo mô tả, không dùng để chọn mô hình/ngưỡng hoặc nghiệm thu.
> Independent Test acceptance đang BLOCKED.

## 1. Thành phần

- src/preprocess.py: tiền xử lý ảnh, group-aware Train/Validation split và
  kiểm tra group leakage giữa Train/Validation/Test. Nhãn từng ô (trống, phiếu bầu, nét gạch) lấy từ
  `metadata/samples.jsonl` của bộ dữ liệu (cạnh thư mục `labels/`); thiếu file này thì không huấn luyện được.
- src/feature_c45.py, src/c45.py: đặc trưng cấu trúc và bộ phân loại C4.5.
- src/train_cnn.py: CNN đọc từng ô, trả xác suất ba lớp (trống, phiếu bầu, nét gạch), và CNN toàn ảnh đối chứng.
  C4.5 của mô hình lai nhận 14 cột: 8 đặc trưng cấu trúc và 6 cột từ xác suất của mạng.
- src/stray_rule.py: luật xử lý ảnh phát hiện dấu ngoài ô, chỉ làm cờ PENDING_REVIEW. Không huấn luyện, không chọn ngưỡng.
  Luật thứ hai: phiếu đọc là valid mà có mảnh mực từ 30 px với ít nhất 5% nằm ngoài ô cũng vào PENDING_REVIEW (hai số này
  chọn trên dữ liệu giả lập phát triển, chưa được phê duyệt).
  Luật cần bản vẽ thẻ của bộ sinh, nên máy chạy `main.py` phải có đúng font đã dùng để sinh dữ liệu; [thiết kế](../../docs/design/stray_flag_fix.md).
- src/quality_rule.py: ảnh có quá nhiều hạt nhỏ hoặc quá mờ thì vào PENDING_REVIEW; không đổi nhãn. Hai ngưỡng ở mục `quality`
  của `configs/config.yaml` chọn trên dữ liệu giả lập, chưa được phê duyệt. `predict.py` dùng ngưỡng ghi trong run và từ chối
  run chưa có chúng.
- src/decision.py: confidence, PENDING_REVIEW, các chỉ số selective và nested group-aware OOF
  (`nested_group_oof` để ước lượng quy trình chọn, `select_final` để chọn cấu hình dùng thật).
- src/ablation.py: báo cáo so sánh các bộ phân loại trên mảng dự đoán có sẵn (`python src/ablation.py
  input.npz thư_mục_ngoài_git`); không huấn luyện, không đọc ảnh, không ghi đè.
- src/evaluate.py: báo cáo phân lớp, cận trên Clopper–Pearson, Invalid → Valid Auto.
- src/manifest.py: thư mục run bất biến, manifest, sổ đăng ký Test.
- src/cache.py: cache xác suất CNN theo checksum dữ liệu, cấu hình, checkpoint,
  seed, folds và schema; ghi cache atomic.
- src/hashchain.py, src/merkle.py: hash-chain cục bộ và Merkle batch.
- tools/paper/plot_results.py (ở gốc kho): vẽ hình từ `report.json` của `ablation.py`, từ `cnn_history.json` và từ
  file JSON của client đo. Cần `tools/paper/requirements.txt` (matplotlib). Không huấn luyện, không đọc ảnh.
- tests/: unit tests không cần sinh dataset hoặc huấn luyện mô hình.

File mà một lượt chạy `main.py` được phê duyệt sẽ ghi thêm trong thư mục run:

| File | Nội dung |
|---|---|
| `ablation_outer_oof.npz` | Nhãn và dự đoán của các fold ngoài trên Train (mô hình lai, C4.5 đặc trưng thủ công) |
| `ablation_observed_test.npz` | Nhãn và dự đoán trên Observed Test, chỉ mô tả |
| `cnn_history.json` | Mỗi epoch của `BallotCNN`: loss Train, accuracy Validation, tỷ lệ đơn vị không hoạt động |

Trong `metrics.json`, `nested_outer_estimate` là ước lượng của **quy trình chọn**, không phải của mô hình triển khai.
`final_selection_used_for_selection_not_an_estimate`, `invalid_to_valid_oof` và các dòng của `oof_predictions.csv` thuộc
lượt đã dùng để chọn, không phải ước lượng (`oof_predictions.csv` không có cột ghi điều này).

## 2. Quy ước đánh giá

- Automatic Invalid Recall: chỉ tính phiếu INVALID được tự động kết luận không hợp lệ.
- Invalid Referral Rate: phần INVALID được chuyển PENDING_REVIEW.
- Invalid Interception Rate: gồm tự động phát hiện và chuyển xác minh; không được
  gọi là automatic recall.
- INVALID ở đây là **tập sàng lọc kỹ thuật** để tính chỉ số, không phải phân loại pháp lý: `business_status` vẫn
  `PENDING_REVIEW`, `legal_label` vẫn `LEGAL_UNRESOLVED`. Không suy diễn blank là INVALID hoặc PENDING_REVIEW.

Chính sách kỹ thuật D-18, **PM quyết định ngày 2026-12-26 cho dữ liệu giả lập; không phải kết luận pháp lý, không phải
nghiệm thu mô hình**. Từ 2026-12-27 (PR #95) `configs/config.yaml` trên `main` điền đủ bốn giá trị dưới đây và mở ba cờ.

| Mục | Giá trị |
|---|---|
| Tập INVALID (`invalid_labels`) | `erased`, `wrong_mark`, `multi_mark` (chỉ số 2, 3, 4). `blank` báo riêng |
| NFR-10 (`nfr10_target`) | Invalid Interception Rate (screening recall) ≥ 0.98. Automatic Invalid Recall luôn báo bên cạnh, không có mục tiêu |
| `coverage_min` | 0.72 (PM chọn; không có nguồn nào khác) |
| `selective_risk_max` | 0.02, trên giá trị điểm |
| Thứ tự khi đạt đủ ba ràng buộc | coverage cao nhất, rồi selective risk thấp hơn, rồi screening recall cao hơn |
| Thứ tự khi không đạt (D-18b, B2; PM quyết định ngày 2026-12-26 cho dữ liệu giả lập) | ít giới hạn bị trượt hơn; rồi không "chuyển duyệt mọi phiếu"; rồi screening recall, chỉ tính đến 0.98; rồi selective risk thấp hơn, chỉ tính đến 0.02 (bằng hoặc dưới ngưỡng là như nhau); rồi coverage cao hơn; hòa hết thì giữ cấu hình đầu tiên của lưới |
| Estimand | Chênh lệch macro-F1 mô hình lai trừ C4.5 thủ công trên OOF vòng ngoài của Train, ghép cặp, bootstrap theo nhóm: 2000 lần rút, seed 42, mức 0.95. Không có estimand Clopper–Pearson |
| CNN dấu | Chỉ báo ở mức ô (accuracy, precision, recall của "có dấu", tức 1 − xác suất trống, tại 0.5). Không quy đổi ra 5 nhãn |

- Coverage 0.80 và 0.34 vẫn **không** được phê duyệt.
- Trượt giới hạn không làm run dừng: `thresholds.json` vẫn được ghi. `metrics.json` ghi `limits` (đạt hay `KHÔNG ĐẠT`,
  và giới hạn nào) cho lựa chọn cuối, từng fold ngoài và ước lượng gộp; màn hình in ba dòng `[D-18]`. Observed Test
  không có trạng thái này. **`predict.py` không hiển thị trạng thái này**: người dùng ngưỡng phải tự đọc `metrics.json`.
- Khi recall 0.98 hoặc giới hạn risk chỉ đạt được bằng cách chuyển duyệt phần lớn phiếu, coverage được chọn có thể gần
  0, vì recall và risk đứng trước coverage (B2). Mới đo bằng xác suất tự đặt, không phải bằng mô hình.
- Ba ràng buộc được so trên tỉ số chưa làm tròn (tính lại từ số đếm trong báo cáo); số ghi ra vẫn làm tròn 4 chữ số.
- Lệnh mặc định `python src/ablation.py <run>/ablation_outer_oof.npz <thư_mục>` cho đúng estimand trên. Báo cáo còn có
  accuracy, recall và chỉ số selective; chúng không phải estimand đã chốt.
- `metrics.json` có thêm: `blank_outer_oof`, `blank_final_selection_oof` (dùng để chọn), `blank_observed_test`,
  `invalid_to_valid_outer_oof` (cận Clopper–Pearson giả định các dòng độc lập), `mark_cnn_box_train_oof`,
  `mark_cnn_box_observed_test`, `mark_cnn_box_type_accuracy_train_oof`, `mark_cnn_box_type_accuracy_observed_test`
  (đúng loại ô: trống, phiếu bầu, nét gạch).
- Mọi mẫu số bằng 0 phải được báo cáo là undefined, không thay bằng 1 hoặc 0.
- Ngoài estimand ở bảng trên, CI theo group chưa được chốt; không tự tạo khoảng tin cậy khi chưa có
  phê duyệt phương pháp.

## 3. Unit tests

Từ thư mục module:

    python -m unittest discover -s tests -v

Bộ test kiểm tra logic split, group leakage, metric, policy gate, cache, manifest và nối dây
main.py → predict.py (huấn luyện/OOF là hàm giả). Riêng `test_wpd1_ballotcnn.py` tối ưu module `BallotCNN`
trên 5 ảnh tổng hợp, không gọi hàm có cổng và không ghi checkpoint.
Workflow GitHub Actions cài `requirements.lock` cùng torch bản CPU và chạy lệnh này trên pull request
và khi đẩy vào `main`.

## 4. Điều kiện để chạy pipeline huấn luyện

**Trên `main`, `python main.py` huấn luyện thật; mỗi lần chạy cần văn bản PM cho phép.** Ngày 2026-12-27 PM thu hồi quyết định giữ ba cờ `false` trên
`main`; PR #95 điền chính sách D-18 (mục 2) và mở `acceptance_policy_approved`, `oof_selection_authorized`,
`nested_oof_selection_implemented`. Cổng chặn vẫn còn trong mã: đóng một trong ba cờ thì `main.py` dừng với
`PolicyNotApprovedError` trước khi đọc dữ liệu. Không dùng Coverage 0.80/0.34. Flat OOF grid search (`grid_search`)
vẫn từ chối chạy.

Kết quả của mọi lượt là đánh giá kỹ thuật trên dữ liệu giả lập, không phải nghiệm thu mô hình. Mỗi lượt đọc
Observed Test thêm một lần: không chạy nhiều lượt rồi chọn lượt đẹp nhất. Module không tự động sinh hoặc thay đổi dataset.

Invalid → Valid Auto trong metrics.json là `BLOCKED_POLICY_NOT_APPROVED` khi chưa có nhãn INVALID;
khi có, nhãn đối chiếu vẫn là nhãn hình thái, không phải `legal_label`.

### Thứ tự của một lượt chạy

1. Trước khi chạy: cổng CUDA đạt nếu chạy trên GPU; đủ dữ liệu giả lập phiên bản 4.0, gồm cả `metadata/samples.jsonl`.
2. Người vận hành chuẩn bị dữ liệu giả lập, khóa và các thư mục ở mục 5.
3. `python main.py`: đăng ký lượt đọc Observed Test; cờ dấu ngoài ô của Train; baseline, C4.5 thủ công, `BallotCNN`; ensemble cuối
   MarkCNN; 5 fold ngoài, mỗi fold huấn luyện lại MarkCNN trên phần Train của fold;
   `select_final`; sau đó mới tính cờ của Test, đọc nhãn Test và ghi run.
4. Với mỗi file `ablation_*.npz`: `python src/ablation.py <run>/<file>.npz <thư_mục_mới_ngoài_git>`.
5. Từ gốc kho: `pip install -r tools/paper/requirements.txt`, rồi
   `python tools/paper/plot_results.py report <thư_mục>/report.json --out <thư_mục_mới>` và
   `python tools/paper/plot_results.py history <run>/cnn_history.json --out <thư_mục_mới>`.

### Số lần huấn luyện và thời gian

- Đếm theo mã, khi cache trống: **31 lượt huấn luyện mạng nơ-ron**. `BallotCNN` 1. MarkCNN 30: 5 fold của ensemble cuối
  và 5 fold ngoài × 5 fold trong. Chưa tính các lần `fit` C4.5.
- Cache chỉ giữ ensemble MarkCNN cuối. Fold ngoài không có cache, nên run bị ngắt rồi chạy lại vẫn phải huấn luyện 25
  MarkCNN và 1 `BallotCNN` (nếu cache đã có), và ghi thêm một lượt đọc Observed Test vào sổ.
- **Trước lượt chạy thật trên máy GPU**, cổng CUDA phải đạt
  (chạy trong `modules/ballot-validation-ai`, không huấn luyện gì):
  `python -m unittest tests.cuda_gate -v`
  File này **không thuộc bộ test của CI**. Không có CUDA thì lệnh kết thúc bằng FAILED (mã thoát khác 0).
  Trong chế độ tất định của `main.py`, cổng chạy một lượt forward/backward của `BallotCNN` và MarkCNN (có `augment`) và
  huấn luyện MarkCNN với Adam giả; riêng MarkCNN còn so CPU với GPU (xác suất, sai lệch tuyệt đối 1e-5; gradient, 1e-3
  tương đối và 1e-5 tuyệt đối) và so hai lần chạy GPU. Dung sai là đề xuất: nếu trượt với khoảng cách
  nhỏ thì phải **đo lại và giải thích**, không lặng lẽ nới dung sai. `src/train_cnn.py` tắt TF32 (PyTorch mặc định bật cho
  tích chập), để GPU tính đủ float32 như CPU. Đo ngày 2026-12-28 trên RTX 4050 Laptop (WSL2, driver 576.80) với torch
  `2.13.0+cu129` (bản thay thế, không phải bản ghim): trước khi tắt TF32 cổng đạt 5/6, sau khi tắt đạt 6/6, dung sai không
  đổi. Hai số đó đo với StrayNet. Sau khi StrayNet được thay,
  cổng (nay so CPU với GPU trên MarkCNN) đạt 6/6 ngày 2026-12-29, cùng máy và cùng torch. Với `torch==2.16.0` bản ghim (`+cu132`): **NOT RUN**, driver phải từ 580 trở lên.
- CPU và GPU **không cho trọng số giống hệt từng bit** sau huấn luyện: một lượt chạy phải ở trên một thiết bị từ đầu đến
  cuối. Khóa cache của ensemble chứa `cpu` hoặc `cuda`: cache của lượt chạy CPU không được dùng trong lượt chạy
  CUDA và ngược lại. Khóa **không** chứa loại GPU hay phiên bản CUDA/torch.
- Đã đo: một lần `_search_grid` với lưới mặc định trên 1750 dòng mất 111 giây, `oof_c45` là hàm giả (numpy, không
  `fit`); người rà soát độc lập đo một `select_tau` mất 1,1 đến 1,5 giây, lần đo của người cài đặt ứng với 0,58 giây.
  Phép chọn gồm 6 lần (5 fold ngoài và 1 lần cuối).
- Lượt 2026-12-28 (RTX 4050 Laptop, còn StrayNet) mất 4 giờ 59 phút, phần lớn là huấn luyện StrayNet. Lượt
  2026-12-29 (mã `13f0adc`, không còn StrayNet) mất 23 phút trên cùng máy; lượt 2026-12-30 (mã `1f3cc81`) mất 25 phút 30 giây.

## 5. Khóa, đường dẫn và file nội bộ

Trước khi đọc dữ liệu, `main.py` kiểm tra các điều kiện sau và dừng nếu thiếu một điều kiện:

| Cấu hình | Yêu cầu |
|---|---|
| Biến môi trường `BALLOT_SALT_KEY` | Khóa Fernet do người vận hành cấp. Không có khóa dự phòng. Không ghi khóa vào file, log hoặc repo |
| `data.origin` trong `configs/config.yaml` | Đúng giá trị `SYNTHETIC_RESEARCH_ONLY`. Thiếu hoặc khác thì dừng. Đây chỉ là lời khai, chương trình không tự kiểm được: cấm dùng ảnh phiếu thật |
| Biến môi trường `BALLOT_SECRETS_DIR` | Thư mục ngoài git work tree, quyền 0700; được tạo nếu chưa có |
| `results_dir`, `data.processed_npz` trong `configs/config.yaml` | Ngoài git work tree. Mặc định: `electoral-local/`, cạnh thư mục repo |

- `results_dir`, thư mục chứa `processed_npz` và `BALLOT_SECRETS_DIR`: nếu đã có mà nhóm hoặc người khác truy cập
  được thì bị từ chối. Người vận hành tự chạy `chmod 700`. Khi chuyển file cũ vào đây, chạy thêm `chmod 600` cho file.
- Trên Linux và macOS, `main.py` tạo file với quyền 0600, artifact đã khóa là 0400, thư mục là 0700. Windows không
  áp dụng các quyền này. `predict.py` cũng tạo ảnh trong `annotated/` và file `--csv` với quyền 0600.
- `predict.py` từ chối `--csv` và `annotated/` nằm trong git work tree. Đích `--csv` đã tồn tại thì bị từ chối trước khi
  nạp mô hình, file cũ được giữ nguyên. Thư mục `annotated/` do bản cũ tạo cần `chmod 700`.
- File tạm của `main.py` nằm trong thư mục của run và bị xóa khi run kết thúc.
- Kho mở cam kết (`<run_id>/ballot_salts_SECRET_LOCAL_ONLY.enc`) và bản ghi khóa của nó (`keys/<run_id>.dek.json`) không
  bao giờ bị ghi đè. `manifest.json` chỉ ghi SHA-256 của kho. Sao lưu hai file này ở hai nơi khác nhau.
  `BALLOT_SECRETS_DIR` phải nằm trên hệ thống file hỗ trợ hard link; nếu không, run dừng ở bước ghi các file này.
- `results_dir` cũng cần hard link. `main.py` thử cả hai thư mục trước khi vào sổ Observed Test và trước khi đọc dữ liệu.
  Giới hạn: [release notes](../../docs/release/RELEASE_NOTES.md) mục 10.
- Nhật ký mở kho, đổi khóa và hủy nằm trong `BALLOT_SECRETS_DIR/custodian_log/`.
- Kết quả cũ trong `results/` không được tự chuyển. Bản mã salt nằm trong repo phải được đưa ra ngoài trước khi giải mã.
- Nếu tìm thấy file `*.key_PROPOSED_FALLBACK_NOT_KMS`: báo PM, không dùng và không tự xóa.
- Thời hạn lưu, sao lưu và cách hủy các file này chưa được quy định `[Legal confirmation needed]` (PD-32).
  Trước khi có quyết định: chỉ dùng dữ liệu giả lập, không sao chép ra nơi khác, không tự xóa.

### Lệnh cho một lượt chạy

Cài thư viện theo bước 2 của [README gốc](../../README.md). Chạy từ thư mục gốc kho, trong môi trường đã kích hoạt.
Trên Google Colab (NOT RUN): mục [Chạy trên Google Colab](../../README.md#chạy-trên-google-colab) của README gốc.

Tạo khóa **một lần**. Khóa nằm trong file 0600 ngoài Git (hoặc trong trình quản lý mật khẩu của người vận hành); lịch sử
shell chỉ ghi lệnh, không ghi khóa. `set -C` không cho ghi đè khóa đã có.

```bash
mkdir -p -m 700 "$HOME/ballot-key"
(set -C; umask 077; python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())' > "$HOME/ballot-key/salt.key")
```

Nếu lệnh tạo khóa báo lỗi (ví dụ thiếu `cryptography`), một file `salt.key` rỗng còn lại và `set -C` từ chối lần chạy lại: xóa file rỗng đó trước.
Mất file khóa thì không mở được kho của các lượt đã chạy: sao lưu ở nơi an toàn, không đặt cùng kho.

Đặt hai biến, sinh dữ liệu đúng chỗ `config.yaml` đọc (`data/` trong module), rồi chạy:

```bash
export BALLOT_SALT_KEY="$(cat "$HOME/ballot-key/salt.key")"
export BALLOT_SECRETS_DIR="$HOME/ballot-secrets"
python dataset/generate_dataset.py --out modules/ballot-validation-ai
cd modules/ballot-validation-ai
python main.py          # huấn luyện thật, cần văn bản PM cho phép
```

Bộ sinh từ chối nếu `data/` đã có dữ liệu; khi đó bỏ dòng sinh. `main.py` in thời gian của từng bước, từng ensemble và
từng fold ngoài; nếu lỗi, `log.txt` của run ghi loại lỗi và các dòng mã (không ghi thông báo lỗi; thông báo ở màn hình).
Suy luận trên ảnh do bộ sinh tạo ra phải kèm `--layout`:

```bash
python predict.py data/raw --layout data/labels/boxes.json
```

Ảnh khác cỡ 1200 x 850 được co giãn và luôn chuyển `PENDING_REVIEW`.

## 6. Quyền riêng tư của kết quả (A02)

Kết quả mang nhãn "đánh giá kỹ thuật trên dữ liệu giả lập". Riêng `fabric_batch.json` không có, vì hợp đồng dữ liệu cấm
trường ngoài danh sách; nhãn của nó nằm trong `manifest.json` và `export_manifest.json`.

`predict.py` cũng cần `data.origin: SYNTHETIC_RESEARCH_ONLY` (mục 5). Đây là lời khai: chương trình không tự nhận ra ảnh
phiếu thật.

- Không file kết quả nào có tên file ảnh. Mỗi file theo từng phiếu có thứ tự ngẫu nhiên riêng, nên không ghép được theo
  số dòng. Muốn biết kết quả của một ảnh thì chạy `predict.py` cho riêng ảnh đó, kèm `--csv` hoặc
  `--synthetic-debug-console`.
- `predict.py` chỉ lưu ảnh đánh dấu khi có `--annotate`, với tên ngẫu nhiên. Ảnh này là dữ liệu mật.
- Màn hình của `predict.py` chỉ có số ảnh đã xử lý, số ảnh không đọc được, các trạng thái cố định `PENDING_REVIEW` và
  `LEGAL_UNRESOLVED`, nhãn đánh giá, chỗ xem chi tiết và tên ngẫu nhiên của ảnh đánh dấu. Không có nhãn, độ tin cậy,
  lý do, số ô có dấu hay tổng theo nhãn. Chi tiết từng phiếu nằm trong file `--csv` và ảnh `--annotate`.
  `--synthetic-debug-console` in nhãn, độ tin cậy, lý do và **số** ô có dấu của từng phiếu (không nêu ô nào; với 0 hoặc
  5 ô thì con số đã cho biết hết); các dòng này có thể nằm lại trong nhật ký terminal. Cờ này chỉ chạy khi
  `data.origin` đúng là `SYNTHETIC_RESEARCH_ONLY`. Trước khi dùng dữ liệu thật vẫn cần xác nhận pháp lý của PD-05.
- Chỉ chia sẻ kết quả qua bước xuất. Lệnh tạo thư mục mới, chỉ có `fabric_batch.json` và `export_manifest.json`:

```bash
python src/privacy.py <results_dir>/runs/<run_id> <thư_mục_mới>
```

Giới hạn:

- Thứ tự ngẫu nhiên **không** chứng minh bí mật lá phiếu.
- Người giữ ảnh gốc hoặc ảnh đánh dấu, thành viên private data (Org2, Org3) và người vận hành nằm ngoài phạm vi bảo vệ.
- Thành viên kênh thấy cặp pseudoID và commitment, thứ tự giao dịch và số phiếu của lô. Chưa có lớp gửi giao dịch, nên
  quy tắc gửi theo thứ tự commitment chưa kiểm được từ đầu đến cuối.
- `cache/*.npz` và `dataset.npz` giữ thứ tự đầu vào; chỉ quyền truy cập bảo vệ chúng. Mô hình có thể lộ dữ liệu huấn luyện.
- Chưa xuất file chỉ số nào: cần ngưỡng ô nhỏ của PD-32 `[Legal confirmation needed]`.
- Mở một phiếu chỉ áp dụng cho dữ liệu giả lập. Căn cứ pháp lý cho phiếu thật chưa có `[Legal confirmation needed]`.

## 7. Ngoài phạm vi Phase 1

Triển khai Fabric, PBFT/SmartBFT, backend, web app, dữ liệu scan thật, MLOps đầy đủ
và Independent Test governance không được tuyên bố hoàn thành bởi các thay đổi
Phase 1 này.

Chi tiết: docs/audit/phase1_status.md.
