"""Run PREREG-T7.md: fluke datasets, family cell simulations, strict-battery scoring of real + flukes.
python lab_run.py [OUTDIR]    (default: ./out next to this file)"""
import itertools, json, math, multiprocessing as mp, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
DRAWS, NFLUKE = 300, 20


# ---------------------------------------------------------------- families (grids exactly as pre-registered)
def modren(rng, n, KAPPA, PHI, SIGMA, MEAN=150.0):
    out, t = [], int(rng.integers(0, int(MEAN))); a = rng.normal(0, SIGMA)
    while True:
        mu = MEAN * math.exp(a - SIGMA ** 2 / 2)
        t += max(2, int(round(rng.gamma(KAPPA, mu / KAPPA))))
        if t >= n - 1:
            return np.array(out, dtype=np.int64)
        out.append(t); a = PHI * a + math.sqrt(max(0.0, 1 - PHI ** 2)) * rng.normal(0, SIGMA)


def hawkes(rng, n, ALPHA, TAU, SIGMA_B, MEAN=150.0):
    nb = n // 500 + 1
    lb = np.cumsum(rng.normal(0, SIGMA_B, nb)) if SIGMA_B > 0 else np.zeros(nb)
    b = np.exp(lb - lb.mean()); b = b / b.mean()
    base = (1.0 / MEAN) * (1 - ALPHA) * np.repeat(b, 500)[:n]
    dec = math.exp(-1.0 / TAU); jump = ALPHA * (1 - dec)
    u = rng.random(n); E = 0.0; out = []
    for t in range(n):
        if u[t] < base[t] + E:
            out.append(t); E = E * dec + jump
        else:
            E = E * dec
    return np.array(out, dtype=np.int64)


def regime(rng, n, RHO, SIGMA, KAPPA, MEAN=150.0):
    draw = lambda: MEAN * math.exp(SIGMA * rng.normal() - SIGMA ** 2 / 2)
    out, t, m = [], int(rng.integers(0, int(MEAN))), draw()
    while True:
        t += max(1, int(round(rng.gamma(KAPPA, m / KAPPA))))
        if t >= n:
            return np.array(out, dtype=np.int64)
        out.append(t)
        if rng.random() >= RHO:
            m = draw()


GRIDS = {
    "F-MODREN": (modren, [dict(KAPPA=k, PHI=f, SIGMA=s) for k, f, s in itertools.product(
        (1, 1.5, 2, 3, 4, 6), (0.5, 0.65, 0.8, 0.9), (0.3, 0.5, 0.7, 0.85))]),
    "F-HAWKES": (hawkes, [dict(ALPHA=a, TAU=t, SIGMA_B=s) for a, t, s in itertools.product(
        (0.1, 0.2, 0.35, 0.5, 0.65), (5, 15, 40, 100), (0, 0.2, 0.4))]),
    "F-REGIME": (regime, [dict(RHO=r, SIGMA=s, KAPPA=k) for r, s, k in itertools.product(
        (0.5, 0.7, 0.85, 0.95), (0.5, 0.8, 1.1, 1.4), (1, 1.5))]),
}


def sim_cell(task):
    import t7lab as L
    fam, ci = task; fn, cells = GRIDS[fam]
    rng = np.random.default_rng(1000 * (list(GRIDS).index(fam) + 1) + ci)          # fixed per cell
    rows = [L.stats(fn(rng, L.NPAIR, **cells[ci])) for _ in range(DRAWS)]
    return fam, ci, L.to_array(rows)


def fluke(seed):
    import t7lab as L
    rng = np.random.default_rng(seed); tries = 0
    while True:
        tries += 1
        s = L.flat_sites(rng); g = np.diff(s).astype(float)
        if len(g) > 3 and np.corrcoef(g[:-1], g[1:])[0, 1] >= 0.380:
            st = L.stats(s)
            if st["S3"] <= 1e-9:
                return seed, s.tolist(), st, tries


def flat_ref(seed):
    import t7lab as L
    rng = np.random.default_rng(seed)
    return L.to_array([L.stats(L.flat_sites(rng)) for _ in range(100)])


if __name__ == "__main__":
    import t7lab as L
    t0 = time.time()
    with mp.Pool(26) as pool:
        flukes = pool.map(fluke, range(7000, 7000 + NFLUKE))
        flat = np.vstack(pool.map(flat_ref, range(500, 510)))                    # 1,000 flat draws
        tasks = [(f, i) for f in GRIDS for i in range(len(GRIDS[f][1]))]
        cells = pool.map(sim_cell, tasks, chunksize=1)
    print(f"flukes: tries per fluke median {int(np.median([f[3] for f in flukes]))}; sims done in {time.time() - t0:.0f}s", flush=True)
    json.dump([{"seed": f[0], "sites": f[1], "stats": f[2], "tries": f[3]} for f in flukes], open(os.path.join(OUT, "flukes.json"), "w"))
    datasets = [("REAL", L.stats(L.REAL_SITES))] + [(f"fluke{f[0]}", f[2]) for f in flukes]
    report = {}
    for fam in GRIDS:
        report[fam] = {}
        for name, obs in datasets:
            res = []
            for f2, ci, A in cells:
                if f2 != fam:
                    continue
                ok, ratio, p, fail = L.evaluate(A, obs, flat)
                res.append((ok, ratio, ci, fail))
            wins = [r for r in res if r[0]]
            best = max(wins, key=lambda r: r[1]) if wins else None
            from collections import Counter
            fc = Counter(k for r in res for k in r[3])
            report[fam][name] = {"win": bool(wins), "n_pass": len(wins), "n_cells": len(res),
                                 "best_ratio": best[1] if best else max(r[1] for r in res),
                                 "best_cell": GRIDS[fam][1][best[2]] if best else None,
                                 "passing_cells": [GRIDS[fam][1][r[2]] for r in wins],
                                 "most_common_failures": fc.most_common(4)}
    json.dump(report, open(os.path.join(OUT, "report.json"), "w"), indent=1, default=str)
    for fam in GRIDS:
        fw = np.mean([report[fam][n]["win"] for n, _ in datasets[1:]])
        r = report[fam]["REAL"]
        print(f"{fam}: REAL win={r['win']} ({r['n_pass']}/{r['n_cells']} cells pass; best ratio {r['best_ratio']:.2f}; "
              f"best cell {r['best_cell']}) | false-win rate on {NFLUKE} flukes FW={fw:.2f} | "
              f"real failures {r['most_common_failures']}")
