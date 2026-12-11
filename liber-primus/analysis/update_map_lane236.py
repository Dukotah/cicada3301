#!/usr/bin/env python3
"""Write lanes 234/236 into the map, and correct the "104-entry page" description.

Run: python3 analysis/update_map_lane236.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

NEW_ROWS = (
    "| K-EX-25 | **The payload is no elementary stream** | totient (the AN END key) 18 of 256 "
    "symbols, primes mod 29 21 of 256 — both exactly the expected **maximum** of a 256-offset "
    "search (mean 8.8, sd 2.9, so the max of 256 draws is ≈ 18); prime and totient bytes 4–5 of "
    "256; π, e and φ digits 15–19 of 256 in three encodings; no 16-bit length field in either "
    "endianness | `analysis/lane_234.json` | bounded |\n"
    "| K-EX-26 | **The three corrected bytes change nothing** | Campaign XVIII's negative was "
    "measured on `canon_256.bin`; re-running the same skip-aware beam on the payload the code "
    "pages give yields **−6.732** against **−6.744** (difference +0.012, same page 15, sign −1, "
    "atbash on), and the period-256 corpus reading −7.242 against −7.232 at beam width 64. "
    "Confirm bar −5.5: neither reads | `analysis/lane_236.json` | bounded |\n"
)

OPEN07_NEW = (
    "| K-OPEN-07 | The silent pages: 5 × 5 magic square (page 16), code pages (66–68) | purpose "
    "never established, but all of it is now measured. **The square** is verified as printed "
    "(K-STR-12) and its one cryptographic reading is dead: as a Hill key it decodes to noise and "
    "the class is excluded by the doublet census at every key (K-EX-22). **The code pages are not "
    "three tables but one 256-cell payload** — 80 cells on page 66, 104 on page 67, 72 on page 68 "
    "— written in a base-60 byte notation (K-COR-27/28) and it is the same 2048-bit blob OutGuess "
    "extracts from pages 49–51 (K-COR-29). It is no elementary stream (K-EX-25) and it does not "
    "read as a keystream under the measured filter (K-EX-26). What remains is what the 2048 bits "
    "are *for*, and that question needs a hint from outside the book | compare against the "
    "remaining OutGuess payloads; look for the payload's provenance in the 2012–2014 release "
    "archives | open, narrowed four times |\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit = [], []
    for line in src:
        if line.startswith("| K-OPEN-07 |"):
            out.append(OPEN07_NEW)
            hit.append("K-OPEN-07")
            continue
        if line.startswith("| K-OPEN-15 |"):
            out.append(line)
            out.append(NEW_ROWS)
            hit.append("K-OPEN-15+EX25/26")
            continue
        out.append(line)
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("rewrote", hit)


if __name__ == "__main__":
    main()
