"""Lane 524: does the lag-kappa signature of a periodic key survive the repair mechanism?

An independent toolkit (Leo-Y-Zhang/LiberPrimusAnalysis, 2026-09) excludes periodic keys under a key-skip-on-collision
rule with a key-independent statistic: coincidence at lag L, which "survives interrupts and key-skipping, unlike periodic
IoC".  Their control reads z 5.5 at period 13, n=3000, and their real sections read best-lag z 2.5-3.8 against a random
null of 3.1+-0.5 - so they conclude no periodic key, with or without the skip.

That exclusion is aimed straight at our mechanism (K-INST-132: the corpus repairs a would-be repeat; K-INST-138: an exact
decoder for it).  Their argument is only valid if a repair leaves the lag-L signature visible, and that is not obvious:
every repair advances the key one extra step, so the alignment shifts permanently wherever one occurs.  This lane asks the
question directly instead of reasoning about it - encipher the book's own cleartext under a periodic key with the repair
rule, then measure their statistic on the result.

  if the signature is visible on a repair ciphertext at these lengths, their exclusion stands and agrees with our own
  exact search (K-INST-128, K-INST-143), and periodic keys under repair are excluded key-independently as well;
  if it is not visible, their null result is what the mechanism predicts anyway, and the exclusion says nothing.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
from lane_513_gate_fixture import encode_repair  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_524_repair_kappa.json")


def kappa(x, lag):
    """their statistic, verbatim: coincidence rate at a distance, z against the 1/29 of a flat stream"""
    n = len(x) - lag
    k = sum(1 for i in range(n) if int(x[i]) == int(x[i + lag]))
    return k / n, n


def kz(x, lag):
    k, n = kappa(x, lag)
    if n < 10:
        return 0.0
    return (k - 1.0 / N) / math.sqrt((1.0 / N) * (28.0 / N) / n)


def best_lag_z(x, lags):
    return max(kz(x, lag) for lag in lags)


def main():
    out = {}
    pt = np.asarray(l477.cleartext(3000), dtype=np.int64)
    rng = np.random.default_rng(524)

    # the null they quote, reproduced here so the comparison is on our own numbers
    null = []
    for _ in range(200):
        r = [int(v) for v in rng.integers(0, N, 729)]
        null.append(best_lag_z(r, range(1, 244)))
    out["null_729"] = dict(mean=round(float(np.mean(null)), 2), sd=round(float(np.std(null)), 2))
    print("null: best-lag z over 200 random 729-rune streams: mean %.2f sd %.2f"
          % (out["null_729"]["mean"], out["null_729"]["sd"]))

    rows = {}
    for L in (13, 7, 20):
        key = np.asarray(rng.integers(0, N, L), dtype=np.int64)
        for reps in (0.8, 1.0):
            for n in (729, 3000):
                ct, repairs = encode_repair(pt[:n], key, reps=reps, seed=524 + L)
                z_at_L = kz(ct, L)
                z_best = best_lag_z(ct, range(1, min(300, n // 3)))
                plain_share = kappa(encode_repair(pt[:n], key, reps=0.0, seed=1)[0], L)[0]
                tag = "L%d@%.1f/n%d" % (L, reps, n)
                rows[tag] = dict(period=L, reps=reps, n=n, repairs=len(repairs), z_at_period=round(z_at_L, 2),
                                 z_best=round(z_best, 2), kappa_at_period=round(kappa(ct, L)[0], 4),
                                 kappa_without_repairs=round(plain_share, 4),
                                 visible=bool(z_at_L > out["null_729"]["mean"] + 2 * out["null_729"]["sd"]))
                print("  %-14s repairs %3d  kappa@period %.4f (no repair %.4f)  z@period %5.2f  best z %5.2f  %s"
                      % (tag, len(repairs), kappa(ct, L)[0], plain_share, z_at_L, z_best,
                         "SIGNATURE VISIBLE" if rows[tag]["visible"] else "-"))
                out.setdefault("rows", {})[tag] = rows[tag]

    vis = [v["visible"] for v in out["rows"].values()]
    out["verdict"] = ("the signature survives the repair at every length tried - the external exclusion stands"
                      if all(vis) else
                      "the signature is lost at some lengths - a null result there says nothing either way")
    print("\n%s (%d of %d cells visible)" % (out["verdict"], sum(vis), len(vis)))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
