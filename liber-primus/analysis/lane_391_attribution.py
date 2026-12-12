"""Lane 391: does master block 3's tail really stand on image 04.jpg, and where do the interrupters fall?

Lane 388's subset search gives block 2 the seven skips {48, 74, 84, 132, 159, 160, 250} and block 3 the four skips
{170, 192, 214, 263}.  Three checks make that pattern credible rather than a fit:

  * the counts: K-COR-73 records seven interrupters on 03.jpg, and the recovered pattern puts exactly seven in the runes
    that belong to 03.jpg (block 2) and none in the page's last 143 runes -- block 3's four skips all fall past 143;
  * the boundary: the master block's runes must equal the corpus transcription of 03.jpg followed by that of 04.jpg, so
    that "past 143" means "on 04.jpg";
  * the split: block 2 + block 3's first 143 runes is 394 runes, the count the corpus gives 03.jpg.

If all three hold, then the four skips lie on 04.jpg and 04.jpg's plaintext is the tail of the decode.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX


def corpus_runes(label):
    p = corpus.page_by_label(label)
    return "".join(ch for ch in p["runes"] if ch in IDX)


def main():
    pages = l384.m277.parse_master()
    out = {}
    b2 = pages[1]
    b3 = pages[2]
    c03 = corpus_runes("03.jpg")
    c04 = corpus_runes("04.jpg")
    print("corpus runes: 03.jpg %d  04.jpg %d" % (len(c03), len(c04)), flush=True)
    print("master: block 2 %d  block 3 %d" % (len(b2), len(b3)), flush=True)

    joined = b2 + b3
    out["corpus_len"] = {"03.jpg": len(c03), "04.jpg": len(c04)}
    out["master_len"] = {"block2": len(b2), "block3": len(b3)}

    # match corpus 03.jpg against the joined master text, allowing the transcription to differ slightly
    def best_offset(needle, hay, lo, hi):
        best = (0, None)
        for off in range(lo, hi):
            m = min(len(needle), len(hay) - off)
            if m <= 0:
                continue
            agree = float((np.array([1 if needle[i] == hay[off + i] else 0 for i in range(m)]).mean()))
            if agree > best[0]:
                best = (agree, off)
        return best

    a3 = best_offset(c03, joined, 0, 20)
    off3 = a3[1]
    a4 = best_offset(c04, joined, (off3 or 0) + len(c03) - 20, (off3 or 0) + len(c03) + 20)
    print("03.jpg matches master text at offset %s, agreement %.3f" % (off3, a3[0]), flush=True)
    print("04.jpg matches master text at offset %s, agreement %.3f" % (a4[1], a4[0]), flush=True)
    out["match"] = {"03.jpg": {"offset": off3, "agree": round(a3[0], 3)},
                    "04.jpg": {"offset": a4[1], "agree": round(a4[0], 3)}}

    # where the recovered skips fall relative to the 03/04 boundary
    boundary = len(b2) if off3 == 0 else None
    skips2 = [48, 74, 84, 132, 159, 160, 250]
    skips3 = [170, 192, 214, 263]
    on03 = [s for s in skips2] + [len(b2) + s for s in skips3 if s < 143]
    on04 = [s - 143 for s in skips3 if s >= 143]
    print("interrupters on 03.jpg: %d %s" % (len(on03), on03), flush=True)
    print("interrupters on 04.jpg: %d %s (positions within the page)" % (len(on04), on04), flush=True)
    out["skips"] = {"on_03": on03, "on_04": on04}

    # the rune count of 03.jpg in the master text is block 2 plus block 3's first 143
    print("block 2 + 143 = %d, corpus 03.jpg = %d" % (len(b2) + 143, len(c03)), flush=True)
    out["rune_check"] = {"block2_plus_143": len(b2) + 143, "corpus_03": len(c03)}

    # full text of both pages, with the skips applied
    ct = np.array([IDX[c] for c in pages[2]], dtype=np.int64)
    t3 = l384.translit(l388.decode_skip(ct, l388.key_idx("DIUINITY"), 4, -1, set(skips3)))
    ct2 = np.array([IDX[c] for c in pages[1]], dtype=np.int64)
    t2 = l384.translit(l388.decode_skip(ct2, l388.key_idx("DIUINITY"), 0, -1, set(skips2)))
    out["text_03_tail"] = t3[:143]
    out["text_04"] = t3[143:]
    out["text_03_block2"] = t2
    json.dump(out, open(os.path.join(HERE, "lane_391_attribution.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
