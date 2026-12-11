"""Lane 305: how much search does the two-step repair model need before its negatives count?

Lane 304 ran the key search in which a repair also costs a key step, on 6 restarts and 3
sweeps, and got nothing on the corpus - but its own control failed too: on a simulated
two-step ciphertext the search recovered 0.051 of the plaintext, so the run had no power and
its negative means nothing.  Lane 290 already showed this exact failure mode: 3 restarts
found nothing on the koan page where 40 found the key to 12 of 13 slots.

This lane measures the power curve instead of guessing: the same simulated two-step
ciphertext, searched at 5, 10, 20 and 40 restarts, on the short page (93 runes) and on the
long concatenation (1 096 runes).  The number that matters is the smallest budget at which
the true plaintext comes back, because every corpus negative has to be run at or above it.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode  # noqa: E402
from lane_304_key_two_step import dp_repair2, greedy_repair2  # noqa: E402
from lane_298_repair_simulation import known_plaintext  # noqa: E402

Q = 0.775
BUDGETS = [5, 10, 20, 40]


def encode(plain, key, q, rng):
    out, s = [], 0
    for p in plain:
        c = (p + key[s % len(key)]) % 29
        s += 1
        if out and c == out[-1] and rng.rand() < q:
            c = (out[-1] + 1 + int(rng.randint(28))) % 29
            s += 1
        out.append(c)
    return np.array(out, dtype=np.int32)


def climb(c, L, LOG, seed, restarts, sweeps=3):
    rng = np.random.RandomState(seed)
    best = (-1e9, None, None)
    for _ in range(restarts):
        key = [int(rng.randint(29)) for _ in range(L)]
        s = greedy_repair2(c, key, LOG)[0]
        for _ in range(sweeps):
            improved = False
            for j in range(L):
                cur = key[j]
                for v in range(29):
                    key[j] = v
                    t = greedy_repair2(c, key, LOG)[0]
                    if t > s + 1e-9:
                        s, cur, improved = t, v, True
                key[j] = cur
            if not improved:
                break
        sdp, path = dp_repair2(c, key, LOG)
        if sdp > best[0]:
            best = (sdp, list(key), path)
    return best


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"q": Q, "budgets": BUDGETS, "short": {}, "long": {}}

    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    kp = deep["pages"]["14"]["best_key"]
    koan_c = np.array([IDX[ch] for ch in pages[13]], dtype=np.int32)
    koan_plain = dp_decode(koan_c, kp, LOG)[1]
    cq = encode(koan_plain, kp, Q, np.random.RandomState(3301))
    for b in BUDGETS:
        s, key, path = climb(cq, 13, LOG, 3301, b)
        out["short"][b] = {"score": round(s, 4),
                           "overlap": round(sum(1 for a, b2 in zip(path, koan_plain) if a == b2)
                                            / len(koan_plain), 3),
                           "key_slots_right": sum(1 for a, b2 in zip(key, kp) if a == b2)}

    long_plain = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=13)]
    cq2 = encode(long_plain, key_true, Q, np.random.RandomState(4242))
    for b in BUDGETS:
        s, key, path = climb(cq2, 13, LOG, 4242, b)
        out["long"][b] = {"score": round(s, 4),
                          "overlap": round(sum(1 for a, b2 in zip(path, long_plain) if a == b2)
                                           / len(long_plain), 3),
                          "key_slots_right": sum(1 for a, b2 in zip(key, key_true) if a == b2)}
        print("long", b, out["long"][b], flush=True)
    short_ok = max(v["overlap"] for v in out["short"].values())
    long_ok = max(v["overlap"] for v in out["long"].values())
    out["max_overlap"] = {"short": short_ok, "long": long_ok}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_305_power.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
