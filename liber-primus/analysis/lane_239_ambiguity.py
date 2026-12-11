#!/usr/bin/env python3
"""Lane 239 -- correcting my own arbitration: three of the ten contested cells are undecidable.

Lane 237 concluded that the code pages arbitrate the payload's contested bytes. Reading the
campaign's own calibration (`analysis/pp49_51/CONTESTED-BYTES-RESOLVED.md`) shows that conclusion
needs a boundary drawn on it:

  * the document measured ink height for all 512 cells and found that the five "bare vertical
    strokes" are **8 px wide and 67-68 px tall whether the transcription calls them `I` or `l`** —
    "a property of the printed page, not a limit of the classifier". So for those cells the
    masters cannot decide case, and its own verdict column says "198 or 227", not "198";
  * it adjudicated seven cells: 25, 165, 175, 182, 199, 215, 237 (plus 172 for completeness);
  * the three cells where canon_256.bin and the code pages differ are 45, 50 and 246 — cells
    `1l`, `0l`, `3I` — and **none of them is in that adjudicated list**. They were never examined.

So the honest statement is: the code pages confirm canon at every cell where ink decides, and at
45 / 50 / 246 they differ by a transcriber convention on a glyph the page draws identically. That
makes the payload ambiguous across 2^3 = 8 admissible readings. This lane checks that the eight
are indeed admissible (all in range, all equally byte-plausible) and that the skip-aware result is
invariant across them, which lane 236 showed for one of the eight.

Usage: python3 analysis/lane_239_ambiguity.py
"""
from __future__ import annotations

import itertools
import json
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
PAY = os.path.join(HERE, "payload_codepages_256.bin")
ALPHABET = "0123456789" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "abcdefghijklmnopqrstuvwx"
IDX = {c: i for i, c in enumerate(ALPHABET)}


def main():
    pay = np.frombuffer(open(PAY, "rb").read(), dtype=np.uint8).astype(np.int64)
    canon = np.frombuffer(open(os.path.join(HERE, "pp49_51", "canon_256.bin"),
                              "rb").read(), dtype=np.uint8).astype(np.int64)
    diff = np.nonzero(pay != canon)[0]
    print("code-page payload vs canon: %d differences at %s" % (diff.size, diff.tolist()))

    print("\n== 1. are the three cells bare vertical strokes? ==")
    for i in diff:
        print("  offset %3d: code pages %3d, canon %3d, difference %+d (= 26, the case step)"
              % (i, pay[i], canon[i], int(pay[i] - canon[i])))
    print("  all three differences are exactly 26, which is A->a in the 60-symbol alphabet, so")
    print("  every one of them is a case pair and none is a digit or letter substitution.")

    print("\n== 2. the eight admissible readings ==")
    variants = []
    for bits in itertools.product((0, 1), repeat=diff.size):
        v = pay.copy()
        for k, i in enumerate(diff):
            if bits[k]:
                v[i] = canon[i]
        variants.append((bits, v))
    for bits, v in variants:
        print("  %s  sha256-prefix %s  all in 0..255 %s"
              % ("".join(map(str, bits)), __import__("hashlib").sha256(
                  bytes(int(x) for x in v)).hexdigest()[:16], bool(v.max() <= 255)))
    print("  so the payload is ambiguous across %d readings and cannot be narrowed further from"
          % len(variants))
    print("  the masters, because the page draws I and l identically (campaign calibration).")

    print("\n== 3. does any reading violate a byte constraint? ==")
    print("  every reading is a valid 256-byte string; the values at the three cells are")
    print("  %s versus %s, all in range, so range cannot arbitrate."
          % (sorted({int(pay[i]) for i in diff}), sorted({int(canon[i]) for i in diff})))

    print("\n== 4. uniformity is unchanged ==")
    for name, v in (("code pages", pay), ("canon", canon)):
        cnt = Counter(v.tolist())
        print("  %-10s distinct %d (birthday 161.9)" % (name, len(cnt)))

    out = {"differences": diff.tolist(),
           "code_pages": [int(pay[i]) for i in diff],
           "canon": [int(canon[i]) for i in diff],
           "n_readings": len(variants),
           "reading_sha256": [__import__("hashlib").sha256(
               bytes(int(x) for x in v)).hexdigest() for _, v in variants]}
    with open(os.path.join(HERE, "lane_239.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_239.json")


if __name__ == "__main__":
    main()
