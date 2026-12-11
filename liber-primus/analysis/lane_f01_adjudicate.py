#!/usr/bin/env python3
"""Lane 76 -- adjudication of the F-01 flags (LP2 as a pad).

F-01 ran 280 cells (35 blobs x 4 readings x 2 signs), each maximised over 16
pad offsets, with 40 pad shuffles as the null.  Three cells came out above z = 3
and one of them (54af7c9af763b733.bin, nibbles, sign -1) reached z = +4.94, over
the z > 4.5 Bonferroni bar printed by that lane.

Two things have to be separated before that means anything:

  1. multiplicity.  The bar was computed as if one test were one chance, but a
     single cell is already a maximum over 16 offsets, and the tail of a
     maximum is not Gaussian -- lane 75 measured exactly this for the DP
     scorer (48 exceedances of z=6 where a Gaussian predicted 0.05).  So the
     flag is re-tested against a matched null with far more shuffles.
  2. scale.  The statistic is a quadgram score per rune.  English reaches
     ~-4.4 in this pipeline; the flagged cell sits at -7.43, which is the
     random-pad regime (-7.47 +- 0.01).  A 0.04 nat/rune improvement over a
     shuffled pad is not a decryption of anything, however many sigma it is.

This lane does both: it re-runs the flagged cells with N shuffles and ranks the
observed score inside the null distribution, and it reports the same statistic
on an English control so the size of the gap is on the record.

Usage:
    py -3 lane_f01_adjudicate.py --target 54af7c9af763b733 --kind nibbles --sign -1 --nshuffle 250
"""
from __future__ import annotations

import argparse
import statistics
import sys

import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_f01_lp2_as_pad as f01  # noqa: E402
import lib_numchannel as nc        # noqa: E402
from lp import score as sc         # noqa: E402


def english_control(q, n):
    """The same statistic on English, converted through the model's own rune table.

    Index is not alphabet position: `skipdecode.idx_to_trans` puts FUTHORC first,
    so a..z -> 0..25 scores as gibberish.  The letters must be mapped through the
    inverse of that table, which is what makes this control comparable to a cell.
    """
    import re

    import skipdecode as sk

    tab = sk.idx_to_trans(list(range(29)))
    rev = {}
    for i, ch in enumerate(tab):
        rev.setdefault(ch.upper(), i)
    path = os.path.join(HERE, "..", "data", "kjv.txt")
    with open(path, encoding="utf-8", errors="replace") as fh:
        txt = fh.read()
    letters = re.sub(r"[^a-z]", "", txt.lower())
    seq = [rev[c.upper()] for c in letters if c.upper() in rev][:n]
    return f01.quad_per_rune(seq, q)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, help="substring of the blob path")
    ap.add_argument("--kind", default="nibbles")
    ap.add_argument("--sign", type=int, default=-1)
    ap.add_argument("--nshuffle", type=int, default=250)
    ap.add_argument("--seed", type=int, default=3301)
    args = ap.parse_args(argv)

    import random

    blob = list(nc.unsolved())
    q = sc.default()
    rng = random.Random(args.seed)

    hit = [(n, b) for n, b in f01.targets() if args.target in n]
    if len(hit) != 1:
        print("target %r matched %d blobs: %s" % (
            args.target, len(hit), [n for n, _ in hit]))
        return 2
    name, b = hit[0]
    sym = f01.reading(b, args.kind)
    n = len(sym)
    print("target    %s" % name)
    print("blob      %d bytes -> %d symbols, reading %s, sign %+d" % (
        len(b), n, args.kind, args.sign))

    best = (-9.0, None)
    for off in f01.OFFSETS:
        v = f01.quad_per_rune(f01.apply_pad(sym, blob, off, args.sign, n), q)
        if v > best[0]:
            best = (v, off)
    print("observed  score %.4f at offset %d" % best)

    nulls = []
    for k in range(args.nshuffle):
        sh = blob[:]
        rng.shuffle(sh)
        mx = -9.0
        for off in f01.OFFSETS:
            v = f01.quad_per_rune(f01.apply_pad(sym, sh, off, args.sign, n), q)
            if v > mx:
                mx = v
        nulls.append(mx)
        if (k + 1) % 50 == 0:
            mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
            print("  %4d shuffles: null max mean %.4f sd %.4f, best null %.4f, z of observed %+.2f"
                  % (k + 1, mu, sd, max(nulls), (best[0] - mu) / sd if sd else 0.0))
            sys.stdout.flush()

    mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
    z = (best[0] - mu) / sd if sd else 0.0
    rank = sum(1 for v in nulls if v >= best[0])
    print()
    print("null (matched, %d shuffles): mean %.4f sd %.4f  min %.4f  max %.4f"
          % (len(nulls), mu, sd, min(nulls), max(nulls)))
    print("observed %.4f -> z %+.2f, and %d of %d shuffled pads reach it (p_emp = %.3f)"
          % (best[0], z, rank, len(nulls), (rank + 1) / (len(nulls) + 1)))
    eng = english_control(q, n)
    sep = eng - mu
    print("English control through the model's own rune table, n=%d: %.4f" % (n, eng))
    print("  full separation of this statistic (English minus shuffled pad): %.2f nats/rune" % sep)
    print("  observed sits %.2f nats above the null = %.0f %% of a perfect decrypt"
          % (best[0] - mu, 100.0 * (best[0] - mu) / sep if sep else 0.0))
    print()
    if rank > 0.02 * len(nulls):
        print("VERDICT: not a flag. A shuffled pad reaches this score in %d/%d tries."
              % (rank, len(nulls)))
    elif (best[0] - mu) < 0.5 * sep:
        print("VERDICT: statistically above the matched null, but only %.0f %% of the way to English"
              % (100.0 * (best[0] - mu) / sep if sep else 0.0))
        print("         the decrypt is not readable text, so this is a structural artefact of the")
        print("         blob (local statistics the shuffled pad cannot destroy), not a pad hit.")
    else:
        print("VERDICT: read the decrypt by hand -- it is inside 1 nat/rune of English.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
