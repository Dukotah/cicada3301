"""Record lane 514: repair as a hidden transition - better than anything before it, still short of inversion."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-513-REPAIR-HMM", lane="514",
         question="K-INST-136 says no deterministic walk can invert a repair and that the phase must be a hidden state whose "
                  "transitions are repairs.  Does a Viterbi over (phase, repair) with the necessary condition as a likelihood "
                  "term actually invert a faithful repair plant, where every deterministic decoder recovered 0.03 to 0.30?",
         method="Options at each position: a single turn at a per-position prior, a repair (advance two) allowed only where "
                "c_i equals prev_c - k[j] + k[j+1] at the repair's own prior of 0.028, and the bare F rule; quadgram on the "
                "decoded runes, exact Viterbi over the last three phases.  Plants at six, eight and thirteen runes from the "
                "map's cleartext, at 0.8 and 1.0 repair probability, key supplied.",
         result="A large step and not yet an inversion.  Recovery is 0.767, 0.804, 0.775, 0.758, 0.538 and 0.688 against the "
                "0.03 to 0.30 of every deterministic decoder, and the score improves by about 350 units per plant when the "
                "repair prior is set per position (0.028) rather than per pending repeat (0.8) - but no plant reaches the 100 "
                "per cent bar, so the decoder is not yet the mechanism's inverse.",
         verdict="inconclusive", artifact="analysis/lane_514_repair_hmm.json"),
]

CLAIMS = [
    dict(id="K-INST-137", section="3. Instruments and their limits", lane="514", epistemic="established",
         text="Treating a repair as a hidden transition lifts recovery of a faithful repair plant from the 0.03 to 0.30 of "
              "every deterministic decoder to 0.538 to 0.804, with the key supplied and the repair condition as a likelihood "
              "term - and still does not invert it, so the bar of 100 per cent is unmet and the rebuild is incomplete.  "
              "Setting the repair prior per position (0.028) rather than per pending repeat (0.8) improves the score by "
              "about 350 units a plant without changing the recovery.",
         detail="What the numbers say to do next: recovery is flat across lengths and repair rates while the score keeps "
                "improving, which is the signature of a small systematic error rather than a search failure - the first "
                "three phases are unconstrained by the quadgram, and the bare F rule is applied to the text after the "
                "alignment instead of inside it.  Both are mechanical fixes to this decoder, and until they are made no "
                "sweep should be run through it.",
         evidence=["analysis/lane_514_repair_hmm.json", "analysis/lane_514_repair_hmm.py"],
         exp="EXP-513-REPAIR-HMM"),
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
