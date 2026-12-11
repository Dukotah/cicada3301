#!/usr/bin/env python3
"""Record audit pass 2 (K-COR-08/09, K-STAT-04, K-STAT-08).

Run: python3 analysis/record_audit2.py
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


def rec(kind, **kw):
    args = [kind, "--id", kw.pop("id")]
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    run(args)


def main():
    rec("experiment",
        id="EXP-AUDIT-2",
        question="Do the corpus-comparison and word-level claims survive recomputation?",
        method="the two transcriptions compared as rune streams with the relikd chunks ordered "
               "numerically; the doublet deficit recomputed per word-length bucket and tested "
               "for homogeneity against the pooled share (not against 1/29, which only "
               "re-states the deficit); repeated whole words against a within-word shuffle null",
        result="the transcriptions are identical rune for rune, so the '+232 tail' of the map "
               "is gone (delta +0). The deficit is uniform: per-bucket rates 0.24-0.89 % and a "
               "homogeneity chi-square of 4.4 on 10 df -- the first pass of this test used 1/29 "
               "as the reference and produced 235.5 on 10 df, which measured the deficit it was "
               "supposed to hold constant, not heterogeneity. Repeated words 260/175/20/0 "
               "against null means 267.9/184.3/17.0/0.5, so the null reading holds",
        verdict="pass",
        artifact="analysis/audit_pass2.py",
        lane="audit")

    rec("claim",
        id="K-COR-24",
        text="The two transcriptions coincide rune for rune, so the '+232 tail' discrepancy no "
             "longer exists and K-COR-08's page-range caveat is superseded by the stronger "
             "statement",
        detail="krisyotam 13 136 runes and relikd 13 136 runes, delta +0, streams identical, with "
               "the relikd chunks ordered by numeric first page (p0-2, p3-7, p8-14, p15-22, "
               "p23-26, p27-32, p33-39, p40-53, p54-55, p56, p57). K-COR-09 described a +232 "
               "difference; it is zero at the current files, so that record described an older "
               "state and its number should not be quoted. The only remaining freedom is "
               "separator placement, which is K-COR-13",
        epistemic="established",
        evidence="analysis/audit_pass2.json",
        section="1. Corpus and transcription",
        lane="audit",
        supersedes="K-COR-09")

    rec("claim",
        id="K-STAT-25",
        text="The doublet deficit is homogeneous across word lengths: per-bucket rates 0.24-0.89 "
             "%, homogeneity chi-square 4.4 on 10 df",
        detail="within-word pairs grouped by word length, doublets against the pooled share "
               "(0.00629) rather than against 1/29. Rates by length 2..12: 0.24, 0.69, 0.71, "
               "0.60, 0.41, 0.65, 0.85, 0.57, 0.54, 0.33, 0.89 %. The distinction matters "
               "methodologically: testing each bucket against 1/29 gives chi-square 235.5 on 10 "
               "df and would have been read as heterogeneity, but 1/29 is the very rate the "
               "filter removes, so that statistic measures the deficit instead of its "
               "constancy. The filter therefore has one strength at every word length, which "
               "fits K-STAT-23's global-coin reading and rules out a length-dependent rule",
        epistemic="established",
        evidence="analysis/audit_pass2.json",
        section="2. Statistics of the ciphertext",
        lane="audit",
        supersedes="K-STAT-04")

    rec("claim",
        id="K-STAT-26",
        text="Repeated whole words do not exceed a within-word shuffle null at any minimum "
             "length",
        detail="recomputed: 260 repeats at minlen 1, 175 at 2, 20 at 3 and 0 at 4, against null "
               "means 267.9 / 184.3 / 17.0 / 0.5 and 95th percentiles 284.1 / 201.1 / 27.0 / "
               "2.0, the null shuffling runes inside each word so lengths and the monogram are "
               "preserved. The map's older figures (488 / 197 / 16 / 0) differ because the "
               "segmentation behind them did; the conclusion is unchanged in both. A codebook "
               "or repeated-passage construction would have to beat these nulls, and does not",
        epistemic="established",
        evidence="analysis/audit_pass2.json",
        section="2. Statistics of the ciphertext",
        lane="audit",
        supersedes="K-STAT-08")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
