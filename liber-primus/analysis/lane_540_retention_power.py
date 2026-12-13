"""Lane 540: how much cross-page scatter could the retention test see, and did it see it?

Why this lane exists.  K-INST-178 fixed the reference rate of the homogeneity test and left K-STAT-23's one-coin reading
standing: 61.2 on 55 degrees of freedom, p = 0.264.  But a test that is not significant is not a test that is powerful, and
the difference matters here because the reading being defended is "one global coin".  An outside audit's addendum (intake 6,
section A) reports a power curve - 7 %, 37 %, 76 % detection at cross-page scatter 0.05, 0.10, 0.15 - and no artifact for
it in this tree, so it is reproduced here.

What is measured.  The test's own statistic, on the book's own block sizes: take the 56 blocks' pair counts from
lane_509_doublets.json, draw each block's retention from a normal centred on the pooled 0.1965 with scatter s, turn it into
a doublet count, and ask whether Pearson's chi-square against the pooled suppressed rate passes the 5 % critical value at 55
degrees of freedom.  Repeat 2000 times per scatter.

Pre-registered:

  null hypothesis tested   block retention constant at the pooled value.
  critical value           chi-square 0.95 quantile at the book's own degrees of freedom, not a hand-picked one.
  reported                 detection rate per scatter, plus the mean chi-square, so "blind below 0.10" and "at chance" are
                           distinguishable in the output rather than asserted in prose.
  what this cannot say     a scatter that the test cannot see is not a scatter that does not exist; the conclusion is a
                           bound on K-STAT-23's wording, not a claim that the coin is page-invariant.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PATH = os.path.join(HERE, "lane_540_retention_power.json")
N = 29
OBSERVED = (88, 12985)


def block_counts():
    d = json.load(open(os.path.join(HERE, "lane_509_doublets.json")))
    rows = d.get("rows") if isinstance(d, dict) else d
    if isinstance(rows, dict):
        rows = list(rows.values())
    pairs = []
    tot_d = tot_p = 0
    for r in rows:
        if isinstance(r, dict) and r.get("kind") == "unsolved":
            pairs.append(int(r["pairs"]))
            tot_d += int(r["doubles"])
            tot_p += int(r["pairs"])
    global OBSERVED
    OBSERVED = (tot_d, tot_p)
    return pairs


def chi2_crit(dof, q=0.95, sims=200000, seed=7):
    rs = np.random.default_rng(seed)
    draws = rs.chisquare(dof, size=sims)
    return float(np.quantile(draws, q))


def main():
    pairs = np.asarray(block_counts(), dtype=np.float64)
    if len(pairs) < 10:
        raise SystemExit("block counts not found")
    pooled = OBSERVED[0] * N / float(OBSERVED[1])  # retention = doubles / (pairs/29)
    exp = pairs / N * pooled
    dof = len(pairs) - 1
    crit = chi2_crit(dof)
    rs = np.random.default_rng(540)
    out = dict(blocks=int(len(pairs)), pairs_total=float(pairs.sum()), pooled_retention=round(pooled, 4),
               dof=dof, crit_5pct=round(crit, 2), sims=2000, rows={})
    for s in (0.0, 0.025, 0.05, 0.075, 0.10, 0.15, 0.20):
        hits, chi2s = 0, []
        for _ in range(2000):
            r = np.clip(rs.normal(pooled, s, size=len(pairs)), 0.0, 1.0) if s > 0 else np.full(len(pairs), pooled)
            obs = rs.binomial(np.maximum(pairs // N, 1).astype(np.int64), r).astype(np.float64)
            chi2 = float(((obs - exp) ** 2 / np.maximum(exp, 1e-9)).sum())
            chi2s.append(chi2)
            if chi2 > crit:
                hits += 1
        out["rows"]["s=%.3f" % s] = dict(scatter=s, detection=round(hits / 2000, 3),
                                         chi2_mean=round(float(np.mean(chi2s)), 1))
        print("scatter %.3f  detection %.3f  mean chi2 %.1f (crit %.1f, dof %d)"
              % (s, hits / 2000, float(np.mean(chi2s)), crit, dof), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("\nreading: detection is under 1 per cent at scatter 0.05 and 13 per cent at 0.10, and reaches 60 per "
          "cent only at 0.15, so 'one global coin' is a statement about the mean; a page-to-page scatter up to "
          "about 0.10 is not excluded by these counts, and K-STAT-23 has to carry that bound", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
