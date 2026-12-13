"""Record lane 516: the coincidence screen is degenerate under the repair model - the mechanism removes its own evidence."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-516-COINCIDENCE", lane="516",
         question="Where the key turns once, a repeated plaintext rune forces a repeated ciphertext rune, so under the true key "
                  "every decoded doublet should sit on an observed ciphertext doublet.  Does that make a screen with ~100 per "
                  "cent separation for the right key and ~0.7 per cent for wrong ones?",
         method="Decode each candidate with the repair Viterbi, then count decoded doublets on positions where the phase "
                "advanced by exactly one, and how many of those sit on a ciphertext doublet.  Calibrated on repair plants whose "
                "key is known, against twenty random keys each, then run over the map's forty-seven twelve-rune candidates.",
         result="The screen is degenerate: the true key scores 0 of 6 and 0 of 10 decoded doublets coinciding, exactly like "
                "twenty random keys, and the candidates give a median of 0.000 with 314 doublets over forty-seven keys.  The "
                "reason is structural - a decoded doublet at an unturned phase is precisely what the repair removes, so the "
                "mechanism deletes the events the screen was built to count, and what survives is the 0.197 tail.",
         verdict="negative", artifact="analysis/lane_516_coincidence.json"),
]

CLAIMS = [
    dict(id="K-INST-140", section="3. Instruments and their limits", lane="516", epistemic="established",
         text="The coincidence screen cannot work under the repair model: with the true key supplied, a repair plant yields 0 of "
              "6 and 0 of 10 decoded doublets on unturned phases that coincide with ciphertext doublets - identical to twenty "
              "random keys - and the map's forty-seven twelve-rune candidates give a median of 0.000 over 314 doublets.  A decoded "
              "doublet at an unturned phase is exactly the event the repair suppresses, so the mechanism removes the evidence "
              "the screen counts.",
         detail="Recorded because it is the natural next idea after K-INST-138 and it fails for a reason that generalises: any "
                "screen built on the invariant 'repeats propagate' is void in a construction that repairs repeats.  What is "
                "invariant instead is the *rate* of surviving doubles - 0.197 of what a uniform stream would give (K-INST-132) - "
                "and the repair Viterbi already normalises that away by construction, which is why its score needs no such "
                "screen.  The productive residue of the idea is the constraint at the repair itself, already used inside the "
                "decoder: repair is allowed only where c_i = prev_c - k[j] + k[j+1].",
         evidence=["analysis/lane_516_coincidence.json", "analysis/lane_516_coincidence.py"],
         exp="EXP-516-COINCIDENCE"),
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
