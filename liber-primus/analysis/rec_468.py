"""Record lane 511: the zero-freedom search - better model, worse landscape."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-510-GATED-SEARCH", lane="511",
         question="K-INST-132 says the mechanism is a repaired repeat, which makes a decode a plain function of the key - "
                  "no dynamic program, tens of microseconds a key.  If the objective is also the right one, a search under "
                  "it should reach further per second than the slacked search that every negative in this map rests on.",
         method="An encoder that implements the repair (advance the key twice when the output would repeat, at the measured "
                "0.807), plants at lengths eight, twelve and sixteen from the map's own cleartext, then coordinate ascent on "
                "the gated score alone - no dynamic program, no alignment freedom - at sixty-four and five hundred twelve "
                "restarts.",
         result="Faster and weaker.  At sixty-four restarts the hits are 0.12, 0.08 and 0.19; at five hundred twelve, eight "
                "reaches 0.38 and twelve stays at 0.08, in 100 and 146 seconds.  A correct key scores the cleartext's own "
                "-13.005, and the search settles around -13.43 and -13.13, so it improves the score without recovering the "
                "key: the objective has almost no gradient, because a wrong rune in one key position spoils only every "
                "L-th rune and neighbouring errors cost little.",
         verdict="negative", artifact="analysis/lane_511_gated_search.json"),
]

CLAIMS = [
    dict(id="K-INST-133", section="3. Instruments and their limits", lane="511", epistemic="established",
         text="The zero-freedom search that the corrected mechanism implies is faster and much weaker: at five hundred "
              "twelve restarts a gated plant at length eight is recovered to hit 0.38 and at twelve to 0.08, against the "
              "1.00 that the slacked dynamic-program search reaches at two hundred fifty-six, while a correct key would "
              "score the cleartext's own -13.005 against the -13.43 and -13.13 the search settles for.",
         detail="So the drop slack the map has been paying for is not only a cost: it is a smoothing device.  Allowing the "
                "alignment to wander, and paying for it, gives the objective a gradient that a deterministic decode does not "
                "have - which is why eleven lengths could be read with the slacked search and cannot be read without it.  "
                "The right reading of K-INST-129 and K-INST-132 is therefore a correction to the model and to what a "
                "negative means, not an instruction to throw the instrument away.",
         evidence=["analysis/lane_511_gated_search.json", "analysis/lane_511_gated_search.py"],
         exp="EXP-510-GATED-SEARCH"),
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
