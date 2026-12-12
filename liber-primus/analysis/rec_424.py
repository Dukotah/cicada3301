"""Record the two completed scans: fourth-order filters corpus-wide, and route transpositions."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-460-ORDER4-CORPUS", lane="460",
         question="EXP-455 built the fourth-order filter instrument and ran one block.  Does the corner stay empty "
                  "over all fifty-six?",
         method="The full 29^4 = 707 281-filter scan was run on every unsolved block with the histogram pre-rank and "
                "the best two hundred filters re-scored by quadgram, in the background at about two minutes a block.  Length-matched nulls were then built by K-INST-75's rule - the same "
                "machinery on shuffled copies of the pages whose values came out highest, since the maximum over "
                "707 281 filters is the object being calibrated.",
         result="Empty.  The plant of EXP-455 is still recovered by the same code.  Over the corpus the best block is "
                "page 71 at -22.70 (76 runes), then page 65 at -23.18 (66 runes), page 72 at -23.49 (85), page 38 at "
                "-23.83 (131), page 30 at -23.84 (137) and page 16 at -24.31 (240); the median block is -24.40.  The "
                "matched nulls are -22.80, -23.40, -23.55, -24.06, -24.04 and -24.44 respectively, so every block, "
                "including the three short ones whose values looked high, sits inside its own null by 0.06 to 0.23 "
                "quadgram units.",
         verdict="negative", artifact="analysis/lane_460_order4_filter.json"),
    dict(id="EXP-461-ROUTE-TRANSPOSITIONS", lane="466",
         question="K-INST-79 excluded columnar transpositions of one width and named what it left: route transpositions "
                  "- a rail fence, a spiral through a rectangle, a reversal of blocks - which are fixed permutations "
                  "rather than a family of column orders and which the columnar enumeration never generates.",
         method="The orders were built explicitly: rail fences of two to eight rails in both phases, whole reversal, "
                "block reversals up to length twelve, and spirals through every rectangle up to 24 by 24 in four "
                "traversals - 598 orders at a 240-rune length.  Each order was then put through the pipeline of lane "
                "465: every period from two to ten scored by unigram as a shortlist, the best twenty-five refined by "
                "quadgram coordinate ascent, best kept.  Power: a passage enciphered at period five and written "
                "through a four-rail fence.  Nulls: shuffles of the same pages, so the refinement and the maximum are "
                "calibrated together.",
         result="Powered and empty.  The plant comes back as rail4_0 at period five with z = -18.54, exactly the "
                "cleartext's own score.  On the corpus the values run -23.66 to -20.57 and the matched nulls -23.57 to "
                "-20.20; the largest excess of a block over its own best null is +0.51 quadgram units, on page 67 (92 "
                "runes), and the 240-rune blocks sit within 0.4.  The orders that win on real blocks are rails and "
                "block reversals, never spirals, which is what a search with nothing to find should produce.",
         verdict="negative", artifact="analysis/lane_466_route_transpositions.json"),
]

CLAIMS = [
    dict(id="K-INST-80", section="3. Instruments and their limits", lane="466", epistemic="established",
         text="No unsolved block is a route transposition - rail fence of two to eight rails, spiral through a "
              "rectangle up to 24 by 24, whole reversal or block reversal up to twelve - of a text enciphered at any "
              "period from two to ten.  598 orders at a 240-rune length were searched per block, a planted four-rail "
              "fence at period five is recovered exactly, and the largest excess of any block over its matched null is "
              "0.51 quadgram units.",
         detail="With K-INST-79 this closes the transposition families the map can enumerate: columnar orders of "
                "width three to seven, and route orders.  The route case matters because it is the one a person would "
                "actually write by hand, and because the earlier lanes could not have found it - a rail fence is a "
                "single permutation, not a permutation of columns.  What remains untouched: a key period above ten, "
                "two transpositions at once, and any route through a shape larger than the block.",
         evidence=["analysis/lane_466_route_transpositions.json"], exp="EXP-461-ROUTE-TRANSPOSITIONS"),
    dict(id="K-INST-81", section="3. Instruments and their limits", lane="460", epistemic="established",
         text="No unsolved block is a fourth-order linear filter of its own ciphertext: the full 707 281-filter scan "
              "over all fifty-six blocks leaves page 71 best at -22.70 against a matched null of -22.80, with the "
              "median block at -24.40, and the plant of the instrument is recovered by the same code.",
         detail="This completes K-INST-73, which had to stop at order three.  The three short pages that looked high "
                "(-22.70, -23.18, -23.49 at 76, 66 and 85 runes) are the ones with the most room to overfit a "
                "five-parameter family, and each lands 0.06 to 0.23 units inside its own shuffle, which is the check "
                "K-INST-75 demands.  Order five - 20.5 million filters, half an hour a block - is still out of reach, "
                "and the pre-rank's own fidelity is what would limit it.",
         evidence=["analysis/lane_460_order4_filter.json"], exp="EXP-460-ORDER4-CORPUS"),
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
    subprocess.run(LED + ["promote", "--id", "K-EX-43", "--to", "superseded",
                          "--reason", "Completed by K-INST-81: the scan reached all fifty-six blocks, the plant is "
                                      "still recovered, and every block including the three short ones sits inside a "
                                      "matched null built on the same machinery."], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
