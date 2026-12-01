"""Exploratory: how often does the SUBMITTED fixed generator (KAPPA 4, PHI 0.5, SIGMA 0.7) meet C5's own finish line
(7 statistics p >= 0.05 and evidence ratio >= 3) on the 20 pre-registered chance-T7 flukes?  1,000 draws."""
import json, multiprocessing as mp, os
import numpy as np
import t7lab as L
from lab_run import modren, flat_ref

def sims(seed):
    rng = np.random.default_rng(seed)
    return L.to_array([L.stats(modren(rng, L.NPAIR, KAPPA=4, PHI=0.5, SIGMA=0.7)) for _ in range(100)])

if __name__ == "__main__":
    with mp.Pool(26) as pool:
        A = np.vstack(pool.map(sims, range(9000, 9010)))
        flat = np.vstack(pool.map(flat_ref, range(500, 510)))
    def c5(obs):
        ok, ratio, p, fail = L.evaluate(A, obs, flat)
        c5fail = [k for k in L.C5 if p[k] < 0.05]
        return (not c5fail and ratio >= 3), ratio
    fl = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flukes.json")))
    res = [c5(f["stats"]) for f in fl]
    real = c5(L.stats(L.REAL_SITES))
    print(f"REAL: C5 finish line {'met' if real[0] else 'not met'}, ratio {real[1]:.2f}")
    print(f"flukes meeting C5's finish line: {sum(r[0] for r in res)}/{len(res)}; ratios median {np.median([r[1] for r in res]):.2f}, "
          f"range {min(r[1] for r in res):.2f}-{max(r[1] for r in res):.2f}")
