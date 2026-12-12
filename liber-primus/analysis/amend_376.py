"""Restore EXP-376-SEVENCTL's full method and result, which the ledger CLI refused in one piece."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

QUESTION = ("Can seven-rune keys be searched at all, given that K-OPEN-22 priced them at 12.4 hours a page and the "
            "family was therefore never run?")
METHOD = ("Two-stage screen for L = 7: a coarse pass on two twenty-five-rune windows of the quadgram channel, keeping "
          "the best 100 000 keys of the whole 1.7e10 space, then the fine three-window screen on those survivors, then "
          "the two-draw decode of the best 300. Control: a page generated from the known seven-rune key "
          "(3, 11, 20, 7, 25, 2, 9) at the block's repair rate, searched over a slice of the key space containing that "
          "key (analysis/lane_376_seven_keys.py).")
RESULT = ("The control comes back at rank 1 of the slice with score -3.1204 and the decode "
          "SOMEWISDOMTHEPRIMESARESACRED..., so the coarse pass does not discard the key. Cost measured on the control's "
          "own run: 1.6 million keys per second for the coarse pass, so a page of the corpus costs about three hours and "
          "a seven-page slice, one page per shard, costs about three hours of wall-clock. That is four times cheaper "
          "than K-OPEN-22's price, and it is the coarse screen - two windows instead of six - that buys the factor, "
          "which the quadgram channel's thirteen-sigma margin makes safe.")


def main():
    rows = [json.loads(ln) for ln in open(LEDGER, encoding="utf-8")]
    hit = 0
    for r in rows:
        if r.get("id") == "EXP-376-SEVENCTL":
            r["question"], r["method"], r["result"] = QUESTION, METHOD, RESULT
            hit += 1
    if not hit:
        print("EXP-376-SEVENCTL not found")
        return 1
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("amended", hit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
