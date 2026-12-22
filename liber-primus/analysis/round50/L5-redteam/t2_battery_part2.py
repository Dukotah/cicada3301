"""T2 part 2 (F gematria sums, G page pairs, I spectrum, K diff1): the first run of t2_battery.py stopped at F
(sympy missing). Same code, local isprime; results merged into t2_battery.json."""

import json, sys, time
import numpy as np
from scipy.stats import chi2 as CHI2
import l5lib as L
N = 29
d = L.load(); CT = d["ct"]; n = len(CT)
NG = int(sys.argv[1]) if len(sys.argv) > 1 else 30
NS = int(sys.argv[2]) if len(sys.argv) > 2 else 300
rng = np.random.default_rng(3301)
PR = L.PRIMES
res = {}
def log(*a):
    print(*a, flush=True)

def chi_u(counts, axis=-1):
    e = counts.sum(axis=axis, keepdims=True) / counts.shape[axis]
    return ((counts - e) ** 2 / np.maximum(e, 1e-12)).sum(axis=axis)

# ---------- A: lag scan k=2..KMAX, stats: coincidence z, diff chi2 p, sum chi2 p, affine (m=2..27) min p ----------
KMAX = n - 400
def lagscan(c, affine_kmax=1500):
    mins = {"coinc_maxz": (0, 0), "diff_minp": (1, 0), "sum_minp": (1, 0), "aff_minp": (1, 0, 0)}
    zs = np.empty(KMAX + 1); dp = np.empty(KMAX + 1)
    for k in range(2, KMAX + 1):
        a, b = c[:-k], c[k:]; m = len(a)
        h = np.bincount((b - a) % N, minlength=N)
        z = (h[0] - m / N) / np.sqrt(m / N * (1 - 1 / N)); zs[k] = z
        x = chi_u(h); p = CHI2.sf(x, N - 1); dp[k] = p
        hs = np.bincount((a + b) % N, minlength=N); ps = CHI2.sf(chi_u(hs), N - 1)
        if abs(z) > abs(mins["coinc_maxz"][0]): mins["coinc_maxz"] = (z, k)
        if p < mins["diff_minp"][0]: mins["diff_minp"] = (p, k)
        if ps < mins["sum_minp"][0]: mins["sum_minp"] = (ps, k)
        if k <= affine_kmax:
            M = (b[None, :] - (np.arange(2, N - 2)[:, None] * a[None, :])) % N
            hh = np.bincount((np.arange(N - 4)[:, None] * N + M).ravel(), minlength=(N - 4) * N).reshape(N - 4, N)
            pa = CHI2.sf(chi_u(hh), N - 1); j = pa.argmin()
            if pa[j] < mins["aff_minp"][0]: mins["aff_minp"] = (pa[j], k, j + 2)
    return mins, zs, dp

t0 = time.time()
res = json.load(open("t2_battery.json"))
inword = (d["word"][1:] == d["word"][:-1])
# ---------- F: gematria (prime) sums of words / lines / pages / sections / paragraphs ; S-null ----------
def isprime(v):
    if v < 2: return False
    if v % 2 == 0: return v == 2
    f = 3
    while f * f <= v:
        if v % f == 0: return False
        f += 2
    return True
units = {"word": d["word"], "line": d["line"], "page": d["page"], "section": d["sect"], "paragraph": d["para"]}
def sums(c, u):
    _, inv = np.unique(u, return_inverse=True)
    return np.bincount(inv, weights=PR[c]).astype(np.int64), np.bincount(inv, weights=c).astype(np.int64)
