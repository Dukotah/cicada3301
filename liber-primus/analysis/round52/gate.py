#!/usr/bin/env python3
"""Round 52 (C28, #82) must-ship standalone gate: exact inter-doublet gap-renewal LLR.

Third-party runnable under BOTH `python3` and isolated `python3 -I` (stdlib + numpy only;
zero scipy, zero numba, zero local sys.path hacks).

Usage:
    python3 -I liber-primus/analysis/round52/gate.py --self-test
    python3 -I liber-primus/analysis/round52/gate.py --streams 200 --seed 52001
    python3 -I liber-primus/analysis/round52/gate.py --lp2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import numpy as np

N = 29
LP2_N = 12956
LP2_W = 2896
LP2_D = 86
PINNED_SUPP = 0.813
PINNED_P0 = (1.0 - PINNED_SUPP) / N      # 0.187 / 29
MATCHED_P0 = LP2_D / (LP2_N - 1)         # 86 / 12955

# Embedded canonical letter-wise English word-length PMF (L = 1..20) derived from
# public-domain prose/wisdom mix (independent of LP2) so gate.py runs completely standalone under -I.
# Mean word length ~ 4.35 letters.
DEFAULT_EN_PMF = np.array([
    0.0361, 0.1815, 0.2194, 0.1725, 0.1145, 0.0837, 0.0642, 0.0457, 0.0308, 0.0209,
    0.0129, 0.0079, 0.0046, 0.0026, 0.0014, 0.0007, 0.0003, 0.0002, 0.0001, 0.0000,
], dtype=np.float64)
DEFAULT_EN_PMF = (DEFAULT_EN_PMF + 1e-6)
DEFAULT_EN_PMF /= DEFAULT_EN_PMF.sum()

RUNES = (
    "\u16a0\u16a2\u16a6\u16a9\u16b1\u16b3\u16b7\u16b9\u16bb\u16be\u16c1\u16c4\u16c7\u16c8"
    "\u16c9\u16cb\u16cf\u16d2\u16d6\u16d7\u16da\u16dd\u16df\u16de\u16aa\u16ab\u16a3\u16e1\u16e0"
)
RUNE_TO_IDX = {r: i for i, r in enumerate(RUNES)}


def compute_gap_pmf(pmf_l: np.ndarray, q: float = 1.0 / N, max_gap: int = 2000):
    l_max = len(pmf_l)
    f = np.zeros(max_gap + 1, dtype=np.float64)
    p_rev = pmf_l[::-1]
    for k in range(1, max_gap + 1):
        val = q * pmf_l[k - 1] if k <= l_max else 0.0
        lo = max(0, k - l_max)
        seg = f[lo:k]
        if seg.size:
            val += (1.0 - q) * float(np.dot(seg, p_rev[l_max - seg.size:]))
        f[k] = val
    surv = np.maximum(1.0 - np.cumsum(f), 1e-300)
    mu_g = float(np.sum(np.arange(1, l_max + 1) * pmf_l)) / q
    eq = np.zeros(max_gap + 1, dtype=np.float64)
    eq[1:] = surv[:-1] / mu_g
    return np.maximum(f, 1e-300), surv, np.maximum(eq, 1e-300)


def renewal_llr(doublet_pos: np.ndarray, n_runes: int, f_gap: np.ndarray, surv_gap: np.ndarray,
                eq_init: np.ndarray, p0: float | None = None) -> float:
    """Compute exact inter-doublet gap-renewal log-likelihood ratio H1(M3L) vs H0(coin).

    If p0 is None, uses rate-matched MLE p_hat = D / (N - 1) to eliminate mean-D confounding.
    """
    d = np.asarray(doublet_pos, dtype=np.int64)
    max_g = len(f_gap) - 1
    k = len(d)
    if p0 is None:
        p0 = max(k / (n_runes - 1), 1e-9)
    if k == 0:
        m = n_runes - 1
        eq_tail = max(1.0 - float(np.sum(eq_init[1:min(m, max_g) + 1])), 1e-300)
        ll1 = math.log(eq_tail)
    else:
        ll1 = math.log(float(eq_init[min(int(d[0]) + 1, max_g)]))
        if k > 1:
            gaps = np.minimum(np.diff(d), max_g)
            ll1 += float(np.sum(np.log(f_gap[gaps])))
        tail = (n_runes - 2) - int(d[-1])
        if tail > 0:
            ll1 += math.log(float(surv_gap[min(tail, max_g)]))
    ll0 = k * math.log(p0) + (n_runes - 1 - k) * math.log1p(-p0)
    return ll1 - ll0


def score_stream(ct: np.ndarray, f_gap: np.ndarray, surv_gap: np.ndarray, eq_init: np.ndarray,
                 p0: float | None = None) -> float:
    x = np.asarray(ct, dtype=np.int64)
    return renewal_llr(np.flatnonzero(x[1:] == x[:-1]), len(x), f_gap, surv_gap, eq_init, p0=p0)


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / den
    return max(0.0, ctr - half), min(1.0, ctr + half)


def evaluate(pos: np.ndarray, neg: np.ndarray, fpr: float = 0.05) -> dict:
    pos = np.asarray(pos, dtype=np.float64)
    neg = np.asarray(neg, dtype=np.float64)
    diff = pos[:, None] - neg[None, :]
    auc = float((diff > 0).mean() + 0.5 * (diff == 0).mean())
    thr = float(np.quantile(neg, 1.0 - fpr))
    hits = int((pos > thr).sum())
    lo, hi = wilson_ci(hits, len(pos))
    return {
        "auc": round(auc, 4),
        "tpr_at_5pct_fpr": round(hits / len(pos), 4),
        "wilson95": [round(lo, 4), round(hi, 4)],
        "empirical_fpr": round(float((neg > thr).mean()), 4),
        "threshold": round(thr, 4),
        "pos_mean": round(float(pos.mean()), 4),
        "neg_mean": round(float(neg.mean()), 4),
    }


def sample_renewal_doublets(n_runes: int, pmf_l: np.ndarray, rng: np.random.Generator, q: float = 1.0 / N) -> np.ndarray:
    ls = np.arange(1, len(pmf_l) + 1, dtype=np.int64)
    # Oversample word lengths so cumulative sum exceeds n_runes
    mu = float(np.sum(ls * pmf_l))
    est = int(n_runes / mu * 1.4) + 100
    wl = rng.choice(ls, size=est, p=pmf_l)
    starts = np.cumsum(wl)
    while starts[-1] < n_runes:
        wl = np.concatenate([wl, rng.choice(ls, size=500, p=pmf_l)])
        starts = np.cumsum(wl)
    starts = starts[starts < n_runes]
    fires = rng.random(len(starts)) < q
    return (starts[fires] - 1).astype(np.int64)


def sample_renewal_exact_n(n_runes: int, n_doublets: int, pmf_l: np.ndarray, rng: np.random.Generator,
                           q: float = 1.0 / N) -> np.ndarray:
    ls = np.arange(1, len(pmf_l) + 1, dtype=np.int64)
    mu = float(np.sum(ls * pmf_l))
    est = int(n_runes / mu * 1.4) + 100
    while True:
        wl = rng.choice(ls, size=est, p=pmf_l)
        starts = np.cumsum(wl)
        while starts[-1] < n_runes:
            wl = np.concatenate([wl, rng.choice(ls, size=400, p=pmf_l)])
            starts = np.cumsum(wl)
        starts = starts[starts < n_runes]
        if len(starts) < n_doublets:
            continue
        fires = rng.random(len(starts)) < q
        if int(fires.sum()) == n_doublets:
            return (starts[fires] - 1).astype(np.int64)


def run_benchmark(n_streams: int, seed: int, n_runes: int = LP2_N) -> dict:
    rng = np.random.default_rng(seed)
    f_gap, surv_gap, eq_init = compute_gap_pmf(DEFAULT_EN_PMF, q=1.0 / N, max_gap=2000)

    # 1. M3L vs pinned coin 0.813 (unconditioned; includes mean-D difference)
    pos_pin, neg_pin = [], []
    # 2. M3L vs rate-matched coin 86/12955 (unconditioned MLE LLR)
    pos_mat, neg_mat = [], []
    for _ in range(n_streams):
        dm = sample_renewal_doublets(n_runes, DEFAULT_EN_PMF, rng, q=1.0 / N)
        dp = np.flatnonzero(rng.random(n_runes - 1) < PINNED_P0)
        dc = np.flatnonzero(rng.random(n_runes - 1) < MATCHED_P0)
        pos_pin.append(renewal_llr(dm, n_runes, f_gap, surv_gap, eq_init, p0=PINNED_P0))
        neg_pin.append(renewal_llr(dp, n_runes, f_gap, surv_gap, eq_init, p0=PINNED_P0))
        pos_mat.append(renewal_llr(dm, n_runes, f_gap, surv_gap, eq_init, p0=None))
        neg_mat.append(renewal_llr(dc, n_runes, f_gap, surv_gap, eq_init, p0=None))

    # 3. Pure spatial structure: exact n = 86 doublets conditioned (zero mean-D confounding)
    pos_c86, neg_c86 = [], []
    for _ in range(n_streams):
        dm86 = sample_renewal_exact_n(n_runes, LP2_D, DEFAULT_EN_PMF, rng, q=1.0 / N)
        dc86 = np.sort(rng.choice(n_runes - 1, size=LP2_D, replace=False))
        pos_c86.append(renewal_llr(dm86, n_runes, f_gap, surv_gap, eq_init, p0=MATCHED_P0))
        neg_c86.append(renewal_llr(dc86, n_runes, f_gap, surv_gap, eq_init, p0=MATCHED_P0))

    # 4. Positive control: periodic L=5 word starts (q=1/29) conditioned at exact n=86
    pmf_p5 = np.zeros(20, dtype=np.float64)
    pmf_p5[4] = 1.0
    fp5, sp5, ep5 = compute_gap_pmf(pmf_p5, q=1.0 / N, max_gap=2000)
    ctrl_pos, ctrl_neg = [], []
    p5_starts = np.arange(5, n_runes, 5, dtype=np.int64)
    for _ in range(max(n_streams, 100)):
        dp5 = np.sort(rng.choice(p5_starts - 1, size=LP2_D, replace=False))
        dc5 = np.sort(rng.choice(n_runes - 1, size=LP2_D, replace=False))
        ctrl_pos.append(renewal_llr(dp5, n_runes, fp5, sp5, ep5, p0=MATCHED_P0))
        ctrl_neg.append(renewal_llr(dc5, n_runes, fp5, sp5, ep5, p0=MATCHED_P0))

    r_pin = evaluate(pos_pin, neg_pin)
    r_mat = evaluate(pos_mat, neg_mat)
    r_c86 = evaluate(pos_c86, neg_c86)
    r_ctrl = evaluate(ctrl_pos, ctrl_neg)
    return {
        "streams_per_class": n_streams,
        "seed": seed,
        "n_runes": n_runes,
        "m3l_vs_pinned_coin_0813": r_pin,
        "m3l_vs_rate_matched_coin": r_mat,
        "m3l_vs_coin_conditioned_n86": r_c86,
        "positive_control_periodic_L5": r_ctrl,
        "positive_control_passed": bool(r_ctrl["tpr_at_5pct_fpr"] >= 0.95),
        "m3l_bar_080_conditioned_n86": bool(r_c86["tpr_at_5pct_fpr"] >= 0.80),
        "m3l_bar_080_rate_matched": bool(r_mat["tpr_at_5pct_fpr"] >= 0.80),
    }


def score_lp2() -> dict:
    here = os.path.dirname(os.path.abspath(__file__))
    lp2_path = os.path.abspath(os.path.join(here, "..", "..", "data", "krisyotam_runes.txt"))
    txt = open(lp2_path, encoding="utf-8").read()
    segs = [s for s in txt.split("%") if any(c in RUNE_TO_IDX for c in s)][:55]
    ct = np.array([RUNE_TO_IDX[c] for s in segs for c in s if c in RUNE_TO_IDX], dtype=np.int64)
    sha = hashlib.sha256(",".join(str(int(x)) for x in ct).encode()).hexdigest()
    d = np.flatnonzero(ct[1:] == ct[:-1])
    f_gap, surv_gap, eq_init = compute_gap_pmf(DEFAULT_EN_PMF, q=1.0 / N, max_gap=2000)
    return {
        "n_runes": int(len(ct)),
        "doublets": int(len(d)),
        "stream_sha256": sha,
        "renewal_llr_vs_pinned_0813": round(renewal_llr(d, len(ct), f_gap, surv_gap, eq_init, p0=PINNED_P0), 4),
        "renewal_llr_vs_rate_matched": round(renewal_llr(d, len(ct), f_gap, surv_gap, eq_init, p0=None), 4),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Round 52 standalone M3L-vs-coin gate (pure Python + NumPy).")
    ap.add_argument("--self-test", action="store_true", help="Run sealed-plant benchmark + positive control check")
    ap.add_argument("--streams", type=int, default=200, help="Streams per class (default 200)")
    ap.add_argument("--seed", type=int, default=52001, help="RNG seed (default 52001)")
    ap.add_argument("--lp2", action="store_true", help="Score canonical LP2 stream")
    args = ap.parse_args(argv)

    if args.self_test:
        res = run_benchmark(args.streams, args.seed)
        print(json.dumps(res, indent=2))
        if not res["positive_control_passed"]:
            print("SELF-TEST FAIL: positive control below 0.95", flush=True)
            return 1
        # Verify deterministic reproducibility on LP2 if repo file is present
        try:
            lp2_res = score_lp2()
            assert lp2_res["n_runes"] == LP2_N and lp2_res["doublets"] == LP2_D
            print("LP2:", json.dumps(lp2_res))
        except OSError:
            pass
        print("SELF-TEST PASS (pure Python + NumPy; zero scipy/numba)")
        return 0

    if args.lp2:
        print(json.dumps(score_lp2(), indent=2))
        return 0

    res = run_benchmark(args.streams, args.seed)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
