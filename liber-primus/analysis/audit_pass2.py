#!/usr/bin/env python3
"""Audit pass 2: the claims about the corpus comparison and the word-level statistics.

Four records the ledger still carries as unverified, each decidable from files we hold:

  K-COR-08  the two transcriptions agree on the page range they cover
  K-COR-09  the "+232 tail" discrepancy between the two transcriptions
  K-STAT-04 the doublet deficit is uniform across word lengths
  K-STAT-08 repeated whole words do not exceed the null

The last two are the interesting ones, because both are stated as *nulls* ("uniform across
buckets", "does not exceed"), and a null claim can be wrong in two ways: the number can be stale,
or the comparison can have been made against the wrong reference. Both are re-made here with a
null built from the corpus itself.

Usage: python3 analysis/audit_pass2.py [--mc 4000]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))

import lp.gematria as gp  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402
from audit_unverified import relikd_stream  # noqa: E402

N = gp.N


def enciphered_words():
    slots = L205.krisyotam_slots()
    return [gp.runes_to_indices(w) for s in slots[:-2] for w in L205.segment(s)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    out = {}

    # ---------------------------------------------------------------- K-COR-08/09
    slots = L205.krisyotam_slots()
    kir = "".join(ch for ch in "".join(slots) if ch in set(gp.RUNES))
    rel, order = relikd_stream()
    print("== the two transcriptions ==")
    print("  krisyotam %d runes, relikd %d runes, identical: %s"
          % (len(kir), len(rel), kir == rel))
    print("  chunk order used for relikd: %s" % ", ".join(order))
    print("  difference in length: %+d runes (the map quotes '+232 tail')"
          % (len(rel) - len(kir)))
    out["transcriptions"] = {"krisyotam": len(kir), "relikd": len(rel),
                             "identical": kir == rel, "delta": len(rel) - len(kir)}

    # ---------------------------------------------------------------- K-STAT-04
    words = enciphered_words()
    buckets = collections.defaultdict(lambda: [0, 0])   # length -> [pairs, doublets]
    for w in words:
        L = min(len(w), 12)
        for a, b in zip(w, w[1:]):
            buckets[L][0] += 1
            buckets[L][1] += int(a == b)
    print("\n== doublet deficit by word length (K-STAT-04) ==")
    print("%6s %8s %8s %8s %8s %8s" % ("len", "pairs", "doublets", "at 1/29", "ratio", "rate%"))
    tot_pairs = sum(v[0] for v in buckets.values())
    tot_d = sum(v[1] for v in buckets.values())
    rbar = tot_d / tot_pairs
    print("  pooled: %d doublets over %d pairs = %.5f (so a bucket at 1/29 would read %.5f)"
          % (tot_d, tot_pairs, rbar, 1 / N))
    # The claim is *uniformity*, so the reference is the pooled share, not 1/29. Testing
    # against 1/29 would only re-state the deficit that every bucket shares.
    chi = 0.0
    used = 0
    for L in sorted(buckets):
        pairs, d = buckets[L]
        if pairs < 50:
            continue
        exp = rbar * pairs
        chi += (d - exp) ** 2 / exp
        used += 1
        print("%6d %8d %8d %8.1f %8.3f %8.3f"
              % (L, pairs, d, pairs / N, d / (pairs / N), 100 * d / pairs))
    df = used - 1
    print("  homogeneity chi-square against the pooled share: %.1f on %d df  -> %s"
          % (chi, df, "uniform" if chi < df + 3 * np.sqrt(2 * df) else "HETEROGENEOUS"))
    out["bucket_chi2"] = {"chi2": chi, "df": df, "pooled_rate": rbar}

    # ---------------------------------------------------------------- K-STAT-08
    print("\n== repeated whole words (K-STAT-08) ==")
    print("%8s %10s %10s %10s" % ("minlen", "repeated", "null mean", "null p95"))
    for minlen in (1, 2, 3, 4):
        def count_repeats(ws):
            c = collections.Counter(tuple(w) for w in ws if len(w) >= minlen)
            return sum(v for v in c.values() if v > 1)
        obs = count_repeats(words)
        sims = []
        for _ in range(max(args.mc // 20, 100)):
            shuffled = []
            for w in words:
                a = np.array(w)
                rng.shuffle(a)
                shuffled.append(a.tolist())
            sims.append(count_repeats(shuffled))
        sims = np.array(sims)
        print("%8d %10d %10.1f %10.1f" % (minlen, obs, sims.mean(),
                                          float(np.percentile(sims, 95))))
        out["repeats_minlen_%d" % minlen] = {"observed": obs,
                                             "null_mean": float(sims.mean()),
                                             "null_p95": float(np.percentile(sims, 95))}
        print("         (the map quotes 488 / 197 / 16 / 0 with nulls 490 / 199 / 12 / 19)"
              if minlen == 1 else "")

    path = os.path.join(HERE, "audit_pass2.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(path, LP))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
