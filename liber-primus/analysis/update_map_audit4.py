#!/usr/bin/env python3
"""Rewrite the map rows that audit pass 4 changed, and add the rows it created.

Run: python3 analysis/update_map_audit4.py
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

REPLACE = {
    "| K-STAT-01 |": (
        "| K-STAT-28 | **IoC × 29 = 1.00203**, recomputed from the corpus | 12 956 enciphered "
        "runes; the 0.99987 the map carried does not reproduce and is retired | "
        "`analysis/audit_pass4.json` | settled |\n"
    ),
    "| K-STAT-03 |": (
        "| K-STAT-03 | Doublet rate for an additive-keystream control | **3.4532 % ± 0.1556** "
        "over 200 iid streams at the corpus length, so the quoted 3.464 % sits inside one sd "
        "and K-STAT-24's 3.3732 % is one draw, not the centre | "
        "`analysis/audit_pass4.json` | settled |\n"
    ),
    "| K-STAT-06 |": (
        "| K-STAT-29 | **The first rune of a word is not privileged**, and the map's χ² does not "
        "reproduce | first-rune IoC × 29 = **1.0084** against 1.0026 interior, ratio 1.006; the "
        "first-versus-interior χ² is **29.9 on 28 df** (p ≈ 0.36, dead centre), not the 58.0 and "
        "the 'p = 0.100' the map carried | `analysis/audit_pass4.json` | settled |\n"
    ),
    "| K-STAT-07 |": (
        "| K-STAT-07 | Word-position χ² = 58.0 is noise | the recorded statistic does not "
        "reproduce: measured 29.9 on 28 df, and the conclusion is stronger than claimed | "
        "`analysis/audit_pass4.json` | **superseded by K-STAT-29** |\n"
    ),
    "| K-STR-06 |": (
        "| K-STR-06 | That arithmetic does **not** extend to the enciphered pages | recomputed: "
        "**0 of 55** enciphered pages have every sentence sum prime, over 219 sentence sums of "
        "which 14.6 % are prime (the map's 0 of 53 is the same verdict on a slightly different "
        "page set) | `analysis/audit_pass4.json` | settled |\n"
    ),
    "| K-STR-08 |": (
        "| K-STR-13 | **There is no prime-sum habit at word scale**, and the cross-language gap "
        "is arithmetic, not design | LP2 reads 619 of 2 928 = 21.1 % prime-summing words against "
        "15.7 % length-standardised English (+8.0σ), but the within-block shuffle — every word "
        "length and the monogram held fixed — reproduces it at 615.0 ± 19.0, z = **+0.21**. The "
        "reason it looks real: every Gematria value is an odd prime, so a word of even length "
        "sums to an even number and cannot be prime unless it contains ᚠ = 2, which makes the "
        "per-length rates alternate between ~0 % and 30–40 % in LP2 *and* in English | "
        "`analysis/lane_229.json` | settled |\n"
    ),
}

DROP_AFTER = {  # rows that are now duplicates inside the same table
    "| K-STAT-06 |": None,
}


def main():
    src = open(DOC, encoding="utf-8").read().splitlines(keepends=True)
    out, seen = [], set()
    for line in src:
        key = next((k for k in REPLACE if line.startswith(k)), None)
        if key:
            out.append(REPLACE[key])
            seen.add(key)
            continue
        out.append(line)
    text = "".join(out)
    # K-COR-26 goes at the end of section 1's table
    anchor = "| K-STAT-27 |"
    idx = text.index(anchor)
    end = text.index("\n", idx) + 1
    text = (text[:end] +
            "| K-COR-26 | **The census arithmetic is verified end to end** | 57 slots, 13 136 "
            "runes, 12 956 enciphered, slot 55 = 85, slot 56 = 95, and 12 956 + 85 + 95 = "
            "13 136; the code table is 32 × 8 = 256 cells with 161 distinct entries, first "
            "symbols 0–4 and 59 distinct second symbols. The affine word-validity scan inside "
            "K-COR-11 is *not* recomputed and stays unverified | `analysis/audit_pass4.json` | "
            "settled |\n" + text[end:])
    open(DOC, "w", encoding="utf-8").write(text)
    for k in REPLACE:
        print(("rewrote " if k in seen else "MISSED ") + k)


if __name__ == "__main__":
    main()
