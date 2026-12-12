"""R49-D1: the one section flag (5,6 LATIN|rewrite) against 200 block-shuffled controls of section 6
(40-rune blocks, permuted and each reversed), plus the Viterbi locator. Writes recheck_s56.json."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import r49lib as L, run_real as RR, pairhmm as H
T = RR.tables(); S = L.lp2_structure(); ct = S["ct"]; b = S["sect_starts"] + [len(ct)]
A = np.ascontiguousarray(ct[b[5]:b[6]]); B = np.ascontiguousarray(ct[b[6]:b[7]])
Sm = T["LATIN"]; g = 0.002; lg, lm = np.log(g), np.log(1 - 2 * g); ls = -np.log(len(A) * len(B))
real = float(H.local_forward(A, B, Sm, lg, lm, ls))
rng = np.random.default_rng(49004); ctrl = []
blocks = [B[k:k + 40] for k in range(0, len(B), 40)]
for _ in range(200):
    o = rng.permutation(len(blocks)); Bc = np.ascontiguousarray(np.concatenate([blocks[q][::-1] for q in o]))
    ctrl.append(float(H.local_forward(A, Bc, Sm, lg, lm, ls)))
ctrl = np.array(ctrl)
vs, ei, ej = H.local_viterbi(A, B, Sm, lg, lm)
res = dict(real=real, ctrl_mean=float(ctrl.mean()), ctrl_sd=float(ctrl.std()), ctrl_max=float(ctrl.max()),
           p=float(((ctrl >= real).sum() + 1) / 201), z=float((real - ctrl.mean()) / ctrl.std()),
           viterbi=float(vs), end=[int(ei), int(ej)], lens=[len(A), len(B)])
json.dump(res, open(os.path.join(HERE, "recheck_s56.json"), "w"), indent=1); print(res)
