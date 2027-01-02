# Cụm orderer SmartBFT cho Hyperledger Fabric 3.1.5 (`NOT RUN`)

Thư mục này chứa cấu hình **SmartBFT** (thuật toán đồng thuận BFT tích hợp trong Hyperledger Fabric 3.x)
với **4 orderer** ($n = 3f + 1 = 4$, chịu tối đa $f = 1$ orderer sập hoặc độc hại) cho kênh `electionchannel`.

> **Trạng thái: `NOT RUN`.** Các file YAML và script bash trong thư mục này mới được kiểm tra tĩnh bằng
> `modules/ballot-validation-ai/tests/test_bft_config.py`, **chưa từng chạy trên mạng Fabric 3.1.5 thật**.
> Không được viết báo cáo hoặc tuyên bố hệ thống đã kiểm chứng đồng thuận BFT trên Fabric cho tới khi có log chạy thật.

## Danh sách file

| File | Vai trò |
|---|---|
| `configtx.yaml` | Hồ sơ kênh `ElectionBFTChannel` với `OrdererType: BFT`, capability `V3_0`, `SmartBFT` và 4 `ConsenterMapping` |
| `crypto-config-orderer-bft.yaml` | Mẫu `cryptogen` sinh MSP/TLS cho `orderer1..4.example.com` (đầu ra nằm ngoài Git tại `$BFT_OUT`) |
| `compose-bft-orderers.yaml` | Docker Compose chạy 4 container `hyperledger/fabric-orderer:3.1.5` trên mạng `fabric_test` |
| `setup_bft_channel.sh` | Sinh vật liệu crypto, bật 4 orderer, tạo block kênh, join orderer (`osnadmin`) và `peer0.org1..3` |
| `deploy_ccaas_bft.sh` | Triển khai chaincode `ballot` dạng CCaaS lên kênh BFT (cùng `POLICY` và `collections.json` với `deploy_ccaas.sh`) |

## Phân bổ cổng

| Orderer | General | Admin (`osnadmin`) | Cluster (SmartBFT) |
|---|---:|---:|---:|
| `orderer1.example.com` | 7050 | 7053 | 7060 |
| `orderer2.example.com` | 7052 | 7055 | 7062 |
| `orderer3.example.com` | 7054 | 7057 | 7064 |
| `orderer4.example.com` | 7056 | 7059 | 7066 |

> Lưu ý: cổng `7050` trùng với orderer Raft mặc định của `test-network`. Chỉ chạy kênh BFT trên mạng peer **không** bật
> orderer Raft mặc định (hoặc tự tạo mạng peer riêng của Org1/Org2/Org3).

## Hướng dẫn chạy (Linux / WSL2 có Docker & Fabric 3.1.5)

```bash
export FABRIC_SAMPLES=$HOME/fabric-samples
export BFT_OUT=$HOME/electoral-bft-local        # ngoài Git; không commit khóa/MSP
export REPO=/path/to/Electoral-System

"$REPO/modules/blockchain-ledger/network/bft/setup_bft_channel.sh"
"$REPO/modules/blockchain-ledger/network/bft/deploy_ccaas_bft.sh" 1
```

## Kịch bản kiểm chứng chịu lỗi dự kiến (`NOT RUN`)

1. **Bình thường (4/4 orderer hoạt động):** gửi giao dịch `RecordBallot` qua `orderer1.example.com:7050`, xác nhận commit trên cả 3 peer.
2. **Dừng 1 orderer (`f = 1`):** `docker stop orderer1.example.com`, gửi giao dịch qua `orderer2.example.com:7052` — kỳ vọng SmartBFT đổi leader và tiếp tục commit (quorum 3/4).
3. **Dừng 2 orderer (`> f`):** `docker stop orderer2.example.com` — kỳ vọng hệ thống **dừng nhận block mới an toàn** (chỉ còn 2/4 < quorum 3/4, không phân nhánh).
4. Khởi động lại orderer đã dừng để kiểm tra đồng bộ (`SyncOnStart: true`).

Tham khảo tài liệu chính thức Hyperledger Fabric v3.1.5:
- [Ordering service](https://github.com/hyperledger/fabric/blob/v3.1.5/docs/source/orderer/ordering_service.md)
- [BFT configuration](https://github.com/hyperledger/fabric/blob/v3.1.5/docs/source/bft_configuration.md)
