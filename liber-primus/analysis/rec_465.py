"""Record the corpus at twelve and fourteen: the two lengths the ascent could not decide, now read and nulled."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-506-GAPS-READ", lane="503",
         question="K-INST-119 lifted the bound on twelve and fourteen by making the restart cheap; the corpus had never "
                  "been read at either length.  Where do the fifty-six blocks sit, and does the best of each stand out from "
                  "a shuffle of itself searched the same way?",
         method="Hard-EM on the F-aware objective, two hundred fifty-six restarts a block, both lengths, checkpointed per "
                "block; then the five highest blocks at each length against two shuffles of themselves searched "
                "identically, taking the better shuffle as the null.",
         result="Nothing, and at fourteen the real blocks lose to their own shuffles.  Twelve gives -13.3537 to -12.1476 "
                "per window (median -13.2615) and fourteen -13.3070 to -11.9418 (median -13.1958); at twelve the excesses "
                "are -0.2138, -0.0960, +0.0576, +0.0617 and +0.1707, and at fourteen all five are negative: -0.0315, "
                "-0.0579, -0.1367, -0.2148 and -0.2344.  The top blocks at both lengths are again the short pages 65, 71, 72, "
                "67 and 48.",
         verdict="negative", artifact="analysis/lane_503_corpus.json"),
]

CLAIMS = [
    dict(id="K-INST-128", section="3. Instruments and their limits", lane="503", epistemic="established",
         text="No unsolved block carries a twelve or a fourteen-rune repeating key read with the complete mechanism: twelve "
              "gives -13.3537 to -12.1476 per window (median -13.2615) and fourteen -13.3070 to -11.9418 (median -13.1958), "
              "and the five highest blocks at each length hold excesses of -0.2138 to +0.1707 at twelve and -0.2344 to "
              "-0.0315 at fourteen over the better of two shuffles of themselves - at fourteen every one of the five loses "
              "to its own shuffle.",
         detail="The negative at fourteen is the cleaner of the two and worth reading carefully: not 'no signal' but 'less "
                "than the block's own shuffle produces', which is what a search with too much freedom on a short block "
                "looks like, and it is why the five top blocks are the short ones at every length.  Together with the "
                "minus sign at twelve this is the first time the family's two remaining lengths have been read with the "
                "instrument that decides them, and the answer matches the eleven lengths already closed.",
         evidence=["analysis/lane_503_corpus.json", "analysis/lane_503_corpus.py"],
         exp="EXP-506-GAPS-READ"),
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
