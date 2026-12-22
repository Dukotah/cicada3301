"""T2c (post-hoc, flagged as such): n-gram repeats whose printed word-break pattern is also identical.
Found while inspecting the single 6-gram repeat (pos 6555 p27 / pos 12950 = last 6 runes of p54, 'ᛞᛄᚢ-ᛒᛖᛁ')."""
import json
import numpy as np
import l5lib as L
N = 29
d = L.load(); CT = d["ct"]; n = len(CT)
brk = (d["word"][1:] != d["word"][:-1]).astype(np.int64)  # break after position i
def count(c, k):
    code = np.zeros(n - k + 1, dtype=np.int64)
    for j in range(k): code = code * N + c[j:n - k + 1 + j]
    bp = np.zeros(n - k + 1, dtype=np.int64)
    for j in range(k - 1): bp = bp * 2 + brk[j:n - k + 1 + j]
    full = code * (1 << (k - 1)) + bp
    _, c1 = np.unique(code, return_counts=True); _, c2 = np.unique(full, return_counts=True)
    return int((c1 * (c1 - 1) // 2).sum()), int((c2 * (c2 - 1) // 2).sum())
rng = np.random.default_rng(6395)
out = {}
for k in (4, 5, 6):
    r = count(CT, k)
    nv = np.array([count(L.gen(n, rng=rng), k) for _ in range(400)])
    out["k=%d" % k] = dict(real_repeats=r[0], real_same_segmentation=r[1],
                           null_repeats_mean=float(nv[:, 0].mean()), null_sameseg_mean=float(nv[:, 1].mean()),
                           p_sameseg_ge=float(((nv[:, 1] >= r[1]).sum() + 1) / 401), p_rep_ge=float(((nv[:, 0] >= r[0]).sum() + 1) / 401))
    print(k, out["k=%d" % k], flush=True)
# local depth check at lag 6395 just before the repeat (key reuse would raise coincidences)
lag = 12950 - 6555
for w in (30, 60, 120, 240):
    a = CT[12950 - w:12950]; b = CT[6555 - w:6555]
    out["lag6395_coinc_prev%d" % w] = dict(eq=int((a == b).sum()), expected=w / 29)
# also: does lag-6395 diff with small realignment (+-3, keyskip desync) show excess coincidences in the 240 before?
for s in range(-4, 5):
    a = CT[12950 - 240:12950]; b = CT[6555 - 240 + s:6555 + s]
    out["lag6395_shift%+d" % s] = int((a == b).sum())
print(out)
json.dump(out, open("t2c_segrepeat.json", "w"), indent=1)
