#!/usr/bin/env python3
"""Record lane 227/227b/228/228b: the magic square, the Hill class, and the separators.

Run: python3 analysis/record_lane228.py
"""
from __future__ import annotations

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
    import json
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
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    if extra:
        args += ["--evidence", extra]
    run(args)


def main():
    # ---- the transcription -------------------------------------------------------
    rec("claim",
        id="K-STR-12",
        text="The page-16 magic square is verified as printed: rows, columns and both "
             "diagonals all sum to 3301, the total 16 505 is 5 x 3301, the square is "
             "symmetric under 180-degree rotation, it holds 13 distinct values between 204 "
             "and 1311, and the 2025 community transcription of it is identical to the one "
             "the corpus markdown carries",
        detail="This is the first time the 25 integers were checked rather than quoted. The "
               "published square was the only obstacle to testing K-OPEN-07 at all, and the "
               "first transcription offered by a web search (a symmetric-looking grid of "
               "620/626/653/671/686/809 values) is fabricated: only three of its five rows "
               "sum to 3301, its columns give 3235 and 3433, and its diagonals 3403. The real "
               "square is asymmetric in row values and only pairs up under 180-degree "
               "rotation.",
        epistemic="established",
        evidence="analysis/lane_228_hill_square.py",
        section="0. Recorded by experiments",
        lane="228")

    # ---- the Hill class ----------------------------------------------------------
    rec("claim",
        id="K-EX-22",
        text="The block-linear (Hill) class is excluded at every key by the doublet census, "
             "and the page-16 square's matrix is not a Hill key for the block: on KJV-in-runes "
             "at the corpus length, 200 random invertible 5x5 matrices mod 29 produce 445.5 "
             "+- 28.2 doublets (min 367) against the measured 86, z = -12.8, and the square's "
             "matrix used as the key scores -7.4718 where random keys give -7.4955 +- 0.0159 "
             "with a max of -7.4590 over 200 draws",
        detail="Two independent measurements, one of which needs no key search. The doublet "
               "argument is structural: for a fixed matrix on non-overlapping 5-blocks every "
               "output symbol is a non-zero linear functional of the block, so P(repeat) is "
               "1/29 whatever the key and whatever the plaintext (the empirical ceiling, "
               "3.33 % for the readable baseline, is above 1/29 anyway). Hill is therefore the "
               "first class this project has excluded without running a decoder: the census "
               "alone does it. The direct decode confirms the same thing from the other side "
               "-- the square's matrix lands at the 6.5th percentile of random keys, and 13 of "
               "200 random keys beat it, which is what an ordinary key looks like.",
        epistemic="bounded",
        evidence="analysis/lane_228b_hill_doublets.py",
        evidence2="analysis/lane_228_hill_square.py",
        section="0. Recorded by experiments",
        lane="228")

    rec("experiment",
        id="EXP-228-DECODE",
        question="Is the page-16 magic square, reduced mod 29, the Hill key of the enciphered "
                 "block?",
        method="the 25 integers taken from the corpus page as the matrix, four orientation "
               "variants (M, M^T, M^-1, (M^T)^-1) at five block phases, each decode scored with "
               "the calibrated quadgram scorer; null = 200 random invertible 5x5 matrices "
               "mod 29, two orientations each, max taken",
        result="best square decode -7.4718 (M^T, phase 1) against a null of -7.4955 +- 0.0159, "
               "max -7.4590. KJV-in-runes scores -4.018 and iid noise -7.497, so the decode is "
               "noise and the null's own maximum beats it. 6.5 % of random keys do at least as "
               "well",
        verdict="negative",
        artifact="analysis/lane_228.json",
        lane="228")

    rec("experiment",
        id="EXP-228B-DOUBLETS",
        question="Can any fixed block-linear map produce the ciphertext's 86 doublets, i.e. is "
                 "Hill excluded without searching keys?",
        method="encipher KJV-in-runes (12 956 runes) with 200 random invertible matrices mod 29 "
               "in non-overlapping blocks of 5 and count adjacent-equal pairs; compare with the "
               "measured 86",
        result="mean 445.5, sd 28.2, min 367, max 515 over the 200 keys; the page-16 matrix "
               "itself gives 454. z = -12.8 for the observed 86; no key in 200 lands at or "
               "below 86",
        verdict="fail",
        artifact="analysis/lane_228b.json",
        lane="228")

    # ---- the separators ----------------------------------------------------------
    rec("claim",
        id="K-COR-25",
        text="The source transcription carries real word markers after all: "
             "data/krisyotam_runes.txt uses '-' for a word break (2 764 of them) and '%' for a "
             "page slot (56), and tokens read straight off those markers give 2 768 tokens, "
             "4.681 runes per token and 3.107 % single-rune tokens -- within 0.32 % of the "
             "rule-A reconstruction the map carried",
        detail="Every word-level claim in this project rests on a reconstruction, because the "
               "pipeline that built the censused stream strips '-' and rejoins words from line "
               "breaks. The markers were there, and they confirm the reconstruction: 9 tokens "
               "fewer, mean length 0.016 longer, single-rune share 0.098 points lower. The "
               "separator inventory is '-' 2 764, '/' 604, '.' 183, '&' 18, '$' 9, '7' 1, and "
               "the meaning of the last four is still unknown.",
        epistemic="established",
        evidence="analysis/lane_227b_word_tokens.py",
        section="0. Recorded by experiments",
        lane="227")

    rec("claim",
        id="K-STAT-27",
        text="With the word markers honoured, the doublet deficit is global: 22 of 2 716 "
             "word-break pairs (0.81 %) and 64 of 10 239 word-internal pairs (0.63 %) repeat, "
             "against 3.45 % for an independent stream, and the break relaxation is not "
             "significant (22 observed against 18.0 expected under the global rate, z = +1.06)",
        detail="This re-derives K-STAT-13 on separator-aware data instead of the '-'-stripped "
               "stream the earlier lanes censused, and it closes the question K-STAT-05 raised "
               "and K-STAT-13 answered: a purely lexical filter is not what is happening, in "
               "either reading of the stream.",
        epistemic="established",
        evidence="analysis/lane_227_positions.json",
        evidence2="analysis/lane_227_doublet_positions.py",
        section="0. Recorded by experiments",
        lane="227")

    print("\nLane 227/228 recorded.")


if __name__ == "__main__":
    main()
