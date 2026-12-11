#!/usr/bin/env python3
"""Lane 227 -- the Parable arithmetic, audited instead of repeated.

The map has carried K-STR-05 as *unverified* since the migration: the community claim that the
three parts of the PARABLE sum to 1259, 1031 and 1229 under Gematria Primus, that their product
is 1,595,277,641, and that the reversal 1,467,725,951 is prime. It has been quoted at this
project for months and never computed here.

Two halves, and they must be separated:

  * the *arithmetic* is a statement about integers only. 1259, 1031 and 1229 are prime; their
    product is 1,595,277,641; its reversal is 1,467,725,951. All three are checkable without
    any rune. The one thing the telling usually blurs: the product is *composite by
    construction* (it is the product of three primes > 1), so "the primes are sacred" can only
    be about the reversal.
  * the *derivation* is a statement about the corpus: that its three parts really do sum to
    those numbers. That is where a claim like this usually breaks, because it depends on the
    valuation (prime of the rune, its index, its position) and on where the parts are cut.

So the lane computes the arithmetic with the project's own deterministic Miller-Rabin, then
searches the plausible valuation x segmentation space for (1259, 1031, 1229) and reports
honestly whether anything reproduces it.

Usage: python3 analysis/lane_227_parable.py
"""
from __future__ import annotations

import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

IDX_OF = {r: i for i, r, _t, _p in gp.GEMATRIA}
PRIME_OF = {r: p for _i, r, _t, p in gp.GEMATRIA}
LETTERS_OF = {r: t for _i, r, t, _p in gp.GEMATRIA}
TARGET = (1259, 1031, 1229)


def is_prime(n):
    """Deterministic Miller-Rabin below 3.3e24, as the project's own instrument does."""
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


VALUATIONS = {
    "gematria prime": lambda r: PRIME_OF[r],
    "index (0-based)": lambda r: IDX_OF[r],
    "index + 1": lambda r: IDX_OF[r] + 1,
    "transliteration length": lambda r: len(LETTERS_OF[r]),
}


def main():
    slots = L205.krisyotam_slots()
    parable = slots[-1]
    lines = ["".join(ch for ch in ln if ch in IDX_OF)
             for ln in parable.split("\n")]
    lines = [ln for ln in lines if ln]
    print("== the PARABLE as our transcription has it: %d lines ==" % len(lines))
    for k, ln in enumerate(lines, 1):
        print("  line %d  %2d runes  %s" % (k, len(ln),
              "".join(LETTERS_OF[c] for c in ln)))

    print("\n== half 1: the arithmetic, which needs no corpus ==")
    prod = TARGET[0] * TARGET[1] * TARGET[2]
    rev = int(str(prod)[::-1])
    print("  1259, 1031, 1229 prime individually : %s"
          % [is_prime(t) for t in TARGET])
    print("  product                             : %d  (claim 1 595 277 641: %s)"
          % (prod, prod == 1595277641))
    print("  the product is prime                : %s  -- it cannot be, it is the product "
          "of three primes > 1" % is_prime(prod))
    print("  its reversal %d is prime            : %s" % (rev, is_prime(rev)))
    print("  so the sacred-prime reading can only be about the reversal (or about the three "
          "sums), never about the product")

    print("\n== half 2: does our corpus derive those three numbers? ==")
    total = sum(PRIME_OF[c] for ln in lines for c in ln)
    print("  whole parable under the prime valuation: %d runes, sum %d"
          % (sum(len(ln) for ln in lines), total))
    print("  1259 + 1031 + 1229 = %d, so the corpus total is %+d"
          % (sum(TARGET), total - sum(TARGET)))

    hits = []
    for vname, val in VALUATIONS.items():
        # every split of the rune stream into three contiguous parts
        flat = [c for ln in lines for c in ln]
        vals = [val(c) for c in flat]
        for a in range(1, len(vals) - 1):
            for b in range(a + 1, len(vals)):
                t = (sum(vals[:a]), sum(vals[a:b]), sum(vals[b:]))
                if t == TARGET:
                    hits.append({"valuation": vname, "cuts": (a, b)})
    print("  exhaustive 3-way contiguous splits x 4 valuations: %d exact matches"
          % len(hits))

    # and the weaker question: does any single line or sentence sum equal one of the targets?
    print("\n  per-line sums under each valuation:")
    for vname, val in VALUATIONS.items():
        print("    %-24s %s" % (vname, [sum(val(c) for c in ln) for ln in lines]))

    # the three-sentence reading: cut by the known English of the page
    print("\n  the three-sentence reading (PARABLE LIKE THE INSTAR TUNNELING TO THE SURFACE /")
    print("  WE MUST SHED OUR OWN CIRCUMFERENCES / FIND THE DIVINITY WITHIN AND EMERGE):")
    s1 = lines[0] + lines[1]
    # "IRCUMFERENCES" is thirteen runes, not twelve: the first pass cut one rune short and
    # pushed a 53-valued S into the third sentence, which is exactly the discrepancy the
    # first run showed (978 vs 1031, 1282 vs 1229). The heading PARABLE is not part of any
    # sentence and is worth 449 -- the difference between the whole-page sum and the target.
    s2 = lines[2] + lines[3][:13]
    s3 = lines[3][13:] + lines[4]
    heading = 7   # PARABLE is seven runes
    head_sum = sum(PRIME_OF[c] for c in lines[0][:heading])
    body = s1[heading:] + s2 + s3
    print("    (the heading PARABLE is %d runes worth %d; the body alone sums to %d, and the "
          "three sentences without it are %s)"
          % (heading, head_sum, sum(PRIME_OF[c] for c in body),
             [sum(PRIME_OF[c] for c in s) for s in (s1[heading:], s2, s3)]))
    for vname, val in VALUATIONS.items():
        print("    %-24s %s" % (vname, [sum(val(c) for c in s) for s in (s1, s2, s3)]))

    out = {"lines": ["".join(LETTERS_OF[c] for c in ln) for ln in lines],
           "line_counts": [len(ln) for ln in lines],
           "prime_sums": [sum(PRIME_OF[c] for c in ln) for ln in lines],
           "corpus_total": total, "target": list(TARGET), "product": prod,
           "reversal": rev, "reversal_prime": is_prime(rev),
           "product_prime": is_prime(prod),
           "exact_matches": hits}
    path = os.path.join(HERE, "lane_227.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(path, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
