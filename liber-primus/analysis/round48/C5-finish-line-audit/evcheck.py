import json, os, sys
import numpy as np
import t7lab as L
import c5_t7_mechanism as CH
from lab_run import modren
rng = np.random.default_rng(1)
sims = [L.stats(modren(rng, L.NPAIR, KAPPA=4, PHI=0.5, SIGMA=0.7)) for _ in range(300)]
flat = [L.stats(L.flat_sites(rng)) for _ in range(300)]
A, F = L.to_array(sims), L.to_array(flat)
worst_e, worst_p = 0, 0
for obs in [L.stats(L.REAL_SITES)] + [f["stats"] for f in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flukes.json")))]:
    ok, ratio, p, fail = L.evaluate(A, obs, F)
    scale = {k: float(np.std([s[k] for s in flat])) for k in L.C5}
    e_ref = CH.evidence(sims, obs, scale) / CH.evidence(flat, obs, scale)
    worst_e = max(worst_e, abs(e_ref - ratio) / e_ref)
    for k in L.C5:
        v = np.array([s[k] for s in sims])
        pr = min(1.0, 2 * min((np.sum(v >= obs[k]) + 1), (np.sum(v <= obs[k]) + 1)) / (len(v) + 1))
        worst_p = max(worst_p, abs(pr - p[k]))
print(f"evidence ratio: max relative difference vs checker's evidence() over LP2 + 20 flukes = {worst_e:.2e}")
print(f"p-values: max absolute difference vs checker's formula = {worst_p:.2e}")
