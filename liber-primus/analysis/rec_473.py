"""Record the fix: the repair mask was applied along the wrong axis, and with that the decoder inverts the mechanism."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-514-REPAIR-INVERTED", lane="514",
         question="K-INST-137's hidden-transition decoder reached 0.538 to 0.804 instead of 1.0, and lane 514b localised "
                  "the failure: phases agree at 0.800 and 0.688, mismatches cluster immediately after each repair, and the "
                  "first bad phase is the first repair position in both plants.  Is the remaining error the mask?",
         method="Lane 514b compared the fitted phase with the encoder's true phase and found it off by one from the first "
                "repair onward.  The repair mask was applied along the destination-phase axis (c) instead of the "
                "previous-phase axis (b) in the Viterbi update; corrected, then the same six plants re-run.",
         result="The mask was the whole error.  With dest_ok indexed along the b axis, recovery is 1.0000 on all six plants - "
                "lengths six, eight and thirteen, at repair probabilities 0.8 and 1.0 - at scores around -2680, so the "
                "hidden-transition decoder is now the mechanism's inverse: given the key it returns the cleartext exactly.",
         verdict="pass", artifact="analysis/lane_514_repair_hmm.json"),
]

CLAIMS = [
    dict(id="K-INST-138", section="3. Instruments and their limits", lane="514", epistemic="established",
         text="The repair mechanism is now inverted exactly: a Viterbi over phase where a repair (advance two) is allowed only "
              "where c_i equals prev_c - k[j] + k[j+1], priced at its own per-position prior, recovers the cleartext of a "
              "faithful repair plant at 1.0000 on lengths six, eight and thirteen at repair probabilities 0.8 and 1.0, with "
              "the key supplied.  The error that kept it at 0.54 to 0.80 was a mask applied along the destination-phase axis "
              "instead of the previous-phase axis in the Viterbi update.",
         detail="This is the decoder the last five claims were waiting on, and it corrects three earlier readings: lane 510's "
                "premise that a decode is a plain function of the key is wrong (K-INST-136), and the negatives that rested "
                "on deterministic decoders are bounded rather than established (K-INST-131, K-INST-133).  What it does not "
                "yet do is search: recovery here is with the key given, and the likelihood must still be turned into a "
                "climb over keys that carries the same repair structure.  Until that is done, no sweep should run through "
                "this - the point of building it first is that everything downstream inherits the inverse, not the slack.",
         evidence=["analysis/lane_514_repair_hmm.json", "analysis/lane_514b_diagnose.py"],
         exp="EXP-514-REPAIR-INVERTED"),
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
    subprocess.run(LED + ["promote", "--id", "K-INST-137", "--to", "superseded",
                          "--reason", "the 0.54-0.80 recoveries were one transposed mask away from exact inversion; "
                                      "K-INST-138 records the corrected decoder at 1.0000",
                          "--evidence", "analysis/lane_514_repair_hmm.json"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
