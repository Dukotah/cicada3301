#!/usr/bin/env python3
"""Record lane 226: the arithmetic and hash families re-decoded under the skip mechanism.

Run: python3 analysis/record_lane226.py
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
        id="EXP-226-CONTROL",
        question="Under the measured skip mechanism, does the skip-aware beam still have the "
                 "power its negatives claim?",
        method="encipher a real English plaintext (KJV slice, eng_to_idx) with a candidate "
               "hash stream and the 0.807 soft filter; then decode the same ciphertext with "
               "the rigid decoder, with the skip-aware beam on the true stream, and with the "
               "skip-aware beam on a stream it was not made from",
        result="plaintext's own score -3.995; rigid -6.685 (sha256) and -6.879 (md5) = noise; "
               "skip-aware beam on the true stream -3.995, i.e. exact recovery; the same beam "
               "on a foreign stream -7.365 / -7.389. The instrument separates all three cases",
        verdict="pass",
        artifact="analysis/lane_226_skip_strict.py",
        lane="226")

    rec("experiment",
        id="EXP-226-ARITH",
        question="Do the arithmetic keystreams of lane 214 decode under the skip mechanism, "
                 "where the rigid decoder was blind?",
        method="16 generators x 2 signs over the first 1200 runes, skip-aware beam (width 40, "
               "max 3 skips), against 12 random streams of the same length",
        result="best -7.124 (tau(n), sign -1) against a null of -7.281 mean and -7.165 as the "
               "max of 12 draws. Noise, as at chance",
        verdict="negative",
        artifact="analysis/lane_226.json",
        lane="226")

    rec("experiment",
        id="EXP-226-HASH",
        question="Do the book-grounded hash streams of lane 218 decode under the skip "
                 "mechanism?",
        method="107 secrets x 3 hashes x chain expansion, first 900 runes, same beam, against "
               "30 random streams",
        result="1065 decodes, best -7.080 and second -7.090 (a tight cluster, the signature of "
               "a noise maximum); null mean -7.318 +- 0.075 with a max of -7.193 over 30 "
               "draws, so the expected maximum of 1065 draws is about -7.063 -- the observed "
               "best is at chance, and readable is -4.24",
        verdict="negative",
        artifact="analysis/lane_226_hash.json",
        lane="226")

    rec("claim",
        id="K-EX-20",
        text="The arithmetic and hash families are closed under the skip mechanism as well, so "
             "the soundness hole K-EX-19 opened for them is now patched",
        detail="lane 214 and lane 218 closed both families with decoders that assume 1:1 key "
               "alignment; the block refutes that assumption, and a rigid decode of a correctly "
               "enciphered page reads -6.69 to -6.88 where the skip-aware beam returns -3.995, "
               "so those nulls were unsound in principle. Re-decoded with the validated "
               "skip-aware beam: 16 arithmetic generators x 2 signs give best -7.124 against a "
               "null max of -7.165, and 1065 hash decodes (107 secrets x 3 hashes, chain "
               "expansion) give best -7.080 against an expected noise maximum of -7.063. Both "
               "at chance. Bound: the hash patch covers chain expansion, sign -1 and the first "
               "900 runes only, so counter and digest29 expansions at full length and sign +1 "
               "remain untested under this instrument -- lane 218's rigid nulls still stand "
               "for those, subject to the same objection",
        epistemic="bounded",
        evidence="analysis/lane_226_hash.json",
        section="4. Classes excluded",
        lane="226")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
