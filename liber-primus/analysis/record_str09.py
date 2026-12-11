#!/usr/bin/env python3
"""Add K-STR-09, the claim that supersedes K-STR-07's 'at least four indistinguishable mechanisms'.

Run: python3 analysis/record_str09.py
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


run(["claim", "--id", "K-STR-09",
     "--text", "The mechanism that produces the doublet statistic is now determined in shape: one "
               "global biased coin, retention 0.193 +- 0.038, agnostic to position, to symbol, to "
               "word length and to word boundaries",
     "--detail",
     "Upstream's R48-M1 recorded that at least four constructions give 86 doublets at N = 12 956 "
     "and are indistinguishable. That was true while the doublet count was the only statistic "
     "used. The joint census separates them: insertion would force about 360 extra ABA pictures "
     "and there are none (441 against 446.7 expected, z -0.25); a fixed increment on collision "
     "would pile the survivors into one transition and the largest cell carries 29 against 15.3; "
     "a lexical rule would leave the across-boundary pairs at chance and they are suppressed too "
     "(22 of 2 722, z -7.55); a positional schedule would put all 86 in one residue class mod m "
     "for some m in 2..12 and m = 5 gives 18/20/22/15/11 (p = 0.378); a per-symbol exemption "
     "would concentrate them on a few runes and the spread is exactly random placement "
     "(chi-square p = 0.540). What is left is a single soft re-draw applied uniformly, which is "
     "also what Campaign XVIII assumed when it built the skip-aware decoder -- so that assumption "
     "is now the measured shape rather than a convenience. What the census does not determine is "
     "the purpose, and whether the re-draw is in the cipher or in the transcription (K-OPEN-14)",
     "--epistemic", "established",
     "--evidence", "analysis/lane_219.json",
     "--section", "3. Structural conclusions about the mechanism",
     "--lane", "225",
     "--supersedes", "K-STR-07"])
