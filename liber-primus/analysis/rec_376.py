"""Record the deletion robustness table and the launch of the corrected sweep."""
import json
import os
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
HERE = os.path.dirname(os.path.abspath(__file__))


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-408-PSCREENS", lane="408",
         question="Can the corrected screen be run over the real corpus, and what does it report on live pages?",
         method="analysis/lane_408_pscreen_sweep.py enumerates the 29^6 space for a page in batches of 100 000, scores with "
                "pscreen's two windows on the book-register mixture, keeps a 4 000-key pool, is resumable by batch offset, "
                "and finishes each page by re-ranking the pool over eight windows, confirming the best fifty with qforward, "
                "and searching the winner's F runes for interrupters. Launched on the first four unsolved blocks "
                "(16, 17, 18, 19), one process a page.",
         result="Running at 115 000 keys a second per process on the loaded machine, i.e. about 1.4 hours per page, with the "
                "state file resuming correctly after a 10^6-key slice. The first live page was still in its coarse pass when "
                "this was recorded, so the lane stands as the corrected campaign's instrument and harness rather than as a "
                "result on a page.",
         verdict="pass", artifact="analysis/lane_408_pscreen_sweep.py"),
    dict(id="EXP-409-DELETIONS", lane="409",
         question="Does a window-based screen also survive dropped runes, the mirror of the interrupter fault?",
         method="Plant six-rune keys in book English and fault them five ways: clean, four interrupters in the opening, 2 per "
                "cent of runes dropped with the key still turning, 5 per cent dropped, and interrupters with 2 per cent "
                "dropped. Score each with one window (the rig's rigid case, twenty-five runes at a fixed phase) and with "
                "pscreen's two windows, against 60 000 random keys, three plantings a cell (analysis/lane_409_deletions.py).",
         result="Windows absorb both faults and the second one cheaply. Mean z, rigid then pscreen: clean 16.2 and 20.8; four "
                "early interrupters 6.2 and 7.8; 2 per cent dropped 13.5 and 15.3; 5 per cent dropped 9.1 and 12.4; "
                "interrupters plus 2 per cent dropped 5.8 and 7.4. Dropped runes cost less than interrupters at comparable "
                "rates because they are spread through the window while an early interrupter breaks the rest of the window it "
                "falls in. In every cell the window screen is at least as good as the rigid one, and the worst cell still sits "
                "at z 7.4, where the expected number of random keys of the whole space that beat the truth is far below one.",
         verdict="pass", artifact="analysis/lane_409_deletions.py"),
]

CLAIMS = [
    dict(id="K-INST-43", section="5. Instruments and their limits", lane="409", epistemic="established",
         text="A two-window screen with a free phase per window survives dropped runes as well as inserted ones: at 5 per cent "
              "of runes dropped it holds z 12.4, and with four early interrupters on top of 2 per cent dropped, 7.4 - in "
              "every cell at least as good as the rigid screen, and above the level that keeps a true key at the top of the "
              "six-rune space.",
         detail="Three plantings a cell, 60 000 random keys: clean 20.8 against rigid 16.2; four early interrupters 7.8 against "
                "6.2; 2 per cent dropped 15.3 against 13.5; 5 per cent dropped 12.4 against 9.1; interrupters with 2 per cent "
                "dropped 7.4 against 5.8. The asymmetry between the two faults is positional: a dropped rune is as likely to "
                "fall late in a window as early, while an interrupter placed at rune 3 of a twenty-five-rune window spoils the "
                "remaining twenty-two. This extends K-OPEN-10's deletion class from 'never searched' to 'searchable by window "
                "screens at this rate', though no rate for the body is established and a high rate would still defeat any "
                "screen.",
         evidence=["analysis/lane_409_deletions.json"], exp="EXP-409-DELETIONS"),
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
