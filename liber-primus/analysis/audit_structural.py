#!/usr/bin/env python3
"""Adjudicate the five structural claims (K-STR-*) against the measurements we now hold.

Three of them turn out to be settled by work already in the ledger, one is provable outright,
and one has been overtaken by the lanes of this session:

  K-STR-01  "word boundaries are preserved by the cipher" -- an inference from two nulls
  K-STR-02  "the cipher substitutes position by position inside words" -- the conjunction
  K-STR-03  "the doublet deficit is mechanism-side, not key-side" -- a theorem, and K-EX-18 is
            its proof: for c = p + k with any key independent of the plaintext, P(c_i = c_i+1)
            is exactly 1/29, so no key distribution can produce the observed 1/150
  K-STR-04  "no word-level codebook" -- holds, with the planted control located
  K-STR-07  "at least four mechanisms reproduce the doublet statistic equally well" -- no longer
            true as stated, because the rest of this session's census separated them

Run: python3 analysis/audit_structural.py [--dry-run]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CLI = [sys.executable, os.path.join(HERE, "map_ledger.py")]
A2 = "analysis/audit_pass2.json"
L197 = "analysis/lane_197_word_repeats.py"
L219 = "analysis/lane_219.json"

VERDICTS = [
    ("K-STR-01", "bounded",
     "the separators behave like word boundaries, and that is all we can say: the first rune of a "
     "word is unprivileged (ratio 1.007 against the interior, recomputed) and whole-word repeats "
     "sit under a length-and-monogram-matched null at every minimum length (K-STAT-26). Neither "
     "null can confirm that the *cipher* preserved a boundary, because the plaintext word lengths "
     "are not recoverable: the tokens run 0.63 runes longer than English written in runes "
     "(K-COR-17). Two nulls passed, one inference made -- hence bounded, not established",
     A2),
    ("K-STR-02", "bounded",
     "a conjunction of K-STR-01, K-STAT-06 and K-STAT-26, all of which now recompute cleanly, so "
     "the composition stands as well as its parts. It is still an inference rather than a "
     "measurement: the one direct test of 'position by position' would be that ciphertext word "
     "lengths equal plaintext word lengths, and that test is blocked by the same length excess "
     "(K-COR-17, K-OPEN-12). Anything that preserves adjacency passes this pair of nulls",
     A2),
    ("K-STR-03", "established",
     "and it is stronger than the claim: this is arithmetic, not a measurement. With c = p + k "
     "for k independent of p, P(c_i = c_i+1) = 1/29 exactly, for any plaintext and any "
     "distribution on k, because k_i - k_i+1 must hit one fixed value. No key-side property can "
     "produce the observed 1/150, so the deficit cannot be on the key side. K-EX-18 is the same "
     "argument stated as a closure over keystream families",
     L219),
    ("K-STR-04", "established",
     "holds with its power control located: whole-word repeats sit under the null at every minimum "
     "length (K-STAT-26), and lane 197 carries the planted codebook that shows the instrument "
     "would have seen one (planted score 30 against a null p95 of 19). The bound is the one the "
     "lane states: this rules out a codebook over the *observed tokens*, not a codebook that "
     "changes the tokenisation itself",
     L197),
    ("K-STR-07", "superseded",
     "overtaken by this session's census and superseded by K-STR-09. Upstream's 'at least four "
     "constructions give 86 doublets and are indistinguishable' was true when the only statistic "
     "was the doublet count; the joint census now separates them -- insertion (ABA 441 vs 446.7, "
     "z -0.25), a fixed increment on collision (largest transition 29 vs 15.3), a lexical rule "
     "(within 64/10 179, across 22/2 722, both suppressed), a positional schedule (no residue "
     "class mod 2..12) and a per-symbol exemption (chi-square p = 0.54) are each excluded. What "
     "survives is one global biased coin with retention 0.193 +- 0.038",
     L219),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    for cid, to, reason, ev in VERDICTS:
        print("%-10s -> %-11s %s" % (cid, to, reason[:100] + ("..." if len(reason) > 100 else "")))
        if args.dry_run:
            continue
        r = subprocess.run(CLI + ["promote", "--id", cid, "--to", to, "--reason", reason,
                                  "--evidence", ev], capture_output=True, text=True, cwd=LP)
        if r.returncode:
            print(r.stdout, r.stderr)
            raise SystemExit(1)
    print("\n%d structural claims adjudicated" % len(VERDICTS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
