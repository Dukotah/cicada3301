"""Record lanes 453-454: the aligned key is excluded to 250 runes, and the bigram phase does not move the wall."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-448-ALIGNED-KEY", lane="454",
         question="Does the key restart at the top of every page?  That is the design someone enciphering page by "
                  "page would use, it needs no phase search at all, and it pools all 12 086 runes instead of a "
                  "block's 240 - which should support a period of 250 rather than 80.",
         method="Every block was taken to start at key position zero, so the key is estimated by one pass of class "
                "histograms over the whole corpus and nothing is searched.  All lengths from 7 to 250 were swept "
                "(244 of them), each scored by the total likelihood at offset zero and, at the best length, by "
                "lexicon coverage; the two nulls are the same machinery on blocks shuffled individually, at nine "
                "lengths.  Power: corpus-scale plants keyed at zero offset at L=50 and L=200.",
         result="Powered and empty.  The plant's key is recovered at 100 % for L=50 and 95 % for L=200, with "
                "lexicon coverage 0.0772 and 0.0696 against true readings of 0.0772 and 0.0796.  The corpus peaks at "
                "L=240 with -40 746.5, which is 30 nats above the mean of its two nulls at that length, and no length "
                "stands out anywhere in the sweep: the excess over the matched nulls runs -75.8 to +63.4 across "
                "7, 10, 20, 40, 80, 120, 160, 200 and 250, with no length above 1.5 times the spread.  Coverage at "
                "the corpus's best length is 0.0043, against 0.07 for a recovered plant.  The null curve also shows "
                "why the raw likelihood cannot be compared across lengths: the null itself climbs from -42 495.8 at "
                "L=7 to -40 799.3 at L=250 as the fitting buys more freedom.",
         verdict="negative", artifact="analysis/lane_454_aligned_key.json"),
    dict(id="EXP-449-BIGRAM-PHASE", lane="453",
         question="K-INST-69 stops at eighty runes because a block must pick one of L offsets from 240 runes, and "
                  "the unigram cannot decide it.  Does a bigram model decide it?  A block's offset is chosen for the "
                  "whole block at once, and a bigram reads 239 transitions rather than 240 isolated runes.",
         method="The E step of the shared-key EM was replaced by a bigram model fitted to the twelve cleartext pages "
                "(add-0.5 smoothing); the M step stayed the unigram class-histogram estimate.  Run on corpus-scale "
                "plants at L=60 and L=100 with six starts.",
         result="No movement.  L=60 is recovered completely, as with the unigram E step (hit 1.00, coverage 0.0745 "
                "against a true 0.0745), and L=100 is not (hit 0.10, coverage 0.0043 against a true 0.0751).  The "
                "cleartext holds about 1 300 runes, so its bigram table is thin precisely where the offset decision "
                "needs sharpness; the boundary near eighty runes is a property of the data, not of the objective.",
         verdict="negative", artifact="analysis/lane_453_bigram_phase.json"),
]

CLAIMS = [
    dict(id="K-INST-70", section="3. Instruments and their limits", lane="454", epistemic="established",
         text="No key of period 7 to 250 restarts at the top of every unsolved page and runs through the whole "
              "corpus.  The test needs no phase search and pools all 12 086 runes, recovers a planted aligned key at "
              "100 % for L=50 and 95 % for L=200, and finds nothing in the corpus: no length's likelihood rises more "
              "than 63 nats above its matched null, and lexicon coverage at the corpus's best length is 0.0043 "
              "against 0.07 for a recovered plant.",
         detail="This is the aligned twin of K-INST-69 and it reaches much further, because alignment removes the "
                "one thing that costs runes: the per-block offset.  It also settles a guess the map had been carrying "
                "implicitly - that pages might share a key - for every plausible period, not just for six runes as "
                "K-INST-51 could.  What it does not cover: a key that changes between pages, a key that restarts per "
                "section rather than per page, a key with a different offset per page (that is K-INST-69 up to "
                "eighty), and any non-additive construction.  A useful by-product is the null curve itself: with 56 "
                "keys of length L fitted to shuffled blocks, the likelihood climbs 1 700 nats from L=7 to L=250, so a "
                "likelihood quoted without its own length and its own null is meaningless.",
         evidence=["analysis/lane_454_aligned_key.json"], exp="EXP-448-ALIGNED-KEY"),
    dict(id="K-INST-71", section="3. Instruments and their limits", lane="453", epistemic="established",
         text="The eighty-rune phase boundary of the shared-key test is not an artefact of the unigram objective: "
              "replacing the offset decision with a bigram model, which reads 239 transitions instead of 240 isolated "
              "runes, still recovers L=60 completely and L=100 at only 10 %.  The cleartext's 1 300 runes are too "
              "thin a bigram table to sharpen the decision where it is needed.",
         detail="The offset is chosen for a whole block at once, so context was the obvious thing to add; what limits "
                "the phase is the amount of English the model has seen, not the amount of context it can use.  Any "
                "further attack on unaligned long keys therefore needs a sharper language model than this tree can "
                "fit from its own cleartext, or an outside one.",
         evidence=["analysis/lane_453_bigram_phase.json"], exp="EXP-449-BIGRAM-PHASE"),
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
