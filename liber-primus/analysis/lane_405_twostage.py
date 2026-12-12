"""Lane 405: does a wide rigid pool rescued by a phase-free re-rank recover the key the rigid screen would have lost?

K-INST-39 showed the rigid prefix screen leaves an interrupted page's key at an implied pool of 10^5 to 10^6, so a keep of 300
throws it away while a keep of a million would not.  The cheap repair is therefore two-stage: keep the rigid screen for the
coarse pass, but keep a million survivors instead of three hundred, and re-rank those with the phase-free screen on the
book-register mixture, which K-INST-39 measured at z 18 to 27 on exactly this channel.

This lane tests that on the worst plantings - the ones whose first interrupter is early - by scoring 100 000 random keys plus
the true key rigidly, keeping the best few thousand, re-ranking them phase-free, and reporting where the true key ends up.  It
also reports what the same pool yields if the re-rank is skipped, so the value of the second stage is measured rather than
assumed.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_401_qforward_six as m401  # noqa: E402
import lane_403_pool as m403  # noqa: E402
import lane_404_phasescreen as m404  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX


def main():
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(405)
    kjv = np.log(np.exp(qscreen.quad_table()) / np.exp(qscreen.quad_table()).sum())
    mix = m403.book_mix(0.5)
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    out = {"pool": 4000, "null": 100000, "cells": {}}
    for trial in range(6):
        true = rng.integers(0, N, size=6)
        pos = sorted(rng.choice(60, size=4, replace=False).tolist())      # early interrupters, the hard case
        ct = m401.encipher(pl, list(true), rng=rng, repair=0.02, interrupter_positions=tuple(pos))
        keys = np.concatenate([true[None, :], rng.integers(0, N, size=(100_000, 6))], axis=0).astype(int)
        rg = m403.rigid_prefix(ct, keys, mix)
        order = np.argsort(-rg)
        keep = order[:4000]
        pf = m404.phase_free(ct, keys[keep], mix)
        ranked = keep[np.argsort(-pf)]
        rank_rigid = int(np.where(order == 0)[0][0]) + 1
        found = bool((keys[keep] == true).all(axis=1).any())
        rank_after = int(np.where(ranked == 0)[0][0]) + 1 if found else None
        print("trial %d first interrupter %2d  rigid rank %6d  in pool %s  after phase-free rank %4d"
              % (trial, pos[0], rank_rigid, found, rank_after if found else -1), flush=True)
        out["cells"]["%d" % trial] = {"first_interrupter": pos[0], "rigid_rank": rank_rigid, "in_pool": found,
                                      "rank_after": rank_after if found else None}
    ranks = [c["rank_after"] for c in out["cells"].values() if c["in_pool"]]
    print("recovered at rank: max %s of 4000 kept, from a 100 000-key sample" % (max(ranks) if ranks else None), flush=True)
    print("in pool: %d of %d" % (len(ranks), len(out["cells"])), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_405_twostage.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
