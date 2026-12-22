"""EXPLORATORY (post hoc; stretch length chosen with T7 in view): M3L with ONE contiguous stretch of U letters enciphered
WITHOUT per-word resets (one call / one 'word'), at a uniform random location. Joint D and T7. Plaintext word starts from
real English windows (moby/pride/war/kjv)."""
import json, numpy as np, t1lib as T
rng = np.random.default_rng(5656); n = T.NLP2
Z = np.load("texts.npz"); TX = [Z[k] for k in ("moby", "pride", "war", "kjv")]
out = {}
for U in (0, 600, 1000, 1400, 1800, 2400, 3200):
    t7, D = [], []
    for _ in range(4000):
        ws = T.window_starts(TX[rng.integers(4)], n, rng).copy()
        if U:
            a = rng.integers(0, n - U); ws[a + 1:a + U] = False
        p = T.m3l_sites(ws, rng); t7.append(T.t7_from_sites(p)); D.append(len(p))
    t7 = np.array(t7); D = np.array(D)
    out["U%d" % U] = dict(p_T7=float((t7 >= .38).mean()), p_J=float(((t7 >= .38) & (D >= 76) & (D <= 96)).mean()),
                          D_mean=float(D.mean()), pD_le86=float((D <= 86).mean()),
                          p_T7_given_D76_96=float(((t7 >= .38) & (D >= 76) & (D <= 96)).sum() / max(((D >= 76) & (D <= 96)).sum(), 1)))
    print(U, out["U%d" % U], flush=True)
json.dump(out, open("explore_noreset.json", "w"), indent=1)
