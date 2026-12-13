"""Record lane 503d: the two searches in series, and what the pair buys."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-501-HYBRID", lane="503",
         question="K-INST-120 found the two searches failing in different places - the cheap one walks past 03.jpg's key, "
                  "the screen-guided ascent walks past the long plants.  Since each is cheap where the other is blind, "
                  "does running them in series (cheap restarts, then the ascent on the winner, then exact key updates "
                  "again) recover both, and at what price?",
         method="Two hundred fifty-six hard-EM restarts, the screen-guided ascent run once from the winning key over two "
                "sweeps, then up to four rounds of exact key updates; timed in its three stages.  Run on the two solved "
                "pages and on the ladder's own plants at twelve, fourteen and fifteen.",
         result="It recovers what neither does alone, at the cheap search's own price.  03.jpg's key comes back exactly "
                "(hit 1.00, -4344.98) in 42 s where the cheap search alone reached only -5275.28 at thirty-two restarts; "
                "14.jpg's comes back at 77 s; the plants at twelve and fourteen come back whole in 54 s and 70 s.  "
                "Fifteen does not at this budget (hit 0.13) - that length still needs the thousand restart budget of "
                "K-INST-119.  The ascent stage costs 5 to 11 s, not the minutes it costs from a random start, because it "
                "is launched from a key that is already close.",
         verdict="pass", artifact="analysis/lane_503d_hybrid.json"),
]

CLAIMS = [
    dict(id="K-INST-121", section="3. Instruments and their limits", lane="503", epistemic="established",
         text="Run in series, the two searches recover what neither does alone and at the cheaper one's price: two "
              "hundred fifty-six hard-EM restarts, then one pass of the screen-guided ascent on the winner, then exact key "
              "updates, takes 03.jpg's true key exactly (hit 1.00, -4344.98) in 42 s, 14.jpg's in 77 s, and the twelve and "
              "fourteen-rune plants whole in 54 s and 70 s, where the ascent's own stage costs only 5 to 11 s because it "
              "starts close.  Fifteen still needs the thousand-restart budget.",
         detail="This is now the instrument to use for any further length: the ascent alone cannot reach past thirteen at "
                "an affordable budget (K-INST-99), the cheap search alone walks past short keys (K-INST-120), and the pair "
                "costs a minute a block.  The honest limit is unchanged and worth restating - a null from this pair is "
                "still a null from a local search, so it says 'not found by this instrument', never 'not there'.",
         evidence=["analysis/lane_503d_hybrid.json", "analysis/lane_503d_hybrid.py"],
         exp="EXP-501-HYBRID"),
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
