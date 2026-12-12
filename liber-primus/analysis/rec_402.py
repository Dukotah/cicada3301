"""Record the audit that brought the map's own integrity check to zero problems."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-443-LEDGER-CLEAN", lane="443",
         question="What does the map's own integrity check still complain about, and is every complaint either repaired or "
                  "earned?",
         method="The ledger's check was run and each item taken in turn: pins whose evidence files have legitimately changed, "
                "live artifacts that are rewritten every time a campaign advances, and claims that carry no artifact at all.  "
                "Changed pins were refreshed against the files they name; live artifacts were replaced by frozen snapshots "
                "with their own hashes (analysis/amend_055.py, analysis/amend_052.py) so that a running table can grow "
                "without breaking a claim; and claims with no artifact in this tree were demoted rather than carried at a "
                "strength they cannot support.",
         result="Zero problems for the first time.  Three pins were refreshed (K-COR-12 and K-STAT-11 against the segmentation "
                "lane, K-STAT-18 against the ordering lane), two claims were moved to frozen snapshots (K-INST-55 and "
                "K-INST-52), and three imported claims were demoted to unverified: K-EX-05 (glibc random()%29 over 2^32 "
                "seeds), K-EX-06 (PHP mt_rand over 379 million) and K-GEN-09 (the upstream generator aggregate of 8.2e11 "
                "streams) - none of which has an artifact in this tree, so each can be cited as upstream work and not as "
                "something this map has verified.  The ledger now holds 496 records, 293 claims and 203 experiments, and its "
                "check returns nothing.",
         verdict="pass", artifact="analysis/map-ledger.jsonl"),
]

CLAIMS = [
    dict(id="K-AUD-08", section="6. Audits", lane="443", epistemic="established",
         text="The map's integrity check is clean: 496 records, 293 claims, 203 experiments, no problems - after three "
              "drifted pins were refreshed, two live artifacts were cited through frozen snapshots, and three imported "
              "claims with no artifact in this tree were demoted to unverified rather than carried as established.",
         detail="The three demoted claims are K-EX-05 (glibc random()%29 over the full 2^32 seeds), K-EX-06 (PHP mt_rand "
                "over 379 million seeds) and K-GEN-09 (the upstream aggregate of 8.2e11 generator streams); each came from "
                "the original ledger and none can be reproduced from anything here, so each is now marked unverified with "
                "the reason recorded.  The two snapshots are analysis/lane_426_extremal_7pages.json for K-INST-55 and "
                "analysis/lane_422_page_table_snapshot.json for K-INST-52, so the live tables remain free to grow as the "
                "campaigns advance.  The discipline this makes explicit: a claim's strength is what this tree can check, and "
                "an imported figure is cited as imported.",
         evidence=["analysis/map-ledger.jsonl", "analysis/amend_052.py"], exp="EXP-443-LEDGER-CLEAN"),
]


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS:
        if has(c["id"]):
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
