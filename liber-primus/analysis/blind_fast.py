#!/usr/bin/env python3
"""Fast version of the language-free adjudicator, with an exactness check against the slow one.

The slow screen carries the decoded plaintext as a list per path, which costs a copy per path per
position. Here a path is just an integer mask of the advances it took, and the plaintext is
reconstructed once at the end, so the inner loop is integer arithmetic only.

Correctness is not assumed: `--selftest` compares this against `blind_screen.blind_max_ioc` on random
cells and both key families, and the values must be identical to the last digit.
"""
import importlib.util
import os
import random
import sys

ARGV = list(sys.argv)      # blind_screen sets sys.argv = ["x"] on import
HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.argv = ["x"]
    spec.loader.exec_module(mod)
    return mod


bs = _load("bs", os.path.join(HERE, "blind_screen.py"))
N = bs.N
C = bs.C
L = bs.L


def ioc29(counts, n):
    return N * sum(v * (v - 1) for v in counts) / (n * (n - 1))


def blind_fast(cseg, K, sign=1, const=0, reflect=False):
    """Max IoC*29 over legal skip paths; returns (best, n_final_paths)."""
    n = len(cseg)
    c = [(N - 1 - x) for x in cseg] if reflect else cseg
    Kt = [((sign * x) - const) % N for x in K]
    m = len(Kt)
    # paths: (offset_prev, mask)  -- mask stores the adv/2 taken at each position, 2 bits each
    paths = [(0, 0)]
    offs = [0]
    for i in range(1, n):
        prev_c = c[i - 1]
        nxt = []
        ci = c[i]
        for o, mask in paths:
            base = i + o
            advs = None
            if base + 2 < m and (ci - Kt[base + 2] + Kt[base]) % N == prev_c:
                if base + 4 < m and (ci - Kt[base + 4] + Kt[base + 2]) % N == prev_c:
                    advs = (0, 2, 4)
                else:
                    advs = (0, 2)
            if advs is None:
                nxt.append((o, mask))
            else:
                for a in advs:
                    nxt.append((o + a, mask | ((a // 2) << (2 * (i - 1)))))
        paths = nxt
        if len(paths) > 4000:                      # safety valve only
            paths = paths[:4000]
    best = 0.0
    for o, mask in paths:
        counts = [0] * N
        counts[c[0] - Kt[0]] += 1
        kk = Kt
        off = 1                       # key index used at position i is i + off - 1
        mm = mask
        for i in range(1, n):
            off += (mm & 3) * 2
            mm >>= 2
            counts[(c[i] - kk[i + off - 1]) % N] += 1
        v = ioc29(counts, n)
        if v > best:
            best = v
    return best, len(paths)


if __name__ == "__main__":
    if "--selftest" in ARGV:
        rng = random.Random(11)
        sys.path.insert(0, os.path.join(bs._d.L.LP, "analysis", "round19", "G4"))
        import gen_tex as GT  # noqa: E402
        worst = 0.0
        cases = []
        for _ in range(25):
            cases.append(([rng.randrange(N) for _ in range(L * 4 + 128)], 1, 0, False))
            cases.append(([rng.randrange(N) for _ in range(L * 4 + 128)], -1, 3, True))
            sd = rng.randrange(1, 2**31 - 1)
            cases.append((GT.pgf_rnd29(sd, L * 4 + 128), -1, 0, False))
            cases.append((GT.pgf_rnd29(sd, L * 4 + 128), 1, 0, True))
        for K, sgn, const, refl in cases:
            a, na = bs.blind_max_ioc(C[:L], K, sign=sgn, const=const, reflect=refl)
            b, nb = blind_fast(C[:L], K, sign=sgn, const=const, reflect=refl)
            worst = max(worst, abs(a - b))
        print(f"selftest: {len(cases)} cells, max |slow - fast| = {worst:.12f}")
        print("EXACT" if worst < 1e-12 else "MISMATCH — do not use the fast screen")
    else:
        import time
        rng = random.Random(3)
        K = [rng.randrange(N) for _ in range(L * 4 + 128)]
        t = time.time()
        for _ in range(200):
            blind_fast(C[:L], K)
        dt = (time.time() - t) / 200
        print(f"fast screen: {dt*1000:.2f} ms per cell -> "
              f"{int(3_214_080*4*dt/60)} min for 3,214,080 seeds x 4 variants")
