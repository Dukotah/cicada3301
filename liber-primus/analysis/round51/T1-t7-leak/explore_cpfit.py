"""EXPLORATORY: ML single low/high-rate stretch [a,b) on LP2's 86 doublet sites (two change points, Poisson rates),
LR vs homogeneous, calibrated on homogeneous Bernoulli streams with LP2's D (free change-point scan, cf. C5b)."""
import json, numpy as np, t1lib as T
n = T.NLP2; rng = np.random.default_rng(5858)
def fit(p, step=25):
    p = np.sort(p); D = len(p); grid = np.arange(0, n + 1, step)
    cnt = np.searchsorted(p, grid)
    best = (-1e9, 0, 0)
    def ll(k, L):
        return k * np.log(k / L) - k if k > 0 else 0.0
    base = ll(D, n)
    for i in range(len(grid)):
        a = grid[i]; b = grid[i + 1:]; L1 = b - a; k1 = cnt[i + 1:] - cnt[i]
        L1 = L1[(L1 >= 300) & (n - L1 >= 300)]; k1 = k1[:len(L1)] if False else (np.searchsorted(p, a + L1) - cnt[i])
        if not len(L1): continue
        with np.errstate(divide="ignore", invalid="ignore"):
            v = np.where(k1 > 0, k1 * np.log(k1 / L1), 0) - k1 + np.where(D - k1 > 0, (D - k1) * np.log((D - k1) / (n - L1)), 0) - (D - k1)
        j = int(np.argmax(v))
        if v[j] > best[0]: best = (float(v[j]), int(a), int(a + L1[j]))
    a, b = best[1], best[2]; k1 = int(((p >= a) & (p < b)).sum())
    return dict(LR=2 * (best[0] - base), a=a, b=b, k_in=k1, rate_ratio_out_over_in=float(((D - k1) / (n - (b - a))) / max(k1 / (b - a), 1e-9)))
real = fit(T.X.doublets(T.X.lp2()["ct"]))
null = [fit(np.flatnonzero(rng.random(n - 1) < 86 / 12955))["LR"] for _ in range(400)]
real["p_vs_homog"] = float((np.array(null) >= real["LR"]).mean()); real["null_q95"] = float(np.quantile(null, .95))
print(real); json.dump(real, open("explore_cpfit.json", "w"), indent=1)
