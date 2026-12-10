"""Lane 62 (adjudicator) -- the question a sweep flag has to survive: does the candidate grow with length?

A block sweep reports "best seed at z = +5.33".  That number means nothing on its own: the maximum of
1.58 M fluctuations lands near +5.4 by construction, so a flag has to be adjudicated, not celebrated.
The only property a true key has and a fluctuation does not is that its score *improves* with the amount
of ciphertext, because a true alignment gains linearly while a fluctuation decays as 1/sqrt(n).

This program takes the leaders of a block and scores them at several lengths against a null built in the
same process at the same length.  The rule, fixed before looking: a candidate is a HIT only if its z
grows with n by more than 1.0; otherwise it is a fluctuation and is written down as a negative.

Usage: py -3 lane_glibc_adjudicate.py glibc_rand 1374181080,1346778180,1338409920 240,600,1200
"""
import os
import random
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_keyspace_batch as KB        # noqa: E402

N = KB.N
S = KB.S


def null(n, L2, nseeds=256, seed="adj|null"):
    rng = random.Random(seed)
    seq = [r for pg in KB.lc.pages_unsolved() for r in pg][:n]
    Kb = np.array([[rng.randrange(N) for _ in range(n + S + 2)] for _ in range(nseeds)])
    sc = KB.score_batch(seq, Kb, L2)
    return statistics.fmean(sc), statistics.pstdev(sc)


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    gen = sys.argv[1]
    seeds = [int(x) for x in sys.argv[2].split(",")]
    lengths = [int(x) for x in sys.argv[3].split(",")]
    L2 = KB.model()
    tracks = {}
    print(f"adjudicating {len(seeds)} candidate(s) of `{gen}` by length: {lengths}")
    for n in lengths:
        mu, sd = null(n, L2)
        Kb = KB.gen_streams(gen, seeds, n + S + 2)
        seq = [r for pg in KB.lc.pages_unsolved() for r in pg][:n]
        t = time.time()
        sc = KB.score_batch(seq, Kb, L2)
        zs = [(s - mu) / sd for s in sc]
        order = np.argsort(-sc)
        line = "  ".join(f"{seeds[i]}:{sc[i]:+.4f}({zs[i]:+.2f})" for i in order[:len(seeds)])
        print(f"  n={n:5d}  null {mu:+.4f} +- {sd:.4f}   {line}   [{time.time()-t:.1f}s]")
        tracks[n] = {seeds[int(i)]: zs[int(i)] for i in order[:3]}

    print("")
    print("  the only property a true key has that a fluctuation does not: z grows with n")
    for nn in sorted(tracks):
        print(f"    n={nn:5d}  " + "  ".join(f"{s}:{z:+.2f}" for s, z in tracks[nn].items()))
    lead = max(tracks[max(tracks)], key=lambda s: tracks[max(tracks)][s])
    first = tracks[min(tracks)].get(lead)
    last = tracks[max(tracks)][lead]
    verdict = "HIT (carry to a full decode)" if last > first + 1.0 else "fluctuation: decays with length"
    print("")
    print(f"  leader {lead}: z {first:+.2f} at n={min(tracks)} -> {last:+.2f} at n={max(tracks)}"
          f"  =>  {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
