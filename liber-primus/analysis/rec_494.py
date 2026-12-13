"""Record that 256 restarts is not enough at sixteen: the ladder has two measured points, not one."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    rows = [
        dict(kind="experiment", id="EXP-535-REACH-16-LADDER", lane="528",
             question="Is 256 restarts enough to find a sixteen-rune key, or does that length need 1024?",
             method="The same plant and search as EXP-534, at 256 restarts instead of 1024.",
             result="hit 0.19 in 122.4 s, against hit 1.00 in 1042.9 s at 1024.  So sixteen needs the full thousand: at "
                    "a quarter of the restarts the search recovers a fifth of the key, which is a near miss and not a "
                    "read.",
             verdict="negative", artifact="analysis/lane_503_gaps.log"),
        dict(kind="claim", id="K-INST-162", section="3. Instruments and their limits", lane="528",
             epistemic="established",
             text="Sixteen is reachable only at the top of the ladder: the same plant that comes back whole at 1024 "
                  "restarts (hit 1.00, 1042.9 s) comes back at hit 0.19 in 122.4 s at 256.  So the corpus read at "
                  "sixteen costs 17.4 minutes a block and cannot be shortened without losing its power - a quarter of the "
                  "restarts gives a fifth of the key.",
             detail="Recorded because the tempting economy here is a run that looks like it searched and did not: the "
                    "256-restart result scores -3080 against the 1024-restart -2733, and a per-window comparison of the "
                    "two runs would put both far below the English band while only one of them had the reach to find a "
                    "key at all.  This is the same accounting error as the deletion sweep, which ran at a budget its "
                    "instrument could not use (K-INST-134).",
             evidence=["analysis/lane_503_gaps.log", "analysis/lane_503_em_climb.py"],
             exp="EXP-535-REACH-16-LADDER"),
    ]
    for item in rows:
        if item["id"] in have:
            print("present", item["id"])
            continue
        if item["kind"] == "experiment":
            cmd = LED + ["experiment", "--id", item["id"], "--question", item["question"], "--method", item["method"],
                         "--result", item["result"], "--verdict", item["verdict"], "--artifact", item["artifact"],
                         "--lane", str(item["lane"])]
        else:
            cmd = LED + ["claim", "--id", item["id"], "--section", item["section"], "--lane", str(item["lane"]),
                         "--epistemic", item["epistemic"], "--text", item["text"], "--detail", item["detail"],
                         "--experiment", item["exp"]]
            for ev in item["evidence"]:
                cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", item["id"])
    for cid in ("K-INST-119", "K-INST-120", "K-INST-125", "K-INST-161"):
        subprocess.run(["python3", "analysis/repin.py", cid, "analysis/lane_503_em_climb.json"], check=False)
        subprocess.run(["python3", "analysis/repin.py", cid, "analysis/lane_503_gaps.log"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
