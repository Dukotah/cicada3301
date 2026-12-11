#!/usr/bin/env python3
"""Record lane 240: the masters refute canon at the three contested cells.

Run: python3 analysis/record_lane240.py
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
        id="K-EXT-11",
        text="The page masters refute canon_256.bin at all three contested cells: at offsets 45, "
             "50 and 246 the glyph is a bare vertical bar with no foot (so not capital L) and no "
             "dot (so not lowercase i), while the same rows print an unambiguous capital L with a "
             "visible foot. canon's readings L, L, i are therefore wrong, and the true values are "
             "the I-or-l readings {78 or 107}, {18 or 47}, {198 or 227}",
        detail="Read by eye from the masters at 400 dpi, which is the only way this could be "
               "settled because the campaign's classifier had already found that capital I and "
               "lowercase l are drawn identically (8 px wide, 67-68 px tall). The discriminator "
               "that does work is the foot: row 3 prints both '3l' (bare) and '2L' (footed) in one "
               "line, row 30 prints both '3I' (bare, no dot) and '2L' (footed), and row 6 prints "
               "'0l' (bare). Page mapping for anyone repeating this: PDF page 67 = the book's 66.jpg "
               "= printed page 49, and the table splits 10 / 13 / 9 rows across the three pages. "
               "Consequence: the admissible payload set changes axis -- it is not code-pages against "
               "canon but I against l in each of the three cells, eight readings in all, and "
               "canon_256.bin is not one of them.",
        epistemic="established",
        evidence="analysis/lane_239.json",
        evidence2="observation of the masters, crops in analysis/pageimg/",
        section="0. Recorded by experiments",
        lane="240")

    rec("experiment",
        id="EXP-240-FOOT",
        question="Can the masters distinguish the glyphs at the three contested payload cells?",
        method="render LiberPrimus.pdf pages 67, 68 and 69 at 400 dpi with PyMuPDF, locate the "
               "numeric rows by dark-pixel bands, crop the rows that contain the contested cells "
               "together with an unambiguous capital L in the same line, and read them",
        result="offset 45 (row 3) reads '1l' beside a footed '2L'; offset 50 (row 6) reads '0l' "
               "with no foot; offset 246 (row 30) reads '3I' with no dot beside a footed '2L'. All "
               "three are bare bars, so canon's L, L, i are refuted and I-versus-l remains open",
        verdict="pass",
        artifact="analysis/pageimg/z_r03.png",
        artifact2="analysis/pageimg/q_b8.png",
        lane="240")

    print("\nsuperseding the eight-reading statement with the correct axis")
    run(["promote", "--id", "K-EXT-10", "--to", "superseded", "--reason",
         "its eight readings were built on the code-pages-versus-canon axis, and the masters "
         "refute canon's three values outright: the admissible axis is I versus l in each cell "
         "(K-EXT-11)", "--evidence", "analysis/lane_239.json"])
    print("\nlane 240 recorded")


if __name__ == "__main__":
    main()
