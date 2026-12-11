#!/usr/bin/env python3
"""Record lane 235: the code pages and the outguess payload are one object.

Run: python3 analysis/record_lane235.py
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
        id="K-COR-29",
        text="The 256 bytes read out of the silent code pages (66-68) are the same data as "
             "analysis/pp49_51/canon_256.bin, the OutGuess payload of pages 49-51: 253 of 256 "
             "bytes identical, and all three disagreements are the case-ambiguous glyph pairs "
             "(1l / 0l / 3I against L / L / i) differing by exactly 26, the case step of the "
             "60-symbol alphabet",
        detail="This is the first cross-artifact identification in the project, and it settles "
               "three things at once. (1) The base-60 reading of the code table is confirmed by "
               "an independent channel at p ~ 256^-253, so K-COR-27's notation is right beyond "
               "argument. (2) The book publishes the same 2048-bit blob twice: steganographically "
               "out of pages 49-51, and openly in its own notation on pages 66-68. (3) The three "
               "disputed bytes are resolved by the code pages, which read them as lowercase l, "
               "lowercase l and uppercase I; the delta is +/-26 because that is A->a in the "
               "alphabet. The _decpref variant of the payload is refuted by the same comparison, "
               "9 mismatches against 3, and its six extra disagreements are case pairs too.",
        epistemic="established",
        evidence="analysis/lane_235.json",
        evidence2="analysis/lane_232.json",
        section="0. Recorded by experiments",
        lane="235")

    rec("experiment",
        id="EXP-235-PAYLOADID",
        question="Is the payload on the silent code pages the same object as the OutGuess payload "
                 "of pages 49-51?",
        method="read the three base60 tables, decode 60*digit + symbol index, and compare the 256 "
               "values against both canonical byte variants of canon_256.bin and against their "
               "reversals, byte by byte",
        result="canon_256.bin agrees on 253 of 256 bytes (98.83 %) with three mismatches at "
               "offsets 45, 50 and 246, all case pairs with delta +/-26; canon_256_decpref.bin "
               "agrees on 247 (9 mismatches, all case pairs); both reversals agree on 0 of 256",
        verdict="pass",
        artifact="analysis/lane_235.json",
        lane="235")

    print("\nclosing K-OPEN-15 on the strength of the identification")
    run(["promote", "--id", "K-OPEN-15", "--to", "bounded", "--reason",
         "the payload is the one Campaign XVIII already tested skip-aware: RUN-payload-skip "
         "reports 4 variants x 2 signs x 2 atbash x 55 pages with best -6.756 against a noise "
         "maximum of -6.82 and 0 hits, and a period-256 key over the whole corpus, so 'the book "
         "carries its own pad and the pad is these bytes' has been measured and is null. Lane 234 "
         "adds that it matches no elementary stream either (totient 18 of 256 and primes mod 29 "
         "21 of 256, both exactly the expected maximum of a 256-offset search). The three byte "
         "corrections the code pages supply do not change the shape of that result",
         "--evidence", "analysis/campaign18_skip/RUN-payload-skip.log"])
    print("\nlane 235 recorded")


if __name__ == "__main__":
    main()
