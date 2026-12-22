"""T2h: follow-up of the top period in B (p=30, z=3.63, family-wise p=0.033 on 30 nulls). Halves and multiples."""
import json
import numpy as np
import l5lib as L
N = 29
c = L.load()["ct"]; n = len(c)
rng = np.random.default_rng(30)
def st(x, p):
    h = np.bincount((np.arange(len(x)) % p) * N + x, minlength=p * N).reshape(p, N).astype(float)
    e = h.sum(1, keepdims=True) / N
    return ((h - e) ** 2 / e).sum()
nul = [L.gen(n, rng=rng) for _ in range(300)]
out = {}
for p in (30, 60, 90, 15, 10):
    for nm, sl in (("all", slice(None)), ("first half", slice(0, n // 2)), ("second half", slice(n // 2, None))):
        r = st(c[sl], p); nv = np.array([st(g[sl], p) for g in nul])
        out["p=%d %s" % (p, nm)] = round(float((r - nv.mean()) / nv.std()), 2)
print(out); json.dump(out, open("t2h_period30.json", "w"), indent=1)
