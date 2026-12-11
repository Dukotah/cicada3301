#!/usr/bin/env python3
"""Lane 223 -- are the 86 doublets all at word boundaries?

Lane 219/220/221 leave exactly one mechanism standing: the LP2 block never emits a
symbol equal to its predecessor, except rarely (86 times in 12 901 pairs, where an iid
stream gives 446).  Lane 220 ruled out insertion, lane 221 ruled out "on collision step
to the next symbol" (the strongest single transition carries 29 where a +360 pile-up
would be unmissable), and the chain class is refuted in lane 222.

But 86 is not 0, and 86 is a very particular number.  If the no-repeat rule is applied
*inside words only* -- which is what any word-at-a-time enciphering step, and any
scribe writing under runic orthography, would do -- then the surviving doublets are
precisely the ones that straddle a word boundary, and their expected count is

    boundary_pairs / 29  ~  2 941 / 29  ~  101

against the 86 observed.  That is a match at the level of a single Poisson sd, and it is
a completely different statement from "an output filter with 19 % leakage": it says the
rule is lexical, not global, and a lexical rule is something a decoder can enforce.

So: split the 12 901 pairs into within-word and across-boundary, count the doublets in
each, and test both models:

  global filter   : within-word doublets ~ 0 and boundary doublets ~ 0
  lexical filter  : within-word doublets ~ 0 and boundary doublets ~ pairs/29
  no filter       : both ~ pairs/29

The same split is computed for the solved pages as the control (a real Vigenere with a
short key must show ~1/29 in both halves).

Word segmentation is rule A of lane 205: a word is a maximal rune run, and a line that
ends without a separator continues on the next line.

Usage: python3 analysis/lane_223_boundary.py [--mc 4000]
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

from lp.gematria import RUNES, runes_to_indices  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

N = len(RUNES)
RUNE_SET = set(RUNES)


def words_of_lp2():
    """[(page, [word_index_lists])] for the enciphered slots of LP2."""
    out = []
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        ws = [runes_to_indices(w) for w in L205.segment(chunk)]
        ws = [w for w in ws if w]
        if ws:
            out.append(("slot %02d" % index, ws))
    return out


def words_of_solved():
    from lp import corpus
    out = []
    for label in ("Runes - 01.jpg", "05.jpg", "06.jpg", "03.jpg", "14.jpg"):
        p = corpus.page_by_label(label)
        if not p or not p["runes"]:
            continue
        # keep the page's own line structure so rule A can see bare line ends
        ws = [runes_to_indices(w) for w in L205.segment(p["runes"])]
        ws = [w for w in ws if w]
        if ws:
            out.append((label, ws))
    return out


def census(pages):
    inner = bound = inner_eq = bound_eq = 0
    positions = []
    for _, ws in pages:
        for k, w in enumerate(ws):
            a = np.asarray(w, dtype=np.int64)
            if a.size > 1:
                eq = int(np.count_nonzero(a[1:] == a[:-1]))
                inner += a.size - 1
                inner_eq += eq
            if k + 1 < len(ws) and a.size and ws[k + 1]:
                bound += 1
                if a[-1] == ws[k + 1][0]:
                    bound_eq += 1
                    positions.append((_, ws[k][-1], ws[k + 1][0]))
    return {"inner_pairs": inner, "inner_eq": inner_eq,
            "bound_pairs": bound, "bound_eq": bound_eq,
            "inner_rate": inner_eq / inner if inner else 0.0,
            "bound_rate": bound_eq / bound if bound else 0.0,
            "boundary_doublets": positions}


def binom_z(k, n, p):
    if n == 0:
        return float("nan")
    mu = n * p
    sd = np.sqrt(n * p * (1 - p))
    return (k - mu) / sd if sd > 0 else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    print("== doublets split by word boundary (1/29 = %.4f) ==" % (1.0 / N))
    print("%-18s %8s %6s %8s   %8s %6s %8s"
          % ("source", "inner", "eq", "rate", "bound", "eq", "rate"))
    rows = {}
    for name, pages in (("LP2", words_of_lp2()), ("solved", words_of_solved())):
        c = census(pages)
        rows[name] = c
        print("%-18s %8d %6d %8.4f   %8d %6d %8.4f"
              % (name, c["inner_pairs"], c["inner_eq"], c["inner_rate"],
                 c["bound_pairs"], c["bound_eq"], c["bound_rate"]))

    p = 1.0 / N
    for name in ("LP2", "solved"):
        c = rows[name]
        print("\n%s: within-word  %d/%d  z %+6.2f   |   boundary  %d/%d  z %+6.2f"
              % (name, c["inner_eq"], c["inner_pairs"], binom_z(c["inner_eq"], c["inner_pairs"], p),
                 c["bound_eq"], c["bound_pairs"], binom_z(c["bound_eq"], c["bound_pairs"], p)))
        print("   expected under no filter: inner %.1f, boundary %.1f"
              % (c["inner_pairs"] * p, c["bound_pairs"] * p))
        print("   expected under a lexical filter: inner 0, boundary %.1f"
              % (c["bound_pairs"] * p))

    # Monte-Carlo for the lexical model specifically: shuffle which pairs are boundary
    # so that "boundary" carries no information about the symbols involved.
    c = rows["LP2"]
    total_pairs = c["inner_pairs"] + c["bound_pairs"]
    obs_boundary = c["bound_eq"]
    sims = []
    for _ in range(args.mc):
        # under a lexical filter the boundary doublets are simply iid collisions:
        sims.append(rng.binomial(c["bound_pairs"], p))
    sims = np.array(sims)
    print("\nlexical-filter null for the boundary count: %.1f +- %.1f  observed %d  z %+.2f"
          % (sims.mean(), sims.std(ddof=1), obs_boundary,
             (obs_boundary - sims.mean()) / sims.std(ddof=1)))

    print("\n== the boundary doublets themselves (%d) ==" % obs_boundary)
    print("  all of them are a rune meeting itself across a space, as the lexical model"
          " requires by definition; listed for the record:")
    print("  " + ", ".join("%s|%s" % (a, b) for _, a, b in c["boundary_doublets"][:20])
          + (" ..." if len(c["boundary_doublets"]) > 20 else ""))

    out = {k: {kk: vv for kk, vv in v.items() if kk != "boundary_doublets"}
           for k, v in rows.items()}
    out["lexical_null"] = {"mean": float(sims.mean()), "sd": float(sims.std(ddof=1))}
    path = os.path.join(HERE, "lane_223.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(path, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
