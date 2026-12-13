"""Record the first corpus read through the mechanism-faithful decoder, and decline to read its shuffle comparison."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-531-MASKED-CORPUS", lane="526",
         question="What does the corpus read at twelve through the mechanism-faithful masked repair decoder, and does a "
                  "shuffle comparison of that read mean anything?",
         method="For each of the 56 unsolved blocks take the best twelve-rune key the corpus lanes stored, decode with "
                "lane 514's masked repair Viterbi, and score per window.  Then decode five shuffles of each block with "
                "the same key, as an evaluation null.",
         result="masked scores run -13.17 to -13.81 per window (mean -13.6463, median -13.6962) and not one of the 56 "
                "comes within a nat of a genuine plaintext page's -11.35, so the mechanism-faithful decoder does not "
                "change the corpus picture.  The shuffle comparison reads 46 of 56 above their null's maximum with a mean "
                "excess of +0.0947, and that number is an artefact: the key was fitted to the unshuffled block, so it "
                "carries a selection advantage of the wrong sign.  The valid null searches the shuffle (K-INST-114), "
                "which this lane does not do.",
         verdict="negative", artifact="analysis/lane_526_masked_corpus.json"),
]

CLAIMS = [
    dict(id="K-INST-158", section="3. Instruments and their limits", lane="526", epistemic="established",
         text="The corpus at twelve has now been read with the mechanism-faithful masked repair decoder, and it reads as "
              "noise: at the best stored key per block the 56 unsolved blocks score -13.17 to -13.81 quadgram "
              "log-probability per window (mean -13.6463, median -13.6962), and none is within a nat of a genuine "
              "plaintext page's -11.35.  So switching from the free alignment (K-INST-157) to the exact inverse of the "
              "chosen mechanism does not move the corpus.",
         detail="Also recorded is what this lane's shuffle comparison must not be used for: 46 of 56 blocks score above "
                "their own shuffle's maximum, which looks like signal and is selection, because the key was fitted to "
                "the unshuffled block before being applied to the shuffles.  The matched null for a fitted key has to "
                "search the shuffle the same way it searched the block (K-INST-114, K-INST-141) - evaluation-only nulls "
                "are the trap that made the corpus's medians look like a null artefact once already.  Kept in the record "
                "rather than deleted because it is a live example of the mistake, with the number that makes it "
                "attractive.",
         evidence=["analysis/lane_526_masked_corpus.py", "analysis/lane_526_masked_corpus.json"],
         exp="EXP-531-MASKED-CORPUS"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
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
