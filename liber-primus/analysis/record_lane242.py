#!/usr/bin/env python3
"""Record lanes 242 and 243: the doublet deficit is not a merged transcription.

Run: python3 analysis/record_lane242.py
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
        id="K-COR-30",
        text="No in-tree transcription of the Liber Primus merged doubled glyphs against another: the "
             "three sources are identical at every doublet position (89 doublets in 13 135 pairs, "
             "Jaccard 1.000, zero discordant positions), so the deficit is not the signature of one "
             "careless reading",
        detail="This is a provenance result rather than a cipher result, and it is worth recording because "
               "it removes the cheapest escape hatch from K-OPEN-14. Canon (data/krisyotam_runes.txt) and "
               "relikd (data/sources/relikd_p*.txt) both hold exactly 13 136 runes and 89 doublets and "
               "differ only in their delimiter alphabet, so they are one lineage; scream314 "
               "(data/scream314_lp.md) yields 15 934 runes because it also carries material the corpus "
               "drops, and inside the 13 118 aligned rune pairs it too has all 89 doublets and none of its "
               "own. The alignment, not the totals, is the evidence: difflib matched blocks with "
               "SequenceMatcher(autojunk=False) and the doublet masks were compared position by position. "
               "What this does not do is make the sources independent of the printing: a merge committed "
               "once, before the first digitisation, would be invisible to all three.",
        epistemic="established",
        evidence="analysis/lane_242_243.json",
        evidence2="analysis/lane_243_crosstext.py",
        section="0. Recorded by experiments",
        lane="243")

    rec("claim",
        id="K-STAT-31",
        text="English set in Gematria Primus produces 3.19 % adjacent equal runes, not the 6.6 % of the "
             "Latin alphabet, and the one cleartext page of the corpus (the Instar parable, 95 runes) "
             "shows 1 doublet where that control predicts 3.0",
        detail="The rune alphabet folds TH, NG, EO, IA, IO and AE into single glyphs, so the same English "
               "that gives 6.6 % letter doublets gives 3.19 % rune doublets (data/kjv.txt transliterated, "
               "94 825 doublets in 2 972 737 pairs). Every earlier 'English would have ~6 % doublets' "
               "comparison in this project was therefore wrong by a factor of two, including the prior "
               "attached to the deficit. The parable page is the only place in the transcription where "
               "plaintext is written directly, and its single doublet points the same way as the rest of "
               "the book but predicts nothing: 1 against an expectation of 3.0 is p = 0.20. It is a "
               "control to extend, not a control that decides.",
        epistemic="established",
        evidence="analysis/lane_242_243.json",
        evidence2="analysis/lane_243c_cleartext.py",
        section="0. Recorded by experiments",
        lane="243")

    rec("experiment",
        id="EXP-242-GLYPH",
        question="Can the printed glyphs be counted automatically on the masters, so the +360-rune "
                 "prediction of K-OPEN-14 can be tested?",
        method="render the three code pages at 200 dpi with PyMuPDF, threshold at 140, label connected "
               "components with scipy.ndimage, filter by area and height, then optionally merge parts of "
               "one glyph; calibrate against the known cell counts 80 / 104 / 72 cells at two printed "
               "glyphs per cell",
        result="raw component counts 234 / 214 / 243 against truths 160 / 208 / 144; after the merge pass "
               "152 / 158 / 133, with printed rows coming back at 11-14 glyphs where 16 are printed "
               "because digit and rune are merged across the cell boundary. Three variants of the "
               "pipeline bracket the truth from -24 % to +46 %, so none of them is a counter",
        verdict="negative",
        artifact="analysis/lane_242_243.json",
        artifact2="analysis/lane_242_glyph_count.py",
        lane="242")

    rec("experiment",
        id="EXP-243-SOURCES",
        question="Do independent transcriptions of the unsolved pages agree about where the doublets are?",
        method="extract the rune stream from three in-tree sources, measure the doublet rate against a "
               "shuffle null, align the streams with difflib and compare the doublet masks position by "
               "position inside the matched blocks",
        result="canon and relikd are identical (13 136 runes, 89 doublets, 0.678 %); scream has 15 934 "
               "runes and in the 13 118 aligned pairs it agrees on all 89 doublets with no doublet of its "
               "own; Jaccard 1.000 against both, zero discordant positions, against a shuffle null of "
               "3.437 +- 0.162 % (z = -17.1). The alignment cannot show independence from the printing, "
               "because a merge committed before digitisation would be shared",
        verdict="pass",
        artifact="analysis/lane_242_243.json",
        artifact2="analysis/lane_243_crosstext.py",
        lane="243")

    rec("experiment",
        id="EXP-243B-CLEARTEXT",
        question="On the only page of the corpus that is direct English, does the transcription keep the "
                 "double letters the plaintext has?",
        method="transliterate corpus segment 56 with the Gematria map and compare its doublet positions "
               "with the double letters of the plaintext the segment spells out",
        result="the page reads PARABLE LICE THE INSTAR TUNNELNG TO THE SURFACE WE MUST SHED OUR OWN "
               "CIRCUMFERENCES FIND THE DIUINITY WITHIN AND EMERGE, 95 runes. Its one doublet sits at "
               "index 21 and is the NN of TUNNEL, which is the page's only adjacent equal letter. A "
               "faithful transcription predicts 1; a merge at the 0.81 rate the deficit itself implies "
               "predicts 0.19, so the observation favours faithful transcription 5.3 : 1",
        verdict="pass",
        artifact="analysis/lane_242_243.json",
        artifact2="analysis/lane_243c_cleartext.py",
        lane="243")

    for f in ("analysis/lane_242_243.json", "analysis/lane_243_crosstext.py"):
        try:
            run(["attach", "--id", "K-OPEN-14", "--evidence", f])
        except SystemExit:
            print("attach failed for", f)

    print("\nlane 242/243 recorded")


if __name__ == "__main__":
    main()
