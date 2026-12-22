"""Collect L5 outputs into results.json."""
import json
J = lambda f: json.load(open(f, encoding="utf-8"))
b = J("t2_battery.json")
out = {
 "T1_precheck": {"verdict_numbers": "NO-ERROR-FOUND", "verdict_inference": "FOUND-ERROR", "data": J("t1_precheck.json")},
 "T2_otp_class": {"verdict": "NO-ERROR-FOUND", "battery": {k: v for k, v in b.items()},
                  "repeats": J("t2b_repeats.json"), "segrepeat_posthoc": J("t2c_segrepeat.json"), "break_vs_runes": J("t2d_breakdep.json"),
                  "word_repeats": J("t2e_wordrepeats.json"), "line_start_width": J("t2f_linestart.json"), "col_excl": J("t2g_col_excl.json"),
                  "period30": J("t2h_period30.json"), "lagscan_positive_control": J("t2_control.json")},
 "T3_machine_filter": {"verdict": "FOUND-ERROR", "data": J("t3_handmodel.json")},
 "T4_transcription": {"verdict": "NO-ERROR-FOUND", "data": J("t4_separators.json")},
 "T6_letter_counts": {"verdict": "NO-ERROR-FOUND", "data": J("t6_lettercount.json"), "linespan": J("t6b_linespan.json")},
}
json.dump(out, open("results.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
