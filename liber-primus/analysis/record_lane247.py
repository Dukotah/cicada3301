#!/usr/bin/env python3
"""Record lanes 247-248: what the 300 dpi images do and do not give.

Run: python3 analysis/record_lane247.py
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
    rec("experiment",
        id="EXP-247-GLYPH300",
        question="Does the glyph counter calibrate at the archive's native 300 dpi, where EXP-242-GLYPH "
                 "failed on 200 dpi renders?",
        method="connected components on the published page images 2400x3600 for labels 66/67/68, swept "
               "over thresholds 120-180, minimum areas 60-200 and minimum heights 30-50 against the "
               "known 160 / 208 / 144 printed glyphs of the code table; then a segmentation-free "
               "estimate from the letter pitch measured by autocorrelation of the column-ink profile",
        result="no. The component count is insensitive to the sweep and lands at 216 / 190 / 225, i.e. "
               "+35 %, -9 %, +56 % against the truth, so the errors do not even share a sign. The pitch "
               "estimator is worse: its autocorrelation peak carries only 0.15 of the energy and gives "
               "pitch 103-163 px, which converts the transcribed lines of five pages into 0.36-0.57 of "
               "their rune count. Neither is a counter",
        verdict="negative",
        artifact="analysis/lane_247_counter.py",
        artifact2="analysis/lane_247_pitch.py",
        lane="247")

    rec("experiment",
        id="EXP-248-MARKERS",
        question="Can the printed word markers be counted, to fix the word boundaries of every printed "
                 "line (K-OPEN-13) and to check that the corpus's '-' markers are the printed ones "
                 "(K-COR-25)?",
        method="a printed marker is a small dot of about 9x10 px and 90 px of ink at 300 dpi, measured "
               "directly on 45.jpg line 1; count exactly blobs of that signature per printed line on "
               "labels 44-51 and compare with the '-' count of the corresponding transcribed lines",
        result="inconclusive and biased high: 577 printed markers against 359 transcribed over eight "
               "pages, ratio 1.61, with single lines reporting 19-26 markers where the transcription "
               "records 4-6. Detached strokes of the runes fall inside the same size window, so the "
               "counter needs the glyph templates it was meant to replace. The calibration datum is kept: "
               "the marker is a dot, not a dash, and its signature is 9x10 px at 300 dpi",
        verdict="inconclusive",
        artifact="analysis/lane_248_markers.py",
        artifact2="analysis/pageimg/native_45_L1.png",
        lane="248")

    print("\nlanes 247-248 recorded")


if __name__ == "__main__":
    main()
