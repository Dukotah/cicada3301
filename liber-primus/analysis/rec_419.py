"""Freeze the running order-four scan's state and point K-EX-43 at the frozen copy.

K-EX-43 was pinned to analysis/lane_460_order4_filter.json, which the background scan rewrites every
time a block finishes, so the pin drifts by construction - the same live-artifact fault the audit of
map 089 repaired for two other claims.  The fix is the same: the claim cites a snapshot, and the live
table stays free to grow until the campaign is done and a final claim can cite a final snapshot.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.join(HERE, "lane_460_order4_filter.json")
SNAP = os.path.join(HERE, "lane_460_order4_snapshot.json")
LED = ["python3", "analysis/map_ledger.py"]


def main():
    shutil.copyfile(LIVE, SNAP)
    d = json.load(open(SNAP))
    print("frozen: %d blocks, plant %s" % (len(d.get("blocks", {})), d.get("plant", {}).get("top_is_truth")))
    print("sha256", hashlib.sha256(open(SNAP, "rb").read()).hexdigest()[:16])
    subprocess.run(LED + ["attach", "--id", "K-EX-43", "--evidence", "analysis/lane_460_order4_snapshot.json",
                          "--replace"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
