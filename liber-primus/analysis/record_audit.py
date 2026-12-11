#!/usr/bin/env python3
"""Record the audit pass: three stale numbers fixed, one claim confirmed with a corrected detail.

Run: python3 analysis/record_audit.py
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
        id="EXP-AUDIT-1",
        question="Do the claims the ledger still carries as unverified survive being "
                 "recomputed from the files we actually hold?",
        method="recompute 11 corpus-level claims from the transcription, both transcriptions "
               "and the code-table source; four segmentation variants for the token census; "
               "Miller-Rabin against trial division on the instrument",
        result="8 verified outright. Three needed action: the doublet count (89 quoted, 86 "
               "measured -- the Y-deletion artefact), the token census (2 945 tokens at mean "
               "4.460 does not reproduce under any of the four segmentations; rule A gives "
               "2 777 at 4.665), and the code table, where the discrepancy was in my own "
               "parser, not the claim (the second-symbol class is 0-9 A-Z a-x, so rows "
               "containing x were rejected). Miller-Rabin agreed with trial division on all "
               "199 998 values tested",
        verdict="pass",
        artifact="analysis/audit_unverified.py",
        lane="audit")

    rec("claim",
        id="K-STAT-24",
        text="The doublet count is 86 in 12 901 adjacent pairs (0.6666 %), and the 89 that "
             "circulated here was an artefact",
        detail="recomputed from the corpus at the current alphabet: 86 doublets over 12 901 "
               "in-pair positions; the additive control reads 3.3732 % against the quoted "
               "3.464 %. The 89 came from a hand-written rune literal that dropped Y, which is "
               "K-INST-11's failure mode; K-STAT-13 had already corrected the count to 86 while "
               "K-STAT-02 still carried 89. The corrected rate also changes nothing downstream: "
               "K-STAT-20, K-COR-20 and K-STAT-23 all rest on the measured 86",
        epistemic="established",
        evidence="analysis/audit_unverified.json",
        section="2. Statistics of the ciphertext",
        lane="audit",
        supersedes="K-STAT-02")

    rec("claim",
        id="K-COR-22",
        text="The token census is 2 777 tokens at 4.665 runes per word, and the widely quoted "
             "2 945 / 4.460 does not reproduce under any segmentation we hold",
        detail="four variants on the enciphered block: rule A per slot 2 777 tokens / 4.665; "
               "rule A over the whole file 2 764 / 4.753; rule A with the single-rune merge "
               "2 777 / 4.665; every line independent 3 316 / 3.907; and the relikd "
               "transcription under rule A 2 913 / 4.509. None is 2 945 / 4.460, and neither "
               "is the 3 066 that K-STAT-11 quotes, so the two numbers in circulation are "
               "from different corpus states and are mutually inconsistent as well. The "
               "conclusions they supported survive: single-rune tokens are 89 of 2 777 = "
               "3.205 % under rule A, still inside the English band of 2.52-3.22 %, so there "
               "is no null-rune population; and 4.665 remains longer than KJV 3.794, so length "
               "is still not evidence of a non-English register",
        epistemic="established",
        evidence="analysis/audit_unverified.json",
        section="1. Corpus and transcription",
        lane="audit",
        supersedes="K-COR-15")

    rec("claim",
        id="K-COR-23",
        text="The 256-entry code table is confirmed verbatim, and its first field is not "
             "uniform: 0 appears 60 times, 1 58, 2 65, 3 56, and 4 only 17",
        detail="32 rows x 8 columns = 256 entries, 161 distinct, in the relikd transcription. "
               "The second symbol comes from a 60-value class, 0-9 A-Z a-x, of which 59 occur: "
               "f is absent throughout, so the earlier note that said 'a-w without f' had the "
               "range wrong in one direction and right in the other. The first field is the "
               "new part: counts 60/58/65/56/17 against 51.2 each is chi-square 29.4 on 4 df, "
               "p about 6e-6, driven entirely by the digit 4 being used at a third of the "
               "expected rate. Since 4 x 64 = 256, a four-group reading with 4 as an overflow "
               "marker is tempting but the group totals 60/58/65/56 do not fill 64 each, so it "
               "stays a question for K-OPEN-07 rather than a conclusion",
        epistemic="established",
        evidence="analysis/audit_unverified.json",
        section="1. Corpus and transcription",
        lane="audit")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
