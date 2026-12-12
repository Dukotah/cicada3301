"""Record what the two-stage design buys and where the rigid coarse pass cannot be rescued."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-405-TWOSTAGE", lane="405",
         question="Does a wide rigid pool re-ranked phase-free recover the keys the rigid screen would have lost?",
         method="Six plantings of six-rune keys into book English with the interrupters placed among the first sixty runes - "
                "the hard case - scored rigidly against 100 000 random keys plus the true key on the book-register mixture, "
                "keeping the best 4 000, re-ranking those with the phase-free screen, and reporting the true key's rank "
                "before and after (analysis/lane_405_twostage.py).",
         result="The second stage is decisive and the first stage is the wall. Wherever the key survives the rigid cut - four "
                "of six plantings, at rigid ranks 1, 2, 3 and 823 of the sample - the phase-free re-rank puts it at rank 1 of "
                "the 4 000 kept, every time. Where the first interrupter falls in the first ten runes the rigid rank is 5 921 "
                "and 27 131 of a 100 000 sample, i.e. 3.5e7 and 1.6e8 of the 5.9e8 space, and no pool worth keeping contains "
                "it; those pages would need the coarse pass itself to be phase-free, at six times the key cost for a six-rune "
                "key.",
         verdict="pass", artifact="analysis/lane_405_twostage.py"),
]

CLAIMS = [
    dict(id="K-INST-40", section="5. Instruments and their limits", lane="405", epistemic="established",
         text="A rigid coarse pass plus a phase-free re-rank finds an interrupted page's six-rune key at rank 1 whenever the "
              "coarse pass keeps it, but the coarse pass itself fails when the page's first interrupter falls inside its "
              "opening ten runes, leaving a pool of 10^7 to 10^8 keys that cannot be kept.",
         detail="Six plantings, interrupters among the first sixty runes, 100 000-key sample, pool 4 000. Rigid rank of the "
                "true key: 1, 3, 2, 823, 5 921, 27 131. Phase-free re-rank of the kept pool puts it first in all four cases "
                "where it was kept and cannot help in the two where it was not. Scaling the sample ranks to the 594 823 381 "
                "space by the sample fraction gives 3.5e7 and 1.6e8 for the two failures, so the remedy there is a phase-free "
                "coarse pass at six times the cost, not a wider pool. Practical reading for the campaign: keep the pool a "
                "great deal wider than 300 and re-rank phase-free - that costs nothing and covers every page but the ones with "
                "a very early interrupter - and treat those pages as needing their own pass.",
         evidence=["analysis/lane_405_twostage.json"], exp="EXP-405-TWOSTAGE"),
]


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS:
        if has(c["id"]):
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
