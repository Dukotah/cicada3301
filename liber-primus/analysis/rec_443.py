"""Record lane 490: every instrument's per-block ranking, correlated and combined."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-485-BLOCK-CONSENSUS", lane="490",
         question="The map now has seven instrument passes over the corpus - the eight-window path excess at key "
                  "lengths six, seven, eight and ten, the zero-inclusive model likelihood per window, the thirteen-rune "
                  "score and part of the sixteen-rune likelihood.  Does any block rise on all of them, as a block with a "
                  "key should, and how much do their per-block rankings agree at all?",
         method="The artifacts are read and nothing is re-run: each pass is turned into a rank over the blocks it "
                "covers, the ranks are averaged, and every pair of passes is correlated over the blocks they share.",
         result="The rankings barely agree, and the blocks that rise are the short ones.  Pairwise correlations run "
                "-0.10 to +0.31 with most near +0.05 (sixteen is too partial to correlate), and by mean rank the top "
                "blocks are page 38 (13.67), page 71 (14.00), page 69 (14.50) and page 67 (15.60) - 131, 76, 179 and 92 "
                "runes, which is K-INST-76's length effect rather than a signal.  No block ranks near the top on every "
                "pass; the best individual ranks belong to different pages on different instruments.",
         verdict="negative", artifact="analysis/lane_490_consensus_blocks.json"),
]

CLAIMS = [
    dict(id="K-INST-104", section="3. Instruments and their limits", lane="490", epistemic="established",
         text="The map's seven instrument passes over the corpus do not agree about which block is most promising: "
              "pairwise rank correlations run -0.10 to +0.31, most near +0.05, and the blocks that rise on the mean "
              "rank - pages 38, 71, 69 and 67, at 131, 76, 179 and 92 runes - are the short ones whose maxima are set "
              "by their length.  A block carrying a key would rank near the top on every pass, and none does.",
         detail="Two things follow.  First, this is K-INST-89's lesson at the corpus level: a single instrument's top "
                "block is not a candidate, because the per-block ranking is noise-dominated - which retires the habit "
                "of quoting page 71 or page 48 as interesting on the strength of one screen.  Second, the consensus "
                "ranking is itself weak evidence, precisely because the passes are so nearly independent; what makes "
                "it worth doing is that a real key is the one thing that would correlate them.",
         evidence=["analysis/lane_490_consensus_blocks.json", "analysis/lane_490_consensus_blocks.py"],
         exp="EXP-485-BLOCK-CONSENSUS"),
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
