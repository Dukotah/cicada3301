#!/usr/bin/env python3
"""Audit pass 6 -- pin the live sweeps to a frozen snapshot, and un-promote what we cannot close.

Two corrections to pass 5, both about honesty of the pin rather than about the claims:

* K-GEN-04 and K-GEN-05 were pinned to `analysis/lane_driver_*.log`, which grows while the
  sweep runs, so `check` reports drift every minute. A moving file is not evidence. The fix is
  to freeze the status lines into `analysis/snapshots/` and pin that.
* K-EXT-03, K-EXT-04, K-EXT-05 and K-INST-03 were promoted to `bounded` on arguments rather
  than artifacts, and `check` is right to refuse them: `canon_256.bin` does not exist in this
  repository, the hints inventory is an external document, the ID3 precedent is a community
  statement, and the round-19 panel's ninth register needs an input file that is lost. They go
  back to `unverified` -- the bucket whose meaning is exactly "we hold a description, not a
  measurement".

Run: python3 analysis/record_audit6.py
"""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CLI = [sys.executable, os.path.join(HERE, "map_ledger.py")]
SNAP = os.path.join(HERE, "snapshots")


def run(args):
    r = subprocess.run(CLI + args, capture_output=True, text=True, cwd=LP)
    if r.returncode:
        print("FAILED:", " ".join(args))
        print(r.stdout, r.stderr)
        raise SystemExit(1)
    print(r.stdout.strip())


def snapshot(name, sources):
    os.makedirs(SNAP, exist_ok=True)
    path = os.path.join(SNAP, name)
    lines = ["# frozen status snapshot, taken 2026-12-11 by analysis/record_audit6.py",
             "# the live logs keep growing; this file is the evidence the ledger pins", ""]
    for src in sources:
        p = os.path.join(LP, src)
        lines.append("== %s" % src)
        with open(p, encoding="utf-8", errors="replace") as f:
            tail = f.readlines()[-3:]
        lines.extend(l.rstrip("\n") for l in tail)
        lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return os.path.relpath(path, LP)


def main():
    s_py = snapshot("py27_s2_status.txt", ["analysis/lane_driver_py27_s2.log"])
    s_del = snapshot("del_status.txt", ["analysis/lane_driver_del.log"])
    print("frozen", s_py, "and", s_del)

    run(["attach", "--id", "K-GEN-04", "--evidence", s_del, "--replace"])
    run(["attach", "--id", "K-GEN-05", "--evidence", s_py, "--replace"])

    for cid, why in (
        ("K-EXT-03", "canon_256.bin is not in this repository, so the byte resolution cannot "
                     "be re-checked here; the claim is a description, not a measurement"),
        ("K-EXT-04", "the hints inventory is an external document; holding a list is not "
                     "evidence that any item in it is live"),
        ("K-EXT-05", "the 761.mp3 ID3 precedent is a community statement we never verified "
                     "ourselves"),
        ("K-INST-03", "the ninth register's input (CY's 524 561-byte file) is lost, so eight "
                      "of nine is as far as the panel can be pushed and the gate is "
                      "unreachable"),
    ):
        run(["promote", "--id", cid, "--to", "unverified", "--reason", why])

    print("\naudit pass 6 recorded")


if __name__ == "__main__":
    main()
