"""R49-T1 order-free recognizer.

Every standing screen and decoder (pf_v4, beam_v3, panel-R36) scores ORDERED n-grams, so a correct key over a
rune-transposed plaintext (or a plaintext under an extra monoalphabetic layer the panel does not model) is rejected.
This module decodes a candidate keystream through LP2 with the output-side key-skip relation, choosing skips only
where the cipher makes them self-consistent, and scores the decode with order-free, alphabet-free statistics:

  ioc   = 29 * sum f_i^2 of the decoded runes (1.0 for a wrong key; 1.6-2.3 for every panel register)

IoC is invariant under any permutation of the plaintext positions AND any fixed relabelling of the plaintext alphabet
(atbash, a constant shift, a monoalphabetic layer), so one statistic covers ordered text, transposed text and
substituted text at once.

Skip relation (sign s, c = p + s*k): key k_j is rejected at position i iff p_i + s*k_j == c_(i-1). Given c and k, a skip
of m keys at i is self-consistent iff (c_(i-1) - s*k_(j+t)) == (c_i - s*k_(j+m)) for t = 0..m-1. Elsewhere no skip is
possible, so the decode is deterministic except at ~1/29 of positions, where a small beam keeps both branches.
"""
import numpy as np
from numba import njit, prange

N = 29


@njit(cache=True)
def decode_ioc(ct, key, j0, s, L, W, logf):
    """Beam decode of ct[:L] from key[j0:], sign s. Returns (best ioc*29, best mixture loglik, keys consumed).
    logf: (29,) log unigram of a register mixture, used only to rank skip branches."""
    # beam arrays
    bj = np.full(W, -1, np.int64)
    bsc = np.full(W, -1e18)
    bcnt = np.zeros((W, N), np.int64)
    bj[0] = j0
    bsc[0] = 0.0
    nb = 1
    nj = np.empty(3 * W, np.int64)
    nsc = np.empty(3 * W)
    ncnt = np.zeros((3 * W, N), np.int64)
    K = len(key)
    for i in range(L):
        c = ct[i]
        cp = ct[i - 1] if i > 0 else -1
        m_ = 0
        for b in range(nb):
            j = bj[b]
            for m in range(3):
                if j + m >= K:
                    break
                p = (c - s * key[j + m]) % N
                ok = True
                if m > 0:
                    if cp < 0:
                        ok = False
                    else:
                        for t in range(m):
                            if (cp - s * key[j + t]) % N != p:
                                ok = False
                                break
                if not ok:
                    continue
                nj[m_] = j + m + 1
                nsc[m_] = bsc[b] + logf[p]
                for a in range(N):
                    ncnt[m_, a] = bcnt[b, a]
                ncnt[m_, p] += 1
                m_ += 1
        if m_ == 0:
            break
        # keep top W
        order = np.argsort(-nsc[:m_])
        nb = min(W, m_)
        for r in range(nb):
            q = order[r]
            bj[r] = nj[q]
            bsc[r] = nsc[q]
            for a in range(N):
                bcnt[r, a] = ncnt[q, a]
    best = 0
    for r in range(1, nb):
        if bsc[r] > bsc[best]:
            best = r
    tot = 0
    ss = 0
    for a in range(N):
        tot += bcnt[best, a]
        ss += bcnt[best, a] * (bcnt[best, a] - 1)
    ioc = N * ss / max(1, tot * (tot - 1))
    return ioc, bsc[best], bj[best] - j0


@njit(parallel=True, cache=True)
def sweep(ct, key, offsets, s, L, W, logf, out):
    """out[k] = ioc of decoding ct[:L] from key[offsets[k]:]."""
    for k in prange(len(offsets)):
        out[k] = decode_ioc(ct, key, offsets[k], s, L, W, logf)[0]


# ------------------------------------------------------------------ key families
def primes_upto(n):
    s = np.ones(n + 1, bool)
    s[:2] = False
    for i in range(2, int(n ** 0.5) + 1):
        if s[i]:
            s[i * i::i] = False
    return np.nonzero(s)[0]


def totients(n):
    phi = np.arange(n + 1)
    for p in primes_upto(n):
        phi[p::p] -= phi[p::p] // p
    return phi


def digits(const, n):
    import mpmath
    mpmath.mp.dps = n + 20
    v = {"pi": mpmath.pi, "e": mpmath.e, "sqrt2": mpmath.sqrt(2), "phi": mpmath.phi}[const]
    s = mpmath.nstr(v, n + 10, strip_zeros=False).replace(".", "")
    return np.array([int(ch) for ch in s[:n]], dtype=np.int64)


GP_PRIMES = np.array([2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89,
                      97, 101, 103, 107, 109], dtype=np.int64)


