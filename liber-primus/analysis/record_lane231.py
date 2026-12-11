#!/usr/bin/env python3
"""Record lane 231: the code table is a byte notation, and its "anomaly" is a wrong null.

Run: python3 analysis/record_lane231.py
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


def rec(kind, **kw):
    if kw["id"] in existing():
        print("already recorded %s" % kw["id"])
        return
    args = [kind, "--id", kw.pop("id")]
    extra = kw.pop("evidence2", None)
    a2 = kw.pop("artifact2", None)
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    if extra:
        args += ["--evidence", extra]
    if a2:
        args += ["--artifact", a2]
    run(args)


def main():
    rec("claim",
        id="K-COR-27",
        text="The 256-entry code table is a byte written in mixed radix: value = 60 * digit + "
             "symbol index spans exactly 0..255, the digit census is 60/58/65/56/17 against the "
             "predicted 60/60/60/60/16 (chi-square 0.81 on 4 df), and digit 4 occurs in 17 of "
             "17 cells only with second symbols from the hexadecimal range -- which is what "
             "staying under 256 forces",
        detail="K-COR-23 called digit 4 an anomaly on the strength of chi-square 29.4 on 4 df "
               "(p ~ 6e-6) against 51.2 per digit, and that null was wrong: the notation is four "
               "groups of sixty over a 60-symbol alphabet plus a sixteen-tail, so 4*60 + 16 = "
               "256 and the expected census is what the table actually shows. The restriction is "
               "not a habit but arithmetic -- 60*4 = 240, so digit 4 may only take indices 0..15 "
               "-- and it holds in every one of the 17 digit-4 cells, which is the independent "
               "confirmation that the reading is the intended one. The table is therefore a "
               "256-code rendition of the bytes 0..255, and it is not a bijection: 161 distinct "
               "values, 95 missing, homophones 92/49/14/6 of multiplicity 1..4, and the grid is "
               "unordered (corr(position, value) = -0.005).",
        epistemic="established",
        evidence="analysis/lane_231c.json",
        evidence2="analysis/lane_231b.json",
        section="0. Recorded by experiments",
        lane="231")

    rec("experiment",
        id="EXP-231-CODES",
        question="What is the 256-entry code table, structurally -- and is digit 4's rarity an "
                 "anomaly or the notation working?",
        method="parse every 8-column block of two-symbol cells out of the relikd transcription, "
               "build the digit-to-symbol map, test the digit census against four candidate "
               "nulls including the shape's own 60/60/60/60/16, then read each cell as "
               "60*digit + symbol index and check the range, the ordering and the multiplicity",
        result="32 rows x 8 = 256 cells, 161 distinct; digit census 60/58/65/56/17 against "
               "60/60/60/60/16 gives chi-square 0.81 on 4 df (against 51.2 each it gives 29.4, "
               "which is the wrong-null figure the map carried); all 17 digit-4 cells have "
               "symbol index <= 15; values span exactly 0..255 with no violation; the grid is "
               "unordered and homophonic (92 values once, 49 twice, 14 thrice, 6 four times)",
        verdict="pass",
        artifact="analysis/lane_231c.json",
        artifact2="analysis/lane_231_code_table.py",
        lane="231")

    print("\npromoting K-COR-23's reading")
    run(["promote", "--id", "K-COR-23", "--to", "superseded", "--reason",
         "its census stands but its reading does not: digit 4's rarity is the notation's carry "
         "working under 4 x 60 + 16 = 256, not an anomaly against a uniform null (K-COR-27)",
         "--evidence", "analysis/lane_231b.json"])

    print("\nlane 231 recorded")


if __name__ == "__main__":
    main()
