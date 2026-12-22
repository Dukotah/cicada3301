"""EXPLORATORY: rate contrast needed for T7. Piecewise-constant doublet rate (= word-start density / 29 under M3L),
K alternating blocks at random cut points, rate ratio r, mean D fixed at 86. p_T7 and implied word-density CV."""
import json, numpy as np, t1lib as T
rng = np.random.default_rng(5555); n = T.NLP2; out = {}
for K in (2, 4, 8, 16):
    for r in (2, 3.24, 5, 10, 30):
        t7 = []; cvs = []
        for _ in range(3000):
            cuts = np.sort(rng.choice(np.arange(1, n), K - 1, replace=False)); b = np.concatenate([[0], cuts, [n]])
            lens = np.diff(b); hi = rng.random() < .5
            rate = np.array([(r if (i % 2) ^ hi else 1.0) for i in range(K)], float)
            rate *= 86 / (rate * lens).sum(); pr = np.repeat(rate, lens)
            p = np.flatnonzero(rng.random(n) < pr); t7.append(T.t7_from_sites(p))
            c = pr[: n // 1000 * 1000].reshape(-1, 1000).sum(1); cvs.append(c.std() / c.mean())
        t7 = np.array(t7); out["K%d_r%g" % (K, r)] = dict(p_T7=float((t7 >= .38).mean()), cv1000=float(np.mean(cvs)),
                                                          mean_len_ratio=r)
        print(K, r, out["K%d_r%g" % (K, r)], flush=True)
json.dump(out, open("explore_contrast.json", "w"), indent=1)
