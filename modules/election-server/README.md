# election-server: máy chủ bầu cử KND

Đặt thư mục này tại `modules/election-server/` (cạnh `ballot-validation-ai/`). Máy chủ import `merkle.py` và `hashchain.py` từ `../ballot-validation-ai/src`.

## Chạy (Windows PowerShell)

```powershell
cd modules\election-server
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn main:app --port 8000
```

Mở `http://localhost:8000`. Kiểm thử: `.venv\Scripts\python.exe -m unittest discover -s tests -v`.
Nếu `pip install` lỗi ở `opencv-python-headless` hoặc `numpy`, bỏ hai dòng đó khỏi `requirements.txt`: bầu cử điện tử vẫn chạy, chỉ chế độ quét giấy báo chưa cài thư viện.
Thêm `modules/election-server/data/` vào `.gitignore`.

## Hai chế độ

**Bầu cử điện tử:** cử tri bỏ phiếu trên điện thoại. Mỗi tài khoản một phiếu; danh sách người đã bỏ phiếu tách khỏi lá phiếu (chỉ có mã biên nhận). Kết quả ẩn đến khi đóng.

**Quét giấy:** người tạo cuộc bầu cử
1. Tạo cuộc bầu cử "Quét giấy / ảnh" -> màn quản lý mở ra.
2. Nhập tên các ứng viên (mỗi dòng một tên, đúng thứ tự trên phiếu), số lựa chọn tối đa, và tải **ảnh scan mẫu phiếu trống**. Hệ thống tự dò các ô vuông trên mẫu (3, 5 ô hoặc bao nhiêu cũng được).
3. Tải nhiều ảnh phiếu cùng lúc, hoặc một tệp **ZIP** chứa các ảnh. Mỗi ảnh được căn chỉnh theo mẫu rồi phân loại: hợp lệ, trắng, gạch xóa, sai vị trí, chọn quá nhiều. Ca không chắc chắn chuyển sang **chờ xác minh**.
4. Màn quản lý liệt kê **phiếu không hợp lệ kèm lý do** (tên tệp, loại lỗi, giải thích, AI tự phân loại hay do ai xác minh). Danh sách này cũng nằm trong màn kết quả.
5. Người tạo xem ảnh gốc và chọn nhãn, ứng viên cho từng phiếu chờ xác minh. Quyết định được ghi kèm tên người xác minh.
6. Hết phiếu chờ thì bấm đóng để chốt kết quả. Gốc Merkle của toàn bộ phiếu (băm ảnh + nhãn cuối) được neo lên hash-chain (`data/chain.json`).

## Thử nhanh bằng phiếu mẫu của dự án (khi chưa có máy scan)
Từ thư mục gốc repo, trong PowerShell:
```powershell
modules\election-server\.venv\Scripts\python.exe -m pip install scikit-learn
modules\election-server\.venv\Scripts\python.exe modules\election-server\make_sample_template.py
modules\election-server\.venv\Scripts\python.exe dataset\generate_dataset.py --out sample_data --samples-per-class 6
Compress-Archive -Path sample_data\data\raw\*.png -DestinationPath sample_ballots.zip -Force
```
Ra `mau_phieu_trong.png` (ảnh mẫu) và `sample_ballots.zip` (30 phiếu). Nhãn thật của từng phiếu nằm ở `sample_data\data\labels\all.csv` để đối chiếu. Tên ứng viên theo thứ tự: Nguyễn Văn A, Trần Văn B, Lê Thị C, Lý Thị D, Nguyễn Thị E; chọn tối đa 3.

## Bộ phân loại: mô hình của dự án hay luật dự phòng

