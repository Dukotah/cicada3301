"""V-DELETE decoder: the construction my instrument was blind to.

Model (upstream challenges/c11_alt_constructions.py, enc_delete):
  A = strict_filter(P, K)      # no adjacent equal in A
  C = [a for a in A if kept]   # each a deleted with p = 0.187
A deleted rune takes its plaintext rune and its key symbol with it.  So the printed
stream is the filter output with holes, and decoding means re-synchronising the key
pointer: before each printed rune the decoder may consume d = 0,1,2,... extra key
symbols, each of which stands for a deleted rune whose plaintext is lost.

State: (j0, tail) where j0 = key pointer minus position, tail = 3-letter quadgram tail.
Score: quadgram of the recovered (visible) plaintext, with unknown positions simply
absent -- that is exactly the information a deleted rune leaves.

Usage: py -3 lane_delete.py plants [n] [J]      # decoder validation
       py -3 lane_delete.py lp2 [n] [J] [key]   # LP2 segments, ladder/atbash/shift keys
"""
import importlib.util
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dpdecode as _d  # noqa: E402

N = 29
TRANS, Q = _d.TRANS, _d.Q
inv_inner = _d.inv_inner
_m = _d.m

_CACHE = {}


def _step(p, tail):
    key = (p, tail)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    letters = TRANS[p]
    s = 0.0
    t = tail + letters
    while len(t) >= 4:
        s += Q.d.get(t[:4], Q.floor)
        t = t[1:]
    out = (s, t)
    _CACHE[key] = out
    return out


def strict(P, K, mod=N):
    out, j, cp = [], 0, None
    for p in P:
        while (p + K[j]) % mod == cp:
            j += 1
        cp = (p + K[j]) % mod
        out.append(cp)
        j += 1
    return out


def decode(C, K, J=12, D=3, width=160, start_j0=0):
    """Beam/viterbi over (drift, quadgram tail).  Returns visible plaintext indices."""
    layers = [{(start_j0, ""): (0.0, None)}]
    for i, c in enumerate(C):
        nxt = {}
        for (j0, tail), (sc, _bp) in layers[-1].items():
            for dd in range(D + 1):
                j = i + j0 + dd
                if j >= len(K):
                    break
                nj0 = j0 + dd
                if nj0 > J:
                    continue
                p = inv_inner((c - K[j]) % N, i, "none")
                ds, nt = _step(p, tail)
                s2 = sc + ds
                key = (nj0, nt)
                cur = nxt.get(key)
                if cur is None or s2 > cur[0]:
                    nxt[key] = (s2, ((j0, tail), p))
        if len(nxt) > width:
            layers.append(dict(sorted(nxt.items(), key=lambda kv: -kv[1][0])[:width]))
        else:
            layers.append(nxt)
    end_key, (best, _bp) = max(layers[-1].items(), key=lambda kv: kv[1][0])
    idx, key = [], end_key
    for depth in range(len(layers) - 1, 0, -1):
        sc, bp = layers[depth][key]
        prev_key, p = bp
        idx.append(p)
        key = prev_key
    idx.reverse()
    return {"plain_idx": idx, "score": best / max(1, len(idx) - 3)}


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def make_plant(stream, ln, rng, delta=0.187):
    import random
    a = rng.randrange(0, len(stream) - ln)
    P = stream[a:a + ln]
    K = [rng.randrange(N) for _ in range(6 * ln)]
    A = strict(P, K)
    keep = [rng.random() >= delta for _ in A]
    C = [c for c, k in zip(A, keep) if k]
    truth = [p for p, k in zip(P, keep) if k]
    return C, K, truth


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    ln = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
    J = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    import random
    rng = random.Random(20261212)
    stream = _m.english_stream(60000)
    if mode == "plants":
        for t in range(3):
            C, K, truth = make_plant(stream, ln, rng)
            WK = [rng.randrange(N) for _ in K]
            for tag, Kx in (("correct", K), ("wrong", WK)):
                t0 = time.time()
                r = decode(C, Kx, J=J)
                el = time.time() - t0
                out = r["plain_idx"]
                rec = lcs(out, truth) / max(len(out), len(truth), 1)
                print(f"plant{t} |C|={len(C)} truth={len(truth)} {tag:8s} "
                      f"recovery {rec:.3f} score {r['score']:.2f} {el:.1f}s")
        return
    # LP2 segments
    pages = _m.pages_unsolved()
    C_all = [x for pg in pages for x in pg]
    keyname = sys.argv[4] if len(sys.argv) > 4 else "totient_prime"
    K = _m.ladder(keyname)
    K = (K * (len(C_all) // len(K) + 2))[: len(C_all) + 6 * J + 10]
    seg = C_all[:ln]
    t0 = time.time()
    r = decode(seg, K, J=J)
    print(f"LP2 first {ln} runes, key {keyname}: score {r['score']:.3f} "
          f"visible {len(r['plain_idx'])} {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
