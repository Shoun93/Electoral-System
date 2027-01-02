# Chaincode trên mạng Fabric 3 tổ chức, 2027-01-02

**Đánh giá kỹ thuật trên dữ liệu giả lập.** Không phải nghiệm thu, không áp dụng cho bầu cử thật.
The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.

PM triển khai và chạy đo; một agent đọc kết quả, đếm lại từ log của ba peer và chạy phần sửa dữ liệu (PM cho phép).
Mã chạy: `1f3cc81`; `modules/blockchain-ledger` giống `a410cd2`. Fabric 3.1.5, fabric-samples `5789681`, Docker 29.8.2, WSL2 (hai phiên bản giữa đọc trên máy, không có trong file thô).
Một máy, 3 tổ chức mỗi tổ chức một peer, một orderer Raft, LevelDB, chaincode dạng CCaaS không TLS.

## Kết quả

| Việc | Trạng thái | Kết quả |
|---|---|---|
| `deploy_ccaas.sh` | PASS | ba tổ chức cài và phê duyệt, commit `sequence 1` |
| `bench.js` | PASS | 5.400/5.400 `RecordBallot`, 120/120 `RegisterExpectedBallots`, 120/120 `LockExpectedSet` |
| `faults.js --case org1-read` | PASS | Org3 đọc được `true`; Org1 bị chaincode từ chối |
| `faults.js --case org2-only` | PASS | `ENDORSEMENT_POLICY_FAILURE` ở bước commit |
| `faults.js --case org2-down`, `org3-down` | PASS | không ghi được phiếu; gateway không tìm được peer của tổ chức đã dừng |
| Ba sổ cái | PASS | 585 khối, `commitHash` trùng nhau ở mọi khối; đủ 5.660 giao dịch của lượt đo (5.640 ở trên và 20 khởi động), đếm theo thời gian trong log gốc |
| Sửa dữ liệu tại peer Org1 | PASS | [báo cáo riêng](tamper/REPORT.md) |

## Số đo

`bench.js --sets 10 --concurrency 10`, 12 lượt (tập 10, 20, 50, 100 phiếu, mỗi cỡ 3 lần), file `raw/benchmark-eab1c17e92890824.json`:

| Hàm | TPS: nhỏ nhất, trung vị, lớn nhất | Trung vị của độ trễ p50 |
|---|---|---|
| `RecordBallot` | 60,8; 83,0; 91,6 | 119 ms |
| `RegisterExpectedBallots` | 12,5; 39,4; 72,5 | 256 ms |
| `LockExpectedSet` | 25,8; 62,4; 83,5 | 151 ms |

- Chỉ đúng cho máy này, 10 yêu cầu song song, khối 10 giao dịch. Mọi nút và client dùng chung CPU. Không suy ra được năng lực khi bầu cử thật.
- Hai hàm sau chỉ có 10 giao dịch mỗi lượt.
- `raw/benchmark-18721e00bcbf3277.json` là lượt thử 10 phiếu. TPS 2,4 của nó do chờ cắt khối 2 giây, không dùng làm số đo.

## Chưa chứng minh
- `org1-read` chỉ kiểm chặn trong chaincode. Chưa kiểm Org1 không giữ private data (phép so CouchDB trong README sổ cái: NOT RUN).
- Hai ca dừng peer không phải phép kiểm riêng cho chính sách endorsement: gateway dừng ở bước tìm peer. `org2-only` cũng thiếu chữ ký theo `OutOf(2)`, nên chưa tách riêng được chính sách `AND(Org2, Org3)` của collection.
- NOT RUN: nhiều máy, nhiều orderer với chaincode này, nút độc hại, DoS, kết quả từ mô hình AI (sau đó đã chạy một lần, [hồ sơ riêng](../fabric_model_2027-01-02/REPORT.md)), `deploy.sh`, các test T-ACF-07, T-ACF-10, T-ACF-11, T-DCF-09.
- NOT_IMPLEMENTED: PBFT, SmartBFT. BLOCKED (B03): `CommitBatch`.

## Chữ ký rủi ro WP-07
PM ký lại ngày 2027-01-02, 08:10 giờ Việt Nam, chỉ cho lần triển khai này, trên máy cá nhân, chỉ dữ liệu giả lập. Chaincode được triển khai lúc
08:01, nên chữ ký có **sau** khi triển khai. Chưa có ghi nhận đã xem lại mục 10, 13, 14, 16 của gói như release notes yêu cầu.

`raw/committed_blocks.csv`: số giao dịch và `commitHash` từng khối, lấy từ log của peer; ba peer cho cùng nội dung.
