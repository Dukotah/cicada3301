"""Assemble results.json from the per-target JSONs."""
import json
from scipy import stats
J = lambda f: json.load(open(f))
t1 = J("t1_registers.json"); t2 = J("t2_identify.json"); t3 = J("t3_weight.json"); t4 = J("t4_unshuffle_bar.json")
t4b = J("t4b_cicada_register.json"); t5 = J("t5_letterwise_rivals.json")
fa = t1["a_foreign"]
best_foreign = min(((v[k]["G"], n, k) for n, v in fa.items() for k in v if isinstance(v[k], dict)))
lib = t1["d_library"]
res = {
 "T1_letter_counts": dict(verdict="NO-ERROR-FOUND",
   english_pooled_letters_G=t1["b_english_conventions"]["POOLED"]["letters"]["G"],
   best_english_text=lib["top15"][0]["text"], best_english_G=lib["top15"][0]["G_letters"],
   best_english_p_chi2_11=float(stats.chi2.sf(lib["top15"][0]["G_letters"], 11)),
   n_english_texts_G_lt_30=sum(r["G_letters"] < 30 for r in lib["all"]), n_texts=lib["n_texts"],
   best_rune_counted_text_G=lib["runes_best"],
   best_foreign=dict(G=best_foreign[0], register=best_foreign[1], convention=best_foreign[2]),
   foreign={n: {k: round(v[k]["G"], 1) for k in v if isinstance(v[k], dict)} for n, v in fa.items()},
   english_conventions_pooled={k: v["G"] for k, v in t1["b_english_conventions"]["POOLED"].items()},
   smooth_tables={k: v["G"] for k, v in t1["c_decoy_tables"].items()},
   tail="Long-word excess is register-specific: Ovid (Riley prose transl., names-heavy) G 13.9 (p 0.24, exact fit); War with 2% merged spaces 16.8; pooled tokens + 3% dictionary types 14.5. Not separable."),
 "T2_M3L_identifiability": dict(verdict="FOUND-ERROR (overstatement)",
   letterwise_rivals_outside_99=dict((m, t5[m]["outside_99"]) for m in ("M3L", "M1L", "M5L", "M7L")),
   D_given_W=t2["a_D_given_W"], BF_M3L_over_coin_uniform=t2["a_bayes_factor_M3L_over_coin_uniform_prior"],
   BF_M3L_over_coin_loguniform=t2["a_bayes_factor_M3L_over_coin_loguniform_prior"],
   LR_coinMLE_over_M3L=t2["a_likelihood_ratio_coin_MLE_over_M3L"],
   pair_corr_AUC=t2["AUC_T"], pair_corr_power_5pct=t2["power_T_at_5pct"],
   LP2_pairs_lag1_5=t2["LP2"]["pairs_by_lag"][:5], LP2_T_pct_M3L=t2["LP2_T_pct_under_M3L"], LP2_T_pct_coin=t2["LP2_T_pct_under_coin"],
   partial_reset_r_MLE=t2["c_partial_reset_r_MLE"], partial_reset_r_95CI=t2["c_partial_reset_r_95CI"],
   M3L_sim_D=t2["M3L_D"]),
 "T3_L4_power": dict(verdict="NO-ERROR-FOUND on early-stop/beam/bar; FOUND-ERROR (minor) on 0.75 for letter-wise plaintext",
   weighted_power=t3["length_weighted_power"], bar=t3["bar"],
   early_stop_trials_changed={k: v for k, v in t3.items() if k.startswith("early_stop")},
   true_key_z_lt_1={k: v for k, v in t3.items() if k.startswith("frac_true")}),
 "T4_L1_unshuffle_bar": dict(verdict="NO-ERROR-FOUND on 8.59 vs null; FOUND-ERROR on power claim (bar 10 / 'power ~1')",
   null_perm=dict((k, t4[k]) for k in ("n_perm", "z_mean", "z_sd", "z_max", "emp_tail", "model_tail")),
   max_over_6p58e7={k: t4[k] for k in t4 if k.startswith("max_over_seeds")},
   cicada_register=t4b, library={k: v for k, v in t4["library"].items() if k != "lowest"},
   library_lowest=[(r["text"], round(r["z_own_median"], 1)) for r in t4["library"]["lowest"]]),
}
json.dump(res, open("results.json", "w"), indent=1, default=float)
print(json.dumps({k: v["verdict"] for k, v in res.items()}, indent=1)); print(res["T1_letter_counts"]["best_foreign"], res["T1_letter_counts"]["best_english_p_chi2_11"])
