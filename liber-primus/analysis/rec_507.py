"""Record intake 4's measurements: the offset slice, the doublet-equation screen, and the missing generator family."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-536-POWER", lane="536",
         question="Does the repair decoder still recover a plant when the stream is taken from a nonzero offset, or "
                  "does continuity void the index-0 plants that certify lane 520's reads?",
         method="Plant English text at 120 and 240 runes, encipher it with encode_stream (reps=0.85) from the same "
                "generator slice it is decoded with, and decode it with decode_stream2 - at offsets 0, 1, 2, 7, 16 and "
                "28 of mt19937.",
         result="12 of 12 plants return at recovery >= 0.9958 (the floor is L240 at offset 16; every other cell is "
                "1.0000 or 0.9958 and above) with per-window scores between -11.2542 and -11.3963. The instrument's "
                "power is therefore offset-invariant, so an index-0 plant does certify the decoder it gates.",
         verdict="pass", artifact="analysis/lane_536_offset_phase.json"),
    dict(id="EXP-536-OFFSET", lane="536",
         question="Under continuity the page's key index is everything consumed before it - does freeing the offset "
                  "find signal that the index-0 read missed, or does it only buy what every extra search dimension buys?",
         method="For pages 16, 17 and 18, families mt19937 and glibc, seeds 0-5, read the block at each offset 0-28 and "
                "keep the best per-window score at every offset. Compare the best over offsets with the best at "
                "offset 0. Calibrate the comparison on a stream known not to be the key: mt19937 seeds 10000-10005 "
                "over the same 29 offsets on the same three blocks.",
         result="corpus gains +0.0748, +0.0857, +0.0397, +0.0772, +0.1855, +0.0141 (mean +0.0795); the known-wrong "
                "stream gains +0.1410, +0.0664, +0.0556 (mean +0.0877). Offset freedom is a null dimension: the corpus "
                "gain does not exceed what a wrong stream gets, and every corpus cell stays 2.11 to 2.42 nats below "
                "its own plant, against gaps of about 2.0 for the grid as a whole.",
         verdict="negative", artifact="analysis/lane_536_offset_phase.json"),
    dict(id="EXP-536-KEYEQ", lane="536",
         question="An audit proposes scoring candidate streams by the 86 corpus doublets as 86 equations k_i = "
                  "k_{i-1}. Does a surviving doublet actually imply that the key rune equals its predecessor?",
         method="Encipher 3000 runes of known cleartext with a known mt19937 stream from this repository's own encoder "
                "at repair probabilities 0.85, 0.80, 0.00 and 1.00, then at each surviving ciphertext doublet compare "
                "the two key runes that were used, counting the intervening repairs into the key index.",
         result="the key runes are equal at 0 of 5, 0 of 7, 1 of 54 and 0 of 1 surviving doublets. A survivor is a "
                "collision whose repair was skipped, and the cursor still advanced one step per written rune, so there "
                "is no equality to score. The proposed pre-screen rejects the true stream in every row, which is what a "
                "screen must never do.",
         verdict="negative", artifact="analysis/lane_536_offset_phase.json"),
    dict(id="EXP-520-ANSI", lane="520",
         question="The generator grid lists six families but the artifact carried five. What does the missing ANSI LCG "
                  "read on the corpus, and does the grid's own refuse rule survive at the shortest blocks?",
         method="Run lane 520's scan for family ansi over all 54 unsolved blocks in both stream variants at 6 seeds, "
                "then read every cell against its own plant and check the lane's pre-registered rule that a family is "
                "only read if its plant recovers at >= 0.99.",
         result="108 new cells, all null: the closest ANSI cell sits 2.1384 nats below its plant, the farthest 2.8049, "
                "so ANSI is the widest gap in the grid rather than a near miss. The grid now stands at 623 cells over "
                "six families. The refuse rule bites in six cells: page 48's redraw column in five families recovers at "
                "0.9587 and page 22's mt19937 redraw at 0.9898, so those cells are bounded rather than closed.",
         verdict="negative", artifact="analysis/lane_520_families.json"),
]

CLAIMS = [
    dict(id="K-INST-179", section="3. Instruments and their limits", lane="536", epistemic="established",
         text="The repair decoder's power does not depend on where in its stream a block starts. Twelve plants - 120 and "
              "240 runes at offsets 0, 1, 2, 7, 16 and 28 of mt19937, each enciphered from the same slice it is decoded "
              "with - come back at recovery 0.9958 to 1.0000 with per-window scores between -11.2542 and -11.3963. An "
              "index-0 plant therefore certifies the instrument it gates even under K-STAT-19's continuous stream: what "
              "continuity changes is which slice the read covers, not whether the read could have seen a plaintext.",
         detail="This settles the first half of the tension an audit raised at intake 4 section 3.1 - that under "
                "continuity 'the index-0 plant does not describe the page it purports to certify'. As a statement about "
                "power it is false, and the distinction matters because power and coverage are repaired by different "
                "things: a weak plant needs a better instrument, a wrong slice needs a different offset. Only the second "
                "is at stake here.",
         evidence=["analysis/lane_536_offset_phase.py", "analysis/lane_536_offset_phase.json"], exp="EXP-536-POWER"),
    dict(id="K-INST-180", section="3. Instruments and their limits", lane="536", epistemic="bounded",
         text="Offset freedom buys the corpus nothing that a known-wrong stream does not also get. Over pages 16, 17 and "
              "18, families mt19937 and glibc, seeds 0-5 and all 29 offsets, the best over offsets beats the best at "
              "offset 0 by +0.0141 to +0.1855 (mean +0.0795); mt19937 seeds 10000-10005 gain +0.0556 to +0.1410 (mean "
              "+0.0877) over the same offsets on the same blocks. Every corpus cell stays 2.11 to 2.42 nats below its "
              "own plant. Six cells of 56 blocks x 6 families is a sample: it bounds the offset dimension for two "
              "families on three blocks, not for the branch.",
         detail="So the 623 index-0 cells of the generator grid become bounded negatives over offsets 0-28 rather than "
                "closures of their families, and the correction is cheap to state and cheap to extend: lane 536 costs "
                "about 20 s per block per family for a full 29-offset sweep. The reason this is recorded as bounded "
                "rather than established is the sample, not the arithmetic - the null control runs on three blocks "
                "because that is what was measured, and a reader should be able to tell which.",
         evidence=["analysis/lane_536_offset_phase.py", "analysis/lane_536_offset_phase.json"], exp="EXP-536-OFFSET"),
    dict(id="K-INST-181", section="3. Instruments and their limits", lane="536", epistemic="established",
         text="A surviving ciphertext doublet does not imply that the key rune equals its predecessor, so the 86 corpus "
              "doublets are not 86 key equations. In plants of 3000 runes against a known stream the key runes are "
              "equal at 0 of 5, 0 of 7, 1 of 54 and 0 of 1 surviving doublets at repair probabilities 0.85, 0.80, 0.00 "
              "and 1.00, because the cursor advances one step per written rune and a survivor is a collision whose "
              "repair was skipped. A screen scoring candidates by k_i = k_{i-1} at those positions would reject the "
              "true stream.",
         detail="The reading behind the proposal is the intuitive one - a repeat survives when the key did not move - "
                "and it is wrong for this encoder in a way that generalises: under any rule that advances the key an "
                "extra step on a collision, the surviving doublet is exactly the position where the advance did *not* "
                "happen but the cursor still moved, so no key equality is created. The consequence is not only that the "
                "proposed pre-screen is void but that no cheap key screen exists at the doublets at all, which is why "
                "the public-pad branch cannot be screened and has to be enumerated (see the audit plan, row 6).",
         evidence=["analysis/lane_536_offset_phase.py", "analysis/lane_536_offset_phase.json"], exp="EXP-536-KEYEQ"),
    dict(id="K-INST-182", section="2. The doublet deficit and what repairs it", lane="520", epistemic="established",
         text="The ANSI LCG is read on the corpus and reads null: 108 cells over 54 blocks in both stream variants at 6 "
              "seeds, the closest 2.1384 nats below its own plant and the farthest 2.8049, the widest gap of the six "
              "families. The grid now stands at 623 cells over glibc, mt19937, py27, java, drand48 and ansi. Six of "
              "those cells are bounded rather than closed by the lane's own refuse rule: page 48's redraw column in five "
              "families recovers at 0.9587 and page 22's mt19937 redraw at 0.9898 against the 0.99 the lane demands.",
         detail="The defect this closes is a bookkeeping one with a real consequence: the artifact carried zero ANSI "
                "cells while FAMILIES in the same file lists six families, so every count of 'the generator grid at 515 "
                "of 606' described five families and under-reported the space by 108 cells. Same class as the phantom "
                "claim id of K-INST-183: the number looked like coverage and was coverage of something else. The six "
                "sub-0.99 cells are recorded rather than quietly averaged in, because the shortest blocks (48, 121 "
                "runes) are exactly where a redraw stream is hardest to invert, and a negative there is weaker than the "
                "column it sits in.",
         evidence=["analysis/lane_520_families.py", "analysis/lane_520_families.json"], exp="EXP-520-ANSI"),
    dict(id="K-INST-183", section="3. Instruments and their limits", lane="520", epistemic="established",
         text="The docstring that justifies lane 520 reading every block at key index 0 cited K-INST-215, which does not "
              "exist - the highest K-INST is 178 - and paraphrased it as 'pages do not share a keystream', while the "
              "claim that does exist, K-STAT-19, concludes the opposite: that the unsolved pages use a stream that runs "
              "continuously. The citation is corrected in place to K-STAT-19 with the distinction stated, and a cited id "
              "that is absent from the ledger is now an intake defect, not a stylistic one.",
         detail="The phantom id did work in the tree: it made a per-page search look derived from a measurement when it "
                "was derived from a reading, and it hid the tension that intake 4 section 3.1 later found by reading the "
                "docstring against the ledger. Two claims that disagree are useful - they say what to test. One claim "
                "and one paraphrase that disagrees with it is a trap, because the paraphrase is not searchable. The "
                "correction does not change any number: K-INST-179 and K-INST-180 are what license the index-0 cells, "
                "and they postdate the reads.",
         evidence=["analysis/lane_520_families.py"], exp="EXP-536-OFFSET"),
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
