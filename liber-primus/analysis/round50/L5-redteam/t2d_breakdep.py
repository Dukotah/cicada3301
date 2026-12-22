"""T2d: do printed word breaks depend on the cipher runes? break(i,i+1) vs c_i, c_{i+1}, (c_i,c_{i+1}), diff, sum, and
vs the runes 2 back/forward. Null: circular shift of the break vector against the rune stream (keeps both sequences intact)."""
import json
import numpy as np
import l5lib as L
N = 29
d = L.load(); c = d["ct"]; n = len(c)
b = (d["word"][1:] != d["word"][:-1]).astype(int)
feat = {"c_i": c[:-1], "c_i+1": c[1:], "pair": c[:-1] * N + c[1:], "diff": (c[1:] - c[:-1]) % N, "sum": (c[1:] + c[:-1]) % N,
        "c_i-1": np.r_[0, c[:-2]], "c_i+2": np.r_[c[2:], 0], "prime_i mod 2..": L.PRIMES[c[:-1]] % 4}
def G(x, bb):
    k = x.max() + 1
    t = np.bincount(x * 2 + bb, minlength=2 * k).reshape(k, 2).astype(float)
    t = t[t.sum(1) > 0]
    e = t.sum(1, keepdims=True) * t.sum(0, keepdims=True) / t.sum()
    m = t > 0
    return 2 * (t[m] * np.log(t[m] / e[m])).sum()
rng = np.random.default_rng(11)
sh = rng.integers(100, n - 100, size=2000)
out = {}
for k, x in feat.items():
    r = G(x, b); nv = np.array([G(x, np.roll(b, s)) for s in sh])
    out[k] = dict(G=float(r), null_mean=float(nv.mean()), null_sd=float(nv.std()), z=float((r - nv.mean()) / nv.std()),
                  p=float(((nv >= r).sum() + 1) / 2001))
    print(k, out[k], flush=True)
json.dump(out, open("t2d_breakdep.json", "w"), indent=1)
