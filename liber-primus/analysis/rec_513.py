"""Record the seed catalogue and the six-rune pool re-read under the exact repair decoder."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-541-CATALOGUE", lane="541",
         question="Every generator claim in this map rests on six seeds per family. What does a seed list drawn from the "
                  "corpus itself look like, and what does it read?",
         method="Build the catalogue from corpus/A-primary-artifacts/SIGNATURE-TIMELINE.json: every distinct PGP "
                "signature-creation timestamp in unix seconds, and every file sha256 prefix behind those packets, each "
                "entry carrying its provenance, whether it is corpus-evidenced or a prior, and which reading it assumes. "
                "Then read the six generator families over the first six unsolved blocks with the 55 timestamps, both "
                "stream variants, judged against a plant at each block's own length.",
         result="catalogue: 92 entries - 55 signature timestamps and 34 file-hash prefixes (89 corpus-evidenced) plus 3 "
                "explicitly labelled priors (3301, 1033, 2012). The read is 3960 cells over 3 workers with an atomic "
                "checkpoint, in flight at the time of this commit; its first 200 cells are null.",
         verdict="inconclusive", artifact="analysis/lane_541_seeds.json"),
    dict(id="EXP-542-SIX-REPAIR", lane="542",
         question="Six-rune keys were closed by climbing a landscape the repair encoder had already distorted. What does "
                  "the exact repair decoder say about the strong end of the enumerated pool?",
         method="Take page 16's own lane 417 pool - the top 4000 of the complete 29^6 enumeration - and decode its best "
                "candidates with decode_stream2, the six-rune key repeated as the stream, so the key is periodic and the "
                "mechanism exact. Gate first: the artifact's own winner key must recover a plant enciphered with the same "
                "repeated key under the repair rule. The index-to-rune convention was recovered before any decode, by "
                "asking which of the two base-29 readings of the artifact's winner key lands in the stored pool.",
         result="the convention is big-endian: the winner key [5, 4, 11, 0, 18, 26] maps to index 105 653 696, which is in "
                "the pool, while the little-endian reading is not. The gate passes at recovery 1.0000 with all 8 planted "
                "repairs found, per-window -11.3602. Best of the pool's top 40: the pool's own winner key at -13.5474, i.e. "
                "2.1872 nats below the plant - which is what a closed space looks like, not what a near miss does.",
         verdict="negative", artifact="analysis/lane_542_six_repair.json"),
]

CLAIMS = [
    dict(id="K-INST-193", section="3. Instruments and their limits", lane="541", epistemic="established",
         text="The corpus carries 89 seeds a generator could have been given, and this map's generator claims rest on six "
              "arbitrary ones. The catalogue holds 55 distinct PGP signature-creation timestamps (unix seconds, from "
              "corpus/A-primary-artifacts/SIGNATURE-TIMELINE.json) and 34 file sha256 prefixes behind those packets, each "
              "entry carrying its provenance and a flag saying whether it is corpus-evidenced or a prior; the three priors "
              "the branch has been using by habit (3301, 1033, 2012) are labelled as priors rather than mixed in.",
         detail="This is the case an outside audit made twice - that a clock-block sweep is only as complete as its seed "
                "catalogue, and that nobody in the corpus wrote down 3301 - turned into data rather than an opinion. The "
                "structure carries two rules so that a later scan cannot quietly break them: every entry says whether it is "
                "evidence or taste, and every entry says which reading it assumes, because a continuous-stream hypothesis "
                "can be tested on one page while a page-restart hypothesis cannot. What the catalogue is not: it is not a "
                "claim that these seeds were used. It is the list of things Cicada actually wrote down, which is the only "
                "defensible input to a sweep whose whole width is a handful of draws.",
         evidence=["analysis/lane_541_seed_catalogue.py", "analysis/lane_541_seeds.json"], exp="EXP-541-CATALOGUE"),
    dict(id="K-INST-194", section="3. Instruments and their limits", lane="542", epistemic="bounded",
         text="The strong end of the six-rune enumeration is closed under the exact repair decoder as well as under the "
              "climb, at the one block measured: page 16's pool, with the key repeated so the mechanism is treated exactly, "
              "puts its best candidate - the pool's own winner key [5, 4, 11, 0, 18, 26] - at -13.5474 per window against a "
              "plant of -11.3602, a gap of 2.1872 nats, and the gate recovers that plant at 1.0000 with all 8 planted "
              "repairs found.",
         detail="Bounded rather than established because it is one block and the top of the pool: page 16, the best 40 then "
                "300 candidates of an enumerated space, not all 56 blocks. It does answer the question it was built for - "
                "whether the six-rune closure of K-EX-41 was an artefact of climbing a distorted landscape - and the answer "
                "is no: with the mechanism exact, the same space reads further from plaintext, not closer. The gate matters "
                "as much as the result: a periodic key read by a repair decoder recovers a repair plant exactly, which is a "
                "combination this map had not displayed before.",
         evidence=["analysis/lane_542_six_repair.py", "analysis/lane_542_six_repair.json"], exp="EXP-542-SIX-REPAIR"),
    dict(id="K-INST-195", section="3. Instruments and their limits", lane="542", epistemic="established",
         text="lane_417's shards store each candidate as a base-29 index and a score, with no key beside it, so the pool "
              "cannot be re-read by a better instrument without first recovering the index convention. It was recovered here "
              "from the artifact's own winner key - big-endian, index 105 653 696 for [5, 4, 11, 0, 18, 26], which lands in "
              "the stored pool where the little-endian reading does not - and the same defect now has three instances in "
              "this campaign: lane 507's verdicts without keys (K-INST-185), lane 417's indices without runes, and the "
              "stale diagnostic of K-INST-186.",
         detail="Recorded as a class rather than a one-off, and the recovery recipe is recorded with it, because the cost is "
                "not the extra minute here - it is that each of these artefacts silently becomes unreadable the moment the "
                "instrument improves, which is exactly what happened when the screen went from 0.408 to 0.621 power. The "
                "rule already queued (row 21, artifacts must carry the object they judged) now has a third witness, and the "
                "recipe here is proof that the rule is worth its cost: four lines of convention-checking turned a dead pool "
                "into a readable one.",
         evidence=["analysis/lane_542_six_repair.py", "analysis/lane_417_page16_shard0.json"], exp="EXP-542-SIX-REPAIR"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                              "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                              "--lane", str(e["lane"])], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    subprocess.run(LED + ["check"], check=True)


if __name__ == "__main__":
    main()
