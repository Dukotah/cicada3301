#!/usr/bin/env python3
"""Record lanes 219-223 and the T7 correction into the map ledger.

This is the reproducible form of the map update: every claim added here names the
artifact it rests on, and the CLI computes the sha256 pins, so `map_ledger.py check`
can later tell us whether the artifact drifted after the claim was made.

Run: python3 analysis/lane_219_223_record.py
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


def claim(**kw):
    args = ["claim", "--id", kw.pop("id"), "--text", kw.pop("text")]
    for key, val in kw.items():
        if val:
            args += ["--" + key.replace("_", "-"), val]
    run(args)


def experiment(**kw):
    args = ["experiment", "--id", kw.pop("id")]
    for key, val in kw.items():
        if val:
            args += ["--" + key.replace("_", "-"), val]
    run(args)


def main():
    # ---------------------------------------------------------------- experiments
    experiment(
        id="EXP-219-DOUBLETS",
        question="Does LP2 repeat a rune next to itself as often as an iid stream must?",
        method="census of adjacent-equal pairs over the 55 enciphered slots, against a "
               "uniform null and a within-page permutation null, at the corpus length; "
               "the same census on the solved pages of the same book as the control",
        result="86 doublets in 12 901 pairs; uniform null 446.3 +- 20.8 (z -17.32), "
               "permutation null 446.9 +- 20.6 (z -17.53); 41 of 55 pages below -2 sigma, "
               "none above +2; per-page counts fit Poisson(1.56) with max 5, so the "
               "suppression is homogeneous and not a mixture of page types; solved pages "
               "49 vs 61.9 expected (z -1.65) show nothing",
        verdict="pass",
        artifact="analysis/lane_219_doublets.py",
        lane="219")

    experiment(
        id="EXP-220-ABA",
        question="Were the missing doublets neutralised by inserting a symbol between them?",
        method="census of ABA pictures (positions whose two neighbours are equal) against "
               "the same uniform null; insertion turns one AA into one ABA, so it must "
               "show up as an excess of about +360",
        result="441 ABA pictures against 446.7 expected, z -0.25. No compensating excess, "
               "so the repeats were not broken by insertion",
        verdict="fail",
        artifact="analysis/lane_220_aba.py",
        lane="220")

    experiment(
        id="EXP-221-TRANSITIONS",
        question="Is the whole 29x29 off-diagonal block flat, and does the collision get "
                 "resolved by a fixed increment?",
        method="adjacent-pair count matrix per page; chi-square of the off-diagonal block "
               "against 'uniform off-diagonal'; the largest single off-diagonal cell "
               "against its expectation; row-normalised successor diversity",
        result="off-diagonal chi2/df 1.60 with rms residual 1.24 and 32 of 841 cells above "
               "3 sigma; the strongest cell carries 29 against 15.3 expected (z +3.33), so "
               "'on collision step to the next symbol' is refuted by a factor of ten; "
               "successor diversity 0.9933 +- 0.0038 across all 29 symbols. Solved pages "
               "for comparison: chi2/df 4.01, i.e. their short-key structure is visible and "
               "LP2's is not",
        verdict="pass",
        artifact="analysis/lane_221_transitions.py",
        lane="221")

    experiment(
        id="EXP-222-CHAIN",
        question="Is the block a chain/differential cipher, where the first difference is "
                 "the plaintext?",
        method="first and second differences of the enciphered stream, both signs; "
               "monogram IoC and quadgram score of each; the plaintext frequency the "
               "doublet rate would demand under the chain model",
        result="first difference IoC x 29 = 1.0266 (a language needs ~1.7), score -7.463 = "
               "noise; the model also requires freq(rune F) = 0.0067 in the plaintext "
               "against 0.022 for English, i.e. ~12 sigma. Chain class refuted",
        verdict="negative",
        artifact="analysis/lane_222_chain.py",
        lane="222")

    experiment(
        id="EXP-223-BOUNDARY",
        question="Is the no-repeat rule lexical, i.e. does it apply inside words only?",
        method="doublet census split into within-word and across-boundary pairs under rule A "
               "segmentation, each against its own binomial 1/29",
        result="within-word 64 of 10 179 (z -15.59, lexical model demands 0), across-boundary "
               "22 of 2 722 (z -7.55, lexical model demands 93.9). Both halves are "
               "suppressed, so the rule is global and not lexical",
        verdict="fail",
        artifact="analysis/lane_223_boundary.py",
        lane="223")

    # -------------------------------------------------------------------- claims
    claim(
        id="K-STAT-20",
        text="The LP2 block suppresses an adjacent repeated rune by a factor of 5.2: 86 "
             "doublets in 12 901 adjacent pairs where any independent stream gives 446",
        detail="uniform null 446.3 +- 20.8 (z -17.32) and within-page permutation null "
               "446.9 +- 20.6 (z -17.53), so it is not a frequency artefact; 41 of 55 pages "
               "individually below -2 sigma and none above +2; per-page counts fit "
               "Poisson(1.56) with a maximum of 5 and no second mode, so it is one "
               "homogeneous mechanism and not a mixture of filtered and unfiltered pages; "
               "the solved pages of the same book give 49 against 61.9 expected (z -1.65), "
               "so the book's own cipher machinery does not do this and the effect is "
               "specific to the unsolved block",
        epistemic="established",
        evidence="analysis/lane_219.json",
        section="3. Statistics of the enciphered block",
        lane="219")

    claim(
        id="K-EX-18",
        text="Every keystream independent of the plaintext is excluded as the LP2 block's "
             "direct keystream: for c = p + k with any plaintext, P(c_i = c_i+1) is exactly "
             "1/29, and the book gives 1/150",
        detail="this closes by mechanism, not by search, the whole seed-sweep class at once "
               "-- glibc, MT19937, PHP, hash chains, primes, totient and the arithmetic "
               "families -- because no choice of seed inside those families can change the "
               "doublet rate. Two escape routes remain and they are not equivalent: (a) an "
               "output step that depends on the plaintext (a re-draw filter), which consumes "
               "the underlying stream and so desynchronises a fixed-seed scan after about 36 "
               "runes -- the expected first collision position -- meaning a straight scan "
               "can never show more than a few dozen correct runes and its silence is "
               "explained rather than unlucky; (b) a mechanism in which the ciphertext "
               "depends on its own previous symbol. Sweeps that keep the additive shape are "
               "therefore only meaningful if the filter turns out not to consume",
        epistemic="bounded",
        evidence="analysis/lane_219.json",
        section="3. Statistics of the enciphered block",
        lane="219")

    claim(
        id="K-COR-20",
        text="The suppressed pairs were not neutralised by insertion, by a fixed increment, "
             "or by a word-level rule",
        detail="insertion would have to turn each AA into an ABA, but ABA pictures stand at "
               "441 against 446.7 expected (z -0.25); 'on collision step to the next symbol' "
               "would pile about 360 into one transition and the largest cell carries 29 "
               "against 15.3; and the suppression is not lexical: within-word 64 of 10 179 "
               "(z -15.59) with a lexical rule demanding 0, across-boundary 22 of 2 722 "
               "(z -7.55) with the lexical rule demanding 93.9. What survives is a re-draw "
               "of the colliding symbol from the remaining 28",
        epistemic="established",
        evidence="analysis/lane_220.json",
        section="3. Statistics of the enciphered block",
        lane="220")

    claim(
        id="K-EX-17",
        text="The chain/differential class is refuted: the first difference of LP2 is not a "
             "language",
        detail="if c_i = c_i-1 + p_i then the first difference is the plaintext, so its "
               "monogram must look like a language; it measures IoC x 29 = 1.0266 against "
               "~1.7 needed, quadgram score -7.463 which is noise, and the second difference "
               "is flatter still (1.0026). The same model also fixes the doublet rate to the "
               "plaintext frequency of rune F, demanding 0.0067 against 0.022 for English "
               "(~12 sigma). Both signs and both orders are covered",
        epistemic="bounded",
        evidence="analysis/lane_222.json",
        section="4. Refuted",
        lane="222")

    claim(
        id="K-STAT-22",
        text="T7 is not an artefact of null choice: the p-values that retired it were read "
             "from the wrong column of the same artifact",
        detail="lane 195 reports three separate nulls -- uniform, uniform_W (definition W, "
               "the 60 within-word doublets) and encoder -- and the retiring numbers "
               "(0.126/0.487/0.745/...) are the uniform_W row. The statistic they were "
               "compared against is the S definition, ac1 = +0.380, whose p under the "
               "encoder null is 0.00398 and under the smooth-spline null 0.002 (df 3/6) to "
               "0.019 (df 12). So T7 stands at 2.2-3.5 sigma, not at p = 0.126, and the "
               "earlier 'T7 is dead' reading is withdrawn; the smooth-null caveat survives, "
               "because the amplitude needed to reach ac1 = 0.38 is forbidden by the gap "
               "counts (disp 145 +- 72 against 15.9 observed)",
        epistemic="established",
        evidence="analysis/lane_195_t7_ordering.json",
        section="3. Statistics of the enciphered block",
        lane="195",
        supersedes="K-STAT-18")

    claim(
        id="K-OPEN-14",
        text="What produces the 5.2x suppression of adjacent equal runes, and is it in the "
             "cipher or in the transcription?",
        detail="reopens K-OPEN-05, which K-STAT-18 had closed on a misread null. The census "
               "cannot separate a cipher-side re-draw from a transcription that merged a "
               "doubled glyph, because both produce the same count; the discriminating "
               "evidence is the page masters, where a doubled rune is either drawn or not. "
               "Prediction if it is transcription: the block is ~360 runes longer than the "
               "transcription and every decoder built on it is misaligned at those points. "
               "Prediction if it is the cipher: a retry step that consumes the stream, which "
               "K-EX-18 turns into the central modelling problem",
        epistemic="open",
        evidence="analysis/lane_219.json",
        section="5. What is still alive",
        lane="219")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
