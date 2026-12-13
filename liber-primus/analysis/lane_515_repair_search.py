"""Lane 515: turn the exact inverse into a search, and measure what a key search can do with it.

K-INST-138 gave the mechanism an inverse: given the key, a Viterbi over phase with repairs allowed only where
c_i = prev_c - k[j] + k[j+1] returns the cleartext exactly.  Everything downstream - the reopened generator families, the
corpus, the phase chain - needs the same instrument with the key *unknown*.

This lane measures exactly that.  Coordinate ascent on the repair Viterbi's score: at each key position try all twenty-nine
values, keep the best, sweep until no move helps, restart from random keys.  The metric is whether the planted key comes
back (best cyclic rotation agreement), at lengths six, eight and twelve, with the same plants lane 514 used, so the decoder
is the one already shown exact and only the search is new.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_513_gate_fixture import encode_repair, recover  # noqa: E402
from lane_514_repair_hmm import decode_repair  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_515_repair_search.json")


def score(ct, key, QLOG):
    return decode_repair(ct, key, QLOG)[1]


def climb(ct, L, QLOG, restarts=8, sweeps=4, seed=515):
    rng = np.random.default_rng(seed)
    best, best_key = -np.inf, None
    for _ in range(restarts):
        k = rng.integers(0, N, size=L).astype(np.int64)
        cur = score(ct, k, QLOG)
        for _s in range(sweeps):
            moved = False
            for pos in range(L):
                bestv, bestj = cur, -1
                for v in range(N):
                    if v == k[pos]:
                        continue
                    cand = k.copy()
                    cand[pos] = v
                    val = score(ct, cand, QLOG)
                    if val > bestv:
                        bestv, bestj = val, v
                if bestj >= 0:
                    cur, moved = bestv, True
                    k[pos] = bestj
            if not moved:
                break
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
    restarts = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    for L in (6, 8, 12):
        for reps in (0.8, 1.0):
            tag = "%d@%.1f@%d" % (L, reps, restarts)
            if tag in rows:
                continue
            pt = np.asarray(l477.cleartext(240), dtype=np.int64)
            key = np.random.default_rng(5130 + L).integers(0, N, size=L)
            ct, repairs = encode_repair(pt, key, reps=reps, seed=51 + L)
            t0 = time.time()
            val, guess = climb(ct, L, QLOG, restarts=restarts)
            got, _, _ = decode_repair(ct, guess, QLOG)
            rows[tag] = dict(length=L, reps=reps, repairs=len(repairs), restarts=restarts,
                             hit=round(hit_of(guess, key), 3), recovery=round(recover(got, pt), 4),
                             score=round(val, 2), seconds=round(time.time() - t0, 1))
            print("L=%-2d reps %.1f repairs %2d restarts %2d: hit %.2f  recovery %.3f  score %.1f  %.1fs"
                  % (L, reps, len(repairs), restarts, rows[tag]["hit"], rows[tag]["recovery"], val,
                     rows[tag]["seconds"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
