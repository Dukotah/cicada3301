"""Exploratory (not pre-registered): conditional on the real joint pattern (T7 >= 0.380 and S3 = 0) arising by chance
under the flat filter, where does LP2 fall on every other statistic? 200 flukes, seeds 8000+."""
import json, multiprocessing as mp, os
import numpy as np
import t7lab as L
from lab_run import fluke
if __name__ == "__main__":
    with mp.Pool(26) as pool:
        fl = pool.map(fluke, range(8000, 8200))
    keys = [k for k in L.C5 + L.EXTRA if k not in ("T7_gap_ac1", "S3")]
    A = np.array([[f[2][k] for k in keys] for f in fl]); r = L.stats(L.REAL_SITES)
    print(f"200 flukes (median {int(np.median([f[3] for f in fl]))} flat draws each)")
    for i, k in enumerate(keys):
        v = A[:, i]; o = r[k]
        p = min(1.0, 2 * min((v >= o).sum() + 1, (v <= o).sum() + 1) / (len(v) + 1))
        print(f"  {k:14s} real {o:8.3f} | flukes median {np.median(v):8.3f} [{np.percentile(v, 2.5):.3f}, {np.percentile(v, 97.5):.3f}] | p {p:.3f}" + ("  <-" if p < 0.05 else ""))
    t7 = np.array([f[2]["T7_gap_ac1"] for f in fl])
    print(f"  T7 among flukes (all >= 0.380 by construction): median {np.median(t7):.3f}, real 0.380")
    json.dump([{"seed": f[0], "stats": f[2]} for f in fl], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "flukes200.json"), "w"))
