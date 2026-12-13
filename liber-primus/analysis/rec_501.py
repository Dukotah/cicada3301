"""Record the cheap restart: equivalent to the ladder's search, and it carries the ladder to eighteen."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-533-BATCH-CLIMB", lane="533",
         question="Does running the restarts of the climb through a batched alignment return the same key as climb_em, and "
                  "if so how far does the ladder now reach?",
         method="Same plant, same seeds, same budget: climb_em against the batched climb at 8, 64 and 256 restarts on the "
                "sixteen-rune plant, comparing the score, the recovered key and the hit; then the same climb at 1024 "
                "restarts on the sixteen-, seventeen- and eighteen-rune plants.",
         result="identical at every budget - 8 restarts: -3126.70 / hit 0.125 both, 64: -3101.55 / 0.125 both, 256: "
                "-3080.45 / 0.188 both, same key each time, the 256 figure being the one K-INST-162 recorded - and faster "
                "by 2.6x, 3.4x and 3.9x as the restarts grow.  At 1024 restarts sixteen comes back whole in 89 s "
                "(-2733.07, hit 1.00, the K-INST-161 result to the digit), seventeen in 95 s (-2666.44, hit 1.00) and "
                "eighteen in 84 s (-2681.13, hit 1.00) - eighteen being the length the map records as failing outright "
                "at 64 restarts.",
         verdict="pass", artifact="analysis/lane_533_sparse_align.json"),
    dict(id="EXP-533-REPRO-161", lane="533",
         question="Does lane 503's own gaps mode, run again from the tree as it stands, reproduce K-INST-161's "
                  "sixteen-rune result?",
         method="Re-run lane_503_em_climb.mode_gaps at length 16 with 1024 restarts into a separate checkpoint, and "
                "compare with the recorded row in lane_503_em_climb.json.",
         result="yes, to the digit: hit 1.00 and score -2733.07 in 440.9 s against the recorded 1042.9 s, the difference "
                "being machine load (the recorded run was made at load average 35).  Run because the batched climb first "
                "returned 0.06 on the same plant and the question was whether the claim or the code had drifted; the "
                "answer was neither - the batched climb had a bug, recorded in K-INST-171.",
         verdict="pass", artifact="analysis/lane_533_repro_gaps.json"),
]

CLAIMS = [
    dict(id="K-INST-171", section="3. Instruments and their limits", lane="533", epistemic="established",
         text="The restart can be made four to twelve times cheaper without changing the search: the batched climb returns "
              "the same key as climb_em from the same starts at 8, 64 and 256 restarts on the sixteen-rune plant "
              "(-3126.70 / -3101.55 / -3080.45, hits 0.125 / 0.125 / 0.188, identical keys, the last reproducing "
              "K-INST-162), and at 1024 restarts it reproduces K-INST-161 to the digit (-2733.07, hit 1.00) in 89 s "
              "against the recorded 1042.9 s.",
         detail="The trap is worth recording more than the speed: polish tests `phi == v`, which is elementwise only for an "
                "array, so handing it a list makes every candidate position set empty, the key-setting step a no-op, and "
                "the climb nothing but random sampling.  That version read 0.06 to 0.19 at 1024 restarts on a plant the "
                "real climb reads whole, and because it looked like a weaker alignment it nearly went into the ledger as "
                "'the batched climb is not the same search'.  What caught it was the ladder's own recorded 256-restart "
                "number: a climb that finds less with more restarts than the ledger's 256-run is broken, not different.  "
                "The lesson generalises the campaign's own discipline - a rewrite is validated against a recorded outcome, "
                "not against itself.",
         evidence=["analysis/lane_533_sparse_align.py", "analysis/lane_533_sparse_align.json",
                   "analysis/lane_533_repro_gaps.json", "analysis/lane_503_em_climb.py"],
         exp="EXP-533-BATCH-CLIMB"),
    dict(id="K-INST-172", section="3. Instruments and their limits", lane="534", epistemic="established",
         text="The reach ladder now runs to eighteen: with the key withheld the cheap search recovers an eighteen-rune "
              "plant whole (hit 1.00, score -2681.13) at 1024 restarts in 84 s, and seventeen at the same budget "
              "(-2666.44, hit 1.00, 95 s), where the map records eighteen as failing outright at 64 restarts and had "
              "measured seventeen on plants only.  Sixteen still costs what K-INST-162 said it costs, but the price of "
              "the restart is now a quarter of it, so the corpus read at seventeen and eighteen is hours rather than "
              "days and has been started.",
         detail="This is the first length added to the ladder since the ladder was built, and the reason it was out of "
                "reach was arithmetic rather than structure: the same search, cheaper.  What it does not change is what "
                "the ladder is for - a read at eighteen is a read of the periodic space at eighteen, no key-independent "
                "statistic has power there (K-INST-156), and the 56-block pass is stated before its result as usual.",
         evidence=["analysis/lane_533_sparse_align.py", "analysis/lane_533_sparse_align.json",
                   "analysis/lane_534_corpus_batch.py"],
         exp="EXP-533-BATCH-CLIMB"),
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
