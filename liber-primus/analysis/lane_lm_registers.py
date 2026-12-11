#!/usr/bin/env python3
"""Lane 88 -- why V-DELETE stays invisible, and the one fix that could change it.

Lane 87 measured, with the corrected refusal scorer, that keyskip recovers at
z = +20.4 but V-DELETE only at +3.6 (+4.35 with a third advance step), with its
true-path score 0.9 nats below English.

The first guess was that the deletion dimension itself is missing -- that the
scorer should also let the *plaintext* cursor skip. Building that DP showed the
guess is wrong, and the reason is worth stating because it bounds what any scorer
of this family can do.

Under V-DELETE, the printed rune is C[i] = A[i + po] where A = strict_filter(P, K)
and `po` counts deleted positions. Every scorer here derives the plaintext from
the key: P_derived = C[i] - K[i + ko]. So `po` cancels out of the derived
plaintext entirely -- it can only add a cost term a*log(d), and a cheap-path DP
will always prefer po = 0. The deletion dimension is not missing from the state;
it is invisible to the *statistic*, because the statistic does not know where the
gaps are and cannot put the language model across them.

What deletion actually does to the score is corrupt the bigram chain: consecutive
printed runes are consecutive only when nothing was deleted (81 % of the time at
d = 0.19). The LM is then being asked to score a text with 19 % of its symbols
removed, which it prices badly *by construction*, not because the alignment is
wrong.

So the falsifiable prediction: if the LM is trained on English that has itself had
19 % of its symbols removed, the V-DELETE plant should score near the level the
keyskip plant reaches under a matched LM, and the keyskip plant should get *worse*
under the gapped LM. This lane tests exactly that. If it holds, the fix for C16 is
not a new key cursor but a register-matched language model -- cheap and portable,
and it applies to the silent and two-layer variants the same way.

Usage: py -3 lane_lm_registers.py [--nnull 100] [--d 0.19]
"""
from __future__ import annotations

import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_c16_blindness as C16          # noqa: E402
import lane_keyspace_batch as KB          # noqa: E402
import lane_vdelete_markov as VD          # noqa: E402
from lane_score_v2 import score_batch_v2  # noqa: E402

N = 29
S = 20
SEQ = ((), (1,), (2,))


def gap_text(seq, d, rng):
    """Drop each symbol with probability d -- the register a deletion cipher leaves."""
    return [x for x in seq if rng.random() > d]


def model_on(seq):
    """Log bigram model trained on `seq`, same estimator as KB.model."""
    return np.log(VD.bigram(seq))


def skip_mix_model(plain, d, seed=7):
    """The LM a deletion cipher actually needs: a mixture of adjacent and skipped bigrams.

    With probability (1 - d) nothing was deleted between two printed runes, so the
    transition is the ordinary bigram.  With probability d one symbol was deleted,
    so the transition is two bigram steps, i.e. the squared transition matrix.  A
    bigram model cannot express "the source was adjacent but the print is not", and
    that -- not the key cursor and not the training register -- is the information
    the deletion destroys.
    """
    B = VD.bigram(plain)
    B = B / np.maximum(B.sum(axis=1, keepdims=True), 1e-12)
    BB = B @ B
    mix = (1.0 - d) * B + d * BB
    return np.log(np.maximum(mix, 1e-12))


def z_for(C, K, L2, nnull, rng):
    m = len(C) + S + 2
    Kb = np.zeros((nnull + 1, m), dtype=np.int64)
    Kb[0, :] = K[:m]
    for b in range(1, nnull + 1):
        Kb[b] = [rng.randrange(N) for _ in range(m)]
    sc = score_batch_v2(C, Kb, L2, S=S, seqs=SEQ)
    mu, sd = statistics.fmean(sc[1:]), statistics.pstdev(sc[1:])
    return float(sc[0]), mu, sd, (sc[0] - mu) / sd if sd else 0.0


def main():
    nnull, d = 100, 0.19
    if "--nnull" in sys.argv:
        nnull = int(sys.argv[sys.argv.index("--nnull") + 1])
    if "--d" in sys.argv:
        d = float(sys.argv[sys.argv.index("--d") + 1])

    rng = random.Random(3301)
    n = 240
    K, plants = C16.plants(n, rng)
    plain = VD.english_plain(200000, random.Random(7))
    L2_plain = model_on(plain)
    L2_gap = model_on(gap_text(plain, d, random.Random(11)))
    L2_mix = skip_mix_model(plain, d)

    print("n = %d, %d nulls, S = %d, deletion rate d = %.2f" % (n, nnull, S, d))
    print("two language models: trained on plain English, and on English with %d %% of" % round(100 * d))
    print("its symbols removed -- the register a deletion cipher leaves behind\n")
    print("  construction      printed |    plain LM          gapped LM         skip-mix LM")
    print("                             |  true      z        true      z       true      z")
    for name in ("keyskip", "V-DELETE", "V-SILENT", "V-TWOLAYER"):
        C = plants[name]
        row = []
        for L2 in (L2_plain, L2_gap, L2_mix):
            tru, mu, sd, z = z_for(C, K, L2, nnull, rng)
            row.append((tru, z))
        print("  %-16s %7d |  %8.4f %+7.2f   %8.4f %+7.2f   %8.4f %+7.2f"
              % (name, len(C), row[0][0], row[0][1], row[1][0], row[1][1], row[2][0], row[2][1]))
    print("\n  prediction: the V-DELETE row should improve markedly under the gapped LM and")
    print("  the keyskip row should degrade.  If both rows move the same way, the register")
    print("  hypothesis is wrong and the blindness is in the key cursor after all.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
