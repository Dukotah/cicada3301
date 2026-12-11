#!/usr/bin/env python3
"""Lane 81 -- two things about the scorer that the plan was wrong about.

Started as q6b ("does the local suppression parameter matter to the decoder?"),
because lane 80 measured a three-fold difference in the printed lag-1 rate
between segments 10-18 and the body, and that maps to a local prior
s = 1 - 29 p1 of 0.933 against 0.781.  The answer came out differently, and both
findings are worth more than the question:

1. **The prior `supp` is inert.**  Scoring the same plant with supp = 0.40 ..
   0.99 moves z by 0.24 sigma.  The DP's alignment is dominated by the language
   model, so the whole "s = 0.807 / 0.8129 / 0.83" discussion is a statement
   about the corpus, not about any decoder.  q6b therefore cannot be worth a
   sweep: a parameter that does nothing globally cannot matter locally.

2. **The skip *variant* is not inert, and the project has two of them.**  The
   canonical `skipdecode` plant (single-draw: a refused repeat consumes one key
   symbol) and `lane_continuous2.enc_book`'s plant (two-draw: it consumes two,
   legality K[j+2] - K[j] = C[i] - C[i-1]) are scored by the same batched DP at
   z = +26.8 and +10.5 respectively.  So the instrument sees one admissible
   construction 2.5x better than the other, and a two-draw solution sits close to
   the 2**32 EVT bar (9.26) on a single 240-rune window -- it is reachable only
   through the length-growth rule.

Reading rule, fixed before the run: if supp is inert (< 1 sigma movement across
the whole sweep), the prior cannot be a lane; if the variant difference exceeds
2 sigma at both lengths, every sweep in this project has to name which variant it
searched.

Usage: py -3 lane_suppmatrix.py [--nnull 200]
"""
from __future__ import annotations

import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc      # noqa: E402
import lane_keyspace_batch as KB   # noqa: E402
import lane_keyskip_markov as KS   # noqa: E402

SUPPS = (0.40, 0.60, 0.70, 0.83, 0.90, 0.99)
S_WIN = 64


def builds(n, key_seed=3301, plant_supp=0.83):
    rng = random.Random(key_seed)
    P = lc.english_stream(n)
    K = [rng.randrange(29) for _ in range(4 * n + 4096)]
    C_two = lc.enc_book(P, K, supp=plant_supp)
    C_one, _ = KS.encipher_keyskip(P, K, supp=plant_supp, seed=12345)
    return K, C_two, C_one


def z_of(C, K, nnull, supp, seed=99, L2=None):
    rng = random.Random(seed)
    if L2 is None:
        L2 = KB.model()
    Kb = np.zeros((nnull + 1, len(C) + S_WIN + 2), dtype=np.int64)
    Kb[0, :] = K[:Kb.shape[1]]
    for b in range(1, nnull + 1):
        Kb[b] = [rng.randrange(29) for _ in range(Kb.shape[1])]
    sc = KB.score_batch(C, Kb, L2, S=S_WIN, supp=supp)
    mu, sd = statistics.fmean(sc[1:]), statistics.pstdev(sc[1:])
    return float(sc[0]), mu, sd, (sc[0] - mu) / sd if sd else 0.0


def main():
    nnull = 200
    if "--nnull" in sys.argv:
        nnull = int(sys.argv[sys.argv.index("--nnull") + 1])

    L2 = KB.model()
    for n in (240, 2165):
        K, C_two, C_one = builds(n)
        print("=" * 78)
        print("n = %d, S = %d, %d random keys per null" % (n, S_WIN, nnull))
        print("  plant supp | scored supp |   two-draw z | single-draw z")
        table = {}
        for ps in SUPPS:
            if ps == 0.83:
                two, one = C_two, C_one
            else:
                _, two, one = builds(n, plant_supp=ps)
            row = []
            for ss in (ps, 0.83):
                row.append((z_of(two, K, nnull, ss, seed=7, L2=L2), z_of(one, K, nnull, ss, seed=7, L2=L2)))
            table[ps] = row
            print("      %4.2f    |     %4.2f    |   %+9.2f |   %+9.2f"
                  % (ps, ps, row[0][0][3], row[0][1][3]))
        spores = [table[ps][0][0][3] for ps in SUPPS]
        sone = [table[ps][0][1][3] for ps in SUPPS]
        print("  matched-supp sweep, spread of z: two-draw %.2f, single-draw %.2f  (S = %d)"
              % (max(spores) - min(spores), max(sone) - min(sone), S_WIN))
        print("  variant gap at supp 0.83: two-draw %+.2f vs single-draw %+.2f -> %.2f sigma"
              % (table[0.83][0][0][3], table[0.83][0][1][3],
                 table[0.83][0][1][3] - table[0.83][0][0][3]))
    print()
    print("READING RULE (fixed above): supp is inert if the matched-supp sweep moves z by < 1 sigma;")
    print("the variant gap binds if it exceeds 2 sigma at both lengths.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
