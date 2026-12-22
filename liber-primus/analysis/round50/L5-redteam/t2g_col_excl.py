"""T2g: is the rune-vs-column effect (C, z=3.3) only the line-start glyph-width effect? Recompute without col 0, and
without col 0 and the line-last rune. Null: circular shift (300)."""
import json
import numpy as np
import l5lib as L
N = 29
d = L.load(); c = d["ct"]; n = len(c); col = np.minimum(d["col"], 25); ln = d["line"]
last = np.r_[ln[1:] != ln[:-1], True]
def ctab(x, f, m):
    x = x[m]; f = f[m]; k = f.max() + 1
    h = np.bincount(f * N + x, minlength=k * N).reshape(k, N).astype(float); h = h[h.sum(1) > 0]
    e = h.sum(1, keepdims=True) * h.sum(0, keepdims=True) / h.sum()
    return ((h - e) ** 2 / e).sum()
rng = np.random.default_rng(5); sh = rng.integers(200, n - 200, 300)
out = {}
for nm, m in (("all", np.ones(n, bool)), ("excl col0", col > 0), ("excl col0 and line-last", (col > 0) & ~last)):
    r = ctab(c, col, m); nv = np.array([ctab(np.roll(c, s), col, m) for s in sh])
    out[nm] = dict(stat=float(r), z=float((r - nv.mean()) / nv.std()), p=float(((nv >= r).sum() + 1) / 301))
print(out); json.dump(out, open("t2g_col_excl.json", "w"), indent=1)
