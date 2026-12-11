#!/usr/bin/env python3
"""Adjudicate the seven community claims (K-AUD-*) against what we have measured.

These are not our claims: they are statements in circulation that the project quoted and then
left in the ledger as `unverified`. A content audit is the only thing that can settle them --
provenance cannot, because a located number says nothing about whether the claim is true -- and
each one is now decidable against a specific measurement of ours.

The order matters in only one place: K-AUD-01 is a case where the folklore was *more* right than
our own record. The community said 86 doublets and we had written 89; the 89 was the Y-deletion
artefact (K-STAT-24) and 86 is right. That is worth recording as such, because the habit of
treating community numbers as suspect is not free.

Run: python3 analysis/audit_community.py [--dry-run]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CLI = [sys.executable, os.path.join(HERE, "map_ledger.py")]
EV = "analysis/audit_pass2.json"

VERDICTS = [
    ("K-AUD-01", "established",
     "confirmed, and the folklore was right where we were wrong: the count is 86 in 12 901 "
     "pairs (K-STAT-24) and both transcriptions carry the same stream (K-COR-24). Our recorded "
     "89 was the Y-deletion artefact, so the community number should have been trusted over "
     "the local one",
     EV),
    ("K-AUD-02", "bounded",
     "true only in the narrow reading. As a *direct* keystream every plaintext-independent "
     "source is excluded by mechanism (K-EX-18): P(c_i = c_i+1) is exactly 1/29 for any of them "
     "and the book reads 1/150. As a *coverage* statement it is false: glibc gen 0 (K-GEN-01), "
     "PHP (K-GEN-03/04), CPython (K-GEN-05), TeX (K-GEN-06) and the hash expansions under the "
     "skip-aware beam (K-EX-21) are swept, but glibc's other state conventions (K-GEN-02) and "
     "upstream's 25-cell queue (K-GEN-08) are not",
     EV),
    ("K-AUD-03", "established",
     "true as a statement about multiplicity, and it is the reason the bars must grow with the "
     "corpus: the maximum of wrong-key scores rises with the number of offsets tried, so a fixed "
     "bar is not a test. It is *not* an exclusion of the running-key class; that class is closed "
     "by mechanism instead (K-EX-12, >= 23 sigma against any human-language keytext)",
     EV),
    ("K-AUD-04", "established",
     "the rate and the suppression are confirmed and now characterised: 86 in 12 901 (K-STAT-24), "
     "homogeneous across word lengths (K-STAT-25), and agnostic to both position and symbol "
     "(K-STAT-23). Two corrections to the version in circulation: the suppression is global, not "
     "word-internal (K-STAT-05 was superseded by K-STAT-13), and the alternative explanation -- a "
     "transcription that merged doubled runes -- gets no support from the only image-based test "
     "(K-EXT-08). That 'designed' is an inference remains true; the mechanism is K-OPEN-14",
     EV),
    ("K-AUD-05", "superseded",
     "withdrawn as unfalsifiable rather than refuted. It makes no prediction that could fail, and "
     "the thing it assumes is absent: an ML search needs structure to optimise, and the OTP bound "
     "(K-EX-01) together with the flat monogram and flat bigrams (K-STAT-15, K-STAT-20's "
     "off-diagonal, K-STAT-23) leaves nothing at first or second order. The published attempts "
     "need a known cipher family or a known language pair, neither of which is on offer here",
     EV),
    ("K-AUD-06", "bounded",
     "split verdict. The code table is *not* obviously arbitrary: its first field is "
     "60/58/65/56/17, chi-square 29.4 on 4 df, p about 6e-6, which is hard to get from a "
     "decorative list (K-COR-23). The 5 x 5 square on page 16 remains unmeasured by us, so "
     "'decorative' is unsupported for the table and undecided for the square; both stay under "
     "K-OPEN-07",
     EV),
    ("K-AUD-07", "superseded",
     "the premise fails twice over: `SOLVED-PAGES.json` exists neither in data/ nor in analysis/, "
     "and the transcriptions contain no solved page at all, so plaintext cannot be paired with "
     "ciphertext from them (K-COR-11). The pairing is done from the annotated corpus instead, "
     "which is what tests/validate.py does when it re-derives the five known solves",
     "tests/validate.py"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    for cid, to, reason, ev in VERDICTS:
        print("%-10s -> %-11s %s" % (cid, to, reason[:110] + ("..." if len(reason) > 110 else "")))
        if args.dry_run:
            continue
        cmd = CLI + ["promote", "--id", cid, "--to", to, "--reason", reason,
                     "--evidence", ev]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=LP)
        if r.returncode:
            print(r.stdout, r.stderr)
            raise SystemExit(1)
    print("\n%d community claims adjudicated" % len(VERDICTS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
