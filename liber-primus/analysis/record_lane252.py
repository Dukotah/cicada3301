#!/usr/bin/env python3
"""Record lane 252: adjacency defined by the printed markers, and what it settles.

Run: python3 analysis/record_lane252.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CLI = [sys.executable, os.path.join(HERE, "map_ledger.py")]


def run(args):
    r = subprocess.run(CLI + args, capture_output=True, text=True, cwd=LP)
    if r.returncode:
        print("FAILED:", " ".join(args))
        print(r.stdout, r.stderr)
        raise SystemExit(1)
    print(r.stdout.strip())


def existing():
    out = set()
    with open(os.path.join(LP, "analysis", "map-ledger.jsonl"), encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.add(json.loads(line)["id"])
    return out


def main():
    if "EXP-252-MARKERADJ" in existing():
        print("already recorded EXP-252-MARKERADJ")
        return
    run(["experiment",
         "--id", "EXP-252-MARKERADJ",
         "--question",
         "How many adjacent identical runes do the printed pages hold once adjacency is defined by the "
         "printed markers instead of a distance threshold?",
         "--method",
         "on labels 45-50 at 300 dpi: blobs of 5-26 px are the markers, components within 2 px and "
         "overlapping vertically are grouped into one glyph, words are the glyph runs between markers, and "
         "every consecutive pair inside a word is compared by normalised 40x30 bitmap correlation; the "
         "same-rune rate at distance inside the same words is the sensitivity control",
         "--result",
         "1 303 printed glyphs against 1 236 transcribed runes, 934 same-word pairs, 11 pairs above 0.95 "
         "(1.18 %) against 4 transcribed doublets (0.32 %). The control fires on 43 of 1 479 pairs at "
         "distance, i.e. 2.91 % where 3.45 % is expected, so the detector runs at 0.84 efficiency and the "
         "corrected printed rate is about 1.4 %. Inspecting the eleven: six have a clean letter gap of "
         "3-6 px on one baseline (page 46 lines 4, 5, 7; page 47 line 12; page 50 lines 6, 7), and five "
         "are artefacts on page 50 where a component was grouped across two bands (vertical offsets "
         "190-377 px, widths 70 px). So the printed count is 6 in these pages against 3-4 transcribed: the "
         "transcription looks to have lost about half the doubles, not three quarters",
         "--verdict", "inconclusive",
         "--artifact", "analysis/lane_252_marker_pairs.py",
         "--artifact", "analysis/pageimg/hits_11_lines.png",
         "--lane", "252"])
    run(["attach", "--id", "K-COR-32", "--evidence", "analysis/lane_252_pairs.json"])
    print("\nlane 252 recorded")


if __name__ == "__main__":
    main()
