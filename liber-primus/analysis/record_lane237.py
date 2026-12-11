#!/usr/bin/env python3
"""Record lane 237: the code pages arbitrate the contested bytes.

Run: python3 analysis/record_lane237.py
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
        id="K-EXT-09",
        text="The code pages arbitrate the contested bytes: of 34 renderings of the payload, "
             "canon_256.bin (identical to p256_00.bin) is uniquely closest at 253 of 256, every "
             "variant that departs from it at the seven non-case offsets loses one to five more "
             "matches, and the only three surviving differences are the case pairs 1l, 0l, 3I "
             "where the code pages read lowercase l, lowercase l and uppercase I",
        detail="`analysis/pp49_51/variants/` holds 32 renderings plus two canonical files, and the "
               "contested offsets across them are exactly {25, 45, 50, 165, 175, 182, 199, 215, "
               "237, 246}. The code pages are an independent rendering of the same glyphs in a "
               "notation with its own bounded ambiguity (nine cells, all case pairs), so the "
               "agreement spectrum is a test and not a vote: the mismatch counts run 3, 4, 5, 6, "
               "7, 8, 9 in strict order of how many of those offsets a variant flips, with "
               "canon_256.bin alone at 3. That confirms the ink-height resolution at every "
               "contested offset except the three case pairs -- and on those the code pages are "
               "the only evidence anyone has, since case is exactly what a 60-symbol alphabet "
               "encodes and exactly what an image cannot always show.",
        epistemic="established",
        evidence="analysis/lane_237.json",
        evidence2="analysis/lane_235.json",
        section="0. Recorded by experiments",
        lane="237")

    rec("experiment",
        id="EXP-237-ARBITER",
        question="Which rendering of the contested payload bytes does the book's own notation "
                 "support?",
        method="compare the 256 values read out of the code pages against all 34 renderings in "
               "analysis/pp49_51 (32 variants plus canon and canon_decpref), byte by byte, and "
               "order them by mismatch count",
        result="canon_256.bin and p256_00.bin (byte-identical files) are closest at 3 mismatches, "
               "at offsets 45, 50 and 246, all case pairs of 26; the other 32 renderings sit at "
               "4-9 mismatches, losing matches exactly in proportion to how many contested offsets "
               "they flip; canon_256_decpref.bin is last at 9",
        verdict="pass",
        artifact="analysis/lane_237.json",
        lane="237")

    print("\nlane 237 recorded")


if __name__ == "__main__":
    main()
