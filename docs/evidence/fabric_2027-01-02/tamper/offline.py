"""offline.py <bản sao production Org1> <blockfile Org2> <blockfile Org3> <ledgerutil> <thư mục làm việc> <kết quả.json>"""
import json, os, random, shutil, subprocess, sys
from blocks import *
base, f2, f3, tool, work, out = sys.argv[1:]; R = random.Random(20270102); REL = "ledgersData/chains/chains/electionchannel/blockfile_000000"
shutil.rmtree(work, ignore_errors=True); shutil.copytree(base, work + "/p"); F = f"{work}/p/{REL}"; orig = open(F, "rb").read(); B = parse(orig); N = [0]
o2, o3 = open(f2, "rb").read(), open(f3, "rb").read(); last = len(B) - 1; T2, T3 = [hh(o, parse(o)[last]).hex() for o in (o2, o3)]
def run(buf):
    open(F, "wb").write(buf); N[0] += 1; d = f"{work}/o{N[0]}"; os.mkdir(d)
    p = subprocess.run([tool, "verify", "-o", d, work + "/p"], capture_output=True, text=True); j = f"{d}/electionchannel_verification_result/blocks.json"
    try: bad = json.load(open(j))
    except Exception: bad = None
    return {"exit": p.returncode, "errors": bad, "msg": (p.stdout + p.stderr).strip()[-300:]}
res = {"blocks": len(B), "A0": run(orig) | {"own_check": check(orig, B), "tip_same": hh(orig, B[last]).hex() == T2 == T3}, "A1": [], "A2": [], "A3": []}
C = commits(orig, B); res["ballots_in_blocks"] = len(C); new = lambda: "%064x" % R.getrandbits(256)
for n, c in R.sample(C, 30):
    b = bytearray(orig); forge(b, B[n], c, new()); r = run(b); res["A1"].append({"block": n, "detected": bool(r["errors"]), "exact": [e["blockNum"] for e in r["errors"] or []] == [n], **r})
for z in ("header", "data", "meta"):
    for _ in range(20):
        k = B[R.randrange(1, last + 1)]; p = R.randrange(*k[z]); b = bytearray(orig); b[p] ^= 1 << R.randrange(8); r = run(b)
        res["A2"].append({"zone": z, "block": k["num"], "detected": bool(r["errors"]) or r["exit"] != 0, **r})
for n, c in R.sample(C, 10):
    b = bytearray(orig); forge(b, B[n], c, new()); rechain(b, B, n); r = run(b); t = hh(b, B[last]).hex()
    res["A3"].append({"block": n, "ledgerutil_detected": bool(r["errors"]) or r["exit"] != 0, "tip_differs": t != T2 and t != T3, **r})
json.dump(res, open(out, "w"), indent=1, ensure_ascii=False); s = lambda L, k="detected": f"{sum(x[k] for x in L)}/{len(L)}"
print("A0", res["A0"]); print("A1 phát hiện", s(res["A1"]), "đúng khối", s(res["A1"], "exact"))
for z in ("header", "data", "meta"): print("A2", z, s([x for x in res["A2"] if x["zone"] == z]))
print("A3 ledgerutil", s(res["A3"], "ledgerutil_detected"), "| so mã băm với Org2, Org3", s(res["A3"], "tip_differs"))
