"""Record lane 467: how far the period can be pushed, measured, and where the pipeline gives out."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-462-PERIOD20-POWER", lane="467",
         question="Lane 465's family stops at period ten because a class of twenty runes is as short as a unigram "
                  "can be trusted with.  Does the shortlist-and-refine design reach further, and how far?",
         method="The same pipeline - every column order of widths three to seven, every period from two to twenty "
                "scored by unigram as a shortlist, the best twenty-five triples refined by quadgram coordinate ascent "
                "- was run on two plants: width four with period fifteen, and width six with period thirteen.  The "
                "second was then repeated with a wider shortlist of forty and eight refinement sweeps, to see whether "
                "the failure was effort or information.",
         result="Powered at one and not at the other, and more effort does not help.  The width-four period-fifteen "
                "plant - sixteen runes per class - is returned exactly, order and period, at z = -18.82, the "
                "cleartext's own score.  The width-six period-thirteen plant, eighteen runes per class, is not found "
                "at all: with the default twenty-five triples and two sweeps the best decode is -22.25 against a "
                "cleartext of -19.60, and with forty triples and eight sweeps it is -22.24 at width five and period "
                "nineteen.  So the limit is not the effort but which of the seven hundred orders survives the "
                "shortlist: at width six the truth has to beat 719 rivals on a unigram score of eighteen-rune classes, "
                "and it does not.",
         verdict="negative", artifact="analysis/lane_467_period20.json"),
]

CLAIMS = [
    dict(id="K-EX-45", section="3. Instruments and their limits", lane="467", epistemic="bounded",
         text="The columnar transposition search is powered out to period fifteen at width four - a planted "
              "width-four period-fifteen transposition is recovered exactly at the cleartext's score - but not at "
              "width six with period thirteen, where four times the refinement effort recovers nothing.  A corpus "
              "scan of this family is therefore interpretable for widths three to five and not for six and seven.",
         detail="The failure is in the shortlist, not the decider: at width six the true order must beat 719 rivals "
                "on a unigram score computed from eighteen-rune classes, which is below the size K-INST-67 says a "
                "unigram needs (about forty-eight for ninety per cent).  That gives the shape of the remaining "
                "coverage: a transposition of width six or seven with a period above ten is untested and the reason is "
                "quantitative.  Closing it would need a shortlist that ranks orders without needing a good key, which "
                "is exactly the invariance that defeated lane 463's first statistic - so it needs a third idea, not "
                "more compute.",
         evidence=["analysis/lane_467_period20.json"], exp="EXP-462-PERIOD20-POWER"),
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
