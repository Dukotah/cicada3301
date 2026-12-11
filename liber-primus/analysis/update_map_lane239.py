#!/usr/bin/env python3
"""Write the lane-239 correction into the map: K-EXT-09 narrowed, K-EXT-10 added.

Run: python3 analysis/update_map_lane239.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

EXT09 = (
    "| K-EXT-09 | **The code pages arbitrate the contested payload bytes** — for the seven cells "
    "where ink decides | of 34 renderings in `analysis/pp49_51`, `canon_256.bin` (identical to "
    "`p256_00.bin`) is closest at **253 of 256**, and the mismatch spectrum runs 3, 4, 5, 6, 7, 8, "
    "9 in strict order of how many contested offsets a variant flips — so at 25, 165, 175, 182, "
    "199, 215 and 237 the independent channel confirms the ink-height verdict, and "
    "`canon_256_decpref.bin` is refuted again at 9. Bound: the three cells where the two channels "
    "still differ are *not* decidable this way (K-EXT-10) | `analysis/lane_237.json` | bounded |\n"
)

EXT10 = (
    "| K-EXT-10 | **The payload is ambiguous across eight readings, and the masters cannot narrow "
    "it** | the contested list is ten cells, not seven: offsets 45, 50 and 246 (cells `1l`, `0l`, "
    "`3I`) were never adjudicated, all three differ by exactly **26** — the A→a step — and the "
    "campaign's own calibration measures the printed bare stroke at **8 px wide, 67–68 px tall "
    "whether it is called I or l** (*\"a property of the printed page, not a limit of the "
    "classifier\"*). All eight readings are valid byte strings with 161 distinct values, so "
    "nothing in the data prefers one; the skip-aware decode is invariant across the pair tested "
    "(K-EX-26) | `analysis/lane_239.json` | settled |\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit = [], []
    for line in src:
        if line.startswith("| K-EXT-09 |"):
            out.append(EXT09)
            out.append(EXT10)
            hit.append("K-EXT-09/10")
            continue
        out.append(line)
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("rewrote", hit)


if __name__ == "__main__":
    main()
