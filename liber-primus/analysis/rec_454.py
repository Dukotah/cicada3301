"""Record lane 499: key length nine over the corpus, an instrument the power ladder says is worth trusting."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-497-GAPS-CORPUS", lane="499",
         question="Lengths nine, twelve, fourteen and fifteen were never read over the corpus because the power ladder "
                  "at eight restarts decides only nine (K-INST-112: plant whole, hit 1.00).  Where do the fifty-six "
                  "blocks sit at nine, and does the best of them stand out from a shuffle of itself?",
         method="Coordinate ascent on the F-aware likelihood at length nine, eight restarts and three sweeps per block, "
                "each block's best key re-scored, then the four highest blocks read against a shuffle of themselves "
                "searched the same way - the only honest null for a search, per K-INST-114's selection null.",
         result="Nothing.  All fifty-six blocks land between -13.3551 and -12.5266 per window (median -13.2537), the same "
                "level six, seven and eight sit at, and the top blocks are again the short pages: 65 at -12.5266, 71 at "
                "-12.6204, 72 at -12.6992, 67 at -12.7924.  Against a shuffle of themselves the same search buys +0.1904, "
                "+0.0667, +0.0188 and +0.0828 - the largest excess on the whole corpus at any length, and still an order "
                "of magnitude below a plant, which comes back whole at these settings (hit 1.00, likelihood -2662.65).",
         verdict="negative", artifact="analysis/lane_499_gaps_corpus.json"),
]

CLAIMS = [
    dict(id="K-INST-115", section="3. Instruments and their limits", lane="499", epistemic="established",
         text="No unsolved block carries a nine-rune repeating key read with the complete mechanism: the fifty-six blocks "
              "give -13.3551 to -12.5266 per window (median -13.2537), and the four highest - short pages 65, 71, 72, 67 - "
              "hold excesses of only +0.1904, +0.0828, +0.0667 and +0.0188 over a shuffle of themselves searched the same "
              "way, where the length is one the power ladder decides (plant recovered whole, hit 1.00, likelihood -2662.65).",
         detail="This closes the one gap length the instrument can actually answer for.  Twelve, fourteen and fifteen "
                "stay open as questions about the search, not about the book (K-INST-112, K-EX-47).  Worth noting for the "
                "pattern: the highest excess in the corpus moves to whichever short page the length favours - 65 here, as "
                "at eight (K-INST-110) and at six (K-INST-107) - and never approaches a plant.",
         evidence=["analysis/lane_499_gaps_corpus.json", "analysis/lane_499_gaps_corpus.py"],
         exp="EXP-497-GAPS-CORPUS"),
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
