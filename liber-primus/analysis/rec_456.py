"""Pin the resumed sweep to a frozen snapshot, and record what a second measurement added: the rate moves with the load."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"
SNAP = "analysis/lane_502_resume_snapshot.json"

CLAIMS = [
    dict(id="K-INST-118", section="3. Instruments and their limits", lane="502", epistemic="established",
         text="The deletion-class lane's throughput is set by what else the machine is doing: measured twice against its "
              "own checkpoint ninety seconds apart, it ran 1 572 864 seeds in 90 s (17 467 a second) with two corpus "
              "climbs alongside it and 1 441 792 seeds in 90 s (16 019 a second) with three, so sixty hours is the right "
              "order for the remaining 3.78e9 seeds and any figure quoted to four digits is noise.",
         detail="Both measurements read the checkpoint's next field rather than the log, because the log's rate column "
                "reports per-chunk figures up to 1.3e7/s - a thousandfold overstatement that would make the epoch look "
                "like minutes of work (K-INST-117).  Recorded so that a later reader sizing a decision on this lane (a "
                "second family, a longer window, a wider step set) knows what a day of GPU actually buys here.",
         evidence=[SNAP]),
]


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    subprocess.run(LED + ["attach", "--id", "K-INST-117", "--replace", "--evidence", SNAP,
                          "--evidence", "analysis/sweep_queue.py"], check=True)
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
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
