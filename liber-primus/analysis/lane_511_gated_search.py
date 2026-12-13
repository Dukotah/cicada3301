"""Lane 511: search under the mechanism the solved pages and the doublet arithmetic actually describe.

Everything the map has searched with optimises an objective that carries slack: a drop may land anywhere at 3.4 per cent,
and on a short block that freedom is enough to make a shuffle score above a real block (K-INST-128).  Lanes 508 and 509
took the slack away - the solved pages need one dropped key rune in 713 positions, and the corpus's doublets are 0.197 of
what a uniform stream gives, which is a repaired repeat rather than a deleted rune (K-INST-129, K-INST-132).

Under that mechanism a decode is a plain function of the key: walk the key, decode c_i - key[j], and if the output would
repeat the previous rune, the encipherer advanced the key twice instead.  That costs one pass, so a whole key can be scored
in tens of microseconds where the dynamic program costs milliseconds - which buys a thousand-fold more restarts, and at
length twenty a search that the DP could never afford.

This lane builds the encoder that goes with the decoder, so the power test is honest: a plant is enciphered with the
repair rule itself, then recovered by coordinate ascent on the gated score alone, with no dynamic program anywhere.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if os.path.join(os.path.dirname(HERE), "src") not in sys.path:
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_510_gated import decode, score_seq  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_511_gated_search.json")


def encode(pt, key, reps=0.807):
    """encipher with the repair: when the output would repeat, advance the key twice (with probability `reps`)"""
    L = len(key)
    phi, out = 0, []
    rng = np.random.default_rng(enc_seed(key, pt))
    for p in pt:
        c = (int(p) + int(key[phi % L])) % N
        if out and c == out[-1] and rng.random() < reps:
            phi += 1
            c = (int(p) + int(key[phi % L])) % N
        out.append(c)
        phi += 1
    return np.asarray(out, dtype=np.int64)


def enc_seed(key, pt):
    return 1000003 * int(np.sum(key)) + int(len(pt))


def climb_gated(ct, L, QLOG, restarts=256, sweeps=6, seed=511):
    """coordinate ascent on the zero-freedom objective; nothing but the key is free"""
    rng = np.random.default_rng(seed)
    best, best_key = -np.inf, None
    for _ in range(restarts):
        k = rng.integers(0, N, size=L).astype(np.int64)
        cur = score_seq(decode(ct, k)[0], QLOG)
        for _s in range(sweeps):
            for pos in range(L):
                cand = np.repeat(k[None, :], N, axis=0)
                cand[:, pos] = np.arange(N)
                bestv, bestj = cur, -1
                for j in range(N):
                    v = score_seq(decode(ct, cand[j])[0], QLOG)
                    if v > bestv:
                        bestv, bestj = v, j
                if bestj >= 0:
                    cur, k = bestv, cand[bestj].copy()
        if cur > best:
            best, best_key = cur, k.copy()
    return float(best), [int(x) for x in best_key]


def hit_of(guess, key):
    g, k = np.asarray(guess), np.asarray(key)
    return float(max(np.mean(np.roll(g, s) == k) for s in range(len(k))))


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    restarts = int(sys.argv[1]) if len(sys.argv) > 1 else 64
    lengths = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "8,12,16,20").split(",")]
    pt = l477.cleartext(240)
    for L in lengths:
        tag = "%d@%d" % (L, restarts)
        if tag in rows:
            continue
        rng = np.random.default_rng(5110 + L)
        key = rng.integers(0, N, size=L)
        ct = encode(pt, key)
        t0 = time.time()
        val, guess = climb_gated(ct, L, QLOG, restarts=restarts)
        null_val, _ = climb_gated(ct.copy(), L, QLOG, restarts=max(8, restarts // 8), seed=999)
        rows[tag] = dict(length=L, len=int(len(ct)), score=round(val, 4), null_score=round(null_val, 4),
                         hit=round(hit_of(guess, key), 3), restarts=restarts,
                         seconds=round(time.time() - t0, 1))
        print("L=%-2d len=%3d restarts %3d: score %.4f  hit %.2f  %.1fs"
              % (L, len(ct), restarts, val, rows[tag]["hit"], rows[tag]["seconds"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
