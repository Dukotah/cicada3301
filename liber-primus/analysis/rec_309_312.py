"""Record lanes 309-312: EM in three forms, and the column estimator measured properly."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-309-EM", lane="309",
         question="Does expectation-maximisation over the repair model beat best-path search?",
         method="Forward-backward over the state (key phase, previous plaintext) with the repair branch charged its own "
                "probability, re-estimating the key from the state posteriors, twenty-five rounds, three random starts, on the "
                "two simulations where the answer is known (analysis/lane_309_em.py). Caveat recorded in the artifact: this "
                "implementation propagates a maximum rather than a log-sum-exp, so its posteriors are not probabilities "
                "(lane 312 is the corrected version).",
         result="No: overlap 0.151 on the 93-rune simulation and 0.066 on the 1 096-rune one, against a true-key likelihood of "
                "-2.8416 and -3.0089 while the best found keys score -3.70 and -4.05. The failure is not the search budget; "
                "it is that the estimate being improved is not a likelihood.",
         verdict="negative", artifact="analysis/lane_309_em.py"),
    dict(id="EXP-310-EM-INIT", lane="310",
         question="Does EM work if it starts from the column estimate instead of from noise?",
         method="Column estimate of the key (each slot from the unigram fit to positions congruent to it), then the same EM, "
                "on both simulations (analysis/lane_310_em_init.py).",
         result="No, and the starting point is not good either: the column estimate recovers 2 of 13 slots on the 93-rune "
                "simulation and 0 of 13 on the long one - because a repair shifts the phase of every later position by one "
                "slot, so the columns are not columns. EM then moves the key away from whatever partial fit it had (1 and 0 "
                "slots left). A first version of this lane reported 13 of 13: that was a counting bug in the report line "
                "(summing positions instead of matches), found by re-deriving the number independently and fixed before this "
                "record was written.",
         verdict="negative", artifact="analysis/lane_310_em_init.py"),
    dict(id="EXP-311-COLUMN-REPAIR", lane="311",
         question="Does the estimator that works on unrepaired pages, followed by a repair-aware decode, decrypt anything - "
                  "the combination nobody ran?",
         method="For every unsolved page and lengths 11 and 13: column key, then the prior-charged repair-aware decode, then "
                "the adjacency certificate; controls through the identical pipeline on both simulations "
                "(analysis/lane_311_column_repair.py).",
         result="No. The controls come back at 0.069 and 0.086 overlap, and no page of the block produces a single adjacent "
                "pair of dictionary words; the best of fifty-eight pages reaches a six-rune phrase, against the koan page's "
                "fourteen runes and five pairs. The estimator and the decoder are now known to be individually wrong on a "
                "repaired page, so their composition could not have worked.",
         verdict="negative", artifact="analysis/lane_311_column_repair.py"),
    dict(id="EXP-312-EM-EXACT", lane="312",
         question="Does a correct log-sum-exp EM, with true posteriors, search the repair model?",
         method="Forward-backward with log-sum-exp over the previous rune, alpha and beta propagated over (phase, previous "
                "plaintext) with both transitions, gamma normalised per position to a true posterior, M step maximising the "
                "expected log-likelihood of the emissions per key slot; thirty rounds from the column estimate and from two "
                "random starts (analysis/lane_312_em_exact.py).",
         result="No: overlap 0.022 to 0.108 on the short simulation and 0.047 to 0.060 on the long one, and key slots right "
                "does not rise. So the negative is about the model's landscape, not about a coding shortcut: even with exact "
                "posteriors the interaction between repair positions and key slots has local optima that this ascent does "
                "not escape.",
         verdict="negative", artifact="analysis/lane_312_em_exact.py"),
]

CLAIMS = [
    dict(id="K-COR-58", section="method", lane="310", epistemic="established",
         text="On a page that carries repairs the column estimator collapses - it recovers 0 to 2 of 13 key slots - because "
              "each repair shifts the phase of every later position by one slot; the estimator and the repair-aware decode "
              "therefore cannot be combined into a working attack.",
         detail="Measured on the two simulations whose keys are known: 2 of 13 on the 93-rune page, 0 of 13 on the "
                "1 096-rune page (EXP-310-EM-INIT), and the composition over all 58 unsolved pages yields no page with an "
                "adjacent pair of dictionary words while the controls reach only 0.069 and 0.086 overlap "
                "(EXP-311-COLUMN-REPAIR). This is what lane 288 could not see: it judged its column keys with a rigid decode, "
                "and lane 298 showed a rigid decode loses 0.616 of the text to 0.059 the moment repairs are present. Two "
                "independent failures, in the estimator and in the decoder, on a page whose key was known.",
         evidence=["analysis/lane_310_em_init.py", "analysis/lane_310_em_init.json",
                   "analysis/lane_311_column_repair.json"], exp="EXP-311-COLUMN-REPAIR"),
    dict(id="K-COR-59", section="method", lane="312", epistemic="established",
         text="Six local routes have now been spent on the repair-plus-periodic-key model, including a correct log-sum-exp "
              "EM, and none recovers a ciphertext that model generated.",
         detail="Free repair branch by coordinate ascent 0.065 at 40 restarts (EXP-305-POWER); prior-charged ascent "
                "0.046-0.086 (EXP-306-PRIOR); staged from the ordinary search 0.059 (EXP-307-STAGED); clean prefix then EM "
                "0.323 short and 0.046 long (EXP-308-PREFIX-EM); EM from random starts 0.066-0.151 (EXP-309-EM); EM from the "
                "column estimate 0.06-0.097 (EXP-310-EM-INIT); exact log-sum-exp EM 0.022-0.108 (EXP-312-EM-EXACT). The "
                "mechanics of the failure are the same in each: a repair shifts the key phase, so anything that commits to "
                "one phase path is right only up to the first repair, about 29 runes in, and the interaction between repair "
                "positions and key slots leaves local optima that local ascent does not leave. What is left is exhaustive "
                "search over keys of length four to six, or a crib.",
         evidence=["analysis/lane_309_em.json", "analysis/lane_312_em_exact.json",
                   "analysis/lane_308_prefix_em.json"], exp="EXP-312-EM-EXACT"),
]


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS:
        if has(c["id"]):
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
