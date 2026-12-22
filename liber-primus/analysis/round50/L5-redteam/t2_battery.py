"""T2: structure battery against 'OTP-class'. Each family -> real statistic + family-wise empirical p vs null.
Nulls: G = filtered random streams laid into the real layout (L.gen, soft anti-repeat, supp 0.8075);
       S = circular shift of the real stream against the layout (keeps every stream property, breaks alignment)."""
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
real, zs, dp = lagscan(CT)
log("A real", real, "%.0fs" % (time.time() - t0))
# lags tied to layout: line lengths, page lengths, multiples
line_len = np.bincount(d["line"]); page_len = np.bincount(d["page"])
special = sorted(set(int(v) for v in np.r_[line_len, page_len, np.cumsum(page_len)[:-1]] if 2 <= v <= KMAX))
res["A_lagscan"] = dict(real=real, n_lags=KMAX - 1, special_lags_tested=len(special),
                        special_min_diff_p=float(min(dp[k] for k in special)),
                        special_max_abs_coinc_z=float(max(abs(zs[k]) for k in special)),
                        top10_coinc_z=[(int(k), float(zs[k])) for k in np.argsort(-np.abs(zs[2:]))[:10] + 2],
                        top10_diff_p=[(int(k), float(dp[k])) for k in np.argsort(dp[2:])[:10] + 2])
nullA = []
for r in range(NG):
    g = L.gen(n, rng=rng); m_, _, _ = lagscan(g); nullA.append(m_)
    log("A null", r, m_, "%.0fs" % (time.time() - t0))
for key, idx in [("coinc_maxz", 0), ("diff_minp", 0), ("sum_minp", 0), ("aff_minp", 0)]:
    nv = np.array([m_[key][idx] for m_ in nullA]); rv = real[key][idx]
    fw = float((np.abs(nv) >= abs(rv)).mean()) if key == "coinc_maxz" else float((nv <= rv).mean())
    res["A_lagscan"][key + "_fwp_empirical"] = fw
    res["A_lagscan"][key + "_null_quantiles"] = [float(q) for q in np.quantile(np.abs(nv) if key == "coinc_maxz" else nv, [0.05, 0.5, 0.95])]
json.dump(res, open("t2_battery.json", "w"), indent=1, default=float)

# ---------- B: periodic column chi2, periods 2..2000, z vs G-null per period ----------
PMAX = 2000
def colstat(c):
    out = np.empty(PMAX + 1)
    for p in range(2, PMAX + 1):
        h = np.bincount((np.arange(n) % p) * N + c, minlength=p * N).reshape(p, N)
        out[p] = chi_u(h).sum()
    return out
rb = colstat(CT)
nb = np.array([colstat(L.gen(n, rng=rng)) for _ in range(NG)])
zb = (rb - nb.mean(0)) / nb.std(0)
nbz = (nb - nb.mean(0)) / nb.std(0)
res["B_period"] = dict(real_max_z=float(np.nanmax(zb[2:])), argmax=int(np.nanargmax(zb[2:]) + 2),
                       top5=[(int(p), float(zb[p])) for p in np.argsort(-zb[2:])[:5] + 2],
                       null_max_z_quantiles=[float(q) for q in np.quantile(nbz[:, 2:].max(1), [0.05, 0.5, 0.95])],
                       fwp_empirical=float((nbz[:, 2:].max(1) >= zb[2:].max()).mean()))
log("B", res["B_period"], "%.0fs" % (time.time() - t0))
json.dump(res, open("t2_battery.json", "w"), indent=1, default=float)

# ---------- C: rune (and lag-1 diff) vs layout factors; S-null (circular shift) ----------
pos_in_page_line = d["line"] - np.array([d["line"][d["page"] == p].min() for p in d["page"]])
wpos = np.zeros(n, dtype=int)
for i in range(1, n):
    wpos[i] = 0 if d["wfirst"][i] else wpos[i - 1] + 1
