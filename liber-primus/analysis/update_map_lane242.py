#!/usr/bin/env python3
"""Note lanes 242 and 243 in the map: no source disagrees, and the image count does not calibrate.

Run: python3 analysis/update_map_lane242.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

COR = (
    "| K-COR-30 | **No transcription disagrees with another about where the doublets are** | canon "
    "(13 136 runes, 89 doublets) and relikd are identical to the rune and differ only in their "
    "delimiter alphabet, so they are one lineage; scream314, which carries 15 934 runes, agrees inside "
    "the 13 118 aligned pairs on all 89 doublets and contributes none of its own. Jaccard of the "
    "doublet masks 1.000 against both, zero discordant positions, against a shuffle null of "
    "3.437 ± 0.162 % (z = −17.1). A merge committed before the first digitisation would be shared by "
    "all three, so this removes the careless-reading explanation and not the printed-page one "
    "| `analysis/lane_242_243.json` | established |\n"
)

STAT = (
    "| K-STAT-31 | **English in runes has 3.19 % doublets, not the 6.6 % of the Latin alphabet** — and "
    "the book's one cleartext page reads in runes | `data/kjv.txt` transliterated into Gematria gives "
    "94 825 doublets in 2 972 737 pairs; the fold of TH, NG, EO, IA, IO, AE into single glyphs halves "
    "the letter rate, so every earlier \"English would show ~6 %\" prior in this project was off by a "
    "factor of two. The Instar parable (corpus segment 56, 95 runes, \"PARABLE LICE THE INSTAR TUNNEL "
    "NG TO THE SURFACE WE MUST SHED OUR OWN …\") holds 1 doublet against the control's 3.0 expected — "
    "the right direction, p = 0.20, useless alone | `analysis/lane_242_243.json` | established |\n"
)

OPEN14_ADD = (
    "\n> **Evidence added (lanes 242–243).** Chased as far as the data allow without a working "
    "glyph counter. Two of the three ways to decide it are now spent: an in-tree transcription that "
    "merged doubles against another is excluded (K-COR-30, Jaccard 1.000), and the automatic glyph "
    "census does not calibrate — raw component counts land at 234 / 214 / 243 against the code pages' "
    "truth of 160 / 208 / 144, and the merge pass at 152 / 158 / 133, so the predicted +360 runes "
    "cannot be measured this way (`analysis/lane_242_glyph_count.py`). Still open, with two named "
    "routes: a template-matching or OCR pass that reproduces 160 / 208 / 144 within 2 %, or a by-eye "
    "count of adjacent identical glyphs on ~10 printed lines at 400 dpi — 0–2 doubles in 300 pairs "
    "means the transcription is faithful, 8–10 means it is not.\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit_cor, hit_stat, hit_open = [], False, False, False
    for line in src:
        out.append(line)
        if line.startswith("| K-COR-29 |") and not hit_cor:
            out.append(COR)
            hit_cor = True
        if line.startswith("| K-STAT-29 |") and not hit_stat:
            out.append(STAT)
            hit_stat = True
        if line.startswith("| K-OPEN-13 |") and not hit_open:
            out.append(OPEN14_ADD)
            hit_open = True
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("cor", hit_cor, "stat", hit_stat, "open", hit_open)


if __name__ == "__main__":
    main()
