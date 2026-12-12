"""Record lane 456: the linear-filter family - ciphers chained from their own ciphertext - is empty."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-451-LINEAR-FILTER", lane="456",
         question="Is any unsolved block the output of a cipher whose key rune is a short linear function of its own "
                  "preceding ciphertext runes - cipher-block chaining, the classical running sum, or a first- or "
                  "second-order variant?  Every screen in this map has assumed the keystream is independent of the "
                  "text it encrypts.",
         method="For each block the family p_i = c_i - a1 c_{i-1} - a2 c_{i-2} - a3 c_{i-3} - b (mod 29) was "
                "enumerated - 29 + 29^2 + 29^3 filters, each with 29 constants, 731 859 decodes of the block - ranked "
                "by the best shift under a unigram score (one histogram and a 29x29 product per filter) and the best "
                "two hundred re-scored with the rune quadgram table, standardised against the null of "
                "analysis/lane_371_quadgram_screen.json.  Power: a 240-rune English passage enciphered by the chain "
                "c_i = p_i + c_{i-1}, where the search has to put the true filter on top.  Control: eight shuffled "
                "240-rune blocks, plus two length-matched shuffles for each of the short pages whose fewer windows "
                "widen the spread.",
         result="Empty, and empty at the right height.  The plant's true filter (a1 = 1, b = 0) comes back first, "
                "z = -19.01.  The corpus never comes near it: the best of the 56 blocks is -23.06 on page 65, whose "
                "two length-matched nulls are -22.47 and -23.37, so the block is not even better than its own "
                "shuffle; pages 67, 69, 71 and 72 sit within 0.3 units of their matched nulls too, and the eight "
                "240-rune nulls run -24.10 to -24.54.  Lexicon coverage is not a usable discriminator here - a "
                "correct decode of the Markov plant covers 0.043 of the lexicon, the same as the corpus's best "
                "filters - which is why the separation is read off the quadgram scale.",
         verdict="negative", artifact="analysis/lane_456_linear_filter.json"),
]

CLAIMS = [
    dict(id="K-INST-73", section="3. Instruments and their limits", lane="456", epistemic="established",
         text="No unsolved block is a short linear filter of its own ciphertext: over 731 859 filters per block - "
              "orders one to three with any constant, which includes cipher-block chaining and the classical running "
              "sum - the best decode of the corpus (z = -23.06) is at the level of that block's own shuffle "
              "(-22.47, -23.37), while a planted chained passage is recovered with the true filter on top at "
              "z = -19.01.",
         detail="This is the map's first instrument for a family in which the key depends on the text, and it is "
                "the first new non-additive family the map has been able to exclude with a measured plant.  The "
                "margin is four quadgram units and the search is exhaustive over the family, not a climb, so the "
                "negative is bounded rather than open.  What it does not cover: filters of order four or more (29^4 "
                "filters is out of reach of the unigram pre-rank), a filter whose coefficients change with position, "
                "and chaining from the plaintext, which K-COR-51 already excluded up to lag thirty.",
         evidence=["analysis/lane_456_linear_filter.json"], exp="EXP-451-LINEAR-FILTER"),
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
