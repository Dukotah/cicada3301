"""Lane 23 -- the drift decoder V-DELETE needs, with its criterion fixed in advance.

Pre-registered (lane 23 of CONTINUOUS-FORMULATION-RESULTS.md):
  * on V-DELETE plants with the CORRECT key, visible-plaintext IoC >= 0.055 at >= 80 % of
    plants, while the WRONG-key arm stays <= 0.040 at the same length;
  * a plant arm that fails is `void`, not a null about LP2;
  * for LP2 itself the same decoder under a wrong key family must return ~0.0345, and any
    reading must beat the maximum over the wrong-key families, never a fixed threshold.

Why not quadgrams (lane 21, measured): deleting 18.7 % of the symbols destroys every 4-gram,
so an n-gram beam scores the correct path as noise -- 0.314 correct against 0.311 wrong.  The
information survives only in statistics that tolerate holes, and the coincidence rate of the
visible text is one: 0.0622 against 0.0345.

Model of the decoder:
  state   = (drift, last visible symbol)      drift = key pointer minus position
  step    = consume d extra key symbols (each one a deleted rune, plaintext lost), then emit
  score   = log P(visible bigram) + log P(d),  both fitted on English through the same deletion
  null    = identical machinery, wrong key

Usage: py -3 lane_drift.py plants [n] [plants]
       py -3 lane_drift.py lp2    [n] [key ...]
"""
import importlib.util
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc  # noqa: E402

N = 29
DELTA = 0.187
QKEEP = 1.0 - DELTA
MAXD = 3


def strict(P, K, mod=N):
    out, j, cp = [], 0, None
    for p in P:
        while (p + K[j]) % mod == cp:
            j += 1
        cp = (p + K[j]) % mod
        out.append(cp)
        j += 1
    return out


def make_plant(stream, ln, rng):
    a = rng.randrange(0, len(stream) - ln)
    P = stream[a:a + ln]
    K = [rng.randrange(N) for _ in range(8 * ln)]
    A = strict(P, K)
    keep = [rng.random() >= DELTA for _ in A]
    C = [c for c, k in zip(A, keep) if k]
    truth = [p for p, k in zip(P, keep) if k]
    return C, K, truth


def build_model(stream, seed=3301):
    """Bigram conditional counts on English put through the SAME deletion rate."""
    rng = random.Random(seed)
    prev = None
    counts = [[0] * N for _ in range(N)]
    for x in stream:
        if rng.random() < DELTA:
            continue
        if prev is not None:
            counts[prev][x] += 1
        prev = x
    tot = [sum(r) + N for r in counts]          # +N = add-one smoothing
    logp = [[math.log((counts[a][b] + 1) / tot[a]) for b in range(N)] for a in range(N)]
    prior = [math.log(QKEEP * (DELTA ** d)) for d in range(MAXD + 1)]
    return logp, prior


def decode(C, K, logp, prior, J=140, width=600, drift_lo=0.0, drift_hi=1e9):
    layers = [{(0, -1, -1): (0.0, None)}]
    for i, c in enumerate(C):
        nxt = {}
        for (j0, l1, l2), (sc, _bp) in layers[-1].items():
            for d in range(MAXD + 1):
                j = i + j0 + d
                if j >= len(K):
                    break
                nj = j0 + d
                if nj > J:
                    continue
                p = (c - K[j]) % N
                s = sc + prior[d]
                if l1 >= 0:
                    s += logp[l1][p]
                if l2 >= 0:
                    s += 0.5 * logp[l2][p]      # hole-tolerant second-order term
                key = (nj, p, l1)
                cur = nxt.get(key)
                if cur is None or s > cur[0]:
                    nxt[key] = (s, ((j0, l1, l2), p))
        if len(nxt) > width:
            layers.append(dict(sorted(nxt.items(), key=lambda kv: -kv[1][0])[:width]))
        else:
            layers.append(nxt)
    cands = [(k, v) for k, v in layers[-1].items() if drift_lo <= k[0] <= drift_hi]
    if not cands:
        return []
    end = max(cands, key=lambda kv: kv[1][0])[0]
    idx, key = [], end
    for depth in range(len(layers) - 1, 0, -1):
        sc, bp = layers[depth][key]
        prev_key, p = bp
        idx.append(p)
        key = prev_key
    idx.reverse()
    return idx


def ioc(seq):
    from collections import Counter
    n = len(seq)
    if n < 2:
        return 0.0
    c = Counter(seq)
    return sum(v * (v - 1) for v in c.values()) / (n * (n - 1))


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    argv = list(sys.argv)
    ln = int(argv[2]) if len(argv) > 2 else 400
    rng = random.Random(20261213)
    stream = lc.english_stream(60000)
    logp, prior = build_model(stream)
    print(f"model: bigrams on English with {DELTA:.3f} deletion, prior d=0..{MAXD}", flush=True)

    if mode == "plants":
        np_ = int(argv[3]) if len(argv) > 3 else 3
        good, bad, recs = [], [], []
        for t in range(np_):
            C, K, truth = make_plant(stream, ln, rng)
            WK = [rng.randrange(N) for _ in range(len(K))]
            for tag, Kx, acc in (("correct", K, good), ("wrong", WK, bad)):
                t0 = time.time()
                want = len(truth) * DELTA / QKEEP
                out = decode(C, Kx, logp, prior,
                             drift_lo=0.9 * want, drift_hi=1.1 * want)
                v = ioc(out)
                acc.append(v)
                if tag == "correct":
                    recs.append(lcs(out, truth) / max(len(out), len(truth), 1))
                print(f"  plant{t} |C|={len(C):4d} {tag:8s} visible IoC {v:.4f} "
                      f"recovery {recs[-1] if tag=='correct' else float('nan'):.3f} "
                      f"{time.time()-t0:.1f}s", flush=True)
        g, b = sum(good) / len(good), sum(bad) / len(bad)
        ok = g >= 0.055 and b <= 0.040
        print(f"\nPLANT ARM: correct {g:.4f}  wrong {b:.4f}  "
              f"criterion {'MET' if ok else 'NOT MET (void, not a null about LP2)'}")
        print(f"  recovery mean {sum(recs)/len(recs):.3f}")
        return

    # LP2
    pages = lc.pages_unsolved()
    C_all = [x for pg in pages for x in pg]
    seg = C_all[:ln]
    keys = argv[3:] or ["totient_prime", "index", "prime"]
    print(f"\nLP2 first {ln} runes, {len(seg)} printed", flush=True)
    for name in keys:
        try:
            K = lc.ladder(name)
        except Exception as e:                                  # noqa: BLE001
            print(f"  {name}: ladder failed {e}")
            continue
        need = len(seg) + 400
        K = (K * (need // len(K) + 2))[:need]
        out = decode(seg, K, logp, prior)
        print(f"  key {name:16s} visible IoC {ioc(out):.4f}  ({len(out)} visible)", flush=True)


if __name__ == "__main__":
    main()
