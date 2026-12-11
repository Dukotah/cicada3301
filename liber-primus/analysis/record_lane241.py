#!/usr/bin/env python3
"""Record lane 241: the PDF page index cannot be used as an address.

Run: python3 analysis/record_lane241.py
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
        id="K-EXT-12",
        text="The PDF page index is not an address for a book page: identity has to be "
             "established by content each time. PDF page 67 is the code table (community 66.jpg), "
             "but PDF 58 is not the long rune page the label 57.jpg describes and PDF 34 is not "
             "the magic-square page, so no constant offset relates the two numbering schemes",
        detail="This closes a route before anyone spends a session on it. The obvious plan for the "
               "86 doublets is to render the page a doublet sits on and look at whether the glyph "
               "is drawn once or twice -- but that needs the address, and the address does not "
               "exist yet. Line-count heuristics do not rescue it either: at 200 dpi a dense rune "
               "page collapses into one dark band under any threshold that keeps the glyph "
               "strokes, so the printed line structure has to be segmented properly rather than "
               "inferred. The way forward is a content-based index (segmentation plus glyph "
               "counting, or the page index of a project that already does image work), not "
               "arithmetic on the file name.",
        epistemic="bounded",
        evidence="analysis/lane_241.json",
        evidence2="analysis/pageimg/chk034.png",
        section="0. Recorded by experiments",
        lane="241")

    rec("experiment",
        id="EXP-241-INDEX",
        question="Can a doublet be addressed on the page masters, i.e. does the PDF index map to "
                 "the community page labels?",
        method="map the 86 doublets back to (page, transcribed line, column) from the corpus "
               "markdown; render candidate PDF pages with PyMuPDF at 110-400 dpi and compare their "
               "content with what the label claims; count text bands as a fallback index",
        result="the doublet addressing works fine inside the transcription (149 in the raw markdown "
               "over 15 570 runes, 18 of them on the 57.jpg section), but the page identity does "
               "not: PDF 67 is confirmed as community 66.jpg, while PDF 58 is a short-line page "
               "with a decorative initial and PDF 34 is a plain 12-line rune page with no numeral "
               "grid. Band counting collapses a dense rune page into a single band at 200 dpi, so "
               "it cannot serve as an index",
        verdict="negative",
        artifact="analysis/lane_241.json",
        artifact2="analysis/pageimg/p058_top.png",
        lane="241")

    print("\nlane 241 recorded")


if __name__ == "__main__":
    main()
