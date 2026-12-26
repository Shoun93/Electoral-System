#!/usr/bin/env bash
# NOT RUN. CHƯA KIỂM THỬ: chưa chạy với Docker hay Fabric.
# Triển khai chaincode ballot dạng chaincode-as-a-service (CCaaS) lên electionchannel của fabric-samples/test-network
# 3 tổ chức. Cách dùng: FABRIC_SAMPLES=~/fabric-samples deploy_ccaas.sh [sequence, mặc định 1]
# Không xóa mạng, kênh, volume hay container; chỉ xóa thư mục tạm của chính script.
set -euo pipefail

SEQUENCE=${1:-1}
FABRIC_SAMPLES=${FABRIC_SAMPLES:-$HOME/fabric-samples}
DOCKER_NETWORK=${DOCKER_NETWORK:-fabric_test}
CHANNEL=electionchannel
CC=ballot
PORT=9999
HERE="$(cd "$(dirname "$0")" && pwd)"
CC_DIR="$(cd "$HERE/../chaincode/ballot" && pwd)"
COLL="$CC_DIR/collections.json"
POLICY="OutOf(2,'Org1MSP.peer','Org2MSP.peer','Org3MSP.peer')"
ORGS="1 2 3"
IMAGE="$CC-ccaas:seq$SEQUENCE"
TEST_NET="$FABRIC_SAMPLES/test-network"
ORDERER_CA="$TEST_NET/organizations/ordererOrganizations/example.com/orderers/orderer.example.com/msp/tlscacerts/tlsca.example.com-cert.pem"

export PATH="$FABRIC_SAMPLES/bin:$PATH"
export FABRIC_CFG_PATH="$FABRIC_SAMPLES/config"

port_of() { case $1 in 1) echo 7051 ;; 2) echo 9051 ;; 3) echo 11051 ;; esac; }
peer_tls() { echo "$TEST_NET/organizations/peerOrganizations/org$1.example.com/peers/peer0.org$1.example.com/tls/ca.crt"; }
admin_msp() { echo "$TEST_NET/organizations/peerOrganizations/org$1.example.com/users/Admin@org$1.example.com/msp"; }

# Kiểm tra hết trước khi làm gì, và liệt kê mọi thứ còn thiếu.
missing=()
[[ $SEQUENCE =~ ^[1-9][0-9]*$ ]] || missing+=("sequence must be a positive integer, got '$SEQUENCE'")
for tool in peer docker tar gzip sed; do
  command -v "$tool" >/dev/null 2>&1 || missing+=("tool: $tool")
done
[[ -f $FABRIC_CFG_PATH/core.yaml ]] || missing+=("file: $FABRIC_CFG_PATH/core.yaml (set FABRIC_SAMPLES)")
[[ -f $ORDERER_CA ]] || missing+=("file: $ORDERER_CA (network up?)")
for org in $ORGS; do
  [[ -f $(peer_tls "$org") ]] || missing+=("file: $(peer_tls "$org")")
  [[ -d $(admin_msp "$org") ]] || missing+=("folder: $(admin_msp "$org")")
done
if command -v docker >/dev/null 2>&1; then
  docker network inspect "$DOCKER_NETWORK" >/dev/null 2>&1 || missing+=("docker network $DOCKER_NETWORK (daemon and test-network up?)")
