"""Lane 416: drag every sixteen-rune window of the book's own plaintext across every unsolved block.

Lane 415 tested thirty stock openings and found none.  But the book does repeat itself - AN INSTRUCTION opens pages, THE
CIRCUMFERENCE recurs, the primes recur - so the systematic version is to take *every* sixteen-rune window of the book's known
plaintext and drag it: if any of them stands anywhere in an unsolved block, the difference c - p is the key stream at those
positions, the stream's own repeats give the period, and the page's key falls out with no search.

The drag is vectorised over cribs: for each block and offset, all sixteen-rune windows are subtracted from the ciphertext slice
at once, and a row survives only if it is periodic with a period of at most eight runes, which needs two full periods inside
sixteen.  Survivors are then decoded with the resync beam and scored on the text after the crib.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_392_resync as m392  # noqa: E402
import pscreen  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
F = 0
L = 16
MAX_PERIOD = 8
SCORE_RUNES = 150


def book_plaintext(pages):
    seq = []
    for n in sorted(l384.CLEARTEXT):
        if n <= len(pages):
            seq += [IDX[c] for c in pages[n - 1] if c in IDX]
    for label in ("03.jpg", "04.jpg", "05.jpg", "10.jpg", "13.jpg", "14.jpg", "16.jpg"):
        try:
            txt = (corpus.page_by_label(label).get("plaintext") or "").upper()
        except Exception:
            continue
        seq += [int(x) for x in l384.names_to_idx("".join(ch for ch in txt if ch.isalpha()))]
    return np.array(seq, dtype=np.int64)


def windows(seq, L):
    if len(seq) < L:
        return np.zeros((0, L), dtype=np.int64)
    w = np.lib.stride_tricks.sliding_window_view(seq, L)
    return np.unique(w, axis=0)


def main():
    t0 = time.time()
    QLOG = pscreen.mixture()
    lex = lexicon()
    pages = l384.m277.parse_master()
    seq = book_plaintext(pages)
    cribs = windows(seq, L)
    # a crib containing the bare-F rune would need the interrupter rule inside the drag; those are dropped here
    keep = ~(cribs == F).any(axis=1)
    cribs = cribs[keep]
    print("%d runes of known plaintext -> %d distinct %d-rune cribs (%d without F)"
          % (len(seq), windows(seq, L).shape[0], L, cribs.shape[0]), flush=True)

    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    targets = [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 60]
    hits, n_surv = [], 0
    for n in targets:
        ct = np.array([IDX[c] for c in pages[n - 1] if c in IDX], dtype=np.int64)
        best = None
        for o in range(0, max(1, len(ct) - L - 30)):
            block = ct[o:o + L][None, :]
            stream = (block - cribs) % N                      # (n_cribs, L)
            for d in range(2, MAX_PERIOD + 1):
                ok = (stream[:, d:] == stream[:, :-d]).all(axis=1)
                if not ok.any():
                    continue
                for j in np.where(ok)[0]:
                    n_surv += 1
                    key = stream[j, :d]
                    seg = ct[o:min(len(ct), o + SCORE_RUNES)]
                    dec = (seg - key[np.arange(len(seg)) % d]) % N
                    txt = l384.translit(dec)
                    tail = l384.translit(dec[len(cribs[j]):])
                    cov = float(phrase_score(tail, lex)["covered"])
                    if best is None or cov > best["coverage"]:
                        best = {"page": n, "offset": int(o), "period": int(d), "key": l384.translit(key),
                                "crib": l384.translit(cribs[j]), "coverage": round(cov, 3), "tail": tail[:100],
                                "text": txt[:100]}
        if best is None:
            best = {"page": n, "coverage": 0.0, "tail": "", "key": None, "offset": None, "period": None,
                    "crib": None, "text": ""}
        hits.append(best)
        print("page %2d  tailcov %.3f  off %s period %s  key %-8s | %s"
              % (n, best["coverage"], best["offset"], best["period"], best["key"] or "-", best["tail"][:40]), flush=True)
    hits.sort(key=lambda h: -h["coverage"])
    print("\nsurvivors tested: %d   best tail coverage %.3f  (%.0fs)" % (n_surv, hits[0]["coverage"], time.time() - t0),
          flush=True)
    for h in hits[:3]:
        print("  page %2d cov %.3f key %s crib %s" % (h["page"], h["coverage"], h["key"], (h["crib"] or "")[:20]),
              flush=True)
    json.dump({"cribs": int(cribs.shape[0]), "survivors": n_surv, "hits": hits},
              open(os.path.join(HERE, "lane_416_selfcribs.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
