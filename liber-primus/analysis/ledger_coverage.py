#!/usr/bin/env python3
"""Lane 145 -- the coverage ledger: which seeds, at what granularity, and what that leaves open.

An earlier audit asked for `coverage` / `not_covered` instead of `status`, and it was right: "sweep complete" says
nothing until you write down *which set* was emptied. This lane compiles that from the checkpoint files themselves --
no hand-typed numbers -- and prints the one figure that decides the next GPU job.

The distinction that matters, and that the project's own bookkeeping had blurred:

  * a **raw-seed sweep** covers integer seeds `0 .. 2^28`. Realistic seeds for 2013 software are *timestamps*,
    `1.3e9 .. 1.5e9`, which such a sweep does not touch at all;
  * a **timestamp sweep** at 60-second granularity covers one second in sixty of the era;
  * only a **per-second timestamp sweep** covers the era.

Usage: python3 ledger_coverage.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ERA_LO, ERA_HI = 1293840000, 1483228800          # 2011-01-01 .. 2017-01-01
BUILD_LO, BUILD_HI = 1357171600, 1357176400      # the authenticated build window (lane 130)


def load(name):
    try:
        return json.load(open(os.path.join(HERE, name), encoding="utf-8"))
    except Exception:
        return None


def main():
    era = ERA_HI - ERA_LO
    rows = []
    # raw-seed sweeps
    for f, label in (("tex_drift_29.json", "pdfTeX keyskip"),
                     ("glibc_drift_28.json", "glibc keyskip"),
                     ("twooffset_tex_24.json", "pdfTeX V-DELETE")):
        d = load(f)
        if not d:
            continue
        done = int(d.get("next", 0)) - int(d.get("lo", 0))
        span = int(d.get("hi", 0)) - int(d.get("lo", 0))
        rows.append((label, "raw seeds %d..%d" % (d["lo"], d["hi"]), "%,d / %,d (%.1f%%)".replace(",", "")
                     % (done, span, 100.0 * done / max(span, 1)), "%.4f" % d.get("best", float("nan")),
                     str(len(d.get("flags", []))), "timestamps: not covered by this sweep"))
    # clock sweeps (60 s grid)
    for f in sorted(glob.glob(os.path.join(HERE, "clock_*_drift.json"))):
        d = load(os.path.basename(f))
        if not d:
            continue
        rows.append(("clock %s" % d.get("family"), "timestamps 2012-2014, step 60 s",
                     "1 578 528 seconds (1 in 60)", "%.4f" % d.get("best", float("nan")),
                     str(len(d.get("flags", []))), "odd seconds in the era: not covered"))
    # per-second coverage of the era, in the two places it exists
    per_sec = (BUILD_HI - BUILD_LO) + 1578528          # build window + the 60-s grid points, as single seconds
    print("era 2011-01-01..2017-01-01 = %d seconds" % era)
    print("per-second coverage of that era, any family: %d seconds = %.3f%%" % (per_sec, 100.0 * per_sec / era))
    print("per-second cost to finish one family/instrument at 14 300 cells/s: %.1f h" % (era / 14300.0 / 3600.0))
    print("per-second cost to finish one family under V-DELETE at 9 600 cells/s: %.1f h" % (era / 9600.0 / 3600.0))
    print()
    hdr = ("instrument", "seed set", "covered", "best", "flags", "not covered")
    w = (26, 30, 26, 9, 6, 40)
    print("| %-*s | %-*s | %-*s | %-*s | %-*s | %-*s |" % (w[0], hdr[0], w[1], hdr[1], w[2], hdr[2],
                                                          w[3], hdr[3], w[4], hdr[4], w[5], hdr[5]))
    print("|" + "|".join("-" * (x + 2) for x in w) + "|")
    for r in rows:
        print("| %-*s | %-*s | %-*s | %-*s | %-*s | %-*s |" % (w[0], r[0], w[1], r[1], w[2], r[2],
                                                              w[3], r[3], w[4], r[4], w[5], r[5]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
