"""Record the completed read of the corpus seed catalogue."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-541-READ", lane="541",
         question="What do the corpus's own signature timestamps read under the repair decoder, across all six generator "
                  "families, where the grid had only ever walked seeds 0-5?",
         method="55 distinct PGP signature-creation timestamps (unix seconds, corpus-evidenced) x 6 families x 2 stream "
                "variants x 6 unsolved blocks (16-21) = 3960 cells, each decoded by decode_stream2 and judged against a "
                "plant at the block's own length; seeds are used as that family would take them, with no rehashing.",
         result="3960 cells, zero hits, closest 19/py27/raw at 2.1892 nats below its plant. The whole read is null at the "
                "same distance the arbitrary seeds 0-5 produced, which is the point: swapping taste for corpus evidence did "
                "not move the bar.",
         verdict="negative", artifact="analysis/lane_541_read.json"),
]

CLAIMS = [
    dict(id="K-INST-196", section="3. Instruments and their limits", lane="541", epistemic="bounded",
         text="The corpus's own seed list reads null: 55 distinct PGP signature timestamps across all six generator "
              "families, both stream variants and six unsolved blocks give 3960 cells with no hit, the closest 19/py27/raw "
              "at 2.1892 nats below its plant - the same distance arbitrary seeds 0-5 produce. Bounded by the blocks and the "
              "seeds actually spent: six of 54 blocks, and 55 of the catalogue's 89 corpus-evidenced entries (the 34 file "
              "hash prefixes are unspent).",
         detail="This is the first read in the campaign whose seed list was not chosen by the people doing the reading, and "
                "its value is that the bar did not move: the generator branch's negatives were never about which six seeds "
                "were tried, at least not at this width. It also sets the shape of the next step honestly - 55 timestamps "
                "over 6 blocks is 3960 cells and roughly half an hour, so spending the remaining 34 hash prefixes and the "
                "other 48 blocks is a day of ordinary compute rather than a research question, and can be scheduled as such "
                "instead of argued about. What it does not license: a claim that the branch is closed. Six blocks are six "
                "blocks, and the family list is still six.",
         evidence=["analysis/lane_541_seed_catalogue.py", "analysis/lane_541_read.json",
                   "analysis/lane_541_seeds.json"], exp="EXP-541-READ"),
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
