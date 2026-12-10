"""Lane 65 (q1): the question that decides whether 17 ledger negatives can simply be re-scored.

Lane 60's census found 17 decode negatives that say nothing about the transition model.  The tempting
repair is to re-score the same candidates under the other three constructions.  That repair only works if
a scorer built for one construction can *see* a plant made by another; if it cannot, re-scoring returns
noise and says nothing, and the rows have to be superseded by instruments that were built for the
hypothesis instead.

So the measurement is the instrument's response to a plant it was not built for:

    for each construction C in {keyskip, V-DELETE, V-SILENT, V-TWOLAYER}:
        make a plant from a known key stream,
        score that key stream against 200 random ones using the **keyskip** scorer,
        report z of the true key.

The keyskip scorer is the one the 17 negatives used.  Two drift windows are reported, because a null here
could mean two very different things: the alignment is outside the window (the window is too narrow), or
it is inside the window and the model still prefers noise (the model is wrong).  The first is repairable
by widening, the second is not.

Read the keyskip row first: it is the control, and it must be strongly positive or nothing else counts.

Usage: py -3 lane_c16_blindness.py [n] [nnull]
"""
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_keyspace_batch as KB        # noqa: E402
import lane_keyskip_markov as KS        # noqa: E402
import lane_vdelete_markov as VD        # noqa: E402
import lane_twolayer_markov as TL       # noqa: E402
import lane_silent_dp as L40            # noqa: E402

N = 29


def plants(n, rng):
    """One plant per construction, all from the same key stream, so the comparison is the construction."""
    P = VD.english_plain(n, rng)
    K = [rng.randrange(N) for _ in range(4 * n)]
    out = {}
    C, _ = KS.encipher_keyskip(P, K, seed=rng.getrandbits(31))
    out["keyskip"] = C
    C, _, _ = VD.enc_delete(P, K, random.Random(rng.getrandbits(31)))
    out["V-DELETE"] = C
    C, _, _ = L40.encipher(P, K)
    out["V-SILENT"] = C
    C, _, _ = TL.enc_twolayer(P, K, seed=rng.getrandbits(31))
    out["V-TWOLAYER"] = C
    return K, out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 240
    nnull = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    L2 = KB.model()
    rng = random.Random(3301)
    print(f"n = {n}, {nnull} random keys per null, scorer = the keyskip batched DP")
    print("z of the TRUE key when the ciphertext came from each construction:\n")
    print(f"  {'construction':14s} {'printed':>8s} " +
          "  ".join(f"S={S:>3d}" for S in (20, 64)))
    K, pl = plants(n, rng)
    for name, C in pl.items():
        row = []
        for S in (20, 64):
            Kb = np.zeros((nnull + 1, len(C) + S + 2), dtype=np.int64)
            Kb[0, :] = K[:Kb.shape[1]]
            for b in range(1, nnull + 1):
                Kb[b] = [rng.randrange(N) for _ in range(len(C) + S + 2)]
            sc = KB.score_batch(C, Kb, L2, S=S)
            mu, sd = statistics.fmean(sc[1:]), statistics.pstdev(sc[1:])
            row.append(f"{(sc[0] - mu) / sd:+7.2f}")
        print(f"  {name:14s} {len(C):8d} " + "  ".join(f"{r:>6s}" for r in row))
    print("\n  a cell near zero means: this scorer carries no information about that construction, so")
    print("  re-scoring a candidate with it cannot re-adjudicate the row either way.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
