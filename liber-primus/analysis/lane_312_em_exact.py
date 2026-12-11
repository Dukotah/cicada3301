"""Lane 312: the EM that should have been written first - true log-sum-exp posteriors.

Lane 309 called itself forward-backward but propagated max instead of log-sum-exp, so its
"posterior" was really a best-path score and the M step was re-estimating from something that is
not a probability; lane 310 started that from the column estimate and got nowhere.  The
distinction matters: the whole reason to move from Viterbi to EM is that the repair positions
are unknown correlations, and a best path commits to one early repair and drags everything after
it.

This is the real thing.  The state is (key phase, previous plaintext); a transition emits exactly
one rune, so for each phase there is exactly one honest successor state and one repaired one -

    honest: p = c(i) - K[kp]      -> phase kp+1, weight log P(prev -> p) + log 0.9733
    repair: p = c(i-1) - K[kp]    -> phase kp+2, weight log P(prev -> p) + log 0.0267

- which makes alpha and beta small: per position and phase, one log-sum-exp over the 29 previous
runes.  Then gamma is a true posterior and the M step maximises an expected log-likelihood.

Controls: the two simulations from lanes 305-310, where the answer is known, plus starts from
noise and from the column estimate.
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
from lane_306_prior import encode, LP_HON, LP_REP, dp as dp_prior  # noqa: E402
from lane_310_em_init import column_key, ref_unigrams  # noqa: E402

NEG = -1e30
Q = 0.775
ROUNDS = 30


def lse(x):
    m = np.max(x)
    if m <= NEG / 2:
        return NEG
    return m + math.log(float(np.sum(np.exp(x - m))))


def alpha_beta(c, K, LOG):
    cl = [int(x) for x in c]
    n, L = len(cl), len(K)
    A = np.full((n + 1, L, 29), NEG)
    A[0, :, :] = math.log(1.0 / L) - math.log(29)
    idx = np.arange(29)
    for i in range(n):
        cv = cl[i]
        for kp in range(L):
            av = A[i, kp]
            p = (cv - K[kp]) % 29
            v = lse(av + LOG[:, p]) + LP_HON
            if v > A[i + 1, (kp + 1) % L, p]:
                A[i + 1, (kp + 1) % L, p] = v
            if i > 0 and cv != cl[i - 1]:
                pr = (cl[i - 1] - K[kp]) % 29
                v2 = lse(av + LOG[:, pr]) + LP_REP
                if v2 > A[i + 1, (kp + 2) % L, pr]:
                    A[i + 1, (kp + 2) % L, pr] = v2
    B = np.full((n + 1, L, 29), NEG)
    B[n, :, :] = 0.0
    for i in range(n - 1, -1, -1):
        cv = cl[i]
        for kp in range(L):
            p = (cv - K[kp]) % 29
            term_h = LOG[:, p] + LP_HON + B[i + 1, (kp + 1) % L, p]
            if i > 0 and cv != cl[i - 1]:
                pr = (cl[i - 1] - K[kp]) % 29
                term_r = LOG[:, pr] + LP_REP + B[i + 1, (kp + 2) % L, pr]
                B[i, kp] = np.logaddexp(term_h, term_r)
            else:
                B[i, kp] = term_h
    return A, B


def gamma(c, K, LOG):
    cl = [int(x) for x in c]
    n, L = len(cl), len(K)
    A, B = alpha_beta(c, K, LOG)
    G = A + B
    for i in range(n):
        row = G[i]
        mx = np.max(row)
        e = np.exp(row - mx)
        s = e.sum()
        G[i] = e / s if s > 0 else e
    return G


def m_step(c, K, LOG, G):
    cl = [int(x) for x in c]
    n, L = len(cl), len(K)
    ROT = (np.arange(29)[None, :] - np.arange(29)[:, None]) % 29   # ROT[v, c] = (c - v) % 29
    new = []
    for j in range(L):
        Mh = np.zeros((29, 29))
        Mr = np.zeros((29, 29))
        for i in range(n):
            w = G[i, j]
            if w.max() < 1e-9:
                continue
            Mh[:, cl[i]] += w
            if i > 0 and cl[i] != cl[i - 1]:
                Mr[:, cl[i - 1]] += w
        best_v, best_s = K[j], NEG
        for v in range(29):
            cols = ROT[v]
            s = float(np.sum(Mh * LOG[:, cols])) + float(np.sum(Mr * LOG[:, cols]))
            if s > best_s:
                best_s, best_v = s, v
        new.append(int(best_v))
    return new


def em(c, K, LOG, rounds=ROUNDS):
    K = list(K)
    for _ in range(rounds):
        G = gamma(c, K, LOG)
        new = m_step(c, K, LOG, G)
        if new == K:
            break
        K = new
    s, path = dp_prior(c, K, LOG)
    return K, s, path


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    UNI = ref_unigrams()
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"q": Q, "rounds": ROUNDS, "runs": {}}
    L = 13

    long_plain = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=L)]
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    kp = deep["pages"]["14"]["best_key"]
    koan_plain = dp_decode(np.array([IDX[ch] for ch in pages[13]], dtype=np.int32), kp, LOG)[1]
    cases = {
        "short_two_step": (koan_plain, kp, encode(koan_plain, kp, Q, np.random.RandomState(3301))),
        "long_two_step": (long_plain, key_true,
                          encode(long_plain, key_true, Q, np.random.RandomState(4242))),
    }
    for name, (plain, kt, cq) in cases.items():
        rows = {}
        starts = {"column": column_key(cq, L, UNI)}
        for s_i in (1, 2):
            rng = np.random.RandomState(s_i)
            starts["random%d" % s_i] = [int(rng.randint(29)) for _ in range(L)]
        for sname, K0 in starts.items():
            K, s, path = em(cq, K0, LOG)
            ov = sum(1 for a, b in zip(path, plain) if a == b) / len(plain)
            rows[sname] = {"start_slots": sum(1 for a, b in zip(K0, kt) if a == b),
                           "end_slots": sum(1 for a, b in zip(K, kt) if a == b),
                           "overlap": round(ov, 3), "score": round(s, 4)}
            print(name, sname, rows[sname], flush=True)
        rows["true_key_score"] = round(dp_prior(cq, kt, LOG)[0], 4)
        out["runs"][name] = rows
    out["best_overlap"] = {k: max(v[s]["overlap"] for s in v if isinstance(v[s], dict))
                           for k, v in out["runs"].items()}
    print(json.dumps(out["best_overlap"], ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_312_em_exact.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
