"""Chênh lệch từng phương án với full: bootstrap theo nhóm, ghép cặp, 2000 lần, seed 42. stats.py THƯ_MỤC"""
import collections, json, sys
import numpy as np
T = sys.argv[1]; L = ["valid", "blank", "erased", "wrong_mark", "multi_mark"]; d = np.load(T + "/train.npz"); y, g = d["y"], np.unique(d["g"], return_inverse=True)[1]
arms = ["full", "no_cnn", "no_manual", "two_class", "no_stray", "no_spill", "no_image_rules", "no_count_rule", "no_thresholds", "no_rules"]
A = {a: np.load(f"{T}/arm_{a}.npz") for a in arms}; bad = np.isin(y, [2, 3, 4]); G = g.max() + 1
def counts(a):
    """Số đếm theo nhóm: n, tự nhận, sai tự nhận, invalid, lọt, rồi bảng nhầm lẫn 5x5."""
    p, auto = A[a]["pred"], ~A[a]["pending"]; col = [np.ones(len(y)), auto, auto & (p != y), bad, bad & auto & (p == 0)] + [(y == i) & (p == j) for i in range(5) for j in range(5)]
    return np.stack([np.bincount(g, weights=c.astype(float), minlength=G) for c in col], 1)
def measures(c):
    n, au, w, b, lost = c[..., 0], c[..., 1], c[..., 2], c[..., 3], c[..., 4]; m = c[..., 5:].reshape(*c.shape[:-1], 5, 5); tp = np.einsum("...ii->...i", m)
    return np.stack([au / n, w / np.where(au > 0, au, np.nan), 1 - lost / b, (2 * tp / np.maximum(m.sum(-1) + m.sum(-2), 1)).mean(-1)], -1)
W = np.stack([np.bincount(r, minlength=G) for r in np.random.default_rng(42).integers(G, size=(2000, G))]).astype(float)
C = {a: counts(a) for a in arms}; M = {a: measures(C[a].sum(0)) for a in arms}; B = {a: measures(W @ C[a]) for a in arms}; names = ["coverage", "risk", "interception", "macro_f1"]; out = {}
for a in arms:
    e = A[a]; au = ~e["pending"]; err = collections.Counter(f"{L[i]}->{L[j]}" for i, j in zip(y[au], e["pred"][au]) if i != j)
    miss = [n for n, bad_ in zip(names, (M[a][0] < .72, not M[a][1] <= .02, M[a][2] < .98)) if bad_]
    out[a] = {**dict(zip(names, M[a].round(4).tolist())), "auto": int(au.sum()), "wrong": int(sum(err.values())), "missed": miss, "errors": dict(err.most_common()), "auto_per_class": {L[k]: int((au & (y == k)).sum()) for k in range(5)}}
    if a != "full":
        q = np.nanpercentile(B[a] - B["full"], [2.5, 97.5], axis=0); out[a]["diff"] = {n: [round(float(M[a][i] - M["full"][i]), 4), *q[:, i].round(4).tolist()] for i, n in enumerate(names)}
    print(a, json.dumps(out[a], ensure_ascii=False))
json.dump(out, open(T + "/stats.json", "w"), indent=1)
