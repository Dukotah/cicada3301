#!/usr/bin/env python3
"""Record lane 254: an external lab's two within-word "laws", one refuted.

Run: python3 analysis/record_lane254.py

Written while WSL was unreachable, so nothing was recorded at the time; run it
when the distro answers again.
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
        id="K-STAT-32",
        text="The within-word lag-5 equality excess reported by another lab is an artefact of its null, "
             "not a law: on our transcription the observed rate at lag 2 is 3.45 %, exactly 1/29, and every "
             "lag from 2 to 12 sits between 3.4 % and 4.2 %",
        detail="RiskAverseTech/cicada-ioc (README section 0, paused 2026-11-01) states a lag-5 excess of "
               "102 against 71 expected as one of the book's three laws. Re-measured here: 82 equal pairs "
               "in 1 975 lag-5 pairs (4.15 %) against a within-word shuffle null of 56.0 +- 7.2, so "
               "z = +3.61 and it looks reproduced -- but scanning lags 2-12 gives a monotone decay, "
               "z +5.40, +4.45, +3.79, +3.61, -0.38, so the effect is strongest at lag 2 and dies at lag "
               "6, not a law at five. The null is the fault and the fault is circular: shuffling a word's "
               "own runes samples without replacement, so a word contributes a repeated pair only if it "
               "already contains a repeated rune, which is exactly what the book avoids; the null "
               "(2.57 % at lag 2) is therefore pulled below 1/29 (3.45 %) by the very deficit under "
               "study. Against 1/29 every lag agrees within noise.",
        epistemic="established",
        evidence="analysis/LANE-254-EXTERNAL-LAWS.md",
        evidence2="analysis/lane_254b_lagscan.py",
        section="0. Recorded by experiments",
        lane="254")

    rec("claim",
        id="K-STAT-33",
        text="The within-word lag-6 affine relation c = 24 - 2c' that another lab reports does not "
             "reproduce: 45 hits where the null gives 41.5 +- 6.1, z = +0.57, and the best of the 841 "
             "affine constants reaches 63 where the mean is 42.3, which is what the maximum of 841 draws "
             "gives by chance",
        detail="The other lab's second 'law' (77 against 44) is not in our data. The scan matters: "
               "choosing the best (a, b) after looking at all 29x29 of them and then reporting its "
               "significance is a maximum-of-a-family test, and the observed maximum (+3.2 sigma) is "
               "exactly what 841 correlated draws produce. So there is no affine echo at lag 6 to explain "
               "and nothing to build a decoder on.",
        epistemic="established",
        evidence="analysis/lane_254_word_lags.py",
        evidence2="analysis/LANE-254-EXTERNAL-LAWS.md",
        section="0. Recorded by experiments",
        lane="254")

    rec("experiment",
        id="EXP-254-LAGS",
        question="Do the two within-word lags another lab reports survive an independent measurement on our "
                 "transcription with the correct null?",
        method="count equal pairs at lags 2-12 inside words of data/krisyotam_runes.txt, compare with (a) "
               "a within-word shuffle null, which is what the other lab used, (b) the iid rate 1/29, and "
               "(c) a scan of all 841 affine constants at lag 6; a global-shuffle null preserving word "
               "lengths is written as lane_254c_null.py but was not run",
        result="lag 5 'reproduces' against the within-word null (82 against 56.0 +- 7.2, z +3.61) but the "
               "effect decays monotonically from lag 2 (z +5.40) and dies at lag 6 (-0.38), and the "
               "observed lag-2 rate is 3.45 % = 1/29, so the null is biased low by circularity: it can "
               "only produce repeats in words that already have them. The lag-6 affine relation does not "
               "reproduce (45 against 41.5 +- 6.1). Consequence: no position-dependence inside words, and "
               "the OTP-class reading is untouched",
        verdict="pass",
        artifact="analysis/lane_254_word_lags.py",
        artifact2="analysis/lane_254b_lagscan.py",
        lane="254")

    rec("claim",
        id="K-EXT-14",
        text="No public lab reports a solve of the unsolved pages as of 2026-12-11, and the four ledgers "
             "read here converge on the same fingerprint: uniform frequencies, the adjacent-repeat "
             "deficit, and a feedback cipher that avoids writing a rune twice",
        detail="Checked the web and four GitHub ledgers. Dukotah/cicada3301 is this project's own framing "
               "(12 956 runes, oracle, plant-and-recover, verdict OTP-class); Leo-Y-Zhang/"
               "LiberPrimusAnalysis (sessions of 6-7 September 2026) reaches the same fingerprint and the "
               "same conclusion that only a chain cipher reproduces it, which is our K-EX-18 family, "
               "already excluded as undecryptable; Pitchfork-and-Torch/liber-research reports eight "
               "families burned in 2026-08 and a list of transposition passes on onion page ranges, all "
               "NULL_ATTACK; RiskAverseTech/cicada-ioc paused 2026-11-01 with 84 sections and no plaintext. "
               "Nothing to import except the two laws checked in K-STAT-32/33.",
        epistemic="established",
        evidence="analysis/LANE-254-EXTERNAL-LAWS.md",
        section="0. Recorded by experiments",
        lane="254")

    print("\nlane 254 recorded")


if __name__ == "__main__":
    main()
