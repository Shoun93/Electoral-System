S="$(cd "$(dirname "$0")" && pwd)"; W=~/tamper-20270102; source ~/fabric-env.sh; cd $W; P=peer0.org1.example.com; V=compose_$P; export PYTHONPATH=$S PYTHONDONTWRITEBYTECODE=1
echo "--- B1: lỗi khi xin Org1 và Org2 cùng ký"; python3 -c "
import json,collections
r=json.load(open('raw/B1.json')); [print(k,collections.Counter(x['sign12'][:230].replace(x['commit'],'<c>') for x in r if x['kind']==k)) for k in ('edit','delete')]; [print(k,next(x['read'] for x in r if x['kind']==k)) for k in ('edit','delete')]"
echo "--- B3: khối Org1 đã nhận sau khi sửa: $(grep -c 'Committed block' raw/B3-org1.log); số lần từ chối: $(grep -c 'could not be verified: Header.PreviousHash' raw/B3-org1.log)"
echo "--- B1, B2: log có dấu hiệu tự phát hiện?"; grep -iE "mismatch|tamper|corrupt|could not be verified" raw/B1-org1.log raw/B2-org1.log | head -3
docker stop $P >/dev/null; docker run --rm -v $V:/v -v $W:/w:ro busybox sh -c 'rm -rf /v/* && tar -xf /w/org1-backup.tar -C /v'; docker start $P >/dev/null
H() { docker logs $1 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | grep "Committed block" | tail -1 | grep -oE 'block \[[0-9]+\]'; }
for i in $(seq 30); do sleep 1; [ "$(H $P)" = "$(H peer0.org2.example.com)" ] && break; done; echo "bắt kịp sau khoảng ${i}s: Org1 $(H $P), Org2 $(H peer0.org2.example.com), Org3 $(H peer0.org3.example.com)"
for o in 1 2 3; do (rm -rf f$o fo$o; mkdir f$o fo$o; docker run --rm -v compose_peer0.org$o.example.com:/v:ro busybox tar -cf - -C /v ledgersData/chains | tar -xf - -C f$o; $FABRIC_SAMPLES/bin/ledgerutil verify -o fo$o f$o > raw/B4-org$o-verify.txt 2>&1; echo "Org$o: $(tail -1 raw/B4-org$o-verify.txt)") & done; wait
python3 - <<'PY'
from blocks import *
r=[]
for o in "123": b=open(f"f{o}/ledgersData/chains/chains/electionchannel/blockfile_000000","rb").read(); B=parse(b); r.append([hh(b,k).hex() for k in B]); print("Org",o,"khối",len(B),"mã băm khối cuối",r[-1][-1][:16],"lỗi",check(b,B))
print("ba sổ cái trùng mọi khối:", r[0]==r[1]==r[2])
PY
rm -rf f1 f2 f3 fo1 fo2 fo3
node $S/probe.js read control.txt raw/B4.json
docker ps --format '{{.Names}} {{.Status}}' | grep -E "peer|orderer|ballot"; cp raw/* $S/raw/ 2>/dev/null || { mkdir -p $S/raw; cp raw/* $S/raw/; }; ls -la $W | head -20
