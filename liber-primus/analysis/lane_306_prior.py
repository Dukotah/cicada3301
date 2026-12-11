"""Lane 306: the repair branch has to pay for itself.

Lane 305 showed the two-step search cannot recover a ciphertext it was built for even at 40
restarts: overlap 0.065, and worse, the wrong key it found scored -2.6261 where the true key
scores about -2.75.  The repair branch was free, so a decode could buy bigram fit by
declaring positions repaired - on a short page three free repairs are worth more than the
right key.

That is not a search problem, it is a likelihood problem.  A repair is not free: it happens
only where the natural output would have repeated the previous rune (probability 1/29), and
only about three-quarters of those were repaired (K-STAT-21), so an unconditioned position
is repaired with probability 0.775/29 = 0.0267.  Charging that - log(0.0267) on the repair
branch and - log(0.9733) on the honest one turns the decoder from a fit into a likelihood,
and a likelihood can be maximised.

This lane builds that decoder and asks the only question that matters first: does the true
key now beat every wrong key on a simulated page, at every search budget?
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode  # noqa: E402
from lane_298_repair_simulation import known_plaintext  # noqa: E402

Q = 0.775
P_REPAIR = Q / 29.0
LP_REP = math.log(P_REPAIR)
LP_HON = math.log(1.0 - P_REPAIR)
BUDGETS = [5, 10, 20, 40]


def greedy(c, key, LOG, lp_rep=LP_REP, lp_hon=LP_HON):
    cl = [int(x) for x in c]
    L = len(key)
    j, prev, tot = 0, 0, 0.0
    path = []
    for i, cv in enumerate(cl):
        p = (cv - key[j % L]) % 29
        best = (LOG[prev, p] + lp_hon, p, 1)
        if i > 0 and cv != cl[i - 1]:
            pr = (cl[i - 1] - key[j % L]) % 29
            alt = (LOG[prev, pr] + lp_rep, pr, 2)
            if alt[0] > best[0]:
                best = alt
        tot += best[0]
        prev = best[1]
        j += best[2]
        path.append(prev)
    return tot / max(1, len(cl) - 1), path


def dp(c, key, LOG, beam=6, lp_rep=LP_REP, lp_hon=LP_HON):
    cl = [int(x) for x in c]
    L = len(key)
    states = {(0, 0): (0.0, [])}
    for i, cv in enumerate(cl):
        new = {}
        for (kp, prev), (sc, path) in states.items():
            p = (cv - key[kp % L]) % 29
            ns = sc + LOG[prev, p] + lp_hon
            k2 = ((kp + 1) % L, p)
            if k2 not in new or new[k2][0] < ns:
                new[k2] = (ns, path + [p])
            if i > 0 and cv != cl[i - 1]:
                pr = (cl[i - 1] - key[kp % L]) % 29
                nr = sc + LOG[prev, pr] + lp_rep
                k3 = ((kp + 2) % L, pr)
                if k3 not in new or new[k3][0] < nr:
                    new[k3] = (nr, path + [pr])
        by = {}
        for (kp, prev), v in new.items():
            by.setdefault(kp, []).append((v[0], prev, v[1]))
        states = {}
        for kp, lst in by.items():
            lst.sort(key=lambda t: -t[0])
            for sc, prev, path in lst[:beam]:
                states[(kp, prev)] = (sc, path)
    sc, path = max(states.values(), key=lambda v: v[0])
    return sc / max(1, len(cl) - 1), path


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
        s = greedy(c, key, LOG)[0]
        for _ in range(sweeps):
            improved = False
            for j in range(L):
                cur = key[j]
                for v in range(29):
                    key[j] = v
                    t = greedy(c, key, LOG)[0]
                    if t > s + 1e-9:
                        s, cur, improved = t, v, True
                key[j] = cur
            if not improved:
                break
        sdp, path = dp(c, key, LOG)
        if sdp > best[0]:
            best = (sdp, list(key), path)
    return best


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"q": Q, "p_repair": round(P_REPAIR, 5), "budgets": BUDGETS, "short": {}, "long": {}}

    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    kp = deep["pages"]["14"]["best_key"]
    koan_c = np.array([IDX[ch] for ch in pages[13]], dtype=np.int32)
    koan_plain = dp_decode(koan_c, kp, LOG)[1]
    cq = encode(koan_plain, kp, Q, np.random.RandomState(3301))
    s_true = dp(cq, kp, LOG)[0]
    out["short_true_key_score"] = round(s_true, 4)
    for b in BUDGETS:
        s, key, path = climb(cq, 13, LOG, 3301, b)
        out["short"][b] = {"score": round(s, 4),
                           "overlap": round(sum(1 for a, b2 in zip(path, koan_plain) if a == b2)
                                            / len(koan_plain), 3),
                           "key_slots_right": sum(1 for a, b2 in zip(key, kp) if a == b2)}
        print("short", b, out["short"][b], flush=True)

    long_plain = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=13)]
    cq2 = encode(long_plain, key_true, Q, np.random.RandomState(4242))
    out["long_true_key_score"] = round(dp(cq2, key_true, LOG)[0], 4)
    for b in BUDGETS:
        s, key, path = climb(cq2, 13, LOG, 4242, b)
        out["long"][b] = {"score": round(s, 4),
                          "overlap": round(sum(1 for a, b2 in zip(path, long_plain) if a == b2)
                                           / len(long_plain), 3),
                          "key_slots_right": sum(1 for a, b2 in zip(key, key_true) if a == b2)}
        print("long", b, out["long"][b], flush=True)
    out["max_overlap"] = {"short": max(v["overlap"] for v in out["short"].values()),
                          "long": max(v["overlap"] for v in out["long"].values())}
    out["true_key_wins"] = bool(all(v["overlap"] > 0.7 for v in out["long"].values()))
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_306_prior.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
