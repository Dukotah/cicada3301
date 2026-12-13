"""Lane 503d: run both searches in series, because they fail in different places.

K-INST-120 recorded the split: on 03.jpg the cheap search walks past the true key while the screen-guided ascent walks
straight to it, and on the long lengths it is the ascent that cannot get there at any affordable budget.  So the
instrument this lane tests is the pair used in series - many cheap restarts for reach, then the ascent on the best key
for precision, then one more pass of exact key updates - and the question is what it buys per minute:

    * does it recover 03.jpg's key where the cheap search alone does not,
    * does it decide the fifteen-rune plant at a budget the ascent alone never reaches,
    * and what does the pair cost, in seconds, at each length.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_409_deletions as l409  # noqa: E402
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402
from lane_503_em_climb import climb_em, decode_align, hit_of, polish  # noqa: E402
from lane_496_fbare_lengths import SHORTLIST  # noqa: E402

PATH = os.path.join(HERE, "lane_503d_hybrid.json")
N = 29


def ascend(ct, key, QLOG, screen, sweeps=2, shortlist=SHORTLIST):
    """The old search's move, run once from a given key: screen all 29 values per position, exact-score the best few."""
    k = np.asarray(key, dtype=np.int64).copy()
    L = len(k)
    cur = float(decode_fbare(ct, [int(x) for x in k], QLOG)[1])
    for _s in range(sweeps):
        for pos in range(L):
            cand = np.repeat(k[None, :], N, axis=0)
            cand[:, pos] = np.arange(N)
            sc = screen(ct, cand.astype(np.int32))
            for j in np.argsort(-sc)[:shortlist]:
                val = float(decode_fbare(ct, [int(x) for x in cand[j]], QLOG)[1])
                if val > cur:
                    cur, k = val, cand[j].copy()
    return cur, k


def climb_hybrid(ct, L, QLOG, restarts=256, sweeps=2, seed=503):
    """Cheap restarts for reach, then the ascent on the winner, then exact key updates again."""
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    t0 = time.time()
    val0, key0 = climb_em(ct, L, QLOG, restarts=restarts, seed=seed)
    t_em = time.time() - t0
    t1 = time.time()
    val1, key1 = ascend(ct, key0, QLOG, screen, sweeps=sweeps)
    t_asc = time.time() - t1
    t2 = time.time()
    best, best_key = max([(val0, key0), (val1, key1)], key=lambda p: p[0])
    for _o in range(4):
        cur, phi, kind = decode_align(ct, best_key, QLOG)
        k2 = polish(ct, best_key, QLOG, phi, kind)
        val2, _, _ = decode_align(ct, k2, QLOG)
        if val2 <= cur + 1e-9:
            break
        best, best_key = val2, k2
    t_pol = time.time() - t2
    return best, [int(x) for x in best_key], dict(em=round(t_em, 1), ascend=round(t_asc, 1),
                                                  polish=round(t_pol, 1), total=round(time.time() - t0, 1))


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    restarts = int(sys.argv[1]) if len(sys.argv) > 1 else 256

    from lp import corpus, gematria as gp
    for label, keyword in [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]:
        tag = "solved_%s@%d" % (label, restarts)
        if tag in rows:
            continue
        page = corpus.page_by_label(label)
        runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
        ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
        key = [int(x) for x in gp.keyword_to_indices(keyword)]
        val, guess, times = climb_hybrid(ct, len(key), QLOG, restarts=restarts)
        rows[tag] = dict(page=label, length=len(key), score=round(val, 2), hit=round(hit_of(guess, key), 3),
                         times=times)
        print("%s L=%d hybrid: score %.2f hit %.2f  %s  %s"
              % (label, len(key), val, rows[tag]["hit"], times, guess), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)

    pt = l477.cleartext(240)
    for L in (12, 14, 15):
        tag = "plant_%d@%d" % (L, restarts)
        if tag in rows:
            continue
        rng = np.random.default_rng(4980 + L)
        key = rng.integers(0, N, size=L)
        spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4990 + L), interrupters=spots,
                                      drop_rate=0.034), dtype=np.int64)
        val, guess, times = climb_hybrid(ct, L, QLOG, restarts=restarts)
        rows[tag] = dict(length=L, len=int(len(ct)), score=round(float(val), 2),
                         hit=round(hit_of(guess, key), 3), times=times)
        print("plant L=%-2d hybrid: score %9.2f hit %.2f  %s"
              % (L, val, rows[tag]["hit"], times), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
