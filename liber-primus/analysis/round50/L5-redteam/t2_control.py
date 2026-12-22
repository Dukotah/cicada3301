"""Positive control for the lag scan (A): plaintext English (moby, GP runes) + random key, with one key stretch of
length Lr reused at lag 6000 (no filter on the plant so the depth is exact). Does diff_minp / coinc_maxz at lag 6000
beat the null family-wise quantiles from t2_battery.json?"""
import json, os, sys
import numpy as np
from scipy.stats import chi2 as CHI2
import l5lib as L
sys.path.insert(0, os.path.join(L.LP, "analysis", "round50", "L3-authorprogram"))
import l3lib as X
N = 29; n = 12956
pt = np.array([r for wd, _ in X.corpus_words("moby") for r in wd][:200000])
res = json.load(open("t2_battery.json"))["A_lagscan"]
q95_diff = res["diff_minp_null_quantiles"][0]; q95_z = res["coinc_maxz_null_quantiles"][2]
rng = np.random.default_rng(9)
out = {}
for Lr in (600, 1500, 3000, 6900):
    hits_d = hits_z = 0
    for rep in range(20):
        o = rng.integers(0, len(pt) - n); p = pt[o:o + n]
        k = rng.integers(0, N, n); s = rng.integers(0, n - 6000 - Lr)
        k[s + 6000:s + 6000 + Lr] = k[s:s + Lr]
        c = (p + k) % N
        a, b = c[:-6000], c[6000:]
        h = np.bincount((b - a) % N, minlength=N); m = len(a)
        z = (h[0] - m / N) / np.sqrt(m / N * (1 - 1 / N)); e = m / N
        pd = CHI2.sf(((h - e) ** 2 / e).sum(), N - 1)
        hits_d += pd < q95_diff; hits_z += z > q95_z
    out["reuse_len_%d" % Lr] = dict(power_diff_chi2_vs_familywise5pct=hits_d / 20, power_coinc_vs_familywise5pct=hits_z / 20)
print(out); json.dump(out, open("t2_control.json", "w"), indent=1)
