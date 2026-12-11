#!/usr/bin/env python3
"""Record lane 257: the transcription holds about half the printed doubles.

Run: python3 analysis/record_lane257.py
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
        id="K-COR-33",
        text="The transcription holds roughly half the doubles the pages print: over 21 pages the printed "
             "same-word count is 39 in 3 394 pairs (1.15 %) against 19 doublets in the transcription "
             "(0.35 %), and the printed rate is stable across two disjoint samples (0.97 % on 6 pages, "
             "1.14 % on 15)",
        detail="The sample was doubled because K-COR-32 could only say 10-17. On labels 30-44 the "
               "marker-based count gives 3 408 printed glyphs against 3 663 transcribed runes, 2 460 "
               "same-word pairs and 28 adjacent identical pairs (1.14 %), while the transcription of the "
               "same pages holds 15 doublets (0.41 %). The detector's own efficiency control reads 4.09 % "
               "identical at distance against the 3.45 % a rune stream carries, so it over-fires by 1.19: "
               "corrected, the printed rate is 0.96 % and the ratio to the transcription is about 2.3. The "
               "gap is therefore real in direction and roughly twofold in size, and it matters beyond "
               "bookkeeping: every doublet statistic this project has quoted is a statistic of the "
               "transcription, whose 0.678 % is about two thirds of the book's ~1.0 %, so K-STR-09's "
               "retention 0.193 would be nearer 0.29 on the printed data. What does not change is the "
               "qualitative conclusion of K-COR-31: ~1 % is still a third of random, so the book avoids "
               "repeats.",
        epistemic="established",
        evidence="analysis/lane_257_wide.py",
        evidence2="analysis/lane_252_pairs.json",
        section="0. Recorded by experiments",
        lane="257")

    rec("experiment",
        id="EXP-257-WIDE",
        question="Is the print/transcription doublet gap stable on a larger sample, and how big is it?",
        method="the lane 252 machinery (markers of 5-26 px, components within 2 px grouped, words as the "
               "glyph runs between markers, adjacent pairs compared by normalised bitmap correlation, "
               "same-rune rate at distance as the efficiency control) run on 15 further pages, labels "
               "30-44, and pooled with the six pages of labels 45-50",
        result="1.14 % adjacent identical on the new pages against 0.41 % in the transcription of the same "
               "pages; pooled with the earlier sample, 39 printed in 3 394 pairs (1.15 %) against 19 "
               "transcribed (0.35 %). The printed rate reproduces across disjoint pages; the detector "
               "over-fires at distance by 1.19, so the corrected ratio is about 2.3. Printed glyph counts "
               "run from -7 % to +5 % of the transcribed rune count depending on the page, which is why "
               "the rate is quoted and not an absolute count",
        verdict="pass",
        artifact="analysis/lane_257_wide.py",
        artifact2="analysis/lane_252_pairs.json",
        lane="257")

    print("\nlane 257 recorded")


if __name__ == "__main__":
    main()
