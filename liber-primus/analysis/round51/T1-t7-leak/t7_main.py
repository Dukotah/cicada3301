"""Q1 confirmatory runs per PREREG.md: positive control, homogeneous level, A (single registers),
B (concatenations), C (required variance on LP2's own multiset), D (leak inside words), T7-stretch bound."""
import json, sys, time, numpy as np, t1lib as T
rng = np.random.default_rng(5151)
n = T.NLP2; R = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
Z = np.load("texts.npz"); TX = {k: Z[k] for k in Z.files}
INFO = json.load(open("texts.json"))
s = T.X.lp2(); LP2L = np.array(s["lens"])
out = {"R": R}
t0 = time.time()

def summarize(T7, D):
    T7 = np.array(T7); D = np.array(D)
    return dict(p_T7=float((T7 >= T.T7_REAL).mean()), p_J=float(((T7 >= T.T7_REAL) & (D >= 76) & (D <= 96)).mean()),
                T7_mean=float(T7.mean()), T7_q99=float(np.quantile(T7, .99)), T7_q999=float(np.quantile(T7, .999)),
                D_mean=float(D.mean()), D_q005=float(np.quantile(D, .005)), D_q995=float(np.quantile(D, .995)), n=len(T7))

def run_ws(wsfun, R, **kw):
    T7, D, CV = [], [], []
    for _ in range(R):
        ws = wsfun()
        p = T.m3l_sites(ws, rng, **kw)
        T7.append(T.t7_from_sites(p)); D.append(len(p))
        if len(CV) < 300: CV.append(T.density_cv(ws, 1000))
    r = summarize(T7, D); r["cv1000_mean"] = float(np.mean(CV)); return r

# ---- 0. equivalence: literal encoder vs m3l_sites (doublets only at word starts, rate 1/29)
W = TX["moby"]; Dl, Ds, on = [], [], []
for _ in range(20):
    ws = T.window_starts(W, n, rng)
    lens = np.diff(np.concatenate([np.flatnonzero(ws), [n]]))
    pt = rng.integers(0, 29, n)   # law is plaintext-independent under a uniform key
    key = rng.integers(0, 29, 3 * n)
    c = T.X.encode_literal(pt, key, ws)
    d = T.X.doublets(c); Dl.append(len(d)); on.append(float(ws[d + 1].mean()))
    Ds.append(len(T.m3l_sites(ws, rng)))
out["equiv"] = dict(literal_D_mean=float(np.mean(Dl)), m3l_D_mean=float(np.mean(Ds)), literal_frac_on_wordstart=float(np.mean(on)))
print("equiv", out["equiv"], flush=True)

# ---- homogeneous level (constant rate, LP2's D)
T7h, Dh = [], []
for _ in range(40000):
    p = np.flatnonzero(rng.random(n - 1) < 86 / 12955)
    T7h.append(T.t7_from_sites(p)); Dh.append(len(p))
out["homogeneous"] = summarize(T7h, Dh); print("homog", out["homogeneous"], flush=True)

