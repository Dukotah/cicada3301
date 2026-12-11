"""Lane 307: staged search - ordinary keys first, repair model second.

Lane 306 charged the repair branch a proper prior, and the true key does score best
(-3.01 on the long simulation against -4.01 for the best thing coordinate ascent could find),
but the ascent still cannot reach it: the greedy scorer that guides the climb does not see
the repair, so it wanders.  Raising the budget does not help (lane 305: 40 restarts, nothing).

The page, though, is only about 3.7% corrupted, so an ordinary Vigenere search - the one that
recovers the koan pages to 12 of 13 slots - should land near the true key even with repairs in
place.  This lane tests that two-stage route:

  1. ordinary search (no repair branch, lane 289's decoder) for the key;
  2. refine that key under the repair likelihood (lane 306's DP), slot by slot, by dynamic
     program rather than by the greedy scorer.

Measure on the two-step simulation: overlap and key slots after stage 1, and after stage 2.
If stage 2 lifts a stage-1 key to the true plaintext, the repair model becomes searchable and
every corpus negative from lane 300 and 304 can be redone properly.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode, greedy_decode  # noqa: E402
from lane_298_repair_simulation import known_plaintext  # noqa: E402
from lane_306_prior import dp as dp_prior, encode  # noqa: E402

Q = 0.775
L = 13


def climb_plain(c, LOG, seed, restarts=8, sweeps=2):
    rng = np.random.RandomState(seed)
    best = (-1e9, None, None)
    for _ in range(restarts):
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
        sdp, path = dp_decode(c, key, LOG)
        if sdp > best[0]:
            best = (sdp, list(key), path)
    return best


def refine(c, key, LOG, sweeps=3):
    key = list(key)
    s, path = dp_prior(c, key, LOG)
    for _ in range(sweeps):
        improved = False
        for j in range(L):
            cur = key[j]
            for v in range(29):
                if v == cur:
                    continue
                key[j] = v
                t, p2 = dp_prior(c, key, LOG)
                if t > s + 1e-9:
                    s, cur, path, improved = t, v, p2, True
            key[j] = cur
        if not improved:
            break
    return key, s, path


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    out = {"q": Q, "runs": {}}
    pages = m277.parse_master()
    IDX = m277.IDX

    cases = {}
    long_plain = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=L)]
    cases["long_two_step"] = (long_plain, key_true,
                              encode(long_plain, key_true, Q, np.random.RandomState(4242)))
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    kp = deep["pages"]["14"]["best_key"]
    koan_plain = dp_decode(np.array([IDX[ch] for ch in pages[13]], dtype=np.int32), kp, LOG)[1]
    cases["short_two_step"] = (koan_plain, kp,
                               encode(koan_plain, kp, Q, np.random.RandomState(3301)))

    for name, (plain, kt, cq) in cases.items():
        s1, key1, path1 = climb_plain(cq, LOG, 4242, restarts=10, sweeps=2)
        ov1 = sum(1 for a, b in zip(path1, plain) if a == b) / len(plain)
        key2, s2, path2 = refine(cq, key1, LOG)
        ov2 = sum(1 for a, b in zip(path2, plain) if a == b) / len(plain)
        outc = {"len": len(plain), "stage1": {"score": round(s1, 4), "overlap": round(ov1, 3),
                                              "key_slots_right": sum(1 for a, b in zip(key1, kt) if a == b)},
                "stage2": {"score": round(s2, 4), "overlap": round(ov2, 3),
                           "key_slots_right": sum(1 for a, b in zip(key2, kt) if a == b)},
                "true_key_reference": {"score": round(dp_prior(cq, kt, LOG)[0], 4)}}
        out["runs"][name] = outc
        print(name, json.dumps(outc, ensure_ascii=False), flush=True)
    out["staging_works"] = bool(all(v["stage2"]["overlap"] > 0.7 for v in out["runs"].values()))
    print("staging_works", out["staging_works"])
    with open(os.path.join(m264.LP, "analysis", "lane_307_staged.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
