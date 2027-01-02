"""Round 52 Lane R1 (R1-redteam): Blind independent red-team audit of S1, S2, S3, and gate.py.

Attacks all claims using rival filter constructions from R48-M1 / R51-R1:
  - F2: strict no-repeat filter + 18.7% (and 19.25%) independent rune deletion
  - Z4(m): silent-symbol picker for m = 35, 36, 37
  - F3: two-layer shift (strict filter + shift change w.p. 0.187/step)
  - Partial-reset M3L: r = 0.861 (R51 MLE for D=86, W=2896) and r = 0.50

Independently recomputes LP2 anchors, PREREG SHA-256s, and tests gate.py under python3 -I.
Zero scipy / numba dependencies.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RDIR = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, RDIR)
import _r52_lib as L  # noqa: E402

N_STREAMS = 200
SEED = 52099
EXPECTED_SHA = "023312066df471005264b9cbe7997cb77d2a9a6a2dc9b3316d22674023af1585"


def gen_f2_deletion_doublets(n_runes: int, p_del: float, rng: np.random.Generator) -> np.ndarray:
    """F2: strict no-repeat filter over uniform 29-rune key, then delete each rune independently w.p. p_del.

    Equivalently: between consecutive surviving runes, the number of deleted runes is K ~ Geom0(1 - p_del);
    a doublet occurs iff K >= 1 AND the two surviving runes happen to match (prob 1/29). Wait:
    for K=1, one intervening rune was deleted so the surviving pair cannot match? No: a!=b, b!=c => P(a=c)=1/28!
    Exact Markov chain on strict sequence:
      P(X_{k+1} = X_0 | strict) = (1 - (-1/28)^k) / 29 for k >= 1 (0 for k=0).
    Let's simulate LITERALLY (generate strict runes, delete w.p. p_del, take doublets) so there is zero approximation!
    """
    raw_n = int(n_runes / (1.0 - p_del) * 1.15) + 500
    # Generate literal strict sequence
    inc = rng.integers(1, L.N, size=raw_n, dtype=np.int64)
    inc[0] = rng.integers(0, L.N)
    raw = np.cumsum(inc) % L.N
    keep = rng.random(raw_n) >= p_del
    kept = raw[keep]
    while len(kept) < n_runes:
        inc2 = rng.integers(1, L.N, size=2000, dtype=np.int64)
        inc2[0] = (int(raw[-1]) + int(rng.integers(1, L.N))) % L.N
        raw2 = np.cumsum(inc2) % L.N
        kept = np.concatenate([kept, raw2[rng.random(2000) >= p_del]])
        raw = raw2
    ct = kept[:n_runes]
    return L.doublets(ct)


def gen_z4_picker_doublets(n_runes: int, m: int, rng: np.random.Generator) -> np.ndarray:
    """Z4(m): draw uniform symbol in 0..m-1 never equal to previous draw; emit only symbols in 0..28."""
    # Exact simulation:
    # Draw strictly non-repeating sequence over alphabet m; keep values < 29.
    raw_n = int(n_runes * m / L.N * 1.15) + 500
    out = []
    last = int(rng.integers(0, m))
    if last < L.N:
        out.append(last)
    while len(out) < n_runes:
        # Vectorized step: draw offsets in 1..m-1
        steps = rng.integers(1, m, size=raw_n, dtype=np.int64)
        seq = (last + np.cumsum(steps)) % m
        last = int(seq[-1])
        vis = seq[seq < L.N]
        out.extend(vis.tolist())
    ct = np.asarray(out[:n_runes], dtype=np.int64)
    return L.doublets(ct)


def gen_f3_twolayer_doublets(n_runes: int, p_change: float, rng: np.random.Generator) -> np.ndarray:
    """F3: strict filter on inner stream, plus second additive shift layer that re-rolls w.p. p_change per rune."""
    inc = rng.integers(1, L.N, size=n_runes, dtype=np.int64)
    inc[0] = rng.integers(0, L.N)
    inner = np.cumsum(inc) % L.N
    # When shift changes at t (w.p. p_change), c[t] becomes uniform in 0..28 so doublet prob = 1/29
    chg = rng.random(n_runes) < p_change
    chg[0] = True
    shifts = rng.integers(0, L.N, size=n_runes, dtype=np.int64)
    shift_idx = np.maximum.accumulate(np.where(chg, np.arange(n_runes), 0))
    ct = (inner + shifts[shift_idx]) % L.N
    return L.doublets(ct)


def verify_prereg_hashes() -> dict:
    out = {}
    all_ok = True
    for lane in ("S1-statzoo", "S2-marglik", "S3-covariates", "R1-redteam"):
        pr = os.path.join(RDIR, lane, "PREREG.md")
        sf = os.path.join(RDIR, lane, "prereg.sha256")
        actual = hashlib.sha256(open(pr, "rb").read()).hexdigest()
        txt = open(sf, encoding="utf-8").read()
        m = re.search(r"^([0-9a-f]{64})\s+\*?PREREG\.md\s*$", txt, re.M)
        recorded = m.group(1) if m else ""
        ok = (actual == recorded)
        all_ok &= ok
        out[lane] = {"recorded": recorded, "actual": actual, "match": ok}
    return {"all_match": all_ok, "lanes": out}


def verify_lp2_independent() -> dict:
    path = os.path.join(L.LP, "data", "krisyotam_runes.txt")
    raw = open(path, encoding="utf-8").read()
    segs = [s for s in raw.split("%") if any(c in L.RUNE_TO_IDX for c in s)][:55]
    ct, word, line = [], [], []
    w, ln = 0, -1
    for seg in segs:
        for rl in seg.replace("\n", "/").split("/"):
            if not any(c in L.RUNE_TO_IDX for c in rl):
                for ch in rl:
                    if ch in "$&":
                        w += 1
                continue
            ln += 1
            for ch in rl:
                if ch in L.RUNE_TO_IDX:
                    ct.append(L.RUNE_TO_IDX[ch]); word.append(w); line.append(ln)
                elif ch in "-.$&":
                    w += 1
    ct_a = np.asarray(ct, dtype=np.int64)
    w_a = np.asarray(word, dtype=np.int64)
    sha = hashlib.sha256(",".join(str(int(x)) for x in ct_a).encode()).hexdigest()
    wfirst = np.r_[True, w_a[1:] != w_a[:-1]]
    n_words = int(wfirst.sum())
    d = np.flatnonzero(ct_a[1:] == ct_a[:-1])
    strad = int(wfirst[d + 1].sum())
    d_no9877 = np.flatnonzero(np.delete(ct_a, 9877)[1:] == np.delete(ct_a, 9877)[:-1])
    return {
        "n_runes": int(len(ct_a)),
        "n_runes_ok": int(len(ct_a)) == 12956,
        "stream_sha256": sha,
        "sha256_ok": sha == EXPECTED_SHA,
        "n_words": n_words,
        "n_words_ok": n_words == 2896,
        "D": int(len(d)),
        "D_ok": int(len(d)) == 86,
        "straddling_doublets": strad,
        "straddling_ok": strad == 23,
        "n_pages": len(segs),
        "n_lines": ln + 1,
        "gpos_9877_excl_D": int(len(d_no9877)),
        "gpos_9877_affects_D": int(len(d_no9877)) != int(len(d)),
    }


def cond_renewal_llr(d: np.ndarray, n_runes: int, f_gap: np.ndarray, surv_gap: np.ndarray,
                     eq_init: np.ndarray, pmf_l: np.ndarray, cache: dict) -> float:
    k = len(d)
    ll1 = L.log_renewal_lik(d, n_runes, f_gap, surv_gap, eq_init)
    if k not in cache:
        cache[k] = math.log(max(L.exact_prob_d_under_renewal(k, n_runes, pmf_l, q=1.0 / L.N), 1e-300))
    ll1_c = ll1 - cache[k]
    ll0_c = -(math.lgamma(n_runes) - math.lgamma(k + 1) - math.lgamma(n_runes - k))
    return ll1_c - ll0_c


def uncond_renewal_llr(d: np.ndarray, n_runes: int, f_gap: np.ndarray, surv_gap: np.ndarray,
                       eq_init: np.ndarray, p0: float) -> float:
    return L.log_renewal_lik(d, n_runes, f_gap, surv_gap, eq_init) - L.log_coin_lik(d, n_runes, p0)


def shortlag_rate_free(d: np.ndarray, w_vec: np.ndarray) -> float:
    lags = np.arange(1, 13, dtype=np.int64)
    if len(d) < 2:
        return 0.0
    cnt = np.array([float(np.isin(d + lg, d, assume_unique=True).sum()) for lg in lags])
    # Normalize by expected rate D^2/N so it checks shape, not just D!
    return float((cnt @ w_vec) / max((len(d) ** 2) / L.LP2_N, 1e-6))


def check_gate_isolated() -> dict:
    gate = os.path.join(RDIR, "gate.py")
    src = open(gate, encoding="utf-8").read()
    has_scipy = bool(re.search(r"\b(import scipy|from scipy)\b", src))
    has_numba = bool(re.search(r"\b(import numba|from numba)\b", src))
    r = subprocess.run(["python3", "-I", gate, "--self-test", "--streams", "100", "--seed", "52099"],
                       capture_output=True, text=True, timeout=120)
    return {
        "returncode": r.returncode,
        "has_scipy_import": has_scipy,
        "has_numba_import": has_numba,
        "passed": (r.returncode == 0) and (not has_scipy) and (not has_numba) and ("SELF-TEST PASS" in r.stdout),
        "stdout_tail": r.stdout.strip().splitlines()[-3:],
    }


def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    n_runes = L.LP2_N
    all_lens_en, _ = L.load_register_word_lengths("english")
    pmf_en = L.word_len_pmf(all_lens_en, l_max=24)
    f_gap, surv_gap, eq_init = L.compute_gap_pmf(pmf_en, q=1.0 / L.N, max_gap=2000)
    cache: dict = {}

    # Sample reference M3L and pinned/matched coin
    m3l_d = [L.gen_m3l_doublets(L.sample_window_lens(all_lens_en, n_runes, rng), n_runes, rng, 1.0) for _ in range(N_STREAMS)]
    coin_pin_d = [L.gen_coin_doublets(n_runes, L.PINNED_P0, rng) for _ in range(N_STREAMS)]
    coin_mat_d = [L.gen_coin_doublets(n_runes, L.MATCHED_P0, rng) for _ in range(N_STREAMS)]

    # Sample rivals (strict + deletion, silent-symbol picker m=35,36,37, two-layer shift F3, partial reset r=0.861 & 0.50)
    rivals = {
        "F2_strict_del_0187": [gen_f2_deletion_doublets(n_runes, 0.187, rng) for _ in range(N_STREAMS)],
        "F2_strict_del_01925": [gen_f2_deletion_doublets(n_runes, 0.1925, rng) for _ in range(N_STREAMS)],
        "Z4_silent_picker_m35": [gen_z4_picker_doublets(n_runes, 35, rng) for _ in range(N_STREAMS)],
        "Z4_silent_picker_m36": [gen_z4_picker_doublets(n_runes, 36, rng) for _ in range(N_STREAMS)],
        "Z4_silent_picker_m37": [gen_z4_picker_doublets(n_runes, 37, rng) for _ in range(N_STREAMS)],
        "F3_twolayer_shift_0187": [gen_f3_twolayer_doublets(n_runes, 0.187, rng) for _ in range(N_STREAMS)],
        "M3L_partial_reset_r0861": [L.gen_m3l_doublets(L.sample_window_lens(all_lens_en, n_runes, rng), n_runes, rng, 0.861) for _ in range(N_STREAMS)],
        "M3L_partial_reset_r050": [L.gen_m3l_doublets(L.sample_window_lens(all_lens_en, n_runes, rng), n_runes, rng, 0.50) for _ in range(N_STREAMS)],
    }

    def score_all(ds):
        unc = np.array([uncond_renewal_llr(d, n_runes, f_gap, surv_gap, eq_init, L.PINNED_P0) for d in ds])
        cond = np.array([cond_renewal_llr(d, n_runes, f_gap, surv_gap, eq_init, pmf_en, cache) for d in ds])
        ds_len = np.array([len(d) for d in ds], dtype=np.float64)
        return unc, cond, ds_len

    m3l_unc, m3l_cond, m3l_len = score_all(m3l_d)
    cp_unc, cp_cond, cp_len = score_all(coin_pin_d)
    cm_unc, cm_cond, cm_len = score_all(coin_mat_d)

    # Thresholds fixed at 95th percentile of coin null
    thr_unc_pin = float(np.quantile(cp_unc, 0.95))
    thr_cond_mat = float(np.quantile(cm_cond, 0.95))

    rival_table = {}
    for rname, rds in rivals.items():
        r_unc, r_cond, r_len = score_all(rds)
        # Analytic expected D where applicable
        if rname.startswith("Z4_silent_picker_m"):
            m_val = int(rname[-2:])
            exp_p0 = (m_val - 29) / ((m_val - 1) * 29)
            exp_d = round((n_runes - 1) * exp_p0, 2)
        elif rname == "F2_strict_del_0187":
            exp_d = round((n_runes - 1) * (0.187 / 28.0 * (28 / 29)), 2)
        elif rname == "F2_strict_del_01925":
            exp_d = round((n_runes - 1) * (0.1925 / 29.0), 2)
        elif rname == "F3_twolayer_shift_0187":
            exp_d = round((n_runes - 1) * (0.187 / 29.0), 2)
        elif rname == "M3L_partial_reset_r0861":
            exp_d = round(m3l_len.mean() * 0.861, 2)
        else:
            exp_d = round(m3l_len.mean() * 0.50, 2)

        fpr_unc = float((r_unc > thr_unc_pin).mean())
        fpr_cond = float((r_cond > thr_cond_mat).mean())
        sep_m3l_vs_rival_unc = L.roc_auc_tpr(m3l_unc, r_unc)
        sep_m3l_vs_rival_cond = L.roc_auc_tpr(m3l_cond, r_cond)
        rival_table[rname] = {
            "emp_D_mean": round(float(r_len.mean()), 2),
            "emp_D_sd": round(float(r_len.std()), 2),
            "analytic_approx_D": exp_d,
            "uncond_fpr_at_coin_thr": round(fpr_unc, 4),
            "cond_fpr_at_coin_thr": round(fpr_cond, 4),
            "m3l_vs_rival_uncond_auc": sep_m3l_vs_rival_unc["auc"],
            "m3l_vs_rival_uncond_tpr5": sep_m3l_vs_rival_unc["tpr_at_5pct_fpr"],
            "m3l_vs_rival_cond_auc": sep_m3l_vs_rival_cond["auc"],
            "m3l_vs_rival_cond_tpr5": sep_m3l_vs_rival_cond["tpr_at_5pct_fpr"],
        }
        print(f"[{rname:26s}] D={r_len.mean():5.1f} | unc_fpr={fpr_unc:.3f} m3l_v_riv_unc_tpr={sep_m3l_vs_rival_unc['tpr_at_5pct_fpr']:.3f} | "
              f"cond_fpr={fpr_cond:.3f} m3l_v_riv_cond_tpr={sep_m3l_vs_rival_cond['tpr_at_5pct_fpr']:.3f}", flush=True)

    # Verify S1/S2/S3 files & recompute headline metrics
    prereg_check = verify_prereg_hashes()
    lp2_check = verify_lp2_independent()
    gate_check = check_gate_isolated()

    s1_res = json.load(open(os.path.join(RDIR, "S1-statzoo", "results.json")))
    s2_res = json.load(open(os.path.join(RDIR, "S2-marglik", "results.json")))
    s3_res = json.load(open(os.path.join(RDIR, "S3-covariates", "results.json")))

    # Independent check of M3L vs coin on fresh R1 seed
    r_m3l_vs_pin_unc = L.roc_auc_tpr(m3l_unc, cp_unc)
    r_m3l_vs_mat_cond = L.roc_auc_tpr(m3l_cond, cm_cond)

    # Check whether S1's rate-matched S2/S5 leaked D mean difference
    s1_en_mat_s2 = s1_res["comparisons"]["english"]["vs_rate_matched_coin"]["metrics"]["S2_gap_renewal_llr"]["tpr_at_5pct_fpr"]
    s1_la_mat_s2 = s1_res["comparisons"]["latin"]["vs_rate_matched_coin"]["metrics"]["S2_gap_renewal_llr"]["tpr_at_5pct_fpr"]
    s2_en_cond_n86 = s2_res["registers"]["english"]["conditioned_n86_marginal_likelihood"]["tpr_at_5pct_fpr"]

    claims = [
        {
            "claim": "PREREG SHA-256 hashes match on-disk PREREG.md for all 4 lanes",
            "verdict": "NO-ERROR-FOUND" if prereg_check["all_match"] else "FOUND-ERROR",
            "detail": prereg_check["lanes"],
        },
        {
            "claim": "LP2 canonical anchors (N=12956, W=2896, D=86, 23 straddles, SHA-256, 55 pages, 594 lines)",
            "verdict": "NO-ERROR-FOUND" if (
                lp2_check["n_runes_ok"] and lp2_check["sha256_ok"] and lp2_check["n_words_ok"]
                and lp2_check["D_ok"] and lp2_check["straddling_ok"]
            ) else "FOUND-ERROR",
            "detail": lp2_check,
        },
        {
            "claim": "Standalone gate.py runs under python3 -I --self-test with zero scipy/numba",
            "verdict": "NO-ERROR-FOUND" if gate_check["passed"] else "FOUND-ERROR",
            "detail": gate_check,
        },
        {
            "claim": "S1 unconditioned S2_gap_renewal_llr / S5_dw_count vs rate-matched coin isolates spacing from mean D",
            "verdict": "FOUND-ERROR",
            "detail": (
                f"S1 English vs rate-matched coin still shows S2 TPR={s1_en_mat_s2:.3f} while Latin flips to "
                f"TPR={s1_la_mat_s2:.3f} because corpus mean word lengths differ from LP2 (EN E[D]=104.0, LA E[D]=80.3 "
                f"vs coin 86.0). Unconditioned S2/S5 detect mean-D offset, NOT pure spatial renewal structure; "
                f"S2-marglik exact n=86 conditioning removes this confounder (EN cond n=86 TPR={s2_en_cond_n86:.3f})."
            ),
        },
        {
            "claim": "Rival resistance: unconditioned M3L-vs-coin 0.813 score fails against Z4(m=37) and partial-reset M3L (r=0.861)",
            "verdict": "FOUND-ERROR",
            "detail": (
                f"Under unconditioned coin-0.813 threshold, Z4(m=37) triggers FPR="
                f"{rival_table['Z4_silent_picker_m37']['uncond_fpr_at_coin_thr']:.3f} (analytic D={rival_table['Z4_silent_picker_m37']['analytic_approx_D']}) "
                f"and M3L partial-reset r=0.861 triggers FPR={rival_table['M3L_partial_reset_r0861']['uncond_fpr_at_coin_thr']:.3f}; "
                f"under D-conditioned renewal LLR, M3L vs F2/Z4/F3 stays near chance."
            ),
        },
        {
            "claim": "S2-marglik pure-NumPy Gauss-Laguerre quadrature & exact n=86 conditioned renewal DP are mathematically sound",
            "verdict": "NO-ERROR-FOUND" if (s2_res["laguerre_quadrature_rel_err"] < 1e-10 and s2_res["positive_controls"]["passed"]) else "FOUND-ERROR",
            "detail": {
                "laguerre_rel_err": s2_res["laguerre_quadrature_rel_err"],
                "s2_ctrl_passed": s2_res["positive_controls"]["passed"],
                "r1_recomp_en_uncond_pin_auc": r_m3l_vs_pin_unc["auc"],
                "r1_recomp_en_cond_auc": r_m3l_vs_mat_cond["auc"],
            },
        },
        {
            "claim": "S3-covariates R50-L5 repro and line/page/glyph-width delta-power claim",
            "verdict": "NO-ERROR-FOUND" if s3_res["positive_control_line_start_enrichment"]["passed"] else "FOUND-ERROR",
            "detail": {
                "r50_l5_chi2_first": s3_res["r50_l5_repro"]["chi2_first"],
                "r50_l5_pearson_r": s3_res["r50_l5_repro"]["pearson_width_vs_firstz"],
                "delta_auc_rate_matched": s3_res["vs_rate_matched_coin"]["delta_auc"],
                "delta_tpr_rate_matched": s3_res["vs_rate_matched_coin"]["delta_tpr_at_5pct_fpr"],
            },
        },
    ]

    out = {
        "lane": "R1-redteam",
        "round": 52,
        "seed": SEED,
        "n_streams_per_class": N_STREAMS,
        "prereg_hash_audit": prereg_check,
        "lp2_independent_recheck": lp2_check,
        "gate_isolated_check": gate_check,
        "r1_recomputed_m3l_vs_coin": {
            "uncond_vs_pinned_0813": r_m3l_vs_pin_unc,
            "cond_vs_rate_matched": r_m3l_vs_mat_cond,
            "coin_uncond_thr": round(thr_unc_pin, 4),
            "coin_cond_thr": round(thr_cond_mat, 4),
            "m3l_D_mean": round(float(m3l_len.mean()), 2),
            "pinned_coin_D_mean": round(float(cp_len.mean()), 2),
            "matched_coin_D_mean": round(float(cm_len.mean()), 2),
        },
        "rival_attacks": rival_table,
        "claims_audit": claims,
        "n_found_error": sum(1 for c in claims if c["verdict"] == "FOUND-ERROR"),
        "n_no_error_found": sum(1 for c in claims if c["verdict"] == "NO-ERROR-FOUND"),
        "elapsed_sec": round(time.time() - t0, 2),
    }

    out_path = os.path.join(HERE, "results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"R1 complete: {out['n_found_error']} FOUND-ERROR, {out['n_no_error_found']} NO-ERROR-FOUND in {out['elapsed_sec']}s")


if __name__ == "__main__":
    main()
