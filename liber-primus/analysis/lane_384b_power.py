"""Lane 384b: how well does the quadgram screen rank a phrase key that is really there?

Stage one of the phrase-key test is a rune-quadgram score on a hundred-rune prefix, and the first control said the true key
of a planted phrase enciphers to only z = 2.45 (rank 36 of 1 914) -- useless.  The sign was wrong in that control, but the
number was close to what a hundred runes can give, so the question is worth asking properly before spending the sweep:
with the sign right, how far above the family does a true phrase key stand, as a function of prefix length, and does the
windowed best-of-shifts score the ladder uses beat a flat mean?

Planted at three lengths (8, 13, 40) in both signs against the whole 2 000-substring family, scored flat and windowed,
prefix 100 / 200 / 300 runes.  Everything is deterministic and cheap: the answer decides the stage-one bar.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_384_phrase_keys as l384  # noqa: E402

N = 29


def flat_score(ct, K, sign, QLOG):
    L = K.shape[1]
    tile = K[:, np.arange(len(ct)) % L]
    p = (ct[None, :] - tile) % N if sign < 0 else (ct[None, :] + tile) % N
    return l384.score_matrix(p, QLOG)


def win_score(ct, K, sign, QLOG, W=25, shifts=(0, 1)):
    L = K.shape[1]
    out = None
    n = len(ct)
    for start in range(0, max(1, n - W + 1), W):
        seg = ct[start:start + W]
        best = np.full(K.shape[0], -1e18)
        for sh in shifts:
            a = start + sh
            tile = K[:, (a + np.arange(W)) % L]
            p = (seg[None, :] - tile) % N if sign < 0 else (seg[None, :] + tile) % N
            q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (q - l384.qscreen.QUAD_NULL[0]) / l384.qscreen.QUAD_NULL[1])
        out = best if out is None else out + best
    return out


def main():
    LOG = l384.m264.bigram_table().ravel()
    QLOG = l384.qscreen.quad_table()
    pages = l384.m277.parse_master()
    pool, notes = l384.key_corpus(pages, LOG, l384.qscreen.BIGRAM_NULL)
    rc = {n: a for n, a in pool}
    rows = []
    for src, dst in [(9, 4), (10, 4), (11, 9), (12, 4)]:
        if src not in rc or dst not in rc:
            continue
        pl = rc[dst]
        for L in (8, 13, 40):
            if len(rc[src]) < L + 60:
                continue
            for shift0 in (37, 60):
                k = rc[src][shift0:shift0 + L]
                if len(k) < L:
                    continue
                ct = (pl - k[np.arange(len(pl)) % L]) % N
                K = np.concatenate([np.lib.stride_tricks.sliding_window_view(a, L) for _, a in pool if len(a) >= L])
                true = int(np.where((K == k).all(axis=1))[0][0])
                for prefix in (100, 200, 300):
                    if len(ct) < prefix:
                        continue
                    c = ct[:prefix]
                    for sign in (-1, 1):
                        for name, fn in (("flat", flat_score), ("win", win_score)):
                            sc = fn(c, K, sign, QLOG)
                            rank = int(1 + (sc > sc[true]).sum())
                            z = float((sc[true] - sc.mean()) / sc.std())
                            rows.append({"src": src, "dst": dst, "L": L, "off": shift0, "prefix": prefix,
                                         "sign": sign, "mode": name, "rank": rank, "of": int(len(sc)),
                                         "z": round(z, 2), "top1_z": round(float((sc.max() - sc.mean()) / sc.std()), 2)})
                            print(json.dumps(rows[-1]), flush=True)
    good = [r for r in rows if r["sign"] == 1]
    for mode in ("flat", "win"):
        for prefix in (100, 200, 300):
            sel = [r for r in good if r["mode"] == mode and r["prefix"] == prefix]
            if sel:
                print("mode=%s prefix=%3d  median rank %g of %d  median z %.2f  top1 in %d/%d"
                      % (mode, prefix, np.median([r["rank"] for r in sel]), sel[0]["of"],
                         np.median([r["z"] for r in sel]),
                         sum(r["rank"] == 1 for r in sel), len(sel)), flush=True)
    json.dump(rows, open(os.path.join(HERE, "lane_384b_power.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
