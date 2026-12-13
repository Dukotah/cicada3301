"""Construction-aware key-in-hand decoders for RETSAM3301's C17 members (#31): V-PRODUCT and V-INTERVAL, hidden
state UNKNOWN, trigram GP-rune LM trained on Moby Dick. Maintainer adjudication probe (2026-12-13): reads V-PRODUCT
20/20 (mean LCS 0.998) and V-INTERVAL 20/20 (0.958) at seed 777001. Needs v_product.py / v_interval.py from #31
in the working directory. Run: python -B challenges/examples/c17_construction_aware_decoders.py [n_plants]"""
import math, os, sys, importlib.util
from collections import defaultdict
sys.path.insert(0, "challenges")
import c17_construction_space as X
import c11_alt_constructions as C11
import skipdecode as sk

N = 29


def load(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


# ---- trigram LM
import re
txt = open("liber-primus/data/keys/armada18/melville_moby_dick.txt", encoding="utf8", errors="ignore").read()
s = txt.find("*** START OF"); txt = txt[s:s + 1_200_000]
stream = []
for m in re.finditer(r"[A-Za-z]+", txt):
    stream.extend(sk.eng_to_idx(m.group()))
print("LM training runes", len(stream), flush=True)
tri = defaultdict(lambda: [0.0] * N)
for a, b, c in zip(stream, stream[1:], stream[2:]):
    tri[(a, b)][c] += 1
LOGP = {}
for k, v in tri.items():
    t = sum(v) + 0.5 * N
    LOGP[k] = [math.log((x + 0.5) / t) for x in v]
DEF = [math.log(1.0 / N)] * N


def lp(a, b, c):
    return LOGP.get((a, b), DEF)[c]


def beam(init, expand, n_steps, W=1500):
    """generic beam: state tuple (key for dedupe) -> (score, out list). expand(state, step) -> [(newstate, letters, pen)]"""
    beams = {(init, ()): (0.0, [])}
    for t in range(n_steps):
        nxt = {}
        for stk, (sc, out) in beams.items():
            st = stk[0] if isinstance(stk, tuple) and len(stk) == 2 and isinstance(stk[1], tuple) else stk
            for ns, letters, pen in expand(st, t):
                a, b = (out[-2] if len(out) >= 2 else 0), (out[-1] if len(out) >= 1 else 0)
                s2 = sc + pen
                prev = [a, b] + []
                l2 = list(out)
                for L_ in letters:
                    s2 += lp(l2[-2] if len(l2) >= 2 else 0, l2[-1] if len(l2) >= 1 else 0, L_)
                    l2.append(L_)
                key = (ns, tuple(l2[-2:]))
                if key not in nxt or nxt[key][0] < s2:
                    nxt[key] = (s2, l2)
        beams = dict(sorted(nxt.items(), key=lambda kv: -kv[1][0])[:W])
        beams = {k: v for k, v in beams.items()}
    best = max(beams.items(), key=lambda kv: kv[1][0])
    return best[1][1]


def dec_product(C, K):
    """State = previous masked x. No knowledge of rewrite positions: branch 'rewritten (x=0)' with a penalty."""
    PEN = math.log(0.0276 * 0.81 + 1e-9)   # ~ P(rewrite at a position)
    NOPEN = math.log(1 - 0.0276 * 0.81)
    inv = {a: pow(a, -1, N) for a in range(1, N)}

    def expand(prev, i):
        i1 = i + 1
        if i1 >= len(C):
            return []
        d = (C[i1] - C[i1 - 1]) % N
        u = prev or 1
        x1 = d * inv[u] % N
        res = [(x1, [(x1 - K[i1]) % N], NOPEN)]
        if d != 0 and x1 != 0:
            res.append((0, [(0 - K[i1]) % N], PEN))
        return res
    # first rune
    x0 = C[0]
    first = (x0 - K[0]) % N
    out = beam(x0, expand, len(C) - 1)
    return out  # letters after the first (first handled below)


def dec_interval(C, K):
    def cands(i):
        b = min(2, len(C) - i)
        m, y = 1, 0
        for j in range(i, i + b):
            d = (C[j] - C[j - 1]) % N
            if d:
                m *= 28; y = y * 28 + d - 1
        n = N ** b
        lo = -((-(n * y - m + 1)) // m)
        hi = (n * y + n - 1) // m
        res = []
        for x in range(max(lo, 0), min(hi, n - 1) + 1):
            xx, ls = x, []
            for j in range(b):
                xx, dig = divmod(xx, N)
                ls.append((dig - K[i + j]) % N)
            res.append(ls)
        return res

    def expand(_, t):
        i = 1 + 2 * t
        return [(0, ls, 0.0) for ls in cands(i)]
    return beam(0, expand, (len(C) - 1 + 1) // 2)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    for name, fn, dec in (("v_product.py", None, dec_product), ("v_interval.py", None, dec_interval)):
        mod = load(name)
        plants = X.make_plants(mod.encipher, n, 777001, 29, mod.EXPANSION)
        ok = 0; recs = []
        for truth, C_, K, state, WK in plants:
            out = dec(C_, K)
            first = (C_[0] - K[0]) % N
            out = [first] + list(out)
            r = C11.lcs(out, truth) / max(len(out), len(truth))
            recs.append(r); ok += r >= 0.85
        print(name, "LM key-in-hand, state UNKNOWN:", ok, "/", n, "mean LCS %.3f" % (sum(recs) / len(recs)), flush=True)


main()