F = {}
for un, u in units.items():
    def stats(c):
        sp, si = sums(c, u)
        out = {"frac_prime": np.mean([isprime(int(v)) for v in sp])}
        for m in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 29, 31, 3301):
            if m > 13 and len(sp) < 200 and m != 29: continue
            h = np.bincount(sp % m, minlength=m); out["primesum mod %d" % m] = chi_u(h) if len(sp) >= 5 * m else np.nan
        h = np.bincount(si % N, minlength=N); out["idxsum mod 29"] = chi_u(h) if len(si) >= 5 * 29 else np.nan
        return out
    r = stats(CT)
    ss = rng.integers(200, n - 200, size=NS if un != "word" else 200)
    nv = [stats(np.roll(CT, s)) for s in ss]
    for k, v in r.items():
        if v is None or (isinstance(v, float) and np.isnan(v)): continue
        arr = np.array([x[k] for x in nv])
        F["%s %s" % (un, k)] = dict(real=float(v), null_mean=float(arr.mean()), null_sd=float(arr.std()),
                                    p_hi=float(((arr >= v).sum() + 1) / (len(arr) + 1)), p_lo=float(((arr <= v).sum() + 1) / (len(arr) + 1)))
    log("F", un)
res["F_gematria"] = F
res["F_min_p"] = min(min(v["p_hi"], v["p_lo"]) for v in F.values()); res["F_n_tests"] = 2 * len(F)
json.dump(res, open("t2_battery.json", "w"), indent=1, default=float)

# ---------- G: page/section pairs, every relative offset, relations b = ±a + t and b = m*a + t, forward and reversed ----------
pg = [CT[d["page"] == p] for p in range(55)]
def pairscan(segs, mults=(1, -1), minov=60):
    best = (1.0, None)
    for i in range(len(segs)):
        for j in range(len(segs)):
            if i >= j: continue
            a = segs[i]
            for rev in (0, 1):
                b = segs[j][::-1] if rev else segs[j]
                la, lb = len(a), len(b)
                diag = (np.arange(lb)[None, :] - np.arange(la)[:, None]) + (la - 1)
                for m in mults:
                    V = (b[None, :] - m * a[:, None]) % N
                    H = np.bincount((diag * N + V).ravel(), minlength=(la + lb - 1) * N).reshape(la + lb - 1, N).astype(float)
                    tot = H.sum(1); ok = tot >= minov
                    x = chi_u(H[ok]); p = CHI2.sf(x, N - 1)
                    k = p.argmin()
                    if p[k] < best[0]: best = (float(p[k]), (i, j, rev, m, int(np.where(ok)[0][k] - (la - 1)), int(tot[ok][k])))
    return best
rg = pairscan(pg); log("G pages real", rg, "%.0fs" % (time.time() - t0))
ng = []
for r in range(max(4, NG // 3)):
    g = L.gen(n, rng=rng); ng.append(pairscan([g[d["page"] == p] for p in range(55)])[0]); log("G null", r, ng[-1])
res["G_pagepairs"] = dict(real=rg, null_minp=ng, fwp_empirical=float((np.array(ng) <= rg[0]).mean()))
json.dump(res, open("t2_battery.json", "w"), indent=1, default=float)

# ---------- I: periodogram of rune indicators + prime-value series ----------
def spec(c):
    best = 0
    X = np.zeros((N + 1, n)); X[c, np.arange(n)] = 1; X[N] = PR[c]
    X = X - X.mean(1, keepdims=True); X /= X.std(1, keepdims=True)
    P = np.abs(np.fft.rfft(X, axis=1)) ** 2 / n
    return P[:, 2:].max()   # exclude DC/first bin
rs = spec(CT); ns = np.array([spec(L.gen(n, rng=rng)) for _ in range(100)])
res["I_spectrum"] = dict(real_max=float(rs), null_q=[float(q) for q in np.quantile(ns, [0.05, 0.5, 0.95])], fwp_empirical=float((ns >= rs).mean()))
log("I", res["I_spectrum"])
# ---------- K: lag-1 difference distribution over the 28 nonzero values, all / in-word / across gap ----------
dd = (CT[1:] - CT[:-1]) % N
K = {}
for nm, sel in [("all", np.ones(n - 1, bool)), ("in word", inword), ("across gap", ~inword)]:
    h = np.bincount(dd[sel], minlength=N)[1:]; x = chi_u(h); K[nm] = dict(chi=float(x), p=float(CHI2.sf(x, 27)))
res["K_diff1"] = K
log("K", K)
json.dump(res, open("t2_battery.json", "w"), indent=1, default=float)
log("done %.0fs" % (time.time() - t0))
