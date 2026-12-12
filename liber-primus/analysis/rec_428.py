"""Record lane 469: the transposition family at the widths where the search is actually powered."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-464-TRANSPOSITION-345", lane="469",
         question="The full scan of lane 465 chose width seven on forty-nine of fifty-six blocks and width three to "
                  "five on none - the signature of a maximum taken where the family is largest, in the region K-EX-45 "
                  "says the search is not powered.  Restricted to the widths where the plants do work, does the "
                  "corpus still say nothing?",
         method="Lane 465's pipeline was re-run with the widths held to three, four and five, every column order of "
                "each, every period from two to ten scored by unigram as a shortlist and the best twenty-five refined "
                "by quadgram coordinate ascent.  Nulls: eight shuffled blocks of two hundred to two hundred forty "
                "runes plus two each for the four short pages, so every compared block has a null of its own length.",
         result="Nothing, and now with power behind it.  Over the fifty-six blocks the values run -23.62 to -20.88 "
                "with a median of -23.37, the sixteen matched nulls run -23.59 to -20.11, and the largest excess of a "
                "block over its own best null is 0.33 quadgram units on page 20.  The search picks width five on thirty "
                "blocks, four on nineteen and three on seven.  Power in this region: a planted width-four period-five "
                "transposition decodes to the cleartext's own score (EXP-459), and width four reaches period fifteen "
                "(EXP-462).",
         verdict="negative", artifact="analysis/lane_469_widths345.json"),
]

CLAIMS = [
    dict(id="K-INST-83", section="3. Instruments and their limits", lane="469", epistemic="established",
         text="No unsolved block is a columnar transposition of width three to five of a text enciphered with a key of "
              "period two to ten: over fifty-six blocks the best decode of each sits within 0.33 quadgram units of its "
              "own matched null, with values from -23.62 to -20.88 against nulls from -23.59 to -20.11.  The family is "
              "powered - a planted width-four period-five transposition decodes to the cleartext's own score and "
              "width four reaches period fifteen.",
         detail="This is the part of K-EX-44 that could be decided, separated from the part that could not.  The "
                "unrestricted scan of lane 465 reported its best values at width seven on forty-nine blocks, which is "
                "where the order count is largest and the plants fail; restricting to widths three to five turns the "
                "same machinery into a powered test of the same hypothesis and the answer does not change.  What stays "
                "bounded is widths six and seven with periods above ten, for the reason K-EX-45 gives: the truth "
                "cannot outrank 719 rivals on a unigram score built from eighteen-rune classes.",
         evidence=["analysis/lane_469_widths345.json"], exp="EXP-464-TRANSPOSITION-345"),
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
    subprocess.run(LED + ["promote", "--id", "K-EX-44", "--to", "superseded",
                          "--reason", "Decided by K-INST-83 for the widths the instrument is powered at (three to "
                                      "five); widths six and seven with long periods remain bounded by K-EX-45."],
                   check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
