#!/usr/bin/env python3
"""Record lanes 224-225: the anti-repeat filter is symbol- and position-agnostic.

Run: python3 analysis/record_filter_shape.py
"""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CLI = [sys.executable, os.path.join(HERE, "map_ledger.py")]


def run(args):
    r = subprocess.run(CLI + args, capture_output=True, text=True, cwd=LP)
    if r.returncode:
        print("FAILED:", " ".join(args))
        print(r.stdout, r.stderr)
        raise SystemExit(1)
    print(r.stdout.strip())


def claim(**kw):
    args = ["claim", "--id", kw.pop("id"), "--text", kw.pop("text")]
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    run(args)


def experiment(**kw):
    args = ["experiment", "--id", kw.pop("id")]
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    run(args)


def main():
    experiment(
        id="EXP-224-SCHEDULE",
        question="Are the surviving doublets at a periodic position, i.e. is the filter a "
                 "schedule rather than a coin?",
        method="residue class of every doublet position mod 2..12 against a Monte-Carlo null "
               "that resamples positions from the same page, plus word-start and "
               "distance-from-word-start structure",
        result="no period: m=5 gives counts 18/20/22/15/11 (p=0.378), and the largest chi2 in "
               "the sweep is m=11 at p=0.033 uncorrected over 11 tests. Word-start doublets "
               "22 against 18.1 expected, distance profile flat. The 1/(5*29)=0.00690 "
               "coincidence with the observed 0.00667 is chance",
        verdict="negative",
        artifact="analysis/lane_224_doublet_positions.py",
        lane="224")

    experiment(
        id="EXP-225-SYMBOLS",
        question="Does the filter exempt some runes, which would put the survivors on a few "
                 "symbols?",
        method="the diagonal of the 29x29 transition matrix: each rune's self-transition count "
               "against its own row total, with a null that places the 86 survivors by row "
               "share, and the solved pages as the control",
        result="uniform: largest count 7 (rune ᚫ) against a null of 7.0 +- 1.1 (p=0.635), "
               "runes with zero survivors 1 against 1.4 +- 1.1 (p=0.801), chi-square 26.6 "
               "against 28.1 +- 7.5 (p=0.540). Solved pages: 49 self-transitions against 61.8 "
               "expected, i.e. the same statistic is at chance where the mechanism is absent",
        verdict="fail",
        artifact="analysis/lane_225_self_transitions.py",
        lane="225")

    claim(
        id="K-STAT-23",
        text="The anti-repeat filter is a single global biased coin: agnostic to position and "
             "to symbol, with retention 0.193 +- 0.038 (skip 0.807 +- 0.038)",
        detail="position: no residue class mod 2..12 carries the survivors (m=5: 18/20/22/15/11, "
               "p=0.378; best of the sweep m=11 at p=0.033 uncorrected over 11 tests), and the "
               "word-start and distance-from-word-start profiles are at expectation. Symbol: "
               "the 86 survivors spread over the 29 runes exactly as random placement by row "
               "share does (max 7 vs 7.0 +- 1.1, p=0.635; chi-square p=0.540). Combined with "
               "K-COR-20 (not insertion, not an increment, not lexical) and K-EX-17, this is "
               "the complete description of the rule available from the ciphertext. Two "
               "consequences: it validates the soft-suppression model Campaign XVIII was built "
               "on rather than leaving it a guess, and its assumed 0.83 sits 0.6 sigma from "
               "the measured 0.807 so nothing downstream needs re-running. It also kills the "
               "one reading that would have leaked plaintext: if the filter were merely "
               "skipped where the plaintext itself doubles, survivors would need p_i = p_i-1 "
               "and k_i = k_i-1 together, about 9 of 12 901 -- not 86 (25 sigma away)",
        epistemic="established",
        evidence="analysis/lane_225.json",
        section="3. Statistics of the enciphered block",
        lane="225")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