# ---- positive control: two regimes, rate ratio 3.24, 16 alternating blocks (C5b MECHANISM contrast)
def pc_ws():
    cuts = np.sort(rng.choice(np.arange(n // 10, n - n // 10), 15, replace=False))
    b = np.concatenate([[0], cuts, [n]]); ws = np.zeros(n, bool); flip = rng.random() < .5
    for i in range(16):
        m = 2.5 if (i % 2) ^ flip else 8.1
        L = rng.geometric(1 / m, size=int((b[i + 1] - b[i]) / m * 2) + 20)
        st = b[i] + np.concatenate([[0], np.cumsum(L)]); st = st[st < b[i + 1]]; ws[st] = True
    return ws
out["positive_control"] = run_ws(pc_ws, R); print("PC", out["positive_control"], flush=True)

# ---- A. single registers
A = {}
for k in sorted(TX):
    A[k] = run_ws(lambda: T.window_starts(TX[k], n, rng), R)
    A[k]["tiled"] = INFO[k]["tiled"]; A[k]["mean_len"] = INFO[k]["mean_len"]
print("A done %.0fs" % (time.time() - t0), "max p_T7", max((v["p_T7"], k) for k, v in A.items()), flush=True)
out["A"] = A
json.dump(out, open("t7_results.json", "w"), indent=1)

# ---- B. concatenations
def fullcv(L):
    ws = T.starts_from_lenseq(L, int(L.sum())); return T.density_cv(ws, 1000)
nt = [k for k in TX if not INFO[k]["tiled"]]
for k in nt: INFO[k]["cv_full"] = fullcv(TX[k])
SHORT = sorted(nt, key=lambda k: INFO[k]["mean_len"])[:6]
LONG = sorted(nt, key=lambda k: -INFO[k]["mean_len"])[:6]
VAR = sorted(nt, key=lambda k: -INFO[k]["cv_full"])[:6]
LP1POOL = ["lp1_english_forward", "cicada_koans_and_lp_sections", "crowley_book_of_lies_clean", "crowley_liber777_clean",
           "kjb_psalms", "us_constitution", "book_of_the_law", "tao_te_ching_legge", "kjb_job", "declaration_of_independence"]
out["pools"] = dict(SHORT=SHORT, LONG=LONG, VAR=VAR, LP1=LP1POOL, VAR_cv={k: INFO[k]["cv_full"] for k in VAR})
print(out["pools"], flush=True)

def segment(L, nlet):
    L2 = np.tile(L, 3) if L.sum() < 3 * nlet else L
    cs = np.cumsum(L2); hi = np.searchsorted(cs, cs[-1] - nlet - 50)
    a = rng.integers(0, max(hi, 1)); c = np.cumsum(L2[a:]); m = np.searchsorted(c, nlet) + 1
    return L2[a:a + m]

def mix_ws(poolA, poolB, B):
    ka, kb = TX[poolA[rng.integers(len(poolA))]], TX[poolB[rng.integers(len(poolB))]]
    if poolA is poolB:
        pass
    segs, tot, i = [], 0, rng.integers(2)
    while tot < n:
        if poolA is poolB:   # any two of the pool, re-drawn at each change point
            src = TX[poolA[rng.integers(len(poolA))]]
        else:
            src = ka if i % 2 == 0 else kb
        nl = max(int(rng.exponential(B)), 20)
        sg = segment(src, nl); segs.append(sg); tot += sg.sum(); i += 1
    return T.starts_from_lenseq(np.concatenate(segs), n)

Bres = {}
for name, pa, pb in [("SHORTxLONG", SHORT, LONG), ("VARxVAR", VAR, VAR), ("LP1like", LP1POOL, LP1POOL)]:
    for B in (300, 1000, 3000):
        Bres["%s_B%d" % (name, B)] = run_ws(lambda: mix_ws(pa, pb, B), R)
        print(name, B, Bres["%s_B%d" % (name, B)], "%.0fs" % (time.time() - t0), flush=True)
out["B"] = Bres
json.dump(out, open("t7_results.json", "w"), indent=1)

# ---- C. required variance: LP2's own multiset rearranged
def arr_ws(mix, K):
    L = rng.permutation(LP2L)
    sc = mix * (np.argsort(np.argsort(L + rng.random(len(L)) * 0.01)) / len(L)) + (1 - mix) * rng.random(len(L))
    o = L[np.argsort(sc)]; h = len(o) // 2
    S, Lg = np.array_split(o[:h], K // 2), np.array_split(rng.permutation(o[h:]), K // 2)
    S = [rng.permutation(x) for x in S]; Lg = [rng.permutation(x) for x in Lg]
    seq = []
    for a, b in zip(S, Lg):
        seq += ([a, b] if rng.random() < .5 else [b, a])
    return T.starts_from_lenseq(np.concatenate(seq), n)
C = {}
for K in (4, 8, 16, 32):
    for mix in (0.0, 0.25, 0.5, 0.75, 0.9, 1.0):
        C["K%d_mix%.2f" % (K, mix)] = run_ws(lambda: arr_ws(mix, K), R // 2)
    print("C", K, {m: (C["K%d_mix%.2f" % (K, m)]["cv1000_mean"], C["K%d_mix%.2f" % (K, m)]["p_T7"]) for m in (0.0, 0.5, 1.0)}, flush=True)
out["C"] = C
json.dump(out, open("t7_results.json", "w"), indent=1)

# ---- D. leak inside words
allc = {**{("A", k): v for k, v in A.items()}, **{("B", k): v for k, v in Bres.items()}}
best = max(allc, key=lambda k: allc[k]["p_T7"]); out["D_best_condition"] = list(best)
def best_ws():
    if best[0] == "A":
        return T.window_starts(TX[best[1]], n, rng)
    nm, B = best[1].rsplit("_B", 1); pools = dict(SHORTxLONG=(SHORT, LONG), VARxVAR=(VAR, VAR), LP1like=(LP1POOL, LP1POOL))[nm]
    return mix_ws(pools[0], pools[1], int(B))
Dres = {}
Wn = len(LP2L)
for cname, f in [("best", best_ws), ("moby", lambda: T.window_starts(TX["moby"], n, rng))]:
    for rho in (0.86, 0.7, 0.5, 0.3, 0.0):
        q = max(0.0, (86 - rho * (Wn - 1) / 29) * 29 / (n - Wn))
        Dres["%s_rho%.2f_q%.3f" % (cname, rho, q)] = run_ws(f, R // 2, leak_q=q, reset_rho=rho)
    for q in (0.05, 0.1, 0.2):
        Dres["%s_rho1.00_q%.3f" % (cname, q)] = run_ws(f, R // 2, leak_q=q, reset_rho=1.0)
    print("D", cname, {k: (v["p_T7"], round(v["D_mean"], 1)) for k, v in Dres.items() if k.startswith(cname)}, flush=True)
out["D"] = Dres

# ---- T7 stretch bound: fewest words in any 1,649-letter stretch of each natural register
st = {}
for k in TX:
    L = TX[k]; cs = np.concatenate([[0], np.cumsum(L)])
    j = np.searchsorted(cs, cs[:-1] + 1649)          # words starting in [cs[i], cs[i]+1649)
    w = (j - np.arange(len(cs) - 1))[cs[:-1] + 1649 <= cs[-1]]
    if len(w): st[k] = int(w.min())
out["stretch_min_words_1649"] = st
mw = min(st.values())
out["stretch_note"] = dict(min_words_any_register=mw, register=min(st, key=st.get),
                           expected_interior_doublets_at_min=mw / 29,
                           P_le2_at_min=float(sum(np.exp(-mw / 29) * (mw / 29) ** k / np.math.factorial(k) for k in range(3))) if hasattr(np, "math") else None)
json.dump(out, open("t7_results.json", "w"), indent=1)
print("done %.0fs" % (time.time() - t0), out["stretch_note"], flush=True)
