"""EXPLORATORY (post hoc): M3L with ONE contiguous stretch of U letters in which the filter is reset only at a fraction
rho_in of true word starts (e.g. reset per phrase/line instead of per word). Joint D and T7."""
import json, numpy as np, t1lib as T
rng = np.random.default_rng(5757); n = T.NLP2
Z = np.load("texts.npz"); TX = [Z[k] for k in ("moby", "pride", "war", "kjv")]
out = {}
for U in (1650, 2500, 4000):
    for rho in (0.1, 0.2, 0.35):
        t7, D = [], []
        for _ in range(4000):
            ws = T.window_starts(TX[rng.integers(4)], n, rng).copy()
            a = rng.integers(0, n - U); seg = ws[a + 1:a + U]; seg &= rng.random(len(seg)) < rho
            p = T.m3l_sites(ws, rng); t7.append(T.t7_from_sites(p)); D.append(len(p))
        t7 = np.array(t7); D = np.array(D); m = (D >= 76) & (D <= 96)
        r = dict(p_T7=float((t7 >= .38).mean()), p_J=float((m & (t7 >= .38)).mean()), D_mean=float(D.mean()),
                 p_T7_given_D=float((m & (t7 >= .38)).sum() / max(m.sum(), 1)))
        out["U%d_rho%.2f" % (U, rho)] = r; print(U, rho, r, flush=True)
json.dump(out, open("explore_partial.json", "w"), indent=1)
