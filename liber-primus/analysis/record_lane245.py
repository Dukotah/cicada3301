#!/usr/bin/env python3
"""Record lane 245: the page index exists, and it is the identity.

Run: python3 analysis/record_lane245.py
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
        id="K-EXT-13",
        text="The page index exists and it is the identity: page p of the masters is (p-1).jpg of the "
             "community archive, so PDF 67 is 66.jpg, PDF 17 is 16.jpg, PDF 58 is 57.jpg, and no offset "
             "or reordering is involved outside the front matter",
        detail="Built by content: the 75 published page images of the Liber Primus were fetched and "
               "matched to the 75 renders by normalised 48x48 signature and a Hungarian assignment. 68 of "
               "75 pages fall on the identity with a positive margin over the runner-up; all seven "
               "exceptions are PDF pages 2-9, the front matter, where 01-05 and 07-08 are near-duplicate "
               "ceremonial pages, and there the map is a permutation of that block rather than a lost "
               "page. Two anchors are decided by structure instead of similarity: PDF 58 reproduces the "
               "band-height ratios of 57.jpg (1 : 0.140 : 0.230 against 1 : 0.136 : 0.228) while 59.jpg "
               "gives 1 : 11.8 : 5.8, and PDF 67 reproduces the six-band ratio vector of 66.jpg "
               "(0.094, 1, 0.061, 0.134, 0.247, 0.059 against 0.090, 1, 0.061, 0.131, 0.245, 0.055). "
               "This is the index K-OPEN-06, K-OPEN-11 and K-OPEN-14 were waiting for: a transcribed "
               "position now has a page to be read on.",
        epistemic="established",
        evidence="analysis/lane_245_pageindex.json",
        evidence2="analysis/lane_245c_structure.py",
        section="0. Recorded by experiments",
        lane="245")

    rec("experiment",
        id="EXP-245-INDEX",
        question="Which PDF page is which community page label?",
        method="download the 75 page images of scream314/cicada3301 assets/2014/liber-primus-complete, "
               "render the same 75 pages from the project PDF at 110 dpi, normalise both to a 48x48 "
               "zero-mean unit-variance signature, solve the assignment with scipy's Hungarian method, "
               "then check the contested pages against band-height signatures",
        result="68 of 75 assignments are the identity, with similarity 0.89-0.995 and a positive margin "
               "over the runner-up that exceeds 0.12 for every page outside the front matter; the seven "
               "deviations are PDF 2-9 (front matter) and form a permutation of that block. Structure "
               "confirms the identity on two anchors: PDF 58 = 57.jpg and PDF 67 = 66.jpg",
        verdict="pass",
        artifact="analysis/lane_245_pageindex.json",
        artifact2="analysis/lane_245_pageindex.py",
        lane="245")

    rec("experiment",
        id="EXP-244-FINGERPRINT",
        question="Can the page index be built from line geometry alone, without the community images?",
        method="detect printed line bands on each master (row projection, relative ink floor, split of "
               "merged bands by height), measure each line's horizontal ink extent, and fit the vector "
               "against every corpus segment's rune-per-line vector under one scale factor",
        result="no: the prose pages are justified to a fixed measure, so every full line measures "
               "665-695 px and the vectors differ only in their last entry. 12-line pages are then "
               "indistinguishable (residuals cluster at 0.023-0.033 for several segments). The route was "
               "abandoned for the image match of EXP-245-INDEX; the diagnostic is kept because the band "
               "detector it produced does work (12 bands of height ~70 on PDF 34/57) and is what the "
               "structural anchors of K-EXT-13 use",
        verdict="negative",
        artifact="analysis/lane_244_pageindex.py",
        artifact2="analysis/lane_245c_structure.py",
        lane="244")

    try:
        run(["promote", "--id", "K-EXT-12", "--to", "superseded",             "--reason",
             "Refuted by lane 245. K-EXT-12 concluded 'no constant offset' from two pages that did not "
             "match what its labels were expected to show: it compared PDF 34 against 16.jpg, which the "
             "identity mapping never claims, and read PDF 58 as a short-line page while 57.jpg is a dense "
             "band-ratio twin of it (1 : 0.140 : 0.230 against 1 : 0.136 : 0.228). The mapping is the "
             "identity outside the front matter; see K-EXT-13.",
             "--evidence", "analysis/lane_245_pageindex.json"])
    except SystemExit:
        print("promote failed")

    print("\nlane 245 recorded")


if __name__ == "__main__":
    main()
