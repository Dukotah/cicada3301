#!/usr/bin/env python3
"""Record in the map that the code pages and the outguess payload are one object.

Run: python3 analysis/update_map_lane235.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

COR29 = (
    "| K-COR-29 | **The code pages carry the OutGuess payload of pages 49–51** — the project's "
    "first cross-artifact identification | the 256 values read out of pages 66–68 are the same "
    "bytes as `analysis/pp49_51/canon_256.bin`: **253 of 256 identical**, and all three "
    "disagreements are case-ambiguous glyph pairs (`1l`, `0l`, `3I` against `L`, `L`, `i`) "
    "differing by exactly **26**, the case step of the 60-symbol alphabet. So the base-60 reading "
    "is confirmed by an independent channel at p ~ 256⁻²⁵³, the book publishes the same 2048-bit "
    "blob twice (steganographically and openly), and the three disputed bytes are resolved in the "
    "code pages' favour. The `_decpref` variant is refuted again, 9 mismatches against 3 | "
    "`analysis/lane_235.json` | settled |\n"
)

OPEN15 = (
    "| K-OPEN-15 | The 256-byte payload as the block's own keystream | **measured and null.** The "
    "payload is `canon_256.bin` (K-COR-29), and Campaign XVIII already ran it skip-aware: 4 "
    "variants × 2 signs × 2 atbash × 55 pages, best **−6.756** against a noise maximum of −6.82, "
    "0 hits, plus a period-256 key over the whole corpus. Lane 234 adds that it is no elementary "
    "stream either — totient 18 of 256 and primes mod 29 21 of 256, both exactly the expected "
    "maximum of a 256-offset search, and prime/totient bytes and the constants at chance. Bound: "
    "the corrected three bytes were not re-run; they change 3 of 256 key positions | "
    "`analysis/campaign18_skip/RUN-payload-skip.log` | bounded |\n"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit = [], []
    for line in src:
        if line.startswith("| K-OPEN-15 |"):
            out.append(OPEN15)
            hit.append("K-OPEN-15")
            continue
        if line.startswith("| K-COR-28 |"):
            out.append(line)
            out.append(COR29)
            hit.append("K-COR-28+29")
            continue
        out.append(line)
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("rewrote", hit)


if __name__ == "__main__":
    main()
