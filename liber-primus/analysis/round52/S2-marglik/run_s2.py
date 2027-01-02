"""Round 52 Lane S2 (S2-marglik): Pure-NumPy exact renewal-gap DP & C5b-style Gauss-Laguerre marginal likelihood.

Zero scipy / numba dependencies! Uses np.polynomial.laguerre.laggauss + math.lgamma + exact 1D renewal DP.
Compares H1 (filter clears at hidden true word starts from letter-wise renewal law) vs H0 (constant coin rate)
both unconditioned and conditioned on exact n = 86 doublets across English, Latin, and Old English (200/class).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from functools import lru_cache
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RDIR = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, RDIR)
import _r52_lib as L  # noqa: E402

N_PLANTS = 200
SEED = 52020
REGISTERS = ("english", "latin", "old_english")


# --- Pure-NumPy port of challenges/examples/c5b_normalized_jben34.py (zero scipy/numba) ---
def _genlaguerre_nodes_weights(q: int, alpha: int) -> tuple[np.ndarray, np.ndarray]:
    """Compute generalized Gauss-Laguerre quadrature nodes/weights for weight x^alpha * e^(-x) on [0, inf).

    Uses the exact Golub-Welsch symmetric tridiagonal Jacobi matrix eigenvalue decomposition in pure NumPy!
    """
    k = np.arange(q, dtype=np.float64)
    diag = 2.0 * k + alpha + 1.0
    off = np.sqrt(np.arange(1, q, dtype=np.float64) * (np.arange(1, q, dtype=np.float64) + alpha))
    J = np.diag(diag) + np.diag(off, 1) + np.diag(off, -1)
    u, vecs = np.linalg.eigh(J)
    # Weight integral int_0^inf x^alpha e^{-x} dx = Gamma(alpha + 1)
    log_mu0 = math.lgamma(alpha + 1.0)
    log_w = log_mu0 + 2.0 * np.log(np.maximum(np.abs(vecs[0, :]), 1e-300))
    return u, log_w


@lru_cache(maxsize=64)
def _c5b_quadrature(k: int, q: int = 16) -> tuple[np.ndarray, np.ndarray]:
    u, log_w = _genlaguerre_nodes_weights(q, k - 1)
    return u, log_w - math.lgamma(k)


@lru_cache(maxsize=32)
def _c5b_grid(n: int, width: int = 50, number_cuts: int = 15):
    e1 = n // 10
    e2 = n - n // 10
    b = np.unique(np.r_[np.arange(0, n, width), n, e1, e2])
    w = np.diff(b)
    lam = np.where((b[:-1] >= e1) & (b[:-1] < e2), number_cuts * w / (e2 - e1) / 2.0, 0.0)
    p = np.zeros((len(w), number_cuts + 1), dtype=np.float64)
    p[:, 0] = np.exp(-lam)
    for t in range(1, number_cuts + 1):
        p[:, t] = p[:, t - 1] * lam / t
    return b, w, p


def _c5b_score_vectorized(counts, w, probs, n, u_vec, r0, r1, number_cuts):
    """Exact same DP as c5b_normalized_jben34.py, vectorized across all quadrature nodes u_vec and cut counts c."""
    q = len(u_vec)
    nc1 = number_cuts + 1
    # v shape: (q, 2, nc1)
    v = np.zeros((q, 2, nc1), dtype=np.float64)
    v[:, :, 0] = 0.5
    ll = np.zeros(q, dtype=np.float64)
    lr0 = math.log(r0)
    lr1 = math.log(r1)
    # Parity mask for s=0,1: (s + c) % 2 == 0
    idx_c = np.arange(nc1)
    even_s0 = (idx_c % 2 == 0)          # shape (nc1,)
    even_s1 = ~even_s0
    has_trans = probs[:, 1] > 0.0
    # Precompute emission arrays for all bins: e0/e1 shape (len(w), q)
    u_col = u_vec[:, None]              # (q, 1)
    w_row = w[None, :]                  # (1, B)
    c_row = counts[None, :]             # (1, B)
    e0_all = np.exp(-u_col * (r0 - 1.0) * w_row / n + c_row * lr0)
    e1_all = np.exp(-u_col * (r1 - 1.0) * w_row / n + c_row * lr1)
    # Precompute transition matrices (nc1, nc1) only where needed
    for j in range(len(w)):
        e0 = e0_all[:, j:j + 1]         # (q, 1)
        e1 = e1_all[:, j:j + 1]
        em0 = np.where(even_s0[None, :], e0, e1)  # (q, nc1)
        em1 = np.where(even_s1[None, :], e0, e1)  # (q, nc1)
        if has_trans[j]:
            p_row = probs[j]
            # Build banded Toeplitz upper transition matrix T (nc1, nc1) with t <= 4
            T = np.zeros((nc1, nc1), dtype=np.float64)
            for t in range(min(5, nc1)):
                if p_row[t] > 0.0:
                    np.fill_diagonal(T[:, t:], p_row[t])
            # Half 1: transition then emission
            v = v @ T
            v[:, 0, :] *= em0
            v[:, 1, :] *= em1
            # Half 2: transition
            v = v @ T
        else:
            v[:, 0, :] *= em0
            v[:, 1, :] *= em1
        scale = v.sum(axis=(1, 2))
        safe = np.maximum(scale, 1e-300)
        v /= safe[:, None, None]
        ll += np.log(safe)
    end_s = np.maximum(v[:, :, -1].sum(axis=1), 1e-300)
    return ll + np.log(end_s)


def c5b_score_positions(d: np.ndarray, n: int, width: int = 50, q: int = 12, contrast: float = 1.8, number_cuts: int = 15) -> float:
    k = len(d)
    if k == 0:
        return 0.0
    u, logw = _c5b_quadrature(k, q)
    b, w, probs = _c5b_grid(n, width, number_cuts)
    counts = np.diff(np.searchsorted(np.asarray(d) + 1, b))
    r0 = 1.0 / contrast
    r1 = contrast
    mean = 0.5 * (r0 + r1)
    r0 /= mean
    r1 /= mean
    vals = _c5b_score_vectorized(counts, w, probs, n, u, r0, r1, number_cuts)
    prior_logp = number_cuts * math.log(number_cuts) - number_cuts - math.lgamma(number_cuts + 1.0)
    return float(L.logsumexp(vals + logw) - prior_logp)


def score_stream(d: np.ndarray, n_runes: int, f_gap: np.ndarray, surv_gap: np.ndarray, eq_init: np.ndarray,
                 pmf_l: np.ndarray, log_p_d_h1_cache: dict, p0_pinned: float) -> dict:
    k = len(d)
    ll_h1 = L.log_renewal_lik(d, n_runes, f_gap, surv_gap, eq_init)
    ll_h0_pin = L.log_coin_lik(d, n_runes, p0_pinned)
    p_hat = max(k / (n_runes - 1), 1e-9)
    ll_h0_mle = L.log_coin_lik(d, n_runes, p_hat)
    # Conditional log-likelihood given exact D = k:
    #   H0: log P(d | D=k, H0) = -log C(N-1, k)
    #   H1: log P(d | D=k, H1) = ll_h1 - log P(D=k | H1)
    if k not in log_p_d_h1_cache:
        p_d = L.exact_prob_d_under_renewal(k, n_runes, pmf_l, q=1.0 / L.N)
        log_p_d_h1_cache[k] = math.log(max(p_d, 1e-300))
    log_ml_h1_cond = ll_h1 - log_p_d_h1_cache[k]
    log_ml_h0_cond = -(math.lgamma(n_runes) - math.lgamma(k + 1) - math.lgamma(n_runes - k))
    return {
        "log_ml_h1_uncond": ll_h1,
        "log_ml_h0_pinned": ll_h0_pin,
        "log_bf_uncond_pinned": ll_h1 - ll_h0_pin,
        "log_bf_uncond_matched": ll_h1 - ll_h0_mle,
        "log_ml_h1_cond": log_ml_h1_cond,
        "log_ml_h0_cond": log_ml_h0_cond,
        "log_bf_cond_exact_d": log_ml_h1_cond - log_ml_h0_cond,
    }


def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    lp2 = L.load_lp2()
    ct = lp2["ct"]
    n_runes = len(ct)
    d_lp2 = L.doublets(ct)
    assert len(d_lp2) == L.LP2_D and n_runes == L.LP2_N

    # Verify pure-NumPy generalized Laguerre quadrature accuracy on a known Gamma(k) integral
    u_t, lw_t = _genlaguerre_nodes_weights(8, 5)
    # Integral of x^3 against normalized x^5 e^-x / Gamma(6) = Gamma(9)/Gamma(6) = 8*7*6 = 336
    est = float(np.sum(np.exp(lw_t - math.lgamma(6.0)) * (u_t ** 3)))
    quad_err = abs(est - 336.0) / 336.0
    assert quad_err < 1e-10, f"Laguerre quadrature sanity failed: {est} vs 336"

    # gpos 9877 exclusion
    ct_no9877 = np.delete(ct, 9877)
    d_no9877 = L.doublets(ct_no9877)

    results = {
        "lane": "S2-marglik",
        "round": 52,
        "seed": SEED,
        "n_runes": n_runes,
        "target_doublets_n": L.LP2_D,
        "n_plants_per_class": N_PLANTS,
        "pure_numpy_zero_scipy_numba": True,
        "laguerre_quadrature_rel_err": quad_err,
        "registers": {},
        "positive_controls": {},
    }

    c5b_lp2 = c5b_score_positions(d_lp2, n_runes, width=50, q=12, contrast=1.8, number_cuts=15)
    results["lp2_c5b_alternating_score"] = round(c5b_lp2, 6)

    for reg in REGISTERS:
        all_lens, _ = L.load_register_word_lengths(reg)
        pmf_l = L.word_len_pmf(all_lens, l_max=24)
        f_gap, surv_gap, eq_init = L.compute_gap_pmf(pmf_l, q=1.0 / L.N, max_gap=2000)
        lp_d_cache: dict = {}

        # 1. Conditioned at exact n = 86 doublets (direct test of brief question)
        m3l_cond, coin_cond = [], []
        c5b_m3l, c5b_coin = [], []
        for i in range(N_PLANTS):
            dm, _ = L.gen_m3l_exact_n(all_lens, n_runes, L.LP2_D, rng)
            dc = L.gen_coin_exact_n(n_runes, L.LP2_D, rng)
            m3l_cond.append(score_stream(dm, n_runes, f_gap, surv_gap, eq_init, pmf_l, lp_d_cache, L.PINNED_P0)["log_bf_cond_exact_d"])
            coin_cond.append(score_stream(dc, n_runes, f_gap, surv_gap, eq_init, pmf_l, lp_d_cache, L.PINNED_P0)["log_bf_cond_exact_d"])
            # Evaluate C5b alternating detector on subset of 50/class (fast, checks macro-clustering)
            if i < 50:
                c5b_m3l.append(c5b_score_positions(dm, n_runes, width=50, q=10, contrast=1.8, number_cuts=15))
                c5b_coin.append(c5b_score_positions(dc, n_runes, width=50, q=10, contrast=1.8, number_cuts=15))

        # 2. Unconditioned (natural D) vs pinned coin 0.813 and vs rate-matched coin 86/12955
        m3l_unc_pin, coin_unc_pin = [], []
        m3l_unc_mat, coin_unc_mat = [], []
        for _ in range(N_PLANTS):
            wl = L.sample_window_lens(all_lens, n_runes, rng)
            dm = L.gen_m3l_doublets(wl, n_runes, rng, r_reset=1.0)
            dp = L.gen_coin_doublets(n_runes, L.PINNED_P0, rng)
            dmc = L.gen_coin_doublets(n_runes, L.MATCHED_P0, rng)
            sm = score_stream(dm, n_runes, f_gap, surv_gap, eq_init, pmf_l, lp_d_cache, L.PINNED_P0)
            sp = score_stream(dp, n_runes, f_gap, surv_gap, eq_init, pmf_l, lp_d_cache, L.PINNED_P0)
            sc = score_stream(dmc, n_runes, f_gap, surv_gap, eq_init, pmf_l, lp_d_cache, L.PINNED_P0)
            m3l_unc_pin.append(sm["log_bf_uncond_pinned"])
            coin_unc_pin.append(sp["log_bf_uncond_pinned"])
            m3l_unc_mat.append(sm["log_bf_uncond_matched"])
            coin_unc_mat.append(sc["log_bf_uncond_matched"])

        lp2_sc = score_stream(d_lp2, n_runes, f_gap, surv_gap, eq_init, pmf_l, lp_d_cache, L.PINNED_P0)
        lp2_sc_no = score_stream(d_no9877, len(ct_no9877), f_gap, surv_gap, eq_init, pmf_l, {}, L.PINNED_P0)

        r_cond = L.roc_auc_tpr(m3l_cond, coin_cond)
        r_pin = L.roc_auc_tpr(m3l_unc_pin, coin_unc_pin)
        r_mat = L.roc_auc_tpr(m3l_unc_mat, coin_unc_mat)
        r_c5b = L.roc_auc_tpr(c5b_m3l, c5b_coin)

        # Also check empirical Bayes factor mean on H1 plants vs H0 plants at n=86
        results["registers"][reg] = {
            "conditioned_n86_marginal_likelihood": r_cond,
            "unconditioned_vs_pinned_0813": r_pin,
            "unconditioned_vs_rate_matched": r_mat,
            "c5b_alternating_n86_50perclass": r_c5b,
            "lp2": {k: round(float(v), 6) for k, v in lp2_sc.items()},
            "lp2_gpos9877_excluded": {k: round(float(v), 6) for k, v in lp2_sc_no.items()},
            "lp2_cond_percentile_under_m3l": round(float(np.mean(np.array(m3l_cond) <= lp2_sc["log_bf_cond_exact_d"])), 4),
            "lp2_cond_percentile_under_coin": round(float(np.mean(np.array(coin_cond) <= lp2_sc["log_bf_cond_exact_d"])), 4),
            "p_d86_under_m3l_renewal": round(math.exp(lp_d_cache[L.LP2_D]), 6),
        }
        print(f"[{reg}] cond_n86 AUC={r_cond['auc']:.3f} TPR@5%={r_cond['tpr_at_5pct_fpr']:.3f} | "
              f"uncond_pin TPR@5%={r_pin['tpr_at_5pct_fpr']:.3f} | "
              f"c5b AUC={r_c5b['auc']:.3f} | LP2 log_bf_cond={lp2_sc['log_bf_cond_exact_d']:.3f}", flush=True)

    # Positive control: periodic L=5 conditioned at exact n=86 (pure spatial structure!) + unconditioned q=1/29
    pmf_p5 = np.zeros(24, dtype=np.float64)
    pmf_p5[4] = 1.0
    f_p5, s_p5, eq_p5 = L.compute_gap_pmf(pmf_p5, q=1.0 / L.N, max_gap=2000)
    ctrl_cache: dict = {}
    p_cond_pos, p_cond_neg = [], []
    p_unc_pos, p_unc_neg = [], []
    for _ in range(N_PLANTS):
        dp = L.gen_periodic_exact_n(n_runes, 5, L.LP2_D, rng)
        dc = L.gen_coin_exact_n(n_runes, L.LP2_D, rng)
        p_cond_pos.append(score_stream(dp, n_runes, f_p5, s_p5, eq_p5, pmf_p5, ctrl_cache, 1.0 / (5.0 * L.N))["log_bf_cond_exact_d"])
        p_cond_neg.append(score_stream(dc, n_runes, f_p5, s_p5, eq_p5, pmf_p5, ctrl_cache, 1.0 / (5.0 * L.N))["log_bf_cond_exact_d"])

        dpu = L.gen_periodic_doublets(n_runes, 5, 1.0 / L.N, rng)
        dcu = L.gen_coin_doublets(n_runes, 1.0 / (5.0 * L.N), rng)
        p_unc_pos.append(score_stream(dpu, n_runes, f_p5, s_p5, eq_p5, pmf_p5, ctrl_cache, 1.0 / (5.0 * L.N))["log_bf_uncond_pinned"])
        p_unc_neg.append(score_stream(dcu, n_runes, f_p5, s_p5, eq_p5, pmf_p5, ctrl_cache, 1.0 / (5.0 * L.N))["log_bf_uncond_pinned"])

    c_cond = L.roc_auc_tpr(p_cond_pos, p_cond_neg)
    c_unc = L.roc_auc_tpr(p_unc_pos, p_unc_neg)
    # Also verify C5b alternating positive control: 15 alternating sessions (contrast 2.5x)
    c5b_alt_pos, c5b_alt_neg = [], []
    for _ in range(40):
        # alternating 15 cuts inside [10%, 90%]
        cuts = np.sort(rng.integers(n_runes // 10, n_runes - n_runes // 10, size=15))
        bounds = np.r_[0, cuts, n_runes - 1]
        rates = np.zeros(n_runes - 1, dtype=np.float64)
        s0 = int(rng.integers(2))
        for j in range(len(bounds) - 1):
            rates[bounds[j]:bounds[j + 1]] = (1.0 / 2.5 if (j + s0) % 2 == 0 else 2.5)
        rates *= (L.LP2_D / rates.sum())
        idx_alt = np.sort(rng.choice(n_runes - 1, size=L.LP2_D, replace=False, p=rates / rates.sum()))
        idx_null = L.gen_coin_exact_n(n_runes, L.LP2_D, rng)
        c5b_alt_pos.append(c5b_score_positions(idx_alt, n_runes, width=50, q=10, contrast=1.8, number_cuts=15))
        c5b_alt_neg.append(c5b_score_positions(idx_null, n_runes, width=50, q=10, contrast=1.8, number_cuts=15))
    c_c5b = L.roc_auc_tpr(c5b_alt_pos, c5b_alt_neg)

    ctrl_passed = (c_cond["tpr_at_5pct_fpr"] >= 0.95) and (c_c5b["tpr_at_5pct_fpr"] >= 0.70)
    results["positive_controls"] = {
        "passed": bool(ctrl_passed),
        "periodic_L5_conditioned_n86": c_cond,
        "periodic_L5_unconditioned": c_unc,
        "c5b_alternating_15cuts_contrast25_40perclass": c_c5b,
    }
    results["elapsed_sec"] = round(time.time() - t0, 2)

    out_path = os.path.join(HERE, "results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Controls passed={ctrl_passed} periodic_cond_n86={c_cond['tpr_at_5pct_fpr']:.3f} "
          f"c5b_alt={c_c5b['tpr_at_5pct_fpr']:.3f} elapsed={results['elapsed_sec']}s")


if __name__ == "__main__":
    main()