def numeric_streams(n):
    """name -> int64 stream of length n (values reduced mod 29 here)."""
    P = primes_upto(20 * n + 1000)[:n + 2]
    phi = totients(n + 2)
    fib = np.zeros(n, np.int64)
    a, b = 0, 1
    for i in range(n):
        fib[i] = a
        a, b = b, (a + b) % N
    luc = np.zeros(n, np.int64)
    a, b = 2, 1
    for i in range(n):
        luc[i] = a
        a, b = b, (a + b) % N
    idx = np.arange(n, dtype=np.int64)
    S = {
        "primes": P[:n],
        "phi_primes": P[:n] - 1,                 # AN END's key family
        "phi_n": phi[1:n + 1],
        "naturals": idx + 1,
        "fibonacci": fib,
        "lucas": luc,
        "prime_gaps": np.diff(P[:n + 1]),
        "squares": (idx + 1) ** 2,
        "triangular": (idx + 1) * (idx + 2) // 2,
        "prime_index_primes": P[np.minimum(P[:n] - 1, len(P) - 1)],
        "gp_prime_cycle": GP_PRIMES[idx % 29],
        "primes_div2": P[:n] // 2,
        "phi_primes_rev_digits": np.array([int(str(int(x))[::-1]) for x in P[:n] - 1], dtype=np.int64),
    }
    for c in ("pi", "e", "sqrt2", "phi"):
        S["digits_" + c] = digits(c, n)
    return {k: (np.asarray(v, np.int64) % N) for k, v in S.items()}


@njit(cache=True)
def decode_ioc_adv(ct, key, j0, s, L, W, logf, adv):
    """decode_ioc generalised to a rejection that consumes `adv` draws (adv=1 keyskip1, adv=2 keyskip2):
    m rejections at position i mean tries at j, j+adv, ..., accepted at j+m*adv; next position starts at j+m*adv+1."""
    bj = np.full(W, -1, np.int64)
    bsc = np.full(W, -1e18)
    bcnt = np.zeros((W, N), np.int64)
    bj[0] = j0
    bsc[0] = 0.0
    nb = 1
    nj = np.empty(3 * W, np.int64)
    nsc = np.empty(3 * W)
    ncnt = np.zeros((3 * W, N), np.int64)
    K = len(key)
    for i in range(L):
        c = ct[i]
        cp = ct[i - 1] if i > 0 else -1
        m_ = 0
        for b in range(nb):
            j = bj[b]
            for m in range(3):
                ja = j + m * adv
                if ja >= K:
                    break
                p = (c - s * key[ja]) % N
                ok = True
                if m > 0:
                    if cp < 0:
                        ok = False
                    else:
                        for t in range(m):
                            if (cp - s * key[j + t * adv]) % N != p:
                                ok = False
                                break
                if not ok:
                    continue
                nj[m_] = ja + 1
                nsc[m_] = bsc[b] + logf[p]
                for a in range(N):
                    ncnt[m_, a] = bcnt[b, a]
                ncnt[m_, p] += 1
                m_ += 1
        if m_ == 0:
            break
        order = np.argsort(-nsc[:m_])
        nb = min(W, m_)
        for r in range(nb):
            q = order[r]
            bj[r] = nj[q]
            bsc[r] = nsc[q]
            for a in range(N):
                bcnt[r, a] = ncnt[q, a]
    best = 0
    for r in range(1, nb):
        if bsc[r] > bsc[best]:
            best = r
    tot = 0
    ss = 0
    for a in range(N):
        tot += bcnt[best, a]
        ss += bcnt[best, a] * (bcnt[best, a] - 1)
    return N * ss / max(1, tot * (tot - 1))


