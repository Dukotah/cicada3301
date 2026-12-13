"""Record the queue's own failure and its fix, then repin the claim that names sweep_queue.py as evidence."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


CLAIMS = [
    dict(id="K-INST-122", section="3. Instruments and their limits", lane="502", epistemic="established",
         text="A sweep queue that reads a live checkpoint must retry: the deletion sweep writes "
              "analysis/gl_vdelete.json in place after every chunk while the queue polls it every thirty seconds, and one "
              "read that landed mid-write raised json.JSONDecodeError and killed the whole queue at 571 940 864 seeds - "
              "13.3 per cent of the epoch - leaving the GPU idle.  The loader now retries six times at a quarter second "
              "before giving up, and a queue that cannot read an existing checkpoint refuses to restart the epoch from "
              "zero instead of silently beginning again at seed 0.",
         detail="Worth a claim because nothing in the map's health rules covered it: K-INST-14 says watch the checkpoint's "
                "mtime and K-INST-19 says a wedged lane returns zeros, but this was neither - the lane was healthy and the "
                "observer was the failure.  The generalisation is the one the map keeps relearning: the monitor shares a "
                "file with the thing it monitors, so the monitor has to be written for a partially written file.  The "
                "epoch resumed from its checkpoint after the plant gate recovered, at 13.34 per cent.",
         evidence=["analysis/sweep_queue.py", "analysis/fix_sweep_queue_partial_read.py"]),
]


def main():
    have = ids()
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
    subprocess.run(["python3", "analysis/repin.py", "K-INST-117", "analysis/sweep_queue.py"], check=True)
    subprocess.run(["python3", "analysis/repin.py", "K-INST-122", "analysis/sweep_queue.py"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
