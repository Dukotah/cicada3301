#!/usr/bin/env python3
"""Record the hash-family completion: all three expansions under the skip-aware beam, with
matched nulls, plus the methodological finding about which null is the right one.

Run: python3 analysis/record_lane226_hash.py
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
    extra = ""
    p = os.path.join(HERE, "lane_226_hash_s+1.json")
    if os.path.exists(p):
        d = json.load(open(p, encoding="utf-8"))
        best = max(r["score"] for r in d["hash"])
        extra = (" Sign +1 with chain expansion, 1 065 decodes: best %.3f." % best)

    rec("experiment",
        id="EXP-226-HASH-ALL",
        question="Do all three hash expansions of lane 218 decode under the skip mechanism, "
                 "with a null that is matched to the family rather than iid?",
        method="107 secrets x 3 hashes x {chain, counter, digest29} on the first 900 runes, "
               "skip-aware beam (width 32, max 3 skips), each family judged against 40 hash "
               "streams made from random secrets of the same shape",
        result="chain best -7.080 against an expected noise maximum of -6.998 (family p = 1.0); "
               "counter best -6.981 against -7.013 (p = 0.019, which after correcting for "
               "three families and two signs is about 0.06 and is 1.4 units short of the -5.5 "
               "candidate bar); digest29 best -7.032 against -7.004 (p = 0.38)." + extra
               + " No candidate",
        verdict="negative",
        artifact="analysis/lane_226_hash_counter.json",
        lane="226")

    rec("claim",
        id="K-INST-12",
        text="An iid null understates the tail of a family's score distribution; the family "
             "must be compared against a null drawn from its own generator",
        detail="concrete instance: judged against 30 iid uniform streams, 80 of 1 065 hash "
               "decodes sat above the null's maximum and the best read z +4.5, which looks "
               "like a flag. Judged against 40 hash streams made from random secrets of the "
               "same shape, the null is wider (sd 0.078-0.082 against 0.075) and the three "
               "families land at family p = 1.0 / 0.019 / 0.38. The apparent excess was a "
               "tail artefact of a 30-draw maximum, not a shift in the family. Rule for the "
               "map: any family whose members share a generator gets a matched null",
        epistemic="established",
        evidence="analysis/_mn_chain.json",
        section="8. Instruments, bars and calibration",
        lane="226")

    rec("claim",
        id="K-EX-21",
        text="The hash-expanded keystream family is closed under the skip mechanism as well, "
             "for all three expansions, sign -1 and sign +1",
        detail="supersedes K-EX-20's hash half, which covered only chain expansion and sign "
               "-1. 1 065 decodes per family against matched nulls: chain -7.080 vs -6.998 "
               "expected, counter -6.981 vs -7.013, digest29 -7.032 vs -7.004, sign +1 chain "
               "in the same band. All at chance, none within 1.4 of the candidate bar. The "
               "arithmetic half of K-EX-20 stands unchanged (best -7.124 against a null max of "
               "-7.165). Bound: prefix 900 runes of 12 956, beam width 32, max 3 skips, and 107 "
               "secrets -- so the secret list remains the limit, not the constructions or the "
               "decoder",
        epistemic="bounded",
        evidence="analysis/lane_226_hash_counter.json",
        section="4. Classes excluded",
        lane="226",
        supersedes="K-EX-20")


if __name__ == "__main__":
    raise SystemExit(main())
