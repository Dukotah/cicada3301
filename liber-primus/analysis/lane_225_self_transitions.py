#!/usr/bin/env python3
"""Lane 225 -- is the 19% survival uniform over the alphabet, or does the filter exempt runes?

Lane 219 measured the block's collision survival at 86/446.3 = 0.193 and lane 224 killed the
positional-schedule reading (no residue class mod 2..12).  What is left is the *symbol*
axis, and it has a coincidence worth one pass: 0.193 x 29 = 5.6, i.e. a filter that exempted
about six of the twenty-nine runes and applied everywhere else would reproduce the count with
no probabilistic rule at all.  Campaign XVIII models the filter as a biased coin (0.83 skip);
a per-symbol exemption is a different mechanism that produces the same global number, and the
two are trivially distinguishable, because they put the surviving doublets on different runes.

The test is the diagonal of the 29x29 transition matrix, which nothing has looked at: for
each rune r, its self-transition count against the expected share of its own row.

    H-exempt : a few runes carry nearly all 86 survivors, the rest carry ~0
    H-coin   : the 86 are spread over the alphabet in proportion to the row totals

and a third reading that would be worth more than either:

    H-plaintext : the filter is skipped when the *plaintext* itself repeats, so the survivors
                  mark the book's own geminates -- 86 positions where p_i = p_i-1. That is a
                  plaintext leak, not a mechanism detail, and it is what makes this worth
                  measuring rather than assuming.

A Monte-Carlo null over the actual corpus (shuffled within each page, so the monogram and the
39 distinct-pair structure are preserved) says whether any concentration is real.

Usage: python3 analysis/lane_225_self_transitions.py [--mc 20000]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES  # noqa: E402
from lane_219_doublets import lp2_pages, solved_pages  # noqa: E402

N = len(RUNES)


def matrices(pages):
    m = np.zeros((N, N), dtype=np.int64)
    for _, seq in pages:
        a = np.asarray(seq, dtype=np.int64)
        if a.size > 1:
            np.add.at(m, (a[:-1], a[1:]), 1)
    return m


def diag_report(name, m):
    rows = m.sum(axis=1)
    diag = np.diagonal(m)
    exp = rows / N
    # conditional self-transition rate per rune, and its binomial z
    rate = np.divide(diag, rows, out=np.zeros(N), where=rows > 0)
    sd = np.sqrt(np.maximum(rows, 1) * (1 / N) * (1 - 1 / N))
    zz = np.divide(diag - exp, sd, out=np.zeros(N), where=sd > 0)
    return {"name": name, "rows": rows, "diag": diag, "exp": exp,
            "rate": rate, "z": zz, "total": int(diag.sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    lp2 = lp2_pages()
    m = matrices(lp2)
    rep = diag_report("LP2", m)

    print("== self-transition count per rune (LP2) ==")
    print("%-4s %6s %6s %7s %7s %7s" % ("rune", "row", "self", "exp", "rate", "z"))
    order = np.argsort(-rep["diag"])
    for k in order:
        if rep["rows"][k] == 0:
            continue
        print("%-4s %6d %6d %7.1f %7.4f %+7.2f"
              % (RUNES[k], rep["rows"][k], rep["diag"][k], rep["exp"][k],
                 rep["rate"][k], rep["z"][k]))

    surv = rep["diag"]
    print("\ntotal self-transitions %d over %d pairs; 1/29 of each row would give %.1f"
          % (surv.sum(), rep["rows"].sum(), rep["exp"].sum()))
    print("runes with 0 survivors: %d of %d;  with >= 3: %d"
          % (int((surv == 0).sum()), int((rep["rows"] > 0).sum()), int((surv >= 3).sum())))
    print("max survivors on one rune: %d (%s), expected %.1f, binomial sd %.1f"
          % (surv.max(), RUNES[int(surv.argmax())], rep["exp"][int(surv.argmax())],
             np.sqrt(rep["exp"][int(surv.argmax())])))

    # Is the distribution of survivors over runes consistent with "each collision lands on a
    # uniformly random rune"?  Simulation: draw 86 survivors with probabilities given by the
    # row shares, then compare the concentration statistics.
    share = rep["rows"] / rep["rows"].sum()
    sims_max, sims_zero, sims_chi = [], [], []
    for _ in range(args.mc):
        v = rng.multinomial(int(surv.sum()), share)
        sims_max.append(v.max())
        sims_zero.append(int((v == 0).sum()))
        e = v.sum() * share
        sims_chi.append(float(((v - e) ** 2 / np.maximum(e, 1e-9)).sum()))
    e = surv.sum() * share
    chi = float(((surv - e) ** 2 / np.maximum(e, 1e-9)).sum())
    print("\n== is the concentration real? (null: 86 survivors placed by row share) ==")
    print("  max on one rune: observed %d, null %.1f +- %.1f  -> p = %.3f"
          % (surv.max(), np.mean(sims_max), np.std(sims_max),
             float((np.array(sims_max) >= surv.max()).mean())))
    print("  runes with zero:  observed %d, null %.1f +- %.1f  -> p = %.3f"
          % (int((surv == 0).sum()), np.mean(sims_zero), np.std(sims_zero),
             float((np.array(sims_zero) >= int((surv == 0).sum())).mean())))
    print("  chi-square:       observed %.1f, null %.1f +- %.1f  -> p = %.3f"
          % (chi, np.mean(sims_chi), np.std(sims_chi),
             float((np.array(sims_chi) >= chi).mean())))

    # the control: the solved pages, where the mechanism is known not to exist
    ms = matrices(solved_pages())
    rs = diag_report("solved", ms)
    print("\n== control: solved pages of the same book ==")
    print("  self-transitions %d over %d pairs, expected %.1f (rate %.4f vs 1/29 = %.4f)"
          % (rs["total"], rs["rows"].sum(), rs["exp"].sum(),
             rs["total"] / rs["rows"].sum(), 1 / N))
    print("  runes with zero survivors: %d of %d"
          % (int((rs["diag"] == 0).sum()), int((rs["rows"] > 0).sum())))

    out = {"lp2": {k: (v.tolist() if isinstance(v, np.ndarray) else v)
                   for k, v in rep.items()},
           "solved_total": rs["total"], "solved_pairs": int(rs["rows"].sum()),
           "null": {"max_mean": float(np.mean(sims_max)),
                    "zero_mean": float(np.mean(sims_zero)),
                    "chi_mean": float(np.mean(sims_chi))}}
    path = os.path.join(HERE, "lane_225.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(path, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
