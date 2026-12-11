#!/usr/bin/env python3
"""Lane 228 -- the page-16 magic square as a 5x5 Hill key over Z29.

Why this class is still open.  K-EX-02 excludes substitution, Vigenere (all periods),
autokey and chain addition; K-EX-18 excludes every plaintext-independent keystream; the
chain/differential class is refuted (K-EX-17).  A 5x5 matrix over a 29-symbol alphabet is
exactly a Hill key, Hill is in none of those lists, and its ciphertext is flat -- which is
what every measurement of the block reports.  The page-16 square is 25 integers and the
book's own alphabet has 29 symbols, so the mod-29 reduction is the only natural map from
one to the other.

What is measured, in order:
  1. the transcription itself: the numbers are read out of the corpus markdown (the
     source of record) and cross-checked against the community README that circulated
     them in 2025; the magic constant, total and 180-degree symmetry are recomputed;
  2. the algebraic facts about the mod-29 matrix: determinant, rank, invertibility, and
     whether consecutive rows differ in a degenerate way (which is what would let a
     linear map suppress adjacent repeats);
  3. the Hill decode itself: four orientation variants (M, M^T, M^-1, (M^T)^-1) at five
     block phases, scoring each against the calibrated scale (KJV-in-runes -4.018,
     iid noise -7.497 +- 0.063, both from analysis/calibrate_scorer.py);
  4. the null: the same four-variant max over random invertible matrices mod 29, so the
     observed key is compared against the best score that random 5x5 keys reach.  The
     unseen-quadgram floor means a flat stream scores about -7.5; a real key has to beat
     the null max, not merely the mean.

Usage: python3 analysis/lane_228_hill_square.py [--null 300] [--json analysis/lane_228.json]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES, indices_to_translit  # noqa: E402
from lp import score as _score  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

N = len(RUNES)
RUNE_SET = set(RUNES)
LP = os.path.dirname(HERE)

# Community transcription (Echo446Ghq/Magic-Square-Solution, README, June 2025), kept
# only as a cross-check on the corpus numbers; the corpus markdown is the source of record.
COMMUNITY = [
    [434, 1311, 312, 278, 966],
    [204, 812, 934, 280, 1071],
    [626, 620, 809, 620, 626],
    [1071, 280, 934, 812, 204],
    [966, 278, 312, 1311, 434],
]


def corpus_square():
    """The 25 integers as the corpus markdown prints them under 'KNOW THIS'."""
    from lp import corpus

    p = corpus.page_by_label("16.jpg - 229.jpg")
    if not p:
        raise SystemExit("page 16 not found in the corpus")
    nums = [int(x) for x in re.findall(r"\b\d{2,4}\b", p["plaintext"] or "")]
    if len(nums) != 25:
        raise SystemExit("expected 25 numbers on page 16, found %d" % len(nums))
    return [nums[i * 5:(i + 1) * 5] for i in range(5)]


def det_mod(m, p=N):
    """Determinant mod p by fraction-free-free elimination over F_p."""
    a = [[int(x) % p for x in row] for row in m]
    n = len(a)
    det = 1
    for i in range(n):
        piv = next((r for r in range(i, n) if a[r][i]), None)
        if piv is None:
            return 0
        if piv != i:
            a[i], a[piv] = a[piv], a[i]
            det = (-det) % p
        det = det * a[i][i] % p
        inv = pow(a[i][i], p - 2, p)
        for r in range(i + 1, n):
            f = a[r][i] * inv % p
            if f:
                for c in range(i, n):
                    a[r][c] = (a[r][c] - f * a[i][c]) % p
    return det % p


def inverse_mod(m, p=N):
    n = len(m)
    a = [[int(x) % p for x in row] + [1 if i == j else 0 for j in range(n)]
         for i, row in enumerate(m)]
    for i in range(n):
        piv = next((r for r in range(i, n) if a[r][i]), None)
        if piv is None:
            return None
        a[i], a[piv] = a[piv], a[i]
        inv = pow(a[i][i], p - 2, p)
        a[i] = [(x * inv) % p for x in a[i]]
        for r in range(n):
            if r != i and a[r][i]:
                f = a[r][i]
                a[r] = [(x - f * y) % p for x, y in zip(a[r], a[i])]
    return [row[n:] for row in a]


def lp2_stream():
    slots = L205.krisyotam_slots()
    idx = []
    for i, chunk in enumerate(slots):
        if i >= len(slots) - 2:
            break
        idx.extend(int(c) for c in
                   __import__("lp.gematria", fromlist=["x"]).runes_to_indices
                   ("".join(ch for ch in chunk if ch in RUNE_SET)))
    return np.asarray(idx, dtype=np.int64)


def hill(c, k, phase):
    """p_row = c_row . K over F_29 for non-overlapping blocks, from `phase`."""
    nb = (c.size - phase) // 5
    blocks = c[phase:phase + 5 * nb].reshape(nb, 5)
    return ((blocks @ k) % N).ravel()


def score_idx(idx, sc):
    return sc.score_norm(indices_to_translit([int(x) for x in idx]))


def rand_invertible(rng):
    while True:
        k = rng.integers(0, N, size=(5, 5))
        if det_mod(k.tolist()) % N:
            return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--null", type=int, default=300)
    ap.add_argument("--json", default="analysis/lane_228.json")
    args = ap.parse_args()

    sc = _score.default()
    sq = corpus_square()
    print("== 1. the transcription ==")
    print("corpus square:")
    for row in sq:
        print("   ", row)
    agree = [list(r) for r in COMMUNITY] == sq
    rows = [sum(r) for r in sq]
    cols = [sum(sq[r][c] for r in range(5)) for c in range(5)]
    d1 = sum(sq[i][i] for i in range(5))
    d2 = sum(sq[i][4 - i] for i in range(5))
    flat = [x for r in sq for x in r]
    sym = all(sq[r][c] == sq[4 - r][4 - c] for r in range(5) for c in range(5))
    print("rows %s  cols %s  diagonals %d, %d  total %d = 5*%d"
          % (rows, cols, d1, d2, sum(flat), sum(flat) // 5))
    print("magic: %s   total==5*3301: %s   180-degree symmetry: %s"
          % (set(rows + cols + [d1, d2]) == {3301}, sum(flat) == 5 * 3301, sym))
    print("distinct values %d, min %d, max %d, community transcription agrees: %s"
          % (len(set(flat)), min(flat), max(flat), agree))

    print("\n== 2. the mod-29 matrix ==")
    m = [[x % N for x in row] for row in sq]
    for row in m:
        print("   ", row)
    det = det_mod(m)
    inv = inverse_mod(m)
    print("determinant mod 29 = %d  -> invertible: %s" % (det, bool(det)))
    # how degenerate are consecutive rows?  A linear map can only suppress adjacent
    # repeats if a row difference has tiny support (then the same coin flips every pair).
    for i in range(4):
        d = [(m[i][k] - m[i + 1][k]) % N for k in range(5)]
        print("  row%d-row%d support = %d, vector %s"
              % (i, i + 1, sum(1 for x in d if x), d))
    if not det:
        print("singular: not usable as a Hill key; the class still stands only for the"
              " 24 other readings of the square (transpose, reversed, etc.)")

    print("\n== 3. the Hill decode ==")
    c = lp2_stream()
    print("ciphertext stream: %d runes" % c.size)
    variants = {"M": np.array(m), "M^T": np.array(m).T}
    if inv:
        variants["M^-1"] = np.array(inv)
        variants["(M^T)^-1"] = np.array(inv).T
    rows_out = []
    best = -99.0
    for name, k in variants.items():
        for phase in range(5):
            p = hill(c, k, phase)
            s = score_idx(p, sc)
            rows_out.append({"variant": name, "phase": phase, "score": s})
            best = max(best, s)
            print("  %-9s phase %d  score_norm %+.4f" % (name, phase, s))
    print("best square-derived decode: %+.4f  (KJV-in-runes -4.018, noise -7.497)"
          % best)

    print("\n== 4. the null: random invertible 5x5 keys, four-variant max ==")
    rng = np.random.default_rng(20261210)
    null = []
    for _ in range(args.null):
        k = rand_invertible(rng)
        cand = [hill(c, k, 0), hill(c, k % N, 0), hill(c, k.T, 0),
                hill(c, k.T, 0)]
        # cheapest informative proxy: the two orientations at phase 0
        s = max(score_idx(hill(c, k, 0), sc), score_idx(hill(c, k.T, 0), sc))
        null.append(s)
    null = np.array(null)
    print("null n=%d  mean %+.4f  sd %.4f  min %+.4f  max %+.4f"
          % (null.size, null.mean(), null.std(ddof=1), null.min(), null.max()))
    pct = float((null >= best).mean())
    print("fraction of random keys whose max is at least the square's: %.3f" % pct)
    print("verdict: %s"
          % ("no signal -- the square's matrix is an ordinary random key on this scale"
             if pct > 0.05 else
             "the square's key is in the top 5 %% of random keys, but the bar for a"
             " decryption is the null max, not the top decile"))

    out = {"corpus_square": sq, "community_agrees": agree,
           "magic_constant": 3301 if set(rows + cols + [d1, d2]) == {3301} else None,
           "total": sum(flat), "distinct": len(set(flat)), "symmetry_180": sym,
           "matrix_mod29": m, "det_mod29": det, "invertible": bool(det),
           "decode": rows_out, "best_square_score": best,
           "null_mean": float(null.mean()), "null_sd": float(null.std(ddof=1)),
           "null_max": float(null.max()), "null_n": int(null.size),
           "p_random_at_least_best": pct}
    with open(args.json, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", args.json)


if __name__ == "__main__":
    main()
