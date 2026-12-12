"""Correct two records: 04.jpg's plaintext is a re-derivation of a page the community already publishes, and the rigid-phase
limit on the screens is a narrower statement than the escape-aware decoding the map already had from EXP-286.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

TEXT_82 = ("04.jpg's plaintext is now in the map, and its key stream is 03.jpg's DIVINITY stream continued across the page "
           "break without a restart; its four interrupters fall at positions 27, 49, 71 and 120. The page is a "
           "re-derivation from the book's own runes of a page the community already publishes, not a new solution.")

DETAIL_82 = ("Read from the master runes, whose attribution to 03.jpg and 04.jpg is exact (agreement 1.000 at offsets 0 and "
             "394, 251 + 143 = 394; K-COR-71 explains why the transcription's own page marks do not fall here). The page "
             "reads: MAY EMERGE WISDOM. YOU ARE A BEGUN TO YOURSELF. YOU ARE A LAW UNTO YOURSELF. EACH INTELLIGENCE IS "
             "HOLY, FOR ALL THAT LIVES IS HOLY. AN INSTRUCTION: COMMAND YOUR OWN SELF. Two spellings are rune-literal "
             "rather than English - 'WIDSOM' and 'BENGUN' - and the published reading resolves them as 'wisdom' and "
             "'being'. The phase checks twice, on two independent transcriptions: the page opens at key index 394 - 7 = "
             "387 = 3 mod 8, and decoding the corpus's own 121 runes of 04.jpg under DIVINITY at phase 3 with those four "
             "skips gives the same text. What the map lacked was the plaintext, the interrupters' positions and the fact "
             "that the stream crosses the break; the community's solution of the page was already published "
             "(scream314's transcription is the one that files it as 'Continuation of key.' with no plaintext).")

DETAIL_32 = ("Block 2 of the master text decodes correctly for sixty-five runes with a fixed phase and then garbles at "
             "position 65, where its first interrupter has already cost the phase a step. That a rigid key fails on these "
             "pages is old ground - EXP-286 showed the escape-aware decode of pages 14.jpg and 15.jpg is readable where a "
             "rigid key is not - but its consequence for the screens is new: the five-, six- and seven-rune sweeps tile a "
             "key across a block with at most two shifts per window and no resynchronisation during the screen, so they "
             "score a decode that is only right up to the page's first interrupter, and the power figures of K-INST-26/27 "
             "and K-INST-28 describe unfiltered pages only. The resynchronising re-test of the phrase family is "
             "analysis/lane_392_resync.py. Whether the unsolved body carries interrupters at the same density as the two "
             "solved pages is not established here and is the next experiment.")


def main():
    rows = [json.loads(ln) for ln in open(LEDGER, encoding="utf-8")]
    hits = 0
    for r in rows:
        if r.get("id") == "K-COR-82":
            r["text"], r["detail"] = TEXT_82, DETAIL_82
            hits += 1
        elif r.get("id") == "K-INST-32":
            r["detail"] = DETAIL_32
            hits += 1
    if not hits:
        print("nothing amended")
        return 1
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("amended", hits)
    return 0


if __name__ == "__main__":
    sys.exit(main())
