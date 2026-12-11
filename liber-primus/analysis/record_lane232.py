#!/usr/bin/env python3
"""Record lane 232/233: the code pages are one 256-byte payload, and it is opaque.

Run: python3 analysis/record_lane232.py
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
        id="K-COR-28",
        text="The 256-entry code table is one object spread over three pages (66: 10 rows, "
             "67: 13, 68: 9), and its values are statistically indistinguishable from 256 random "
             "bytes: distinct 161 against the birthday expectation 161.9, occupancy "
             "95/92/49/14/6 against 94.0/94.4/47.2/15.7/3.9 (chi-square 1.47 on 4 df), entropy "
             "7.170 bits against 6.99-7.31 for 200 uniform-byte controls",
        detail="K-COR-27's notation stands -- value = 60*digit + symbol index spans exactly "
               "0..255, and digit 4's rarity is the carry working. What does not stand is the "
               "reading drawn from the occupancy: a homophonic codebook would have a *chosen* "
               "occupancy, whereas 256 random bytes force the birthday distribution, and the "
               "table matches it exactly. So the silent pages carry a 256-byte (2048-bit) "
               "high-entropy blob written in the book's own notation, not a substitution table. "
               "The page split 80 + 104 + 72 = 256 is why the concatenated transcription showed "
               "32 rows, and page 67's 'base60 (wrong!!!)' label is the transcriber doubting a "
               "reading that is arithmetically right.",
        epistemic="established",
        evidence="analysis/lane_232.json",
        evidence2="analysis/lane_231c.json",
        section="0. Recorded by experiments",
        lane="232")

    rec("claim",
        id="K-EX-24",
        text="The 256-byte payload is opaque to every surface test: no magic number at any "
             "offset (the single 0x99 is what one byte of chance looks like in 256 bytes), no "
             "text in any of the 512 case-ambiguous transcriptions (best printable share 104 of "
             "256, longest printable run 5, zero variants with a run of 12 or more), none in "
             "eight reading orders, and its rune reading scores -7.3753 against a null of "
             "-7.4892 +- 0.1427",
        detail="This is what a negative on a payload should look like: the tests are cheap and "
               "exhaustive over the transcription freedom we actually have. The nine cells where "
               "the transcriber's own decimal rendering disagrees with the notation are all "
               "case-ambiguous glyphs (I/i, l/L, O/o, W/w), which bounds the enumeration at 2^9 "
               "rather than the 2^41 that a naive case sweep over the whole table would imply.",
        epistemic="bounded",
        evidence="analysis/lane_233.json",
        section="0. Recorded by experiments",
        lane="233")

    rec("claim",
        id="K-OPEN-15",
        text="The 256-byte payload may be the block's own key material: a periodic key with a "
             "consuming filter is precisely the escape K-EX-18 leaves open, and the book would "
             "then carry its pad internally",
        detail="K-EX-18 excludes every plaintext-independent keystream by the doublet census, "
               "but its escape (a) is an output step that depends on the plaintext and consumes "
               "the stream -- and a 256-byte cyclic key under the measured 0.807 filter is that. "
               "A rigid decode cannot test it (it desynchronises at the first collision, mean "
               "wait 29 runes), which is exactly K-OPEN-02's decoder-blindness. The decisive "
               "cheap route is the known-plaintext pair: 73.jpg is solved by the totient stream, "
               "so its alignment can be reconstructed exactly, and then c - p mod 29 at the "
               "aligned positions is the true key, which can be compared with the payload "
               "cyclically at all 256 offsets and both signs -- a four-rune match would already "
               "be decisive at 29^-4.",
        epistemic="open",
        evidence="analysis/lane_233.json",
        evidence2="analysis/lane_232.json",
        section="0. Recorded by experiments",
        lane="233")

    rec("experiment",
        id="EXP-232-PAYLOAD",
        question="What are the three code pages: a codebook, or a byte string -- and is it "
                 "readable?",
        method="parse the three base60 tables from the markdown, decode each cell as 60*digit + "
               "symbol index, test the value occupancy against the birthday prediction and "
               "against 200 uniform-byte controls, then hex-dump, scan for sixteen file "
               "signatures at every offset, enumerate the 512 case-ambiguous transcriptions and "
               "eight reading orders for printable text, and score the payload as a rune stream",
        result="80 + 104 + 72 = 256 cells, values 0..255, occupancy chi-square 1.47 against the "
               "birthday prediction, entropy 7.170 against 6.99-7.31 for uniform controls, so it "
               "is a byte string and not a codebook; no header, no text in any variant or order, "
               "rune reading at noise",
        verdict="pass",
        artifact="analysis/lane_232.json",
        artifact2="analysis/lane_233.json",
        lane="232")

    print("\nwithdrawing K-COR-27's codebook reading")
    run(["promote", "--id", "K-COR-27", "--to", "superseded", "--reason",
         "the notation stands, the reading does not: the occupancy that looked like chosen "
         "homophones is the birthday distribution of 256 random bytes (K-COR-28)",
         "--evidence", "analysis/lane_232.json"])
    print("\nlane 232/233 recorded")


if __name__ == "__main__":
    main()
