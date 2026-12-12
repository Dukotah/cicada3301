"""Record lane 464-465: the failed way to free the key period from the width, and the design that works."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-459-TRANSPOSITION-LAGS", lane="464",
         question="K-INST-79 excluded columnar transpositions whose key period equals the width.  Can the same search "
                  "carry a free key period, so that a width of four with a period of five is covered too?",
         method="The block was un-transposed by each column order of widths three to seven, the key was solved per "
                "class at a candidate period from two to ten, and the decode was read with the quadgram table; 5 910 "
                "orders times nine periods per block.  Power: a Markov passage enciphered at period five and "
                "transposed at width four - the case the earlier search could not see - and a second at width seven "
                "and period six.",
         result="The first design failed its own plant and the reason is arithmetic, not a bug: at width four and "
                "period five each class holds 48 runes, where a unigram model gets a shift right nine times in ten "
                "(K-INST-67), so all five classes are right only about six times in ten and four times in ten the "
                "search sees gibberish.  The first plant was returned at 5.58 standard deviations of the wrong orders "
                "and the wrong width, which is noise.  The fix is a two-stage pipeline: unigram is kept as a "
                "shortlist because it is separable and free, the best twenty-five (width, period, order) triples "
                "survive, and quadgram is the decider - the key is refined by coordinate ascent, which repairs the "
                "occasional wrong class.  With that, the width-four period-five plant is decoded to z = -18.55, the "
                "cleartext's own score, and the width-seven period-six plant is returned exactly.  Note that a period "
                "and its multiples are indistinguishable here, as they must be: the width-four plant reports period "
                "ten because ten is a multiple of five and the decode is the same.",
         verdict="pass", artifact="analysis/lane_465_transposition_refined.json"),
]

CLAIMS = [
    dict(id="K-EX-44", section="3. Instruments and their limits", lane="465", epistemic="bounded",
         text="The transposition search now carries a free key period: with a unigram shortlist of twenty-five "
              "(width, period, order) triples refined by quadgram coordinate ascent, a passage enciphered at period "
              "five and transposed at width four is decoded to z = -18.55 - the cleartext's own score - and a "
              "width-seven period-six plant is returned exactly.  The corpus scan and its matched nulls are running, "
              "so the family is bounded rather than excluded.",
         detail="The design lesson is worth keeping: separating the shortlist from the decider is what makes a "
                "nine-in-ten key estimate usable.  The first version asked unigram to do both jobs and failed its own "
                "plant at 48 runes per class, which is exactly where K-INST-67 says it should fail.  A single "
                "unigram stage would also have to be trusted on sixty candidates; the refinement costs three "
                "coordinates sweeps on twenty-five of them and repairs the errors that a nine-in-ten estimator makes.",
         evidence=["analysis/lane_465_transposition_refined.json"], exp="EXP-459-TRANSPOSITION-LAGS"),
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
