#!/usr/bin/env python3
"""Lane 227 -- where the 86 doublets actually are: inside a word, or across a word break?

Why this is the decisive census.  The map's surviving class is an output filter that
re-draws on collision, and the census prediction for it is 0 doublets.  LP2 has 86, so
either the filter does not exist or it is applied to something narrower than the rune
stream we census.  The candidates are decidable without a key:

  interior doublet (no separator between the two runes) -> a strictly applied rule
      cannot leak inside a word; that would refute the filter class outright;
  boundary doublet ('-' between them)                  -> the filter runs per word, and
      the censused stream is the concatenation, so boundary repeats come for free.

The expected count at boundaries is (number of word breaks) / 29 if the runes on either
side are effectively independent, so the test has a predicted magnitude and not just a
direction.  `data/krisyotam_runes.txt` marks word breaks with '-' (2 764 of them) and
page slots with '%' (56); the `%`-split stream that lanes 219-226 census throws the
'-' away, which is why the deficit looked uniform.

Usage: python3 analysis/lane_227_doublet_positions.py [--json analysis/lane_227_positions.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from math import lgamma, log, exp

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES, runes_to_indices  # noqa: E402

N = len(RUNES)
RUNE_SET = set(RUNES)
LP = os.path.dirname(HERE)
SRC = os.path.join(LP, "data", "krisyotam_runes.txt")
WORD_SEP = "-"
SLOT_SEP = "%"


def slots():
    raw = open(SRC, encoding="utf-8").read()
    return raw.split(SLOT_SEP)


def payload_chunks():
    s = slots()
    return [(i, c) for i, c in enumerate(s) if i < len(s) - 2]


def binom_cdf_le(k, n, p=1.0 / N):
    if k < 0:
        return 0.0
    lg = lgamma
    return sum(exp(lg(n + 1) - lg(j + 1) - lg(n - j + 1) + j * log(p) + (n - j) * log(1 - p))
               for j in range(k + 1))


def scan():
    """(slot, rune char, word-sep-before) for every enciphered rune, in book order."""
    rec = []
    for si, chunk in payload_chunks():
        sep = False
        for ch in chunk:
            if ch in RUNE_SET:
                rec.append((si, ch, sep))
                sep = False
            elif ch == WORD_SEP:
                sep = True
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="analysis/lane_227_positions.json")
    args = ap.parse_args()

    rec = scan()
    idx = np.asarray(runes_to_indices("".join(r[1] for r in rec)), dtype=np.int64)
    slot_of = np.array([r[0] for r in rec])
    sep = np.array([r[2] for r in rec], dtype=bool)[1:]

    eq = idx[1:] == idx[:-1]
    bnd = int(sep.sum())
    interior_pairs = int((~sep).sum())
    n_bnd = int((eq & sep).sum())
    n_int = int((eq & ~sep).sum())

    print("runes %d  pairs %d  doublets %d" % (idx.size, eq.size, int(eq.sum())))
    print("word breaks between pairs: %d (%.1f%%)" % (bnd, 100.0 * bnd / eq.size))
    print("doublets at a word break : %d of %d = %.2f%%   expected %.1f"
          % (n_bnd, bnd, 100.0 * n_bnd / max(bnd, 1), bnd / N))
    print("doublets inside a word   : %d of %d = %.2f%%   expected %.1f"
          % (n_int, interior_pairs, 100.0 * n_int / max(interior_pairs, 1),
             interior_pairs / N))
    p_bnd = binom_cdf_le(n_bnd, bnd)
    p_int = binom_cdf_le(n_int, interior_pairs)
    print("P(at-break  <= %d | 1/29) = %.4g" % (n_bnd, p_bnd))
    print("P(interior  <= %d | 1/29) = %.4g" % (n_int, p_int))

    print("\n%-6s %6s %5s %7s %5s %5s" % ("slot", "runes", "brks", "at-brk", "int", "eq"))
    per = {}
    for s in range(int(slot_of.max()) + 1):
        m = slot_of == s
        if not m.any():
            continue
        a = idx[m]
        sb = np.array([r[2] for r in rec if r[0] == s], dtype=bool)[1:]
        e = a[1:] == a[:-1]
        per[s] = {"n": int(a.size), "breaks": int(sb.sum()),
                  "at_break": int((e & sb).sum()), "interior": int((e & ~sb).sum()),
                  "eq": int(e.sum())}
        print("%-6d %6d %5d %7d %5d %5d" % (s, a.size, sb.sum(), per[s]["at_break"],
                                            per[s]["interior"], per[s]["eq"]))

    # what do the other separator codes mean?  '.' (183) and '/' (604) and '&' (18)
    raw = open(SRC, encoding="utf-8").read()
    print("\nseparator inventory: '-' %d, '/' %d, '.' %d, '&' %d, '$' %d, '7' %d"
          % (raw.count("-"), raw.count("/"), raw.count("."), raw.count("&"),
             raw.count("$"), raw.count("7")))

    out = {"runes": int(idx.size), "pairs": int(eq.size), "doublets": int(eq.sum()),
           "word_breaks": bnd, "at_break_doublets": n_bnd,
           "interior_pairs": interior_pairs, "interior_doublets": n_int,
           "p_at_break_le": p_bnd, "p_interior_le": p_int,
           "per_slot": {str(k): v for k, v in per.items()}}
    with open(args.json, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", args.json)


if __name__ == "__main__":
    main()
