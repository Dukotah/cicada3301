"""Lane 41, the decisive diagnostic: does the objective PREFER the true drift path?

Recovery on V-SILENT is ~0.3 for every objective tried (lane 40's flat sweep and lane 41's marginal),
and the gap *profile* of the decoded path already matches the truth (0.83/0.14/0.03 against
0.77/0.19/0.03), so the failure is not that the decoder takes too many gaps.  It places them in the
wrong positions.  Two explanations remain and they have different fixes:

  * model gap  — the true path does not score better than the decoded path, so no search can help;
  * search gap — the true path scores better but the DP does not reach it.

This script scores the true path directly under each objective and compares it with the decoded path,
and it reports where the first divergence happens, which distinguishes a local slip from a global
misalignment.
"""
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_silent_dp as L40           # noqa: E402
import lane_silent_dp2 as L41          # noqa: E402
import lane_twolayer as L33            # noqa: E402

M, WORD, N = 36, 29, 29


def score_path(C, K, path, lpk, use_prior=True):
    """Objective value of an explicit drift path, summed exactly as the DP sums it."""
    n = len(C)
    Karr = np.array(K)
    tot = 0.0
    pm1 = (C[0] - Karr[0 + path[0]]) % M
    if pm1 > WORD:
        return -np.inf
    for i in range(1, n):
        p = (C[i] - Karr[i + path[i]]) % M
        if p > WORD:
            return -np.inf
        s = path[i] - path[i - 1]
        if s < 0 or s > L41.MAXGAP:
            return -np.inf
        d = (p - pm1) % N
        tot += lpk[s][d]
        if use_prior:
            tot += s * L41.LOGQ
        pm1 = p
    return tot


def first_div(path, jpath):
    true_sk = [j - i for i, j in enumerate(jpath)]
    offs = {}
    for a, b in zip(path, true_sk):
        offs[b - a] = offs.get(b - a, 0) + 1
    c = max(offs, key=offs.get)
    for i in range(len(path)):
        if true_sk[i] - path[i] != c:
            return i, c
    return len(path), c


def run(nplants=2, n=600):
    rng = random.Random("lane41diag")
    train = L33.english(60000, off=200000)
    lpk = L41.marginal_diffs(train)
    logp1 = L40.logp_diff(train)
    for pi in range(nplants):
        P = L40.plaintext(n, rng)
        K = [rng.randrange(M) for _ in range(8 * n)]
        C, jpath, ptrue = L40.encipher(P, K)
        true_sk = [j - i for i, j in enumerate(jpath)]
        print(f"plant {pi}: {len(C)} printed, true drift ends at {true_sk[-1]}, "
              f"s-profile "
              + " ".join(f"{k}:{sum(1 for a, b in zip(true_sk, true_sk[1:]) if b - a == k)}"
                         for k in range(3)))
        st, sc, path = L41.decode(C, K, lpk, use_prior=True)
        tv = score_path(C, K, true_sk, lpk, use_prior=True)
        print(f"  marg + prior : true path {tv:9.1f}   decoded {sc:9.1f}   "
              f"{'TRUE WINS' if tv > sc else 'DECODED WINS by %.1f' % (sc - tv)}")
        st, sc, path = L41.decode(C, K, lpk, use_prior=False)
        tv = score_path(C, K, true_sk, lpk, use_prior=False)
        print(f"  marg no prior: true path {tv:9.1f}   decoded {sc:9.1f}   "
              f"{'TRUE WINS' if tv > sc else 'DECODED WINS by %.1f' % (sc - tv)}")
        for pen in (-5.0, -7.0):
            st, sc, path = L40.decode(C, K, logp1, pen)
            # flat objective: logp1 where s == 0, pen otherwise
            flat = np.array([[logp1[d] if s == 0 else pen for d in range(N)]
                             for s in range(L41.MAXGAP + 1)])
            tv = score_path(C, K, true_sk, flat, use_prior=False)
            print(f"  flat {pen:+.0f}     : true path {tv:9.1f}   decoded {sc:9.1f}   "
                  f"{'TRUE WINS' if tv > sc else 'DECODED WINS by %.1f' % (sc - tv)}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(run(nplants=int(sys.argv[1]) if len(sys.argv) > 1 else 2))
