"""Record lane 503: the cheap search, what it decides, and what it loses."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-500-EM-CLIMB", lane="503",
         question="Twelve, fourteen and fifteen are bounded only because eight restarts of the screen-guided coordinate "
                  "ascent cannot recover a plant there (K-INST-112: hits 0.33, 0.14, 0.40).  The ascent spends five exact "
                  "dynamic programs per key position; if the key could be set exactly instead, with the alignment held, "
                  "the same objective would cost a fraction - and the lengths limited by restarts might come back.",
         method="Hard-EM on the same F-aware objective: run the exact three-way Viterbi once, then set each key rune to "
                "its exact best value over all 29 by summing only the quadgram terms that touch the positions using it "
                "(a twelfth of the block times four, at length twelve), then re-align, five rounds a restart.  Power "
                "measured on the ladder's own plants at twelve, fourteen and fifteen, and honesty measured on the two "
                "solved pages, where the key is known.",
         result="It reaches further per second, and it is not a replacement.  The plant comes back whole at twelve (hit "
                "1.00, 44 s at 256 restarts) and at fourteen (hit 1.00, 57 s), and at fifteen only at 1024 restarts (hit "
                "1.00, 273 s), where the ascent's own budgets gave 0.33, 0.14 and 0.40.  But on 03.jpg - a solved page "
                "whose key is DIVINITY - the cheap search at 32 restarts reaches -5275.28 against the -4344.98 the true "
                "key scores, while the screen-guided ascent finds that key exactly in 70 s at eight restarts; on 14.jpg "
                "the cheap search finds the true key at two restarts and matches its score to the unit (-3366.02).",
         verdict="pass", artifact="analysis/lane_503_em_climb.json"),
]

CLAIMS = [
    dict(id="K-INST-119", section="3. Instruments and their limits", lane="503", epistemic="established",
         text="Exact key updates under a held alignment - hard-EM on the F-aware objective - decide the three lengths the "
              "screen-guided ascent could not: a planted key comes back whole at twelve (256 restarts, 44 s), at fourteen "
              "(256 restarts, 57 s) and at fifteen (1024 restarts, 273 s), where the ascent at eight restarts gave 0.33, "
              "0.14 and 0.40.  Twice the ascent's cost per key position becomes a twelfth of it, so twelve and fourteen "
              "are now readable over the corpus at a minute a block.",
         detail="This is what K-EX-47's bound actually rested on: not the book, but the price of a restart.  The three "
                "lengths are now decidable at a stated price rather than bounded, and a null at twelve or fourteen means "
                "something the map could not previously say.  Fifteen stays the expensive one - four and a half minutes a "
                "block, four hours for the corpus - and anything longer remains out of reach for the same reason: the "
                "dynamic program's cost grows with the cube of the key length.",
         evidence=["analysis/lane_503_em_climb.json", "analysis/lane_503_em_climb.py"],
         exp="EXP-500-EM-CLIMB"),

    dict(id="K-INST-120", section="3. Instruments and their limits", lane="503", epistemic="established",
         text="The cheap search is not a replacement for the screen-guided ascent: on 03.jpg, a solved page whose key is "
              "DIVINITY, hard-EM reaches -5275.28 at thirty-two restarts where the true key scores -4344.98, while the "
              "ascent recovers that key exactly (hit 1.00) in 70 s at eight restarts.  On 14.jpg the cheap search finds "
              "the true key at two restarts and matches its score to the unit, -3366.02 at -10.6520 per window.",
         detail="Both are honest about the same objective and they fail in different places, which is the point: the "
                "ascent's screen explores key positions jointly enough to enter a narrow basin that random restarts plus "
                "exact key updates walk past, and the asymmetry grows as the key shortens, because one key rune then "
                "controls a larger share of the text.  A search for the body should therefore run both - many cheap "
                "restarts for the long lengths, the ascent for the short ones - and no negative in this map is to be read "
                "as complete on the strength of one of them alone.",
         evidence=["analysis/lane_503b_true_key.py", "analysis/lane_503c_old_on_solved.py",
                   "analysis/lane_503_em_climb.json"],
         exp="EXP-500-EM-CLIMB"),
]


def main():
    have = ids()
    for e in EXPS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
