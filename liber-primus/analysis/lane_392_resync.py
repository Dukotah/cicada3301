"""Lane 392: the phase jumps by exactly the interrupter count, and what that does to the phrase family.

Two things follow from K-COR-81 and neither has been checked.  First, arithmetic: if an interrupter costs no key step then the
key index at a rune is its position minus the interrupters before it, so block 3 -- which starts 251 runes into 03.jpg, where
seven interrupters have passed -- must open at key index 244 mod 8 = 4, which is the very phase the independent subset search
landed on.  Second, consequence: the phrase family of K-EX-31 was screened with a rigid phase, so a phrase key on a page
carrying interrupters would have been scored on a decode that goes wrong at the page's first one.  This lane therefore
re-tests the family with a resynchronising beam decoder that may place an interrupter at any transcribed F rune, decides
each one by cumulative quadgram, and reports the best score per block against the same procedure run on permuted keys.

Run: python3 analysis/lane_392_resync.py [--top 300] [--beam 6]
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_384_phrase_keys as l384  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
F_RUNE = 0
OUT = os.path.join(HERE, "lane_392_resync.json")


def rigid_scores(ct, K, sign, QLOG):
    L = K.shape[1]
    tile = K[:, np.arange(len(ct)) % L]
    p = (ct[None, :] - tile) % N if sign < 0 else (ct[None, :] + tile) % N
    return p, l384.score_matrix(p, QLOG)


def quad_at(prev, QLOG):
    """log probability of the four-gram whose last rune is prev[-1]"""
    if len(prev) < 4:
        return 0.0
    a, b, c, d = prev[-4:]
    return float(QLOG[a * N ** 3 + b * N ** 2 + c * N + d])


def beam_resync(ct, key, sign, QLOG, beam=6):
    """decode allowing an interrupter at any F rune, chosen by cumulative quadgram"""
    L = len(key)
    k = np.asarray(key, dtype=np.int64)
    states = [(0.0, 0, [])]                   # score, key index used so far, last few outputs
    for c in ct:
        nxt = []
        for sc, j, prev in states:
            if c == F_RUNE:
                nxt.append((sc + quad_at(prev[-3:] + [c], QLOG), j, (prev + [c])[-3:]))
            out = int((c - k[j % L]) % N) if sign < 0 else int((c + k[j % L]) % N)
            nxt.append((sc + quad_at(prev[-3:] + [out], QLOG), j + 1, (prev + [out])[-3:]))
        nxt.sort(key=lambda s: -s[0])
        states = nxt[:beam]
    return states[0][0] / max(1, len(ct) - 3), states[0][1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=300)
    ap.add_argument("--beam", type=int, default=6)
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--prefix", type=int, default=100)
    args = ap.parse_args()
    t0 = time.time()

    LOG = l384.m264.bigram_table().ravel()
    QLOG = qscreen.quad_table()
    pages = l384.m277.parse_master()
    pool, notes = l384.key_corpus(pages, LOG, qscreen.BIGRAM_NULL)
    if args.shuffle:
        rng0 = np.random.default_rng(770077)
        pool = [(n, a[rng0.permutation(len(a))]) for n, a in pool]
    targets = [n for n in range(1, len(pages) + 1) if n not in l384.CLEARTEXT and len(pages[n - 1]) >= 40]
    cts = {n: np.array([IDX[c] for c in pages[n - 1]], dtype=np.int64)[:args.prefix] for n in targets}

    # stage one: rigid screen over the whole family, keeping the best keys per block
    by_len = {L: np.concatenate([np.lib.stride_tricks.sliding_window_view(a, L) for _, a in pool if len(a) >= L])
              for L in range(8, 81)}
    keep = {n: [] for n in targets}
    for L, K in by_len.items():
        for n in targets:
            ct = cts[n]
            for sign in (-1, 1):
                p, sc = rigid_scores(ct, K, sign, QLOG)
                k = min(args.top, len(sc))
                order = np.argpartition(-sc, k - 1)[:k]
                keep[n].append((sc[order], order, L, sign))
    print("rigid stage done %.1fs" % (time.time() - t0), flush=True)

    # stage two: resynchronising decode of the survivors
    out = {"top": args.top, "beam": args.beam, "shuffle": args.shuffle, "blocks": {}, "keys": {}}
    for n in targets:
        cands = []
        for sc, order, L, sign in keep[n]:
            K = by_len[L]
            cands.extend((float(s), int(o), L, sign) for s, o in zip(sc, order))
        cands.sort(key=lambda c: -c[0])
        cands = cands[:args.top]
        ct = cts[n]
        best = None
        for rigid, o, L, sign in cands:
            key = [int(v) for v in by_len[L][o]]
            sc, used = beam_resync(ct, key, sign, QLOG, args.beam)
            if best is None or sc > best[0]:
                best = (sc, key, sign, L, rigid, used)
        out["blocks"][str(n)] = {"resync": round(best[0], 4), "rigid": round(best[4], 4), "L": best[3],
                                 "sign": best[2], "key_used": int(best[5]), "key": l384.translit(np.array(best[1]))}
        print("block %2d  rigid %.3f  resync %.3f  L %2d  key %s" % (n, best[4], best[0], best[3],
                                                                    out["blocks"][str(n)]["key"][:22]), flush=True)
    vals = [v["resync"] for v in out["blocks"].values()]
    print("resync: max %.4f  mean %.4f  (%.1fs)" % (max(vals), float(np.mean(vals)), time.time() - t0), flush=True)
    json.dump(out, open(OUT.replace(".json", "_shuffled.json" if args.shuffle else ".json"), "w"), indent=1)


if __name__ == "__main__":
    main()
