#!/usr/bin/env python3
"""Lane 231c -- the code table read as a number: value = 60*digit + symbol_index.

Lane 231b left one thing pinned down and one thing open.  Pinned: the digit census is
60/60/60/60/16, chi-square 0.81 against that prediction, and digit 4 occurs in 17 of 17 cells
only with second symbols from the hexadecimal range -- so K-COR-23's "digit 4 appears at a third
of its expected rate" was measured against the uniform null and is an artefact of the null, not
of the table.

Open: is there a natural reading of a cell as a number?  The obvious one makes the digit-4
restriction *forced* rather than chosen:

    value = 60 * digit + index(second symbol),  index over 0-9 A-Z a-x  (0..59)

Digits 0-3 then cover 0..239 exactly, and digit 4 covers 240..255 **only if the second symbol's
index is at most 15** -- which is precisely the hexadecimal range that digit 4 was observed to
carry, in all 17 of its cells.  So the table is the 256 values 0..255 written in mixed radix
(four groups of sixty plus a sixteen-tail), and the "anomaly" is the notation working.

What that fixes and what it does not: if the 256 cells were the 256 values, the table would be a
bijection.  It is not (161 distinct, 95 repeats, and the repeats sit in all 32 rows), so either
the table maps positions to values many-to-one -- a homophonic codebook -- or our two
transcriptions both damage it.  The lane prints the value grid so the reading can be checked
against the page image by anyone who has it.

Usage: python3 analysis/lane_231c_code_values.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
SRC = os.path.join(LP, "data", "sources", "relikd_p40-53.txt")
ALPHABET = "0123456789" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "abcdefghijklmnopqrstuvwx"
IDX = {c: i for i, c in enumerate(ALPHABET)}
CELL = re.compile(r"^[0-4][0-9A-Za-x]$")


def rows():
    out = []
    for line in open(SRC, encoding="utf-8").read().splitlines():
        toks = line.split()
        if len(toks) == 8 and all(CELL.match(t) for t in toks):
            out.append(toks)
    return out


def main():
    tab = rows()
    vals = [[60 * int(c[0]) + IDX[c[1]] for c in r] for r in tab]
    flat = [v for r in vals for v in r]
    print("== values, row by row (60*digit + symbol index) ==")
    for i, r in enumerate(vals):
        print("  row %2d: %s" % (i, " ".join("%3d" % v for v in r)))
    print("\nrange %d..%d, %d cells" % (min(flat), max(flat), len(flat)))
    print("digit-4 cells would exceed 255 if their symbol index exceeded 15: %s"
          % ("no cell does" if max(flat) <= 255 else "VIOLATED at %d" % max(flat)))

    print("\n== does the digit-4 restriction follow from the range? ==")
    four = [c for r in tab for c in r if c[0] == "4"]
    print("digit-4 cells: %d, max symbol index among them %d (must be <= 15 to stay under 256)"
          % (len(four), max(IDX[c[1]] for c in four)))

    print("\n== the multiplicity ==")
    cnt = Counter(flat)
    print("distinct values %d of 256; missing %d; homophones per value: %s"
          % (len(cnt), 256 - len(cnt), dict(sorted(Counter(cnt.values()).items()))))
    missing = sorted(set(range(256)) - set(flat))
    print("missing values (first 30): %s" % missing[:30])

    # is the grid ordered at all?  correlation of value with position
    import numpy as np
    pos = np.arange(256)
    v = np.asarray(flat)
    print("\n== is the grid ordered? ==")
    print("corr(position, value) = %+.3f" % float(np.corrcoef(pos, v)[0, 1]))
    print("sum of |value at i+1 - value at i| = %d (random order ~ %.0f)"
          % (int(np.abs(np.diff(v)).sum()), 256 * 256 / 3))

    out = {"values": vals, "flat": flat, "distinct": len(cnt),
           "missing": missing, "max": max(flat),
           "digit4_cells": len(four)}
    with open(os.path.join(HERE, "lane_231c.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_231c.json")


if __name__ == "__main__":
    main()
