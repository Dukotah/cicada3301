"""Record the corrected screen as a module, its end-to-end validation and its price."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-407-PSCREEN", lane="407",
         question="Does the corrected screen work end to end - coarse, whole-page re-rank, qforward confirm - on the case the "
                  "rig's screen cannot see, and what does it cost?",
         method="Four plantings of six-rune keys into book English with four interrupters whose first sits at runes 0, 4, 12 "
                "and 40. Screen 100 000 random keys plus the true one with pscreen.coarse (two twenty-five-rune windows, all "
                "six phases, book-register mixture), keep the best 2 000, re-rank those over eight windows, then confirm the "
                "winner with qforward and check it is the true key. Time the screen "
                "(analysis/lane_407_pscreen.py, module analysis/pscreen.py).",
         result="The chain works on every planting including the one the rig's screen is blind to. z by first interrupter: "
                "7.8 at rune 0, 8.7 at 4, 8.6 at 12, 17.3 at 40, with the true key rank 1 of 100 001 in all four and the "
                "whole-page winner the true key in all four. Throughput 20.2 seconds per million keys, i.e. 3.3 hours for the "
                "594 823 381-member six-rune space per page and per process, so a full corrected pass over the corpus is 13 to "
                "20 hours on seven shards - affordable over a day, not overnight.",
         verdict="pass", artifact="analysis/lane_407_pscreen.py"),
]

CLAIMS = [
    dict(id="K-INST-42", section="5. Instruments and their limits", lane="407", epistemic="established",
         text="The corrected screen - two windows, every phase, book-register mixture - takes a planted six-rune key to rank "
              "1 of 100 001 even when the page's first interrupter is its first rune, and costs 20 seconds per million keys, "
              "which is 3.3 hours per page for the six-rune space.",
         detail="Four plantings with first interrupter at runes 0, 4, 12 and 40: z 7.8, 8.7, 8.6 and 17.3, true key rank 1 of "
                "100 001 in each, and after re-ranking the best 2 000 over eight windows the whole-page winner is the true "
                "key in each. The rig's own rigid screen reads z 0.6 to 2.9 on the same class of page (K-INST-39, "
                "EXP-406-SCREENCOST). Throughput 20.2 s per 10^6 keys single-process, measured on a machine already carrying "
                "the six-rune sweep, so a corrected 42-page pass costs 13 to 20 hours on seven shards. The module is "
                "analysis/pscreen.py: pscreen.mixture() for the table, pscreen.coarse(ct, keys, QLOG, windows=2).",
         evidence=["analysis/lane_407_pscreen.json", "analysis/pscreen.py"], exp="EXP-407-PSCREEN"),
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
