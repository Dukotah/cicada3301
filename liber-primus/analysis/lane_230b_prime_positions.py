#!/usr/bin/env python3
"""Lane 230b -- two last prime statistics on the ciphertext itself.

Everything prime-shaped that a ciphertext can carry has been tested at sentence, word and page
scale, and as key material. Two remain, both cheap and both on the ciphertext rather than on a
model of it:

  1. are the *positions* of the 86 surviving doublets prime more often than chance?  A schedule
     keyed on primality would have been invisible to the mod-2..12 residue sweep of K-STAT-23,
     because the primes mod m are not a residue class;
  2. is the *distance* between consecutive doublets a prime more often than chance?  Same
     argument for the gaps.

Neither can rescue the mechanism if it comes out flat, but a hit either way would be the first
positional structure the census has ever shown.

Usage: python3 analysis/lane_230b_prime_positions.py
"""
from __future__ import annotations

import json
import os
import sys
from math import log

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402

N = gp.N
RUNE_SET = set(gp.RUNES)
LP = os.path.dirname(HERE)
SRC = os.path.join(LP, "data", "krisyotam_runes.txt")


def mask(n):
    s = np.ones(n + 1, dtype=bool)
    s[:2] = False
    for p in range(2, int(n ** 0.5) + 1):
        if s[p]:
            s[p * p::p] = False
    return s


def stream():
    out = []
    for chunk in open(SRC, encoding="utf-8").read().split("%")[:-2]:
        out.extend(gp.runes_to_indices("".join(ch for ch in chunk if ch in RUNE_SET)))
    return np.asarray(out, dtype=np.int64)


def main():
    idx = stream()
    m = mask(idx.size + 10)
    pos = np.nonzero(idx[1:] == idx[:-1])[0] + 1        # 1-based position of the repeat
    print("doublets %d at positions (1-based) %s" % (pos.size, pos.tolist()))

    prime_pos = int(m[pos].sum())
    exp = float(sum(1.0 / log(p) for p in pos if p > 2))
    sd = float(np.sqrt(exp))
    print("\n1. prime positions: %d of %d, expected %.1f (z = %+.2f)"
          % (prime_pos, pos.size, exp, (prime_pos - exp) / sd))

    # a proper null: draw 20 000 random position sets of the same size
    rng = np.random.default_rng(230)
    draws = []
    for _ in range(20000):
        s = rng.choice(idx.size, size=pos.size, replace=False) + 1
        draws.append(int(m[s].sum()))
    draws = np.array(draws)
    print("   random position sets: mean %.2f sd %.2f, p(>= %d) = %.3f"
          % (draws.mean(), draws.std(ddof=1), prime_pos,
             float((draws >= prime_pos).mean())))

    gaps = np.diff(pos)
    pg = int(m[gaps].sum()) if gaps.size else 0
    exp_g = float(sum(1.0 / log(g) for g in gaps if g > 2))
    sd_g = float(np.sqrt(exp_g))
    print("\n2. prime gaps between doublets: %d of %d, expected %.1f (z = %+.2f)"
          % (pg, gaps.size, exp_g, (pg - exp_g) / sd_g))
    print("   gaps: %s" % gaps.tolist())

    out = {"doublet_positions": pos.tolist(), "prime_positions": prime_pos,
           "prime_positions_expected": exp,
           "p_random_ge": float((draws >= prime_pos).mean()),
           "gaps": gaps.tolist(), "prime_gaps": pg,
           "prime_gaps_expected": exp_g}
    with open("analysis/lane_230b.json", "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_230b.json")


if __name__ == "__main__":
    main()
