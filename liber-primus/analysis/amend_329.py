"""Keep the ledger honest: K-COR-68 confirms K-STAT-13 rather than discovering boundary-independence.

K-STAT-13 already established that the doublet deficit is global rather than localised at word boundaries,
and K-STAT-21 already records that the two Vigenere pages are flat at lag 1 while the unsolved block is not.
So K-COR-68's finding is a confirmation measured with a different instrument, not a new fact, and the record
should say so before a later reader spends a lane re-deriving it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

TEXT = ("The adjacent-repeat suppression is blind to word boundaries - the same conclusion K-STAT-13 reached with a "
        "permutation null, here measured directly and with the mechanism reading added: inside words 0.2372 of the "
        "monogram-conditional expectation, across the 731 word junctions 0.2384, and per rune flat, every frequent "
        "rune between -4.0 and -3.5 sigma of its own expectation. So it is not a spelling convention that refuses a "
        "doubled letter; the merged glyph is boundary-blind too and is killed separately by its own round trip "
        "(K-COR-61).")

ADD = (" Confirmation of K-STAT-13 by a different instrument - the split on word boundaries is the same test - and "
       "the added content is the seam ratio, the per-rune flatness, and the mechanism reading: a redraw on the symbol "
       "stream rather than a rule about spelling. K-STAT-21 already records that the book's own Vigenere pages are flat "
       "at lag 1 (0.719) while the unsolved block is not, so nothing here is new about the pages; what is new is that "
       "the suppression is uniform in the rune, which is the assumption the repair decoder encodes.")

with open(LEDGER, encoding="utf-8") as fh:
    lines = fh.readlines()
out, hit = [], 0
for line in lines:
    rec = json.loads(line) if line.strip() else None
    if rec and rec.get("id") == "K-COR-68":
        rec["text"] = TEXT
        rec["detail"] = rec["detail"].split(" Confirmation of K-STAT-13")[0] + ADD
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        hit += 1
    out.append(line)
with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
    fh.writelines(out)
os.replace(LEDGER + ".tmp", LEDGER)
print("amended", hit)
