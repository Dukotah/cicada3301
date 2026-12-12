"""Freeze the running transposition scan's state and point K-EX-44 at the frozen copy."""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.join(HERE, "lane_465_transposition_refined.json")
SNAP = os.path.join(HERE, "lane_465_transposition_snapshot.json")
LED = ["python3", "analysis/map_ledger.py"]


def main():
    shutil.copyfile(LIVE, SNAP)
    d = json.load(open(SNAP))
    print("frozen: %d blocks, %d nulls, plants %s"
          % (len(d.get("blocks", {})), len(d.get("null", {})),
             {k: v.get("found") for k, v in d.get("plant", {}).items()}))
    print("sha256", hashlib.sha256(open(SNAP, "rb").read()).hexdigest()[:16])
    subprocess.run(LED + ["attach", "--id", "K-EX-44", "--evidence",
                          "analysis/lane_465_transposition_snapshot.json", "--replace"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
