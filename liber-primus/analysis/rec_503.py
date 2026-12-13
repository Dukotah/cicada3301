"""Record the interior lengths as decided, and the length trend as the fit rather than the block."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-534-INTERIOR", lane="503",
         question="Do the interior lengths 10, 11 and 13, and the fifteen-rune read, clear the bar K-INST-165 "
                  "registered before any of them finished?",
         method="Read every unsolved block at each length at 512 restarts (1024 at fifteen), take each block's "
                "per-window quadgram score, and search each block that reaches -12.0 on shuffles of itself the same "
                "way, which is the only honest null for a search (K-INST-114).",
         result="negative at every length.  Ten: 56 blocks, best -12.2394, none at the bar.  Eleven: 56 blocks, best "
                "-12.2756, none at the bar.  Fifteen: 56 blocks, best -11.8174 on page 65 - the one block over the bar "
                "- and that block's own three shuffles reach -11.7158, above it, excess -0.1016.  Page 72 at -12.0177 "
                "does not reach the bar in any case and its shuffles reach -12.1786.  Thirteen stands at 53 of 56 with "
                "a best of -12.7091, nowhere near the bar.",
         verdict="negative", artifact="analysis/lane_503_corpus10.json"),
    dict(id="EXP-534-LADDER", lane="534",
         question="Does the rise of the score with key length belong to the block or to the fit?",
         method="Run the same search at lengths 10 to 15 on page 65 - the closest block anywhere - and on two shuffles "
                "of the same block, at 512 restarts, and compare the two ladders.",
         result="the rise is the fit.  The block climbs from -12.2394 at ten to -11.8174 at fifteen, +0.422; its "
                "shuffles climb from -12.2498 to -11.7158, +0.534, so the null rises at least as fast as the block, and "
                "at five of the six lengths the shuffle is at or above the block (excess +0.0104, -0.2996, -0.0098, "
                "-0.1575, -0.0795, -0.1016).",
         verdict="negative", artifact="analysis/lane_534_ladder.json"),
]

CLAIMS = [
    dict(id="K-INST-173", section="3. Instruments and their limits", lane="503", epistemic="established",
         text="The interior lengths are decided and negative under the bar K-INST-165 registered before they finished: "
              "ten reads 56 blocks with a best of -12.2394 and none at the bar, eleven 56 blocks with -12.2756 and none "
              "at the bar, thirteen 53 of 56 with -12.7091, and fifteen 56 blocks whose one block over the bar - page "
              "65 at -11.8174 - is beaten by its own three shuffles at -11.7158 (excess -0.1016), with page 72's "
              "-12.0177 short of the bar and beaten by its shuffles too (-12.1786).  So the periodic space is read at "
              "ten, eleven, twelve, fourteen and fifteen and closes at each of them, and thirteen is the last one still "
              "running.",
         detail="This is the closure the map owed itself: the lengths between twelve and fifteen were never queued, "
                "which in a campaign whose discipline is coverage is the same error as an unclosed class, and K-INST-165 "
                "registered the bar rather than repairing the gap after the fact.  The one block that reached the bar is "
                "the shortest block in the corpus, which is what a maximum over fewer windows does, and its shuffles say "
                "so.  Recorded with the sampling caveat stated: the nulls here are three shuffles, enough to exclude this "
                "block and not enough to make a distribution (the same caveat as K-INST-166).",
         evidence=["analysis/lane_503_corpus10.json", "analysis/lane_503_corpus11.json",
                   "analysis/lane_503_corpus.json", "analysis/lane_534_corpus_batch.py"],
         exp="EXP-534-INTERIOR"),
    dict(id="K-INST-174", section="3. Instruments and their limits", lane="534", epistemic="established",
         text="The corpus score rises with the key length, and the rise is the parameter count rather than the book: "
              "medians over the six lengths are monotone, -13.2797, -13.2657, -13.2628, -13.2241, -13.1977, -13.1317, "
              "and on page 65 the same ladder on the block's own shuffles rises further than the block does (+0.534 "
              "against +0.422 from ten to fifteen), with the shuffle at or above the block at five of the six lengths.",
         detail="K-INST-166 read the flat band across lengths as the family failing uniformly; the completed reads "
                "change the sign of that statement, because the small trend is not flat and has exactly the direction a "
                "maximum over more parameters takes on the same noise.  The consequence is measurable and it matters for "
                "what is running now: the -12.0 bar is fixed while the search's own ceiling rises with length, so a "
                "sixteen-, seventeen- or eighteen-rune read is progressively easier to push over a fixed bar by "
                "overfitting alone.  Comparisons at those lengths therefore have to be made against each block's own "
                "searched shuffle, not against the bar, and the reads in flight are recorded with their nulls for that "
                "reason.",
         evidence=["analysis/lane_534_ladder.json", "analysis/lane_534_corpus_batch.py",
                   "analysis/lane_503_corpus10.json"],
         exp="EXP-534-LADDER"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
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
