#!/usr/bin/env bash
# NOT RUN. CHƯA KIỂM THỬ: chưa chạy với Docker hay Fabric 3.1.5.
# Khởi tạo cụm 4 orderer SmartBFT (n=4, f=1), tạo genesis block cho electionchannel
# (profile ElectionBFTChannel), join 4 orderer qua osnadmin và join peer0 của Org1..Org3.
# Không xóa mạng, kênh, volume hay container; chỉ xóa thư mục tạm của chính script.
set -euo pipefail

FABRIC_SAMPLES=${FABRIC_SAMPLES:-$HOME/fabric-samples}
DOCKER_NETWORK=${DOCKER_NETWORK:-fabric_test}
CHANNEL=${CHANNEL:-electionchannel}
BFT_OUT=${BFT_OUT:-$HOME/electoral-bft-local}
HERE="$(cd "$(dirname "$0")" && pwd)"
TEST_NET="$FABRIC_SAMPLES/test-network"
TEST_NETWORK_ORGS="$TEST_NET/organizations"

export PATH="$FABRIC_SAMPLES/bin:$PATH"
export FABRIC_CFG_PATH="$FABRIC_SAMPLES/config"
export BFT_OUT TEST_NETWORK_ORGS

# Kiểm tra toàn bộ công cụ và đầu vào trước khi tạo hoặc chạy bất cứ thứ gì.
missing=()
for tool in cryptogen configtxgen osnadmin peer docker envsubst; do
  command -v "$tool" >/dev/null 2>&1 || missing+=("tool: $tool")
done
[[ -f $FABRIC_CFG_PATH/core.yaml ]] || missing+=("file: $FABRIC_CFG_PATH/core.yaml (set FABRIC_SAMPLES)")
for org in 1 2 3; do
  [[ -d $TEST_NETWORK_ORGS/peerOrganizations/org$org.example.com/msp ]] || missing+=("folder: org$org MSP (test-network up?)")
  [[ -f $TEST_NETWORK_ORGS/peerOrganizations/org$org.example.com/peers/peer0.org$org.example.com/tls/ca.crt ]] || missing+=("file: org$org peer TLS CA")
done
if command -v docker >/dev/null 2>&1; then
  docker network inspect "$DOCKER_NETWORK" >/dev/null 2>&1 || missing+=("docker network $DOCKER_NETWORK")
fi
if ((${#missing[@]})); then
  printf 'missing: %s\n' "${missing[@]}" >&2
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$BFT_OUT/organizations" "$BFT_OUT/channel-artifacts"

if [[ ! -d $BFT_OUT/organizations/ordererOrganizations/example.com ]]; then
  cryptogen generate \
    --config="$HERE/crypto-config-orderer-bft.yaml" \
    --output="$BFT_OUT/organizations"
fi

# Render configtx.yaml với đường dẫn thực tế (đặt ở BFT_OUT để configtxgen đọc đường dẫn tương đối ./organizations).
envsubst '$TEST_NETWORK_ORGS' <"$HERE/configtx.yaml" >"$BFT_OUT/configtx.yaml"

docker compose -f "$HERE/compose-bft-orderers.yaml" up -d

BLOCK="$BFT_OUT/channel-artifacts/${CHANNEL}.block"
configtxgen -configPath "$BFT_OUT" \
  -profile ElectionBFTChannel \
  -outputBlock "$BLOCK" \
  -channelID "$CHANNEL"

admin_port_of() { case $1 in 1) echo 7053 ;; 2) echo 7055 ;; 3) echo 7057 ;; 4) echo 7059 ;; esac; }
peer_port_of() { case $1 in 1) echo 7051 ;; 2) echo 9051 ;; 3) echo 11051 ;; esac; }

for idx in 1 2 3 4; do
  o_tls="$BFT_OUT/organizations/ordererOrganizations/example.com/orderers/orderer${idx}.example.com/tls"
  osnadmin channel join \
    --channelID "$CHANNEL" \
    --config-block "$BLOCK" \
    -o "localhost:$(admin_port_of "$idx")" \
    --ca-file "$o_tls/ca.crt" \
    --client-cert "$o_tls/server.crt" \
    --client-key "$o_tls/server.key"
done

for org in 1 2 3; do
  base="$TEST_NETWORK_ORGS/peerOrganizations/org$org.example.com"
  export CORE_PEER_TLS_ENABLED=true
  export CORE_PEER_LOCALMSPID="Org${org}MSP"
  export CORE_PEER_TLS_ROOTCERT_FILE="$base/peers/peer0.org$org.example.com/tls/ca.crt"
  export CORE_PEER_MSPCONFIGPATH="$base/users/Admin@org$org.example.com/msp"
  export CORE_PEER_ADDRESS="localhost:$(peer_port_of "$org")"
  peer channel join -b "$BLOCK"
done

echo "Đã tạo kênh SmartBFT $CHANNEL với 4 orderer (n=4, f=1) tại $BFT_OUT."
echo "Bước tiếp: chạy deploy_ccaas_bft.sh (cũng cần BFT_OUT=$BFT_OUT)."
