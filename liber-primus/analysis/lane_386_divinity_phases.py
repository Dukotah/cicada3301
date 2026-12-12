"""Lane 386: the DIVINITY continuation page, phase by phase.

Master block 3 recovers about half of itself from phrase keys, and the corpus labels it 04.jpg with nothing but
"Continuation of key."  If the key really continues, the page decodes under DIVINITY at the phase 03.jpg's 394 runes end
on, so all eight phases are worth a look -- and so is the same test on the FIRFUMFERENFE page, whose transcription makes the
same half-English pattern under the phrase key the screen found.

Score every phase of each stated key on blocks 2, 3, 13, 14 by dictionary coverage of the whole page rather than by a
quadgram mean, since a half-correct decode can still look good to a quadgram.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
IDX = l384.IDX
KEYS = {"DIUINITY": [int(x) for x in l384.names_to_idx("DIUINITY")],
        "FIRFUMFERENFE": [int(x) for x in l384.names_to_idx("FIRFUMFERENFE")]}


def main():
    pages = l384.m277.parse_master()
    lex = lexicon()
    out = {}
    for name, key in KEYS.items():
        cands = []
        for rot in range(len(key)):
            k = np.array(key[rot:] + key[:rot], dtype=np.int64)
            for sign in (-1, 1):
                cands.append((rot, sign, k))
        for block in (2, 3, 12, 13, 14, 15):
            ct = np.array([IDX[c] for c in pages[block - 1]], dtype=np.int64)
            rows = []
            for rot, sign, k in cands:
                tile = k[np.arange(len(ct)) % len(k)]
                p = (ct - tile) % N if sign < 0 else (ct + tile) % N
                txt = l384.translit(p)
                ps = phrase_score(txt, lex)
                rows.append({"rot": rot, "sign": sign, "covered": round(float(ps["covered"]), 3),
                             "words": ps["words"], "phrase": ps["longest_phrase"], "text": txt})
            rows.sort(key=lambda r: -r["covered"])
            out["%s/%d" % (name, block)] = rows[:3]
            print("%-14s block %2d  len %3d" % (name, block, len(ct)), flush=True)
            for r in rows[:3]:
                print("   rot %2d sign %+d covered %.3f words %d  %s" % (r["rot"], r["sign"], r["covered"], r["words"],
                                                                        r["text"][:90]), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_386_divinity_phases.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
