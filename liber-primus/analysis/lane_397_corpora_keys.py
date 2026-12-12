"""Lane 397: is the key a phrase out of somebody else's book?

Two families have been closed from the book's own vocabulary: its forty-six recurring words (EXP-287-KEYWORD-SWEEP) and every
substring of length 8 to 80 of its cleartext (EXP-384-PHRASEKEYS, EXP-392-RESYNC).  Both used the book as the source.  What
has never been tried is the other direction - the puzzle is steeped in Old English and in literary quotation, and the repo
already carries five candidate corpora that were collected for exactly that: the Old English rune poem, the Mabinogion,
Emerson's Self-Reliance, a thematic word list and Kris Yotam's own runes, plus the King James Bible the screens score with.

Take a slab of each, every substring of length 8 to 24 runes as a repeating key in both signs, sixty blocks, and a matched
null built by permuting each corpus's runes so the slab lengths, the key count and the length mix all stay the same.  A
planted phrase key of the same lengths is included as the control that the screen still finds what is there.

Run: python3 analysis/lane_397_corpora_keys.py [--slab 2500] [--null]
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
LP = os.path.dirname(HERE)
SOURCES = [
    ("rune poem", "data/keys/runepoem_translit.txt"),
    ("mabinogion", "data/keys/mabinogion.txt"),
    ("self-reliance", "data/keys/self_reliance.txt"),
    ("thematic", "data/keys/thematic.txt"),
    ("words", "data/keys/words_expanded.txt"),
    ("kjv", "data/kjv.txt"),
    ("krisyotam", "data/krisyotam_runes.txt"),
]


def load(path, slab):
    txt = open(os.path.join(LP, path), encoding="utf-8", errors="ignore").read(4 * slab + 2000)
    s = np.array(l384.m264.to_idx(txt), dtype=np.int64)
    s = s[:slab] if len(s) > slab else s
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slab", type=int, default=2500)
    ap.add_argument("--lo", type=int, default=8)
    ap.add_argument("--hi", type=int, default=24)
    ap.add_argument("--prefix", type=int, default=100)
    ap.add_argument("--null", action="store_true")
    args = ap.parse_args()
    t0 = time.time()

    QLOG = qscreen.quad_table()
    pages = l384.m277.parse_master()
    corpora = []
    for name, path in SOURCES:
        full = os.path.join(LP, path)
        if not os.path.exists(full):
            continue
        a = load(path, args.slab)
        if len(a) > args.hi + 2:
            corpora.append((name, a))
    if args.null:
        rng = np.random.default_rng(31337)
        corpora = [(n, a[rng.permutation(len(a))]) for n, a in corpora]
    print("slabs:", [(n, len(a)) for n, a in corpora], "%.1fs" % (time.time() - t0), flush=True)

    targets = [n for n in range(1, len(pages) + 1) if n not in l384.CLEARTEXT and len(pages[n - 1]) >= 40]
    cts = {n: np.array([IDX[c] for c in pages[n - 1]], dtype=np.int64)[:args.prefix] for n in targets}
    best = {n: {"score": -1e18} for n in targets}
    total = 0
    for L in range(args.lo, args.hi + 1):
        mats, names = [], []
        for name, a in corpora:
            if len(a) < L:
                continue
            mats.append(np.lib.stride_tricks.sliding_window_view(a, L))
            names.append(name)
        if not mats:
            continue
        K = np.unique(np.concatenate(mats, axis=0), axis=0)
        total += len(K)
        for n in targets:
            ct = cts[n]
            for sign in (-1, 1):
                tile = K[:, np.arange(len(ct)) % L]
                p = (ct[None, :] - tile) % N if sign < 0 else (ct[None, :] + tile) % N
                sc = l384.score_matrix(p, QLOG)
                j = int(np.argmax(sc))
                if sc[j] > best[n]["score"]:
                    best[n] = {"score": float(sc[j]), "z": float((sc[j] - sc.mean()) / sc.std()),
                               "L": L, "sign": sign, "key": l384.translit(K[j]),
                               "head": l384.translit(((ct - tile[j]) % N if sign < 0 else (ct + tile[j]) % N))[:60]}
        print("L=%2d  keys %6d  cum %7d  %5.1fs" % (L, len(K), total, time.time() - t0), flush=True)

    rows = sorted(({**v, "page": n} for n, v in best.items()), key=lambda d: -d["z"])
    for d in rows[:8]:
        print("page %2d  z %5.2f  L %2d sign %+d  key %-24s -> %s"
              % (d["page"], d["z"], d["L"], d["sign"], d["key"], d["head"]), flush=True)
    out = {"slab": args.slab, "lengths": [args.lo, args.hi], "keys": int(total), "null": args.null,
           "corpora": [(n, int(len(a))) for n, a in corpora],
           "best": {str(n): best[n] for n in targets},
           "seconds": round(time.time() - t0, 1)}
    path = os.path.join(HERE, "lane_397_corpora_keys%s.json" % ("_shuffled" if args.null else ""))
    json.dump(out, open(path, "w"), indent=1)
    print("max z %.2f  median z %.2f  (%.1fs)" % (rows[0]["z"], float(np.median([r["z"] for r in rows])),
                                                  time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
