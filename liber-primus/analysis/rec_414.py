"""Housekeeping: bring the two stale open claims in line with what the sweep and lane 449 have done.

K-OPEN-20 still says the six-rune space is not yet excluded, which was true when it was written and is
now simply the wrong tense: the sweep has closed 21 of the 56 blocks (pages 16 to 36) and is on page 37.
K-OPEN-21 says no run has ever been scored by a register-aware objective; K-INST-66 has since scored
the ciphertext side of that question (a ten-symbol plaintext under a periodic key is excluded corpus
wide), so what remains open is the decode side.  Both are rewritten in place, with the reasons kept.
"""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"

TEXT_20 = ("Twenty-one of the fifty-six blocks are closed against a six-rune repeating key - pages 16 to 36, each a "
           "full 594 823 321-key sweep - and page 37 is running; thirty-five blocks remain, about six hours of "
           "machine time at the sweep's solo rate.  Every closed block's best of 594 million keys sits at the "
           "noise maximum, twelve units below where a planted key sits (K-EX-38, EXP-435-CAMPAIGN).")
DETAIL_20_ADD = ("  Status at map 096: 21 of 56 blocks complete (pages 16-36), page 37 in progress; the pool of "
                 "4 000 keys per block is kept for re-reading by other instruments (K-INST-58, EXP-433-CONSENSUS).")

DETAIL_21_ADD = ("  The ciphertext side of this question is now closed by K-INST-66: no block can be a ten-symbol "
                 "plaintext behind a periodic additive key of period 2 to 14, because the alphabet-collapse "
                 "signature is absent from all 56 blocks (control -20.76, best block -3.89).  What stays open is the "
                 "decode side: a register-aware objective that would rank a collapsed decode above a prose decode "
                 "still does not exist in this tree, and a plaintext of eleven or more symbols is invisible to the "
                 "collapse test.")


def main():
    recs = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
    changed = []
    for r in recs:
        if r["id"] == "K-OPEN-20":
            r["text"] = TEXT_20
            if DETAIL_20_ADD.strip() not in (r.get("detail") or ""):
                r["detail"] = (r.get("detail") or "") + DETAIL_20_ADD
            changed.append(r["id"])
        elif r["id"] == "K-OPEN-21":
            if DETAIL_21_ADD.strip() not in (r.get("detail") or ""):
                r["detail"] = (r.get("detail") or "") + DETAIL_21_ADD
            changed.append(r["id"])
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    print("rewrote", changed)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
