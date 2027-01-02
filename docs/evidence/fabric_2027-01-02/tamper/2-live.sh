S="$(cd "$(dirname "$0")" && pwd)"; W=~/tamper-20270102; source ~/fabric-env.sh; cd $W; P=peer0.org1.example.com; V=compose_$P; export PYTHONPATH=$S PYTHONDONTWRITEBYTECODE=1
LU=$FABRIC_SAMPLES/bin/ledgerutil; BF=ledgersData/chains/chains/electionchannel/blockfile_000000
clean() { docker stop $P >/dev/null; docker run --rm -v $V:/v -v $W:/w:ro busybox sh -c 'rm -rf /v/* && tar -xf /w/org1-backup.tar -C /v'; }
up() { T=$(date -u +%Y-%m-%dT%H:%M:%SZ); docker start $P >/dev/null; head -1 control.txt > one.txt; for i in $(seq 20); do sleep 1; node $S/probe.js read one.txt one.json 2>/dev/null | grep -q "Org1+Org2 ký được: 1/1" && break; done; echo "sẵn sàng sau $i lần thử"; }
logs() { docker logs --since $T $P 2>&1 | sed 's/\x1b\[[0-9;]*m//g' > raw/$1-org1.log; echo "trạng thái: $(docker inspect -f '{{.State.Status}} exit={{.State.ExitCode}}' $P)"; grep -E " (WARN|ERRO|PANI|FATA|panic)" raw/$1-org1.log | cut -c1-420 | tail -4; grep "Committed block" raw/$1-org1.log | tail -1 | cut -c1-130; }
verify() { rm -rf v_$1 vo_$1; mkdir v_$1 vo_$1; docker stop $P >/dev/null; docker run --rm -v $V:/v:ro busybox tar -cf - -C /v . | tar -xf - -C v_$1; $LU verify -o vo_$1 v_$1 2>&1 | tail -1; head -c 300 vo_$1/electionchannel_verification_result/blocks.json; echo; rm -rf v_$1; }
forge() { python3 - $1 $W <<'PY'
import sys,random; from blocks import *
b=bytearray(open("base/ledgersData/chains/chains/electionchannel/blockfile_000000","rb").read()); B=parse(b); R=random.Random(99); n,c=R.choice([x for x in commits(b,B) if 100<x[0]<500]); forge(b,B[n],c,"%064x"%R.getrandbits(256))
if sys.argv[1]=="rechain": rechain(b,B,n)
open("forged","wb").write(b); print("sửa khối",n,"kiểu",sys.argv[1],"| chuỗi tự khớp:",check(b,B)==[])
PY
docker run --rm -v $V:/v -v $W:/w:ro busybox sh -c "cat /w/forged > /v/$BF"; }
case $1 in
B1) clean; docker run --rm -v $V:/v -v $W:/w:ro busybox /w/statetamper /v/ledgersData/stateLeveldb /w/list.txt; up; node $S/probe.js read list.txt raw/B1.json; node $S/probe.js write 3 raw/B1-write.json; sleep 3; logs B1; verify B1;;
B2) clean; forge plain; up; node $S/probe.js write 3 raw/B2-write.json; sleep 3; logs B2; verify B2;;
B3) clean; forge rechain; up; node $S/probe.js write 3 raw/B3-write.json; sleep 5; logs B3;;
esac
