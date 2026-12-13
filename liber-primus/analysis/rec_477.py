"""Record lane 518: the suppression is real, pooled at 0.197, and per-block overdispersed fivefold with no page trend."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-518-RETENTION", lane="518",
         question="K-STAT-23 read the repeat suppression as one global biased coin.  If it is one coin, per-block retention "
                  "should scatter around 0.197 with binomial noise; if the encipherer tightened it as the book went on, "
                  "retention should trend with page index.  Which is it, and where does the regime begin?",
         method="Retention per block as observed doubles over pairs/29, from lane 509's counts; chi-square of homogeneity across "
                "the fifty-six unsolved blocks and a rank correlation with page index, with the cleartext and solved pages "
                "read the same way as the boundary.",
         result="One number, but not one coin.  The pooled retention is 0.1965 - the map's 0.197 again - while the chi-square is "
                "301.1 on 55 degrees of freedom, 5.47 per dof, so the per-block values vary far beyond binomial noise: they run "
                "from 0.107 (pages 27, 37, 58, 62, 64) to 0.691 (page 72), with 43, 40, 35 and 48 next.  There is no trend in "
                "page order (Spearman +0.150), and the boundary is sharp: the cleartext and solved pages sit at 0.31 to 0.99 "
                "(pages 11, 12, 13, 14, 15, 73) and the unsolved run starts at 0.11 to 0.40 (pages 16 to 20).",
         verdict="pass", artifact="analysis/lane_518_retention.json"),
]

CLAIMS = [
    dict(id="K-INST-142", section="3. Instruments and their limits", lane="518", epistemic="established",
         text="The repeat suppression is real and pooled at 0.1965 over the fifty-six unsolved blocks, but it is not one global "
              "coin: per-block retention runs from 0.107 to 0.691 with a chi-square of 301.1 on 55 degrees of freedom (5.47 per "
              "dof), so it varies far beyond binomial noise, and it shows no trend in page order (Spearman +0.150).  The "
              "boundary between regimes is sharp - cleartext and solved pages hold 0.31 to 0.99, the unsolved run starts at "
              "0.11 to 0.40.",
         detail="What this changes about K-STAT-23: the pooled number stands, the description as a single coin does not, and the "
                "overdispersion has an obvious candidate under the repair model - a surviving doublet happens where the "
                "plaintext difference matches the key difference, so each block's retention depends on its own hidden key's "
                "difference structure, not on the book's.  That makes per-block retention a weak but free fingerprint of a "
                "block's key, and it means a sweep should compare each block against its own matched null rather than against "
                "0.197, which is what K-INST-141 already moved the map to.",
         evidence=["analysis/lane_518_retention.json", "analysis/lane_518_retention.py"],
         exp="EXP-518-RETENTION"),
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
