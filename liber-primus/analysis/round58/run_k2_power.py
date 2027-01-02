"""Round 58 Lane K2 — Construction x Register (panel-R51-14) power table generator.

Must-ship artefact: liber-primus/analysis/round58/K2-power-table/power_table.json

Measures recovery (mean LCS, fraction LCS >= 0.85) and detection power (pmax14 beating matched
wrong-key T=1, T=1e6, T=1e7 thresholds) across all 8 constructions x 14 registers at L = 240.
Strictly uses held-out corpora (testhalves-r36.npz for regs 0..11; disjoint held-out halves for
EN_LETTER and LA_LETTER). Applies Aiming Test Q5 (power < 0.60 -> dropped from K3, filed as ceiling).
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.dirname(LP)
for p in (HERE, os.path.join(ROOT, "challenges"), os.path.join(ROOT, "challenges", "examples"),
          os.path.join(LP, "src"), os.path.join(LP, "analysis", "round49")):
    if p not in sys.path:
        sys.path.insert(0, p)

import _heavy as H  # noqa: E402
import c9_rejection_loops as C9  # noqa: E402
import c11_alt_constructions as C11  # noqa: E402
import c17_retsam3301.v_interval as VI  # noqa: E402
import c17_retsam3301.v_prefix as VPF  # noqa: E402
import c17_retsam3301.v_product as VP  # noqa: E402
import c34_unified_decoder as U  # noqa: E402
import r58_data as D  # noqa: E402

L = 240
CONSTRUCTIONS = U.CONSTRUCTIONS
FAST_CONS = ("KEYSKIP", "V-NULL", "V-BACK", "V-PRODUCT", "V-PREFIX", "V-INTERVAL")
SLOW_CONS = ("V-DELETE", "V-SILENT")


def lcs_ratio(a: list[int], b: list[int]) -> float:
    if not a or not b:
        return 0.0
    m, n = len(a), len(b)
    dp = [0] * (n + 1)
    for x in a:
        prev = 0
        for j, y in enumerate(b, 1):
            cur = dp[j]
            if x == y:
                dp[j] = prev + 1
            elif dp[j - 1] > cur:
                dp[j] = dp[j - 1]
            prev = cur
    return dp[n] / max(m, n)


def make_plant(cons: str, src: np.ndarray, rng: random.Random, start: int | None = None):
    """Encrypt L=240 printed runes from src under construction `cons`."""
    ns = len(src)
    if cons == "V-SILENT":
        # Insert synthetic spaces every ~4.5 runes so V-SILENT (spaced alphabet) gets realistic spaces
        need = int(L * 1.45)
        st = start if start is not None else rng.randrange(0, ns - need)
        raw = [int(x) for x in src[st:st + need]]
        spaced = []
        i = 0
        while i < len(raw):
            wlen = rng.randint(2, 7)
            spaced.extend(raw[i:i + wlen])
            spaced.append(29)
            i += wlen
        C_, K_, P_full, _ = C11.enc_silent(spaced, rng)
        C_ = C_[:L]
        # Exact recoverable plaintext for the first L printed runes: count printed chars <= L
        P_rec = P_full[:min(len(P_full), L)]
        return C_, K_, P_rec, 36
    elif cons == "V-DELETE":
        need = int(L / (1.0 - 0.187) * 1.25)
        st = start if start is not None else rng.randrange(0, ns - need)
        P = [int(x) for x in src[st:st + need]]
        C_, K_, P_full, _ = C11.enc_delete(P, rng)
        return C_[:L], K_, P_full[:L], 29
    elif cons == "V-PREFIX":
        need = int(L * 1.15)
        st = start if start is not None else rng.randrange(0, ns - need)
        P = [int(x) for x in src[st:st + need]]
        d = VPF.encipher(P, rng.getrandbits(32))
        C_ = d["C"][:L]
        # Exact oracle decode with true key tells us which runes belong inside C_[:L]
        P_rec = VPF.oracle_decode(C_, d["K"], None)["plain_idx"]
        return C_, d["K"], P_rec, 29
    elif cons == "V-PRODUCT":
        st = start if start is not None else rng.randrange(0, ns - L)
        P = [int(x) for x in src[st:st + L]]
        d = VP.encipher(P, rng.getrandbits(32))
        return d["C"], d["K"], d["plain"], 29
    elif cons == "V-INTERVAL":
        st = start if start is not None else rng.randrange(0, ns - L)
        P = [int(x) for x in src[st:st + L]]
        d = VI.encipher(P, rng.getrandbits(32))
        return d["C"], d["K"], d["plain"], 29
    else:
        st = start if start is not None else rng.randrange(0, ns - L)
        P = [int(x) for x in src[st:st + L]]
        K = H.rand_key(rng, 6 * L)
        fn = {"KEYSKIP": C9.enc_keyskip, "V-NULL": C9.enc_null, "V-BACK": C9.enc_backstep}[cons]
        C_ = fn(P, K, H.EXACT_SUPP, rng)
        return C_, K, P, 29


def exp_bar(null_vals: list[float], T: float, q: float = 0.05) -> tuple[float, float, float]:
    """Exponential tail fit to top q fraction of null_vals -> (bar, t_q, beta)."""
    arr = np.sort(np.asarray(null_vals, dtype=np.float64))[::-1]
    k = max(10, int(round(q * len(arr))))
    t_q = float(arr[min(k, len(arr) - 1)])
    top = arr[:k]
    beta = float(max(0.15, (top - t_q).mean()))
    q_eff = k / len(arr)
    bar = t_q + beta * math.log(q_eff * T / 0.05)
    return float(bar), t_q, beta


def main():
    t0 = time.time()
    lm_all, regs, mu14, sd14, lm_src = U.load_panel14()
    print(f"Loaded panel14 ({len(regs)} regs) from {lm_src}", flush=True)

    # Load strictly held-out texts for all 14 registers
    th36 = np.load(os.path.join(LP, "data", "panels", "testhalves-r36.npz"), allow_pickle=False)
    th_let = D.heldout_letter_texts()
    sources = {}
    for r in regs:
        if r in th36:
            sources[r] = th36[r].astype(np.int16)
        else:
            sources[r] = th_let[r].astype(np.int16)
    ct, _, _ = D.lp2_starts()

    # Load optional beam-width override for K3 parity check
    bw_fast = int(os.environ.get("R58_BW_FAST", "16"))
    bw_slow = int(os.environ.get("R58_BW_SLOW", "64"))
    n_fast = int(os.environ.get("R58_N_FAST", "20"))
    n_slow = int(os.environ.get("R58_N_SLOW", "8"))
    n_null_fast = int(os.environ.get("R58_NULL_FAST", "200"))
    n_null_slow = int(os.environ.get("R58_NULL_SLOW", "40"))

    out = {
        "round": 58,
        "challenge": "C34",
        "panel": "panel-R51-14",
        "panel_source": lm_src,
        "L": L,
        "registers": regs,
        "excluded": {"V-TWOLAYER": "non-identifiable per C13 / ARMADA-ROADMAP"},
        "config": {"bw_fast": bw_fast, "bw_slow": bw_slow, "n_fast": n_fast, "n_slow": n_slow,
                   "n_null_fast": n_null_fast, "n_null_slow": n_null_slow},
        "constructions": {},
        "qualifies_for_k3": [],
        "ceilings_dropped": [],
    }

    for cons in CONSTRUCTIONS:
        tc0 = time.time()
        is_slow = cons in SLOW_CONS
        n_pl = n_slow if is_slow else n_fast
        n_nu = n_null_slow if is_slow else n_null_fast
        bw = (bw_slow if is_slow else (400 if cons == "KEYSKIP" else bw_fast))
        mod = 36 if cons == "V-SILENT" else 29

        # 1. Wrong-key matched null on real LP2 windows
        rng_n = random.Random(f"R58-K2-null|{cons}")
        null_pmax = []
        for _ in range(n_nu):
            st = rng_n.randrange(0, len(ct) - L)
            cw = [int(x) for x in ct[st:st + L]]
            wk = [rng_n.randrange(mod) for _ in range(6 * L)]
            r = U.decode(cw, wk, sign=-1, construction=cons, beam_w=bw)
            null_pmax.append(float(r["pmax14"]))
        bar_1, tq, beta = exp_bar(null_pmax, 20.0)   # ~per-trial p=0.05/20 -> use 95th pct for T=1
        thr_95 = float(np.quantile(null_pmax, 0.95))
        bar_1e6, _, _ = exp_bar(null_pmax, 1e6, q=0.10)
        bar_1e7, _, _ = exp_bar(null_pmax, 1e7, q=0.10)
        null_info = {
            "n_null": n_nu,
            "mean": round(float(np.mean(null_pmax)), 3),
            "sd": round(float(np.std(null_pmax)), 3),
            "max": round(float(np.max(null_pmax)), 3),
            "p95": round(thr_95, 3),
            "exp_bar_T1e6": round(bar_1e6, 3),
            "exp_bar_T1e7": round(bar_1e7, 3),
            "tq_10pct": round(tq, 3),
            "beta_10pct": round(beta, 3),
        }

        # 2. Planted held-out evaluation across all 14 registers
        reg_res = {}
        for rname in regs:
            src = sources[rname]
            if len(src) < L + 160:
                continue
            rng_p = random.Random(f"R58-K2|{cons}|{rname}")
            lcss, pmaxs, hit_p95, hit_1e6, hit_1e7, rec_85 = [], [], 0, 0, 0, 0
            for _ in range(n_pl):
                C_, K_, P_rec, _ = make_plant(cons, src, rng_p)
                dec = U.decode(C_, K_, sign=-1, construction=cons, beam_w=bw)
                lc = lcs_ratio(dec["plain_idx"], P_rec)
                pm = float(dec["pmax14"])
                lcss.append(lc); pmaxs.append(pm)
                if lc >= 0.85: rec_85 += 1
                if pm > thr_95: hit_p95 += 1
                if pm > bar_1e6: hit_1e6 += 1
                if pm > bar_1e7: hit_1e7 += 1
            reg_res[rname] = {
                "n_plants": n_pl,
                "mean_lcs": round(float(np.mean(lcss)), 4),
                "frac_lcs_ge85": round(rec_85 / n_pl, 4),
                "median_pmax14": round(float(np.median(pmaxs)), 3),
                "min_pmax14": round(float(np.min(pmaxs)), 3),
                "power_alpha05": round(hit_p95 / n_pl, 4),
                "power_T1e6": round(hit_1e6 / n_pl, 4),
                "power_T1e7": round(hit_1e7 / n_pl, 4),
            }

        en_pow = reg_res["EN_MODERN"]["power_T1e7"]
        en_let_pow = reg_res["EN_LETTER"]["power_T1e7"]
        en_lcs = reg_res["EN_MODERN"]["mean_lcs"]
        all_pow_mean = float(np.mean([v["power_T1e7"] for v in reg_res.values()]))
        q5_pass = (en_pow >= 0.60 and en_let_pow >= 0.60 and en_lcs >= 0.60)
        if cons == "KEYSKIP":
            k3_status = "excluded_do_not_rerun_R51_D1"
        elif q5_pass:
            k3_status = "qualifies"
            out["qualifies_for_k3"].append(cons)
        else:
            k3_status = "dropped_ceiling_power_lt_0.60"
            out["ceilings_dropped"].append(cons)

        out["constructions"][cons] = {
            "beam_w": bw,
            "mod": mod,
            "null": null_info,
            "registers": reg_res,
            "summary": {
                "en_modern_lcs": en_lcs,
                "en_modern_power_T1e7": en_pow,
                "en_letter_power_T1e7": en_let_pow,
                "mean_14reg_power_T1e7": round(all_pow_mean, 4),
                "q1_target_ge80": bool(en_pow >= 0.80 and en_lcs >= 0.80),
                "q5_pass_ge60": bool(q5_pass),
                "k3_status": k3_status,
                "elapsed_s": round(time.time() - tc0, 2),
            },
        }
        print(f"[K2] {cons:11s} bw={bw:3d} null_mean={null_info['mean']:5.2f} bar1e7={bar_1e7:5.2f} | EN_MOD lcs={en_lcs:.3f} pow={en_pow:.2f} | EN_LET pow={en_let_pow:.2f} | mean14={all_pow_mean:.2f} -> {k3_status} ({time.time()-tc0:.1f}s)", flush=True)

    out["total_elapsed_s"] = round(time.time() - t0, 2)
    dst = os.path.join(HERE, "K2-power-table", "power_table.json")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w") as f:
        json.dump(out, f, indent=2)
    print("saved", dst)


if __name__ == "__main__":
    main()
