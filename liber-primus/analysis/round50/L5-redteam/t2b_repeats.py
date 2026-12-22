"""T2b: Kasiski repeats (n-gram repeat counts, longest repeat), page-composition similarity (anagram/transposition of another page)."""
import json
import numpy as np
from scipy.stats import chi2_contingency
import l5lib as L
N = 29
d = L.load(); CT = d["ct"]; n = len(CT)
rng = np.random.default_rng(50)
def reps(c):
    out = {}
    for k in (3, 4, 5, 6):
        code = np.zeros(n - k + 1, dtype=np.int64)
        for j in range(k): code = code * N + c[j:n - k + 1 + j]
        _, cnt = np.unique(code, return_counts=True)
        out["rep%d" % k] = int((cnt * (cnt - 1) // 2).sum())
    # longest repeated substring (any two positions)
    L_ = 6
    while True:
        code = np.zeros(n - L_ + 1, dtype=object)
        s = set(); hit = False
        for i in range(n - L_ + 1):
            t = tuple(c[i:i + L_])
            if t in s: hit = True; break
            s.add(t)
        if not hit: break
        L_ += 1
    out["longest_repeat"] = L_ - 1
    return out
pc = [CT[d["page"] == p] for p in range(55)]
def compsim(c):
    pages = [c[d["page"] == p] for p in range(55)]
    H = np.array([np.bincount(x, minlength=N) for x in pages])
    best = 1e9
    for i in range(55):
        for j in range(i + 1, 55):
            h = H[[i, j]] + 0.0
            e = h.sum(1, keepdims=True) * h.sum(0, keepdims=True) / h.sum()
            x = ((h - e) ** 2 / np.maximum(e, 1e-9)).sum()
            best = min(best, x)
    return best
real = reps(CT); real["min_page_pair_homog_chi2"] = compsim(CT)
nul = []
for r in range(100):
    g = L.gen(n, rng=rng); o = reps(g); o["min_page_pair_homog_chi2"] = compsim(g); nul.append(o)
res = {"real": real}
for k in real:
    a = np.array([o[k] for o in nul])
    res[k] = dict(real=real[k], null_mean=float(a.mean()), null_sd=float(a.std()),
                  p_hi=float(((a >= real[k]).sum() + 1) / 101), p_lo=float(((a <= real[k]).sum() + 1) / 101))
print(json.dumps(res, indent=1))
json.dump(res, open("t2b_repeats.json", "w"), indent=1)
