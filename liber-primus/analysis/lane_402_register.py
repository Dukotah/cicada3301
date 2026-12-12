"""Lane 402: does a plaintext model built from the book's own register rank keys better than the KJV one?

K-OPEN-21 records that nothing in this map has ever been scored against the book's own register: every table - the bigrams,
the rune quadgrams, the four-register panel - is somebody else's English, and the KJV is the one the screens use.  The book's
solved pages give about five thousand runes of the book's own prose, which is thin for a 29^4 table but enough to test whether
the register matters to a ranking.

Mix the book's own quadgram distribution into the KJV one at four weights, run qforward with each on both solved pages against
60 random keys, and report the true key's z.  If the book's register helps, the sweeps' models should be rebuilt on it; if it
does not, K-OPEN-21's concern is answered for this instrument at least.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import qforward  # noqa: E402
import qscreen  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
SOLVED = ["03.jpg", "04.jpg", "14.jpg", "16.jpg", "05.jpg", "10.jpg"]


def page_runes(label):
    p = corpus.page_by_label(label)
    return "".join(ch for ch in p["runes"] if ch in IDX)


def book_text(pages):
    """the book's own plaintext: cleartext blocks, plus the documented plaintext of the solved pages"""
    seq = []
    for n in sorted(l384.CLEARTEXT):
        if n <= len(pages):
            seq += [IDX[c] for c in pages[n - 1] if c in IDX]
    for label in SOLVED:
        try:
            txt = (corpus.page_by_label(label).get("plaintext") or "").upper()
        except Exception:
            continue
        seq += [int(x) for x in l384.names_to_idx("".join(ch for ch in txt if ch.isalpha()))]
    return np.array(seq, dtype=np.int64)


def quad_probs(seq, alpha=0.5):
    tab = np.full(N ** 4, alpha, dtype=np.float64)
    if len(seq) >= 4:
        idx = seq[:-3] * N ** 3 + seq[1:-2] * N ** 2 + seq[2:-1] * N + seq[3:]
        np.add.at(tab, idx, 1.0)
    return tab / tab.sum()


def main():
    pages = l384.m277.parse_master()
    kjv = np.exp(qscreen.quad_table())
    kjv /= kjv.sum()
    bt = book_text(pages)
    book = quad_probs(bt)
    print("book register: %d runes of plaintext" % len(bt), flush=True)
    out = {"book_runes": int(len(bt))}
    rng = np.random.default_rng(402)
    for lam in (0.0, 0.25, 0.5, 1.0):
        mix = (1 - lam) * kjv + lam * book
        QLOG = np.log(mix)
        for label, keyname in (("03.jpg", "DIUINITY"), ("14.jpg", "FIRFUMFERENFE")):
            ct = np.array([IDX[c] for c in page_runes(label)], dtype=np.int64)
            true = l384.names_to_idx(keyname)
            L = len(true)
            keys = np.concatenate([true[None, :], rng.integers(0, N, size=(60, L))], axis=0)
            sc = np.array([qforward.forward_marginal([int(x) for x in ct], [int(x) for x in keys[j]], QLOG)
                           for j in range(len(keys))])
            t, null = float(sc[0]), sc[1:]
            z = (t - null.mean()) / null.std()
            print("lambda %.2f  %-6s  true %8.3f  null %8.3f +- %.3f  z %6.2f  rank %d of %d"
                  % (lam, label, t, null.mean(), null.std(), z, int(1 + (null > t).sum()), len(keys)), flush=True)
            out["lambda%.2f/%s" % (lam, label)] = {"true": round(t, 4), "null_mean": round(float(null.mean()), 4),
                                                   "z": round(float(z), 2), "rank": int(1 + (null > t).sum())}
    json.dump(out, open(os.path.join(HERE, "lane_402_register.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
