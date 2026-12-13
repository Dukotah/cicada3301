"""Record intake 5's two verifiable items: the stale 519d diagnostic, and the grid completed at 648 cells."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-538-REPRO519D", lane="519d",
         question="lane_519b_stream.json reports recovery 1.0000 on four fixtures while lane_519d_diag.json reports "
                  "0.9917, 0.9292, 0.9792 and 0.9708 on the same fixtures with mismatched repair positions. Which of the "
                  "two describes the current decoder?",
         method="Regenerate the diagnostic from the decoder as it stands, keeping the stored file for comparison: run "
                "lane_519d_diag.py again on the same four fixtures (seeds 0 and 3301 at repair probabilities 0.8 and 1.0) "
                "and compare recovery, the repair sets, the wrong-position lists and the two objective values it prints "
                "for the true and the found path.",
         result="the stored diagnostic was stale. Regenerated: recovery 1.0000 on all four, repair sets equal to the "
                "planted ones on all four, and zero wrong positions; the found and true path score identically "
                "(-2685.7, -2802.9, -2720.5, -2797.7). The stored file's lower recoveries and its long wrong run at "
                "positions 181-186 belong to the pre-fix decoder, which is the defect lane 519d was written to locate.",
         verdict="pass", artifact="analysis/lane_519d_diag.json"),
    dict(id="EXP-520-GRID648", lane="520",
         question="The grid claimed 623 cells over six families while drand48 carried 83 of its 108. What does the "
                  "completed grid read, and does finishing it move the closest cell to its plant?",
         method="Run lane 520's scan for family drand48 on the blocks it had not reached, in both stream variants at 6 "
                "seeds, and re-read the closest cell over all 648.",
         result="648 cells - the grid is complete at 54 blocks x 6 families x 2 variants. drand48's missing 25 cells are "
                "all null; the closest cell over the whole grid is still 31/java/redraw at +1.9905 nats below its plant, "
                "and the plant recovery band is unchanged at 0.9587 to 1.0000 with the same six cells under 0.99.",
         verdict="negative", artifact="analysis/lane_520_families.json"),
]

CLAIMS = [
    dict(id="K-INST-186", section="3. Instruments and their limits", lane="519d", epistemic="established",
         text="The contradiction between the main stream-decoder experiment and its own diagnostic was a stale artifact, "
              "not an unresolved ambiguity. Regenerated on the current decoder, lane_519d recovers 1.0000 on all four "
              "fixtures with the repair sets equal to the planted ones and no wrong position, and the found path scores "
              "identically to the true path (-2685.7, -2802.9, -2720.5, -2797.7). The stored file's 0.9917, 0.9292, "
              "0.9792 and 0.9708, and the wrong run at positions 181-186, came from the decoder revision before the two "
              "fixes of K-INST-147 and K-INST-148.",
         detail="Recorded because the shape of the mistake recurs and because an outside reader found it: the two files "
                "sat in the tree for a day telling different stories about the same four fixtures, and the honest reading "
                "of that is not 'one of them is wrong' but 'one of them is older'. The rule this buys: a diagnostic "
                "artifact is evidence only for the decoder revision that wrote it, so a decoder change has to regenerate "
                "every artifact that quotes it in the same commit - which is what this commit does. Two things it does "
                "not settle, stated so the claim is not read as more than it is: the fixtures are the map's own cleartext "
                "enciphered by its own rule, so this is a round trip and not a cryptanalysis result; and recovery 1.0000 "
                "on a round trip says the search is exact for this rule, not that the rule is the book's (K-INST-181 "
                "tests the other direction).",
         evidence=["analysis/lane_519d_diag.py", "analysis/lane_519d_diag.json", "analysis/lane_519b_stream.json"],
         exp="EXP-538-REPRO519D"),
    dict(id="K-INST-187", section="2. The doublet deficit and what repairs it", lane="520", epistemic="established",
         text="The generator grid is complete at 648 cells: 54 unsolved blocks x 6 families x 2 stream variants, with "
              "drand48's missing 25 cells read this turn and every one of them null. Completing it changes nothing in the "
              "verdict and one thing in the bookkeeping: the closest cell over the whole grid is 31/java/redraw, 1.9905 "
              "nats below its own plant, and the plant-recovery band stays 0.9587 to 1.0000 with the same six cells under "
              "the lane's 0.99 refuse rule.",
         detail="The number 648 matters because the grid has now been counted three ways in three commits - 410, 515 and "
                "623 - and each count described a different set: the first two were snapshots of a sweep in flight and the "
                "third was the full block list with one family absent. A coverage number that changes without a corpus "
                "change is a coverage number nobody can audit, so the shape is fixed here: blocks x families x variants, "
                "with the count of cells under the refuse rule reported beside it rather than averaged into it.",
         evidence=["analysis/lane_520_families.py", "analysis/lane_520_families.json"], exp="EXP-520-GRID648"),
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
