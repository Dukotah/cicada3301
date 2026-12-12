"""Lane 453: a bigram phase - can the offset be found where the unigram cannot?

The shared-key test stops at eighty runes for one reason only: a block must pick one of L offsets from
240 runes, and at L=100 that is 2.4 runes per class, which no unigram can decide (K-INST-69).  But the
offset is not decided rune by rune: it is decided by the whole block at once, and a bigram model reads
239 transitions instead of 240 isolated runes.

So the E step is replaced and nothing else: the M step still estimates the key from class histograms
(unigram, separable, robust), while each block picks the offset that makes its decoded text most likely
under a bigram model of the book's own English.  If the phase moves past a hundred runes, the exclusion
of K-INST-69 extends; if it does not, the boundary is a property of the problem and not of the code.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_451_em_shared_key as l451  # noqa: E402
import lane_452_soft_em as l452  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_453_bigram_phase.json")
logq = l451.model()
lex = l452.lex


def bigram_model(alpha=0.5):
    src = l452.cleartext_stream()
    cnt = np.full((N, N), alpha)
    for a, b in zip(src[:-1], src[1:]):
        cnt[a, b] += 1
    prob = cnt / cnt.sum(axis=1, keepdims=True)
    return np.log(prob)


BLOG = bigram_model()


def bigram_ll(c, key, blogp):
    L = len(key)
    pos = np.arange(len(c))
    out = np.empty(L)
    for d in range(L):
        p = (c - key[(pos + d) % L]) % N
        out[d] = blogp[p[:-1], p[1:]].sum()
    return out


def phase_offsets(blocks, key, blogp):
    total = 0.0
    offs = np.empty(len(blocks), dtype=np.int64)
    for j, b in enumerate(blocks):
        v = bigram_ll(b, key, blogp)
        offs[j] = int(np.argmax(v))
        total += float(v.max())
    return total, offs


def em_bigram(blocks, L, restarts=6, iters=60, seed=0):
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(restarts):
        offs = rng.integers(0, L, size=len(blocks))
        total = -np.inf
        for _ in range(iters):
            key = l451.m_step(blocks, offs, L, logq)
            new_total, offs = phase_offsets(blocks, key, BLOG)
            if new_total <= total + 1e-6:
                total = max(total, new_total)
                break
            total = new_total
        if best is None or total > best[0]:
            best = (total, key.copy(), offs.copy())
    return best


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("plant", {})
    lengths = [int(a) for a in sys.argv[1:] if a.isdigit()] or [60, 100, 150]
    for L in lengths:
        if str(L) in out["plant"]:
            print("present plant L=%d" % L)
            continue
        pts, key, offs, blocks = l452.plant_corpus(L, seed=454 + L)
        total, est, hard = em_bigram(blocks, L, restarts=6, iters=60, seed=7)
        rec = dict(L=L, hit=round(l452.hit_rate(est, key), 3), bigram_ll=round(float(total), 1),
                   coverage=round(l452.coverage(blocks, est, hard), 4),
                   true_coverage=round(float(np.mean(
                       [float(l451.phrase_score(l384.translit(p), lex)["covered"]) for p in pts])), 4))
        out["plant"][str(L)] = rec
        print("plant L=%3d: key recovered %.2f, coverage %.4f (true %.4f)"
              % (L, rec["hit"], rec["coverage"], rec["true_coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
