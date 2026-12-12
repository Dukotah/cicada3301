"""R49-D1 aiming test: power of the pair-HMM depth detector on planted shared-key pairs (held-out text), per filter
model and length, against independent-key nulls. Writes power.json.

    python power.py [n_reps]
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import r49lib as L          # noqa: E402
import pairhmm as H         # noqa: E402

N = 29
REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 40
REGS = ["EN_MODERN", "LATIN", "EN_NOVOWEL", "GREEK"]
LENS = [240, 729, 1500]
G = 0.034


def enc(pt, key, mode):
    if mode == "keyskip":
        return L.encrypt_keyskip(pt, key)[0]
    c = (pt - key[:len(pt)]) % N
    if mode == "rewrite":                        # value-rewrite: key never desyncs
        for i in range(1, len(c)):
            if c[i] == c[i - 1]:
                c[i] = (c[i] + 1 + (i % 27)) % N
    return c


def main():
    C = L.corpora()
    rng = np.random.default_rng(3301049)
    out = {"g": G, "reps": REPS, "cells": []}
    for reg in REGS:
        tr, ho = C[reg]
        S = H.score_matrix(H.diff_table(L.unigram(tr)))
        for Lx in LENS:
            lstart = -np.log(Lx * Lx)
            for mode in ("keyskip", "rewrite"):
                g = G if mode == "keyskip" else 0.002
                lg, lm = np.log(g), np.log(1 - 2 * g)
                h1, h0 = [], []
                t0 = time.time()
                for r in range(REPS):
                    o1, o2 = rng.integers(0, len(ho) - Lx - 1, 2)
                    pa, pb = ho[o1:o1 + Lx], ho[o2:o2 + Lx]
                    key = rng.integers(0, N, 4 * Lx)
                    key2 = rng.integers(0, N, 4 * Lx)
                    A, B = enc(pa, key, mode), enc(pb, key, mode)
                    B0 = enc(pb, key2, mode)
                    h1.append(H.local_forward(A, B, S, lg, lm, lstart))
                    h0.append(H.local_forward(A, B0, S, lg, lm, lstart))
                h1, h0 = np.array(h1), np.array(h0)
                bar = float(np.quantile(h0, 0.95))
                cell = dict(register=reg, L=Lx, filter=mode, h1_median=float(np.median(h1)),
                            h0_median=float(np.median(h0)), h0_q95=bar,
                            power_at_h0q95=float((h1 > bar).mean()),
                            sep_sd=float((h1.mean() - h0.mean()) / (h0.std() + 1e-9)),
                            secs=round(time.time() - t0, 1))
                out["cells"].append(cell)
                print(json.dumps(cell), flush=True)
                json.dump(out, open(os.path.join(HERE, "power.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
