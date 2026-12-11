#!/usr/bin/env python3
"""Lane 230 -- what the sacred-prime theme can still give, tested rather than argued.

The theme is not a hunch: K-STR-11 verified that the PARABLE's three sentences sum to 1259,
1031 and 1229 under the Gematria valuation, that their product is 1 595 277 641, and that the
reversal of that product is prime -- exact to the digit, with two traps in the derivation. So
the author demonstrably uses valuation arithmetic. What follows from that is a set of
*testable* consequences, and the project has only ever tested two of them (sentence scale: no,
K-STR-06; word scale: no, K-STR-13).

Three remain, and each is decisive in one direction:

  1. PAGE SCALE. If primes mark anything, they mark pages: is a page's rune count prime more
     often than chance, and is a page's total valuation prime more often than chance? Both
     have an exact binomial reference, so this needs no null simulation for the count and a
     shuffle for the valuation.

  2. A PRIME-INDEXED SELF-KEY. The AN END page is solved with k_i = (prime_i - 1) mod 29, and
     that stream is then excluded for the rest of the block at 63 sigma (K-COR-19) -- but only
     *that* stream. A prime can also act as an *index into the book*: k_i = book[prime_i mod
     N]. That construction sits in no excluded class (K-EX-12 is additive concatenated keytext,
     K-EX-18 is a plaintext-independent stream and this one is book-derived), and it costs one
     decode with a matched null.

  3. PRIME-STEP TRANSPOSITION. A permutation whose step is prime-driven (Josephus with a prime
     step). The doublet census already kills transposition in general (a permutation keeps the
     stream's own adjacency statistics, which measure 446 doublets against the observed 86),
     so this is a consistency check rather than a live line -- it is here so the map can say
     the class is closed by the census and not by a missing experiment.

Usage: python3 analysis/lane_230_primes.py [--null 200]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from math import log, sqrt

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402
from lp import score as _score  # noqa: E402
from lp.gematria import indices_to_translit  # noqa: E402

N = gp.N
RUNE_SET = set(gp.RUNES)
PRIME = np.array([p for (_i, _r, _t, p) in gp.GEMATRIA], dtype=np.int64)
LP = os.path.dirname(HERE)
SRC = os.path.join(LP, "data", "krisyotam_runes.txt")


def prime_mask(n):
    """Boolean sieve: mask[k] is True iff k is prime.  (The first cut returned the *list* of
    primes here, which made `table[13356]` the 13 356th prime and every page count 'prime' --
    the shuffle control caught it, which is the only reason this line is right.)"""
    sieve = np.ones(n + 1, dtype=bool)
    sieve[:2] = False
    for p in range(2, int(n ** 0.5) + 1):
        if sieve[p]:
            sieve[p * p::p] = False
    return sieve


def is_prime_scalar(n, mask):
    return 2 <= n < mask.size and bool(mask[n])


def slots():
    return open(SRC, encoding="utf-8").read().split("%")


def page_indices():
    out = []
    for chunk in slots()[:-2]:
        idx = gp.runes_to_indices("".join(ch for ch in chunk if ch in RUNE_SET))
        if idx:
            out.append(np.asarray(idx, dtype=np.int64))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--null", type=int, default=200)
    ap.add_argument("--json", default="analysis/lane_230.json")
    args = ap.parse_args()

    sc = _score.default()
    tab = prime_mask(4000000)
    pages = page_indices()
    print("pages %d, runes %d" % (len(pages), sum(p.size for p in pages)))

    # ---- 1. page scale --------------------------------------------------------
    print("\n== 1. page scale ==")
    counts = np.array([p.size for p in pages])
    prime_counts = np.array([is_prime_scalar(int(c), tab) for c in counts])
    exp_counts = sum(1.0 / log(c) for c in counts if c > 2)
    obs = int(prime_counts.sum())
    sd = sqrt(exp_counts * (1 - 1.0 / 90.0))
    print("page rune counts prime: %d of %d, expected %.1f (z = %+.2f)"
          % (obs, counts.size, exp_counts, (obs - exp_counts) / sd))
    print("counts: %s" % counts.tolist())

    sums = np.array([int(PRIME[p].sum()) for p in pages])
    prime_sums = np.array([is_prime_scalar(int(s), tab) for s in sums])
    exp_s = sum(1.0 / log(s) for s in sums)
    print("page total valuation prime: %d of %d, expected %.1f (z = %+.2f)"
          % (int(prime_sums.sum()), sums.size, exp_s,
             (int(prime_sums.sum()) - exp_s) / sqrt(max(exp_s * 0.8, 1e-9))))
    print("page sums: %s" % sums.tolist())

    rng = np.random.default_rng(230)
    flat_all = np.concatenate(pages)
    sh_hits = []
    for _ in range(1000):
        sh = rng.permutation(flat_all)
        b, h = 0, 0
        for p in pages:
            s = int(PRIME[sh[b:b + p.size]].sum())
            b += p.size
            h += is_prime_scalar(s, tab)
        sh_hits.append(h)
    sh_hits = np.array(sh_hits)
    print("within-block shuffle keeps the lengths and the multiset: %d of 1 000 shuffles "
          "give at least the observed %d prime page sums (null mean %.1f, sd %.1f)"
          % (int((sh_hits >= int(prime_sums.sum())).mean() * 1000), int(prime_sums.sum()),
             sh_hits.mean(), sh_hits.std(ddof=1)))

    # ---- 2. prime-indexed self-key -------------------------------------------
    print("\n== 2. prime-indexed self-key ==")
    idx = flat_all
    n = idx.size
    nprime = 200000
    primes = np.nonzero(prime_mask(nprime))[0]
    pv = primes[1:1 + n]                     # 3, 5, 7, ... -- skip 2 as the AN END solve did

    variants = {
        "book[p_i mod N]": idx[pv % n],
        "book[(p_i-1) mod N]": idx[(pv - 1) % n],
        "book[cumsum(p_i) mod N]": idx[np.cumsum(pv) % n],
        "book[prime_gap cumsum mod N]": idx[np.cumsum(np.diff(primes)[:n]) % n],
    }
    base = sc.score_norm(indices_to_translit([int(x) for x in idx]))
    print("ciphertext as scored: %+.4f" % base)
    rows = []
    for name, k in variants.items():
        for sign in (+1, -1):
            p = (idx + sign * k) % N
            s = sc.score_norm(indices_to_translit([int(x) for x in p]))
            rows.append({"variant": name, "sign": sign, "score": s})
            print("  %-28s sign %+d  %+.4f" % (name, sign, s))

    nulls = []
    for _ in range(args.null):
        c = int(rng.integers(1, n))                   # matched null: the same construction,
        kk = idx[(pv + c) % n]                        # a random phase on the same primes
        p = (idx + kk) % N
        nulls.append(sc.score_norm(indices_to_translit([int(x) for x in p])))
    nulls = np.array(nulls)
    best = max(r["score"] for r in rows)
    print("null: %d random index streams, mean %+.4f sd %.4f max %+.4f"
          % (nulls.size, nulls.mean(), nulls.std(ddof=1), nulls.max()))
    print("best prime-indexed decode %+.4f -> %s"
          % (best, "no signal" if best < nulls.max() else "ABOVE the null max, inspect"))

    # ---- 3. prime-step transposition ----------------------------------------
    print("\n== 3. prime-step transposition (consistency check) ==")
    eq = int(np.count_nonzero(idx[1:] == idx[:-1]))
    print("the ciphertext has %d doublets in %d pairs; a permutation keeps the underlying "
          "text's adjacency statistics, and a permuted stream measures 446.9 +- 20.6 "
          "(K-STAT-20), so no transposition of this stream can be its own ciphertext" %
          (eq, idx.size - 1))

    out = {"pages": len(pages), "page_counts": counts.tolist(),
           "page_counts_prime": obs, "page_counts_expected": exp_counts,
           "page_sums": sums.tolist(),
           "page_sums_prime": int(prime_sums.sum()), "page_sums_expected": exp_s,
           "shuffle_ge": float((sh_hits >= int(prime_sums.sum())).mean()),
           "selfkey": rows, "null_mean": float(nulls.mean()),
           "null_sd": float(nulls.std(ddof=1)), "null_max": float(nulls.max()),
           "ciphertext_score": base, "doublets": eq}
    with open(args.json, "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote", args.json)


if __name__ == "__main__":
    main()
