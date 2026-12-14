"""Fast exact decoder: same model as dpdecode.viterbi, but O(n) memory and memoised scoring.

Two fixes over the first version:
  * the plaintext path is stored as parent pointers, not as a copied list per state
    (`idxs + [p]` was O(n) per transition => O(n^2) overall, the real reason a 12,956-rune
    decode took ~30 s);
  * quadgram transitions are memoised by (rune index, 3-letter tail), so the same
    (rune, tail) pair is scored once instead of once per state per position.

Model unchanged (validated in dpdecode.py): a skip transition k -> k+2 at position i is
legal iff (c_i - K[i+k+2] + K[i+k]) mod 29 == c_{i-1}.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("dp", os.path.join(HERE, "dpdecode.py"))
_d = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(_d)

N = _d.N
TRANS = _d.TRANS
Q = _d.Q
_DIV = _d.DIV
_FIR = _d.FIR
inv_inner = _d.inv_inner

_CACHE = {}


def _step(p, tail):
    """(quadgram delta, new tail) for appending rune p to a 3-letter tail."""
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


def viterbi_fast(C, K, inner="none", start=0, width=200):
    layers = [{(start, ""): (0.0, None)}]     # state -> (score, (prev_state, rune))
    for i, c in enumerate(C):
        prev_c = C[i - 1] if i > 0 else None
        nxt = {}
        for (j0, tail), (sc, _bp) in layers[-1].items():
            advs = (0,)
            if prev_c is not None and i + j0 + 2 < len(K):
                if (c - K[i + j0 + 2] + K[i + j0]) % N == prev_c:
                    advs = (0, 2)
                    if (i + j0 + 4 < len(K)
                            and (c - K[i + j0 + 4] + K[i + j0 + 2]) % N == prev_c):
                        advs = (0, 2, 4)
            for adv in advs:
                j = i + j0 + adv
                if j >= len(K):
                    continue
                p = inv_inner((c - K[j]) % N, i, inner)
                ds, nt = _step(p, tail)
                s2 = sc + ds
                key = (j0 + adv, nt)
                cur = nxt.get(key)
                if cur is None or s2 > cur[0]:
                    nxt[key] = (s2, ((j0, tail), p))
        if len(nxt) > width:
            layers.append(dict(sorted(nxt.items(), key=lambda kv: -kv[1][0])[:width]))
        else:
            layers.append(nxt)
    end_key, (best, _bp) = max(layers[-1].items(), key=lambda kv: kv[1][0])
    # reconstruct
    idx, key = [], end_key
    for depth in range(len(layers) - 1, 0, -1):
        sc, bp = layers[depth][key]
        prev_key, p = bp
        idx.append(p)
        key = prev_key
    idx.reverse()
    text = "".join(TRANS[p] for p in idx)
    n = max(1, len(text) - 3)
    return {"text": text, "plain_idx": idx, "score": round(best / n, 4), "raw": best}


if __name__ == "__main__":
    import time
    _m = _d.m
    pages = _m.pages_unsolved()
    C_all = [x for pg in pages for x in pg]
    K = _m.ladder("totient_prime")
    P = _m.english_stream(len(C_all))
    C = _m.enc_book(P, K)
    t = time.time()
    r = viterbi_fast(C, K, width=200)
    el = time.time() - t
    rec = sum(1 for a, b in zip(r["plain_idx"], P) if a == b) / len(P)
    print(f"fast: {el:.1f}s recovery {rec:.4f} score {r['score']:.2f} (was ~30 s, 0.9994)")
