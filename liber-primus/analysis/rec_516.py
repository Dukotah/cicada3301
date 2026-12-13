"""Record the catalogue read with all 89 corpus seeds spent on six blocks."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-541-READ-89", lane="541",
         question="With both seed kinds spent - the signature timestamps and the file hash prefixes - what does the repair "
                  "decoder read over the six blocks the first pass used?",
         method="89 corpus-evidenced seeds x 6 families x 2 stream variants x 6 unsolved blocks (16-21) = 6408 cells, each "
                "judged against a plant at the block's own length. Hash prefixes enter as their integer value masked to 31 "
                "bits, which is what a 32-bit family would actually take.",
         result="6408 cells read, zero hits, closest 19/py27/raw at 2.1892 nats below its plant - the identical cell that was "
                "closest when only the 55 timestamps were spent, so the 34 hash-prefix seeds (2448 new cells) added nothing.",
         verdict="negative", artifact="analysis/lane_541_read.json"),
]

CLAIMS = [
    dict(id="K-INST-199", section="3. Instruments and their limits", lane="541", epistemic="bounded",
         text="The corpus seed catalogue is fully spent on six blocks and reads null: 89 corpus-evidenced seeds (55 signature "
              "timestamps, 34 file hash prefixes) x 6 families x 2 variants x 6 blocks is 6408 cells, zero hits, closest "
              "19/py27/raw at 2.1892 nats below its plant - the same cell that was closest when only the timestamps were "
              "spent. Bounded by the blocks: 6 of 54, with the per-block plants whole at 0.9924-1.0000.",
         detail="The useful content is the negative's shape rather than its size: seeds a generator could plausibly have "
                "been given, drawn from what Cicada actually signed, read at exactly the distance that arbitrary seeds 0-5 "
                "read. So the generator branch's failure so far is not about seed choice at this width, which was the "
                "hypothesis row 4 was created to test and is now answered in the negative. What it does not close: 48 blocks "
                "unread at this seed set, the 3 labelled priors are still priors, and the branch's other dimension - which "
                "mechanism, not which seed - is where K-INST-198 left the only open question.",
         evidence=["analysis/lane_541_seed_catalogue.py", "analysis/lane_541_read.json",
                   "analysis/lane_541_seeds.json"], exp="EXP-541-READ-89"),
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
