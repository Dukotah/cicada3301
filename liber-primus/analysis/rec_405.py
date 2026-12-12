"""Re-freeze the audit snapshot on facts that do not move, then re-pin K-AUD-09 against it.

The first snapshot recorded live counts and the ledger's own hash, which drift every time a campaign
appends an experiment and therefore make the claim stale by construction.  What an audit can honestly
freeze is what it changed: the three demotions with their reasons, and the two evidence files it cited
instead of the live tables.  Those are written here with their hashes, and nothing else.
"""
import hashlib
import json
import subprocess
import sys

LEDGER = "analysis/map-ledger.jsonl"
SNAP = "analysis/lane_447_audit_snapshot.json"
DEMOTED = {"K-EX-05": "glibc random()%29 over 2^32 seeds - no artifact in this tree",
           "K-EX-06": "PHP mt_rand over 379 million seeds - no artifact in this tree",
           "K-GEN-09": "upstream aggregate of 8.2e11 generator streams - no artifact in this tree"}
SNAPSHOTTED = {"K-INST-52": "analysis/lane_422_page_table_snapshot.json",
               "K-INST-55": "analysis/lane_426_extremal_7pages.json"}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    recs = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
    by_id = {r["id"]: r for r in recs}
    for cid in DEMOTED:
        rec = by_id[cid]
        assert rec.get("epistemic") == "unverified", (cid, rec.get("epistemic"))
    for cid, path in SNAPSHOTTED.items():
        cited = [e.get("source") for e in by_id[cid].get("evidence", [])]
        assert path in cited, (cid, cited)
    snap = dict(
        note="frozen facts of the clean-map audit: what it demoted and what it cited instead of live tables",
        demoted=DEMOTED,
        snapshots={cid: dict(path=path, sha256=sha(path)) for cid, path in SNAPSHOTTED.items()},
    )
    with open(SNAP, "w", encoding="utf-8") as fh:
        json.dump(snap, fh, indent=2, sort_keys=True)
        fh.write("\n")
    subprocess.run(["python3", "analysis/map_ledger.py", "attach", "--id", "K-AUD-09",
                    "--evidence", SNAP, "--replace"], check=True)
    subprocess.run(["python3", "analysis/map_ledger.py", "attach", "--id", "K-AUD-09",
                    "--evidence", "analysis/amend_052.py"], check=True)
    subprocess.run(["python3", "analysis/map_ledger.py", "build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    for _ in range(3):
        out = subprocess.run(["python3", "analysis/map_ledger.py", "check"], capture_output=True, text=True).stdout
        print(out.strip() or "(clean)")
        if "problem" in out:
            return 1
        break
    return 0


if __name__ == "__main__":
    sys.exit(main())
