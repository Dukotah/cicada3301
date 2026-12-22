"""Joint simulation of candidate author programs vs LP2 (confirmatory per PREREG.md)."""
import json, sys, time, numpy as np, l3lib as X
R = int(sys.argv[1]) if len(sys.argv) > 1 else 400
rng = np.random.default_rng(5050)
s = X.lp2(); n = len(s["ct"])
LP2 = X.stat_vector(s["ct"], s["wstart"], s["lens"], rng, mi=True)
CORP = ["moby", "pride", "war", "kjv"]

# ---- positive control: increment simulator == literal encoder law
def pc():
    W = X.corpus_words("moby"); pt, wl, _ = X.window(W, 60000, rng)
    reset = X.starts_from_lens(wl, len(pt))
    key = rng.integers(0, 29, size=3 * len(pt))
    c_lit = X.encode_literal(pt, key, reset)
    c_inc = X.gen_from_resets(reset, rng)
    d1, d2 = X.doublets(c_lit), X.doublets(c_inc)
    on1 = reset[d1 + 1].mean(); on2 = reset[d2 + 1].mean()
    return dict(literal_D=len(d1), increment_D=len(d2), expected=float(reset[1:].sum() / 29),
                literal_on_boundary=float(on1), increment_on_boundary=float(on2))

def draw(mech):
    W = X.corpus_words(CORP[rng.integers(4)], digraphs=(mech != "M3L"))
    pt, wl, pun = X.window(W, n, rng)
    true_ws = X.starts_from_lens(wl, n)
    shuf = rng.permutation(wl)
    sh_ws = X.starts_from_lens(shuf, n)
    if mech == "M0":
        c = X.gen_from_resets(np.zeros(n, bool), rng, X.coin_p0()); return c, true_ws, wl
    if mech == "M1":
        c = X.gen_from_resets(np.zeros(n, bool), rng, X.coin_p0()); return c, sh_ws, shuf
    if mech == "M2":
        return X.gen_from_resets(true_ws, rng), true_ws, wl
    if mech in ("M3", "M3L"):
        return X.gen_from_resets(true_ws, rng), sh_ws, shuf
    if mech == "M4":
        ends = np.cumsum(wl)[pun[:len(wl)]]; r = np.zeros(n, bool); r[ends[ends < n]] = True
        return X.gen_from_resets(r, rng), sh_ws, shuf
    if mech == "M5":
        m = 36; p0 = (m - 29) / ((m - 1) * 29)
        return X.gen_from_resets(np.zeros(n, bool), rng, p0), sh_ws, shuf
    if mech == "M6":
        r = true_ws.copy(); b = [0] + list(s["sect_starts"][1:]) + [n]
        for a, e in zip(b[:-1], b[1:]):
            if rng.random() < Q6: r[a:e] = False
        return X.gen_from_resets(r, rng), sh_ws, shuf
    if mech == "M7":
        m = int(n / (1 - 0.187)) + 50
        c = X.gen_from_resets(np.zeros(m, bool), rng)
        keep = np.sort(rng.choice(m, n, replace=False)); return c[keep], sh_ws, shuf
    if mech == "M8":
        r = np.zeros(n, bool); r[s["line_starts"]] = True
        return X.gen_from_resets(r, rng), sh_ws, shuf

def mean_D_M6(q, reps=60):
    global Q6; Q6 = q
    return np.mean([len(X.doublets(draw("M6")[0])) for _ in range(reps)])

t0 = time.time()
out = dict(LP2=LP2, positive_control=pc(), R=R)
print("PC", out["positive_control"], flush=True)
# fit q for M6
qs = np.linspace(0, 0.5, 11); md = [mean_D_M6(q) for q in qs]
Q6 = float(np.interp(86, md[::-1], qs[::-1])); out["M6_q"] = Q6; out["M6_grid"] = list(zip(qs.tolist(), md))
print("M6 q", Q6, md, flush=True)
KEYS = ["D", "frac_across", "T7", "triples", "MIz", "f1", "f2", "f3", "mean_len", "uni_chi", "bi_chi_off"]
for mech in ["M0", "M1", "M2", "M3", "M3L", "M4", "M5", "M6", "M7", "M8"]:
    rows = []
    for i in range(R):
        c, ws, lens = draw(mech)
        rows.append(X.stat_vector(c, ws, lens, rng, mi=(i < 100)))
    res = {}
    for k in KEYS:
        v = np.array([r[k] for r in rows if k in r])
        res[k] = dict(mean=float(v.mean()), q005=float(np.quantile(v, .005)), q995=float(np.quantile(v, .995)),
                      pct_LP2=float((v < LP2[k]).mean() + 0.5 * (v == LP2[k]).mean()), n=len(v))
    out[mech] = res
    print(mech, {k: (round(res[k]["mean"], 3), round(res[k]["pct_LP2"], 3)) for k in KEYS}, "%.0fs" % (time.time() - t0), flush=True)
    json.dump(out, open("sim_results.json", "w"), indent=1)
