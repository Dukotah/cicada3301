#!/usr/bin/env python3
"""Record lane 234/236: the payload is no elementary stream, and the corrected bytes change nothing.

Run: python3 analysis/record_lane236.py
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
        id="K-EX-25",
        text="The 256-byte payload is no elementary stream: it matches the totient stream that "
             "solves AN END at 18 of 256 symbols and the primes mod 29 at 21 of 256, both exactly "
             "the expected maximum of a 256-offset search, with prime and totient bytes at 4-5 of "
             "256 and the digits of pi, e and phi at 15-19 of 256 in three encodings",
        detail="The reference rate makes this easy to read: two unrelated mod-29 sequences of 256 "
               "symbols agree 8.8 times on average with sd 2.9, so 18 and 21 look like signal only "
               "until one remembers that the search is over 256 offsets -- the expected maximum of "
               "256 draws is about 18. Both land there, which is what a null maximum looks like. "
               "Byte comparisons are harsher still: one match per offset is chance, and the best "
               "observed is 5. The 16-bit readings (both endiannesses) show no length field and no "
               "header.",
        epistemic="bounded",
        evidence="analysis/lane_234.json",
        section="0. Recorded by experiments",
        lane="234")

    rec("claim",
        id="K-EX-26",
        text="Re-running the payload-as-key test on the three bytes the code pages correct "
             "changes nothing: the skip-aware beam gives -6.732 for the corrected payload against "
             "-6.744 for the canonical file, both far below the -5.5 confirm bar, and the "
             "period-256 corpus reading gives -7.242 against -7.232 at beam width 64",
        detail="Campaign XVIII's negative (best -6.756, zero hits over -5.5) was measured on "
               "canon_256.bin. Lane 235 established that the book itself reads three of those "
               "bytes differently -- the case pairs 1l, 0l, 3I -- so the test was re-run rather "
               "than assumed, with the same instrument and the same 55 pages, both signs and both "
               "atbash states. Three symbols of 256 move the best score by 0.012 in the corrected "
               "direction and in the same place (page 15, sign -1, atbash on), which is what a "
               "key difference of three positions should do. The bound is the reduced beam width "
               "on the whole-corpus reading.",
        epistemic="bounded",
        evidence="analysis/lane_236.json",
        section="0. Recorded by experiments",
        lane="236")

    rec("experiment",
        id="EXP-236-CORRECTED",
        question="Do the three bytes the code pages supply unlock the payload as a keystream?",
        method="Campaign XVIII's skip-aware beam, same 55 pages, both signs and both atbash "
               "states, run for the code-page payload and for canon_256.bin side by side; plus "
               "the period-256 reading over 2 048 runes at beam width 64",
        result="corrected -6.732 / canonical -6.744 (difference +0.012, same page, sign and "
               "atbash); period-256 -7.242 / -7.232. Confirm bar -5.5, noise maximum -6.82: "
               "neither reads, as before",
        verdict="negative",
        artifact="analysis/lane_236.json",
        lane="236")

    print("\nattaching the re-run to the closed hypothesis")
    run(["attach", "--id", "K-OPEN-15", "--evidence", "analysis/lane_236.json"])
    print("\nlane 234/236 recorded")


if __name__ == "__main__":
    main()
