#!/usr/bin/env python3
"""Lane 220 -- where did the 360 missing doublets go?

Lane 219 established that LP2 has 86 adjacent-equal rune pairs where an iid additive
stream over this alphabet must produce ~446 (z = -17.3 against the uniform null,
-17.5 against a within-page permutation, 41 of 55 pages individually below -2 sigma,
and the solved pages show nothing of the kind).  The number is not subtle: about 360
pairs that "should" be equal are not.

There are only a handful of ways to make a pair unequal, and they leave different
fingerprints.  The one that matters here is insertion: to break an "AA" the encipherer
puts something between the two symbols, turning AA into ABA.  That is not a hidden
process -- it is arithmetically forced.  If X pairs were neutralised by inserting one
symbol, the number of ABA pictures must rise by about X above the iid expectation of
(n-2)/29, so the missing doublets show up again, one place to the right, as an excess
of ABA.  If instead each repeat was resolved by *changing* one of the two symbols,
the ABA census stays at chance and the deficit has no compensating excess.

So the census is decisive between "insert" and "overwrite", and it costs one pass:

  * eq  = #{i : c_i = c_i+1}                     expected (n-1)/29
  * aba = #{i : c_i-1 = c_i+1}                    expected (n-2)/29
  * and the same two on the solved pages, as the control.

If the answer is "insert", the inserted symbols are then individually identified -- each
is the middle of an ABA picture -- and the pre-filter stream is that stream with those
symbols deleted.  That would make the anti-repeat filter an explicit, invertible
transformation instead of an anomaly, and it would hand the deletion search a target
it has never had: it currently searches 2^32 keystream seeds blind, whereas this names
the positions.

Usage: python3 analysis/lane_220_aba.py [--mc 20000]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES, runes_to_indices
import lane_205_corpus_segmentation as L205  # noqa: E402
from lane_219_doublets import lp2_pages, solved_pages  # noqa: E402

N = len(RUNES)


def aba_pictures(a):
    """Indices i where a[i-1] == a[i+1]; i.e. positions that sit inside an ABA."""
    return np.nonzero(a[:-2] == a[2:])[0] + 1 if a.size > 2 else np.array([], int)


def census(a):
    eq = int(np.count_nonzero(a[1:] == a[:-1]))
    aba_idx = aba_pictures(a)
    return {"n": int(a.size), "eq": eq,
            "eq_exp": (a.size - 1) / N,
            "aba": int(aba_idx.size), "aba_exp": (a.size - 2) / N,
            "aba_idx": aba_idx}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    lp2 = lp2_pages()
    whole = np.array([i for _, s in lp2 for i in s], dtype=np.int64)
    solved = np.array([i for _, s in solved_pages() for i in s], dtype=np.int64)

    print("== insert-or-overwrite ==")
    print("%-22s %7s %8s %8s   %6s %8s %8s   %s"
          % ("", "n", "eq", "eq_exp", "aba", "aba_exp", "aba-eq", "verdict"))
    verdicts = {}
    for name, a in (("LP2 whole", whole), ("solved pooled", solved)):
        c = census(a)
        # An insert mechanism turns each neutralised AA into exactly one extra ABA,
        # so aba - aba_exp should be about eq_exp - eq.  An overwrite mechanism
        # leaves aba at chance.
        deficit = c["eq_exp"] - c["eq"]
        excess = c["aba"] - c["aba_exp"]
        verdicts[name] = {"deficit": deficit, "excess": excess,
                          "ratio": excess / deficit if deficit else float("nan")}
        print("%-22s %7d %8d %8.1f   %6d %8.1f %8.1f   deficit %+6.1f excess %+6.1f"
              % (name, c["n"], c["eq"], c["eq_exp"], c["aba"], c["aba_exp"],
                 c["aba"] - c["aba_exp"], deficit, excess))

    # Monte-Carlo the pair (eq, aba) jointly: they are not independent, and the whole
    # argument rests on the two moving together.
    e_s, a_s = [], []
    for _ in range(args.mc):
        b = rng.integers(0, N, size=whole.size)
        e_s.append(int(np.count_nonzero(b[1:] == b[:-1])))
        a_s.append(int(np.count_nonzero(b[1:-1] == b[2:])))
    e_s, a_s = np.array(e_s), np.array(a_s)
    cw = census(whole)
    print("\nuniform null over LP2's length (%d draws): eq %7.1f+-%.1f   aba %7.1f+-%.1f"
          % (args.mc, e_s.mean(), e_s.std(ddof=1), a_s.mean(), a_s.std(ddof=1)))
    print("observed                                     : eq %7d       aba %7d"
          % (cw["eq"], cw["aba"]))
    print("z: eq %+.2f   aba %+.2f   (aba-eq) %+.2f"
          % ((cw["eq"] - e_s.mean()) / e_s.std(ddof=1),
             (cw["aba"] - a_s.mean()) / a_s.std(ddof=1),
             ((cw["aba"] - cw["eq"]) - (a_s.mean() - e_s.mean()))
             / (a_s - e_s).std(ddof=1)))

    # ---- the direct test: are the ABA middles a single rune value? -------------
    idx = aba_pictures(whole)
    middles = collections.Counter(whole[idx])
    print("\n== who sits between the equal pair? (%d ABA pictures) ==" % idx.size)
    print("uniform expectation per value: %.1f" % (idx.size / N))
    for k, v in middles.most_common():
        print("  %-4s %4d   %+.1fx  %s" % (RUNES[k], v, v / (idx.size / N),
                                           "+" if v > 3 * idx.size / N else ""))

    # ---- and: if it is F-insertion, deleting the ABA middles should leave a
    # stream whose eq count is back at chance -----------------------------------
    keep = np.ones(whole.size, bool)
    keep[idx] = False
    after = whole[keep]
    ca = census(after)
    print("\n== delete every ABA middle and re-census ==")
    print("n %d -> %d   eq %d -> %d (expected %.1f)   aba %d (expected %.1f)"
          % (whole.size, after.size, cw["eq"], ca["eq"], ca["eq_exp"],
             ca["aba"], ca["aba_exp"]))

    out = {"verdicts": verdicts,
           "lp2": {"n": cw["n"], "eq": cw["eq"], "aba": cw["aba"]},
           "aba_middles": {RUNES[k]: v for k, v in middles.items()},
           "after_delete": {"n": ca["n"], "eq": ca["eq"], "aba": ca["aba"]}}
    path = os.path.join(HERE, "lane_220.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(path, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
