#!/usr/bin/env python3
"""Record lane 249: the printed pages avoid adjacent identical runes too.

Run: python3 analysis/record_lane249.py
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
        id="K-COR-31",
        text="The printed pages themselves almost never show two identical runes side by side: 10 such "
             "pairs in 1 236 runes over six pages (0.81 %), against the 3.45 % a random rune stream "
             "carries and against 0.32 % in the transcription of the same pages -- so the doublet "
             "deficit is in the book, not in the transcription",
        detail="Measured without OCR: segment each printed line into glyph components, compare every pair "
               "of neighbours by normalised bitmap correlation, and require the pair to sit on one "
               "baseline with a letter-sized gap. The same comparison on non-adjacent pairs of the same "
               "pages finds 73-108 same-rune pairs per page, i.e. 3.4 % of all pairs, which is exactly "
               "the 1/29 a rune stream carries -- the detector therefore does see identical runes when "
               "they exist, and it does not see them where the deficit is. This settles the branch of "
               "K-OPEN-14 that a transcriber merging doubled glyphs would explain: such a merge could "
               "not have pulled 3.45 % down to 0.81 % in the print. The 2.5x gap between the printed "
               "0.81 % and the transcribed 0.32 % is the one loose end: either the transcription drops "
               "about six doubles per six pages, or six of the ten printed pairs are one glyph cut in "
               "two, and the current instrument cannot separate those.",
        epistemic="established",
        evidence="analysis/lane_249b_pairs_null.py",
        evidence2="analysis/lane_249c_control.py",
        section="0. Recorded by experiments",
        lane="249")

    rec("experiment",
        id="EXP-249-PRINTDOUBLETS",
        question="Do the printed pages carry adjacent identical runes at the rate the transcription says, "
                 "or at the random 3.45 %?",
        method="connected components per printed line on labels 45-50 at the archive's 300 dpi, "
               "normalised 32x24 bitmap correlation for every neighbouring pair with a baseline check and "
               "a letter-sized gap, plus the same correlation on all non-adjacent pairs as the "
               "sensitivity control",
        result="adjacent pairs above 0.95 similarity: 1, 1, 4, 1, 2, 1 over the six pages = 10 in 1 236 "
               "runes = 0.81 %, where a random stream gives 3.45 % and the transcription of the same pages "
               "records 4 doublets = 0.32 %. The control finds 73-108 same-rune non-adjacent pairs per "
               "page (3.4 % of pairs), so the detector is sensitive. The merge branch of K-OPEN-14 is "
               "dead; the printed text is the thing that avoids repeats",
        verdict="pass",
        artifact="analysis/lane_249b_pairs_null.py",
        artifact2="analysis/lane_249c_control.py",
        lane="249")

    try:
        run(["promote", "--id", "K-OPEN-14", "--to", "bounded",
             "--reason",
             "The transcription branch is decided: the print itself holds 0.81 % adjacent identical pairs "
             "against the 3.45 % a random stream carries (K-COR-31), so no merge in the transcription can "
             "explain the deficit -- the book avoids repeats. What stays open is only the mechanism, and "
             "that is K-STR-09's global biased coin with retention 0.193, whose decoder-side consequence "
             "is K-EX-18.",
             "--evidence", "analysis/lane_249b_pairs_null.py"])
    except SystemExit:
        print("promote failed")

    print("\nlane 249 recorded")


if __name__ == "__main__":
    main()
