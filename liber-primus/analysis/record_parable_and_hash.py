#!/usr/bin/env python3
"""Record lane 227 (the Parable arithmetic verified) and the finished hash-family sweep.

Run: python3 analysis/record_parable_and_hash.py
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


def rec(kind, **kw):
    args = [kind, "--id", kw.pop("id")]
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    run(args)


def main():
    # ---------------------------------------------------------------- the Parable
    rec("experiment",
        id="EXP-227-PARABLE",
        question="Do the three sentences of the PARABLE really sum to 1259 / 1031 / 1229 "
                 "under Gematria Primus, and is 1,595,277,641 what their product is?",
        method="the parable from our own transcription; the three sentences cut from the "
               "known English; per-rune prime valuation from lp.gematria; the product and the "
               "primality of its reversal with the project's deterministic Miller-Rabin; plus "
               "an exhaustive 3-way contiguous split over four valuations as a control that "
               "the match is not one lucky cut",
        result="the sentences read 1259, 1031 and 1229 exactly, once the heading PARABLE is "
               "excluded (it is seven runes worth 449, and 3968 - 449 = 3519 = the sum of the "
               "three). Product 1,595,277,641 confirmed; it is composite by construction; its "
               "reversal 1,467,725,951 is prime. The exhaustive search finds 0 matches over 4 "
               "valuations, i.e. the correspondence needs the sentence reading and the "
               "exclusion of the heading, and is then exact",
        verdict="pass",
        artifact="analysis/lane_227_parable.py",
        lane="227")

    rec("claim",
        id="K-STR-11",
        text="The Parable arithmetic is verified from our own corpus: 1259 + 1031 + 1229 are "
             "the three sentence sums, their product is 1,595,277,641, and its reversal is "
             "prime",
        detail="the three sentences of the PARABLE sum under the Gematria prime valuation to "
               "1259 (LIKE THE INSTAR TUNNELING TO THE SURFACE), 1031 (WE MUST SHED OUR OWN "
               "CIRCUMFERENCES) and 1229 (FIND THE DIVINITY WITHIN AND EMERGE). Two traps sit "
               "in the derivation and both are load-bearing: the heading PARABLE is not part "
               "of any sentence and is worth exactly 449, which is the whole difference "
               "between the page total 3968 and the target 3519; and CIRCUMFERENCES is "
               "thirteen runes, so a twelve-rune cut moves a 53-valued S into the last "
               "sentence and gives 978/1282. With both fixed the match is exact. The product "
               "is composite by construction (it is the product of three primes), so the "
               "sacred-prime reading can only attach to the reversal 1,467,725,951, which is "
               "prime, or to the three sums individually, which are all prime",
        epistemic="established",
        evidence="analysis/lane_227.json",
        section="6. The Parable",
        lane="227",
        supersedes="K-STR-05")

    # ------------------------------------------------------- the hash family, finished
    p = os.path.join(HERE, "lane_226_hash_s+1.json")
    sign1 = ""
    if os.path.exists(p):
        d = json.load(open(p, encoding="utf-8"))
        best = max(r["score"] for r in d["hash"])
        sign1 = " sign +1 chain: best %.3f." % best

    rec("experiment",
        id="EXP-226-HASH-ALL",
        question="Do all three hash expansions decode under the skip mechanism, judged against "
                 "a null matched to the family?",
        method="107 secrets x 3 hashes x {chain, counter, digest29} on the first 900 runes with "
               "the skip-aware beam (width 32, max 3 skips); each family judged against 40 "
               "hash streams built from random secrets of the same shape",
        result="chain -7.080 vs an expected noise maximum of -6.998 (family p = 1.0); counter "
               "-6.981 vs -7.013 (p = 0.019, about 0.06 after correcting for three families "
               "and two signs, and 1.4 units short of the -5.5 candidate bar); digest29 -7.032 "
               "vs -7.004 (p = 0.38)." + sign1 + " No candidate",
        verdict="negative",
        artifact="analysis/lane_226_hash_counter.json",
        lane="226")

    rec("claim",
        id="K-INST-12",
        text="An iid null understates the tail of a family's score distribution; a family must "
             "be judged against a null drawn from its own generator",
        detail="judged against 30 iid uniform streams, 80 of 1 065 hash decodes sat above the "
               "null maximum and the best read z +4.5, which looks like a flag. Judged against "
               "40 hash streams from random secrets of the same shape the null is wider (sd "
               "0.078-0.082 against 0.075) and the same three families land at family p = 1.0 "
               "/ 0.019 / 0.38. The apparent excess was the tail of a 30-draw maximum, not a "
               "shift in the family. Rule: any family whose members share a generator gets a "
               "matched null, and a 30-draw maximum is not a tail estimate",
        epistemic="established",
        evidence="analysis/_mn_chain.json",
        section="8. Instruments, bars and calibration",
        lane="226")

    rec("claim",
        id="K-EX-21",
        text="The hash-expanded keystream family is closed under the skip mechanism for all "
             "three expansions and both signs",
        detail="supersedes the hash half of K-EX-20, which covered chain expansion at sign -1 "
               "only. 1 065 decodes per family against matched nulls: chain -7.080 vs -6.998 "
               "expected, counter -6.981 vs -7.013, digest29 -7.032 vs -7.004, sign +1 chain in "
               "the same band. All at chance and none within 1.4 of the candidate bar. K-EX-20's "
               "arithmetic half stands (best -7.124 against a null max of -7.165). Bound: prefix "
               "900 of 12 956 runes, beam width 32, max 3 skips, 107 secrets -- so the secret "
               "list, not the construction or the decoder, is what limits this",
        epistemic="bounded",
        evidence="analysis/lane_226_hash_counter.json",
        section="4. Classes excluded",
        lane="226",
        supersedes="K-EX-20")


if __name__ == "__main__":
    raise SystemExit(main())
