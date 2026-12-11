#!/usr/bin/env python3
"""Record lane 250-251: what the printed-pair detector really found.

Run: python3 analysis/record_lane250.py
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
        id="K-COR-32",
        text="The printed-pair detector's false positives are word crossings, not split glyphs: every "
             "pair it fires on is two complete glyphs, but five of the ten sit 67-118 px apart, which is a "
             "word space whose marker dot was filtered out, so the last rune of one word and the same rune "
             "opening the next were counted as neighbours",
        detail="Rendered all ten hits as a montage and looked: both halves of every pair are full-height "
               "glyphs of the same width (33-54 px, heights 113-115 px at 300 dpi), so the 'one glyph cut "
               "in two' explanation that K-COR-31 raised is dead. The real error is the gap: a letter gap "
               "on these pages is 6-23 px and a word gap is 67-118 px, and the marker dot that separates "
               "words is filtered out with the small components. Re-counted with gap <= 30 px, the printed "
               "same-word pairs are 12 in 1 236 runes (0.97 %) against 4 in the transcription (0.32 %), and "
               "with the montage's slightly stricter filter 10, so the number is 10-17 depending on the gap "
               "rule and cannot be quoted to a decimal. What it does not change is K-COR-31's conclusion: "
               "0.97 % is still a third of the 3.45 % a random stream carries, so the book itself avoids "
               "repeats. What it does open is that the transcription may have lost part of the doubles, "
               "which needs an instrument whose count does not move with the gap threshold.",
        epistemic="established",
        evidence="analysis/lane_251_pairs_montage.py",
        evidence2="analysis/pageimg/pairs_10.png",
        section="0. Recorded by experiments",
        lane="251")

    rec("experiment",
        id="EXP-250-GLYPHREAD",
        question="Can a page be read glyph by glyph from the masters, without OCR and without the "
                 "transcription?",
        method="greedy clustering of every glyph component on label 45.jpg by normalised bitmap "
               "correlation (threshold 0.90), a montage of the resulting medoids, and a reading of the "
               "page as a sequence of cluster ids",
        result="the inventory itself is plausible - 27 clusters, sizes 20 down to 1, 276 components "
               "against 270 transcribed runes - but the reading is not yet a transcription: multi-stroke "
               "runes split into several components, and narrow full-height strokes (the stems of ᛁ) pass "
               "the small-width test that was meant for word markers, so the page yields 18 'markers' where "
               "the masters print 57. Both defects are in grouping, not in the correlation, which has a "
               "working sensitivity control",
        verdict="negative",
        artifact="analysis/lane_250_glyphs.py",
        artifact2="analysis/pageimg/clusters_45.png",
        lane="250")

    print("\nlanes 250-251 recorded")


if __name__ == "__main__":
    main()
