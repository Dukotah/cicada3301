#!/usr/bin/env python3
"""Add the arbitration row (K-EXT-09) to the map's external-artifacts table.

Run: python3 analysis/update_map_lane237.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

ROW = (
    "| K-EXT-09 | **The code pages arbitrate the contested payload bytes** | of 34 renderings in "
    "`analysis/pp49_51`, `canon_256.bin` (byte-identical to `p256_00.bin`) is uniquely closest at "
    "**253 of 256**, and the mismatch spectrum runs 3, 4, 5, 6, 7, 8, 9 in strict order of how "
    "many of the ten contested offsets a variant flips — so the independent channel confirms the "
    "ink-height resolution everywhere except the three case pairs `1l`, `0l`, `3I`, where the code "
    "pages read lowercase l, lowercase l, uppercase I. `canon_256_decpref.bin` is last at 9 | "
    "`analysis/lane_237.json` | settled |\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit = [], False
    for line in src:
        out.append(line)
        if line.startswith("| K-EXT-03 |") and not hit:
            out.append(ROW)
            hit = True
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("inserted K-EXT-09" if hit else "MISS: no K-EXT-03 row")


if __name__ == "__main__":
    main()
