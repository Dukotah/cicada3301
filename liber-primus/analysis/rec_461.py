"""Record lane 505: the register screen, applied to the candidates the map already holds."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-503-REGISTER", lane="505",
         question="K-OPEN-21's point was that a decode collapsing to ten or twelve runes - a number list, a code page, a "
                  "table - would score badly on a model built for prose and would therefore be invisible to every run in "
                  "this map.  Do the candidates the map already holds contain one whose alphabet behaves like a list?",
         method="Every length-twelve candidate found over the corpus (fifty-four of fifty-six keys re-read from their "
                "transliteration; two are ambiguous under a greedy split) decoded with the F-aware model, then three "
                "register statistics: distinct runes, Shannon entropy over the twenty-nine, and the share carried by the "
                "ten commonest.  Controls: three shuffles of each block, read with the same key.",
         result="No candidate behaves like a list.  The extreme case is page 65, the shortest block, with twenty-two of "
                "twenty-nine distinct runes and a top-ten share of 0.682 - and the shuffle of that same block reaches "
                "twenty-four distinct and 0.667, so the page is inside the control's own range.  The long blocks sit at "
                "twenty-nine distinct and entropy 4.6 to 4.7, which is what a badly decoded prose block looks like.",
         verdict="negative", artifact="analysis/lane_505_register.json"),
]

CLAIMS = [
    dict(id="K-INST-124", section="3. Instruments and their limits", lane="505", epistemic="established",
         text="None of the map's candidates is a list: of the fifty-four twelve-rune keys that re-read cleanly, every "
              "decode shows twenty-two to twenty-nine distinct runes out of twenty-nine and a ten-rune share of 0.532 to "
              "0.682, and the extreme case (page 65, the shortest block) is inside the range its own shuffle reaches "
              "(twenty-four distinct, 0.667).  A number list or a code page would collapse to ten or twelve runes and "
              "none does.",
         detail="This does not test the book against a register-aware objective - it only shows that nothing already found "
                "has the signature, so no existing candidate was discarded for the wrong reason.  What it does give the map "
                "is the control: a screen for the register should be read against the shuffle's own numbers (top-ten "
                "share 0.49 to 0.67 on these blocks, twenty-four to twenty-nine distinct runes), because short blocks score "
                "high on every concentration statistic merely by being short.",
         evidence=["analysis/lane_505_register.json", "analysis/lane_505_register.py"],
         exp="EXP-503-REGISTER"),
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
