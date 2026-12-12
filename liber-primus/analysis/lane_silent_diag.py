"""Lane 41 diagnostics: lane 40's flat penalty and lane 41's marginalised objective on the SAME plant.

Lane 40's 0.323 was measured on one plant with one rng stream, so comparing it to lane 41's numbers on
different plants is not a comparison.  This script enciphers once and scores both objectives on it, and
it separates the two things the recovery number confuses:

  * `state rec`  — did the DP find the right key drift (sk) at printed position i, up to the constant
                   that the free start allows?  This is the search question.
  * `text rec`   — did the recovered plaintext, filtered to the alphabet, match positionally?  This is
                   the objective question, and it is the one lane 40 reported.
"""
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_silent_dp as L40           # noqa: E402
import lane_silent_dp2 as L41          # noqa: E402
import lane_twolayer as L33            # noqa: E402

M, WORD, N = 36, 29, 29


def state_recovery(path, jpath):
    """Fraction of printed positions whose drift state matches the truth up to one global constant.

    The DP's start is free, so sk is defined up to an additive constant; we take the modal offset.
    """
    true_sk = [j - i for i, j in enumerate(jpath)]
    offs = {}
    for a, b in zip(path, true_sk):
        offs[b - a] = offs.get(b - a, 0) + 1
    c = max(offs, key=offs.get)
    return sum(1 for a, b in zip(path, true_sk) if b - a == c) / len(path), c


def run(nplants=3, n=600):
    rng = random.Random("lane41diag")
    train = L33.english(60000, off=200000)
    lpk = L41.marginal_diffs(train)
    logp1 = L40.logp_diff(train)
    print(f"{'plant':>5} {'printed':>7} {'method':>12} {'text rec':>8} {'state rec':>9} "
          f"{'score':>8} {'s=0':>5} {'s=1':>5} {'s=2':>5}")
    for pi in range(nplants):
        P = L40.plaintext(n, rng)
        K = [rng.randrange(M) for _ in range(8 * n)]
        C, jpath, ptrue = L40.encipher(P, K)
        # true gap profile: s = jpath[k] - jpath[k-1] - 1
        prof = {}
        for k in range(1, len(jpath)):
            s = jpath[k] - jpath[k - 1] - 1
            prof[s] = prof.get(s, 0) + 1
        print(f"{'':5} {'':7} {'truth':>12} {'':8} {'':9} {'':8} {prof.get(0, 0):5d} "
              f"{prof.get(1, 0):5d} {prof.get(2, 0):5d}")
        rows = []
        for pen in (-4.0, -5.0, -6.0, -7.0):
            st, sc, path = L40.decode(C, K, logp1, pen)
            rows.append((f"flat {pen:+.0f}", st, sc, path))
        st, sc, path = L41.decode(C, K, lpk, use_prior=False)
        rows.append(("marg no prior", st, sc, path))
        st, sc, path = L41.decode(C, K, lpk, use_prior=True)
        rows.append(("marg + prior", st, sc, path))
        for name, st, sc, path in rows:
            if st is None:
                print(f"{pi:5d} {len(C):7d} {name:>12} decode failed")
                continue
            trec = L41.recovery(st, ptrue)
            srec, _ = state_recovery(path, jpath)
            g = L41.gap_profile(path)
            print(f"{pi:5d} {len(C):7d} {name:>12} {trec:8.3f} {srec:9.3f} {sc:8.1f} "
                  f"{g.get(0, 0):5d} {g.get(1, 0):5d} {g.get(2, 0):5d}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(run(nplants=int(sys.argv[1]) if len(sys.argv) > 1 else 3))
