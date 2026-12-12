"""Record the seven-rune slice: coarse-to-fine screen, control at rank 1, three hours a page."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-376-SEVENCTL", lane="376",
         question="Can seven-rune keys be searched at all, given that K-OPEN-22 priced them at 12.4 hours a page and "
                  "the family was therefore never run?",
         method="Two-stage screen for L = 7: a coarse pass on two twenty-five-rune windows of the quadgram channel, "
                "keeping the best 100 000 keys of the whole 1.7e10 space, then the fine three-window screen on those "
                "survivors, then the two-draw decode of the best 300. Control: a page generated from the known seven-rune "
                "key (3, 11, 20, 7, 25, 2, 9) at the block's repair rate, searched over a slice of the key space "
                "containing that key (analysis/lane_376_seven_keys.py).",
         result="The control comes back at rank 1 of the slice with score -3.1204 and the decode "
                "SOMEWISDOMTHEPRIMESARESACRED..., so the coarse pass does not discard the key. Cost measured on the "
                "control's own run: 1.6 million keys per second for the coarse pass, so a page of the corpus costs about "
                "three hours and a seven-page slice, one page per shard, costs about three hours of wall-clock. That is "
                "four times cheaper than K-OPEN-22's price and it is the coarse screen (two windows instead of six) that "
                "buys the factor, which the quadgram channel's thirteen-sigma margin makes safe.",
         verdict="pass", artifact="analysis/lane_376_seven_keys.py"),
]

CLAIMS = [
    dict(id="K-INST-28", section="instruments, bars and calibration", lane="376", epistemic="established",
         text="Seven-rune keys are searchable at about three hours a page, not 12.4: a coarse two-window quadgram pass "
              "keeps the key (control at rank 1) and runs at 1.6 million keys per second, and only its survivors take the "
              "fine screen.",
         detail="29^7 = 1.7e10 keys. Coarse pass: two windows, best of shifts 0/1, pool of 100 000 of the whole space, "
                "1.6e6 keys/s measured. Fine pass: three windows on the survivors, then dp_key on 300, which the quadgram "
                "channel's margin (18-25 sd against a 5.4 sd bar for a keep of 300 out of 1.7e10) makes sound. The "
                "control page generated with the known seven-rune key returns at rank 1 with score -3.1204 and the "
                "expected plaintext. This reopens the row K-OPEN-22 had closed on cost: a seven-page slice is now an "
                "overnight job rather than a week, so L = 7 is a live family and not a bounded one.",
         evidence=["analysis/lane_376_seven_keys.py"], exp="EXP-376-SEVENCTL", supersedes="K-OPEN-22"),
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
        if c.get("supersedes"):
            if not has(c["supersedes"]):
                print("note: cannot supersede", c["supersedes"])
            else:
                cmd += ["--supersedes", c["supersedes"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
