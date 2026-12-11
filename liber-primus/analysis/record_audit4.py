#!/usr/bin/env python3
"""Record audit pass 4 and lane 229: recomputed numbers, and the prime-sum illusion.

Run: python3 analysis/record_audit4.py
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
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    if extra:
        args += ["--evidence", extra]
    run(args)


def promote(cid, to, reason, evidence=None):
    args = ["promote", "--id", cid, "--to", to, "--reason", reason]
    if evidence:
        args += ["--evidence", evidence]
    run(args)


def main():
    # ---- the recomputations ------------------------------------------------------
    rec("claim",
        id="K-STAT-28",
        text="IoC x 29 of the enciphered block is 1.00203, recomputed from the corpus; the "
             "0.99987 the map carried is not reproducible and is retired",
        detail="The provenance audit had already flagged K-STAT-01 as located, not measured: "
               "0.99987 was found in a project document. Rebuilding it from "
               "data/krisyotam_runes.txt over the 55 enciphered slots gives 1.00203 on 12 956 "
               "runes, which is the figure the doublet work (K-EX-18, K-STAT-24) has been "
               "using all along. Nothing downstream moves, because nothing downstream used "
               "0.99987; the map now quotes the measured value.",
        epistemic="established",
        evidence="analysis/audit_pass4.json",
        section="0. Recorded by experiments",
        lane="audit4")

    rec("claim",
        id="K-STAT-29",
        text="Word-position statistics recomputed: the first rune of a word is not privileged "
             "(IoC x 29 = 1.0084 first vs 1.0026 interior, ratio 1.006 against the claimed "
             "1.003) and the first-versus-interior chi-square is 29.9 on 28 df, not the 58.0 "
             "the map quotes",
        detail="Both figures came out of the audit's own rebuild on the '-' marker "
               "tokenisation: 2 768 tokens, 2 768 first runes, 10 188 interior runes. The "
               "substantive conclusion is unchanged and is in fact stronger -- 29.9 on 28 df "
               "sits at p ~ 0.36, dead centre, so the first position carries nothing -- while "
               "the map's chi-square and its 'p = 0.100 against a 200-corpus null' cannot be "
               "reproduced from these files at all.",
        epistemic="established",
        evidence="analysis/audit_pass4.json",
        section="0. Recorded by experiments",
        lane="audit4")

    rec("claim",
        id="K-COR-26",
        text="The corpus census arithmetic is verified end to end: 57 slots, 13 136 runes, "
             "12 956 enciphered, slot 55 = 85 runes, slot 56 = 95 runes, and 12 956 + 85 + 95 "
             "= 13 136; the 256-entry code table is verified as 32 rows x 8 columns with 161 "
             "distinct entries, first symbols 0-4 and 59 distinct second symbols",
        detail="What remains unverified in K-COR-11 is only the affine word-validity scan "
               "(0.200 against a 0.538 control) and the substitution-invariant violation "
               "count, which need lane 201's run and are not recomputed here. The census the "
               "whole project indexes by -- and the code table's shape -- are now measured "
               "rather than located.",
        epistemic="established",
        evidence="analysis/audit_pass4.json",
        section="0. Recorded by experiments",
        lane="audit4")

    # ---- lane 229: the prime-sum illusion ---------------------------------------
    rec("claim",
        id="K-STR-13",
        text="There is no prime-sum habit at word scale: the within-block shuffle, which holds "
             "every word length and the monogram fixed, reproduces LP2's 619 prime-summing "
             "words with mean 615.0 +- 19.0 (z = +0.21), and the apparent excess over English "
             "(21.1 % against 15.7 % length-standardised) is the monogram-by-length "
             "interaction plus arithmetic, not design",
        detail="Prime sums of LP2 words came out at 619 of 2 928 = 21.1 % against 13.5 % raw "
               "and 15.7 % length-standardised for 9 531 English words transliterated into "
               "runes -- a +8.0 sigma gap that would have been the first arithmetic structure "
               "found in the enciphered block, and it dissolves under the shuffle. The "
               "mechanism is worth writing down because it will fool the next reader: every "
               "Gematria value is an odd prime, so a word of even length sums to an even "
               "number and cannot be prime unless one of its runes is ᚠ = 2. The per-length "
               "prime rates therefore alternate between roughly 0 % and 30-40 % in LP2 *and* "
               "in English, and any comparison that does not standardise by length measures "
               "the length distribution. The PARABLE reads 2 of 20 = 10 %, below both.",
        epistemic="established",
        evidence="analysis/lane_229.json",
        evidence2="analysis/lane_229_prime_words.py",
        section="0. Recorded by experiments",
        lane="229")

    # ---- promotions and retirements ---------------------------------------------
    promote("K-COR-01", "established",
            "recomputed: 57 slots in data/krisyotam_runes.txt",
            "analysis/audit_pass4.json")
    promote("K-COR-02", "established",
            "recomputed: 13 136 runes over all 57 slots",
            "analysis/audit_pass4.json")
    promote("K-COR-03", "established",
            "recomputed: 12 956 runes over the 55 enciphered slots",
            "analysis/audit_pass4.json")
    promote("K-COR-05", "established",
            "recomputed: slot 56 carries 95 runes and is the PARABLE, plaintext",
            "analysis/audit_pass4.json")
    promote("K-COR-14", "established",
            "recomputed: 32 rows x 8 columns = 256 cells, 161 distinct, firsts 0-4, "
            "59 distinct second symbols",
            "analysis/audit_pass4.json")
    promote("K-STAT-03", "established",
            "recomputed: the additive iid control reads 3.4532 % +- 0.1556 over 200 draws at "
            "the corpus length, so the quoted 3.464 % is inside one sd. K-STAT-24's 3.3732 % "
            "is a single draw, not the centre of the distribution",
            "analysis/audit_pass4.json")
    promote("K-STAT-06", "established",
            "recomputed: first-rune IoC x 29 = 1.0084 against 1.0026 interior, ratio 1.006",
            "analysis/audit_pass4.json")
    promote("K-STR-06", "established",
            "recomputed: 0 of 55 enciphered pages have every sentence sum prime, on 219 "
            "sentence sums of which 14.6 % are prime",
            "analysis/audit_pass4.json")
    promote("K-STAT-01", "superseded",
            "the recorded 0.99987 does not reproduce: the measured IoC x 29 is 1.00203 "
            "(K-STAT-28)", "analysis/audit_pass4.json")
    promote("K-STAT-07", "superseded",
            "the recorded chi-square 58.0 does not reproduce: measured 29.9 on 28 df, and the "
            "conclusion is stronger than claimed (K-STAT-29)", "analysis/audit_pass4.json")
    promote("K-STR-08", "superseded",
            "the conclusion holds but the quoted natural rates (15.0/11.3 %) do not reproduce "
            "(13.5-15.7 % here), and the excess is now explained as a length artefact "
            "(K-STR-13)", "analysis/lane_229.json")
    promote("K-COR-11", "superseded",
            "the census arithmetic is verified and the affine word-validity scan is not "
            "(K-COR-26)", "analysis/audit_pass4.json")
    promote("K-COR-13", "superseded",
            "the stream identity is established independently by K-COR-24 (delta +0 rune for "
            "rune)", "analysis/audit_pass4.json")
    promote("K-COR-10", "superseded",
            "superseded by K-STAT-24: the community's 86 is right and our 89 was the "
            "Y-deletion artefact", "analysis/audit_pass4.json")
    promote("K-COR-06", "superseded",
            "sentence punctuation is settled inside K-STR-06's recomputation, and the "
            "line-break reading is K-COR-12's", "analysis/audit_pass4.json")
    promote("K-COR-07", "superseded",
            "the census is K-COR-22/25's; these two figures split words at line breaks",
            "analysis/audit_pass4.json")

    print("\naudit pass 4 recorded")


if __name__ == "__main__":
    main()
