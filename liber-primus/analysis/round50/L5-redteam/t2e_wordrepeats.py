"""T2e: whole-word ciphertext repeats (identical rune string AND identical word extent), by word length, vs filtered streams
laid into the real segmentation. A per-word key reset / word-keyed cipher would inflate these."""
import json
import numpy as np
import l5lib as L
d = L.load(); c = d["ct"]; n = len(c); w = d["word"]
starts = np.r_[0, np.where(w[1:] != w[:-1])[0] + 1]; ends = np.r_[starts[1:], n]
def wr(s):
    out = {}
    from collections import Counter
    for Lw in range(2, 8):
        cnt = Counter(tuple(s[a:b]) for a, b in zip(starts, ends) if (b - a == Lw if Lw < 7 else b - a >= 7))
        out[Lw] = sum(v * (v - 1) // 2 for v in cnt.values())
    return out
rng = np.random.default_rng(12)
r = wr(c); nv = [wr(L.gen(n, rng=rng)) for _ in range(400)]
out = {}
for k in r:
    a = np.array([x[k] for x in nv])
    out["len%s" % (k if k < 7 else ">=7")] = dict(real=r[k], null_mean=float(a.mean()), p_hi=float(((a >= r[k]).sum() + 1) / 401))
print(out)
json.dump(out, open("t2e_wordrepeats.json", "w"), indent=1)
