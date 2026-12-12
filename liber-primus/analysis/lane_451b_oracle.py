"""Lane 451b: is the failure of the shared-key EM the model or the unknown phase?

Lane 451 planted a twenty-rune key across six cleartext passages and EM recovered 10 % of it, so the
attack as written does not work and the corpus run would say nothing.  Two things can cause that and
they need separating: either the unigram model cannot decide a shift even from a properly pooled class
(oracle: offsets known), or it can and EM is losing the phase.

The oracle is the M step alone with the true offsets handed in.  Then the phase search is measured on
its own: coordinate ascent from 200 random starts, and a greedy build that adds one block at a time and
re-estimates the key after each, so the pool grows before it is asked to decide anything.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402

N = l451.N
l384 = l451.l384
lex = l451.lexicon()
logq = l451.model()
BLOCK = l451.BLOCK


def plant(L, seed, nblocks=6):
    rng = np.random.default_rng(seed)
    pts = [l451.cleartext_run(BLOCK, skip=k) for k in range(nblocks)]
    key = rng.integers(0, N, size=L)
    offs = rng.integers(0, L, size=nblocks)
    blocks = [(p + key[(np.arange(len(p)) + o) % L]) % N for p, o in zip(pts, offs)]
    return pts, key, offs, blocks


def greedy(blocks, L, logq):
    order = np.argsort([-len(b) for b in blocks])
    key = np.zeros(L, dtype=np.int64)
    chosen = []
    offs_all = np.zeros(len(blocks), dtype=np.int64)
    for step, j in enumerate(order):
        b = blocks[j]
        if step == 0:
            offs_all[j] = 0
            chosen.append(j)
            key = l451.m_step([b], [np.array([0])], L, logq)
            continue
        cur = [blocks[i] for i in chosen]
        cur_offs = [np.array([offs_all[i]]) for i in chosen]
        best = None
        for off in range(L):
            trial = key
            total = float(l451.offset_ll(b, trial, logq)[off])
            if best is None or total > best[0]:
                best = (total, off)
        offs_all[j] = best[1]
        chosen.append(j)
        key = l451.m_step([blocks[i] for i in chosen], [np.array([offs_all[i]]) for i in chosen], L, logq)
    total, offs = l451.score_offsets(blocks, key, logq)
    return total, key, offs


def main():
    out = []
    for L, seed0 in ((20, 4510), (40, 4510)):
        pts, key, offs, blocks = plant(L, seed0 + L)
        # oracle: M step with the true offsets
        oracle_key = l451.m_step(blocks, [np.array([o]) for o in offs], L, logq)
        oracle_hit = l451.hit_rate(oracle_key, key, L)
        oracle_cov = l451.coverage(blocks, oracle_key, offs, lex)
        # phase search alone: coordinate ascent, many starts
        tot_ca, key_ca, offs_ca = l451.em(blocks, L, logq, restarts=200, iters=40, seed=7)
        hit_ca = l451.hit_rate(key_ca, key, L)
        # greedy build, then coordinate ascent from there
        tot_g, key_g, offs_g = greedy(blocks, L, logq)
        hit_g = l451.hit_rate(key_g, key, L)
        tot_g2, key_g2, offs_g2 = l451.em(blocks, L, logq, restarts=1, seed=11)
        rec = dict(L=L, true_coverage=round(float(np.mean(
            [float(l451.phrase_score(l384.translit(p), lex)["covered"]) for p in pts])), 4),
            oracle=dict(hit=round(oracle_hit, 3), ll=round(float(np.sum([l451.offset_ll(b, oracle_key, logq).max()
                                                                         for b in blocks])), 1),
                        coverage=round(oracle_cov, 4)),
            coord_ascent=dict(hit=round(hit_ca, 3), ll=round(tot_ca, 1)),
            greedy=dict(hit=round(hit_g, 3), ll=round(tot_g, 1)),
            greedy_then_em=dict(hit=round(l451.hit_rate(key_g2, key, L), 3), ll=round(tot_g2, 1)))
        out.append(rec)
        print("L=%2d true coverage %.3f | oracle hit %.2f (cov %.3f) | 200-start ascent %.2f | greedy %.2f"
              % (L, rec["true_coverage"], oracle_hit, oracle_cov, hit_ca, hit_g), flush=True)
        with open(os.path.join(HERE, "lane_451b_oracle.json"), "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
