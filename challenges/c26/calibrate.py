"""C26 calibration (the rule on us): measure baseline / walk finder / oracle on dev seeds.

    python challenges/c26/calibrate.py grid  --seed 11 --books 8              # walk-finder (GAP, BIAS) grid, diagnostic
    python challenges/c26/calibrate.py tune  --seed 7  --books 80             # raw records -> frozen thresholds
    python challenges/c26/calibrate.py measure --seed 2026121400 --books 100  # the table in CALIBRATION.json
    python challenges/c26/calibrate.py curve --seed 99 --books 400            # oracle recall vs L (cheap)

The tuning seed (7) and the measurement seed (2026121400) are different, so the frozen thresholds were not fit
to the measured books. Finders run in-process here (same code path as their find_depth: to_claims(raw_records(C),
THRESHOLD)); the checker's --self-test runs the same files through the sandbox.
"""
import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.dirname(HERE)
sys.path.insert(0, CH)
sys.path.insert(0, os.path.join(CH, "examples"))
import c26_depth as D  # noqa: E402

NPAIRS_SEARCH = D.NRUNES * (D.NRUNES - 1) // 2


def _raw(args):
    which, seed, k, flag, construction, extra = args
    b = D.make_book(seed, k, flag, construction)
    if which == "walk":
        import c26_walk_finder as W
        recs = W.raw_records(b["C"], **extra) if extra else W.raw_records(b["C"])
    else:
        import c26_kappa_baseline as B
        recs = B.raw_records(b["C"])
    return k, recs


def raw_all(which, seed, n, construction="keyskip", extra=None, procs=2):
    flags = D.reuse_flags(seed, n)
    jobs = [(which, seed, k, flags[k], construction, extra) for k in range(n)]
    with Pool(procs) as pool:
        out = dict(pool.map(_raw, jobs, chunksize=1))
    return [out[k] for k in range(n)]


def best_plant_record(recs, plant, fn):
    """Best raw record that would find/detect the plant (if claimed)."""
    best = None
    for sc, t0, d0, t1, d1 in recs:
        c = {"i": t0, "j": t0 + d0, "len": t1 - t0 + 1, "len_j": (t1 + d1) - (t0 + d0) + 1, "score": sc}
        if fn(c, plant) and (best is None or sc > best):
            best = sc
    return best


def summarize_raw(books, recs):
    nulls = sorted(max([r[0] for r in rr], default=0.0) for b, rr in zip(books, recs) if not b["reuse"])
    pl = []
    for b, rr in zip(books, recs):
        if b["reuse"]:
            for p in b["plants"]:
                pl.append({"L": p["L"], "find": best_plant_record(rr, p, D.matches),
                           "detect": best_plant_record(rr, p, D.detects)})
    return nulls, pl


def freeze_threshold(nulls, rate=0.05):
    """Smallest bar with (#null maxima above it) <= floor(rate * n) - conservative: uses the (k+1)-th largest."""
    v = sorted(nulls, reverse=True)
    k = int(math.floor(rate * len(v)))
    return round(v[k] + 1e-6, 3) if v else 0.0


def cmd_grid(a):
    books = D.make_books(a.seed, a.books)
    for gap in (1.0, 2.0, 4.0):
        for bias in (0.0, 0.02, 0.04):
            t = time.time()
            recs = raw_all("walk", a.seed, a.books, extra={"gap": gap, "bias": bias}, procs=a.procs)
            nulls, pl = summarize_raw(books, recs)
            print(f"gap={gap} bias={bias}  null max {['%.1f' % x for x in nulls]}  "
                  f"plants (L, find, detect) {[(p['L'], p['find'] and round(p['find'], 1), p['detect'] and round(p['detect'], 1)) for p in pl]}"
                  f"  [{time.time() - t:.0f}s]", flush=True)


def cmd_tune(a):
    books = D.make_books(a.seed, a.books)
    out = {}
    for which in ("baseline", "walk"):
        t = time.time()
        recs = raw_all(which, a.seed, a.books, procs=a.procs)
        nulls, pl = summarize_raw(books, recs)
        thr = freeze_threshold(nulls)
        out[which] = {"null_maxima": [round(x, 3) for x in nulls], "threshold": thr,
                      "plants": pl, "seconds": round(time.time() - t)}
        print(which, "threshold", thr, "null maxima top", sorted(nulls)[-5:], f"{time.time() - t:.0f}s", flush=True)
    json.dump(out, open(os.path.join(HERE, f"tune_seed{a.seed}.json"), "w"), indent=1)


