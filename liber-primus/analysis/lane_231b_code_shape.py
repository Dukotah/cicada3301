#!/usr/bin/env python3
"""Lane 231b -- the code table's shape: 4 x 60 + 16 = 256, and the "anomaly" that is not one.

Lane 231 found that the digit field is not uniform *over the second-symbol alphabet*: digit 4
only ever co-occurs with second symbols whose index is in 0..15, i.e. the hexadecimal range
0-9 A-F, while digits 0-3 co-occur with the whole 60-symbol class. That single observation
turns K-COR-23's anomaly into a prediction:

    if the code space is {0,1,2,3} x 60 symbols plus {4} x 16 symbols,
    it has exactly 4*60 + 16 = 256 codes -- the same 256 as the table's 32 rows x 8 columns,
    and the digit census must be 60 / 60 / 60 / 60 / 16 rather than 51.2 each.

K-COR-23 tested the census against the *uniform* null (chi-square 29.4 on 4 df, p ~ 6e-6) and
called digit 4 a third-rate anomaly. Tested against 60/60/60/60/16 the same numbers should be
unremarkable. This lane does that arithmetic, and then asks the two questions the shape raises:

  1. transpose check: does every hex symbol carry all five digits, and every non-hex symbol
     exactly the four 0-3?  (If yes, the shape is confirmed symbol by symbol.)
  2. bijection check: 256 code positions against 256 cells means each code should appear
     once.  It does not -- 161 distinct with repeats up to 4 -- so the table is either not a
     bijection by design or our transcription of it is damaged, and that matters because
     K-OPEN-07's pointer reading depends on which.

Usage: python3 analysis/lane_231b_code_shape.py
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
    flat = [c for r in tab for c in r]
    counts = Counter(c[0] for c in flat)
    obs = [counts.get(d, 0) for d in "01234"]
    exp = [60, 60, 60, 60, 16]
    chi2 = sum((o - e) ** 2 / e for o, e in zip(obs, exp))
    print("== 1. the digit census against the shape's own prediction ==")
    print("observed      %s   (total %d)" % (obs, sum(obs)))
    print("expected      %s   (total %d = 4*60 + 16)" % (exp, sum(exp)))
    print("chi-square against 4 x 60 + 16 = %.2f on 4 df   [K-COR-23 reported 29.4 against "
          "51.2 each, p ~ 6e-6]" % chi2)

    print("\n== 2. transpose check: which digits does each second symbol carry? ==")
    by_sym = defaultdict(set)
    for c in flat:
        by_sym[c[1]].add(c[0])
    hexrange = [s for s in ALPHABET if IDX[s] < 16 and s in by_sym]
    other = [s for s in ALPHABET if IDX[s] >= 16 and s in by_sym]
    hex5 = sum(1 for s in hexrange if by_sym[s] == set("01234"))
    oth4 = sum(1 for s in other if by_sym[s] == set("0123"))
    print("hex symbols (index 0..15) present: %d, of which carry all five digits: %d"
          % (len(hexrange), hex5))
    print("other symbols (index 16..59) present: %d, of which carry exactly 0-3: %d"
          % (len(other), oth4))
    bad = [(s, "".join(sorted(by_sym[s]))) for s in hexrange + other
           if by_sym[s] not in (set("01234"), set("0123"))]
    if bad:
        print("violations: %s" % bad[:12])
    # and does any non-hex symbol ever carry the digit 4?
    four = [c for c in flat if c[0] == "4"]
    print("cells with digit 4: %d, second symbols all hex: %s"
          % (len(four), all(IDX[c[1]] < 16 for c in four)))

    print("\n== 3. bijection check: 256 cells against 256 code positions ==")
    distinct = len(set(flat))
    print("distinct cells %d of 256, so %d repeats" % (distinct, 256 - distinct))
    rep = Counter(flat)
    print("repeat distribution: %s" % dict(sorted(Counter(rep.values()).items())))
    # where do the repeats sit?  a transcription of a printed table would break in bands
    pos = defaultdict(list)
    for i, c in enumerate(flat):
        pos[c].append(i)
    multi = {c: p for c, p in pos.items() if len(p) > 1}
    print("repeated cells %d; their first occurrences span positions %d..%d of 0..255"
          % (len(multi), min(p[0] for p in multi.values()),
             max(p[0] for p in multi.values())))
    rows_with_dupes = sorted({i // 8 for c, p in multi.items() for i in p})
    print("rows containing a repeated cell: %d of 32 -> %s"
          % (len(rows_with_dupes), rows_with_dupes))

    print("\n== 4. the table as printed, row by row ==")
    for i, r in enumerate(tab):
        print("  row %2d: %s" % (i, " ".join(r)))

    out = {"cells": len(flat), "distinct": distinct,
           "digit_counts": obs, "digit_expected": exp, "chi2_vs_shape": chi2,
           "hex_symbols": len(hexrange), "hex_with_five": hex5,
           "other_symbols": len(other), "other_with_four": oth4,
           "repeat_distribution": {str(k): v for k, v in
                                   Counter(rep.values()).items()},
           "rows_with_repeats": rows_with_dupes}
    with open(os.path.join(HERE, "lane_231b.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_231b.json")


if __name__ == "__main__":
    main()
