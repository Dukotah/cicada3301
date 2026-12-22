"""Positive control for the implied decoder (WR-letterwise construction).
Construction: English, transliterated LETTER-WISE (no digraph runes), word-reset key-skip encryption
(c = p - k; redraw key when c == last; last cleared at each true word boundary), printed spaces = shuffled lengths.
Key: a planted key stream (uniform random, KNOWN to the decoder -- the 'correct key' control, as C11).
Decoder: skip-tolerant beam (any position may skip 1 or 2 keys iff the coincidence holds; doublets always allowed),
scored by a trigram rune LM trained on (a) letter-wise English, (b) Cicada digraph English. Same trained text
(moby+pride first 300k words), plants from war/kjv (held out). Reports rune accuracy of the best beam path."""
import json, math, sys, numpy as np, l3lib as X
rng = np.random.default_rng(31)
N = 29
def lm(dg):
    W = X.corpus_words("moby", dg)[:200000] + X.corpus_words("pride", dg)[:100000]
    a = np.concatenate([np.array(r) for r, _ in W])
    c3 = np.zeros((N, N, N)) + 0.05; np.add.at(c3, (a[:-2], a[1:-1], a[2:]), 1)
    return np.log(c3 / c3.sum(2, keepdims=True))
def beam(C, K, LM, W=64, max_skip=2):
    # state: (score, j, p1, p2, path)
    beams = [(0.0, 0, -1, -1, ())]
    for t, c in enumerate(C):
        last = C[t - 1] if t else -1
        nb = {}
        for sc, j, a, b, path in beams:
            opts = [(0, j)]
            # skip s keys: requires coincidences: p = last + k_j (first redraw), then p - k_{j+1} == last ... chain
            for s in range(1, max_skip + 1):
                if j + s >= len(K) or last < 0: break
                p = (last + K[j]) % N
                if all((p - K[j + u]) % N == last for u in range(1, s)) and (p - K[j + s]) % N == c:
                    opts.append((s, j))
            for s, jj in opts:
                p = (c + K[jj + s]) % N
                lp = LM[a, b, p] if a >= 0 else -math.log(N)
                lp -= 3.0 * s                       # skip prior
                st = (jj + s + 1, b, p)
                v = sc + lp
                if st not in nb or nb[st][0] < v:
                    nb[st] = (v, jj + s + 1, b, p, path + (p,))
        beams = sorted(nb.values(), key=lambda x: -x[0])[:W]
    return np.array(beams[0][4])
def plant(dg, n=400):
    Wd = X.corpus_words(["war", "kjv"][rng.integers(2)], dg)
    pt, wl, _ = X.window(Wd, n, rng)
    reset = X.starts_from_lens(wl, n)
    K = rng.integers(0, N, 3 * n)
    C = X.encode_literal(pt, K, reset)
    return pt, C, K
out = {}
LMs = {"LM_letterwise": lm(False), "LM_digraph": lm(True)}
P = int(sys.argv[1]) if len(sys.argv) > 1 else 20
for plant_dg in (False, True):
    for name, L in LMs.items():
        acc = []
        r2 = np.random.default_rng(99 + plant_dg)
        rng = r2
        for i in range(P):
            pt, C, K = plant(plant_dg)
            dec = beam(C, K, L)
            acc.append(float((dec == pt).mean()))
        key = ("plant_letterwise" if not plant_dg else "plant_digraph") + "|" + name
        out[key] = dict(median_acc=float(np.median(acc)), frac_ge_0_95=float(np.mean(np.array(acc) >= .95)), n=P)
        print(key, out[key], flush=True)
json.dump(out, open("planted_decoder.json", "w"), indent=1)
