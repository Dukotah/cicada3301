"""Amend K-COR-68: both surviving mechanisms are boundary-blind, so the finding separates this rule from
orthography, not from the merged glyph (which K-COR-61 already kills on its own)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

TEXT = ("The adjacent-repeat suppression is blind to word boundaries: it removes a repeated rune at the same rate "
        "inside a word (0.2372 of expectation) and across a junction between two words (0.2384), and it removes it "
        "for every rune in proportion to its own frequency. So it is not a spelling convention that refuses to write "
        "a doubled letter - the runic practice K-OPEN-17 named as the orthographic rival. The merged glyph stays "
        "alive here and is killed elsewhere, by its own round trip drifting to 0.229 (K-COR-61).")

DETAIL_ADD = (" Both surviving mechanisms are boundary-blind, so this separates the redraw from the orthographic rule "
              "and not from the merged glyph; that one is already dead on its own round trip (K-COR-61). Answers "
              "K-OPEN-17 in the direction of a mechanical redraw.")

with open(LEDGER, encoding="utf-8") as fh:
    lines = fh.readlines()
out, hit = [], 0
for line in lines:
    rec = json.loads(line) if line.strip() else None
    if rec and rec.get("id") == "K-COR-68":
        rec["text"] = TEXT
        rec["detail"] = rec["detail"] + DETAIL_ADD
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        hit += 1
    out.append(line)
with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
    fh.writelines(out)
os.replace(LEDGER + ".tmp", LEDGER)
print("amended", hit)
