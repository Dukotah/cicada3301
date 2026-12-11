#!/usr/bin/env python3
"""Add the lanes 250-256 rows to the hand-written map.

Run: python3 analysis/update_map_lane256.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

COR32 = (
    "| K-COR-32 | **The printed-pair detector's false positives are word crossings, not split glyphs** "
    "| all ten hits rendered: both halves are full-height glyphs (33–54 px wide, 113–115 px tall at "
    "300 dpi), so the \"one glyph cut in two\" reading is dead; five of them sit 67–118 px apart, which is "
    "a word space whose marker dot was filtered out. With a letter gap of 6–23 px the printed same-word "
    "count is 12 in 1 236 runes (0.97 %) against 4 transcribed (0.32 %), or 10 with the stricter filter, "
    "so it is 10–17 and not a decimal. K-COR-31's conclusion holds: 0.97 % is still a third of 3.45 %. "
    "What it opens is that the transcription may have lost part of the doubles "
    "| `analysis/lane_252_pairs.json` | established |\n"
)

EX28 = (
    "| K-EX-28 | **The payload is not a rigid cyclic key** — period 256 is excluded | a periodic key of "
    "period L leaves the plaintext's coincidence rate at lag L whatever the key is, so K-OPEN-15's "
    "reading can be tested without the key or a decoder: exact profile over all 13 040 lags by FFT "
    "autocorrelation, 40 shuffles. Lag 256 gives IoC×29 = 0.98897 against a null of 0.99396 (z = −0.10), "
    "and 512 / 1024 / 2048 / 4096 give −0.69 / +1.82 / −0.33 / −1.64. Bounded, and the bound matters: if "
    "the anti-repeat filter consumes keystream on a collision, the alignment shifts about every 29 runes "
    "and periodicity dies, so the drifting version is untouched and the known-plaintext alignment on the "
    "totient page stays the route with power | `analysis/lane_256_period.json` | bounded |\n"
)

STAT32 = (
    "| K-STAT-32 | **The external lag-5 law is an artefact of its null** | RiskAverseTech/cicada-ioc "
    "reports a within-word lag-5 excess (102 against 71) as one of the book's three laws; here the "
    "effect \"reproduces\" against a within-word shuffle (82 against 56.0 ± 7.2, z +3.61) but decays "
    "monotonically from lag 2 (z +5.40) and dies at lag 6 (−0.38), and the observed lag-2 rate is "
    "3.45 % = 1/29 exactly. The null is circular: shuffling a word's own runes can only produce a "
    "repeated pair in a word that already has one, which the book avoids, so the null sits at 2.57 %. "
    "Against the global-shuffle null that keeps word lengths every lag 2–12 lies within |z| ≤ 1.63 "
    "| `analysis/LANE-254-EXTERNAL-LAWS.md` | established |\n"
)

STAT33 = (
    "| K-STAT-33 | **The external lag-6 affine relation does not reproduce** | c = 24 − 2c′ gives 45 hits "
    "against 41.5 ± 6.1 (z +0.57), and the best of the 841 affine constants reaches 63 where the mean is "
    "42.3 — the expected maximum of 841 draws. No affine echo to build a decoder on "
    "| `analysis/LANE-254-EXTERNAL-LAWS.md` | established |\n"
)

EXT14 = (
    "| K-EXT-14 | **No public lab reports a solve as of 2026‑12‑11**, and the four ledgers read converge on "
    "the same fingerprint | Dukotah/cicada3301 is this project's framing; Leo‑Y‑Zhang/LiberPrimusAnalysis "
    "(September 2026) reaches the same statistics and the same conclusion that only a chain cipher "
    "reproduces them, which is our K-EX-18 family, already excluded; Pitchfork-and-Torch/liber-research "
    "burns eight families in 2026‑08 plus transposition passes on onion ranges, all NULL_ATTACK; "
    "RiskAverseTech/cicada-ioc paused 2026‑11‑01 with 84 sections and no plaintext. Nothing to import "
    "except the two laws checked in K-STAT-32/33 | `analysis/LANE-254-EXTERNAL-LAWS.md` | established |\n"
)


def main():
    txt = open(DOC, encoding="utf-8").read()
    if "K-EX-28" in txt:
        print("already noted")
        return
    lines = txt.splitlines(keepends=True)
    out = []
    done = set()
    for line in lines:
        out.append(line)
        if line.startswith("| K-COR-31 |") and "cor32" not in done:
            out.append(COR32)
            done.add("cor32")
        if line.startswith("| K-EX-27 |") and "ex28" not in done:
            out.append(EX28)
            done.add("ex28")
        if line.startswith("| K-STAT-31 |") and "st32" not in done:
            out.append(STAT32)
            out.append(STAT33)
            done.add("st32")
        if line.startswith("| K-EXT-13 |") and "ext14" not in done:
            out.append(EXT14)
            done.add("ext14")
    open(DOC, "w", encoding="utf-8").write("".join(out))
    print("inserted", sorted(done))


if __name__ == "__main__":
    main()
