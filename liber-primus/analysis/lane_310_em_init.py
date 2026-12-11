"""Lane 310: the same EM, started where the information actually is.

Lane 309 ran forward-backward EM from random keys and stayed at overlap 0.04-0.15 on its own
simulations: a diffuse posterior over 377 states with a random key is a bad place to start, and
EM converges to a local optimum.

The information that does exist is in the columns.  A repair is rare (2.7% of positions), so
positions i congruent to j modulo the key length are, for the most part, still enciphered with
key slot j - only a minority sit one slot to the side.  That is exactly lane 288's estimator,
which recovered 12 of 13 slots on the *unrepaired* koan page, and it costs nothing.  Whether it
survives the repair is the question: a handful of shifted positions per column, against about
17 positions per column per page.

So this lane starts EM from the column estimate instead of from noise, on the two simulations
where the answer is known, and reports the starting key, the key after EM, and the overlap.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode  # noqa: E402
from lane_298_repair_simulation import known_plaintext  # noqa: E402
from lane_306_prior import encode, dp as dp_prior  # noqa: E402
from lane_309_em import em  # noqa: E402

Q = 0.775
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]


def ref_unigrams():
    pages = m277.parse_master()
    IDX = m277.IDX
    seq = []
    for pi in CLEARTEXT_PAGES:
        seq += [IDX[ch] for ch in pages[pi - 1]]
    counts = np.bincount(np.array(seq, dtype=np.int32), minlength=29) + 0.5
    return np.log(counts / counts.sum())


def column_key(c, L, UNI):
    key = []
    for j in range(L):
        col = c[j::L]
        best_v, best_s = 0, -1e18
        for v in range(29):
            s = float(UNI[(col - v) % 29].sum())
            if s > best_s:
                best_s, best_v = s, v
        key.append(best_v)
    return key


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    UNI = ref_unigrams()
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"q": Q, "runs": {}}
    Ls = [11, 13]

    long_plain = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=13)]
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    kp = deep["pages"]["14"]["best_key"]
    koan_c = np.array([IDX[ch] for ch in pages[13]], dtype=np.int32)
    koan_plain = dp_decode(koan_c, kp, LOG)[1]
    cases = {
        "short_two_step": (koan_plain, kp, encode(koan_plain, kp, Q, np.random.RandomState(3301))),
        "long_two_step": (long_plain, key_true,
                          encode(long_plain, key_true, Q, np.random.RandomState(4242))),
    }
    for name, (plain, kt, cq) in cases.items():
        rows = {}
        for L in Ls:
            K0 = column_key(cq, L, UNI)
            start_slots = sum(1 for a, b in zip(K0, kt[:L]) if a == b) if L == len(kt) else None
            if L == len(kt):
                K, s, path, hist = em(cq, K0, LOG)
                ov = sum(1 for a, b in zip(path, plain) if a == b) / len(plain)
                rows[L] = {"start_slots": start_slots,
                           "after_slots": sum(1 for a, b in zip(K, kt) if a == b),
                           "overlap": round(ov, 3), "score": round(s, 4),
                           "true_key_score": round(dp_prior(cq, kt, LOG)[0], 4)}
            else:
                K, s, path, hist = em(cq, K0, LOG)
                ov = sum(1 for a, b in zip(path, plain) if a == b) / len(plain)
                rows[L] = {"overlap": round(ov, 3), "score": round(s, 4)}
            print(name, L, rows[L], flush=True)
        out["runs"][name] = rows
    out["em_from_columns"] = {k: v.get(13, {}).get("overlap") for k, v in out["runs"].items()}
    print(json.dumps(out["em_from_columns"], ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_310_em_init.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
