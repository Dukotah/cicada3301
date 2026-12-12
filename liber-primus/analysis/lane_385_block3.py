"""Lane 385: is master block 3 a new page or a page already open?

Lane 384's phrase screen put master block 3 at z = 16.5 against a matched null maximum of 9.6, decoding its first hundred
runes with the sixteen-rune key NDTHEDIUINITYWITHI to the fragment IOADTHROUGHTHITHPNLGLAIAAGETHATWETHHDPEMSEOSELUE, and
that key is itself English: "and the divinity withi(n)".  Blocks 2 and 14 are the book's two stated-key pages (03.jpg with
DIVINITY, 14.jpg with FIRFUMFERENFE) and they fall out of the same family at z = 17.1 and 19.8, so the family and the screen
are right; the question is whether block 3 is 04.jpg, which the scream314 transcription already opens as a continuation of
03.jpg's key ("Continuation of key."), or a page nobody has read.

Decode block 3 whole under that key, measure how much of it a dictionary can read, and test the alternative keys the page
admits: the 04.jpg continuation of DIVINITY, a rotation of the recovered phrase, and the recovered phrase with the page's
own interrupters restored.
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
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX


def decode(ct, key, sign=-1):
    L = len(key)
    tile = key[np.arange(len(ct)) % L]
    return (ct - tile) % N if sign < 0 else (ct + tile) % N


def latin(seq):
    return l384.translit(seq)


def main():
    pages = l384.m277.parse_master()
    lex = lexicon()
    out = {"blocks": {}}
    for block in (2, 3, 13, 14):
        ct = np.array([IDX[c] for c in pages[block - 1]], dtype=np.int64)
        out["blocks"][str(block)] = {"len": int(len(ct)), "head": latin(ct[:40])}
    tj = json.load(open(os.path.join(HERE, "lane_384_phrase_keys.json")))
    for block, rec in tj["best_per_page"].items():
        b = int(block)
        if b not in (2, 3, 13, 14):
            continue
        key = [IDX[c] for c in pages[0] if False]  # placeholder, unused
        kstr = rec["key"]
        # translit names back to indices: rebuild by re-deriving from the found key string
        key = l384.names_to_idx(kstr) if hasattr(l384, "names_to_idx") else None
        ct = np.array([IDX[c] for c in pages[b - 1]], dtype=np.int64)
        if key is None:
            out["blocks"][str(b)]["note"] = "no name parser"
            continue
        for sign in (-1, 1):
            pl = decode(ct, key, sign)
            txt = latin(pl)
            ps = phrase_score(txt, lex)
            out["blocks"][str(b)]["sign%+d" % sign] = {"key": kstr, "L": rec["L"], "quad_z": round(rec["z"], 2),
                                                       "text": txt, "phrase": ps}
            print("block %2d sign %+d key %s\n  %s\n  %s" % (b, sign, kstr, txt, ps), flush=True)
    # the known 04.jpg / 14.jpg keys from the corpus, for comparison on the same blocks
    for label in ("03.jpg", "04.jpg", "14.jpg"):
        try:
            p = corpus.page_by_label(label)
        except Exception:
            continue
        print(label, "| key_note:", (p.get("key_note") or "")[:70], "| plaintext:", (p.get("plaintext") or "")[:70],
              flush=True)
        out.setdefault("corpus", {})[label] = {"key_note": p.get("key_note"), "plaintext": (p.get("plaintext") or "")[:200],
                                              "runes": len([c for c in p["runes"] if c in IDX])}
    json.dump(out, open(os.path.join(HERE, "lane_385_block3.json"), "w"), indent=1)


def names_to_idx(s):
    """inverse of translit(): greedy longest-name match"""
    names = sorted(range(N), key=lambda i: -len(l384.NAMES[i]))
    out, i = [], 0
    while i < len(s):
        for j in names:
            nm = l384.NAMES[j]
            if s.startswith(nm, i):
                out.append(j)
                i += len(nm)
                break
        else:
            i += 1
    return np.array(out, dtype=np.int64)


l384.names_to_idx = names_to_idx

if __name__ == "__main__":
    main()
