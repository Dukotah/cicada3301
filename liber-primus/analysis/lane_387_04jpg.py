"""Lane 387: 04.jpg decodes -- the DIVINITY page's continuation, read for the first time.

Three facts fell out of the phrase-key screen.  Master block 2 is the first 251 runes of 03.jpg and block 3 is 264 runes,
which is 03.jpg's remaining 143 plus the 121 of 04.jpg (scream314: 03.jpg 394 runes, 04.jpg 121).  Block 3 decodes to
English under DIVINITY at a single phase, so the key crosses the page break without restarting; and the phrase screen reached
it through the book's own vocabulary, not through knowledge of which page followed which.

This lane prints the whole block, checks the part of it that overlaps 03.jpg against the documented plaintext of 03.jpg, and
measures the coverage of the 04.jpg part on its own.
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
from lane_301_phrase_certificate import phrase_score, segments  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
KEY = [int(x) for x in l384.names_to_idx("DIUINITY")]


def decode(ct, key, rot, sign=-1):
    k = key[rot:] + key[:rot]
    tile = np.array(k)[np.arange(len(ct)) % len(k)]
    return (ct - tile) % N if sign < 0 else (ct + tile) % N


def main():
    pages = l384.m277.parse_master()
    ct = np.array([IDX[c] for c in pages[2]], dtype=np.int64)
    lex = lexicon()
    best = None
    for rot in range(len(KEY)):
        for sign in (-1, 1):
            txt = l384.translit(decode(ct, KEY, rot, sign))
            cov = float(phrase_score(txt, lex)["covered"])
            if best is None or cov > best[0]:
                best = (cov, rot, sign, txt)
    cov, rot, sign, txt = best
    print("block 3: rot %d sign %+d coverage %.3f  len %d" % (rot, sign, cov, len(ct)), flush=True)
    print(txt, flush=True)
    s, spans = segments(txt, lex)
    marked = []
    i = 0
    for a, b, w in spans:
        marked.append(("." * (a - i)) + w)
        i = b
    marked.append("." * (len(s) - i))
    print("words:", "|".join(marked), flush=True)

    # overlap with the documented plaintext of 03.jpg
    p03 = corpus.page_by_label("03.jpg")
    doc = "".join(ch for ch in (p03.get("plaintext") or "").upper() if ch.isalpha())
    head = txt[:len(doc)]
    print("\n03.jpg documented plaintext (%d letters): %s" % (len(doc), doc[:120]), flush=True)
    print("decode head                                : %s" % head[:120], flush=True)
    same = sum(1 for a, b in zip(head, doc) if a == b)
    print("letter agreement over %d positions: %.3f" % (min(len(head), len(doc)),
                                                       same / max(1, min(len(head), len(doc)))), flush=True)

    # the 04.jpg part on its own, from 143 runes into the block
    tail = txt[143:]
    print("\n04.jpg part (%d runes):\n%s\n%s" % (len(tail), tail, phrase_score(tail, lex)), flush=True)
    json.dump({"block3_len": int(len(ct)), "rot": rot, "sign": sign, "coverage": cov, "text": txt,
               "tail_from_143": tail, "tail_phrase": phrase_score(tail, lex),
               "words": [w for _, _, w in spans]},
              open(os.path.join(HERE, "lane_387_04jpg.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
