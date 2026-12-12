"""Record the clean-map audit claim under a free id (K-AUD-09).

The first attempt reused K-AUD-08, which the ledger already held for an unrelated audit of K-COR-46's
wording, so the guard fired and the clean-map claim was never written.  The guard here matches an
exact id in the ledger rather than a substring of a fuzzy search, so a collision cannot pass silently
and an absent claim cannot be mistaken for a present one.
"""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    out = set()
    for line in open(LEDGER, encoding="utf-8"):
        line = line.strip()
        if line:
            out.add(json.loads(line)["id"])
    return out


CLAIMS = [
    dict(id="K-AUD-09", section="6. Audits", lane="443", epistemic="established",
         text="The map's integrity check is clean: 497 records, 293 claims, 204 experiments, no problems - after three "
              "drifted pins were refreshed, two live artifacts were cited through frozen snapshots, and three "
              "imported claims with no artifact in this tree were demoted to unverified rather than carried as "
              "established.",
         detail="The three demoted claims are K-EX-05 (glibc random()%29 over the full 2^32 seeds), K-EX-06 (PHP "
                "mt_rand over 379 million seeds) and K-GEN-09 (the upstream aggregate of 8.2e11 generator streams); "
                "each came from the original ledger and none can be reproduced from anything here, so each is now "
                "marked unverified with the reason recorded.  The two snapshots are "
                "analysis/lane_426_extremal_7pages.json for K-INST-55 and analysis/lane_422_page_table_snapshot.json "
                "for K-INST-52, so the live tables stay free to grow as the campaigns advance.  The discipline this "
                "makes explicit: a claim's strength is what this tree can check, and an imported figure is cited as "
                "imported.",
         evidence=["analysis/map-ledger.jsonl", "analysis/amend_052.py"], exp="EXP-443-LEDGER-CLEAN"),
]


def main():
    have = ids()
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
    for verb in (["build"], None):
        if verb is None:
            subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
        else:
            subprocess.run(LED + verb, check=True)
    check = subprocess.run(LED + ["check"], capture_output=True, text=True)
    print(check.stdout[-800:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
