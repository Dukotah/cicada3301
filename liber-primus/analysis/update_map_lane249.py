#!/usr/bin/env python3
"""Note lane 249 in the map: the print avoids repeats, so K-OPEN-14 is bounded.

Run: python3 analysis/update_map_lane249.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
DOC = os.path.join(LP, "docs", "LP2-KNOWN-MAP.md")

ROW = (
    "| K-COR-31 | **The printed pages avoid adjacent identical runes as well** — 10 such pairs in "
    "1 236 runes (0.81 %) against the 3.45 % of a random stream | measured without OCR: glyph "
    "components per printed line on labels 45–50, normalised bitmap correlation for every neighbouring "
    "pair, baseline and letter-gap checks. The sensitivity control is what makes it count: the same "
    "comparison on non-adjacent pairs finds 73–108 same-rune pairs per page, i.e. 3.4 % of pairs, "
    "exactly 1/29. So the deficit is in the book, not in the transcription, and the 'transcriber merged "
    "the doubles' branch of K-OPEN-14 is dead. Loose end: the print shows 0.81 % where the "
    "transcription records 0.32 %, i.e. about six doubles per six pages that the transcription may "
    "have dropped, or six split glyphs miscounted | `analysis/lane_249b_pairs_null.py` | established |\n"
)

NOTE = (
    "\n> **Decided (lane 249).** The transcription branch is closed: the print itself holds 0.81 % "
    "adjacent identical pairs against the 3.45 % a random stream carries (K-COR-31), measured by bitmap "
    "correlation with a same-rune sensitivity control that fires at exactly 1/29 at distance. What "
    "remains open is only the mechanism — K-STR-09's global biased coin, retention 0.193 — and its "
    "decoder-side consequence K-EX-18.\n"
)


def main():
    txt = open(DOC, encoding="utf-8").read()
    if "K-COR-31" in txt:
        print("already noted")
        return
    lines = txt.splitlines(keepends=True)
    out, hit = [], False
    for line in lines:
        out.append(line)
        if line.startswith("| K-COR-30 |") and not hit:
            out.append(ROW)
            hit = True
    txt = "".join(out)
    marker = "| K-EXT-13 |"
    i = txt.index(marker)
    j = txt.index("\n", i) + 1
    txt = txt[:j] + NOTE + txt[j:]
    open(DOC, "w", encoding="utf-8").write(txt)
    print("row", hit)


if __name__ == "__main__":
    main()