fi
if ((${#missing[@]})); then
  printf 'missing: %s\n' "${missing[@]}" >&2
  exit 1
fi

as_org() {  # as_org <số tổ chức> ; đặt biến môi trường để gọi peer với danh tính Admin của tổ chức đó
  export CORE_PEER_TLS_ENABLED=true
  export CORE_PEER_LOCALMSPID="Org$1MSP"
  CORE_PEER_TLS_ROOTCERT_FILE="$(peer_tls "$1")"
  CORE_PEER_MSPCONFIGPATH="$(admin_msp "$1")"
  CORE_PEER_ADDRESS="localhost:$(port_of "$1")"
  export CORE_PEER_TLS_ROOTCERT_FILE CORE_PEER_MSPCONFIGPATH CORE_PEER_ADDRESS
}

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

docker build -t "$IMAGE" "$CC_DIR"
image_id="$(docker image inspect -f '{{.Id}}' "$IMAGE")"

# Mỗi tổ chức một gói với địa chỉ container riêng, nên mỗi tổ chức có một package ID. Không dùng mẫu {{.peername}}:
# compose của Org3 trong test-network khai peername là peer0org1.
declare -A PKG_ID
for org in $ORGS; do
  name="$CC-ccaas-org$org-seq$SEQUENCE"
  dir="$TMP/org$org"
  mkdir -p "$dir"
  sed "s/@ADDRESS@/$name:$PORT/" "$HERE/ccaas/connection.json.template" >"$dir/connection.json"
  cp "$HERE/ccaas/metadata.json" "$dir/metadata.json"
  # Thời gian, chủ sở hữu và quyền cố định để cùng nội dung cho cùng package ID.
  repro=(--owner=0 --group=0 --numeric-owner --mtime=@0 --mode=0644)
  tar "${repro[@]}" -C "$dir" -cf - connection.json | gzip -n >"$dir/code.tar.gz"
  tar "${repro[@]}" -C "$dir" -cf - metadata.json code.tar.gz | gzip -n >"$dir/$CC.tar.gz"

  as_org "$org"
  PKG_ID[$org]="$(peer lifecycle chaincode calculatepackageid "$dir/$CC.tar.gz")"
  installed="$(peer lifecycle chaincode queryinstalled)"
  if [[ $installed != *"${PKG_ID[$org]}"* ]]; then
    peer lifecycle chaincode install "$dir/$CC.tar.gz"
  fi

  if docker container inspect "$name" >/dev/null 2>&1; then
    state="$(docker container inspect -f '{{.Image}} {{range .Config.Env}}{{println .}}{{end}}' "$name")"
    if [[ $state != "$image_id "*"CORE_CHAINCODE_ID_NAME=${PKG_ID[$org]}"* ]]; then
      echo "container $name has another image or package ID; remove that container yourself and run again, or use the next sequence after a commit" >&2
      exit 1
    fi
    docker start "$name" >/dev/null  # container đang chạy thì lệnh này không đổi gì
  else
    docker run -d --name "$name" --network "$DOCKER_NETWORK" \
      -e CHAINCODE_SERVER_ADDRESS="0.0.0.0:$PORT" -e CORE_CHAINCODE_ID_NAME="${PKG_ID[$org]}" "$IMAGE"
  fi
  echo "org$org: package ID ${PKG_ID[$org]}, container $name"
done

definition=(-o localhost:7050 --ordererTLSHostnameOverride orderer.example.com --tls --cafile "$ORDERER_CA"
  --channelID "$CHANNEL" --name "$CC" --version 1.0 --sequence "$SEQUENCE"
  --signature-policy "$POLICY" --collections-config "$COLL")

for org in $ORGS; do
  as_org "$org"
  # Chạy lại sau lần dở dang: Fabric từ chối phê duyệt trùng nội dung, coi là đã xong. Lỗi khác thì dừng.
  if out="$(peer lifecycle chaincode approveformyorg "${definition[@]}" --package-id "${PKG_ID[$org]}" 2>&1)"; then
    printf '%s\n' "$out"
  elif [[ $out == *"redefine uncommitted sequence ($SEQUENCE) for namespace $CC with unchanged content"* ]] ||
    [[ $out == *"redefine the current committed sequence ($SEQUENCE) for namespace $CC"* && $out != *"different parameters"* ]]; then
    echo "org$org: already approved with the same content"
  else
    printf '%s\n' "$out" >&2
    exit 1
  fi
done

endorsers=()
for org in $ORGS; do
  endorsers+=(--peerAddresses "localhost:$(port_of "$org")" --tlsRootCertFiles "$(peer_tls "$org")")
done
as_org 2
committed="$(peer lifecycle chaincode querycommitted --channelID "$CHANNEL" --name "$CC" 2>/dev/null || true)"
if [[ $committed != *"Sequence: $SEQUENCE,"* ]]; then
  peer lifecycle chaincode commit "${definition[@]}" "${endorsers[@]}"
fi
peer lifecycle chaincode querycommitted --channelID "$CHANNEL" --name "$CC"