linefirst = np.r_[True, d["line"][1:] != d["line"][:-1]]; linelast = np.r_[d["line"][1:] != d["line"][:-1], True]
factors = {
    "col(rune#in line, cap25)": np.minimum(d["col"], 25),
    "charcol(cap33)": np.minimum(d["ccol"] // 1, 33),
    "line#in page(cap14)": np.minimum(pos_in_page_line, 14),
    "page": d["page"],
    "section": d["sect"],
    "paragraph": d["para"],
    "word first": d["wfirst"].astype(int),
    "word last": d["wlast"].astype(int),
    "word length(cap10)": np.minimum(d["wlen"], 10),
    "pos in word(cap7)": np.minimum(wpos, 7),
    "word first x len(cap6)": d["wfirst"] * np.minimum(d["wlen"], 6),
    "line first/last": linefirst + 2 * linelast,
    "parity of index": np.arange(n) % 2,
    "index mod 29": np.arange(n) % 29,
}
def ctab(x, f):
    k = f.max() + 1
    h = np.bincount(f * N + x, minlength=k * N).reshape(k, N).astype(float)
    h = h[h.sum(1) > 0]
    e = h.sum(1, keepdims=True) * h.sum(0, keepdims=True) / h.sum()
    return ((h - e) ** 2 / np.maximum(e, 1e-12)).sum()
diff1 = np.r_[0, (CT[1:] - CT[:-1]) % N]
C = {}
shifts = rng.integers(200, n - 200, size=NS)
for name, f in factors.items():
    for series, x, sel in [("rune", CT, slice(None)), ("diff1", diff1, slice(1, None))]:
        r = ctab(x[sel], f[sel])
        nv = np.array([ctab(np.roll(x, s)[sel] if series == "rune" else np.r_[0, (np.roll(CT, s)[1:] - np.roll(CT, s)[:-1]) % N][sel], f[sel]) for s in shifts])
        C[name + " | " + series] = dict(stat=float(r), null_mean=float(nv.mean()), null_sd=float(nv.std()),
                                       z=float((r - nv.mean()) / nv.std()), p_emp=float(((nv >= r).sum() + 1) / (NS + 1)))
    log("C", name, C[name + " | rune"]["z"], C[name + " | diff1"]["z"])
res["C_layout"] = C
res["C_layout_min_p"] = min(v["p_emp"] for v in C.values()); res["C_layout_n_tests"] = len(C)
json.dump(res, open("t2_battery.json", "w"), indent=1, default=float)

# ---------- D: 2D layout: vertical / diagonal neighbours (rune col and char col) ; G-null ----------
lines = [np.where(d["line"] == l)[0] for l in range(d["line"].max() + 1)]
def pairs2d(mode, dj):
    P = []
    for l in range(len(lines) - 1):
        a, b = lines[l], lines[l + 1]
        if d["page"][a[0]] != d["page"][b[0]]: continue
        if mode == "col":
            for j in range(len(a)):
                if 0 <= j + dj < len(b): P.append((a[j], b[j + dj]))
        else:
            cb = {int(d["ccol"][i]): i for i in b}
            for i in a:
                t = int(d["ccol"][i]) + dj
                if t in cb: P.append((i, cb[t]))
    return np.array(P)
D = {}
for mode in ("col", "charcol"):
    for dj in (-1, 0, 1):
        P = pairs2d(mode, dj)
        def st(c):
            h = np.bincount((c[P[:, 1]] - c[P[:, 0]]) % N, minlength=N)
            hs = np.bincount((c[P[:, 1]] + c[P[:, 0]]) % N, minlength=N)
            return h[0], chi_u(h), chi_u(hs)
        r = st(CT); nv = np.array([st(L.gen(n, rng=rng)) for _ in range(200)])
        D["%s dj=%d" % (mode, dj)] = dict(pairs=len(P), coinc=int(r[0]), coinc_null=[float(nv[:, 0].mean()), float(nv[:, 0].std())],
            p_coinc_2s=float((np.abs(nv[:, 0] - nv[:, 0].mean()) >= abs(r[0] - nv[:, 0].mean())).mean()),
            diffchi=float(r[1]), p_diff=float((nv[:, 1] >= r[1]).mean()), sumchi=float(r[2]), p_sum=float((nv[:, 2] >= r[2]).mean()))
        log("D", mode, dj, D["%s dj=%d" % (mode, dj)])
res["D_2d"] = D
json.dump(res, open("t2_battery.json", "w"), indent=1, default=float)

# ---------- E: doublet positions vs layout (vs uniform placement over all pairs) ----------
dbl = np.where(CT[1:] == CT[:-1])[0]  # pair (i, i+1)
E = {}
for name in ["col(rune#in line, cap25)", "line#in page(cap14)", "page", "section", "word first", "pos in word(cap7)"]:
    f = factors[name][1:]  # factor of the second rune of the pair
    k = f.max() + 1
    allc = np.bincount(f, minlength=k).astype(float); obs = np.bincount(f[dbl], minlength=k)
    e = allc / allc.sum() * len(dbl)
    def g(o): return (((o - e) ** 2) / np.maximum(e, 1e-9)).sum()
    r = g(obs)
    nv = np.array([g(np.bincount(f[rng.choice(len(f), len(dbl), replace=False)], minlength=k)) for _ in range(2000)])
    E[name] = dict(stat=float(r), p_emp=float(((nv >= r).sum() + 1) / 2001))
inword = (d["word"][1:] == d["word"][:-1])
E["across line break"] = dict(doublets=int((d["line"][1:] != d["line"][:-1])[dbl].sum()), pairs=int((d["line"][1:] != d["line"][:-1]).sum()))
# doublets by rune identity: expected ∝ count of the rune at position i (filter is rune-agnostic)
obs = np.bincount(CT[dbl], minlength=N); cnt = np.bincount(CT[:-1], minlength=N) * np.bincount(CT[1:], minlength=N)
e = cnt / cnt.sum() * len(dbl)
r = (((obs - e) ** 2) / e).sum()
sim = rng.multinomial(len(dbl), cnt / cnt.sum(), size=5000); nv = (((sim - e) ** 2) / e).sum(1)
E["by rune identity"] = dict(stat=float(r), p_emp=float(((nv >= r).sum() + 1) / 5001), obs=obs.tolist(), exp=[round(x, 2) for x in e])
# spacing between consecutive doublets: dispersion vs geometric (clustering = human fatigue?)
gaps = np.diff(dbl); cv = gaps.std() / gaps.mean()
cvn = []
for _ in range(2000):
    s = np.sort(rng.choice(n - 1, len(dbl), replace=False)); gg = np.diff(s); cvn.append(gg.std() / gg.mean())
cvn = np.array(cvn)
E["gap CV (clustering)"] = dict(cv=float(cv), null_mean=float(cvn.mean()), p_hi=float((cvn >= cv).mean()), p_lo=float((cvn <= cv).mean()))
res["E_doublets"] = E
log("E", E)
json.dump(res, open("t2_battery.json", "w"), indent=1, default=float)

# ---------- F: gematria (prime) sums of words / lines / pages / sections / paragraphs ; S-null ----------
from sympy import isprime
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
