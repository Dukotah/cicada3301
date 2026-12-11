#!/usr/bin/env python3
"""Note lane 245 in the map: the page index is the identity, so K-EXT-12 falls.

Run: python3 analysis/update_map_lane245.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

ROW = (
    "| K-EXT-13 | **The page index exists and it is the identity** — page p of the masters is "
    "(p−1).jpg, so PDF 67 = 66.jpg, PDF 17 = 16.jpg, PDF 58 = 57.jpg | the 75 published page images "
    "were fetched and matched to the 75 renders by a normalised 48×48 signature and a Hungarian "
    "assignment: 68 of 75 land on the identity with a positive margin, and all seven exceptions are "
    "PDF 2–9, the ceremonial front matter, where they form a permutation of that block. Two anchors are "
    "decided by structure rather than similarity — PDF 58 reproduces the band-height ratios of 57.jpg "
    "(1 : 0.140 : 0.230 against 1 : 0.136 : 0.228, while 59.jpg gives 1 : 11.8 : 5.8) and PDF 67 "
    "reproduces the six-band ratio vector of 66.jpg to the third decimal. **This unblocks any "
    "position-addressed work**: K-OPEN-06's flagged glyph, K-OPEN-11's 244 single-rune tokens and "
    "K-OPEN-14's merge question can now be read off a page instead of guessed "
    "| `analysis/lane_245_pageindex.json` | established |\n"
)

NOTE = (
    "\n> **Correction (lane 245).** This row is superseded. \"No constant offset\" was inferred from two "
    "pages that did not look like what their labels were expected to show — PDF 34 was compared against "
    "16.jpg, which the identity mapping never claims, and PDF 58 was read as a short-line page while "
    "57.jpg is its structural twin. The order is the identity outside the front matter (K-EXT-13), so "
    "the missing index is not missing any more.\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit_row, hit_note = [], False, False
    for line in src:
        out.append(line)
        if line.startswith("| K-EXT-12 |") and not hit_row:
            out.append(ROW)
            hit_row = True
        if line.startswith("| K-STAT-31 |") and not hit_note:
            # the note belongs to the K-EXT-12 section; place it right after the next blank
            pass
    txt = "".join(out)
    # append the correction note at the end of the K-EXT-12 table row's paragraph
    marker = "| K-EXT-13 |"
    if hit_row and NOTE.strip() not in txt:
        i = txt.index(marker)
        j = txt.index("\n", i) + 1
        txt = txt[:j] + NOTE + txt[j:]
    open(DOC, "w", encoding="utf-8").write(txt)
    print("row", hit_row, "note", NOTE.strip() in txt)


if __name__ == "__main__":
    main()
