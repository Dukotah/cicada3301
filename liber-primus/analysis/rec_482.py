"""Record that the repair decoder's prior is the measured retention, and that its bar does not depend on it."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-526-PRIOR-CALIBRATION", lane="522",
         question="Is the repair decoder's 0.028 prior free, or the corpus's own retention - and does the bar move "
                  "with it?",
         method="Three checks. (1) Arithmetic: a repair can only occur where the rune about to be written would have "
                "repeated, which happens 1/29 of the time, so the per-position prior is (1 - retention)/29; retention "
                "is measured per block from the corpus itself. (2) Recovery on the exact fixture at priors 0.010, "
                "0.020, 0.028, 0.040, 0.060. (3) Separation between a genuine plant and the best of 100 wrong seeds on "
                "an unsolved block, at the same five priors.",
         result="retention pooled 0.1965 over 56 blocks gives (1 - 0.1965)/29 = 0.02771, against the decoder's 0.028; "
                "per block the range is wide (retention 0.000 to 0.691, median 0.147, so block priors 0.011 to 0.034). "
                "Fixture recovery is 1.0000 at all five priors, and the separation runs 2.3324, 2.3541, 2.3648, "
                "2.3762, 2.3894 nats - prior-independent within 0.057 nats.",
         verdict="pass", artifact="analysis/lane_522_prior.json"),
]

CLAIMS = [
    dict(id="K-INST-151", section="3. Instruments and their limits", lane="522", epistemic="established",
         text="The repair decoder's 0.028 prior is not a free parameter: it equals (1 - retention)/29, because a repair "
              "can only occur where the rune about to be written would have repeated (1/29 of positions for a stream "
              "over 29 runes), and the corpus's own retention is 0.1965 pooled - giving 0.02771 against the 0.028 in "
              "use.  The decoder is also insensitive to it: recovery is 1.0000 at every prior from 0.010 to 0.060, and "
              "the separation between a genuine plant and the best of 100 wrong seeds moves by 0.057 nats across that "
              "whole range (2.3324 to 2.3894), so no negative in this branch rests on the prior's value.",
         detail="Worth recording because a prior that had to be tuned would make every bar provisional, and this map "
                "has already had one lane closed by an instrument whose behaviour nobody had measured.  The block-level "
                "range is the honest caveat: retention is overdispersed (K-INST-142, chi-square 301 on 55 dof), so per "
                "block the derived prior spans 0.011 to 0.034 - a block whose retention is 0.691 has four times the "
                "decoder's prior.  Since the separation does not move over that whole span, the constant 0.028 is "
                "adequate for search; it would not be adequate for a claim about the repair rate itself, which is "
                "K-INST-142's job and is per block.",
         evidence=["analysis/lane_522_prior.py", "analysis/lane_522_prior.json"],
         exp="EXP-526-PRIOR-CALIBRATION"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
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
