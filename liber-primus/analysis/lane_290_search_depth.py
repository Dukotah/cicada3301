"""Lane 290: does the control page give up its key at all?

Lane 289 could not recover FIRFUMFERENFE by coordinate ascent from two seeds: it stuck
at -3.43 against -2.75 for the true key.  A search that cannot find a key we know is
there cannot produce a negative on LP2 that means anything, so this lane pushes the
search hard on the control page only, and nothing else: random restarts with an
early exit, and simulated annealing, both scored by the escape-aware decoder.

If some restart reaches -2.8 or better, the search is usable and the same procedure
can be pointed at the unsolved pages.  If nothing does, the negative stays unproven.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_289_key_search import dp_decode, greedy_decode, render  # noqa: E402

TARGET = -2.85


def restarts(c, L, LOG, n, sweeps):
    rng = np.random.RandomState(3301)
    best = (-1e9, None)
    hits = 0
    for _ in range(n):
        key = [int(rng.randint(29)) for _ in range(L)]
        s = greedy_decode(c, key, LOG)[0]
        for _ in range(sweeps):
            improved = False
            for j in range(L):
                cur = key[j]
                for v in range(29):
                    key[j] = v
                    t = greedy_decode(c, key, LOG)[0]
                    if t > s + 1e-9:
                        s, cur, improved = t, v, True
                key[j] = cur
            if not improved:
                break
        if s > best[0]:
            best = (s, list(key))
        if s > TARGET:
            hits += 1
            break
    return best, hits


def anneal(c, L, LOG, iters, seed):
    rng = np.random.RandomState(seed)
    key = [int(rng.randint(29)) for _ in range(L)]
    cur = greedy_decode(c, key, LOG)[0]
    best = (cur, list(key))
    T0, T1 = 0.35, 0.01
    for i in range(iters):
        T = T0 * (T1 / T0) ** (i / iters)
        j = int(rng.randint(L))
        old = key[j]
        key[j] = int(rng.randint(29))
        s = greedy_decode(c, key, LOG)[0]
        if s >= cur or rng.rand() < np.exp((s - cur) / T):
            cur = s
            if s > best[0]:
                best = (s, list(key))
        else:
            key[j] = old
        if best[0] > TARGET:
            break
    return best


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    c = np.array([IDX[ch] for ch in pages[12]], dtype=np.int32)
    key_true = m285.to_idx("FIRFUMFERENFE")
    s_true, path_true = dp_decode(c, key_true, LOG)
    out = {"runes": int(len(c)), "true_key": key_true, "true_dp": round(s_true, 4),
           "target": TARGET, "true_text": render(path_true[:70])}

    (s1, k1), hits = restarts(c, 13, LOG, 40, 3)
    sdp1, p1 = dp_decode(c, k1, LOG)
    out["restarts"] = {"greedy": round(s1, 4), "dp": round(sdp1, 4), "key": k1,
                       "hit": bool(s1 > TARGET), "text": render(p1[:70])}
    (s2, k2) = anneal(c, 13, LOG, 4000, 3301)
    sdp2, p2 = dp_decode(c, k2, LOG)
    out["anneal"] = {"greedy": round(s2, 4), "dp": round(sdp2, 4), "key": k2,
                     "hit": bool(s2 > TARGET), "text": render(p2[:70])}
    out["any_hit"] = bool(out["restarts"]["hit"] or out["anneal"]["hit"])
    out["recovered_true_key"] = bool(k1 == key_true or k2 == key_true)
    out["best_dp"] = max(out["restarts"]["dp"], out["anneal"]["dp"])
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_290_search_depth.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
