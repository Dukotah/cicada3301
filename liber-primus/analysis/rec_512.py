"""Record intake 6's addendum as reproduced here: the power of the retention test, and the continuous-offset read."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-540-RETENTION-POWER", lane="540",
         question="The retention homogeneity test is not significant, but could it have been? How much page-to-page "
                  "scatter in retention is it able to see at all?",
         method="Parametric power study on the book's own block sizes: 56 unsolved blocks with their pair counts from "
                "lane_509_doublets.json, pooled retention 0.1965, per-block retention drawn from a normal with scatter s, "
                "doublet counts drawn binomial, Pearson chi-square computed against the pooled suppressed rate and compared "
                "with the 5 per cent critical value at 55 degrees of freedom (73.3, from 200 000 simulated null draws). "
                "2000 replications per scatter.",
         result="detection 0.1 % at s = 0, 0.0 % at 0.025, 0.8 % at 0.05, 3.5 % at 0.075, 13.3 % at 0.10, 60.1 % at 0.15 "
                "and 90.4 % at 0.20, with mean chi-square 42.9 rising to 98.4. The test is at chance under its null and "
                "blind below about 0.10: a page-to-page scatter of 0.08 would be missed four times in five.",
         verdict="negative", artifact="analysis/lane_540_retention_power.json"),
    dict(id="EXP-539-CONTINUOUS", lane="539",
         question="Under a continuous stream a page's key index is everything consumed before it - thousands of runes, not "
                  "a phase. Does reading the corpus at those offsets find anything the per-page read cannot?",
         method="Cumulative rune counts over the unsolved blocks in book order (16:0, 17:262, 18:528, 19:729, 20:946, body "
                "12 899) become the slice for each block's family stream. Four families, seeds 0-5, two modes - page "
                "(offset 0, what lanes 520 and 536 test) and cont (cumulative) - 432 cells, each judged against a plant at "
                "the block's own length. Power is offset-invariant (K-INST-179), so a plant at offset 0 certifies the "
                "decoder at any slice.",
         result="432 cells, every one null. Page mode: minimum gap 2.1672, median 2.5026. Continuous mode: minimum gap "
                "2.2099, median 2.4981. The continuous reading is *no better* than the per-page one, and its best cell "
                "(30/py27 at offset 3466) is further from the bar than the page mode's (31/mt19937 at offset 0), so the two "
                "readings are indistinguishable on this data rather than one being untested.",
         verdict="negative", artifact="analysis/lane_539_continuous_offset.json"),
]

CLAIMS = [
    dict(id="K-INST-191", section="3. Instruments and their limits", lane="540", epistemic="established",
         text="The retention homogeneity test cannot exclude page-to-page scatter below about 0.10: on the book's own 56 "
              "block sizes, at the 5 per cent critical value of 73.3 on 55 degrees of freedom, detection is 0.8 % at "
              "scatter 0.05, 3.5 % at 0.075, 13.3 % at 0.10 and only reaches 60.1 % at 0.15 (mean chi-square 42.9 rising "
              "to 78.3). So K-STAT-23's one global coin holds as a statement about the pooled mean, and says nothing about "
              "page-to-page constancy.",
         detail="This is the bound the corrected chi-square of K-INST-178 needed and did not carry: fixing the reference "
                "rate made the test valid, and this measures what a valid version can see. It does not reopen the per-block "
                "prior that K-INST-142 proposed - that prior needed variation *far beyond* binomial noise and the scatter "
                "this test could miss is bounded at about a tenth of the pooled 0.1965, which is not a fingerprint channel "
                "worth a decoder. What it does change is the wording: 'one global coin' becomes 'one global mean, with "
                "cross-page scatter unmeasured below 0.10', and the honest use of retention in a candidate ranking is as a "
                "mean-matching check rather than as a per-page discriminator.",
         evidence=["analysis/lane_540_retention_power.py", "analysis/lane_540_retention_power.json",
                   "analysis/lane_509_doublets.json"], exp="EXP-540-RETENTION-POWER"),
    dict(id="K-INST-192", section="3. Instruments and their limits", lane="539", epistemic="bounded",
         text="Reading the corpus at the offsets continuity actually implies finds nothing, and does not beat the per-page "
              "read: 432 cells over four families, seeds 0-5 and two modes, every one null, with page mode's minimum gap "
              "2.1672 (median 2.5026) against continuous mode's 2.2099 (median 2.4981). The cumulative offsets used are "
              "0, 262, 528, 729 and 946 for blocks 16-20, running to 12 899 for the body. Bounded by the key set: four "
              "families at six seeds each.",
         detail="This closes the plan's oldest I1 row in the form it could afford, and it closes it in the direction the "
                "row's own argument predicted *would not* happen: the argument for continuity was that a per-page search is "
                "blind to a key that continues across a boundary, so a continuous read should find something a page read "
                "misses. It does not - the two modes are indistinguishable, and the page mode's best cell is marginally "
                "closer to its bar. What remains open is only the joint decode of the whole body with one cursor (one DP "
                "pass per family and seed over 12 899 positions), which differs from this lane in that it forbids a restart "
                "at a page boundary *inside* the search rather than by choosing an offset in advance; the offset chosen "
                "here assumes zero repairs of drift accumulation, and repairs do consume stream positions.",
         evidence=["analysis/lane_539_continuous_offset.py", "analysis/lane_539_continuous_offset.json"],
         exp="EXP-539-CONTINUOUS"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                              "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                              "--lane", str(e["lane"])], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["promote", "--id", "K-STAT-23", "--to", "bounded",
                          "--reason", "K-INST-191 measures what a valid homogeneity test can see: detection is under 1 % "
                                      "at cross-page scatter 0.05 and 13 % at 0.10, so the test supports one global mean "
                                      "and cannot support page-invariance. The claim's own numbers are untouched.",
                          "--evidence", "analysis/lane_540_retention_power.json"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    subprocess.run(LED + ["check"], check=True)


if __name__ == "__main__":
    main()
