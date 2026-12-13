"""Record the length-matched noise ceiling: the bar retires at sixteen and above, and one block's nine-length null."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-534-CEILING", lane="534",
         question="What does the search's own noise ceiling look like at the lengths now being read, at the budget those "
                  "reads use?",
         method="Run the same ladder on two blocks and two shuffles of each at 1024 restarts - the budget the sixteen-, "
                "seventeen- and eighteen-rune corpus reads use - at each of those three lengths, and compare the block "
                "with its own shuffles.",
         result="the ceiling is above the registered bar at every one of the three lengths.  Page 65: block and shuffle "
                "-11.7281 / -11.5584 at sixteen, -11.6025 / -11.6259 at seventeen, -11.4333 / -11.4028 at eighteen.  Page "
                "48: -12.5487 / -12.4806, -12.4771 / -12.3119, -12.4589 / -12.4309.  So a bar-only rule would call page "
                "65 a hit at all three lengths, and at seventeen its shuffle is within 0.023 nats of it.",
         verdict="negative", artifact="analysis/lane_534_ceiling.json"),
    dict(id="EXP-534-ONEBLOCK", lane="534",
         question="On the block that comes closest to the bar, is there any length at which the block beats its own "
                  "shuffle?",
         method="Ladder the same search over page 65 from length ten to eighteen - the whole periodic space the corpus "
                "has now been read at - against two or three shuffles of that block at the same budget, and tabulate "
                "the excess.",
         result="no.  Excess is +0.010 (10), -0.300 (11), -0.010 (12), -0.158 (13), -0.080 (14), -0.102 (15), -0.170 "
                "(16), +0.023 (17), -0.031 (18): negative at eight of nine settings, mean -0.09, no trend with length.  "
                "Both the block and its shuffles rise with length, the block by 0.81 nats from ten to eighteen.",
         verdict="negative", artifact="analysis/lane_534_ceiling.json"),
]

CLAIMS = [
    dict(id="K-INST-176", section="3. Instruments and their limits", lane="534", epistemic="established",
         text="The -12.0 bar retires at the lengths now being read, and the per-block shuffle is the whole criterion: at "
              "1024 restarts page 65's own search on shuffles reaches -11.5584 at sixteen, -11.6259 at seventeen and "
              "-11.4028 at eighteen, all above the bar, while the block itself reaches -11.7281, -11.6025 and -11.4333.  "
              "A bar-only rule would therefore call the same block a hit at three lengths where its own shuffle matches "
              "or beats it, which is what K-INST-174 predicted from the parameter count and this measures directly.",
         detail="Registered before the sixteen, seventeen and eighteen reads finish, because the order matters: the bar "
                "was fixed at 512 restarts for the interior lengths (K-INST-165) and the reads in flight run at 1024, so "
                "carrying the number across would have been a criterion chosen after seeing which blocks clear it.  What "
                "replaces it is the clause K-INST-165 already carried as a conjunct - a block counts only if it beats the "
                "best of its own searched shuffles at the same budget - now promoted to the whole test at these lengths.  "
                "The reads' rows are recorded with their nulls for exactly this reason.",
         evidence=["analysis/lane_534_ceiling.json", "analysis/lane_534_corpus_batch.py"],
         exp="EXP-534-CEILING"),
    dict(id="K-INST-177", section="3. Instruments and their limits", lane="534", epistemic="established",
         text="The block that comes closest to the bar is at the noise floor at every length the corpus has been read at.  "
              "Page 65's excess over its own searched shuffle, from ten to eighteen: +0.010, -0.300, -0.010, -0.158, "
              "-0.080, -0.102, -0.170, +0.023, -0.031 - negative at eight of nine settings, mean -0.09, no trend with "
              "length, while both the block and its shuffles rise by about 0.8 nats across the same ladder.",
         detail="One block under nine different parameter counts is a stronger statement than nine blocks each tested "
                "once, because the same text is being asked the same question and answering nothing every time: if the "
                "periodic family were right at some length, this is the block that should show it - it is the shortest, "
                "which is why it clears the bar first, and the closest to the plant band at every length.  It is also "
                "the block a reader will keep finding in the tables, so the row is worth having in one place with its "
                "nine nulls beside it.",
         evidence=["analysis/lane_534_ceiling.json", "analysis/lane_534_ladder.json"],
         exp="EXP-534-ONEBLOCK"),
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
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