- **Mô hình của dự án** (`ballot-validation-ai`: CNN phát hiện dấu theo ô + C4.5 lai + ngưỡng tau, qua `bridge.py`): dùng khi cuộc bầu cử có **5 ô, chọn tối đa 3** (cấu hình mô hình được huấn luyện) và đã có `ballot-validation-ai\models\server\`. Để tạo: nhấp đúp **`train_models.bat`** (cài thư viện AI vào venv của máy chủ, rồi huấn luyện và lưu mô hình; có thể rất lâu trên CPU). Xong thì khởi động lại máy chủ. Màn quản lý ghi "Bộ phân loại: mô hình của dự án" và phiếu chờ xác minh ghi "Mô hình của dự án gợi ý".
- Mô hình nạp hoặc chạy lỗi thì máy chủ tự dùng luật dự phòng, in lỗi ra cửa sổ máy chủ và hiện lỗi đó ở màn quản lý (dòng đỏ).
- **Luật dự phòng** (`scan.py`): dùng cho mọi cấu hình khác (ví dụ 3 ô) hoặc khi chưa có mô hình. Màn quản lý ghi rõ đang dùng loại nào.
- Mô hình chưa hỗ trợ phiếu 3 ô: bộ sinh dữ liệu `dataset/generate_dataset.py` đang cố định 5 ô và tối đa 3 phiếu (nhiều chỗ như `integers(4, NC+1)` và `STRIKE_COUNT = 4`); cần tham số hóa rồi huấn luyện riêng cho cấu hình đó.
- Chẩn đoán một ảnh: `diagnose_scan.py` (xem đầu file).

## Bảo mật blockchain (mỗi cuộc bầu cử có một chuỗi riêng)

Dùng `Block` của `hashchain.py` (PoW nhẹ, độ khó 3) và `merkle.py` của dự án. Chuỗi lưu trong bảng `chain_blocks`, chỉ thêm không sửa:
1. **Block neo** (`model_anchor`): mã băm các tệp mô hình (`mark_cnn.pt`, `hybrid_c45.joblib`, `tau.json`) hoặc mã băm `scan.py` nếu dùng luật, cùng mã băm ảnh mẫu và cấu hình. Ghi lại mỗi khi mô hình thay đổi.
2. **Mỗi phiếu một block** (`ballot_classified`): mã giả danh của phiếu (không dùng tên tệp), nhãn hoặc `PENDING_REVIEW`, độ tin cậy, SHA-256 của ảnh, bộ phân loại đã dùng.
3. **Xác minh thủ công** thêm block `ballot_reviewed` (nhãn mới, mã người xác minh). Block cũ không bị sửa nên lịch sử còn đủ.
4. **Block chốt** (`election_close`): gốc Merkle của mọi phiếu tính bằng `merkle.root` (v2, domain-separated, tương thích với `modules/ballot-validation-ai/src/merkle.py`).

Màn quản lý và màn kết quả có thẻ **Bảo mật blockchain**: kiểm tra chuỗi (băm lại, liên kết, độ khó), đối chiếu nhãn và mã ảnh trong cơ sở dữ liệu với chuỗi, **kiểm tra sâu** (băm lại từng ảnh gốc), kiểm tra gốc Merkle, **mô phỏng sửa dữ liệu** trên bản sao, tải chuỗi JSON (đọc được bằng `HashChain.load`) và tải lô Merkle cho `CommitBatch` / `VerifyBatch` của Fabric.

Giới hạn: chuỗi nằm trên cùng máy chủ, nên chỉ phát hiện được sửa đổi sau khi ghi, không ngăn được quản trị viên viết lại cả cơ sở dữ liệu và chuỗi; muốn vậy cần neo gốc Merkle ra ngoài (ví dụ chaincode Fabric trong `modules/blockchain-ledger`, chưa nối ở bản này).

## API (dưới `/api`, cần `Authorization: Bearer <token>` trừ đăng ký và đăng nhập)
`POST /register /login`, `GET /me /elections`, `POST /elections /elections/join`, `POST /elections/{id}/vote /close`, `GET /elections/{id}/results /verify/{receipt}`;
quét giấy: `POST /elections/{id}/scan/config /scan/images`, `POST /elections/{id}/scan/archive` (ZIP), `GET /elections/{id}/scan`, `GET /scan/ballots/{id}/image`, `POST /scan/ballots/{id}/review`.

## Giới hạn, cần đọc trước khi tin kết quả
- **Bộ phân loại ảnh mới chỉ được thử trên ảnh giả lập** (`tests/synth.py`: 3 và 5 ô, xoay ±2°, mờ, nhiễu, đổi độ phân giải). Trên đó không có phiếu nào bị phân loại sai tự động, nhưng khoảng một nửa phiếu "sai vị trí" bị chuyển sang chờ xác minh. Ảnh giả lập do cùng tác giả viết nên con số này lạc quan. Cần scan khoảng 100 phiếu thật, gán nhãn tay và đo lại.
- `bridge.py` (nối tới mô hình của dự án) **chưa được chạy thử** ở nơi soạn mã vì không có torch; luật dự phòng thì đã chạy trên ảnh giả lập. Mô hình của dự án chỉ được huấn luyện trên mẫu "thẻ cử tri" giả lập; đặt lên phiếu có bố cục khác, độ chính xác chưa được kiểm chứng.
- Ngưỡng độ tin cậy chưa hiệu chỉnh. Gạch xóa nhẹ, dấu mờ, phiếu in lệch ô có thể bị bỏ sót hoặc chuyển sang xác minh.
- Chỉ người tạo cuộc bầu cử xác minh phiếu; chưa có vai trò người kiểm phiếu riêng, nên người tạo có thể tải ảnh giả. Blockchain chỉ chứng minh dữ liệu không bị sửa sau khi chốt.
- Chưa nhận PDF nhiều trang (ZIP ảnh thì nhận), chưa sửa vị trí ô bằng tay, chưa có màn Thông báo thật.
- NFC CCCD là hiệu ứng giả lập. Chưa có danh sách cử tri. Quản trị viên máy chủ xem được cơ sở dữ liệu, nên chưa phải bầu cử mật mã đầu cuối. Chạy HTTP thường.
- Bộ kiểm thử `tests/test_api.py` chưa được chạy thật ở nơi soạn mã (không cài được FastAPI). Phần phân loại ảnh (`scan.py`) đã chạy thật trên ảnh giả lập.
