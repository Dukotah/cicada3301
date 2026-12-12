"""Record lane 461: the pools read by a register test, not a lexicon, and the open claim it fills in."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"
OPEN21_ADD = ("  The decode side is now measured where the map has pools: EXP-456-POOL-REGISTER read all 22 "
              "finished blocks' 4 000 swept keys at every rotation - about 528 000 decodes - and counted the distinct "
              "runes in each.  The fewest any decode uses is 26 to 28, against matched coupon-collector nulls whose "
              "minima average 26.9 to 28.6, so no low-entropy decode is hidden in a pool.  The remaining 34 blocks "
              "extend the same test automatically as the sweep finishes, and what stays open is a register "
              "objective of a different kind: a decode that is neither prose nor a short list but something with "
              "structure a distinct-rune count cannot see.")


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-456-POOL-REGISTER", lane="461",
         question="K-INST-58 read the swept key pools with the lexicon and found nothing readable.  K-OPEN-21's other "
                  "half asks whether a decode could be low-entropy rather than English - a number list, a code list, "
                  "a table - which a lexical screen would score as noise.  Is such a decode sitting in a pool?",
         method="Every finished block's four thousand swept keys were decoded at all six rotations - about 528 000 "
                "decodes over 22 blocks - and each decode was reduced to one register statistic that needs no "
                "plaintext model: how many distinct runes it uses.  A decode drawn with a wrong key uses nearly every "
                "rune the block has room for; a number list uses ten or twelve.  The null is coupon-collector "
                "arithmetic with the same number of draws, not a shuffle, because the question is about a minimum "
                "over many decodes.",
         result="Empty.  The fewest distinct runes any pool decode uses is 26 to 28 on every block, while the matched "
                "null's minimum averages 26.9 to 28.6 per block and dips to 25 in its worst realisations - so every "
                "block's best decode is inside the null, and none is remotely near the ten or twelve a list would "
                "show.  The largest single-rune share in any decode is 0.08, which is uniform for a 240-rune block.",
         verdict="negative", artifact="analysis/lane_461_pool_register.json"),
]

CLAIMS = [
    dict(id="K-INST-77", section="3. Instruments and their limits", lane="461", epistemic="established",
         text="No decode of a swept key collapses the alphabet: over 22 blocks, 4 000 keys per block and all six "
              "rotations - about 528 000 decodes - the fewest distinct runes any decode uses is 26 to 28, against "
              "matched coupon-collector nulls whose minima average 26.9 to 28.6.  The low-entropy decode K-OPEN-21 "
              "warned a lexical screen would miss does not exist in the pools the sweep has produced.",
         detail="This is the decode side of K-INST-66: the ciphertext side showed no block can be the image of a "
                "ten-symbol plaintext under a periodic key, and this shows that no key the sweep has tried produces "
                "one either, with the repair and rotation machinery included.  The statistic needs no plaintext "
                "model, which is why it was worth running before any further search.  It does not cover the 34 "
                "blocks whose pools do not exist yet (the test extends to them automatically) and it cannot see "
                "structure that keeps the full alphabet while being non-prose - for that a real register objective "
                "would have to be built, and K-OPEN-21 records that as what remains.",
         evidence=["analysis/lane_461_pool_register.json"], exp="EXP-456-POOL-REGISTER"),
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

    recs = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
    for r in recs:
        if r["id"] == "K-OPEN-21" and OPEN21_ADD.strip() not in (r.get("detail") or ""):
            r["detail"] = (r.get("detail") or "") + OPEN21_ADD
            print("appended to K-OPEN-21")
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, sort_keys=True) + "\n")

    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
