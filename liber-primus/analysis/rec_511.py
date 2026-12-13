"""Record the corpus read of the vendored C9 reader, and the bar it was judged against."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-538-VNULL-DONE", lane="538",
         question="What does the vendored C9 reader read on the whole corpus over the generator grid's own key set?",
         method="All 54 unsolved blocks x six families x seeds 0-5 x both signs = 648 cells, each the reader's own decode "
                "of the block under that family's stream, scored in its own normalisation, judged against the pooled plant "
                "score of the same reader on English at 120 and 240 runes under the same mechanism.",
         result="648 of 648 read, every cell null. Best score overall -6.4037 against a pooled plant bar of -4.84; gap "
                "median 2.1338, min 1.5650, max 2.4359. The reader's null branch fired on its own in six cells "
                "(n_nulls 3-11, e.g. 35/py27/+1 with 11), all far below the bar. The closest cells are all short blocks - "
                "67 (92 runes), 72 (85), 31 (159), 30 (137), 38 (131) - which is what a pooled bar does to short pages, "
                "not a lead.",
         verdict="negative", artifact="analysis/lane_538_vnull_read.json"),
]

CLAIMS = [
    dict(id="K-INST-190", section="3. Instruments and their limits", lane="538", epistemic="bounded",
         text="The vendored C9 reader reads the corpus null over the generator grid's own key set: 648 cells (54 blocks x "
              "6 families x seeds 0-5 x 2 signs), best score -6.4037 against a pooled plant bar of -4.84, median gap "
              "2.1338 and minimum 1.5650, with the reader's own null branch firing in six cells at 3-11 nulls and none of "
              "them near the bar. Bounded, not established, for two stated reasons: the plant bar is pooled over 120 and "
              "240 runes rather than computed per block, and the six closest cells are the five shortest blocks (85-159 "
              "runes), which is exactly where a pooled bar is least appropriate.",
         detail="This closes the last mechanism class the plan had never read, and it does so honestly at the level the "
                "measurement supports. What it settles: the corpus is not explained by any of the six generator families "
                "read through a reader that allows runs of skipped key runes and backwards steps - a search this map's own "
                "decoder cannot express, since it advances forward one step and only at a repeat. What it does not settle: "
                "the key set is the grid's, six seeds per family, so a seed outside it is untouched; and the per-block "
                "plant would need the reader's own length-matched power at 85-160 runes, where K-INST-189 shows the null "
                "branch already prefers a spurious skip at 240. The next honest step is therefore the length-matched plant "
                "column, not a bigger key set - and that is what the coverage row now says.",
         evidence=["analysis/lane_538_vnull_read.py", "analysis/lane_538_vnull_plant_snapshot.json"], exp="EXP-538-VNULL-DONE"),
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
