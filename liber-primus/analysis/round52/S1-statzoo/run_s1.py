"""Round 52 Lane S1 (S1-statzoo): 10 ciphertext-only statistics separating M3L from coin.

Pure Python + NumPy (zero scipy/numba). Tests >= 250 sealed streams/class across letter-wise
English, Latin, and Old English under BOTH:
  (a) pinned coin: supp = 0.813 (p0 = 0.187/29 = 0.00644828)
  (b) rate-matched coin: p0 = 86/12955 = 0.00663836 (supp = 0.8074875)
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RDIR = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, RDIR)
import _r52_lib as L  # noqa: E402

N_PLANTS = 250
N_CTRL = 200
SEED = 52010
LAGS = np.arange(1, 13, dtype=np.int64)
REGISTERS = ("english", "latin", "old_english")


def _shortlag_counts(d: np.ndarray) -> np.ndarray:
    if len(d) < 2:
        return np.zeros(len(LAGS), dtype=np.float64)
    out = np.zeros(len(LAGS), dtype=np.float64)
    for i, lag in enumerate(LAGS):
        out[i] = float(np.isin(d + lag, d, assume_unique=True).sum())
    return out


def _gap_fft_band_power(d: np.ndarray, n_runes: int) -> float:
    """Normalized spectral power of the binary doublet indicator in word-frequency band [1/7, 1/2.5]."""
    k = len(d)
    if k < 2:
        return 0.0
    m = n_runes - 1
    y = np.zeros(m, dtype=np.float64)
    y[d] = 1.0
    y -= y.mean()
    # Real FFT
    spec = np.abs(np.fft.rfft(y)) ** 2
    freqs = np.fft.rfftfreq(m, d=1.0)
    band = (freqs >= 1.0 / 7.0) & (freqs <= 1.0 / 2.5)
    # Normalize by total variance * m so it is scale-invariant wrt D
    denom = float(np.sum(y * y))
    if denom <= 0:
        return 0.0
    return float(spec[band].mean() / denom * m)


def _gap_fft_single_freq_power(d: np.ndarray, n_runes: int, period: float = 5.0) -> float:
    """Peak normalized spectral power around expected period (used for periodic positive control too)."""
    k = len(d)
    if k < 2:
        return 0.0
    m = n_runes - 1
    y = np.zeros(m, dtype=np.float64)
    y[d] = 1.0
    y -= y.mean()
    spec = np.abs(np.fft.rfft(y)) ** 2
    freqs = np.fft.rfftfreq(m, d=1.0)
    band = (freqs >= 1.0 / (period + 0.5)) & (freqs <= 1.0 / (period - 0.5))
    if not band.any():
        return 0.0
    denom = float(np.sum(y * y))
    return float(spec[band].max() / denom * m) if denom > 0 else 0.0


def _runlength_regularity(d: np.ndarray) -> tuple[float, float]:
    """Return (-CV, lag1_ac) of inter-doublet gaps. Under renewal word starts, CV < 1 (more regular than geometric)."""
    if len(d) < 4:
        return 0.0, 0.0
    gaps = np.diff(d).astype(np.float64)
    mu = gaps.mean()
    cv = gaps.std() / mu if mu > 0 else 1.0
    x, y = gaps[:-1], gaps[1:]
    ac = float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else 0.0
    return -cv, ac


def _k_order_spacing(d: np.ndarray) -> float:
    """Short-window inhibition/contrast: (pairs with lag in [2,5]) - 2.0 * (pairs with lag == 1) normalized by D^2/N."""
    if len(d) < 2:
        return 0.0
    # Compute all pairwise diffs <= 10 using sorted sliding window
    c1 = 0.0
    c25 = 0.0
    c610 = 0.0
    n = len(d)
    for i in range(n):
        di = d[i]
        for j in range(i + 1, n):
            diff = d[j] - di
            if diff > 10:
                break
            if diff == 1:
                c1 += 1.0
            elif 2 <= diff <= 5:
                c25 += 1.0
            else:
                c610 += 1.0
    return float((c25 - 2.0 * c1 - 0.25 * c610) / max(n, 1))


def _markov_gap_score(d: np.ndarray, f_gap: np.ndarray, p0: float) -> float:
    """Second-order gap pair score: compares empirical consecutive gap-pair log-odds using local gap bins.

    Tests whether successive inter-doublet gaps exhibit joint short-range structure beyond independent gaps.
    """
    if len(d) < 4:
        return 0.0
    gaps = np.diff(d)
    max_g = len(f_gap) - 1
    g_c = np.minimum(gaps, max_g)
    # 1st-order renewal log-odds per gap
    lp1 = np.log(f_gap[g_c])
    lp0 = np.log(p0) + (gaps - 1.0) * math.log1p(-p0)
    llr_g = lp1 - lp0
    # Add short-gap clustering penalty/reward from consecutive pair (g_j, g_{j+1})
    short = gaps <= 12
    pair_short = int((short[:-1] & short[1:]).sum())
    # Expected pair_short under independence given D
    p_s = float(short.mean())
    exp_ps = max(len(gaps) - 1, 1) * (p_s ** 2)
    # Combine with weighted renewal mean
    return float(llr_g.mean() - 0.05 * (pair_short - exp_ps))


def _wordpos_joint_score(d: np.ndarray, printed_lens: np.ndarray, n_runes: int) -> float:
    """Joint doublet position within printed word (pos_in_word, wlen bucket) LLR vs uniform null.

    NOTE: Under M3L with randomly shuffled printed word lengths, true word starts fall independently
    of printed word boundaries, so this statistic tests for any hidden coupling/alignment.
    """
    if len(d) == 0 or len(printed_lens) == 0:
        return 0.0
    starts = np.concatenate([[0], np.cumsum(printed_lens)[:-1]])
    # Index of printed word containing d[i] (first rune of doublet)
    widx = np.searchsorted(starts, d, side="right") - 1
    widx = np.clip(widx, 0, len(printed_lens) - 1)
    pos = d - starts[widx]
    wlen = printed_lens[widx]
    # Disjoint partition of positions: first-short (<=4), first-long (>=5), last/straddle (len>=2 only), interior
    is_first = (pos == 0)
    is_last = (pos == wlen - 1) & ~is_first
    obs = np.array([
        int((is_first & (wlen <= 4)).sum()),
        int((is_first & (wlen >= 5)).sum()),
        int(is_last.sum()),
        int((~is_first & ~is_last).sum()),
    ], dtype=np.float64)
    # Expected probabilities from printed word layout (exact partition summing to 1.0)
    n_tot = float(printed_lens.sum())
    p_first_s = float((printed_lens <= 4).sum()) / n_tot
    p_first_l = float((printed_lens >= 5).sum()) / n_tot
    p_last = float((printed_lens >= 2).sum()) / n_tot
    p_int = max(1e-6, 1.0 - p_first_s - p_first_l - p_last)
    probs = np.array([p_first_s, p_first_l, p_last, p_int], dtype=np.float64)
    probs /= probs.sum()
    exp = probs * len(d)
    chi2 = float(np.sum(((obs - exp) ** 2) / np.maximum(exp, 1e-6)))
    return chi2


def _sep_dist_score(d: np.ndarray, printed_lens: np.ndarray, n_runes: int) -> float:
    """Mean distance from doublet position to nearest printed word boundary (plus straddle excess)."""
    if len(d) == 0 or len(printed_lens) == 0:
        return 0.0
    starts = np.concatenate([[0], np.cumsum(printed_lens)[:-1]])
    ends = np.cumsum(printed_lens)
    widx = np.searchsorted(starts, d, side="right") - 1
    widx = np.clip(widx, 0, len(printed_lens) - 1)
    dist_prev = d - starts[widx]
    dist_next = ends[widx] - 1 - d
    # Distance to nearest boundary for (d+1) (second rune of doublet)
    min_dist = np.minimum(dist_prev, dist_next).astype(np.float64)
    # Compare mean min_dist to layout expectation (uniform over positions 0..n_runes-2)
    return float(-min_dist.mean())


def _dw_count_llr(d: np.ndarray, n_words: int, n_runes: int, p0_coin: float) -> float:
    """Exact Binomial LLR: log Binom(D; W-1, 1/29) - log Binom(D; N-1, p0_coin)."""
    k = len(d)
    return L.log_binom_pmf(k, max(n_words - 1, k), 1.0 / L.N) - L.log_binom_pmf(k, n_runes - 1, p0_coin)


def extract_raw_features(
    d: np.ndarray,
    printed_lens: np.ndarray,
    n_runes: int,
    f_gap: np.ndarray,
    surv_gap: np.ndarray,
    eq_init: np.ndarray,
    p0_coin: float,
) -> dict:
    p_cnt = _shortlag_counts(d)
    ren_ll = L.log_renewal_lik(d, n_runes, f_gap, surv_gap, eq_init)
    coin_ll = L.log_coin_lik(d, n_runes, p0_coin)
    # Also rate-matched renewal score (plug-in MLE p_hat = D/(N-1))
    k = len(d)
    p_hat = max(k / (n_runes - 1), 1e-9)
    coin_ll_mle = L.log_coin_lik(d, n_runes, p_hat)
    neg_cv, ac1 = _runlength_regularity(d)
    return {
        "pair_counts": p_cnt,
        "D": int(k),
        "S2_gap_renewal_llr": ren_ll - coin_ll,
        "S2_gap_renewal_llr_matched": ren_ll - coin_ll_mle,
        "S3_wordpos_joint": _wordpos_joint_score(d, printed_lens, n_runes),
        "S4_sep_dist": _sep_dist_score(d, printed_lens, n_runes),
        "S5_dw_count": _dw_count_llr(d, len(printed_lens), n_runes, p0_coin),
        "S6_gap_fft_power": _gap_fft_band_power(d, n_runes),
        "S6_fft_p5": _gap_fft_single_freq_power(d, n_runes, 5.0),
        "S7_runlength_fano": neg_cv,
        "S7_t7_ac1": ac1,
        "S8_k_order_spacing": _k_order_spacing(d),
        "S9_markov_renewal_llr": _markov_gap_score(d, f_gap, p_hat),
    }


def cv_shortlag_scores(pos_P: np.ndarray, pos_D: np.ndarray, neg_P: np.ndarray, neg_D: np.ndarray, n_runes: int, k_folds: int = 5):
    """5-fold out-of-fold R51 short-lag pair LLR weights log(g_M3L / g_coin)."""
    n_pos, n_neg = len(pos_P), len(neg_P)
    pos_scores = np.zeros(n_pos, dtype=np.float64)
    neg_scores = np.zeros(n_neg, dtype=np.float64)
    for f in range(k_folds):
        p_val = np.arange(f, n_pos, k_folds)
        n_val = np.arange(f, n_neg, k_folds)
        p_tr = np.setdiff1d(np.arange(n_pos), p_val)
        n_tr = np.setdiff1d(np.arange(n_neg), n_val)
        g_m = pos_P[p_tr].sum(0) / max(float((pos_D[p_tr] ** 2 / n_runes).sum()), 1e-9)
        g_c = neg_P[n_tr].sum(0) / max(float((neg_D[n_tr] ** 2 / n_runes).sum()), 1e-9)
        w = np.log(np.maximum(g_m, 1e-3) / np.maximum(g_c, 1e-3))
        pos_scores[p_val] = pos_P[p_val] @ w
        neg_scores[n_val] = neg_P[n_val] @ w
    # Full weights for scoring LP2
    g_m = pos_P.sum(0) / max(float((pos_D ** 2 / n_runes).sum()), 1e-9)
    g_c = neg_P.sum(0) / max(float((neg_D ** 2 / n_runes).sum()), 1e-9)
    w_full = np.log(np.maximum(g_m, 1e-3) / np.maximum(g_c, 1e-3))
    return pos_scores, neg_scores, w_full, g_m, g_c


def cv_lda_scores(X_pos: np.ndarray, X_neg: np.ndarray, k_folds: int = 5, ridge: float = 1e-2):
    """5-fold out-of-fold regularized Fisher LDA composite score (pure NumPy)."""
    n_pos, n_neg = len(X_pos), len(X_neg)
    pos_scores = np.zeros(n_pos, dtype=np.float64)
    neg_scores = np.zeros(n_neg, dtype=np.float64)
    for f in range(k_folds):
        p_val = np.arange(f, n_pos, k_folds)
        n_val = np.arange(f, n_neg, k_folds)
        p_tr = np.setdiff1d(np.arange(n_pos), p_val)
        n_tr = np.setdiff1d(np.arange(n_neg), n_val)
        Xp, Xn = X_pos[p_tr], X_neg[n_tr]
        mu = np.vstack([Xp, Xn]).mean(0)
        sd = np.vstack([Xp, Xn]).std(0) + 1e-9
        Zp, Zn = (Xp - mu) / sd, (Xn - mu) / sd
        dmu = Zp.mean(0) - Zn.mean(0)
        cov = 0.5 * (np.cov(Zp, rowvar=False) + np.cov(Zn, rowvar=False))
        if cov.ndim == 0:
            cov = np.array([[float(cov)]])
        w = np.linalg.solve(cov + ridge * np.eye(len(dmu)), dmu)
        pos_scores[p_val] = ((X_pos[p_val] - mu) / sd) @ w
        neg_scores[n_val] = ((X_neg[n_val] - mu) / sd) @ w
    Xall = np.vstack([X_pos, X_neg])
    mu = Xall.mean(0)
    sd = Xall.std(0) + 1e-9
    Zp, Zn = (X_pos - mu) / sd, (X_neg - mu) / sd
    dmu = Zp.mean(0) - Zn.mean(0)
    cov = 0.5 * (np.cov(Zp, rowvar=False) + np.cov(Zn, rowvar=False))
    w_full = np.linalg.solve(cov + ridge * np.eye(len(dmu)), dmu)
    return pos_scores, neg_scores, (mu, sd, w_full)


def orient_and_eval(pos: np.ndarray, neg: np.ndarray) -> dict:
    """Evaluate fixed-direction ROC (do NOT flip signs for test; also report best-side orientation)."""
    r = L.roc_auc_tpr(pos, neg)
    if r["auc"] < 0.5:
        r_rev = L.roc_auc_tpr(-pos, -neg)
        r["note"] = "auc<0.5_under_nominal_direction"
        r["reversed_auc"] = r_rev["auc"]
        r["reversed_tpr_at_5pct_fpr"] = r_rev["tpr_at_5pct_fpr"]
    return r


def run_comparison(name: str, m3l_feats: list[dict], coin_feats: list[dict], n_runes: int, use_matched_ren: bool):
    pos_P = np.array([f["pair_counts"] for f in m3l_feats], dtype=np.float64)
    neg_P = np.array([f["pair_counts"] for f in coin_feats], dtype=np.float64)
    pos_D = np.array([f["D"] for f in m3l_feats], dtype=np.float64)
    neg_D = np.array([f["D"] for f in coin_feats], dtype=np.float64)

    s1_pos, s1_neg, w_s1, g_m, g_c = cv_shortlag_scores(pos_P, pos_D, neg_P, neg_D, n_runes)
    ren_key = "S2_gap_renewal_llr_matched" if use_matched_ren else "S2_gap_renewal_llr"

    stat_names = [
        "S1_shortlag_pair_llr",
        "S2_gap_renewal_llr",
        "S3_wordpos_joint",
        "S4_sep_dist",
        "S5_dw_count",
        "S6_gap_fft_power",
        "S7_runlength_fano",
        "S8_k_order_spacing",
        "S9_markov_renewal_llr",
    ]
    pos_map = {
        "S1_shortlag_pair_llr": s1_pos,
        "S2_gap_renewal_llr": np.array([f[ren_key] for f in m3l_feats]),
        "S3_wordpos_joint": np.array([f["S3_wordpos_joint"] for f in m3l_feats]),
        "S4_sep_dist": np.array([f["S4_sep_dist"] for f in m3l_feats]),
        "S5_dw_count": np.array([f["S5_dw_count"] for f in m3l_feats]),
        "S6_gap_fft_power": np.array([f["S6_gap_fft_power"] for f in m3l_feats]),
        "S7_runlength_fano": np.array([f["S7_runlength_fano"] for f in m3l_feats]),
        "S8_k_order_spacing": np.array([f["S8_k_order_spacing"] for f in m3l_feats]),
        "S9_markov_renewal_llr": np.array([f["S9_markov_renewal_llr"] for f in m3l_feats]),
    }
    neg_map = {
        "S1_shortlag_pair_llr": s1_neg,
        "S2_gap_renewal_llr": np.array([f[ren_key] for f in coin_feats]),
        "S3_wordpos_joint": np.array([f["S3_wordpos_joint"] for f in coin_feats]),
        "S4_sep_dist": np.array([f["S4_sep_dist"] for f in coin_feats]),
        "S5_dw_count": np.array([f["S5_dw_count"] for f in coin_feats]),
        "S6_gap_fft_power": np.array([f["S6_gap_fft_power"] for f in coin_feats]),
        "S7_runlength_fano": np.array([f["S7_runlength_fano"] for f in coin_feats]),
        "S8_k_order_spacing": np.array([f["S8_k_order_spacing"] for f in coin_feats]),
        "S9_markov_renewal_llr": np.array([f["S9_markov_renewal_llr"] for f in coin_feats]),
    }

    # S10: 5-fold CV Fisher LDA over non-D spacing features
    feat_keys_nd = ["S1_shortlag_pair_llr", "S2_gap_renewal_llr", "S6_gap_fft_power",
                    "S7_runlength_fano", "S8_k_order_spacing", "S9_markov_renewal_llr"]
    X_pos = np.column_stack([pos_map[k] for k in feat_keys_nd])
    X_neg = np.column_stack([neg_map[k] for k in feat_keys_nd])
    s10_pos, s10_neg, lda_params = cv_lda_scores(X_pos, X_neg)
    pos_map["S10_composite_llr"] = s10_pos
    neg_map["S10_composite_llr"] = s10_neg
    stat_names.append("S10_composite_llr")

    out = {}
    for sn in stat_names:
        out[sn] = orient_and_eval(pos_map[sn], neg_map[sn])
    return out, {
        "g_M3L": [round(float(x), 4) for x in g_m],
        "g_coin": [round(float(x), 4) for x in g_c],
        "w_s1": [round(float(x), 4) for x in w_s1],
        "m3l_D_mean": round(float(pos_D.mean()), 3),
        "m3l_D_sd": round(float(pos_D.std()), 3),
        "coin_D_mean": round(float(neg_D.mean()), 3),
        "coin_D_sd": round(float(neg_D.std()), 3),
        "lda_mu": [round(float(x), 5) for x in lda_params[0]],
        "lda_sd": [round(float(x), 5) for x in lda_params[1]],
        "lda_w": [round(float(x), 5) for x in lda_params[2]],
    }


def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    lp2 = L.load_lp2()
    ct = lp2["ct"]
    n_runes = len(ct)
    assert n_runes == L.LP2_N and lp2["n_words"] == L.LP2_W
    assert lp2["stream_sha256"] == L.LP2_STREAM_SHA256
    d_lp2 = L.doublets(ct)
    assert len(d_lp2) == L.LP2_D

    # gpos 9877 sensitivity
    ct_no9877 = np.delete(ct, 9877)
    d_no9877 = L.doublets(ct_no9877)
    lens_no9877 = lp2["lens"].copy()
    starts_lp2 = np.concatenate([[0], np.cumsum(lp2["lens"])[:-1]])
    w_9877 = int(np.searchsorted(starts_lp2, 9877, side="right") - 1)
    lens_no9877[w_9877] -= 1
    if lens_no9877[w_9877] <= 0:
        lens_no9877 = np.delete(lens_no9877, w_9877)

    results = {
        "lane": "S1-statzoo",
        "round": 52,
        "seed": SEED,
        "n_runes": n_runes,
        "n_plants_per_class": N_PLANTS,
        "n_ctrl_per_class": N_CTRL,
        "pinned_coin": {"supp": L.PINNED_SUPP, "p0": L.PINNED_P0},
        "rate_matched_coin": {"supp": L.MATCHED_SUPP, "p0": L.MATCHED_P0},
        "lp2": {
            "n_runes": n_runes,
            "n_words": lp2["n_words"],
            "D": int(len(d_lp2)),
            "stream_sha256": lp2["stream_sha256"],
            "gpos_9877_rune_idx": int(ct[9877]),
            "gpos_9877_neighbors": [int(ct[9876]), int(ct[9877]), int(ct[9878])],
            "gpos_9877_excluded_D": int(len(d_no9877)),
            "gpos_9877_excluded_n_runes": int(len(ct_no9877)),
            "gpos_9877_word_idx": w_9877,
        },
        "corpora": {},
        "comparisons": {},
        "statistics": {},
        "positive_controls": {},
    }

    en_extra = {}
    for reg in REGISTERS:
        all_lens, meta = L.load_register_word_lengths(reg)
        pmf_l = L.word_len_pmf(all_lens, l_max=24)
        f_gap, surv_gap, eq_init = L.compute_gap_pmf(pmf_l, q=1.0 / L.N, max_gap=2000)
        mean_wl = float(all_lens.mean())
        results["corpora"][reg] = {
            "files": meta,
            "total_words": int(len(all_lens)),
            "mean_word_len": round(mean_wl, 4),
            "expected_W_at_12956": round(n_runes / mean_wl, 2),
            "expected_D_m3l": round((n_runes / mean_wl - 1) / L.N, 2),
            "p_len_1": round(float(pmf_l[0]), 5),
            "p_len_2": round(float(pmf_l[1]), 5),
            "p_len_3": round(float(pmf_l[2]), 5),
        }

        # Sample M3L, pinned coin, and rate-matched coin plants
        m3l_feats_pin, m3l_feats_mat = [], []
        coin_pin_feats, coin_mat_feats = [], []
        for _ in range(N_PLANTS):
            wl = L.sample_window_lens(all_lens, n_runes, rng)
            printed_wl = rng.permutation(wl)
            d_m3l = L.gen_m3l_doublets(wl, n_runes, rng, r_reset=1.0)
            m3l_feats_pin.append(extract_raw_features(d_m3l, printed_wl, n_runes, f_gap, surv_gap, eq_init, L.PINNED_P0))
            m3l_feats_mat.append(extract_raw_features(d_m3l, printed_wl, n_runes, f_gap, surv_gap, eq_init, L.MATCHED_P0))

            d_cp = L.gen_coin_doublets(n_runes, L.PINNED_P0, rng)
            coin_pin_feats.append(extract_raw_features(d_cp, printed_wl, n_runes, f_gap, surv_gap, eq_init, L.PINNED_P0))

            d_cm = L.gen_coin_doublets(n_runes, L.MATCHED_P0, rng)
            coin_mat_feats.append(extract_raw_features(d_cm, printed_wl, n_runes, f_gap, surv_gap, eq_init, L.MATCHED_P0))

        comp_pin, diag_pin = run_comparison(f"{reg}_vs_pinned", m3l_feats_pin, coin_pin_feats, n_runes, use_matched_ren=False)
        comp_mat, diag_mat = run_comparison(f"{reg}_vs_matched", m3l_feats_mat, coin_mat_feats, n_runes, use_matched_ren=True)

        # Also score LP2 under this register's renewal law
        lp2_f = extract_raw_features(d_lp2, lp2["lens"], n_runes, f_gap, surv_gap, eq_init, L.PINNED_P0)
        lp2_f_no = extract_raw_features(d_no9877, lens_no9877, len(ct_no9877), f_gap, surv_gap, eq_init, L.PINNED_P0)
        lp2_scores = {
            "S1_shortlag_pair_llr": round(float(lp2_f["pair_counts"] @ np.array(diag_mat["w_s1"])), 4),
            "S2_gap_renewal_llr_pinned": round(float(lp2_f["S2_gap_renewal_llr"]), 4),
            "S2_gap_renewal_llr_matched": round(float(lp2_f["S2_gap_renewal_llr_matched"]), 4),
            "S3_wordpos_joint": round(float(lp2_f["S3_wordpos_joint"]), 4),
            "S4_sep_dist": round(float(lp2_f["S4_sep_dist"]), 4),
            "S5_dw_count_pinned": round(float(lp2_f["S5_dw_count"]), 4),
            "S6_gap_fft_power": round(float(lp2_f["S6_gap_fft_power"]), 4),
            "S7_runlength_fano": round(float(lp2_f["S7_runlength_fano"]), 4),
            "S7_t7_ac1": round(float(lp2_f["S7_t7_ac1"]), 4),
            "S8_k_order_spacing": round(float(lp2_f["S8_k_order_spacing"]), 4),
            "S9_markov_renewal_llr": round(float(lp2_f["S9_markov_renewal_llr"]), 4),
            "gpos_9877_excl_S2_matched": round(float(lp2_f_no["S2_gap_renewal_llr_matched"]), 4),
            "gpos_9877_excl_delta_S2": round(float(lp2_f_no["S2_gap_renewal_llr_matched"] - lp2_f["S2_gap_renewal_llr_matched"]), 5),
        }

        results["comparisons"][reg] = {
            "vs_pinned_coin_0813": {"metrics": comp_pin, "diagnostics": diag_pin},
            "vs_rate_matched_coin": {"metrics": comp_mat, "diagnostics": diag_mat},
            "lp2_scores": lp2_scores,
        }
        print(f"[{reg}] vs_pinned S2={comp_pin['S2_gap_renewal_llr']['tpr_at_5pct_fpr']:.3f} "
              f"S5={comp_pin['S5_dw_count']['tpr_at_5pct_fpr']:.3f} "
              f"S10={comp_pin['S10_composite_llr']['tpr_at_5pct_fpr']:.3f} | "
              f"vs_matched S1={comp_mat['S1_shortlag_pair_llr']['tpr_at_5pct_fpr']:.3f} "
              f"S2={comp_mat['S2_gap_renewal_llr']['tpr_at_5pct_fpr']:.3f} "
              f"S10={comp_mat['S10_composite_llr']['tpr_at_5pct_fpr']:.3f}", flush=True)

        if reg == "english":
            en_extra = (comp_pin, comp_mat, lp2_scores)

    # Top-level summary statistics table (>= 8 entries; exact 10 statistics)
    comp_pin_en, comp_mat_en, lp2_en = en_extra
    primary_5 = [
        "S1_shortlag_pair_llr",
        "S2_gap_renewal_llr",
        "S3_wordpos_joint",
        "S4_sep_dist",
        "S5_dw_count",
    ]
    all_10 = primary_5 + [
        "S6_gap_fft_power",
        "S7_runlength_fano",
        "S8_k_order_spacing",
        "S9_markov_renewal_llr",
        "S10_composite_llr",
    ]
    for sn in all_10:
        results["statistics"][sn] = {
            "primary_q5": sn in primary_5,
            "english_vs_rate_matched": comp_mat_en[sn],
            "english_vs_pinned_0813": comp_pin_en[sn],
            "latin_vs_rate_matched": results["comparisons"]["latin"]["vs_rate_matched_coin"]["metrics"][sn],
            "old_english_vs_rate_matched": results["comparisons"]["old_english"]["vs_rate_matched_coin"]["metrics"][sn],
        }

    # Positive controls: periodic word length L=5 (exact renewal law -> should be near-1.0 power!)
    pmf_p5 = np.zeros(24, dtype=np.float64)
    pmf_p5[4] = 1.0  # L = 5 deterministic
    f_p5_q1, s_p5_q1, eq_p5_q1 = L.compute_gap_pmf(pmf_p5, q=1.0 / L.N, max_gap=2000)
    f_p5_q5, s_p5_q5, eq_p5_q5 = L.compute_gap_pmf(pmf_p5, q=0.5, max_gap=2000)

    pos_q1_ren, neg_q1_ren = [], []
    pos_q1_fft, neg_q1_fft = [], []
    pos_q5_ren, neg_q5_ren = [], []
    pos_q5_fft, neg_q5_fft = [], []
    for _ in range(N_CTRL):
        dp1 = L.gen_periodic_doublets(n_runes, 5, 1.0 / L.N, rng)
        dc1 = L.gen_coin_doublets(n_runes, 1.0 / (5.0 * L.N), rng)
        pos_q1_ren.append(L.log_renewal_lik(dp1, n_runes, f_p5_q1, s_p5_q1, eq_p5_q1) - L.log_coin_lik(dp1, n_runes, 1.0 / (5.0 * L.N)))
        neg_q1_ren.append(L.log_renewal_lik(dc1, n_runes, f_p5_q1, s_p5_q1, eq_p5_q1) - L.log_coin_lik(dc1, n_runes, 1.0 / (5.0 * L.N)))
        pos_q1_fft.append(_gap_fft_single_freq_power(dp1, n_runes, 5.0))
        neg_q1_fft.append(_gap_fft_single_freq_power(dc1, n_runes, 5.0))

        dp5 = L.gen_periodic_doublets(n_runes, 5, 0.5, rng)
        dc5 = L.gen_coin_doublets(n_runes, 0.5 / 5.0, rng)
        pos_q5_ren.append(L.log_renewal_lik(dp5, n_runes, f_p5_q5, s_p5_q5, eq_p5_q5) - L.log_coin_lik(dp5, n_runes, 0.5 / 5.0))
        neg_q5_ren.append(L.log_renewal_lik(dc5, n_runes, f_p5_q5, s_p5_q5, eq_p5_q5) - L.log_coin_lik(dc5, n_runes, 0.5 / 5.0))
        pos_q5_fft.append(_gap_fft_single_freq_power(dp5, n_runes, 5.0))
        neg_q5_fft.append(_gap_fft_single_freq_power(dc5, n_runes, 5.0))

    ctrl_q1_ren = L.roc_auc_tpr(pos_q1_ren, neg_q1_ren)
    ctrl_q1_fft = L.roc_auc_tpr(pos_q1_fft, neg_q1_fft)
    ctrl_q5_ren = L.roc_auc_tpr(pos_q5_ren, neg_q5_ren)
    ctrl_q5_fft = L.roc_auc_tpr(pos_q5_fft, neg_q5_fft)
    ctrl_passed = (ctrl_q1_ren["tpr_at_5pct_fpr"] >= 0.95) and (ctrl_q5_fft["tpr_at_5pct_fpr"] >= 0.95)

    results["positive_controls"] = {
        "passed": bool(ctrl_passed),
        "periodic_L5_q1over29_renewal_llr": ctrl_q1_ren,
        "periodic_L5_q1over29_fft_p5": ctrl_q1_fft,
        "periodic_L5_q05_renewal_llr": ctrl_q5_ren,
        "periodic_L5_q05_fft_p5": ctrl_q5_fft,
    }

    # Q5 kill evaluation
    best_p5_mat = max(primary_5, key=lambda k: comp_mat_en[k]["tpr_at_5pct_fpr"])
    best_p5_pin = max(primary_5, key=lambda k: comp_pin_en[k]["tpr_at_5pct_fpr"])
    best_all_mat = max(all_10, key=lambda k: comp_mat_en[k]["tpr_at_5pct_fpr"])
    best_all_pin = max(all_10, key=lambda k: comp_pin_en[k]["tpr_at_5pct_fpr"])
    results["q5_kill_check"] = {
        "best_primary5_en_rate_matched": best_p5_mat,
        "best_primary5_en_rate_matched_tpr": comp_mat_en[best_p5_mat]["tpr_at_5pct_fpr"],
        "best_primary5_en_rate_matched_auc": comp_mat_en[best_p5_mat]["auc"],
        "q5_triggered_rate_matched_lt_030": bool(comp_mat_en[best_p5_mat]["tpr_at_5pct_fpr"] < 0.30),
        "best_primary5_en_pinned_0813": best_p5_pin,
        "best_primary5_en_pinned_0813_tpr": comp_pin_en[best_p5_pin]["tpr_at_5pct_fpr"],
        "best_all10_en_rate_matched": best_all_mat,
        "best_all10_en_rate_matched_tpr": comp_mat_en[best_all_mat]["tpr_at_5pct_fpr"],
        "best_all10_en_pinned_0813": best_all_pin,
        "best_all10_en_pinned_0813_tpr": comp_pin_en[best_all_pin]["tpr_at_5pct_fpr"],
        "bar_080_cleared_rate_matched": bool(comp_mat_en[best_all_mat]["tpr_at_5pct_fpr"] >= 0.80),
        "bar_080_cleared_pinned_0813": bool(comp_pin_en[best_all_pin]["tpr_at_5pct_fpr"] >= 0.80),
    }
    results["elapsed_sec"] = round(time.time() - t0, 2)

    out_path = os.path.join(HERE, "results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Positive controls passed={ctrl_passed} "
          f"q1_ren={ctrl_q1_ren['tpr_at_5pct_fpr']:.3f} q5_fft={ctrl_q5_fft['tpr_at_5pct_fpr']:.3f}")
    print(f"Q5 best primary5 (EN rate-matched): {best_p5_mat} "
          f"TPR={comp_mat_en[best_p5_mat]['tpr_at_5pct_fpr']:.3f} AUC={comp_mat_en[best_p5_mat]['auc']:.3f}")
    print(f"Best all10 (EN pinned 0.813): {best_all_pin} "
          f"TPR={comp_pin_en[best_all_pin]['tpr_at_5pct_fpr']:.3f} AUC={comp_pin_en[best_all_pin]['auc']:.3f}")
    print(f"Saved {out_path} in {results['elapsed_sec']}s")


if __name__ == "__main__":
    main()
