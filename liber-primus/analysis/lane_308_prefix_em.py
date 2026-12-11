"""Lane 308: breaking in at the one place the phase is clean, then EM.

Lane 307 showed both ordinary and staged searches fail on a repaired page: an ordinary search
gets about 27 runes right and then dies, because the first repair shifts the key phase and
never comes back.

That is a statement about where to start, not about what is possible.  Before the first repair
the phase is honest - the mean waiting time to the first collision for a uniform stream is 29
runes - so the first ~25 runes of a page are an ordinary Vigenere text, and a key of length 13
appears twice in them.  This lane:

  1. searches the key on the first P runes only, for P = 20, 26, 32, and reports the slots it
     gets right on the two-step simulation (the "clean prefix" premise);
  2. takes the best prefix key and runs expectation-maximisation over the whole page with
     lane 306's repair likelihood as the E step and a slot-by-slot maximisation as the M step,
     twenty rounds, reporting overlap each round.

If the prefix key is already right and EM keeps it, the repair model is searchable and every
negative obtained without it can be redone.  If the prefix is not enough, that is worth
knowing too: it says the repairs come earlier than the collision statistics suggest.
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
PREFIXES = [20, 26, 32]
ROUNDS = 20


def climb(c, LOG, seed, restarts=20, sweeps=3):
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


def em(c, key, LOG, rounds=ROUNDS):
    """E: best repair-aware path under the prior.  M: each slot takes the shift it actually saw."""
    key = list(key)
    hist = []
    for _ in range(rounds):
        s, path = dp_prior(c, key, LOG)
        slots = [dict() for _ in range(L)]
        kp = 0
        for i in range(len(c)):
            repaired = bool(i > 0 and int(c[i]) != int(c[i - 1])
                            and path[i] == (int(c[i - 1]) - key[kp % L]) % 29
                            and path[i] != (int(c[i]) - key[kp % L]) % 29)
            sh = (int(c[i]) - path[i]) % 29
            slots[kp % L][sh] = slots[kp % L].get(sh, 0) + 1
            kp += 2 if repaired else 1
        new = [max(d.items(), key=lambda kv: kv[1])[0] if d else key[j]
               for j, d in enumerate(slots)]
        hist.append(round(dp_prior(c, new, LOG)[0], 4))
        if new == key:
            key = new
            break
        key = new
    s, path = dp_prior(c, key, LOG)
    return key, s, path, hist


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"q": Q, "prefixes": PREFIXES, "runs": {}}

    long_plain = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=L)]
    cases = {"long_two_step": (long_plain, key_true,
                               encode(long_plain, key_true, Q, np.random.RandomState(4242)))}
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    kp = deep["pages"]["14"]["best_key"]
    koan_plain = dp_decode(np.array([IDX[ch] for ch in pages[13]], dtype=np.int32), kp, LOG)[1]
    cases["short_two_step"] = (koan_plain, kp,
                               encode(koan_plain, kp, Q, np.random.RandomState(3301)))

    for name, (plain, kt, cq) in cases.items():
        row = {"len": len(plain), "prefix": {}, "em": {}}
        best_prefix = None
        for P in PREFIXES:
            cut = min(P, len(cq))
            s, key, path = climb(cq[:cut], LOG, 3301 + P)
            slots = sum(1 for a, b in zip(key, kt) if a == b)
            row["prefix"][str(P)] = {"score": round(s, 4), "key_slots_right": slots, "key": key}
            if best_prefix is None or slots > best_prefix[1]:
                best_prefix = (key, slots)
        key, s, path, hist = em(cq, best_prefix[0], LOG)
        row["em"] = {"start_slots": best_prefix[1],
                     "key_slots_right": sum(1 for a, b in zip(key, kt) if a == b),
                     "overlap": round(sum(1 for a, b in zip(path, plain) if a == b)
                                      / len(plain), 3),
                     "score_hist": hist}
        row["true_key_score"] = round(dp_prior(cq, kt, LOG)[0], 4)
        out["runs"][name] = row
        print(name, json.dumps({k: row[k] for k in ("prefix", "em")}, ensure_ascii=False)[:400],
              flush=True)
    out["prefix_works"] = {k: max(v["prefix"][str(P)]["key_slots_right"] for P in PREFIXES)
                           for k, v in out["runs"].items()}
    out["em_works"] = {k: v["em"]["overlap"] for k, v in out["runs"].items()}
    print(json.dumps({"prefix": out["prefix_works"], "em": out["em_works"]}, ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_308_prefix_em.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
