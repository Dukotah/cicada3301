"""Record the min-aggregation test: a tempting fix for the partial-fit maximum that does not work."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-428-MINAGG", lane="428",
         question="If the space's maximum is set by keys that fit part of a window (K-INST-55), does scoring a key by "
                  "its worst window suppress the noise faster than the signal?",
         method="The compiled screen gained a second aggregation: the same per-window, per-phase standardised quadgram "
                "scores, but the key's score is the minimum over the windows instead of the best mean over the spans "
                "(analysis/coarse_kernel.c, coarse_scores_min).  Both aggregations are then applied to the same two pages "
                "- a three-hundred-rune plant carrying a key, and body page 16 - at four and eight windows, with the true "
                "key's score read beside the best of four million random keys (analysis/lane_428_minagg.py).",
         result="It does not.  At four windows the mean gap is 4.195 and the min gap 4.930; at eight windows the mean gap "
                "is 5.229 and the min gap 4.591.  The min does move the noise down - the plant's four-million-key maximum "
                "falls from -18.242 to -21.904 - but it moves the real key's score down by almost as much (-14.047 to "
                "-16.974), because a key that is right still loses whole windows to interrupters and re-draws.  So the "
                "partial-fit advantage is not what limits the screen, and the mean over windows stays.",
         verdict="negative", artifact="analysis/lane_428_minagg.json"),
]

CLAIMS = [
    dict(id="K-INST-57", section="3. Instruments", lane="428", epistemic="established",
         text="Aggregating the windows by their worst rather than their mean does not widen the gap between a real key and "
              "the space's noise (4.93 against 4.20 at four windows, 4.59 against 5.23 at eight): the noise falls, but "
              "the real key falls with it, because a correct key still loses whole windows to interrupters and re-draws.",
         detail="Same statistic, two aggregations, same pages: plant with key OWJBDC and body page 16, four million "
                "random keys a cell.  Mean aggregation: plant key -14.047 and random maximum -18.242 at four windows, "
                "-13.297 and -18.526 at eight.  Minimum aggregation: -16.974 and -21.904, then -16.974 and -21.565.  The "
                "point for the map is that K-INST-55's partial-fit maximum is not a defect to be engineered away: it is "
                "the same fault tolerance that makes the screen survive a page's interrupters, and any aggregation that "
                "punishes a badly-reading window punishes a good key on a faulted page just as hard.",
         evidence=["analysis/lane_428_minagg.json", "analysis/lane_428_minagg.py"], exp="EXP-428-MINAGG"),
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
