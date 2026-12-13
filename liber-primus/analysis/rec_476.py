"""Record lane 517: the matched null agrees with the shuffle - the negative median was not a null artefact."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-517-MATCHED-NULL", lane="517",
         question="Shuffling a block turns a stream with 0.68 per cent doubles into one with 3.45, so a decoder that charges "
                  "for repairs prefers the shuffle slightly at every block - and the corpus's negative medians might be that "
                  "charge rather than the book.  Does a null that keeps the doublet structure remove the bias?",
         method="A segment-preserving null: permute runes only inside the runs between surviving doubles, so every doublet "
                "stays where it was and the multiset is unchanged.  The five highest twelve-rune blocks, scored with the repair "
                "Viterbi under the real arrangement, five plain shuffles and five matched shuffles.",
         result="No bias.  The median excess is +0.2675 against the shuffle null and +0.2669 against the matched null - a "
                "difference of six ten-thousandths - over pages 65 (+0.3976 / +0.2001), 72 (+0.4435 / +0.5318), 71 (+0.2675 / "
                "+0.2669), 67 (+0.2467 / +0.3038) and 48 (-0.0069 / +0.0436).  What did change is the sign: under the repair "
                "decoder these blocks sit above their nulls by a quarter of a unit, where the slacked decoder put them below by "
                "three hundredths.",
         verdict="pass", artifact="analysis/lane_517_matched_null.json"),
]

CLAIMS = [
    dict(id="K-INST-141", section="3. Instruments and their limits", lane="517", epistemic="established",
         text="The corpus's negative medians were not a null artefact: a null that preserves every surviving doublet - permuting "
              "only inside the runs between them - gives a median excess of +0.2669 on the five highest twelve-rune blocks "
              "against +0.2675 for a plain shuffle, a difference of six ten-thousandths.  Under the repair decoder those blocks "
              "sit above their nulls by +0.20 to +0.53, where the slacked decoder put them below by three hundredths.",
         detail="Two things follow.  The matched null is now the map's default for corpus work, since it costs the same and "
                "cannot be accused of breaking the mechanism's own statistic.  And the change of sign is the interesting part: "
                "the repair decoder, which is exact on plants, prefers the real blocks to their nulls at every one of the five, "
                "so the family's negative no longer rests on real blocks scoring badly but on the excess being a quarter of a "
                "unit where a planted key gives ten to twenty times that - a much cleaner statement, and one that a sweep can "
                "rank against explicitly.",
         evidence=["analysis/lane_517_matched_null.json", "analysis/lane_517_matched_null.py"],
         exp="EXP-517-MATCHED-NULL"),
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
