"""Lane 452: soft phase, and a plant at corpus scale.

Lane 451 excluded a shared twenty-rune key but could not test forty, because the phase search fails
before the model runs out of data (17-20 % of a planted key recovered, against 78 % when the offsets
are handed in).  Two things are wrong with that test and both can be fixed.

First, the plant is smaller than the target: six passages of 240 runes hold 1 440 runes, so L=40 has 36
runes per class, where the corpus has 13 440 runes and 336.  A power measurement at the corpus's own
scale needs corpus-scale plaintext, which the twelve cleartext pages cannot supply directly - so an
order-2 Markov chain fitted to them generates it, and the plant becomes fifty-six blocks of the real
lengths keyed with one long key at random offsets.  If that is not recovered, no corpus run is worth
the electricity.

Second, hard EM commits every block to one offset within a few iterations, and a wrong early
commitment poisons the pool that everything else is estimated from.  The cure is the usual one: keep
the offsets as a distribution instead of a point - the E step returns a posterior over the block's
offsets weighted by exp(ll / T), the M step builds each class's histogram from rune contributions
weighted by those posteriors - and anneal the temperature from a nearly flat 8 down to 1.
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

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_452_soft_em.json")
logq = l451.model()
q = np.exp(logq)
lex = l451.lexicon()


def cleartext_stream():
    pages = l384.m277.parse_master()
    out = []
    for page in sorted(l384.CLEARTEXT):
        out.extend([IDX[c] for c in pages[page - 1] if c in IDX])
    return np.asarray(out, dtype=np.int64)


def markov(n, seed):
    """Order-2 plaintext of length n from the book's own English."""
    src = cleartext_stream()
    table = {}
    for a, b, c in zip(src[:-2], src[1:-1], src[2:]):
        table.setdefault((int(a), int(b)), []).append(int(c))
    rng = np.random.default_rng(seed)
    i = int(rng.integers(0, len(src) - 2))
    out = [int(src[i]), int(src[i + 1])]
    while len(out) < n:
        nxt = table.get((out[-2], out[-1]))
        if not nxt:
            j = int(rng.integers(0, len(src) - 2))
            out.extend([int(src[j]), int(src[j + 1])])
        else:
            out.append(int(nxt[int(rng.integers(0, len(nxt)))]))
    return np.asarray(out[:n], dtype=np.int64)


def plant_corpus(L, seed, lengths=None):
    rng = np.random.default_rng(seed)
    if lengths is None:
        lengths = [len(l451.block(p)) for p in l451.unsolved()]
    pts = [markov(n, seed * 1000 + k) for k, n in enumerate(lengths)]
    key = rng.integers(0, N, size=L)
    offs = rng.integers(0, L, size=len(pts))
    blocks = [(p + key[(np.arange(len(p)) + o) % L]) % N for p, o in zip(pts, offs)]
    return pts, key, offs, blocks


def offset_posterior(c, key, T):
    L = len(key)
    pos = np.arange(len(c))
    Q = logq[(c[:, None] - key[(pos[:, None] + np.arange(L)[None, :]) % L]) % N]
    ll = Q.sum(0)
    w = np.exp((ll - ll.max()) / T)
    return ll, w / w.sum()


def soft_key(blocks, posts, L):
    """M step from offset posteriors: every rune votes for its class at every offset it might hold."""
    cnts = np.zeros((L, N))
    for c, w in zip(blocks, posts):
        pos = np.arange(len(c))
        for d in range(L):
            if w[d] < 1e-6:
                continue
            np.add.at(cnts, ((pos + d) % L, c), w[d])
    idx = np.arange(N)
    ll = np.array([[np.dot(cnts[r], logq[(idx - k) % N]) for k in range(N)] for r in range(L)])
    return np.argmax(ll, axis=1).astype(np.int64), float(ll.max(1).sum())


def soft_em(blocks, L, restarts=4, iters=45, seed=0, t0=8.0, t1=1.0):
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(restarts):
        key = rng.integers(0, N, size=L)
        posts = [np.full(L, 1.0 / L) for _ in blocks]
        for it in range(iters):
            T = t0 * (t1 / t0) ** (it / max(1, iters - 1))
            key, _ = soft_key(blocks, posts, L)
            posts = [offset_posterior(c, key, T)[1] for c in blocks]
        hard = [int(np.argmax(w)) for w in posts]
        total = float(sum(offset_posterior(c, key, 1.0)[0][h] for c, h in zip(blocks, hard)))
        if best is None or total > best[0]:
            best = (total, key.copy(), np.asarray(hard))
    return best


def hit_rate(key, true):
    L = len(true)
    return float(max(np.mean(np.roll(key, s) == true) for s in range(L)))


def coverage(blocks, key, offs):
    vals = []
    for b, o in zip(blocks, offs):
        pl = (b - key[(np.arange(len(b)) + o) % len(key)]) % N
        vals.append(float(l451.phrase_score(l384.translit(pl), lex)["covered"]))
    return float(np.mean(vals))


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("plant", {})
    out.setdefault("hard_plant", {})
    for L in (40, 60):
        if str(L) in out["plant"]:
            continue
        pts, key, offs, blocks = plant_corpus(L, seed=452 + L)
        total, est, hard = soft_em(blocks, L, restarts=4, seed=7)
        rec = dict(L=L, blocks=len(blocks), runes=int(sum(len(b) for b in blocks)),
                   hit=round(hit_rate(est, key), 3), ll=round(total, 1),
                   coverage=round(coverage(blocks, est, hard), 4),
                   true_coverage=round(float(np.mean(
                       [float(l451.phrase_score(l384.translit(p), lex)["covered"]) for p in pts])), 4),
                   method="soft EM, annealed 8->1, four starts")
        htotal, hkey, hoffs = l451.em(blocks, L, logq, restarts=4, iters=45, seed=7)
        rec["hard_hit"] = round(hit_rate(hkey, key), 3)
        rec["hard_ll"] = round(float(htotal), 1)
        out["plant"][str(L)] = rec
        print("plant L=%2d corpus-scale: soft hit %.2f (ll %.1f, cov %.4f) | hard hit %.2f | true cov %.3f"
              % (L, rec["hit"], rec["ll"], rec["coverage"], rec["hard_hit"], rec["true_coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
