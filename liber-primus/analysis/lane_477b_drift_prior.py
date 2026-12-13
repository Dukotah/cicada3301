"""Lane 477b: the drift decoder's one free parameter, profiled instead of assumed.

Lane 477's decoder needs the deletion prior - what it costs to move the key on by an extra step - and a fixed
three and a half per cent under-counts the jumps once the page drops twenty.  On a real page that number is
exactly what the map does not know, so the useful form is to profile it: run the dynamic program over a grid of
priors, take the prior whose decode scores best, and read the deletion rate off the winner.  If the profile
recovers the rate this lane planted, the decoder is an estimator of the body's own fault rate, which is the
quantity K-INST-88 had to infer from the doublet count.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402
from lane_477_drift_decode import N, L, cleartext, drift_decode, encipher_with  # noqa: E402

PATH = os.path.join(HERE, "lane_477b_drift_prior.json")
RATES = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]
PRIORS = [0.005, 0.01, 0.02, 0.034, 0.05, 0.10, 0.15, 0.20, 0.30]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pt = cleartext(240)
    for d in RATES:
        tag = "%.2f" % d
        if tag in rows:
            continue
        rng = np.random.default_rng(4770 + int(1000 * d))
        key = rng.integers(0, N, size=L)
        n_drop = int(round(d * len(pt)))
        dropped = set(int(x) for x in rng.choice(len(pt), size=n_drop, replace=False)) if n_drop else set()
        ct, expected = encipher_with(pt, key, dropped)
        grid = {}
        for prior in PRIORS:
            text, sc, jumps = drift_decode(ct, key, QLOG, drop_prior=prior)
            grid["%.3f" % prior] = dict(score=round(float(sc), 2), jumps=jumps,
                                        exact=round(float(np.mean(text == expected)), 3))
        best = max(grid.items(), key=lambda kv: kv[1]["score"])
        rows[tag] = dict(drop_rate=d, len=int(len(ct)), dropped=n_drop, grid=grid,
                         best_prior=best[0], best_exact=best[1]["exact"], best_jumps=best[1]["jumps"])
        print("%.2f len=%3d dropped %2d | best prior %s (exact %.3f, jumps %d) | exact at prior .034 %.3f"
              % (d, len(ct), n_drop, best[0], best[1]["exact"], best[1]["jumps"], grid["0.034"]["exact"]),
              flush=True)
        print("     " + "  ".join("%s:%.2f/%d" % (p, v["exact"], v["jumps"]) for p, v in grid.items()), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
