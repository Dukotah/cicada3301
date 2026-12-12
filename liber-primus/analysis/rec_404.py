"""Rewrite K-AUD-09 so it does not cite the ledger it lives in, and cite a frozen snapshot instead.

The first wording pinned analysis/map-ledger.jsonl as its own evidence, which can never hold: every
re-pin changes the ledger, so the pin is stale the moment it is written.  A claim about the map's
integrity has to be anchored in something that does not move, so this writes a snapshot of the facts
the claim asserts (record counts, the three demotions, the two frozen evidence files) and points the
claim at that.  The counts also leave the claim text, so the record cannot drift out of date as the
campaigns keep appending experiments.
"""
import hashlib
import json
import subprocess
import sys

LEDGER = "analysis/map-ledger.jsonl"
SNAP = "analysis/lane_447_audit_snapshot.json"
DEMOTED = ["K-EX-05", "K-EX-06", "K-GEN-09"]
SNAPSHOTTED = {"K-INST-52": "analysis/lane_422_page_table_snapshot.json",
               "K-INST-55": "analysis/lane_426_extremal_7pages.json"}


def load():
    return [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]


def main():
    recs = load()
    by_id = {r["id"]: r for r in recs}
    check = subprocess.run(["python3", "analysis/map_ledger.py", "check"], capture_output=True, text=True)
    snap = dict(
        ledger_sha256=hashlib.sha256(open(LEDGER, "rb").read()).hexdigest(),
        records=len(recs),
        claims=sum(1 for r in recs if r["kind"] == "claim"),
        experiments=sum(1 for r in recs if r["kind"] == "experiment"),
        check_returncode=check.returncode,
        check_tail=check.stdout.strip().splitlines()[-2:],
        demoted={i: by_id[i].get("epistemic") for i in DEMOTED if i in by_id},
        snapshotted={i: [e.get("path") for e in by_id[i].get("evidence", [])] for i in SNAPSHOTTED if i in by_id},
    )
    with open(SNAP, "w", encoding="utf-8") as fh:
        json.dump(snap, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("snapshot", snap["records"], "records, check rc", check.returncode)

    text = ("The map's own integrity check is clean - no drifted pins, no claim without evidence, no claim cited "
            "after its refutation - after three drifted pins were refreshed, two live artifacts were cited through "
            "frozen snapshots, and three imported claims with no artifact in this tree were demoted to unverified "
            "rather than carried as established.")
    detail = ("The three demoted claims are K-EX-05 (glibc random()%29 over the full 2^32 seeds), K-EX-06 (PHP "
              "mt_rand over 379 million seeds) and K-GEN-09 (the upstream aggregate of 8.2e11 generator streams); "
              "each came from the original ledger and none can be reproduced from anything here, so each is now "
              "marked unverified with the reason recorded.  The two snapshots are "
              "analysis/lane_426_extremal_7pages.json for K-INST-55 and analysis/lane_422_page_table_snapshot.json "
              "for K-INST-52, so the live tables stay free to grow as the campaigns advance.  The discipline this "
              "makes explicit: a claim's strength is what this tree can check, and an imported figure is cited as "
              "imported.  This claim cites " + SNAP + ", not the ledger it lives in, because a pin on the ledger is "
              "stale as soon as it is written.")

    changed = False
    for r in recs:
        if r["id"] != "K-AUD-09":
            continue
        r["text"] = text
        r["detail"] = detail
        r["evidence"] = []
        changed = True
    if not changed:
        print("K-AUD-09 missing")
        return 1
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, sort_keys=True) + "\n")

    subprocess.run(["python3", "analysis/map_ledger.py", "attach", "--id", "K-AUD-09",
                    "--evidence", SNAP, "--replace"], check=True)
    subprocess.run(["python3", "analysis/map_ledger.py", "attach", "--id", "K-AUD-09",
                    "--evidence", "analysis/amend_052.py"], check=True)
    subprocess.run(["python3", "analysis/map_ledger.py", "build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(["python3", "analysis/map_ledger.py", "check"],
                         capture_output=True, text=True).stdout[-400:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
