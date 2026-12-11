#!/usr/bin/env python3
"""Record the external state of the art into the ledger (2026-12-11 fetch).

Everything here rests on data/sources/EXTERNAL-pnotisdev-2026-12-11.md, which quotes the
source rather than paraphrasing it, so a later reader can re-check the fetch.

Run: python3 analysis/record_external_state.py
"""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CLI = [sys.executable, os.path.join(HERE, "map_ledger.py")]
EXT = "data/sources/EXTERNAL-pnotisdev-2026-12-11.md"


def run(args):
    r = subprocess.run(CLI + args, capture_output=True, text=True, cwd=LP)
    if r.returncode:
        print("FAILED:", " ".join(args))
        print(r.stdout, r.stderr)
        raise SystemExit(1)
    print(r.stdout.strip())


def claim(**kw):
    args = ["claim", "--id", kw.pop("id"), "--text", kw.pop("text")]
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    run(args)


def main():
    claim(
        id="K-EXT-07",
        text="A parallel public campaign already holds the anti-repeat finding, already "
             "screens keystreams under both anti-repeat models, and has 0 candidates",
        detail="`pnotisdev/cicada3301`, STATUS.md generated from docs/registry.toml, updated "
               "2026-10-21: 56 families excluded, 33 partly, 3 untestable at LP2's effect "
               "size, 8 open, 23 phenomena observed, and 'Candidates that survived "
               "whole-section verification: 0'. It states its own corpus as 'LP2 (sections "
               "0.7-0.15, 12,956 runes)', which is ours. Its skip model is the same 81% we "
               "measured as 80.7%, and its Rust `kscreen` engine is described as measuring "
               "'IoC under both anti-repeat models'. Consequence for us: K-STAT-20 and "
               "K-EX-18 are independent re-derivations of a known effect, not discoveries, "
               "and no lane of ours should spend more time establishing the suppression",
        epistemic="established",
        evidence=EXT,
        section="7. External artifacts and documents",
        lane="ext")

    claim(
        id="K-EXT-08",
        text="The only image-based test of the merge hypothesis does not support it, and its "
             "published count of 372 image doublets is an upper bound, not a measurement",
        detail="`work/doublet_audit.py` correlates adjacent glyph bitmaps on the page masters "
               "and calibrates on count-matched lines. Its result file has doublet "
               "similarities 0.844-1.000 (median 0.994) against a highest non-doublet of "
               "0.953, so the separation is not clean and the threshold that actually fires "
               "is the fallback percentile-1 value 0.860: 372 counts look-alike runes as "
               "well. The untabulated signal is in `extra_lines`: of 57 lines whose glyph "
               "count disagrees with the transcription, 47 have FEWER glyphs in the image "
               "and only 10 have MORE — a merged doubled rune requires MORE — and in those "
               "10 the highest adjacent similarity is 0.617-0.932 against 0.98-1.00 for a "
               "genuine doublet, so they carry no doublet signature at all. OCR "
               "under-segmentation confounds the majority direction, so merging is not "
               "refuted outright, but the cipher-side reading is the only one left standing",
        epistemic="established",
        evidence=EXT,
        section="1. Corpus and transcription",
        lane="ext")

    claim(
        id="K-EX-19",
        text="Under a skip-on-repeat mechanism every statistic computed on pointwise "
             "alignment loses its power, so a plain keystream sweep is uninformative about "
             "the key space, not evidence about it",
        detail="their measurement: a tableau/transition-table statistic that gives z 34-42 on "
               "a planted stream falls to z 1.2 once the 81% skip rule is applied. The mirror "
               "of it on the decoding side: with a skip-on-repeat cipher even the correct key "
               "admits two valid readings wherever k[j+1] - k[j] = c[i] - c[i-1], about 6-7% "
               "of positions on English, and a greedy reader without a language check loses "
               "sync after 21-125 runes. This is K-EX-18's desynchronisation seen from the "
               "other end. Practical consequence for the rig: negatives from decoders that "
               "assume pointwise c = p + k (the plain and drift screens) do not bound the "
               "key space while the skip rule is unmodelled; only the skip-aware instruments "
               "(keyskip, V-DELETE) carry information, and their observed silence is "
               "consistent with either a wrong key or a wrong model",
        epistemic="bounded",
        evidence=EXT,
        section="4. Classes excluded",
        lane="ext")

    run(["attach", "--id", "K-OPEN-14", "--evidence", EXT])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
