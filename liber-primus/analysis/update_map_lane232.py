#!/usr/bin/env python3
"""Rewrite the map rows that lanes 232/233 changed.

Run: python3 analysis/update_map_lane232.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

COR27_NEW = (
    "| K-COR-28 | **The code pages are one 256-byte payload, not a codebook** | the table is "
    "spread over three pages (66: 10 rows, 67: 13, 68: 9 = 256 cells) and its values are "
    "byte-indistinguishable from random: distinct **161** against the birthday expectation "
    "**161.9**, occupancy 95/92/49/14/6 against 94.0/94.4/47.2/15.7/3.9 (χ² = **1.47** on 4 df), "
    "entropy **7.170** bits against 6.99–7.31 for 200 uniform-byte controls. So the notation "
    "(K-COR-27) stands while the homophone reading does not: a chosen codebook would not match "
    "the birthday distribution this exactly | `analysis/lane_232.json` | settled |\n"
    "| K-EX-24 | **The payload is opaque to every surface test** | no file signature at any "
    "offset (the single 0x99 is one byte of chance in 256), no text in any of the **512** "
    "case-ambiguous transcriptions (best printable share 104 of 256, longest printable run 5, "
    "zero variants with a run of 12+), none in eight reading orders, and its rune reading scores "
    "−7.3753 against a null of −7.4892 ± 0.1427 | `analysis/lane_233.json` | bounded |\n"
)

OPEN07_NEW = (
    "| K-OPEN-07 | The silent pages: 5 × 5 magic square (page 16), code pages (66–68) | purpose "
    "never established, but all three artifacts are now measured rather than quoted. **The "
    "square** is verified as printed (K-STR-12) and its one cryptographic reading is dead: as a "
    "Hill key it decodes to noise, and the class is excluded by the doublet census at every key "
    "(K-EX-22). **The code pages** are one 256-byte payload in the book's own base-60 notation, "
    "statistically indistinguishable from random bytes (K-COR-28), with no header, no text in "
    "any transcription variant and no rune reading (K-EX-24). What remains is not the notation "
    "but what the 2048 bits are *for* — see K-OPEN-15 | compare the payload with the totient "
    "stream of 73.jpg at all offsets (K-OPEN-15); read the page masters for the nine "
    "case-ambiguous cells | open, narrowed three times |\n"
    "| K-OPEN-15 | **The code pages may be the block's own key material** | K-EX-18 excludes "
    "every plaintext-independent keystream, but its escape is an output step that consumes the "
    "stream — and a 256-byte cyclic key under the measured 0.807 filter is exactly that. A rigid "
    "decode cannot test it (desync at the first collision, mean wait 29 runes), which is "
    "K-OPEN-02's blindness. The cheap decisive route is the known-plaintext pair: 73.jpg is "
    "solved by the totient stream, so its alignment is reconstructible, and c − p mod 29 at the "
    "aligned positions is the true key — comparable with the payload cyclically at 256 offsets × "
    "2 signs, where a four-rune match is already decisive at 29⁻⁴ | `analysis/lane_233.json` | "
    "open |\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit = [], []
    for line in src:
        if line.startswith("| K-COR-27 |"):
            out.append(COR27_NEW)
            hit.append("K-COR-27")
            continue
        if line.startswith("| K-OPEN-07 |"):
            out.append(OPEN07_NEW + "\n")
            hit.append("K-OPEN-07")
            continue
        out.append(line)
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("rewrote", hit)


if __name__ == "__main__":
    main()
