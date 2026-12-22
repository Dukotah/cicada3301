"""R50-L4 arithmetic zoo: long number-theoretic keystreams (values mod 29) that OEIS 'stripped' truncates.

zoo(n) -> dict name -> int64 array of n residues.  Frozen list (PREREG part 2):
  base f(n), n = 1..      : n, n^2, n^3, triangular, 2^n, 3^n, Fibonacci, Lucas, partitions p(n), phi, sigma, tau,
                            omega, Omega, mu (as value), pi(n), digit sum, digit reversal, smallest/largest prime
                            factor, rad, composites, squarefree numbers, semiprimes, phi(n^2)=n*phi(n)
  prime-indexed f(p_n)    : p_n, p_n-1 (=phi), p_n+1 (=sigma), (p_n-1)/2, p_n^2, digit sum, reversal, prime gaps,
                            p_n mod k (k = 3,4,6,10,30), p_(p_n), pi-index n of p_n (=n) excluded as dup of 'n',
                            phi(p_n - 1), sigma(p_n - 1), tau(p_n - 1), phi(p_n + 1)
  compositions            : phi/sigma/tau of composites, digit sum of n^2
  each base also as partial sums and first differences.
"""
import numpy as np

N = 29


def sieve_spf(m):
    spf = np.zeros(m + 1, np.int64)
    for i in range(2, m + 1):
        if spf[i] == 0:
            spf[i::i][spf[i::i] == 0] = i
    return spf


def arith_tables(m):
    spf = sieve_spf(m)
    phi = np.arange(m + 1, dtype=np.int64)
    sig = np.ones(m + 1, np.int64)
    tau = np.ones(m + 1, np.int64)
    om = np.zeros(m + 1, np.int64)
    Om = np.zeros(m + 1, np.int64)
    mu = np.ones(m + 1, np.int64)
    lpf = np.ones(m + 1, np.int64)
    rad = np.ones(m + 1, np.int64)
    for k in range(2, m + 1):
        x = k
        while x > 1:
            p = spf[x]
            e = 0
            pk = 1
            while x % p == 0:
                x //= p
                e += 1
                pk *= p
            phi[k] = phi[k] // p * (p - 1)
            sig[k] *= (pk * p - 1) // (p - 1)
            tau[k] *= e + 1
            om[k] += 1
            Om[k] += e
            mu[k] = 0 if e > 1 else -mu[k]
            lpf[k] = p
            rad[k] *= p
    return dict(spf=spf, phi=phi, sigma=sig, tau=tau, omega=om, Omega=Om, mu=mu, lpf=lpf, rad=rad)


def dsum(a):
    return np.array([sum(int(c) for c in str(int(v))) for v in a], np.int64)


def rev(a):
    return np.array([int(str(int(v))[::-1]) for v in a], np.int64)


def zoo(n=20000):
    M = 600000
    T = arith_tables(M)
    isp = (T["spf"] == np.arange(M + 1)) & (np.arange(M + 1) >= 2)
    P = np.nonzero(isp)[0]
    pi = np.cumsum(isp)
    idx = np.arange(1, n + 1, dtype=np.int64)
    S = {}
    S["n"] = idx
    S["n2"] = idx ** 2
    S["n3"] = (idx % N) ** 3
    S["triangular"] = idx * (idx + 1) // 2
    S["pow2"] = np.array([pow(2, int(i), N) for i in idx])
    S["pow3"] = np.array([pow(3, int(i), N) for i in idx])
    f = np.zeros(n, np.int64); l_ = np.zeros(n, np.int64)
    a, b = 1, 1
    c, d = 1, 3
    for i in range(n):
        f[i] = a; a, b = b, (a + b) % N
        l_[i] = c; c, d = d, (c + d) % N
    S["fibonacci"] = f
    S["lucas"] = l_
    # partitions mod 29 via Euler pentagonal recurrence
    pp = np.zeros(n + 1, np.int64); pp[0] = 1
    pent = []
    k = 1
    while True:
        g1 = k * (3 * k - 1) // 2; g2 = k * (3 * k + 1) // 2
        if g1 > n:
            break
        sgn = 1 if k % 2 else -1
        pent.append((g1, sgn)); pent.append((g2, sgn))
        k += 1
    for m_ in range(1, n + 1):
        s = 0
        for g, sg in pent:
            if g > m_:
                break
            s += sg * pp[m_ - g]
        pp[m_] = s % N
    S["partitions"] = pp[1:n + 1]
    for k_ in ("phi", "sigma", "tau", "omega", "Omega", "mu", "lpf", "rad"):
        S[k_ + "(n)"] = T[k_][1:n + 1]
    S["spf(n)"] = T["spf"][1:n + 1]
    S["pi(n)"] = pi[1:n + 1]
    S["digitsum(n)"] = dsum(idx)
    S["reverse(n)"] = rev(idx)
    comp = np.nonzero(~isp[4:])[0] + 4
    S["composites"] = comp[:n]
    sqf = np.nonzero(T["mu"][1:] != 0)[0] + 1
    S["squarefree"] = sqf[:n]
    semi = np.nonzero(T["Omega"] == 2)[0]
    S["semiprimes"] = semi[:n]
    p = P[:n]
    S["p"] = p
    S["p-1"] = p - 1
    S["p+1"] = p + 1
    S["(p-1)/2"] = (p - 1) // 2
    S["p^2"] = (p % N) ** 2
    S["digitsum(p)"] = dsum(p)
    S["reverse(p)"] = rev(p)
    S["primegaps"] = np.diff(P[:n + 1])
    for k_ in (3, 4, 6, 10, 30):
        S["p mod %d" % k_] = p % k_
    S["p_(p_n)"] = P[p[p - 1 < len(P)] - 1]
    S["phi(p-1)"] = T["phi"][p - 1]
    S["sigma(p-1)"] = T["sigma"][p - 1]
    S["tau(p-1)"] = T["tau"][p - 1]
    S["phi(p+1)"] = T["phi"][p + 1]
    S["sigma(p+1)"] = T["sigma"][p + 1]
    for k_ in ("phi", "sigma", "tau"):
        S[k_ + "(composites)"] = T[k_][comp[:n]]
    S["phi(n^2)"] = idx * T["phi"][1:n + 1]
    S["digitsum(n^2)"] = dsum(idx ** 2)
    base = {k: np.asarray(v, np.int64) for k, v in S.items()}
    out = {}
    for k, v in base.items():
        out[k] = v % N
        out["psum[" + k + "]"] = np.cumsum(v % N) % N
        out["diff[" + k + "]"] = np.diff(v) % N
    return out


if __name__ == "__main__":
    z = zoo()
    for k, v in z.items():
        print(k, len(v), v[:12])
    print(len(z), "sequences")
