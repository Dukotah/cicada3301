#!/usr/bin/env python3
"""Record lane 230/230b: what the sacred-prime theme does and does not buy.

Run: python3 analysis/record_lane230.py
"""
from __future__ import annotations

import json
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


def existing():
    out = set()
    with open(os.path.join(LP, "analysis", "map-ledger.jsonl"), encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.add(json.loads(line)["id"])
    return out


def rec(kind, **kw):
    if kw["id"] in existing():
        print("already recorded %s" % kw["id"])
        return
    args = [kind, "--id", kw.pop("id")]
    artifact2 = kw.pop("artifact2", None)
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    if artifact2:
        args += ["--artifact", artifact2]
    run(args)


def main():
    rec("experiment",
        id="EXP-230-PRIMES",
        question="Does the sacred-prime theme buy anything left in the ciphertext: at page "
                 "scale, as a prime-indexed self-key, or as a positional schedule?",
        method="page rune counts and page total valuations against their exact binomial "
               "references and a 1 000-shuffle control that keeps every page length and the "
               "multiset; four prime-indexed self-key constructions (p_i mod N, (p_i-1) mod N, "
               "cumsum, prime gaps) in both signs against 200 matched nulls that use the same "
               "prime sequence at a random phase; and the positions and gaps of the 86 doublets "
               "against primality",
        result="page rune counts prime 14 of 55 against 10.2 expected (z = +1.20); page total "
               "valuations prime 5 of 55 against 5.9 (z = -0.41), with 695 of 1 000 shuffles at "
               "or above the observed 5. Best self-key decode -7.4551 against a matched null of "
               "-7.5039 +- 0.0190 whose max is -7.4498, so no signal. Doublet positions: 3 "
               "prime of 86 against 10.2 expected (z = -2.4, p = 0.001-0.016 two-sided), which "
               "is the size of the expected maximum over the eight prime statistics now tested "
               "and is therefore noted, not claimed",
        verdict="negative",
        artifact="analysis/lane_230.json",
        artifact2="analysis/lane_230b.json",
        lane="230")

    rec("claim",
        id="K-STR-14",
        text="The sacred-prime theme leaves nothing at page scale: 14 of 55 page rune counts "
             "are prime against 10.2 expected (z = +1.20), 5 of 55 page total valuations are "
             "prime against 5.9 (z = -0.41) with 695 of 1 000 length-preserving shuffles at or "
             "above the observed count",
        detail="Tested because the author demonstrably does valuation arithmetic -- K-STR-11 "
               "verified the PARABLE's 1259 / 1031 / 1229 and the product 1 595 277 641 with "
               "its reversal prime. Sentence scale had already failed (K-STR-06) and word scale "
               "dissolved into a length artefact (K-STR-13); the page was the last scale at "
               "which a marker could hide, and the shuffle control holds every page length and "
               "the whole multiset fixed, so the null is exact rather than approximate.",
        epistemic="established",
        evidence="analysis/lane_230.json",
        section="0. Recorded by experiments",
        lane="230")

    rec("claim",
        id="K-EX-23",
        text="A prime-indexed self-key is excluded: k_i = book[prime_i mod N] and its three "
             "natural variants decode to at best -7.4551 against a matched null of -7.5039 +- "
             "0.0190 whose maximum is -7.4498",
        detail="The construction was not covered by anything we held: K-EX-12 is an additive "
               "concatenated keytext, K-EX-18 is a plaintext-independent stream and a "
               "book-indexed stream is derived from the book, K-COR-19 excludes only the "
               "residue stream (prime_i - 1) mod 29 that solves AN END. The null matters here "
               "and a naive one would have lied: index streams are not iid, so the control uses "
               "the same prime sequence at a random phase, which preserves every structural "
               "property except the choice of phase. Readable is -4.018 and noise -7.497.",
        epistemic="bounded",
        evidence="analysis/lane_230.json",
        section="0. Recorded by experiments",
        lane="230")

    rec("claim",
        id="K-STAT-30",
        text="The 86 doublet positions carry only 3 prime positions against 10.2 expected "
             "(z = -2.4), and their gaps are prime at exactly the chance rate (21 of 85 against "
             "20.1) -- noted, not claimed, because that z is the expected maximum over the eight "
             "prime statistics now tested",
        detail="Recorded because the deficit direction is odd enough to be worth a line and "
               "because the number is easy to re-derive. A schedule keyed on primality would "
               "have been invisible to K-STAT-23's residue sweep, since the primes are not a "
               "residue class mod m -- hence the test. The empirical null (20 000 random "
               "position sets of the same size) reproduces the analytic expectation, 10.23 +- "
               "3.00, so the arithmetic is sound; what is not sound is reading a 2.4-sigma "
               "minimum of eight correlated statistics as structure. If the doublet positions "
               "ever become the object of a real test, this is the number to beat.",
        epistemic="bounded",
        evidence="analysis/lane_230b.json",
        section="0. Recorded by experiments",
        lane="230")

    print("\nlane 230 recorded")


if __name__ == "__main__":
    main()
