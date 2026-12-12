"""Lane 410: two and three of the book's own thematic words as a single key.

K-COR-47 excludes the forty-six words this puzzle uses in its own text as keys, one at a time, and K-EX-32 excludes every
substring of the book's cleartext, which covers phrases that appear verbatim.  What neither covers is a key made by joining
words that never stand next to each other in the book - DIVINITY CIRCUMFERENCE, PRIMES TOTIENT WISDOM - which is exactly the
style of the two keys the book does state, since FIRFUMFERENFE is "the circumference" and DIVINITY is one word.

So take the forty-one thematic words the repo collected for this purpose, form every ordered pair and triple whose joined
length is 8 to 40 runes, and score them in both signs on every unsolved block with pscreen's two-window screen on the
book-register mixture.  The matched null permutes each key's runes, keeping lengths and count, and the whole sweep is run
twice so the comparison is like for like.

Run: python3 analysis/lane_410_wordpairs.py [--pages N] [--null]
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX
LP = os.path.dirname(HERE)


def words():
    path = os.path.join(LP, "data", "keys", "thematic.txt")
    out = []
    for line in open(path, encoding="utf-8"):
        w = "".join(ch for ch in line.strip().upper() if ch.isalpha())
        if w:
            idx = l384.names_to_idx(w)
            if len(idx):
                out.append(idx)
    return out


def family(ws, lo=8, hi=40):
    keys = []
    for a in ws:
        for b in ws:
            k = np.concatenate([a, b])
            if lo <= len(k) <= hi:
                keys.append(k)
    for a in ws:
        for b in ws:
            for c in ws:
                k = np.concatenate([a, b, c])
                if lo <= len(k) <= hi:
                    keys.append(k)
    uniq = {}
    for k in keys:
        uniq[tuple(int(x) for x in k)] = k
    return list(uniq.values())


def score_sign(ct, keys, QLOG, sign=-1, windows=2, window=25):
    """pscreen's two-window screen with the sign of the decode exposed"""
    import qscreen
    qm, qs = qscreen.QUAD_NULL
    c = np.asarray(ct, dtype=np.int64)
    L = keys.shape[1]
    total = np.zeros(keys.shape[0])
    used = 0
    for start in range(0, max(1, len(c) - window + 1), window):
        seg = c[start:start + window]
        if len(seg) < 4:
            break
        best = np.full(keys.shape[0], -1e18)
        for ph in range(L):
            pos = (ph + np.arange(len(seg))) % L
            p = (seg[None, :] - keys[:, pos]) % N if sign < 0 else (seg[None, :] + keys[:, pos]) % N
            q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (q - qm) / qs)
        total += best
        used += 1
        if used >= windows:
            break
    return total


def group_by_length(keys):
    buckets = {}
    for k in keys:
        buckets.setdefault(len(k), []).append(k)
    return {L: np.stack(v) for L, v in buckets.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=0)
    ap.add_argument("--null", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    QLOG = pscreen.mixture()
    ws = words()
    keys = family(ws)
    if args.null:
        rng = np.random.default_rng(41)
        keys = [k[rng.permutation(len(k))] for k in keys]
    buckets = group_by_length(keys)
    print("%d thematic words, %d keys in %d length classes (8..40)" % (len(ws), len(keys), len(buckets)), flush=True)

    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    targets = [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 40]
    if args.pages:
        targets = targets[:args.pages]
    out = {"keys": len(keys), "null": args.null, "pages": {}}
    best_overall = []
    for n in targets:
        ct = np.array([IDX[c] for c in pages[n - 1] if c in IDX], dtype=np.int64)
        best = (-1e18, None, None)
        top = []
        for L, K in buckets.items():
            for sign in (-1, 1):
                sc = score_sign(ct, K, QLOG, sign=sign)
                j = int(np.argmax(sc))
                cand = (float(sc[j]), L, sign, tuple(int(x) for x in K[j]))
                top.append(cand)
                if cand[0] > best[0]:
                    best = (cand[0], cand[1], cand[2], cand[3])
        top.sort(reverse=True)
        out["pages"][str(n)] = {"best": best[0], "L": best[1], "sign": best[2],
                                "key": l384.translit(np.array(best[3])) if len(best) > 3 else None}
        best_overall.append((best[0], n, best[1], best[2], l384.translit(np.array(best[3]))))
        if len(best_overall) % 10 == 0:
            print("  %d pages  %.0fs" % (len(best_overall), time.time() - t0), flush=True)
    best_overall.sort(reverse=True)
    print("\ntop blocks:" if args.null else "\ntop blocks (real family):", flush=True)
    for sc, n, L, sign, k in best_overall[:6]:
        print("  page %2d  score %7.2f  L %2d sign %+d  %s" % (n, sc, L, sign, k), flush=True)
    print("max %.2f  median %.2f  (%.0fs)" % (best_overall[0][0],
                                               float(np.median([b[0] for b in best_overall])), time.time() - t0), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_410_wordpairs%s.json" % ("_null" if args.null else "")), "w"), indent=1)


if __name__ == "__main__":
    main()
