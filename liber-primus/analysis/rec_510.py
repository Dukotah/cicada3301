"""Record what C9 actually is: a conditioned skip, not a free one - measured on its own plants."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-538-PLANT", lane="538",
         question="Before pointing the vendored C9 V-NULL reader at the corpus: which null-insertion mechanism can it "
                  "actually read, and where is it blind?",
         method="Two families of plant at 120 and 240 runes, both decoded by the vendored reader with the stream they were "
                "enciphered from. (a) conditioned nulls - a null is inserted only where the skipped key rune would have "
                "reproduced the previous ciphertext rune; (b) free nulls - a skip at random sites with no condition. "
                "Rates 0.00, 0.02, 0.05, 0.10.",
         result="the reader reads the conditioned class and not the free one. Conditioned: 7 of 8 recover at 0.95-1.00 "
                "(the eighth is the rigid plant at 240, below). Free: recovery 0.45, 0.45, 0.04 at 120 and 0.40, 0.24, "
                "0.05 at 240, with scores 0.6-1.8 nats below the conditioned plant of the same length. The reason is in "
                "the reader's own filter: a null run is admissible only if every skipped key rune satisfies "
                "(p - K[m]) mod 29 = c_{i-1}, which is the repeat condition, so an unconditioned skip is outside its "
                "model rather than merely unproven.",
         verdict="pass", artifact="analysis/lane_538_vnull_read.json"),
    dict(id="EXP-538-VNULL", lane="538",
         question="What does the vendored C9 reader read on the book, over the same key set the generator grid uses?",
         method="Every unsolved block, six families, seeds 0-5, both signs - 648 cells - each cell the reader's own decode "
                "of the block with that family's stream, scored by the reader's normalisation. Bar: a cell is a hit at "
                "plant minus 0.05, with the plant being the same reader on English at the block's own length enciphered "
                "under the same mechanism.",
         result="in flight, resumable: 35 of 648 cells at the time of this commit, every one a null, the closest 31/mt19937 "
                "at 1.9378 nats below its plant. Recorded at this stage because the plants are done and the bar is "
                "registered; the run resumes from analysis/lane_538_vnull_read.json.",
         verdict="inconclusive", artifact="analysis/lane_538_vnull_read.json"),
]

CLAIMS = [
    dict(id="K-INST-188", section="3. Instruments and their limits", lane="538", epistemic="established",
         text="The vendored C9 reader is not an arbitrary-skip channel: its admissibility filter ties every null to the "
              "repeat condition, so it reads the same conditioned-skip class this map's repair decoder reads, plus runs of "
              "several nulls and backwards steps. Measured on its own plants at 120 and 240 runes: conditioned nulls come "
              "back at 0.95-1.00, unconditioned skips at 0.04-0.45 with scores 0.6-1.8 nats lower. The corpus is therefore "
              "not a place where 'free null insertion' can be found by this instrument.",
         detail="This corrects the framing the plan carried for four intakes - 'the complementary mechanism, the one shape "
                "our deterministic gates never saw' - and the correction is not a demotion of the reader, it is a statement "
                "of what it can see. Two things it genuinely adds over lane 519: the null branch allows *runs* of skipped "
                "key runes and it allows stepping the cursor backwards, and both are outside this map's decoder by "
                "construction (advance only forward, one step, only at a repeat). So the open dimension is narrower and "
                "sharper than 'V-NULL unread': it is 'multi-null runs and backsteps unread', which the corpus sweep now "
                "covers on the same key set as the grid. Recorded as established rather than bounded because the plants "
                "decide it: a reader that cannot read a class at 0.04 recovery on its own plant cannot be used to close "
                "that class, whatever it says about the book.",
         evidence=["analysis/lane_538_vnull_read.py", "analysis/lane_538_vnull_read.json",
                   "challenges/examples/c9_vnull_luxia.py"], exp="EXP-538-PLANT"),
    dict(id="K-INST-189", section="3. Instruments and their limits", lane="538", epistemic="established",
         text="The C9 reader has a false-null mode at 240 runes: on a rigid plant with no nulls at all it chooses its null "
              "branch (n_nulls = 1), returns a decode of the wrong length and recovers 0.5774 of the text, where the same "
              "plant at 120 runes comes back at 1.0000. The 240-rune row is the only plant below 0.90 in its own control, "
              "so a corpus read at that length has to be compared with a length-matched rigid plant rather than with the "
              "pooled plant bar.",
         detail="Worth its own record because it is the fourth time in this campaign that an instrument's power turned out "
                "to depend on the length rather than on the mechanism: the -12.0 bar died at seventeen (K-INST-176), the "
                "batched climb needed 1024 restarts to reach seventeen (K-INST-162), the grid needs a per-block plant "
                "(K-INST-182), and now the null branch starts preferring a spurious skip at 240. The rule that keeps "
                "recurring is that a power figure without the length it was measured at is not a power figure.",
         evidence=["analysis/lane_538_vnull_read.json"], exp="EXP-538-PLANT"),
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
