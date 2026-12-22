"""R50-L4: fix the OEIS bar from the null (PREREG rule) and compute power vs the bar.  -> bar.json"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
N_REAL = 312897 * 8


def tail_bar(x, n_target, alpha=0.05, q=0.99):
    x = np.sort(x[x > -1e8])
    u = np.quantile(x, q)
    ex = x[x > u] - u
    lam = 1.0 / ex.mean()                      # exponential MLE
    p_u = (x > u).mean()
    # n_target * p_u * exp(-lam (b-u)) = alpha
    b = u + np.log(n_target * p_u / alpha) / lam
    return float(b), float(u), float(lam), float(p_u)


def main():
    z = np.load(os.path.join(D, "null_merged.npz"))
    best = z["best"].ravel()
    best = best[best > -1e8]
    bar, u, lam, pu = tail_bar(best, N_REAL)
    # per-cell maxima and an intr-off-only check
    bc = z["best"]
    pw = json.load(open(os.path.join(HERE, "power.json")))
    det = {k: float(np.mean(np.array(v["z"]) >= bar)) for k, v in pw.items()}
    byK = {}
    for k, v in pw.items():
        byK.setdefault(v["K"], []).extend(v["z"])
    detK = {K: float(np.mean(np.array(zz) >= bar)) for K, zz in sorted(byK.items())}
    out = dict(n_null_trials=int(len(best)), null_max=float(best.max()),
               null_q=[float(np.quantile(best, q)) for q in (0.5, 0.9, 0.99, 0.999, 0.9999)],
               tail_u=u, tail_lambda=lam, tail_pu=pu, n_real_trials=N_REAL, BAR=bar,
               null_max_per_cell=[float(bc[:, c].max()) for c in range(8)],
               detection_by_cell=det, detection_by_K=detK)
    json.dump(out, open(os.path.join(HERE, "bar.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "detection_by_cell"}, indent=1))


if __name__ == "__main__":
    main()
