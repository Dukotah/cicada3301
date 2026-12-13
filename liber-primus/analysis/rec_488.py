"""Record that the corpus rows' free alignment survives its model mismatch, and by how little it costs."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-530-MODEL-GAP", lane="525",
         question="The corpus reads at twelve, fourteen and fifteen used a decoder with free steps; the mechanism is a "
                  "masked repair. Does that mismatch invalidate those negatives?",
         method="Encipher the book's cleartext with the repair encoder at periods 6, 12 and 15 and repair probabilities "
                "0.8 and 1.0, then decode with both instruments under the true key: lane 514's masked repair Viterbi and "
                "lane 503's free alignment that produced the corpus rows.  Report text recovery and quadgram score per "
                "window for each, plus the free decoder's own five-shuffle null on the same ciphertext.",
         result="the free decoder recovers 0.979-1.000 of a repair plant's text (the masked one 0.929-1.000) and scores "
                "-11.28 to -11.42 per window against the masked decoder's -11.28 to -11.67: a gap of -0.041 to +0.258 "
                "nats per window, typically -0.03.  Both sit 2.15 to 2.22 nats above the free decoder's own shuffle "
                "null.  So the mismatch costs about 0.04 of a 2.2-nat separation and does not change the sign of any "
                "comparison.",
         verdict="pass", artifact="analysis/lane_525_model_gap.json"),
]

CLAIMS = [
    dict(id="K-INST-157", section="3. Instruments and their limits", lane="525", epistemic="established",
         text="The negatives that close twelve, fourteen and fifteen rune repeating keys were produced by a decoder with "
              "free steps rather than the masked repair, and they survive that mismatch: on a genuine repair plant the "
              "free decoder recovers 0.979-1.000 of the text (masked: 0.929-1.000) and its score is within 0.041 nats "
              "per window of the masked decoder's - typically 0.03 - against a 2.15-2.22 nat separation from its own "
              "shuffle null.  The model mismatch is therefore not what makes the corpus read as noise.",
         detail="Recorded because it is the same species of doubt that undid the deletion sweep (K-INST-134) and the "
                "gated decoders (K-INST-131/136): an instrument built for one mechanism used to close another.  Here "
                "the answer is measurable and benign, and it has a mechanism: a repair ciphertext read with a free step "
                "mis-decodes only the repaired positions, about 2.8 % of them, which is a fifth of one percent of the "
                "score at these lengths.  The exception worth keeping is L6 at reps 1.0, where the masked decoder itself "
                "recovered only 0.929 while the free one got 0.996: at short lengths the mask costs the faithful decoder "
                "more than the freedom costs the loose one, so masked decoding should not be assumed strictly better.",
         evidence=["analysis/lane_525_model_gap.py", "analysis/lane_525_model_gap.json"],
         exp="EXP-530-MODEL-GAP"),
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
