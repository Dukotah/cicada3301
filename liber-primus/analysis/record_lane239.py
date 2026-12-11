#!/usr/bin/env python3
"""Record lane 239: the arbitration has a boundary, and three bytes stay undecidable.

Run: python3 analysis/record_lane239.py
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
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    if extra:
        args += ["--evidence", extra]
    run(args)


def main():
    rec("claim",
        id="K-EXT-10",
        text="The contested-cell list is ten, not seven, and the three extra cells are undecidable "
             "from the masters: offsets 45, 50 and 246 (cells 1l, 0l, 3I) were never adjudicated, "
             "all three differ by exactly 26 — the A->a step of the alphabet — and the campaign's "
             "own ink calibration measures the printed bare stroke at 8 px wide and 67-68 px tall "
             "whether the transcription calls it I or l, so the payload is ambiguous across eight "
             "mutually indistinguishable readings",
        detail="This is a correction to K-EXT-09, which is the claim I made one lane earlier. The "
               "evidence that fixed it is the campaign's own sentence: CONTESTED-BYTES-RESOLVED.md "
               "adjudicates 25, 165, 175, 182, 199, 215 and 237, and states that capital I and "
               "lowercase l are drawn with identical ink — 'a property of the printed page, not a "
               "limit of the classifier'. None of 45, 50 or 246 is in that list, so the code-page "
               "reading there is a transcriber convention competing with another transcriber "
               "convention. All eight readings are valid byte strings, all have 161 distinct values "
               "(the birthday expectation), so nothing in the data prefers one. The practical "
               "consequence is mild and already measured: the skip-aware decode is invariant across "
               "the pair tested (K-EX-26, -6.732 against -6.744).",
        epistemic="established",
        evidence="analysis/lane_239.json",
        evidence2="analysis/pp49_51/CONTESTED-BYTES-RESOLVED.md",
        section="0. Recorded by experiments",
        lane="239")

    rec("experiment",
        id="EXP-239-AMBIGUITY",
        question="How many readings of the payload survive the masters, and does any byte "
                 "constraint narrow them?",
        method="list the three differences between the code-page payload and canon_256.bin, check "
               "that each is a case step of 26, enumerate all eight readings, and test range, "
               "distinct-value count and byte plausibility for each",
        result="three differences at 45, 50, 246, all exactly +26 or -26; eight readings, all in "
               "0..255, all with 161 distinct values; no constraint discriminates",
        verdict="inconclusive",
        artifact="analysis/lane_239.json",
        lane="239")

    print("\nnarrowing K-EXT-09 to what the ink actually supports")
    run(["promote", "--id", "K-EXT-09", "--to", "bounded", "--reason",
         "the arbitration holds for the seven cells where ink decides (25, 165, 175, 182, 199, "
         "215, 237) and not for the three it was implicitly extended to: the printed font draws "
         "capital I and lowercase l with identical ink, so 45, 50 and 246 are transcriber "
         "conventions and the payload is ambiguous across eight readings (K-EXT-10)",
         "--evidence", "analysis/lane_239.json"])
    print("\nlane 239 recorded")


if __name__ == "__main__":
    main()
