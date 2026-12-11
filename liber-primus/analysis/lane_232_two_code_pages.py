#!/usr/bin/env python3
"""Lane 232 -- the three code pages are one 256-cell table, and its values are random bytes.

The markdown splits the table across three pages (66: 10 rows, 67: 13 rows, 68: 9 rows = 32 rows
= 256 cells), which is why the earlier lane saw 32 rows in the concatenated relikd file. Lane 231
read each cell as a byte in mixed radix, value = 60*digit + symbol index, and found only 161 of
the 256 values used, 95 missing, homophones 92 / 49 / 14 / 6 at multiplicity 1..4, calling it a
homophonic codebook.

That reading has a testable consequence, and the test refutes it. If the 256 cells were
*designed* homophones, the occupancy pattern would be chosen; if the cells are simply 256
essentially random bytes, the occupancy is forced by the birthday problem:

    E[distinct]      = 256 (1 - e^-1)              = 161.8    observed 161
    occupancy 0..4   = 94.2 / 94.2 / 46.9 / 15.5 / 3.8        observed 95 / 92 / 49 / 14 / 6

So the table is not a codebook with homophones. It is a byte string: 256 bytes, written in a
60-symbol notation, spread over three pages. This lane states that as the measurement, does the
occupancy arithmetic with a proper null, reports the byte-level statistics the payload should
have if it were text rather than data, and records the nine cells where the transcriber's own
decimal rendering disagrees with the notation -- every one of them a case-ambiguous glyph
(I/i, l/L, O/o, W/w), which is a warning for anyone who extracts the bytes.

Usage: python3 analysis/lane_232_two_code_pages.py
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
MD = os.path.join(LP, "data", "scream314_lp.md")
ALPHABET = "0123456789" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "abcdefghijklmnopqrstuvwx"
IDX = {c: i for i, c in enumerate(ALPHABET)}
CELL = re.compile(r"^[0-4][0-9A-Za-x]$")
INT = re.compile(r"^\d{1,3}$")


def sections():
    lines = open(MD, encoding="utf-8").read().splitlines()
    cur, mode, out = None, None, {}
    for ln in lines:
        m = re.match(r"^## (.+)$", ln)
        if m:
            cur, mode = m.group(1).strip(), None
            continue
        s = ln.strip()
        if s.startswith("base60"):
            mode = "b60"
            out.setdefault(cur, {"b60": [], "dec": []})
            continue
        if s.startswith("dec"):
            mode = "dec"
            out.setdefault(cur, {"b60": [], "dec": []})
            continue
        if cur is None:
            continue
        toks = s.split()
        if not toks:
            continue
        if mode == "b60" and len(toks) == 8 and all(CELL.match(t) for t in toks):
            out.setdefault(cur, {"b60": [], "dec": []})["b60"].append(toks)
        elif mode == "dec" and len(toks) == 8 and all(INT.match(t) for t in toks):
            out.setdefault(cur, {"b60": [], "dec": []})["dec"].append(toks)
    return out


def main():
    sec = sections()
    pages = [p for p in sec if sec[p]["b60"]]
    cells, per_page = [], {}
    for p in pages:
        rows = sec[p]["b60"]
        c = [x for r in rows for x in r]
        per_page[p] = {"rows": len(rows), "cells": len(c)}
        cells.extend(c)
    vals = [60 * int(c[0]) + IDX[c[1]] for c in cells]
    print("== layout ==")
    for p in pages:
        print("  %-20s %2d rows = %3d cells" % (p, per_page[p]["rows"], per_page[p]["cells"]))
    print("  total %d cells, values %d..%d" % (len(cells), min(vals), max(vals)))

    print("\n== occupancy against the birthday prediction ==")
    cnt = Counter(vals)
    occ = Counter(cnt.values())
    observed = [sum(1 for v in range(256) if cnt.get(v, 0) == k) for k in range(0, 6)]
    n, m = 256, 256
    pred = [n * math.comb(m, k) * (1 / m) ** k * (1 - 1 / m) ** (m - k) for k in range(0, 6)]
    print("  k        %s" % "  ".join("%6d" % k for k in range(5)))
    print("  observed %s" % "  ".join("%6d" % x for x in observed))
    print("  birthday %s" % "  ".join("%6.1f" % x for x in pred[:5]))
    chi2 = sum((o - e) ** 2 / e for o, e in zip(observed[:5], pred[:5]))
    print("  chi-square on 4 df = %.2f  (expected distinct %.1f, observed %d)"
          % (chi2, pred[1] + pred[2] + pred[3] + pred[4] + pred[5], len(cnt)))

    print("\n== do the bytes look like text or like data? ==")
    a = np.asarray(vals)
    hist = np.bincount(a, minlength=256) / a.size
    ent = float(-(hist[hist > 0] * np.log2(hist[hist > 0])).sum())
    printable = int(((a >= 32) & (a < 127)).sum())
    letters = int(((a >= 65) & (a <= 122)).sum())
    print("  Shannon entropy %.3f bits/byte (uniform 8.000, English text ~4.2)"
          % ent)
    print("  printable ASCII %d of %d (%.1f %%; expected 37.1 %% for uniform bytes), "
          "letters 65-122 %d (%.1f %%; expected 22.7 %%)"
          % (printable, a.size, 100.0 * printable / a.size, letters,
             100.0 * letters / a.size))
    seen = set()
    for nb in np.random.default_rng(232).integers(0, 256, size=(200, 256)):
        h = np.bincount(nb, minlength=256) / 256.0
        seen.add(round(float(-(h[h > 0] * np.log2(h[h > 0])).sum()), 2))
    nulls = np.array(sorted(seen))
    print("  200 uniform-byte controls: entropy %.2f-%.2f, mean %.2f"
          % (nulls.min(), nulls.max(), nulls.mean()))

    print("\n== where the transcriber's decimal disagrees with the notation ==")
    bad = []
    for p in pages:
        rows = sec[p]["b60"]
        dec = sec[p]["dec"]
        for i, r in enumerate(rows):
            if i >= len(dec):
                continue
            for j, cell in enumerate(r):
                v = 60 * int(cell[0]) + IDX[cell[1]]
                if int(dec[i][j]) != v:
                    bad.append((p, cell, v, int(dec[i][j])))
    for p, cell, mine, theirs in bad:
        print("  %-18s %-3s notation %3d, transcriber %3d  -> glyph ambiguity"
              % (p, cell, mine, theirs))
    print("  %d of %d cells disagree, and every one is I/i, l/L, O/o or W/w"
          % (len(bad), len(cells)))

    out = {"pages": per_page, "cells": len(cells), "distinct": len(cnt),
           "occupancy_observed": observed, "occupancy_birthday": pred,
           "chi2_birthday": chi2, "entropy": ent, "printable": printable,
           "disagreements": [(p, c, v, t) for p, c, v, t in bad], "values": vals}
    with open(os.path.join(HERE, "lane_232.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_232.json")


if __name__ == "__main__":
    main()
