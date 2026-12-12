"""Record the fourth-order filter instrument and its plant; the corpus scan is running and stays bounded."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-455-ORDER4-FILTER", lane="460",
         question="K-INST-73 named order four as the corner it could not reach: 707 281 filters are too many to "
                  "quadgram-score one by one.  Can they be ranked cheaply enough that the corner becomes testable, and "
                  "if so, is it empty?",
         method="The unigram score of a decode is a histogram dot product, so every fourth-order filter "
                "c_i = p_i + a1 c_{i-1} + a2 c_{i-2} + a3 c_{i-3} + a4 c_{i-4} + b is ranked by its best shift in a "
                "single pass: the decode is vectorised across filters in chunks of twenty thousand, one bincount per "
                "chunk gives the histograms, and a 29x29 product gives the best constant.  The best two hundred "
                "filters are then re-scored with the rune quadgram table.  Power: a Markov passage enciphered with "
                "the filter (3, 11, 0, 27) at b = 0 has to survive the pre-rank.",
         result="The instrument works and the plant survives the pre-rank: the true filter (3, 11, 0, 27) comes back "
                "first at z = -17.83 with lexicon coverage 0.065, so the histogram pre-rank keeps the truth.  One "
                "block is finished - page 16 at -24.31 - and the remaining fifty-five are running; at about a minute "
                "a block the whole corpus costs an hour of machine time.  Until it finishes, the fourth-order corner "
                "is bounded rather than excluded, and this record is what the campaign will be measured against.",
         verdict="pass", artifact="analysis/lane_460_order4_filter.json"),
]

CLAIMS = [
    dict(id="K-EX-43", section="3. Instruments and their limits", lane="460", epistemic="bounded",
         text="The fourth-order linear-filter family - 707 281 filters, which K-INST-73 called out of reach - is now "
              "testable: a histogram pre-rank keeps a planted filter (3, 11, 0, 27) on top at z = -17.83, and the "
              "corpus scan costs about a minute a block.  Page 16 is finished at -24.31; the other fifty-five are "
              "running, so the corner is bounded and not yet excluded.",
         detail="The pre-rank is the point of the lane: a decode's unigram score depends only on its histogram, so all "
                "29^4 filters can be ranked by best shift in one vectorised pass and only two hundred decodes need the "
                "quadgram table.  The same trick would reach order five (20.5 million filters, half an hour a block) "
                "if the fourth order comes back clean and anyone wants the corner closed further.",
         evidence=["analysis/lane_460_order4_filter.json"], exp="EXP-455-ORDER4-FILTER"),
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
