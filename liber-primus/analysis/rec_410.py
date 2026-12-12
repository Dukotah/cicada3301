"""Record lane 455: the aligned key survives a small unknown offset, and the corpus still has nothing."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-450-SMALL-OFFSET-KEY", lane="455",
         question="K-INST-70 assumes every page starts exactly at the key's first rune; K-INST-69 allows any offset "
                  "but pays for it with the phase.  What about the compromise a page-by-page encipherer would "
                  "actually produce - the key restarts on every page, but up to four runes in?",
         method="The aligned M step was wrapped in an EM over per-block offsets restricted to 0-4 runes, four starts, "
                "at fourteen lengths from 7 to 250.  Power: corpus-scale plants at L=30 and L=120 whose per-block "
                "offsets are drawn from the same small window.  Null: the identical machinery on blocks shuffled "
                "individually.",
         result="Nothing.  Both plants come back with the key recovered exactly (hit 1.00, coverage 0.0705 and "
                "0.0797 equal to the true readings, likelihood -38 727 against nulls near -41 700 and -41 100, a "
                "separation of about 2 600 nats).  The corpus moves by -54.8 to +73.1 nats against its matched nulls "
                "across the fourteen lengths - a fortieth of the plant's separation - and its coverage never exceeds "
                "0.0051.  The fitted offsets for the corpus are spread evenly over 0-4 (for example 10/10/15/13/8 at "
                "L=60), which is what a search that has nothing to find produces.",
         verdict="negative", artifact="analysis/lane_455_small_offset.json"),
]

CLAIMS = [
    dict(id="K-INST-72", section="3. Instruments and their limits", lane="455", epistemic="established",
         text="A key of period 7 to 250 that restarts on every unsolved page and may begin up to four runes in is "
              "excluded on the same evidence as the exactly-aligned key: the instrument recovers planted keys "
              "completely at L=30 and L=120 (coverage equal to the true reading), and the corpus never departs from "
              "its matched null by more than 73 nats against a plant separation of 2 600.",
         detail="This closes the loophole K-INST-70 left open - that a page might start a rune or two into the key - "
                "and it does so without losing the corpus-wide pooling that makes long periods testable at all.  What "
                "stays open: a key that changes between pages by more than an offset (K-INST-69 covers up to eighty "
                "runes of unknown offset; beyond that the phase cannot be found), and any non-additive construction.",
         evidence=["analysis/lane_455_small_offset.json"], exp="EXP-450-SMALL-OFFSET-KEY"),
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
