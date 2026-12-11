#!/usr/bin/env python3
"""Record audit pass 3: the scorer's calibration, the missing lexicon, and the unknowns.

Two findings change how the rig's numbers should be read:

  * the calibration holds -- KJV written in runes reads -4.018 and forty random streams of the
    same length read -7.497 +- 0.063 -- but the scorer is *not* a decryption test on its own:
    the ciphertext of page 05, a simple shift/atbash page, already scores -4.979, above the
    -4.24 "readable" bar. Any threshold in this project is meaningful only for a text whose
    letter structure was destroyed by the cipher, which is why the lanes compare score
    distributions instead of using the bar alone.
  * K-STAT-10 rests on a 16 785-word rune lexicon that is not in the repository. The claim
    cannot be rechecked by anyone, so it is now flagged rather than quoted.

Plus the four K-UNK-* records, which are questions rather than claims; they move to `open` with
a pointer to the claim that carries each one, so the register's work queue is accurate.

Run: python3 analysis/record_audit3.py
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
        id="EXP-AUDIT-3",
        question="Does the book-length scorer calibrate as claimed, and can the word-validity "
                 "claim be rechecked at all?",
        method="score_norm on KJV transliterated into runes; on forty random rune streams of the "
               "same length; on the ciphertext of the solved pages; and a glob for the lexicon "
               "K-STAT-10 names",
        result="calibration holds: KJV in runes -4.018, random streams -7.497 +- 0.063 (max "
               "-7.367). But the ciphertext of page 05 scores -4.979, above the -4.24 readable "
               "bar, because a shift/atbash page keeps the letter structure the quadgram model "
               "reads -- so the bar alone is not a decryption test. And no word lexicon exists "
               "anywhere in the tree, so K-STAT-10 cannot be rechecked",
        verdict="pass",
        artifact="analysis/calibrate_scorer.py",
        lane="audit")

    rec("claim",
        id="K-INST-13",
        text="The scorer's scale is -4.02 for English written in runes and -7.50 +- 0.06 for "
             "noise, and the readable bar is not a decryption test on its own",
        detail="measured: KJV transliterated into runes (1 986 runes) reads -4.018; forty random "
               "rune streams at the same length read -7.497 +- 0.063 with a maximum of -7.367. "
               "The caveat matters more than the numbers: the *ciphertext* of page 05, a simple "
               "shift/atbash page, already scores -4.979, i.e. above the -4.24 bar that this "
               "project quotes as 'readable', because such a cipher leaves the letter structure "
               "that the quadgram model reads. Every lane that uses a bar must therefore compare "
               "score distributions rather than trust the bar, which is what the better lanes "
               "already do",
        epistemic="established",
        evidence="analysis/calibrate_scorer.py",
        section="8. Instruments, bars and calibration",
        lane="audit")

    for cid, reason, ev in (
            ("K-INST-01", "calibration recomputed: English in runes -4.018, noise -7.497 +- 0.063, "
                          "and the bar's caveat recorded as K-INST-13", "analysis/calibrate_scorer.py"),
            ("K-INST-05", "Miller-Rabin agreed with trial division on all 199 998 values tested "
                          "in 2..200 000", "analysis/audit_unverified.json"),
            ("K-STAT-09", "the monogram result is K-STAT-01's, recomputed to IoC x 29 = 1.00203 on "
                          "the current corpus", "analysis/audit_unverified.json")):
        run(["promote", "--id", cid, "--to", "established", "--reason", reason,
             "--evidence", ev])

    run(["promote", "--id", "K-STAT-10", "--to", "unverified", "--evidence",
         "analysis/audit_provenance.json", "--reason",
         "cannot be rechecked: the 16 785-word rune lexicon it rests on is not in the tree (glob "
         "for *lexicon*, *valid*word*, *rune*word*, data/*word* finds nothing). The number is not "
         "thereby wrong -- it was measured once -- but it is not reproducible, so it should not be "
         "quoted as a settled fact until either the lexicon is rebuilt or the lane is re-run "
         "against a stated word list"])

    for cid, reason in (
            ("K-UNK-01", "a question, not a claim: it is K-OPEN-01 (an external pad), and the "
                         "answer cannot come from the ciphertext at all"),
            ("K-UNK-02", "a question, not a claim: it is carried by K-OPEN-02 (a decoder-blind "
                         "construction) and K-OPEN-10 (the skip-aware alignment search)"),
            ("K-UNK-03", "a question, not a claim: the register's K-COR-17 says length is not "
                         "evidence of a non-English register, and K-STAT-10's word-validity test "
                         "is no longer reproducible (flagged)"),
            ("K-UNK-04", "a question, not a claim, and it is live again: T7 was restored by "
                         "K-STAT-22 after K-STAT-18 retired it on a misread null")):
        run(["promote", "--id", cid, "--to", "open", "--reason", reason])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
