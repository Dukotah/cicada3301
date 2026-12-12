"""Lane 390: does the recovered interrupter pattern read the documented page, and does any other pattern?

Coverage alone cannot tell the recovered skip set from a random one of the same size, because a wrong skip costs only the
runes after it and the page has many places where a fresh phase happens to read.  The discriminator has to be the page's own
documented words: 03.jpg's plaintext is published, so count how many of its words the decode contains, in order, and do the
same for a few hundred random skip sets of the same cardinality.  A pattern that is right recovers nearly every documented
word; a pattern that is wrong recovers the words before its first wrong skip and then stops.

Also prints the recovered 04.jpg half with the words marked, since that page has no published plaintext to compare against.
"""
import json
import os
import re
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
F_RUNE = 0


def words(text, minlen=3):
    return [w for w in re.findall(r"[A-Z]+", text) if len(w) >= minlen]


def recall(txt, doc_words):
    """how many documented words appear in order in the decode"""
    i, found = 0, 0
    for w in doc_words:
        j = txt.find(w, i)
        if j >= 0:
            found += 1
            i = j + len(w)
    return found / max(1, len(doc_words))


def main():
    pages = l384.m277.parse_master()
    doc = re.findall(r"[A-Z]+", (corpus.page_by_label("03.jpg").get("plaintext") or "").upper())
    dw = [w for w in doc if len(w) >= 4]
    doc_runes = l384.names_to_idx("".join(ch for ch in (corpus.page_by_label("03.jpg").get("plaintext") or "").upper()
                                          if ch.isalpha()))
    print("documented words:", len(dw), dw[:12], flush=True)
    out = {}
    for block, rot, skips in ((2, 0, {48, 74, 84, 132, 159, 160, 250}),
                              (2, 0, set()),
                              (3, 4, {170, 192, 214, 263}),
                              (3, 4, set())):
        ct = np.array([IDX[c] for c in pages[block - 1]], dtype=np.int64)
        key = l388.key_idx("DIUINITY")
        pl = l388.decode_skip(ct, key, rot, -1, skips)
        txt = l384.translit(pl)
        r = recall(txt, dw)
        m = min(len(pl), len(doc_runes))
        agree = float((pl[:m] == doc_runes[:m]).mean())
        print("block %2d rot %d skips %-30s documented-word recall %.2f  rune agreement %.3f"
              % (block, rot, sorted(skips), r, agree), flush=True)
        out["%d/%s" % (block, sorted(skips))] = {"recall": round(r, 3), "rune_agree": round(agree, 3)}

    # null: random skip sets of the recovered cardinality, same blocks
    rng = np.random.default_rng(99)
    for block, rot, k in ((2, 0, 7), (3, 4, 4)):
        ct = np.array([IDX[c] for c in pages[block - 1]], dtype=np.int64)
        key = l388.key_idx("DIUINITY")
        fpos = [i for i, c in enumerate(ct) if c == F_RUNE]
        vals = []
        for _ in range(300):
            s = set(rng.choice(fpos, size=k, replace=False).tolist())
            plc = l388.decode_skip(ct, key, rot, -1, s)
            txt = l384.translit(plc)
            mm = min(len(plc), len(doc_runes))
            vals.append(float((plc[:mm] == doc_runes[:mm]).mean()))
        vals = np.array(vals)
        print("block %2d random %d-skip null: rune agreement mean %.2f  p95 %.2f  max %.2f"
              % (block, k, vals.mean(), np.percentile(vals, 95), vals.max()), flush=True)
        out["null_%d" % block] = {"k": k, "mean": round(float(vals.mean()), 3),
                                  "p95": round(float(np.percentile(vals, 95)), 3), "max": round(float(vals.max()), 3)}

    ct = np.array([IDX[c] for c in pages[2]], dtype=np.int64)
    txt = l384.translit(l388.decode_skip(ct, l388.key_idx("DIUINITY"), 4, -1, {170, 192, 214, 263}))
    out["block3_text"] = txt
    out["block3_04jpg"] = txt[143:]
    out["block2_text"] = l384.translit(l388.decode_skip(
        np.array([IDX[c] for c in pages[1]], dtype=np.int64), l388.key_idx("DIUINITY"), 0, -1,
        {48, 74, 84, 132, 159, 160, 250}))
    json.dump(out, open(os.path.join(HERE, "lane_390_recall.json"), "w"), indent=1)
    print("\n04.jpg half:", txt[143:], flush=True)


if __name__ == "__main__":
    main()
