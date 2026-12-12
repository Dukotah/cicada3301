"""Record the phase-path screen: it lowers the noise floor, and pays for it on a faulted page."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-430-PATHPHASE", lane="430",
         question="If the screen respects the physics - the phase can only drift by a step a window, because every fault "
                  "moves the key by one - does it beat the free choice of phase per window?",
         method="A third aggregation in the compiled kernel: the per-window, per-phase scores are the same, but the score "
                "is the best path of phases whose drift between neighbouring windows is at most a set number of steps, "
                "found by a dynamic programme in nseg * L * (2 * slack + 1) additions a key (analysis/coarse_kernel.c, "
                "coarse_scores_path).  Measured against the mean on the same pages and the same random keys: a plant with "
                "four interrupters and re-draws, clean and with five per cent dropped runes, at eight windows, with slack "
                "one, two and three (analysis/lane_430_path.py, analysis/lane_430b_slack.py).",
         result="The constraint works and it does not win.  On a clean page it beats the mean: the noise maximum falls from "
                "-18.774 to -20.9 and the gap rises from 5.476 to 5.773 at slack three.  On a page that drops five per cent "
                "of its runes the order reverses - the mean holds a gap of 5.423 while slack one collapses to 0.831, slack "
                "two to 3.285 and slack three to 3.283 - because two faults inside one twenty-five-rune window need a jump "
                "of two, which is exactly what the path forbids.  No setting dominates: the path buys a lower noise floor "
                "and pays for it exactly where the body's own faults live, so the mean over windows stays the sweep's "
                "screen and the path is kept as a post-filter for pools.",
         verdict="inconclusive", artifact="analysis/lane_430b_slack.json"),
]

CLAIMS = [
    dict(id="K-INST-59", section="3. Instruments", lane="430", epistemic="established",
         text="Constraining the window phases to a path that drifts at most three steps a window lowers the space's noise "
              "maximum by about two units (-18.774 to -20.9 at eight windows) and lifts the gap on a clean plant (5.476 to "
              "5.773), but loses two units of gap once a page drops five per cent of its runes (5.423 to 3.283): the path "
              "buys a quieter screen and pays for it where the faults are.",
         detail="Third aggregation in the kernel: same per-window and per-phase scores, best phase path with bounded drift.  "
                "Eight windows, two million random keys a cell: clean gap 5.476 for the mean against 5.669, 5.544 and "
                "5.773 for slack one, two and three, with noise maxima -18.774 against -21.2, -20.7 and -20.9; at five per "
                "cent dropped runes, 5.423 for the mean against 0.831, 3.285 and 3.283.  Two faults inside one "
                "twenty-five-rune window need a jump of two, so a bounded path misreads the windows after it - which is "
                "precisely the fault K-INST-54 showed eight windows were bought to survive.  Kept for the map as a "
                "post-filter, not as the sweep's screen.",
         evidence=["analysis/lane_430b_slack.json", "analysis/lane_430_path.py"], exp="EXP-430-PATHPHASE"),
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
