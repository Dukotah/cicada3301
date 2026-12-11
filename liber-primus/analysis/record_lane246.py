#!/usr/bin/env python3
"""Record lane 246: the line-audit instrument does not calibrate.

Run: python3 analysis/record_lane246.py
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
    if "EXP-246-LINES" in existing():
        print("already recorded EXP-246-LINES")
        return
    run(["experiment",
         "--id", "EXP-246-LINES",
         "--question",
         "With the page index settled, can the transcription be audited against the masters line by "
         "line, and does the corpus's '%' segmentation correspond to printed pages?",
         "--method",
         "band counting on the row-ink profile with a relative floor, merged bands split by height "
         "(lane_246), then peak counting with the minimum distance taken from the profile's own "
         "autocorrelation (lane_246b), both at 150 dpi, compared with the runes-per-line vector of every "
         "corpus segment",
         "--result",
         "neither detector calibrates. The band detector returns a single band for the dense pages "
         "(PDF 6-14 hold 12 transcribed lines each), while the pages with wide leading separate cleanly "
         "(PDF 45-49 give exactly 12 bands of equal height, and 7 of 57 slots reproduce their line count "
         "on page i+1). The peak detector overshoots instead: 19-23 peaks for a 12-line page because "
         "each glyph carries its own ink structure, 1 087 printed lines against 604 transcribed. So the "
         "audit of the '%' slots against printed pages is not decidable with this instrument, and the "
         "apparent drift of the segments after slot 48 is not evidence of anything",
         "--verdict", "negative",
         "--artifact", "analysis/lane_246_linecheck.py",
         "--artifact", "analysis/lane_246b_peaks.py",
         "--lane", "246"])
    print("\nlane 246 recorded")


if __name__ == "__main__":
    main()