@njit(cache=True)
def decode_ioc_v(ct, key, j0, s, L, W, logf, adv, intr):
    """decode_ioc_adv plus optional F-interrupters (intr=1): at a cipher rune F (index 0) the beam also keeps the
    branch 'unenciphered plaintext F, key not advanced' (the solved-page DIVINITY / FIRFUMFERENFE convention)."""
    bj = np.full(W, -1, np.int64)
    bsc = np.full(W, -1e18)
    bcnt = np.zeros((W, N), np.int64)
    bj[0] = j0
    bsc[0] = 0.0
    nb = 1
    nj = np.empty(4 * W, np.int64)
    nsc = np.empty(4 * W)
    ncnt = np.zeros((4 * W, N), np.int64)
    K = len(key)
    for i in range(L):
        c = ct[i]
        cp = ct[i - 1] if i > 0 else -1
        m_ = 0
        for b in range(nb):
            j = bj[b]
            if intr == 1 and c == 0:
                nj[m_] = j
                nsc[m_] = bsc[b] + logf[0]
                for a in range(N):
                    ncnt[m_, a] = bcnt[b, a]
                ncnt[m_, 0] += 1
                m_ += 1
            for m in range(3):
                ja = j + m * adv
                if ja >= K:
                    break
                p = (c - s * key[ja]) % N
                ok = True
                if m > 0:
                    if cp < 0:
                        ok = False
                    else:
                        for t in range(m):
                            if (cp - s * key[j + t * adv]) % N != p:
                                ok = False
                                break
                if not ok:
                    continue
                nj[m_] = ja + 1
                nsc[m_] = bsc[b] + logf[p]
                for a in range(N):
                    ncnt[m_, a] = bcnt[b, a]
                ncnt[m_, p] += 1
                m_ += 1
        if m_ == 0:
            break
        order = np.argsort(-nsc[:m_])
        nb = min(W, m_)
        for r in range(nb):
            q = order[r]
            bj[r] = nj[q]
            bsc[r] = nsc[q]
            for a in range(N):
                bcnt[r, a] = ncnt[q, a]
    best = 0
    for r in range(1, nb):
        if bsc[r] > bsc[best]:
            best = r
    tot = 0
    ss = 0
    for a in range(N):
        tot += bcnt[best, a]
        ss += bcnt[best, a] * (bcnt[best, a] - 1)
    return N * ss / max(1, tot * (tot - 1))


@njit(parallel=True, cache=True)
def sweep_v(ct, key, offsets, s, L, W, logf, adv, intr, out):
    for k in prange(len(offsets)):
        out[k] = decode_ioc_v(ct, key, offsets[k], s, L, W, logf, adv, intr)


@njit(cache=True)
def decode_fast(ct, key, j0, s, L, logf, mmax, abort_at, abort_ioc):
    """Two-branch-beam decode (W=4) with a no-copy fast path for the ~96 % of positions with one consistent option,
    up to `mmax` consecutive rejections, and an early exit: after `abort_at` runes, return the running IoC if it is
    below `abort_ioc` (a wrong key). Same statistic as decode_ioc."""
    W = 4
    bj = np.full(W, -1, np.int64)
    bsc = np.full(W, -1e18)
    bcnt = np.zeros((W, N), np.int64)
    bj[0] = j0
    bsc[0] = 0.0
    nb = 1
    cj = np.empty(W * (mmax + 1), np.int64)
    cp_ = np.empty(W * (mmax + 1), np.int64)
    cb = np.empty(W * (mmax + 1), np.int64)
    csc = np.empty(W * (mmax + 1))
    tmpc = np.zeros((W, N), np.int64)
    K = len(key)
    for i in range(L):
        c = ct[i]
        cprev = ct[i - 1] if i > 0 else -1
        m_ = 0
        for b in range(nb):
            j = bj[b]
            for m in range(mmax + 1):
                if j + m >= K:
                    break
                p = (c - s * key[j + m]) % N
                ok = True
                if m > 0:
                    if cprev < 0:
                        ok = False
                    else:
                        for t in range(m):
                            if (cprev - s * key[j + t]) % N != p:
                                ok = False
                                break
                if ok:
                    cj[m_] = j + m + 1
                    cp_[m_] = p
                    cb[m_] = b
                    csc[m_] = bsc[b] + logf[p]
                    m_ += 1
        if m_ == 0:
            break
        if m_ == nb:
            # one candidate per beam in order: update in place
            same = True
            for q in range(m_):
                if cb[q] != q:
                    same = False
                    break
            if same:
                for q in range(m_):
                    bj[q] = cj[q]
                    bsc[q] = csc[q]
                    bcnt[q, cp_[q]] += 1
                if i + 1 == abort_at:
                    tot = 0
                    ss = 0
                    for a in range(N):
                        tot += bcnt[0, a]
                        ss += bcnt[0, a] * (bcnt[0, a] - 1)
                    if N * ss / max(1, tot * (tot - 1)) < abort_ioc and nb == 1:
                        return N * ss / max(1, tot * (tot - 1))
                continue
        order = np.argsort(-csc[:m_])
        nn = min(W, m_)
        for r in range(nn):
            q = order[r]
            for a in range(N):
                tmpc[r, a] = bcnt[cb[q], a]
            tmpc[r, cp_[q]] += 1
        for r in range(nn):
            q = order[r]
            bj[r] = cj[q]
            bsc[r] = csc[q]
            for a in range(N):
                bcnt[r, a] = tmpc[r, a]
        nb = nn
    best = 0
    for r in range(1, nb):
        if bsc[r] > bsc[best]:
            best = r
    tot = 0
    ss = 0
    for a in range(N):
        tot += bcnt[best, a]
        ss += bcnt[best, a] * (bcnt[best, a] - 1)
    return N * ss / max(1, tot * (tot - 1))
