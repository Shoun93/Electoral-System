# Electoral System

Hệ thống kiểm phiếu bầu cử có trí tuệ nhân tạo, kết hợp sổ cái blockchain (Hyperledger Fabric) để lưu kết quả có thể kiểm chứng.

> Trạng thái: **demo nghiên cứu, chưa đạt nghiệm thu**. Module AI từng chạy end-to-end trên dữ liệu giả lập trước Phase 1 (HISTORICAL/UNVERIFIED, đánh dấu 2026-12-23 trên `48909f2`: không có log lưu lại). Phần chuyển `PENDING_REVIEW` ở lần đo trước **chưa đạt** ràng buộc Selective Risk ≤ 0.02. Các bảng số đo cũ là của dữ liệu phiên bản 2.0 và mã cũ hơn. Các lượt từ 2026-12-27 đến 2026-12-29 **KHÔNG ĐẠT** ([số đo](#lượt-bd-03-2026-12-27-dữ-liệu-30)). Lượt mới nhất, 2027-01-02 (dữ liệu 4.0, thêm luật chuyển duyệt ảnh mờ và nhiễu), **ĐẠT** ba giới hạn kỹ thuật D-18 ở fold ngoài ([hồ sơ](docs/evidence/RUN_2027-01-02.md)). Lượt 2026-12-30, chưa có luật đó, cũng **ĐẠT** ([hồ sơ](docs/evidence/RUN_2026-12-30.md)). Mô hình đóng băng của mỗi lượt được kiểm một lần trên một bộ giả lập mới và đều **ĐẠT** ([30/12](docs/evidence/frozen_test_2026-12-30/RESULT.md), [02/01, có luật mới](docs/evidence/frozen_test_2027-01-02/RESULT.md)). Tất cả chỉ trên dữ liệu giả lập, không phải nghiệm thu. Mã blockchain mới chạy tay trên một mạng Fabric cục bộ, dữ liệu giả lập ([hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md)); kết quả của mô hình đóng băng cho 2500 phiếu giả lập đã được gửi lên mạng đó một lần ([hồ sơ](docs/evidence/fabric_model_2027-01-02/REPORT.md)). PBFT chưa triển khai trên mạng đa máy; đã thêm cấu hình **SmartBFT 4 orderer** cho Fabric 3.1.5 (`modules/blockchain-ledger/network/bft/`, **NOT RUN** trên Fabric thật) và module mô phỏng **PBFT 3 pha cục bộ** bằng Python (`src/pbft.py`, đã có unit test). Kiểm toán và kế hoạch: [`docs/audit`](docs/audit). Giới hạn và trạng thái từng tiêu chí: [release notes (bản nháp)](docs/release/RELEASE_NOTES.md).

> **Phase 1:** đã có safeguard audit ([`docs/audit/phase1_status.md`](docs/audit/phase1_status.md)). Từ 2026-12-27 ba cờ huấn luyện đã mở trên `main` (PR #95). Một lượt đầy đủ trên dữ liệu giả lập **KHÔNG ĐẠT coverage** ([hồ sơ](docs/evidence/RUN_BD03_2026-12-27.md)); lượt mới nhất, 2027-01-02, **ĐẠT** giới hạn kỹ thuật D-18 ở fold ngoài ([hồ sơ](docs/evidence/RUN_2027-01-02.md)). Nghiệm thu Independent Test vẫn BLOCKED (PM-10). Chính sách kỹ thuật D-18 không phải kết luận pháp lý hay nghiệm thu mô hình. PM đã ký chấp nhận rủi ro tạm thời WP-07 (#80, 2026-12-26) chỉ cho dữ liệu giả lập, không triển khai Fabric; ngày 2027-01-02 PM ký lại cho một lần triển khai Fabric trên máy cá nhân; chữ ký không đóng phát hiện nào và không phải nghiệm thu Phase 1 (xem [release notes](docs/release/RELEASE_NOTES.md) mục 9).

## Các module

| Module | Thư mục | Trạng thái | Mô tả |
|---|---|---|---|
| Kiểm phiếu bằng AI | [`modules/ballot-validation-ai`](modules/ballot-validation-ai) | ⚠️ Chưa nghiệm thu; lượt mới nhất (2027-01-02, dữ liệu giả lập 4.0) và kiểm thử mô hình đóng băng đều đạt ba giới hạn kỹ thuật D-18 ([huấn luyện](docs/evidence/RUN_2027-01-02.md), [frozen test](docs/evidence/frozen_test_2027-01-02/RESULT.md)) | Phân loại phiếu bằng mô hình lai CNN đọc ô 3 lớp + C4.5 (có luật IF-THEN), chuyển `PENDING_REVIEW` theo ngưỡng (kèm luật dấu ngoài ô `stray_rule.py` và luật ảnh mờ/nhiễu `quality_rule.py`), ghi kết quả lên hash-chain |
| Sổ cái blockchain | [`modules/blockchain-ledger`](modules/blockchain-ledger) | ⚠️ Chaincode có unit test; đã chạy tay trên mạng Fabric 3 tổ chức, một máy, dữ liệu giả lập ([hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md), [gửi 2500 phiếu mô hình đóng băng](docs/evidence/fabric_model_2027-01-02/REPORT.md), 2027-01-02); chưa có kiểm thử tự động trên mạng | Hyperledger Fabric 3.1.5, 3 tổ chức, endorsement 2-trong-3 (ghi private data cần Org2 và Org3), private data, gốc Merkle theo lô (đóng lô đang tắt cho đến B03) |
| Đồng thuận PBFT / SmartBFT | [`modules/blockchain-ledger/network/bft`](modules/blockchain-ledger/network/bft), [`src/pbft.py`](modules/ballot-validation-ai/src/pbft.py) | ⚠️ Đã cấu hình & mô phỏng cục bộ; **NOT RUN** trên Fabric thật | SmartBFT 4 orderer (n=4, f=1) cho Fabric 3.1.5 (`configtx.yaml`, `compose-bft-orderers.yaml`, script `setup_bft_channel.sh` / `deploy_ccaas_bft.sh`: NOT RUN); module PBFT 3 pha cục bộ bằng Python có unit test (`test_pbft.py`) |
| Đăng ký/xác thực cử tri | — | ⛔ Ngoài phạm vi (R01, R02) | Dự án không xây phần này |
| Tổng hợp kết quả | — | 🔜 Kế hoạch | Tổng hợp từ nhiều trạm kiểm phiếu, đối chiếu với sổ cái |
| Giao diện web | — | 🔜 Kế hoạch | Tra cứu kết quả công khai |

### Tóm tắt tiến độ hiện tại (2027-01-02)

| Hạng mục | Trạng thái | Đã làm trong repo | Còn thiếu / Chưa kiểm chứng |
|---|---|---|---|
| Dữ liệu giả lập v4.0 | ⚠️ Đạt mức giả lập | Bộ sinh `generate_dataset.py` v4.0 (5 kiểu nét gạch, không ghi đè, `--font-dir`) và `generate_valid.py`; đã dùng cho các lượt 30/12 và 02/01 | Chưa có ảnh scan thật hoặc nguồn Independent Test độc lập (PM-10) |
| Kiểm phiếu bằng AI | ⚠️ Đạt D-18 giả lập (chưa nghiệm thu) | Đã mở 3 cờ huấn luyện (#95), nối `nested_group_oof`, MarkCNN 3 lớp, `stray_rule.py`, `quality_rule.py`, `BallotCNN` có `LayerNorm(128)`; đạt D-18 ở [RUN_2027-01-02](docs/evidence/RUN_2027-01-02.md) và [frozen test 2027-01-02](docs/evidence/frozen_test_2027-01-02/RESULT.md); có [ablation 2026-12-30](docs/evidence/ablation_2026-12-30/REPORT.md) | Chưa kiểm ảnh scan thật, kiểu gạch ngoài bộ sinh, tỉ lệ lớp khác 1:1:1:1:1, Colab; `legal_label` khóa ở `LEGAL_UNRESOLVED`; R04–R09 `NOT_IMPLEMENTED` |
| Sổ cái Hyperledger Fabric 3.1.5 | ⚠️ Đã chạy tay cục bộ | Chaincode Go + Merkle v2 + `collections.json` + `b03prep/` (chưa nối); đã triển khai CCaaS, benchmark 5660 giao dịch, 4 ca lỗi, thử sửa dữ liệu tại peer Org1 ([hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md)) và gửi 2500 phiếu mô hình đóng băng: PASS ([hồ sơ](docs/evidence/fabric_model_2027-01-02/REPORT.md)) | `CommitBatch` / `AttestEmptySet` / `ProposeSupersedeExpectedSet` đang tắt (B03); Q-06/B04 `NOT_IMPLEMENTED`; chưa có lớp gửi giao dịch trong repo; chưa kiểm CouchDB chứng minh Org1 không giữ private data; `RecordModelAnchor` chưa kiểm `role` |
| Đồng thuận PBFT / SmartBFT | ⚠️ Cấu hình & mô phỏng cục bộ | Cấu hình SmartBFT 4 orderer cho Fabric 3.1.5 tại `network/bft/` kèm `test_bft_config.py`; module PBFT 3 pha cục bộ bằng Python tại `src/pbft.py` kèm `test_pbft.py` (11/11 unit test) | Cụm SmartBFT 4 orderer **NOT RUN** trên Docker/Fabric 3.1.5 thật; `src/pbft.py` chỉ mô phỏng trong một tiến trình |
| Bảo mật, Pháp lý & Nghiệm thu | ⚠️ Chưa nghiệm thu | Đã có safeguard A01–A05, R03/R10 (`IMPLEMENTED_PENDING_VERIFICATION`), kho mở cam kết Fernet, ẩn tên file; PM ký chấp nhận rủi ro tạm thời WP-07 (#80, 2027-01-02) cho dữ liệu giả lập | Chưa đóng phát hiện P0/P1 nào; R04–R09 chưa làm; ngưỡng R03/R10 chưa duyệt; PM-10 / xác nhận pháp lý còn mở |
| CI, Đa nền tảng & Chuỗi cung ứng | ⚠️ Đạt CI; còn nợ bảo mật | 5 job CI xanh (`unit-tests`, `chaincode-tests`, `node-tests`, `windows-tests`, `i02-evidence`) + kiểm tra `SHA256SUMS`; đã ghim hash `torch` (`requirements-torch.lock`) và 3 base image digest; image chaincode đã build ngày 2027-01-02 | `Dockerfile` AI gốc **NOT RUN**; kiểm lỗ hổng Go **NOT RUN**; `go.mod` dùng Go `1.21.0` (đã hết hỗ trợ) |
| Tổng hợp kết quả & Giao diện web | ❌ Chưa làm | Đã xóa `modules/election-server` theo quyết định BD-01 | Chưa xây dựng tổng hợp nhiều trạm và web tra cứu công khai |

Dữ liệu giả lập dùng chung: [`dataset/generate_dataset.py`](dataset/generate_dataset.py). Toàn bộ thông tin cá nhân trên thẻ là **giả lập**. The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

`modules/election-server` đã bị xóa (#57), trở lại (#86, #88), bị xóa (#89), lại trở lại (#94) và được gói W3 xóa lần nữa theo quyết định BD-01. Bản còn trong lịch sử Git không được triển khai, trình diễn hay dùng cho bầu cử.

## Cấu trúc thư mục

```
Electoral-System/
├── README.md
├── .github/workflows/phase1-tests.yml  # CI: unit test Python, gofmt/go vet/go test Go, bộ bằng chứng I02, test Node, unit test trên Windows
├── Dockerfile                          # container cho pipeline Python (build từ gốc repo; chưa build kiểm chứng)
├── .dockerignore
├── KND – Hệ thống Bầu cử Điện tử.html  # bản thiết kế giao diện cũ ngoài phạm vi (xem docs/release/RELEASE_NOTES.md)
├── dataset/
│   ├── generate_dataset.py             # sinh phiếu giả lập v4.0 (bộ dữ liệu của pipeline)
│   └── generate_valid.py               # thêm phiếu nhãn valid: seed 1042, thư mục đích phải rỗng, ghi image_sha256
├── docs/
│   ├── audit/                          # kiểm toán, chẩn đoán BallotCNN, chuỗi cung ứng còn mở
│   ├── contracts/                      # JSON schema hợp đồng dữ liệu (fabric_batch.schema.json)
│   ├── design/                         # thiết kế chuẩn bị B03/B04 và sửa cờ dấu ngoài ô (stray_flag_fix.md)
│   ├── evidence/                       # chỉ mục bằng chứng I02, hồ sơ các lượt chạy và lần kiểm mô hình đóng băng
│   ├── phase1/                         # hồ sơ đóng kế hoạch Phase 1 và sổ quyết định
│   ├── release/                        # release notes (bản nháp) và SHA256SUMS
│   └── stride.md                       # phân tích STRIDE tầng sổ cái
├── testdata/                           # vector kiểm thử Merkle v2 và dữ liệu mẫu export B02
├── tools/evidence/                     # run_msr.py và msr_tests.csv (harness bằng chứng I02)
├── tools/paper/                        # plot_results.py: vẽ hình từ file kết quả (cần matplotlib)
└── modules/
    ├── ballot-validation-ai/           # pipeline AI + hash-chain cục bộ + MLOps tối thiểu
    └── blockchain-ledger/
        ├── chaincode/ballot/           # chaincode Go: main.go, merkle/, b03prep/ (chưa nối), collections.json, Dockerfile
        ├── benchmark/                  # client đo và kịch bản lỗi
        ├── network/                    # deploy.sh (NOT RUN), deploy_ccaas.sh, ccaas/, bft/ (SmartBFT 4 orderer, NOT RUN)
        └── tools/reconcile_ledger.py   # công cụ đối soát ngoại tuyến bản export B02
```

## Hướng dẫn chạy từng bước

Làm theo đúng thứ tự. Mỗi bước có lệnh kiểm tra để xác nhận bước trước đã đúng.

### Bước 0 — Yêu cầu

| Công cụ | Dùng cho | Ghi chú |
|---|---|---|
| Python 3.11 | Module AI, sinh dữ liệu, test | Docker image cũng dùng 3.11 |
| Git | Lấy mã | |
| Go ≥ 1.21 | Test Merkle và biên dịch chaincode | Chưa biên dịch được chaincode nếu không có mạng để tải module |
| Docker | Chạy Fabric test-network, build image | Không chạy được trên Google Colab |
| GPU (tùy chọn) | Huấn luyện CNN nhanh hơn | Trên CPU, CNN toàn ảnh mất khoảng 20 phút |

**Windows:** dùng WSL2. Trong WSL2, chạy `git config --global core.autocrlf false` trước khi clone, để Git không đổi ký tự xuống dòng của file. Chạy trực tiếp trên Windows (không qua WSL2): pipeline và `main.py` **NOT RUN**; kết quả unit test xem ở job CI `windows-tests`. Giới hạn trên Windows: [release notes](docs/release/RELEASE_NOTES.md) mục 10. `main.py`, `predict.py`, hai bộ sinh dữ liệu, `run_msr.py`, `reconcile_ledger.py` và `plot_results.py` tự đặt output là UTF-8.

### Bước 1 — Lấy mã

```bash
git clone https://github.com/Shoun93/electoral-system
cd electoral-system                             # dùng nhánh main; các nhánh cũ thiếu bản sửa của Phase 1
```

Kiểm tra: `git log --oneline -1` cho ra commit mới nhất của `main`.

### Bước 2 — Cài thư viện Python

Ubuntu 24.04 không có `python3.11`, nên lấy Python 3.11 qua `uv` (cần gói `python3-venv`):

```bash
python3 -m venv ~/uvenv && ~/uvenv/bin/pip install uv
~/uvenv/bin/uv venv --python 3.11 --seed ~/es311
source ~/es311/bin/activate
cd modules/ballot-validation-ai
python -m pip install --require-hashes --no-deps -r requirements.lock
python -m pip install --no-cache-dir --require-hashes --no-deps -r requirements-torch.lock --index-url https://download.pytorch.org/whl/cpu
python -m pip check
cd ../..                                        # về gốc repo
```

Đây là cách CI và `Dockerfile` cài: phiên bản và hash theo `requirements.lock`; torch bản CPU theo `requirements-torch.lock` (có hash), lấy từ chỉ mục của PyTorch. Hash của torch chỉ có cho Python 3.11 trên Linux x86-64 và Windows x86-64. Đã chạy trên Linux khi soạn: tạo môi trường Python 3.11 bằng `uv` và cài từ `requirements.lock`. Ngày 2026-12-27 `pip download --require-hashes` trên hai wheel torch đã tải về: hash đúng thì đạt, hash sai thì bị từ chối. Ngày 2026-12-28, trên WSL2 Ubuntu 24.04 với Python 3.11.18 từ `uv`, commit `234755f`, đã chạy: hai lệnh cài từ file khóa (torch bản CPU), `pip check` ("No broken requirements found."), lệnh kiểm tra import, `SHA256SUMS`, sinh 2500 ảnh (`VALIDATION: PASS`, 3 phút 58 giây) và unit test (631 test, OK, 1 bỏ qua). **Chưa chạy trên WSL2**: `main.py`, `predict.py` với run thật, Docker, Fabric. `requirements.txt` chỉ có cận dưới và kéo torch trước bản CPU, nên không dùng ở đây.

Máy Linux hoặc WSL2 có GPU NVIDIA: trước khi cài, chạy `nvidia-smi` và xem dòng "Driver Version" để chọn bản torch:

- **Từ 580 trở lên:** torch `2.16.0`, cùng phiên bản với CI (CUDA 13.x cần driver từ 580, theo [NVIDIA](https://docs.nvidia.com/deploy/cuda-compatibility/)). Với WSL2, cập nhật driver trên Windows, không cài trong Ubuntu.
- **Dưới 580:** torch `2.13.0+cu129` (CUDA 12.9). Mới đo với driver 576.80. Đây không phải phiên bản của CI: văn bản cho phép chạy phải ghi rõ phiên bản torch, và không so sánh lượt chạy ở hai phiên bản như cùng một môi trường. `manifest.json` của run ghi phiên bản đã dùng. Khóa cache không chứa phiên bản torch: hai phiên bản không được dùng chung `electoral-local/results/cache/`.

Sau đó thay dòng cài torch bản CPU bằng các lệnh dưới (cài kèm phụ thuộc của torch; chỉ ghim phiên bản, **không ghim hash**). Nếu môi trường đã có torch bản CPU, `pip install torch==2.16.0` không đổi gì: gỡ trước. Chỉ chạy **một** trong hai dòng `pip install torch`.

```bash
python -m pip uninstall -y torch     # chỉ cần khi đã cài bản CPU
python -m pip install torch==2.16.0  # driver từ 580
# Driver dưới 580: KHÔNG chạy dòng trên, chạy dòng dưới (bỏ dấu # ở đầu):
# python -m pip install torch==2.13.0+cu129 --index-url https://download.pytorch.org/whl/cu129
python -c "import torch; print(torch.cuda.is_available())"    # phải in True
(cd modules/ballot-validation-ai && python -m unittest tests.cuda_gate -v)
```

Nếu in `False` thì **dừng**: `main.py` sẽ huấn luyện trên CPU mà không báo lỗi (chỉ in `[run] thiết bị: cpu`). **Cổng CUDA phải đạt trước mọi lượt chạy được phê duyệt.**

Đã đo ngày 2026-12-28 (RTX 4050 Laptop, WSL2 Ubuntu 24.04, driver 576.80):

- `pip install torch==2.16.0` cài được bản `2.16.0+cu132` (CUDA 13.2). `is_available()` in `False`, kèm cảnh báo "The NVIDIA driver on your system is too old (found version 12090)". torch 2.16.0 không có bản CUDA 12.x; các bản CUDA đều là 13.x nên đều cần driver từ 580.
- Với torch `2.13.0+cu129`, cài mới trên commit `54e18c9` (đo ngày 2026-12-29): `pip check` đạt, `is_available()` in `True`, cổng CUDA đạt 6/6 (dung sai không đổi), unit test đạt 633/633. `main.py` thật đã chạy với torch này ngày 2026-12-29, trên commit `13f0adc` ([hồ sơ](docs/evidence/RUN_2026-12-29.md)).
- Cổng với `2.16.0+cu132` trên GPU: **NOT RUN** (driver phải từ 580 trở lên).

Kiểm tra: `python -c "import torch, sklearn, cv2; print('ok')"` in ra `ok`.

### Bước 3 — Sinh dữ liệu giả lập

Chạy từ gốc repo:

```bash
python dataset/generate_dataset.py --out modules/ballot-validation-ai
```

Sinh 2500 ảnh (500 mỗi nhãn), seed 42, ghi vào `modules/ballot-validation-ai/data/`. Để thử nhanh, thêm `--samples-per-class 40` (200 ảnh). Bộ sinh không ghi đè: nếu một thư mục con của `data/` đã có nội dung thì nó từ chối, hãy chuyển dữ liệu cũ đi hoặc dùng `--out` khác. Muốn ảnh giống từng điểm ảnh phải cùng font, seed, Pillow và numpy (ghi trong `data/metadata/rules.json`); `--font-dir DIR` buộc dùng đúng `DejaVuSerif.ttf` và `DejaVuSerif-Bold.ttf` trong `DIR`.

Kiểm tra: dòng áp chót in `VALIDATION: PASS`, dòng cuối bắt đầu bằng `Xong:`.

### Bước 4 — Chạy đơn vị kiểm thử

```bash
cd modules/ballot-validation-ai
python -m unittest discover -s tests -v
```

Kiểm tra: dòng cuối là `OK`. Trên Windows dòng cuối có thể kèm số test bị bỏ qua.

### Bước 5 — Pipeline AI (huấn luyện thật)

```bash
python main.py
```

Lệnh này **huấn luyện thật** và đọc Observed Test; mỗi lần chạy cần văn bản PM cho phép. Trước đó phải sinh dữ liệu vào module và đặt khóa: [README module AI](modules/ballot-validation-ai/README.md), mục 5. `predict.py` chỉ dùng được sau khi có một run hoàn tất.

Sau khi có run hoàn tất, với ảnh do bộ sinh tạo ra phải truyền `--layout` (ảnh bị xoay tới 3 độ, ô mặc định có thể lệch):

```bash
python predict.py data/raw --layout data/labels/boxes.json
```

Mỗi lần chạy ghi vào `electoral-local/results/runs/<run_id>/`, cạnh thư mục kho và ngoài Git (không ghi đè). Các đường dẫn `results/` dưới đây tính từ `electoral-local/`:

| File | Nội dung |
|---|---|
| `manifest.json` | Commit, hash cấu hình, khóa dữ liệu, phiên bản thư viện, hash artifact |
| `metrics.json` | Chỉ số các mô hình, `hybrid_selective_observed_test`, Invalid → Valid |
| `thresholds.json` | Ngưỡng `PENDING_REVIEW` mà `predict.py` đọc |
| `detections.jsonl` | Kết quả luật của phiếu Observed Test, không có định danh phiếu (`LOCAL_SECRET`) |
| `predictions.csv`, `oof_predictions.csv` | Dự đoán Observed Test và OOF Train |
| `ablation_outer_oof.npz`, `ablation_observed_test.npz` | Nhãn và dự đoán đầu vào cho `src/ablation.py` |
| `cnn_history.json` | Lịch sử huấn luyện `BallotCNN` theo epoch |
| `hashchain.json`, `fabric_batch.json` | Chuỗi khối cục bộ; danh sách cam kết đã sắp để đăng ký tập trên sổ cái (xem mục 2) |
| `log.txt`, `models/` | Log và mô hình của run (`hybrid_c45.json`, `mark_cnn.pt`, `cnn_best.pt`) và bản vẽ thẻ mà luật dấu ngoài ô dùng (`stray_template.npz`) |

Ngoài thư mục run: `results/latest_run.txt` (run hoàn tất gần nhất), `results/TEST_OBSERVED.json` (sổ đăng ký lần đọc Test), `results/metrics_log.json`, `results/cache/`. Hai sổ có chuỗi băm và được neo trong manifest của mỗi lượt chạy hoàn tất; giới hạn ở [release notes](docs/release/RELEASE_NOTES.md) mục 6.

Tập Test đã được dùng nhiều lần để khám phá. Không dùng số Test để báo cáo nghiệm thu.

### Chạy trên Google Colab

**NOT RUN trên Colab.** Phần này viết theo danh sách gói Google công bố ngày 2026-12-24 ([backend-info](https://github.com/googlecolab/backend-info)).

- Chọn runtime có GPU. Xem "Driver Version" trong `nvidia-smi`: nếu dưới 580, hoặc muốn cùng phiên bản với máy dùng driver cũ, thay dòng cài torch ở ô a) bằng `!/content/es311/bin/python -m pip install torch==2.13.0+cu129 --index-url https://download.pytorch.org/whl/cu129` (bước 2).
- Colab dùng Python 3.13, nhưng file khóa chỉ có hash cho Python 3.11: tạo môi trường 3.11 bằng `uv`.
- Colab không có sẵn font DejaVu; thiếu font thì `dataset/generate_dataset.py` dừng.
- `!export` chỉ sống trong dòng lệnh của nó: đặt biến bằng `os.environ` trong ô Python.
- Để repo, `electoral-local` và thư mục khóa dưới `/content`, không để trên Google Drive: cần hard link và quyền 0700 (dự kiến `main.py` từ chối).
- Hết phiên là mất mọi thứ trong `/content`. Lượt chạy bị ngắt phải làm lại các fold ngoài từ đầu và thêm một lượt đọc Observed Test.
- Mỗi máy có một `TEST_OBSERVED.json` riêng. Lượt chạy trên Colab không có trong sổ của máy khác: phải giữ và báo cáo cả hai sổ.

Chép từng ô, theo thứ tự.

a) Cài đặt và kiểm tra GPU:

```
!nvidia-smi
!apt-get -qq update && apt-get -qq install -y fonts-dejavu-core
%cd /content
!git clone https://github.com/Shoun93/electoral-system
!pip install -q uv && uv venv --python 3.11 --seed /content/es311
%cd /content/electoral-system/modules/ballot-validation-ai
!/content/es311/bin/python -m pip install --require-hashes --no-deps -r requirements.lock
!/content/es311/bin/python -m pip install torch==2.16.0
!/content/es311/bin/python -m pip check
!/content/es311/bin/python -c "import torch; print(torch.cuda.is_available())"
!/content/es311/bin/python -m unittest tests.cuda_gate -v
```

In `False` hoặc cổng không đạt thì dừng.

b) Sinh dữ liệu:

```
%cd /content/electoral-system
!/content/es311/bin/python dataset/generate_dataset.py --out modules/ballot-validation-ai
```

c) Khóa. Người vận hành tạo khóa trên máy của mình ([README module AI](modules/ballot-validation-ai/README.md), mục 5) rồi lưu vào bảng Secrets của Colab với tên `BALLOT_SALT_KEY` (bật quyền truy cập cho notebook). Không in khóa, không dán khóa vào ô nào.

**PM quyết định trước khi chạy trên Colab:** lưu khóa trong Colab Secrets khác với mục 5 của README module AI (khóa nằm trong file 0600 hoặc trong trình quản lý mật khẩu của người vận hành).

Đây là ô Python:

```python
import os
from google.colab import userdata
os.environ["BALLOT_SALT_KEY"] = userdata.get("BALLOT_SALT_KEY")
os.environ["BALLOT_SECRETS_DIR"] = "/content/ballot-secrets"
```

d) Huấn luyện. Đây là **huấn luyện thật**: cần văn bản PM cho phép cho lượt này (như bước 5).

```
%cd /content/electoral-system/modules/ballot-validation-ai
!/content/es311/bin/python main.py
```

e) Suy luận:

```
!/content/es311/bin/python predict.py data/raw --layout data/labels/boxes.json
```

f) Tải về trước khi đóng phiên (ô Python).

**PM quyết định trước khi chạy trên Colab:** chép `ballot-secrets` ra khỏi máy chạy khác với mục 5 của README module AI ("không sao chép ra nơi khác" cho đến khi có quyết định PD-32). Không chép thì mất kho mở cam kết khi phiên kết thúc.

```python
!tar -C /content -czf /content/electoral-local.tgz electoral-local
!tar -C /content -czf /content/ballot-secrets.tgz ballot-secrets
from google.colab import files
files.download("/content/electoral-local.tgz")
files.download("/content/ballot-secrets.tgz")
```

`ballot-secrets.tgz` chứa kho mở cam kết và bản ghi khóa của nó: `LOCAL_SECRET`, không đưa lên Drive, không chia sẻ. Trên máy của mình, giải nén vào một thư mục **mới** ngoài Git, không ghi đè `electoral-local` đang có:

```bash
# Thư mục đã có thì mkdir báo lỗi và không giải nén gì: chọn tên khác.
mkdir -m 700 "$HOME/colab-run" \
  && tar -xzf electoral-local.tgz -C "$HOME/colab-run" \
  && tar -xzf ballot-secrets.tgz -C "$HOME/colab-run"
```

Để dùng `predict.py` với run đó, clone repo vào trong `colab-run` và checkout đúng commit ghi trong `manifest.json` của run, vì `electoral-local` được tìm cạnh thư mục repo.

### Bước 6 — Kiểm tra Merkle trong Go

```bash
cd ../blockchain-ledger/chaincode/ballot
go test ./merkle/ -v
```

Kiểm tra: dòng cuối là `ok`.

`go build ./...` và `go test ./...` cần mạng để tải `fabric-contract-api-go`; CI chạy cả hai.

### Bước 7 — Fabric test-network (chỉ trên máy có Docker)

Bước này chưa được kiểm thử đầy đủ. Đối chiếu [`modules/blockchain-ledger/README.md`](modules/blockchain-ledger/README.md) trước khi làm.

```bash
cd "$HOME/fabric-samples/test-network"
./network.sh up createChannel -c electionchannel -ca
(cd addOrg3 && ./addOrg3.sh up -c electionchannel -ca)

cd /path/to/electoral-system                  # thay bằng đường dẫn repo của bạn
FABRIC_SAMPLES="$HOME/fabric-samples" modules/blockchain-ledger/network/deploy_ccaas.sh
```

`deploy_ccaas.sh` dùng quy trình CCaaS (đã chạy ngày 2027-01-02; [hướng dẫn](modules/blockchain-ledger/README.md)). Cách cũ `network/deploy.sh` (`package --lang golang`) và cụm SmartBFT 4 orderer `network/bft/` đều đang **NOT RUN**.

Không commit thư mục `organizations/`, khóa hay MSP.

### Bước 8 — Chạy bằng Docker (tùy chọn)

Image này chỉ chạy pipeline AI, không chạy Fabric. Lệnh và giới hạn ở [mục 3](#3-chạy-bằng-docker).

## 1. Module kiểm phiếu bằng AI

Pipeline: sinh phiếu → tiền xử lý → CNN đọc từng ô (trống, phiếu bầu, nét gạch) → C4.5 ra quyết định → đánh giá → ghi lên hash-chain.

```
Ảnh phiếu (scan)
   │  nhị phân hóa (CLAHE + Otsu) ở độ phân giải gốc
   ├──► 8 đặc trưng thủ công (đếm ô có dấu, mật độ ô, dải trái ô, vùng ghi thêm, ...)
   └──► 5 crop ô (48×48) ──► CNN đọc ô, ba lớp: trống, phiếu bầu, nét gạch (out-of-fold cho tập train)
                                   │  6 thống kê: số ô có dấu, xác suất có dấu TB và max,
                                   │  số ô phiếu bầu, số ô nét gạch, xác suất nét gạch TB
   ┌───────────────────────────────┘
   ▼
C4.5 (src/c45.py: gain ratio, tách ngưỡng, cắt tỉa pessimistic)
   ▼
Nhãn: valid | blank | erased | wrong_mark | multi_mark   + luật IF-THEN
   ▼
Hash-chain: mỗi phiếu = 1 block, chỉ có cam kết (commitment)
```

CNN toàn ảnh 224×224 được huấn luyện như đối chứng.

### Cấu trúc module

```
modules/ballot-validation-ai/
├── main.py                 # pipeline end-to-end (đã nối nested group-aware OOF)
├── predict.py              # suy luận từ run hoàn tất; mặc định in tối thiểu, --synthetic-debug-console chỉ cho dữ liệu giả lập
├── configs/config.yaml     # siêu tham số và đường dẫn; 3 cờ phê duyệt đã mở, ngưỡng R03/R10 null (chưa duyệt); cache.schema_version: 2 không được đọc
├── requirements.txt        # cận dưới thư viện Python (không khóa phiên bản)
├── requirements.lock       # khóa phiên bản + SHA-256 cho CI và Dockerfile (chưa gồm torch)
├── requirements-torch.lock # khóa torch bản CPU + SHA-256 (Python 3.11, Linux và Windows x86-64)
├── src/
│   ├── config.py           # đọc config (đường dẫn tính theo vị trí file)
│   ├── preprocess.py       # nhị phân hóa, crop ô, tạo data/processed/dataset.npz
│   ├── feature_c45.py      # 8 đặc trưng thủ công, ghép 6 thống kê của CNN đọc ô
│   ├── c45.py              # biến thể C4.5 (numpy), không phải Release 8
│   ├── train_c45.py        # huấn luyện C4.5, in luật
│   ├── train_cnn.py        # CNN toàn ảnh (đối chứng, có LayerNorm(128)) và CNN đọc ô ba lớp
│   ├── stray_rule.py       # luật xử lý ảnh: dấu ngoài ô và nét lấn ra ngoài ô, làm cờ PENDING_REVIEW
│   ├── quality_rule.py     # luật ảnh nhiều hạt hoặc mờ, làm cờ PENDING_REVIEW
│   ├── decision.py         # PENDING_REVIEW, chỉ số selective, khóa phê duyệt, nested group-aware OOF
│   ├── ablation.py         # báo cáo so sánh bộ phân loại trên mảng dự đoán có sẵn
│   ├── cache.py            # cache xác suất CNN theo checksum (CACHE_SCHEMA_VERSION = 3)
│   ├── manifest.py         # thư mục run, manifest, sổ đăng ký Test
│   ├── baselines.py        # majority, Naive Bayes, kNN
│   ├── evaluate.py         # báo cáo 5 lớp, nhị phân hợp lệ/không hợp lệ, ma trận nhầm lẫn
│   ├── hashchain.py        # chuỗi khối cục bộ (SHA-256 + PoW nhẹ), lưu và xác minh
│   ├── pbft.py             # mô phỏng đồng thuận PBFT 3 pha cục bộ (n>=3f+1, HMAC-SHA256, view change)
│   ├── merkle.py           # gốc Merkle (cùng vector kiểm thử với Go)
│   ├── monitor.py          # PSI, log lịch sử, cảnh báo suy giảm
│   ├── commitment.py       # tính cam kết phiếu SHA-256(salt || ...) khớp chaincode Go
│   ├── fabric_integration.py # xuất fabric_batch.json theo hợp đồng I01a
│   ├── legal_label.py      # registry nhãn pháp lý; mặc định luôn trả LEGAL_UNRESOLVED
│   ├── opening_store.py    # kho mở cam kết mã hóa Fernet ngoài kho Git
│   ├── privacy.py          # kiểm toán riêng tư đầu ra, xáo trộn độc lập, xuất gói chia sẻ
│   ├── reason_codes.py     # detector R03/R10 (IMPLEMENTED_PENDING_VERIFICATION); R04–R08 khung và R09 NOT_IMPLEMENTED
│   └── secrets_store.py    # kiểm tra fail-closed cho BALLOT_SALT_KEY và BALLOT_SECRETS_DIR
└── tests/                  # unit test, không cần dữ liệu thật
```

### Cài đặt và chạy

```bash
cd modules/ballot-validation-ai
pip install -r requirements.txt
python -m unittest discover -s tests -v     # kiểm thử đơn vị
python main.py                              # huấn luyện thật, cần văn bản PM cho phép; không tự sinh dữ liệu
```

Đầu ra: `electoral-local/results/runs/<run_id>/` (bước 5). `results/`, `models/` và `data/` không được commit (xem `.gitignore`).

### Dữ liệu

`dataset/generate_dataset.py` sinh **2500 phiếu** (mặc định 500 mỗi nhãn, 5 nhãn):

| Nhãn | Ý nghĩa |
|---|---|
| `valid` | chọn 1–3 đại biểu (quy tắc của bộ sinh) |
| `blank` | phiếu trắng |
| `erased` | gạch xóa ít nhất 4 trong 5 ô |
| `wrong_mark` | dấu đặt ngoài ô, hoặc ghi thêm tên ngoài danh sách |
| `multi_mark` | chọn 4–5 đại biểu |

Bộ sinh ở phiên bản 4.0: phiếu bầu và dấu ngoài ô dùng chung độ rộng, độ đậm và hình nét; nét gạch có nhiều kiểu, mỗi phiếu một kiểu. Dữ liệu và số đo của phiên bản 2.0 và 3.0 (gồm các lượt dữ liệu 3.0 ghi ở dưới) không so sánh được với phiên bản này.

Đây là nhãn kỹ thuật của bộ sinh. Số 1 và 3 chưa được phê duyệt làm quy tắc bầu cử (A-008) `[Legal confirmation needed]`.

Chia train 1750 / val 250 / test 500 theo `group_id` (một phiếu gốc không nằm ở hai tập). Mỗi ảnh có tọa độ 5 ô đã áp phép xoay nhiễu (`data/labels/boxes.json`) và danh sách ô có dấu (`o_co_danh_dau`) để kiểm chứng nhãn. Loại dấu của từng ô (phiếu bầu hay nét gạch) nằm trong `data/metadata/samples.jsonl`; huấn luyện cần file này.

### Kết quả

> Số đo trên **dữ liệu của bộ sinh phiên bản 2.0**, không so sánh được với dữ liệu 3.0. Số đo từ lần chạy **trước** khi có khóa phê duyệt và cờ dấu ngoài ô; các số dưới đây không phải của mã hiện tại (xem lượt BD-03 ở cuối mục này). Điều kiện lần chạy đó: 2500 phiếu, seed 42, tập test 500. Tập test đã được dùng nhiều lần để khám phá cấu hình, nên các số dưới đây **không phải bằng chứng nghiệm thu**. Chi tiết: [`docs/audit/baseline_results.md`](docs/audit/baseline_results.md).

| Mô hình | Accuracy | Macro-F1 | Recall "không hợp lệ" | Precision "không hợp lệ" |
|---|---|---|---|---|
| Baseline majority | 0.200 | 0.067 | 0.000 | 0.000 |
| Baseline Naive Bayes | 0.802 | 0.781 | 0.910 | 0.995 |
| Baseline kNN (k=5) | 0.916 | 0.914 | 0.948 | 0.977 |
| C4.5 (đặc trưng thủ công) | 0.916 | 0.912 | 0.935 | 0.997 |
| **Mô hình lai (CNN theo ô + C4.5)** | **0.896** | **0.889** | **0.943** | **1.000** |
| CNN toàn ảnh 224×224 (đối chứng, không học) | 0.200 | 0.067 | 0.000 | 0.000 |

- CNN phát hiện dấu theo ô đạt accuracy 1.0 trên tập test (cấp ô).
- CNN toàn ảnh không học trong lần chạy đó: val_acc cố định 0.20. [Chẩn đoán 2026-12-26](docs/audit/ballotcnn_stall_2026-12-26.md): sụp sau bước Adam đầu đã tái hiện trên batch nhỏ và `LayerNorm` chặn cú nhảy loss; đây là giải thích có cơ sở nhất cho 0.20, **chưa chứng minh**. Chạy trên tập đầy đủ: NOT RUN. Đối chứng này chưa có giá trị.
- Ngưỡng chuyển `PENDING_REVIEW` (cấu hình chọn trên OOF Train phẳng; quy trình này đã bị khóa): Invalid Screening Recall 1.000, Coverage 0.856, Referral Rate 0.144, **Selective Risk 0.068 (vượt ngưỡng 0.02)**. Không đạt nghiệm thu.

**Đọc kết quả thận trọng** (các số và luật dưới đây đều từ dữ liệu phiên bản 2.0)**:** trên dữ liệu giả lập, 8 đặc trưng thủ công gần như tách hoàn toàn các lớp, nên C4.5 đơn thuần đã đạt kết quả gần tối đa. Lợi ích của CNN chỉ kiểm chứng được trên ảnh scan thật (nhiễu, bóng, tẩy xóa, chữ ký không đều). Lớp `wrong_mark` là lớp khó nhất; 19 phiếu `wrong_mark` trên tập test rơi vào một lá C4.5 không tách được (xem audit).

Luật C4.5 học được (một phần, từ lần chạy trước):

```
IF count_ink_boxes ≤ 0.5 AND left_band_ink ≤ 0.011 AND extra_zone_ink ≤ 0.022 THEN blank
IF count_ink_boxes > 0.5 AND count_ink_boxes ≤ 3.5                            THEN valid
IF count_ink_boxes > 3.5 AND max_box_density > 0.401                          THEN erased
IF count_ink_boxes > 3.5 AND max_box_density ≤ 0.401                          THEN multi_mark
```

#### Lượt BD-03, 2026-12-27 (dữ liệu 3.0)

Một lượt đầy đủ trên dữ liệu giả lập, seed 42: **KHÔNG ĐẠT coverage** (yêu cầu ≥ 0.72). Số do người vận hành chép từ máy của mình, chưa được kiểm chứng lại. The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template. Nguồn: [hồ sơ lượt chạy](docs/evidence/RUN_BD03_2026-12-27.md), [thiết kế sửa cờ dấu ngoài ô, mục 3](docs/design/stray_flag_fix.md).

| Đánh giá | n | Coverage | Selective risk (≤ 0.02) |
|---|---|---|---|
| Cấu hình cuối trên OOF Train (dùng để chọn, không phải ước lượng) | 1750 | 0.2811 | 0.0183 |
| Ước lượng quy trình (fold ngoài) | 1750 | 0.0029 | 0.0 (5 phiếu tự quyết) |
| Observed Test (chỉ mô tả) | 500 | 0.0 | không xác định |

Mô hình lai trên Observed Test (chỉ mô tả), trước khi chuyển duyệt: accuracy 0.884, macro F1 0.878; 42/100 phiếu `wrong_mark` bị đoán thành `valid`.

StrayNet (cờ dấu ngoài ô), đo sau lượt chạy trên Validation với mô hình của run BD-03: n=250, 50 phiếu có dấu ngoài ô; AUC của từng mô hình từ 0.558 đến 0.924.

| Cách gộp 5 mô hình | Tỷ lệ bị cờ | Recall | Báo nhầm |
|---|---|---|---|
| Trung bình điểm (dùng trong lượt BD-03) | 100% | 1.000 | 1.000 |
| Trung vị (PR #98, đã thay) | 68.0% | 1.000 | 0.600 |

Tỷ lệ cờ trên Test của lượt BD-03 chưa đo.

#### Lượt 2026-12-28 (dữ liệu 3.0, seed 42, GPU)

Commit `050cce4`, vẫn dùng StrayNet: **KHÔNG ĐẠT coverage** (cấu hình cuối trên OOF Train 0.18; fold ngoài 0.1109; Observed Test 0.0, chỉ mô tả). StrayNet gắn cờ 78.9% phiếu Train trong khi 20% có dấu ngoài ô: [hồ sơ](docs/evidence/RUN_2026-12-28.md). Sau lượt này StrayNet được thay bằng một luật xử lý ảnh ([thiết kế, mục 6](docs/design/stray_flag_fix.md)). Kết quả của mã mới: mục dưới.

#### Lượt 2026-12-29 (dữ liệu 3.0, seed 20261229, GPU, luật dấu ngoài ô)

Commit `13f0adc`, 23 phút: **KHÔNG ĐẠT** ở ước lượng quy trình ([hồ sơ](docs/evidence/RUN_2026-12-29.md)).

| Đánh giá | Coverage (≥ 0.72) | Selective risk (≤ 0.02) | Interception (≥ 0.98) |
|---|---|---|---|
| Fold ngoài (ước lượng quy trình) | **0.6394** | **0.0286** | 0.999 |
| Cấu hình cuối trên OOF Train (dùng để chọn, lạc quan) | 0.7377 | 0.0194 | 0.9924 |
| Observed Test (chỉ mô tả) | 0.728 | 0.0165 | 0.9933 |

Đã đo thử hai đặc trưng mới cho C4.5 và **không dùng**: số đẹp hơn là nhờ cách bộ sinh vẽ nét gạch ([phép đo](docs/audit/c45_feature_trial_2026-12-29.md)).

#### Lượt 2026-12-30 (dữ liệu 4.0, seed 20261231, GPU, mạng đọc ô ba lớp)

Commit `1f3cc81`, 25 phút: **ĐẠT** giới hạn kỹ thuật ở ước lượng quy trình ([hồ sơ](docs/evidence/RUN_2026-12-30.md)). Sau đó mô hình được đóng băng và kiểm **một lần** trên 2500 phiếu giả lập mới, seed do PM chọn sau khi đóng băng ([kết quả](docs/evidence/frozen_test_2026-12-30/RESULT.md)). Không phải nghiệm thu: dữ liệu mới vẫn từ cùng bộ sinh.

| Đánh giá | Coverage (≥ 0.72) | Selective risk (≤ 0.02) | Interception (≥ 0.98) |
|---|---|---|---|
| Fold ngoài (ước lượng quy trình) | 0.7840 | 0.0124 | 0.9962 |
| Mô hình đóng băng, bộ giả lập mới | 0.7744 | 0.0083 | 0.9987 |
| Cấu hình cuối trên OOF Train (dùng để chọn, lạc quan) | 0.7840 | 0.0117 | 0.9971 |
| Observed Test (chỉ mô tả) | 0.7800 | 0.0077 | 1.0000 |

Phiếu `wrong_mark` gần như luôn phải để người duyệt. Vai trò của từng thành phần, đo trên Train của lượt này và chỉ mô tả: [ablation](docs/evidence/ablation_2026-12-30/REPORT.md). Lượt ngay trước (2026-12-29, thiết kế cũ, dữ liệu 4.0 seed 20261230) **KHÔNG ĐẠT**: coverage 0.4954, selective risk 0.0277.

#### Lượt 2027-01-02 (cùng dữ liệu và mô hình, thêm luật ảnh mờ và nhiễu)

Commit `c47728f`, 25 phút: **ĐẠT** giới hạn kỹ thuật ở ước lượng quy trình ([hồ sơ](docs/evidence/RUN_2027-01-02.md)). Các file mô hình trùng SHA-256 với lượt 2026-12-30, nên chênh lệch là do luật mới.

| Đánh giá | Coverage (≥ 0.72) | Selective risk (≤ 0.02) | Interception (≥ 0.98) |
|---|---|---|---|
| Fold ngoài (ước lượng quy trình) | 0.7571 | 0.0091 | 0.9962 |
| Mô hình đóng băng, bộ giả lập mới | 0.7596 | 0.0100 | 0.9933 |
| Cấu hình cuối trên OOF Train (dùng để chọn, lạc quan) | 0.7571 | 0.0091 | 0.9971 |
| Observed Test (chỉ mô tả) | 0.7400 | 0.0027 | 1.0000 |

Ở OOF cuối, luật thêm 47 phiếu vào diện duyệt: máy vốn đọc sai 4 và đọc đúng 43.

Mô hình đóng băng có luật này được kiểm **một lần** trên 2500 phiếu giả lập mới, seed do PM chọn sau khi đóng băng ([kết quả](docs/evidence/frozen_test_2027-01-02/RESULT.md)). Điểm yếu: 10/1500 phiếu không hợp lệ được tự động nhận thành `valid`, và 12 trong 29 phiếu `wrong_mark` được tự động nhận là sai. Không phải nghiệm thu: dữ liệu mới vẫn từ cùng bộ sinh.

### MLOps tối thiểu

- `results/runs/<run_id>/manifest.json`: truy vết mã, cấu hình, dữ liệu và artifact của từng run.
- `results/metrics_log.json` và `check_drift()`: so độ chính xác out-of-fold trên Train của lần chạy mới với trung vị các lần trước, cảnh báo nếu giảm hơn 5 điểm.
- `monitor.psi()`: đo lệch phân phối đặc trưng giữa train và dữ liệu sản xuất. Chưa có dữ liệu sản xuất để chạy thật.
- `hashchain.json`: 1 block neo mã băm mô hình và manifest dữ liệu, rồi một block cho mỗi phiếu. `verify()` trả về `False` khi một block bị sửa.

## 2. Sổ cái blockchain (Hyperledger Fabric)

Chi tiết và trạng thái từng thành phần: [`modules/blockchain-ledger/README.md`](modules/blockchain-ledger/README.md).

Tóm tắt thiết kế:

- **Tổ chức (MSP):** `Org1MSP` (ban tổ chức, đăng ký mô hình), `Org2MSP` (tổ kiểm phiếu, ghi kết quả; đóng lô đang tắt), `Org3MSP` (giám sát, khóa expected set, xác minh). Chaincode kiểm tra MSP (`requireMSP`) **và** vai trò nghiệp vụ (`requireRole`, thuộc tính Fabric CA — hạ tầng cấp attribute chưa có trong repo). Riêng `RecordModelAnchor` hiện chỉ kiểm tra `Org1MSP`, chưa kiểm tra `role`.
- **Endorsement:** chaincode `OutOf(2, Org1MSP.peer, Org2MSP.peer, Org3MSP.peer)`; collection `BallotPrivate` đòi `AND('Org2MSP.peer','Org3MSP.peer')`, nên peer Org2 hoặc Org3 ngừng thì không ghi được phiếu (đã thấy khi dừng từng peer trên Fabric; chưa kiểm riêng chính sách collection, [hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md); [chi tiết](modules/blockchain-ledger/README.md)).
- **Ghi một lần:** `putNew`/`putNewPrivate` từ chối ghi đè khóa đã có.
- **Private data (WP-01):** collection `BallotPrivate` (chỉ Org2 và Org3 đọc/ghi) giữ bản ghi đầy đủ khóa bằng `pseudoID` ngẫu nhiên. Sổ cái công khai chỉ có cam kết (`ballotcommit:<commit>`), không có `pred`/`conf`/`imageSha256`/tên file.
- **Tập và lô (B02):** `RegisterExpectedBallots`/`LockExpectedSet` tạo expected set đã khóa. Theo thiết kế, `CommitBatch(batchID, setID, refsJSON)` ghi một đoạn liền nhau của tập (nhiều lô rời nhau cho một tập), đối chiếu với sổ cái và tự tính root/count; `VerifyBatch` tái tính độc lập. Merkle v2: domain-separated, lá lẻ không nhân đôi. Công cụ đối soát ngoại tuyến bản export B02 nằm ở `modules/blockchain-ledger/tools/reconcile_ledger.py` (chưa kiểm trên export Fabric thật).
- **⛔ Đang tắt cho đến B03:** `CommitBatch`, `AttestEmptySet` và `ProposeSupersedeExpectedSet` luôn trả lỗi `DISABLED_PENDING_B03_Q04`, nên bản này không đóng được lô nào. Gói `chaincode/ballot/b03prep/` mới chứa các hàm thuần có unit test; `main.go` chưa import. **Khóa tập không phải là phê duyệt** tập cuối cùng.
- Chi tiết thiết kế đầy đủ: [`modules/blockchain-ledger/README.md`](modules/blockchain-ledger/README.md).
- **Nền tảng:** Hyperledger Fabric 3.1.5, kênh `electionchannel`. Lượt chạy ngày 2027-01-02 dùng orderer Raft (1 node); cấu hình **SmartBFT 4 orderer** nằm ở [`modules/blockchain-ledger/network/bft/`](modules/blockchain-ledger/network/bft/) (**NOT RUN** trên Fabric thật). Module mô phỏng PBFT 3 pha cục bộ nằm ở `modules/ballot-validation-ai/src/pbft.py`.

### Trạng thái

| Thành phần | Trạng thái |
|---|---|
| Cây Merkle Go (`chaincode/ballot/merkle/`) | ✅ `go test ./merkle/` |
| Cây Merkle Python (`src/merkle.py`) | ✅ cùng vector với Go |
| Chaincode (`main.go`) | ⚠️ Biên dịch và `go test` chạy trong CI (stub giả). `go.mod` đặt `go 1.21.0` (đã hết hỗ trợ). `cc.Start()` chạy chế độ server khi có `CHAINCODE_SERVER_ADDRESS` và `CORE_CHAINCODE_ID_NAME` |
| Dockerfile chaincode | ✅ Đã build ngày 2027-01-02 trong lượt triển khai CCaaS ([hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md)) |
| Triển khai trên test-network | ⚠️ `deploy.sh` còn theo quy trình cũ (`package --lang golang`). CCaaS: `deploy_ccaas.sh` đã chạy ngày 2027-01-02 ([hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md)) |
| Kiểm thử trên mạng 3 tổ chức | ⚠️ Chạy tay ngày 2027-01-02, một máy, dữ liệu giả lập: ghi, đọc, đăng ký, khóa tập, endorsement và sửa dữ liệu tại một peer ([hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md)). Gửi kết quả của mô hình đóng băng, 2500 phiếu giả lập: PASS, một lần ([hồ sơ](docs/evidence/fabric_model_2027-01-02/REPORT.md)); kho chưa có lớp gửi giao dịch. Chưa kiểm Org1 không giữ private data; đóng lô đang tắt. Lần chạy cũ: các luồng ghi, đọc, endorsement, private data và VerifyBatch từng được báo là đã chạy trên máy phát triển với bản CCaaS chưa commit, trước B03-FC. **HISTORICAL/UNVERIFIED (2026-12-23):** không có log hay commit, không phải bằng chứng. Chưa có kiểm thử tự động |
| Phân tích STRIDE | ⚠️ `docs/stride.md`: bản phân tích. Các kết quả trên mạng thật là HISTORICAL/UNVERIFIED; phần còn lại chỉ kiểm với stub giả hoặc chưa kiểm |
| PBFT, SmartBFT | ⚠️ Đã thêm cấu hình SmartBFT 4 orderer (`network/bft/`, **NOT RUN** trên Fabric thật) và module PBFT 3 pha cục bộ bằng Python (`src/pbft.py`, có unit test) |
| Đo TPS, độ trễ và kịch bản lỗi peer | ⚠️ Đã đo ngày 2027-01-02 trên một máy, một orderer ([hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md)); số chỉ đúng cho cấu hình đó. CI chỉ chạy test Node với gateway giả |
| Kịch bản nút độc hại, DoS | ❌ Chưa làm trên mạng Fabric thật (các ca Byzantine equivocation/tamper/forged MAC mới chỉ kiểm trong mô phỏng cục bộ `src/pbft.py`) |

### Chạy mạng Fabric (test-network)

```bash
# Gốc repo: sinh lô phiếu cho chaincode
cd modules/ballot-validation-ai && python main.py && cd -     # huấn luyện thật, cần văn bản PM cho phép (bước 5)

# Mạng 2 tổ chức rồi thêm Org3
cd "$HOME"
curl -sSLO https://raw.githubusercontent.com/hyperledger/fabric/v3.1.5/scripts/install-fabric.sh
bash install-fabric.sh --fabric-version 3.1.5 docker samples binary
# fabric-samples không có tag v3.x, nên lấy đúng commit đã đối chiếu
git -C "$HOME/fabric-samples" checkout 5789681b4f4d24e58fa40f19a69f5496892374b6
cd "$HOME/fabric-samples/test-network"
./network.sh up createChannel -c electionchannel -ca
(cd addOrg3 && ./addOrg3.sh up -c electionchannel -ca)

# Triển khai chaincode dạng CCaaS
cd /path/to/Electoral-System
FABRIC_SAMPLES=$HOME/fabric-samples modules/blockchain-ledger/network/deploy_ccaas.sh
```

Script giả định cấu trúc `organizations/` của fabric-samples v3.1.5. Không commit thư mục `organizations/`, khóa hay MSP.

Theo ghi chép cũ (HISTORICAL/UNVERIFIED, đánh dấu 2026-12-23 trên `48909f2`), bản CCaaS trên máy phát triển dùng `./network.sh deployCCAAS` với `connection.json`, `metadata.json` (type `ccaas`) và container chaincode trên mạng `fabric_test`. Bản đó không có trong repo; `network/deploy_ccaas.sh` được viết mới, đã chạy ngày 2027-01-02. `network/deploy.sh` (cách cũ): NOT RUN.

## 3. Chạy bằng Docker

Container này chỉ chạy pipeline Python, **chỉ trên CPU** (torch bản CPU). Image không có `git`, nên run trong container không ghi commit và in một dòng cảnh báo. Chạy từ thư mục gốc repo, sau khi đã sinh dữ liệu (bước 3) và tạo khóa ([README module AI](modules/ballot-validation-ai/README.md), mục 5). **NOT RUN**: image và các lệnh này chưa được kiểm chứng. Image chỉ dành cho x86-64: `requirements-torch.lock` không có hash aarch64, nên trên máy arm64 bước cài torch dự kiến sẽ bị từ chối.

```bash
docker build -t ballot-ai .
export BALLOT_SALT_KEY="$(cat "$HOME/ballot-key/salt.key")"
BALLOT_SECRETS_DIR=/electoral-local/secrets docker run --rm \
  -v ballot-local:/electoral-local \
  -v "$PWD/modules/ballot-validation-ai/data:/app/modules/ballot-validation-ai/data:ro" \
  -e BALLOT_SALT_KEY -e BALLOT_SECRETS_DIR ballot-ai
```

- `ballot-local` là volume có tên: khi còn trống, Docker chép chủ sở hữu (user 10001) và quyền 0700 của các thư mục trong image vào đó. Thư mục mount từ máy (bind mount) không được như vậy, nên `main.py` sẽ từ chối hoặc không ghi được.
- Kết quả, cache và kho mở cam kết nằm trong volume này và còn lại sau `--rm`. Xóa volume là mất chúng.
- `data/` được mount chỉ đọc; user 10001 phải đọc được các file.
- Hai biến được truyền theo tên, giá trị không nằm trên dòng lệnh `docker`. Người có quyền dùng Docker trên máy vẫn đọc được biến môi trường của container.
- `docker run` ở trên chạy `main.py`: **huấn luyện thật**, cần văn bản PM cho phép (bước 5). `results_dir` và `BALLOT_SECRETS_DIR` cần hệ thống file có hard link ([release notes](docs/release/RELEASE_NOTES.md) mục 10).

## 4. Giới hạn

- **Dữ liệu giả lập**, dễ tách hơn dữ liệu thật nhiều. Nhãn sinh bằng quy tắc vẽ, không do người gán nhãn.
- **Blockchain cục bộ** (`src/hashchain.py`) là chuỗi khối một node, chỉ để kiểm thử tính toàn vẹn logic.
- **Raft** (đã dùng trong lượt chạy 2027-01-02) không chịu được nút độc hại. Cấu hình **SmartBFT 4 orderer** cho Fabric 3.1.5 (`network/bft/`) đã viết nhưng **NOT RUN** trên mạng thật; `src/pbft.py` chỉ mô phỏng trong một tiến trình.
- **Sổ cái công khai**, theo thiết kế: về từng phiếu chỉ có cam kết và pseudoID ngẫu nhiên; ngoài ra có danh sách cam kết của từng tập, mã băm định danh của người đăng ký và người khóa, và hash mô hình. Thành viên kênh còn đọc được đối số, chứng thư người gửi giao dịch và hash của private data. Nhãn, độ tin cậy, hash ảnh và salt nằm trong private data của Org2 và Org3. Chưa kiểm trên Fabric thật việc Org1 không giữ private data. Commit cũ `ffe6f73` trong lịch sử kho vẫn có tên file cạnh nhãn, xem [release notes](docs/release/RELEASE_NOTES.md) mục 3.
- **MLOps** mới ở mức tối thiểu. CI chỉ chạy test. Chưa có DVC, MLflow, triển khai tự động.
- Chưa có web demo (`modules/election-server` đã bị xóa theo BD-01). TPS, độ trễ và ca dừng peer mới đo trên một máy, dữ liệu giả lập ([hồ sơ](docs/evidence/fabric_2027-01-02/REPORT.md)).
- `torch` cần kiểm tra wheel cho phiên bản Python đang dùng.
- **Chuỗi cung ứng còn mở:** hash của `torch==2.16.0+cpu` và digest của ba base image (`python:3.11-slim`, `golang:1.21-alpine`, `alpine:3.19`) đã ghim ngày 2026-12-27. Còn lại: `docker build` của `Dockerfile` gốc **NOT RUN** (image chaincode đã build ngày 2027-01-02); kiểm lỗ hổng của module Go **NOT RUN**; `go.mod` dùng Go `1.21.0` (đã hết hỗ trợ). Image ghim digest không tự nhận bản vá bảo mật của base image, phải thay digest có chủ ý. Chi tiết và cách thay: [`docs/audit/supply_chain_pins_pending.md`](docs/audit/supply_chain_pins_pending.md).

## Tài liệu

- `docs/release/RELEASE_NOTES.md`: bản nháp release notes, trạng thái nghiệm thu và rủi ro WP-07.
- `docs/audit/phase1_status.md`: trạng thái safeguard Phase 1 và các quyết định PM còn treo.
- `docs/audit/ballotcnn_stall_2026-12-26.md`: chẩn đoán hiện tượng `BallotCNN` dừng học.
- `docs/audit/supply_chain_pins_pending.md`: hash torch và digest base image đã ghim, cách thay, và phần còn NOT RUN.
- `docs/evidence/RUN_2027-01-02.md`: hồ sơ lượt huấn luyện mới nhất (dữ liệu 4.0, có luật ảnh mờ và nhiễu).
- `docs/evidence/frozen_test_2027-01-02/RESULT.md`: kết quả kiểm một lần mô hình đóng băng trên bộ giả lập mới.
- `docs/evidence/ablation_2026-12-30/REPORT.md`: ablation study trên tập Train của lượt 2026-12-30.
- `docs/evidence/fabric_2027-01-02/REPORT.md`: hồ sơ triển khai CCaaS, benchmark và kiểm thử lỗi trên mạng Fabric 3 tổ chức.
- `docs/evidence/fabric_model_2027-01-02/REPORT.md`: hồ sơ gửi 2500 phiếu từ mô hình đóng băng lên mạng Fabric cục bộ.
- `docs/design/ledger_b03_b04_prep.md`: thiết kế các hàm chuẩn bị B03/B04/Q3.22 (`b03prep`).
- `docs/design/stray_flag_fix.md`: thiết kế luật ảnh thay StrayNet.
- `docs/stride.md`: phân tích STRIDE tầng sổ cái.
- `modules/blockchain-ledger/README.md`: chi tiết blockchain.
- `modules/blockchain-ledger/network/bft/README.md`: cấu hình và hướng dẫn chạy cụm orderer SmartBFT (`NOT RUN`).
- `modules/ballot-validation-ai/README.md`: chi tiết pipeline AI.
