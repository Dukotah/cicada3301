"""Record lanes 479 and 479b: the exact likelihood as a search objective."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-475-DP-OBJECTIVE", lane="479",
         question="Every corpus negative on the map was read with a screen - a mean of windows.  Lane 477 gave the "
                  "map the exact likelihood of the body's own mechanism at quadgram order.  Is that likelihood a "
                  "better objective, both as a margin against noise keys and as the thing a search maximises?",
         method="On fixtures at zero, five and ten per cent of runes dropped: the true key's likelihood and the "
                "path screen's score against twenty random keys on the same ciphertext, and then a coordinate ascent "
                "on the likelihood with the screen shortlisting five candidates per position (a likelihood call "
                "costs fifty milliseconds, a screen call microseconds), eight restarts and two sweeps.",
         result="Better in both senses.  Against twenty random keys the true key holds a likelihood margin of +537.99, "
                "+442.08 and +317.10 at the three rates (+2.27, +1.97 and +1.50 per window), where the path screen's "
                "margin is +7.730, +6.366 and +4.619.  And the search is far cheaper: eight restarts on the "
                "likelihood recover the key at five per cent (hit 1.00, reading 0.965) where the screen needs five "
                "hundred twelve, while at ten per cent two sweeps were not enough (hit 0.00, likelihood -2806.58 "
                "against the true key's -2551.42).",
         verdict="pass", artifact="analysis/lane_479_dp_objective.json"),
    dict(id="EXP-476-DP-RESTARTS", lane="479b",
         question="Lane 479's ten-per-cent failure could be too few restarts or too few sweeps.  Which, and what "
                  "setting should a corpus run use?",
         method="The same coordinate ascent at three sweeps instead of two, with eight, sixteen and thirty-two "
                "restarts, on the ten and fifteen per cent fixtures.",
         result="Sweeps, not restarts.  At three sweeps eight restarts find the true key exactly at ten per cent "
                "(likelihood -2551.42, hit 1.00, reading 0.944) and it stays -2551.42 at sixteen and thirty-two, so "
                "the search has converged; at fifteen per cent eight restarts already give hit 1.00 and a reading of "
                "0.892.  Eight restarts and three sweeps is the setting.",
         verdict="pass", artifact="analysis/lane_479b_restarts.json"),
]

CLAIMS = [
    dict(id="K-INST-94", section="3. Instruments and their limits", lane="479", epistemic="established",
         text="The body's own model likelihood - additive key plus phase steps, quadgram order, exact Viterbi - is a "
              "better search objective than the screens the map has used: a coordinate ascent on it with eight "
              "restarts and three sweeps recovers a planted six-rune key at ten and at fifteen per cent of runes "
              "dropped (hit 1.00, readings 0.944 and 0.892, likelihood -2551.42 and -2452.62, the true keys' own "
              "scores), where the eight-window path screen needs five hundred twelve restarts, and against twenty "
              "random keys the true key holds +2.27 to +1.50 likelihood per window at zero to ten per cent dropped.",
         detail="Two things follow.  First, the corpus should be searched with this objective, not with a screen, "
                "which is what lane 480 does.  Second, the cost is affordable only because the screen shortlists: a "
                "likelihood call is fifty milliseconds and a screen call is microseconds, so five shortlisted "
                "candidates a position is what makes a coordinate ascent possible at all - the design lesson is that "
                "the cheap statistic's job is to propose and the exact model's job is to decide.  The earlier "
                "ten-per-cent failure was two sweeps rather than eight restarts being too few (EXP-476), which is "
                "the same lesson a second time: this objective rewards finishing the sweep.",
         evidence=["analysis/lane_479_dp_objective.json", "analysis/lane_479_dp_objective.py",
                   "analysis/lane_479b_restarts.json"],
         exp="EXP-475-DP-OBJECTIVE"),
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
