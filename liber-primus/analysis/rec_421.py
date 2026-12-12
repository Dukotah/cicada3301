"""Record lane 463: the transposition search, its false start, and the empty answer."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-458-TRANSPOSITION-SEARCH", lane="463",
         question="K-INST-78 could only test a decode for English frequencies, and a transposition placed outside "
                  "the additive layer leaves a uniform histogram, so no decode carries that signature.  Can a search "
                  "over column orders find such a layer instead of testing for one?",
         method="For every width from three to six and every order of its columns - 870 un-transpositions per block "
                "- the block is un-transposed, the per-class shift is solved by unigram, the result is decoded and "
                "scored with the rune quadgram table.  The true order should read like English and every other order "
                "like noise; the null is the spread of that statistic over the 870 orders of the same block.  Power: a "
                "Markov passage enciphered with a period-w key and then transposed at width four and at width six.",
         result="Powered and empty.  Both plants come back with the true width and the true column order first, at "
                "z = -18.68 and -18.45 - exactly the cleartext's own score, about thirty-five permutation standard "
                "deviations above the mean of the wrong orders.  On the corpus the best block reaches 4.70 standard "
                "deviations of its own order distribution (page 30), the median block 3.39, with z between -23.2 and "
                "-24.5 against permutation means of -24.7 to -25.2 and spreads of 0.18 to 0.26 - which is what the "
                "maximum over 870 orders produces when nothing is there.  The first version of the search used the "
                "class index of coincidence as its statistic and had a spread of exactly zero across the orders: when "
                "the transposition width equals the key period, every column is one key class whatever the order, so "
                "the statistic is symmetric in the segments and cannot discriminate at all.",
         verdict="negative", artifact="analysis/lane_463_transposition_search.json"),
]

CLAIMS = [
    dict(id="K-INST-79", section="3. Instruments and their limits", lane="463", epistemic="established",
         text="No unsolved block is a columnar transposition of width three to six of a text enciphered with a key of "
              "the same period: over 870 column orders per width and block the best decode of any block reaches 4.70 "
              "standard deviations of its own order distribution (median 3.39), where a planted transposition of width "
              "four and of width six is recovered exactly at about thirty-five.",
         detail="The instrument is the one K-INST-78 said was missing - a search, not a test - and it was only "
                "possible after the first attempt failed informatively: the per-class index of coincidence is "
                "invariant under the column order, because when width equals key period each column is a single key "
                "class, so that statistic has a spread of zero and cannot discriminate.  Only an order-sensitive "
                "statistic can, which means solving a key and reading the resulting text.  What the lane does not "
                "cover: a width above six, a key period different from the width, a transposition that is not "
                "columnar (a route, a spiral, a rail fence), and two transpositions at once.",
         evidence=["analysis/lane_463_transposition_search.json"], exp="EXP-458-TRANSPOSITION-SEARCH"),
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
