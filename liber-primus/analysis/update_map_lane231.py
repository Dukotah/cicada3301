#!/usr/bin/env python3
"""Rewrite the map rows that lane 231 changed.

Run: python3 analysis/update_map_lane231.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

NEW_COR23 = (
    "| K-COR-27 | **The code table is a byte written in mixed radix** | value = 60 × digit + "
    "symbol index spans exactly **0..255**; digit census 60/58/65/56/**17** against the "
    "predicted 60/60/60/60/**16**, χ² = **0.81** on 4 df; all 17 digit-4 cells carry symbols "
    "with index ≤ 15, which is what staying under 256 forces (60 × 4 = 240). The table is not a "
    "bijection: 161 distinct values, 95 missing, homophones 92/49/14/6 at multiplicity 1..4, and "
    "the grid is unordered (corr(position, value) = −0.005) | `analysis/lane_231c.json` | "
    "settled |\n"
)

NEW_OPEN07 = (
    "| K-OPEN-07 | The silent pages: 5 × 5 magic square on page 16, code pages (page 66: 256 "
    "two-digit codes, page 67: 104) | purpose never established, but both artifacts are now "
    "characterised rather than quoted. **The square is measured** (K-STR-12) and its one "
    "cryptographic reading is dead: as a Hill key it decodes to noise and the class it belongs to "
    "is excluded by the doublet census (K-EX-22). **The code table is a byte notation** (K-COR-27): "
    "256 codes reading as the values 0..255 in 4 × 60 + 16, unordered, homophonic. What remains "
    "is the mapping itself — which byte means what, and what the 104-entry page does — not the "
    "notation | compare the two code pages against each other and against the 29-symbol alphabet; "
    "read the page masters for the 95 missing values | open, narrowed twice |"
)


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, hit = [], []
    for line in src:
        if line.startswith("| K-COR-23 |"):
            out.append(NEW_COR23)
            hit.append("K-COR-23")
            continue
        if line.startswith("| K-OPEN-07 |"):
            out.append(NEW_OPEN07 + "\n")
            hit.append("K-OPEN-07")
            continue
        if line.startswith("| K-AUD-06 |"):
            out.append(
                "| K-AUD-06 | \"the magic square / code pages are decorative\" | **split verdict, "
                "and neither artifact is unmeasured now** | the code table is a byte notation with "
                "a homophonic 256-code layout (K-COR-27), which is more structure than decoration "
                "implies but still proves no purpose; the square is verified as printed (K-STR-12) "
                "with its Hill reading excluded at every key (K-EX-22). \"Decorative or "
                "non-cryptographic\" survives without being proved. Both stay under K-OPEN-07 |\n"
            )
            hit.append("K-AUD-06")
            continue
        out.append(line)
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("rewrote", hit)


if __name__ == "__main__":
    main()