def exact_tail_z(n, alpha):
    """z bar for the oracle statistic with n pairs at one-sided size alpha, from the EXACT null distribution
    (llr values on a 1e-3 lattice, n-fold convolution by FFT)."""
    import numpy as np
    import c26_oracle as O
    L = O.llr_table()
    step = 1e-3
    lo = L.min()
    idx = np.round((L - lo) / step).astype(int)
    pmf = np.bincount(idx, minlength=idx.max() + 1) / 29.0
    size = int(idx.max() * n + 1)
    nfft = 1 << (size - 1).bit_length()
    f = np.fft.rfft(pmf, nfft)
    dist = np.fft.irfft(f ** n, nfft)[:size].clip(0)
    dist /= dist.sum()
    tail = np.cumsum(dist[::-1])[::-1]
    k = int(np.argmax(tail <= alpha))
    S = n * lo + k * step
    return float((S - n * L.mean()) / (math.sqrt(n) * L.std()))


def cmd_curve(a):
    """Oracle z for many plants (cheap): recall vs L for the single-test oracle and the perfect-walk-tracker."""
    import c26_oracle as O
    rows = []
    flags = D.reuse_flags(a.seed, a.books)
    for k in range(a.books):
        if not flags[k]:
            continue
        b = D.make_book(a.seed, k, True)
        for p in b["plants"]:
            z, n = O.z_of(b["C"], p["pairs"])
            rows.append((p["L"], n, z))
    alpha = 0.05 / NPAIRS_SEARCH
    zbar = {}
    out = []
    for lo in range(150, 1001, 50):
        hi = lo + 50
        sel = [r for r in rows if lo <= r[0] < hi or (hi > 1000 and r[0] == 1000)]
        if not sel:
            continue
        nmed = sorted(r[1] for r in sel)[len(sel) // 2]
        if nmed not in zbar:
            zbar[nmed] = exact_tail_z(nmed, alpha)
        r1 = sum(r[2] > O.Z_SINGLE for r in sel) / len(sel)
        r2 = sum(r[2] > zbar[nmed] for r in sel) / len(sel)
        out.append({"L": f"{lo}-{min(hi, 1000)}", "n": len(sel), "median_pairs": nmed, "oracle_recall": round(r1, 3),
                    "search_bar_z": round(zbar[nmed], 2), "perfect_walk_search_recall": round(r2, 3)})
        print(out[-1], flush=True)
    json.dump({"seed": a.seed, "books": a.books, "curve": out}, open(os.path.join(HERE, f"curve_seed{a.seed}.json"), "w"),
              indent=1)


def cmd_measure(a):
    import c26_oracle as O
    import c26_walk_finder as W
    import c26_kappa_baseline as B
    books = D.make_books(a.seed, a.books, a.construction)
    res = {}
    t = time.time()
    res["oracle"] = D.score(books, [O.claims(b["C"], b["plants"]) for b in books])
    # perfect walk tracker with search burden: exact Bonferroni bar per plant length
    alpha = 0.05 / NPAIRS_SEARCH
    cache = {}

    def search_claims(b):
        out = []
        for p in b["plants"]:
            z, n = O.z_of(b["C"], p["pairs"])
            nb = max(1, round(n / 25) * 25)
            if nb not in cache:
                cache[nb] = exact_tail_z(nb, alpha)
            if z > cache[nb]:
                out.append({"i": p["i"], "j": p["j"], "len": p["i_end"] - p["i"], "len_j": p["j_end"] - p["j"], "score": z})
        return out
    res["perfect_walk_search"] = D.score(books, [search_claims(b) for b in books])
    print(f"oracles {time.time() - t:.0f}s", flush=True)
    for which, mod in (("baseline", B), ("walk", W)):
        t = time.time()
        recs = raw_all(which, a.seed, a.books, a.construction, procs=a.procs)
        res[which] = D.score(books, [mod.to_claims(r, mod.THRESHOLD) for r in recs])
        nulls, pl = summarize_raw(books, recs)
        res[which]["null_maxima_top5"] = [round(x, 2) for x in sorted(nulls)[-5:]]
        res[which]["threshold"] = mod.THRESHOLD
        res[which]["seconds"] = round(time.time() - t)
        print(which, f"{time.time() - t:.0f}s", flush=True)
    for k, r in res.items():
        D.print_table(k, r)
        r.pop("per_book", None)
    json.dump({"seed": a.seed, "books": a.books, "construction": a.construction, "results": res},
              open(os.path.join(HERE, f"measure_seed{a.seed}_{a.construction}.json"), "w"), indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("grid", "tune", "measure", "curve"))
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--books", type=int, default=40)
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--construction", default="keyskip")
    a = ap.parse_args()
    {"grid": cmd_grid, "tune": cmd_tune, "measure": cmd_measure, "curve": cmd_curve}[a.cmd](a)


if __name__ == "__main__":
    main()
