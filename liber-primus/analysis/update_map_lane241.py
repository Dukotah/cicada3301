#!/usr/bin/env python3
"""Note in the map that the master-reading route needs a page index first.

Run: python3 analysis/update_map_lane241.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

ROW = (
    "| K-EXT-12 | **The PDF page index is not an address** | PDF 67 is confirmed as the code table "
    "(community 66.jpg) by content, but PDF 58 is a short-line page with a decorative initial "
    "where the label 57.jpg names a long rune page, and PDF 34 carries no numeral grid where "
    "16.jpg does — so no constant offset relates the two numbering schemes, and band counting "
    "collapses a dense rune page into one band at 200 dpi. Any master-reading task needs a "
    "content-based index (segmentation plus glyph counting) before it can address a position | "
    "`analysis/lane_241.json` | bounded |\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit = [], False
    for line in src:
        out.append(line)
        if line.startswith("| K-EXT-11 |") and not hit:
            out.append(ROW)
            hit = True
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("inserted K-EXT-12" if hit else "MISS")


if __name__ == "__main__":
    main()
