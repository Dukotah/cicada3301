#!/usr/bin/env python3
"""Audit pass 7 -- close the two evidence-less claims that do have a document behind them.

`check` has been reporting K-EX-01, K-EX-05, K-EX-06, K-EX-07 and K-GEN-09 as
"established/bounded without evidence" for several sessions. Two of them can be closed
honestly and three cannot:

  K-EX-01  the OTP closure is a theorem, and the document that states how this project uses
           it is LP2-PLAN-BY-IMPACT-2026-12 §11 -- that is the right pointer, and lean/lp2/
           LP2.lean is a two-line stub, so no formal artifact exists to cite instead;
  K-EX-07  lane 188's PHP `mt_rand` gate exists and is the artifact;
  K-EX-05  the glibc gen-0 sweep's checkpoint files are gone; the surviving glibc artifacts
           (glibc_era, glibc_drift_28, gldel*) all belong to *other* sweeps, so attaching any
           of them would be a false attribution. Same for K-GEN-09, whose 8.2e11 aggregate
           has never had a file. Both stay flagged, and the flag is the accurate state.

Run: python3 analysis/record_audit7.py
"""
from __future__ import annotations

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


def main():
    run(["attach", "--id", "K-EX-01",
         "--evidence", "analysis/LP2-PLAN-BY-IMPACT-2026-12.md", "--replace"])
    run(["attach", "--id", "K-EX-07",
         "--evidence", "analysis/lane_188_php_twist_gate.py", "--replace"])
    for cid, why in (
        ("K-EX-05", "the sweep's own checkpoint files no longer exist"),
        ("K-GEN-09", "the 8.2e11 aggregate has never had a file behind it"),
    ):
        print("left flagged %s: %s -- the flag is the accurate state" % (cid, why))
    print("\naudit pass 7 recorded")


if __name__ == "__main__":
    main()
