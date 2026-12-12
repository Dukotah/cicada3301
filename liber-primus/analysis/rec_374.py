"""Record the cheapest phase-free screen configuration that still rescues an early interrupter."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-406-SCREENCOST", lane="406",
         question="How cheap can the phase-free screen be and still keep a true six-rune key?",
         method="Six plantings of six-rune keys into book English with four interrupters among the first forty runes, scored "
                "on the book-register mixture against 60 000 random keys, with four configurations of increasing cost: one "
                "window at phase 0; two windows at two phases; two windows at all six phases; four windows at all six phases. "
                "Cost is counted in quadgram lookups per key, and the true key's z converted to the expected number of "
                "random keys of the 5.9e8 space that beat it (analysis/lane_406_screen_cost.py).",
         result="Two windows at all six phases is the corner worth taking. Cost 264 lookups per key against 97 for the "
                "sweep's rigid prefix - 2.7 times - and it holds z 6.1 to 14.1, median 7.5, where the rigid window gives 0.6 "
                "to 9.8, median 2.1. Two windows at two phases is worthless (median 0.7): the drift exceeds one step inside "
                "the first window. Four windows at all six phases reads z 19.9 to 24.7 for 528 lookups, 5.4 times the rigid "
                "cost, so it buys margin the two-window version does not need - at a median z of 7.5 the expected number of "
                "random competitors in the whole space is already far below one.",
         verdict="pass", artifact="analysis/lane_406_screen_cost.py"),
]

CLAIMS = [
    dict(id="K-INST-41", section="5. Instruments and their limits", lane="406", epistemic="established",
         text="A screen of two twenty-five-rune windows, each trying all phases of a six-rune key, costs 2.7 times the rigid "
              "prefix it replaces and keeps a planted key's margin at z 6 to 14 on pages whose interrupters sit in the "
              "opening, where the rigid screen collapses to z 0.6 to 9.8.",
         detail="Six plantings with the first interrupter at runes 0, 2, 3, 4, 4 and 12. Rigid single window: z 0.6 to 9.8, "
                "median 2.1. Two windows at two phases: -0.5 to 5.0, median 0.7, useless because the drift exceeds one step "
                "inside the first window. Two windows at all six phases: 6.1 to 14.1, median 7.5, at 264 quadgram lookups "
                "per key against 97. Four windows at all six phases: 19.9 to 24.7 at 528 lookups. At z 7.5 the Gaussian tail "
                "puts the number of random keys of the 594 823 381-member space expected to beat the true key far below one, "
                "so the cheap configuration is sufficient and the expensive one buys margin rather than capability. This is "
                "the configuration a corrected sweep should use.",
         evidence=["analysis/lane_406_screen_cost.json"], exp="EXP-406-SCREENCOST"),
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
