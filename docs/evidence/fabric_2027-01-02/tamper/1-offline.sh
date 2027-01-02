set -e; S="$(cd "$(dirname "$0")" && pwd)"; W=~/tamper-20270102; source ~/fabric-env.sh; cd $W; mkdir -p raw
PYTHONPATH=$S PYTHONDONTWRITEBYTECODE=1 python3 - <<'P'
import random; from blocks import *
b=open("org2.blockfile","rb").read(); B=parse(b); C=sorted(set(c for _,c in commits(b,B))); print("khối",len(B),"phiếu",len(C),"lỗi chuỗi",check(b,B))
L=random.Random(20270102).sample(C,30); w=lambda f,k: open(f,"w").write("".join(f"{k(i)} {c}\n" for i,c in enumerate(L)))
w("list.txt",lambda i:("edit","delete","read")[i//10]); w("control.txt",lambda i:"control")
P
echo "B0:"; node $S/probe.js read control.txt raw/B0.json
docker stop peer0.org1.example.com
docker run --rm -v compose_peer0.org1.example.com:/v:ro busybox tar -cf - -C /v . > org1-backup.tar; sha256sum org1-backup.tar | tee raw/org1-backup.sha256
rm -rf base; mkdir base; tar -xf org1-backup.tar -C base; ls -l base/ledgersData/chains/chains/electionchannel; cmp base/ledgersData/chains/chains/electionchannel/blockfile_000000 org2.blockfile && echo giong_org2 || true
time PYTHONDONTWRITEBYTECODE=1 python3 $S/offline.py $W/base org2.blockfile org3.blockfile $FABRIC_SAMPLES/bin/ledgerutil /dev/shm/tamper raw/A.json
rm -rf /dev/shm/tamper
