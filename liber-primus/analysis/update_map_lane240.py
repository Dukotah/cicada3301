#!/usr/bin/env python3
"""Write the lane-240 result into the map: the masters refute canon at the three cells.

Run: python3 analysis/update_map_lane240.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

ROW = (
    "| K-EXT-11 | **The masters refute `canon_256.bin` at all three contested cells** | at offsets "
    "45, 50 and 246 the glyph is a **bare vertical bar — no foot (so not capital L), no dot (so "
    "not lowercase i)** — while the same rows print an unambiguous footed `2L`. canon's readings "
    "`L`, `L`, `i` are therefore wrong, and the live values are the I-or-l readings "
    "**{78 or 107}, {18 or 47}, {198 or 227}**. Read by eye at 400 dpi, because the campaign's "
    "classifier had already shown that capital I and lowercase l are drawn identically; the "
    "discriminator that works is the foot | `analysis/pageimg/z_r03.png`, "
    "`analysis/pageimg/q_b8.png` | settled |\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit = [], False
    for line in src:
        if line.startswith("| K-EXT-10 |") and not hit:
            out.append(ROW)
            hit = True
        out.append(line)
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("inserted K-EXT-11" if hit else "MISS")


if __name__ == "__main__":
    main()
