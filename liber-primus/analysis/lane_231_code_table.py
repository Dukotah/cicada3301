#!/usr/bin/env python3
"""Lane 231 -- what the 256-cell code table actually is, read structurally.

The table is quoted everywhere in this project and explained nowhere. K-COR-23 established one
anomaly in it: the first field reads 60 / 58 / 65 / 56 / 17 over the five digits, chi-square
29.4 on 4 df, p ~ 6e-6, driven entirely by digit 4 appearing at a third of its expected rate.
That is the sort of asymmetry that means something, and there are only three shapes it can have:

  (a) the first character is a *group label* and each group owns a contiguous block of the
      second-symbol alphabet -- then the digit is redundant and the table is 5 rows of ~12;
  (b) the first character is an independent field -- then digit and symbol are independent and
      the 4-deficit is an accident of content;
  (c) the first character is a *check* on the second (index mod 5, index div 12, parity, ...) --
      then the mapping digit -> symbols must be exactly recoverable, and the 4-deficit is the
      deficit of whatever slice of the alphabet digit 4 covers.

The test is the same for all three: build the digit -> symbol map and look at whether the
symbol sets are disjoint and contiguous in the 60-symbol order. No keys, no scoring.

Usage: python3 analysis/lane_231_code_table.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
SRC = os.path.join(LP, "data", "sources", "relikd_p40-53.txt")

# the 60-symbol class K-COR-23 established, in the order the table prints them
ALPHABET = "0123456789" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "abcdefghijklmnopqrstuvwx"
IDX = {c: i for i, c in enumerate(ALPHABET)}

CELL = re.compile(r"^[0-4][0-9A-Za-x]$")


def cells():
    """Every 8-column block of two-symbol cells, row-major, with its row number."""
    rows = []
    for line in open(SRC, encoding="utf-8").read().splitlines():
        toks = line.split()
        if len(toks) == 8 and all(CELL.match(t) for t in toks):
            rows.append(toks)
    return rows


def main():
    rows = cells()
    flat = [c for r in rows for c in r]
    print("rows %d, cells %d, distinct %d" % (len(rows), len(flat), len(set(flat))))
    print("row width 8, so the table is %d x 8" % len(rows))

    print("\n== the digit -> symbol map ==")
    by_digit = defaultdict(list)
    for c in flat:
        by_digit[c[0]].append(c[1])
    contiguous = {}
    for d in sorted(by_digit):
        syms = sorted(set(by_digit[d]), key=lambda s: IDX[s])
        idxs = [IDX[s] for s in syms]
        span = idxs[-1] - idxs[0] + 1
        contiguous[d] = (len(idxs) == span)
        print("digit %s: %2d distinct symbols, index range %2d..%2d, span %2d, "
              "contiguous %s" % (d, len(syms), idxs[0], idxs[-1], span,
                                 len(idxs) == span))
        print("         %s" % "".join(syms))

    print("\n== could the digit be derived from the symbol index? ==")
    counts = Counter(flat)
    pairs = {c: IDX[c[1]] for c in counts}
    for name, f in (("idx mod 5", lambda i: i % 5),
                    ("idx div 12", lambda i: i // 12),
                    ("idx div 15", lambda i: i // 15),
                    ("idx mod 2", lambda i: i % 2),
                    ("idx div 5", lambda i: i // 5)):
        ok = sum(1 for c, i in pairs.items() if f(i) == int(c[0]))
        print("  %-12s matches %3d of %3d distinct cells (%.1f %%)"
              % (name, ok, len(pairs), 100.0 * ok / len(pairs)))

    print("\n== is the table a permutation of anything? ==")
    print("distinct cells %d of 256 -> %s"
          % (len(set(flat)), "not a permutation" if len(set(flat)) != 256 else "a permutation"))
    rep = Counter(flat)
    print("most repeated: %s" % rep.most_common(6))
    print("cells that never appear: %d" % (5 * 60 - len(set(flat))))

    # a hidden readout: does the table spell something when the digits are read on their own?
    digits = "".join(c[0] for c in flat)
    print("\ndigit stream (256 chars): %s" % digits)

    # 8 columns -> does a column prefer a digit?
    print("\n== per-column digit census ==")
    for col in range(8):
        cc = Counter(r[col][0] for r in rows)
        print("  col %d: %s" % (col, dict(sorted(cc.items()))))

    out = {"rows": len(rows), "cells": len(flat), "distinct": len(set(flat)),
           "contiguous": {d: bool(v) for d, v in contiguous.items()},
           "digit_counts": dict(sorted(Counter(c[0] for c in flat).items())),
           "digit_stream": digits,
           "repeats": rep.most_common(10)}
    with open(os.path.join(HERE, "lane_231.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_231.json")


if __name__ == "__main__":
    main()
