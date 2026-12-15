"""C24 tier-1 qualifier attack: recover a java.util.Random state from a 60-rune crib, on CPU, in seconds.

    python challenges/examples/c24_tier1_attack.py --dev-seed 11            # dev tier 1, answer checked locally
    python challenges/examples/c24_tier1_attack.py --tier1                  # the sealed tier 1 (writes state JSON)

Method (a hidden-number lattice, one reduction for every guess):

1. Crib -> key. Inside the crib we know p and c, so each accepted key symbol is k = c - p (mod 29). A key skip
   inside the crib shifts the key index, so hypotheses are tried in order: skip-free windows of 16, then of 12,
   then 24-rune windows with one skip at each place (the skipped key is known too: it equals c[q-1] - p[q]).
2. Java nextInt(29) = h % 29 with h = X_t >> 17 (the top 31 bits of the 48-bit LCG state after step t; the
   rejection branch has probability 8/2^31 per draw and is ignored). Split the window's first post-step state
   X = 2^17 H + L. For a fixed low part L, h_t = (a^t H + g_t(L)) mod 2^31 EXACTLY, with g_t(L) the top 31 bits of
   (a^t L + c_t) mod 2^48. The constraint h_t = k_t (mod 29) becomes, with u = 29^-1 mod 2^31,
        z_t = u (a^t H + g_t(L) - k_t) mod 2^31  must lie in [0, 2^31/29)        (h_t = k_t + 29 z_t)
   i.e. n values of an affine map of H are all SMALL mod 2^31: a hidden-number / CVP problem.
3. The lattice {x : x_t = (A_t/A_0) x_0 mod 2^31} depends only on the multipliers, not on L or k, so it is LLL-
   reduced ONCE (sympy). For every L in [0, 2^17) at once (numpy), Babai rounding against the target
   (2^31/58 - u (g_t(L) - k_t)) gives the unique H if one exists; survivors are re-checked exactly.
4. The state found is at key index a + w + s, where s (the key skips before the crib) is unknown: step back over
   s = 0..S and keep the s whose keystream deciphers block 0 of the cipher exactly (the checker's own
   block-hash test, tierlib.exact_decipher). Output: the state48 at key index 0, as the checker's JSON.

Cost: one LLL (n ~ 16) plus ~2^17 x n^2 flops per window. Information check: n windows of 4.86 bits each must
beat 48 bits, so n >= 10; n = 16 gives Babai a comfortable margin.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "c24"))
import generators as G  # noqa: E402
import tierlib as T  # noqa: E402

M31 = 1 << 31
M48 = 1 << 48
A, CINC = G.J_MULT, G.J_ADD
U29 = pow(29, -1, M31)
LBITS = 17


def lll_reduce(rows):
    from sympy import ZZ
    from sympy.polys.matrices import DomainMatrix
    dm = DomainMatrix([[ZZ(v) for v in r] for r in rows], (len(rows), len(rows[0])), ZZ)
    return [[int(v) for v in r] for r in dm.lll().to_Matrix().tolist()]


class Solver:
    def __init__(self, n, offsets=None):
        """Equations at key-index offsets t (default 0..n-1; offsets[0] must be 0)."""
        self.offsets = list(range(n)) if offsets is None else list(offsets)
        self.n = n = len(self.offsets)
        assert self.offsets[0] == 0
        # a^t and c_t (state_t = a^t X + c_t mod 2^48)
        at, ct, s_a, s_c, t = [], [], 1, 0, 0
        for want in self.offsets:
            while t < want:
                s_a, s_c, t = (s_a * A) % M48, (s_c * A + CINC) % M48, t + 1
            at.append(s_a)
            ct.append(s_c)
        self.at48 = np.array(at, dtype=np.uint64)
        self.ct48 = np.array(ct, dtype=np.uint64)
        At = [(U29 * (x % M31)) % M31 for x in at]          # z_t = At * H + Dt (mod 2^31)
        self.At = At
        inv0 = pow(At[0], -1, M31)
        ratio = [(x * inv0) % M31 for x in At]               # x_t = ratio_t * x_0 (mod 2^31)
        rows = [ratio] + [[M31 if j == i else 0 for j in range(n)] for i in range(1, n)]
        t0 = time.time()
        self.R = np.array(lll_reduce(rows), dtype=np.float64)
        self.lll_s = time.time() - t0
        self.Rinv = np.linalg.inv(self.R)
        self.Ri = np.array(lll_reduce(rows), dtype=np.int64)
        self.inv0 = inv0
        L = np.arange(1 << LBITS, dtype=np.uint64)
        # g_t(L) = ((a^t L + c_t) mod 2^48) >> 17  (uint64 multiply wraps mod 2^64, and 2^48 | 2^64)
        self.g = (((L[:, None] * self.at48[None, :]) + self.ct48[None, :]) & np.uint64(M48 - 1)) >> np.uint64(LBITS)
        self.L = L

    def solve(self, ks):
        """All 48-bit X (window's first post-step state) whose n outputs mod 29 equal ks."""
        n = self.n
        k = np.array(ks[:n], dtype=np.uint64)
        D = ((self.g + (np.uint64(M31) - k)[None, :]) % np.uint64(M31)) * np.uint64(U29) % np.uint64(M31)
        half = M31 // 58
        tgt = (np.int64(half) - D.astype(np.int64)) % M31                 # want x = tgt + small, |small| <= half
        coef = np.rint(tgt.astype(np.float64) @ self.Rinv).astype(np.int64)
        x = coef @ self.Ri                                                   # lattice vectors (int64, exact)
        err = (x - tgt + M31 // 2) % M31 - M31 // 2                          # wrap to (-2^30, 2^30]
        ok = np.all(np.abs(err) <= half + 1, axis=1)
        out = []
        for li in np.nonzero(ok)[0]:
            x0 = int(x[li, 0]) % M31
            H = (x0 * self.inv0) % M31                                        # x_0 = A_0 H (mod 2^31)
            X = (H << LBITS) | int(self.L[li])
            if check(X, ks, self.offsets):
                out.append(X)
        return out


def check(X, ks, offsets=None):
    offsets = offsets or list(range(len(ks)))
    s, t = X, 0
    for want, k in zip(offsets, ks):
        while t < want:
            s, t = (s * A + CINC) % M48, t + 1
        if (s >> 17) % 29 != k:
            return False
    return True


def hypotheses(a, C, P, ks):
    """(label, window start w, offsets, key values): skip-free windows of 16, then of 12, then 24-rune windows
    with ONE key skip before crib index q (the skipped key is known too: it would have doubled, so it equals
    c[q-1] - p[q])."""
    m = len(P)
    for n in (16, 12):
        for w in range(0, m - n + 1):
            yield f"clean n={n} w={w}", w, list(range(n)), ks[w:w + n]
    span = 24
    for w in range(0, m - span + 1, 4):
        for q in range(1, span):
            offs = [i if i < q else i + 1 for i in range(span)] + [q]
            vals = ks[w:w + span] + [(C[a + w + q - 1] - P[w + q]) % 29]
            order = sorted(range(len(offs)), key=lambda i: offs[i])
            yield f"one skip w={w} q={q}", w, [offs[i] for i in order], [vals[i] for i in order]


def attack(C, crib, hashes, max_skips=None, log=print):
    a, P = crib["cipher_pos"], crib["plaintext"]
    ks = [(C[a + i] - P[i]) % 29 for i in range(len(P))]
    t0 = time.time()
    S = max_skips if max_skips is not None else a // 10 + 60
    cache, tried = {}, 0
    for label, w, offs, vals in hypotheses(a, C, P, ks):
        key = tuple(offs)
        if key not in cache:
            cache[key] = Solver(len(offs), offs)
        Xs = cache[key].solve(vals)
        tried += 1
        if Xs:
            log(f"  {label}: {len(Xs)} candidate state(s) after {tried} hypotheses, {time.time() - t0:.1f}s")
        for X in Xs:
            # X is the state AFTER the output at key index a + w + s; state48 before output 0 = X stepped back
            for s in range(S + 1):
                st0 = G.java_step_back(X, a + w + s + 1)
                st = {"generator": "java.util.Random", "state48": st0, "discard": 0}
                K = T.keystream(st, T.BLOCK * 2)
                _, nb, _ = T.exact_decipher(C[:T.BLOCK], K, hashes[:1])
                if nb == 1:
                    log(f"  key skips before crib position {a + w}: {s}; block 0 deciphers exactly")
                    return st, time.time() - t0
        if Xs:
            log("  candidate found but no skip offset deciphers block 0; next hypothesis")
    return None, time.time() - t0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dev-seed", type=int)
    ap.add_argument("--tier1", action="store_true", help="attack the sealed challenges/c24/tier1.txt")
    ap.add_argument("--out", default="c24_tier1_state.json")
    a = ap.parse_args()
    if a.dev_seed is not None:
        rec = T.dev_tier(1, a.dev_seed)
        C, crib, hashes = rec["cipher"], rec["crib"], T.block_hashes(rec["plaintext"])
        print(f"dev tier 1, seed {a.dev_seed}: {len(C)} runes, crib at {crib['cipher_pos']}")
    elif a.tier1:
        d = os.path.join(HERE, "..", "c24")
        com = json.load(open(os.path.join(d, "COMMITMENTS.json")))["tiers"]["1"]
        C = T.runes_of(open(os.path.join(d, com["cipher_file"]), encoding="utf-8").read())
        crib = json.load(open(os.path.join(d, "tier1_crib.json")))
        hashes = com["block_hashes"]
        print(f"sealed tier 1: {len(C)} runes, crib at {crib['cipher_pos']}")
    else:
        ap.error("--dev-seed S or --tier1")
    st, secs = attack(C, crib, hashes)
    if st is None:
        print(f"NO STATE FOUND ({secs:.1f}s)")
        sys.exit(1)
    print(f"recovered state48 = {st['state48']} in {secs:.1f}s wall, 1 core")
    if a.dev_seed is not None:
        ok = st["state48"] == rec["state"]["state48"]
        print("matches the dev answer" if ok else "DIFFERS from the dev answer (equivalent keystream?)")
    json.dump(st, open(a.out, "w"))
    print(f"wrote {a.out}; check with: python challenges/c24_prng_state.py "
          f"{'--dev-tier 1 --seed ' + str(a.dev_seed) if a.dev_seed is not None else '--tier 1'} --state {a.out}")


if __name__ == "__main__":
    main()
