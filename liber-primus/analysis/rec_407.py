"""Record lanes 450-451: the long-key wall, measured from both sides."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-445-UNIGRAM-LONGKEY", lane="450",
         question="Can a model with no context - a unigram model, which is separable and therefore gives the best "
                  "key of any length without a search - reach the periods the ladder cannot, and if not, why not?",
         method="For every unsolved block and every L from 2 to 40 the key was chosen class by class as the shift "
                "minimising cross-entropy against the book's own English (the twelve cleartext pages, smoothed), "
                "which is the exact optimum for a unigram model and needs no search at all.  Each decode was read "
                "with the map's lexicon coverage and set against the same procedure on the shuffled block.  Power "
                "was checked on a 240-rune cleartext passage enciphered with a random key of 20 and of 40 runes.",
         result="No power.  The plant's true reading covers 0.206 of the lexicon; the unigram-optimal decode of the "
                "plant covers 0.000 at L=20 and 0.015 at L=40, and recovers 2 of 20 and 2 of 40 key runes.  On the "
                "corpus the best of 56 blocks is 0.105 at L=8 and the median excess over its shuffled copy is +0.029, "
                "which is the size of the effect the plant does *not* show.  A class of twelve runes cannot pick one "
                "of 29 shifts: the first lane was run with the plant built as p - key while the estimator assumed "
                "ct = p + key, and the sign error was caught by the plant alone, after which the same code recovers "
                "95 % of a twenty-rune shared key (EXP-446).",
         verdict="negative", artifact="analysis/lane_450_unigram_key.json"),
    dict(id="EXP-446-SHARED-KEY-EM", lane="451",
         question="The only route past a single block's ceiling is a key shared between blocks: fifty-six blocks hold "
                  "13 400 runes, so a shared key of length 20 has 672 runes per class - plenty.  Is there one?",
         method="With a shared key the blocks cannot be pooled until their offsets are known and the offsets cannot "
                "be found until the key is, which is an EM problem: the M step picks each class's shift by maximum "
                "likelihood, the E step picks each block's offset by maximum likelihood, restarted from random keys "
                "and offsets and scored by total likelihood.  Power: six cleartext passages of 240 runes enciphered "
                "with one random key of 20 runes and again of 40, at random offsets.  Control: four replicas of the "
                "same machinery on blocks shuffled individually, plus one where the offsets are handed in.",
         result="Powered at L=20, unpowered at L=40.  With the true offsets handed in the M step recovers 95 % of a "
                "twenty-rune key and 78 % of a forty-rune one; the full search recovers 95 % at L=20 but only 20 % at "
                "L=40, so the phase search, not the model, is what fails at forty.  Against that, the corpus is "
                "indistinguishable from the null at both periods: total likelihood -41 690.4 against a null mean of "
                "-41 693.3 with sd 26.7 at L=20 (z = +0.1), and -41 301.0 against -41 308.9 with sd 21.3 at L=40 "
                "(z = +0.4); lexicon coverage 0.0049 and 0.0036 against 0.0030-0.0035.  The likelihood is the wrong "
                "thing to read in absolute terms - shuffling scores *above* the model's own entropy, -3.102 against "
                "-3.217 nats per rune, because a key fitted to noise overfits - which is why only the matched null "
                "comparison is used.",
         verdict="negative", artifact="analysis/lane_451d_null.json"),
]

CLAIMS = [
    dict(id="K-INST-67", section="3. Instruments and their limits", lane="451", epistemic="established",
         text="A unigram model needs about 48 runes of a class to pick one of 29 shifts nine times in ten, and a "
              "240-rune block therefore carries a period of about six: at L=6, forty runes per class are right 87 % "
              "of the time and all six classes 43 %, while at L=10 the same per-class rate leaves 4 % and at L=20 it "
              "leaves nothing.  That is the arithmetic under the ladder's overfit floor at L=10 (K-INST-62).",
         detail="Measured on the book's own English: the rune distribution has entropy 3.217 nats against a flat "
                "3.367, so a class separates the 29 shifts by only 0.150 nats of divergence, and single-class "
                "recovery runs 0.42 at 12 runes, 0.73 at 24, 0.91 at 48 and 0.99 at 72.  The corollary is the useful "
                "part: no attack confined to one block can be pushed to long keys by a better per-class model, and "
                "the only way to buy runes per class is to pool blocks - which costs an unknown offset per block. "
                "Quadgram models do better per rune than unigrams, but they are not separable, so their reach is "
                "bought by search rather than by pooling, and the search is what 29^L defeats.",
         evidence=["analysis/lane_451c_curve.json"], exp="EXP-445-UNIGRAM-LONGKEY"),
    dict(id="K-INST-68", section="3. Instruments and their limits", lane="451", epistemic="established",
         text="A key of twenty runes shared by all fifty-six unsolved blocks is excluded: the pooled EM recovers a "
              "planted twenty-rune key across six 240-rune passages at 95 % of its runes, and on the corpus it beats "
              "its matched shuffled null by nothing (z = +0.1) with lexicon coverage 0.0049 against 0.0030.  A key "
              "of forty runes stays open, because the phase search itself fails at that length (17-20 % of a "
              "planted key), not because the model lacks the runes.",
         detail="The test is the one K-OPEN-19 asks for - a global search over the key - restricted to the one "
                "hypothesis that puts enough runes in a class: key sharing.  Pooling 13 440 runes gives 672 runes "
                "per class at L=20, well past the 48 a unigram model needs (K-INST-67), so the negative is powered; "
                "at L=40 the offsets cannot be found from 240-rune blocks, so the same figure is uninformative and "
                "L=40 must be attacked with a phase method rather than more restarts.  Control regime: four null "
                "replicas per period, same six random starts as the corpus run, means -41 693.3 (sd 26.7) at L=20 "
                "and -41 308.9 (sd 21.3) at L=40 against the corpus at -41 690.4 and -41 301.0.",
         evidence=["analysis/lane_451_em_shared_key.json", "analysis/lane_451d_null.json"], exp="EXP-446-SHARED-KEY-EM"),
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
