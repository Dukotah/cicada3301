"""Record the search's reach at sixteen - measured before the corpus read at sixteen starts, not after it lands."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-534-REACH-16", lane="528",
         question="Can the cheap search find a sixteen-rune key when it is withheld?",
         method="lane_503_em_climb.py gaps at 1024 restarts on a plant built the way the corpus rows are: the book's "
                "cleartext, a random key of the asked length, F-interrupters at 1.8 % of positions, and 3.4 % dropped "
                "key runes.  Hit is the best cyclic-rotation agreement with the planted key.",
         result="hit 1.00 with score -2733.07 in 1042.9 s: a sixteen-rune key is found whole at the settings the corpus "
                "read uses, so that read has power at sixteen.  At 1024 restarts the cost is 17.4 minutes a block, so the "
                "full 56-block pass is about sixteen hours of one core.",
         verdict="pass", artifact="analysis/lane_503_gaps.log"),
]

CLAIMS = [
    dict(id="K-INST-161", section="3. Instruments and their limits", lane="528", epistemic="established",
         text="The cheap search's reach now runs to sixteen: with the key withheld it recovers a sixteen-rune plant whole "
              "(hit 1.00, score -2733.07) in 1042.9 s at 1024 restarts, on the same plant model the corpus rows use.  "
              "Sixteen was the first length with no key-independent statistic behind it (K-INST-156) and had never been "
              "read on the corpus, so this measurement is what gives that read a stated power rather than a hope.",
         detail="Measured before the corpus pass rather than after, which is the order this map keeps having to relearn: "
                "the keyskip episode closed a family with an instrument of power 0.000, and the stopped eight-window "
                "sweep re-derived a verdict the ledger held.  The price is worth recording too - 17.4 minutes a block at "
                "this length, so 56 blocks is sixteen hours of one core, and at eighteen the same ladder fails outright "
                "at 64 restarts (K-INST-119), which is where this instrument stops being affordable rather than where it "
                "stops working.",
         evidence=["analysis/lane_503_gaps.log", "analysis/lane_503_em_climb.py"],
         exp="EXP-534-REACH-16"),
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
    # the file those claims pin legitimately grew by this measurement
    for cid in ("K-INST-119", "K-INST-120", "K-INST-125"):
        subprocess.run(["python3", "analysis/repin.py", cid, "analysis/lane_503_em_climb.json"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
