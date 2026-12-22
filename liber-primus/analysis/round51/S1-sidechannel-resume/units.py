"""R51-S1: unit (section / page) boundaries in WORD indices, for both segmentation conventions.
  join  : page break does not end a word (2,896 words; = r49lib.lp2_structure / R50 lp2_lengths.txt)
  split : page break ends a word (2,928 words)
Writes lens_{join,split}.txt and units_{sect,page}_{join,split}.txt (one unit-start word index per line).
Section starts are cross-checked against round49/r49lib.lp2_structure()['sect_starts'] (rune offsets).
"""
import json, os, sys
import numpy as np
import common as C

HERE = C.HERE
out = {}
for conv in ("join", "split"):
    C.PAGE_SPLITS_WORDS = (conv == "split")
    W = C.parse()
    L = [w["L"] for w in W]
    open(os.path.join(HERE, f"lens_{conv}.txt"), "w").write("\n".join(map(str, L)) + "\n")
    sect = [i for i, w in enumerate(W) if w["sect_start"]]
    page = sorted(set([0] + [i for i in range(1, len(W)) if W[i]["page"] != W[i - 1]["page"]]))
    for nm, u in (("sect", sect), ("page", page)):
        open(os.path.join(HERE, f"units_{nm}_{conv}.txt"), "w").write("\n".join(map(str, u)) + "\n")
    rune_off = np.cumsum([0] + L)[:-1]
    out[conv] = dict(n_words=len(L), n_runes=int(sum(L)), sect_word_starts=sect,
                     sect_rune_starts=[int(rune_off[i]) for i in sect], n_pages=len(page),
                     sect_sizes=list(np.diff(sect + [len(L)]).astype(int).tolist()))
sys.path.insert(0, os.path.join(C.LP, "analysis", "round49"))
import r49lib
S = r49lib.lp2_structure()
out["r49_sect_starts_runes"] = [int(x) for x in S["sect_starts"]]
out["sect_match_r49"] = out["join"]["sect_rune_starts"] == out["r49_sect_starts_runes"]
json.dump(out, open(os.path.join(HERE, "units.json"), "w"), indent=1)
print(json.dumps(out))
