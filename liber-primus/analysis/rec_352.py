"""Record the completed five-rune sweep: the family is closed on all sixty pages.

Lane 319 enumerated every five-rune repeating key (29^5 = 20 511 149) against every unsolved block, with a control
page generated from a known five-rune key.  The run has finished, so the family can be recorded as excluded rather
than as running.
"""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-319-FIVEKEYS", lane="319",
         question="Does any five-rune repeating key decode any unsolved page of the book?",
         method="For every unsolved block and every one of the 20 511 149 five-rune keys, tile the key over the "
                "block's first 120 runes and score a piecewise window of 25 (best of shifts 0 and 1), keep the best 250 "
                "keys per page, then decode each kept key with the two-draw repair decoder (rate 0.775) and certify the "
                "result with the phrase/lexicon certificate. Control on the same run: a page generated from the known "
                "key (3, 11, 20, 7, 25) must come back at rank 1, and it does, with overlap 1.000 and score -3.103 "
                "(analysis/lane_319_five_keys.py, checkpoint analysis/lane_319_five_keys.json).",
         result="No key decodes any page. Sixty blocks complete; the best score across the corpus is -3.5757 and the "
                "worst of the sixty bests is -4.0009 (mean -3.865), all far from the control's -3.103, and the "
                "certificate finds zero word pairs on every page - not one of the sixty winning decodes contains a "
                "single dictionary pair, and the longest dictionary word anywhere in the sixty is five letters. The "
                "control returns its key at rank 1 of 20 511 149, so the screen's power is not in question; the family "
                "is empty.",
         verdict="negative", artifact="analysis/lane_319_five_keys.py"),
]

CLAIMS = [
    dict(id="K-EX-29", section="4. Classes excluded, and the bound that comes with each", lane="319",
         epistemic="established",
         text="Five-rune repeating keys are excluded: all 20 511 149 of them were run against all sixty unsolved "
              "blocks, with the control page recovered at rank 1, and no page produced a single dictionary word pair.",
         detail="Best score -3.5757 (block 65) against the control's -3.103 and against a top-250 false-positive floor "
                "of about -3.9; mean of the sixty bests -3.865. The phrase certificate returns zero pairs on all sixty "
                "pages and a longest dictionary word of five letters, i.e. the level of accident. This closes the "
                "five-rune row of the enumeration ladder that K-OPEN-20/22 describe; the six-rune row is running and "
                "the seven-rune row costs 12.4 hours a page, so the ladder now ends at seven.",
         evidence=["analysis/lane_319_five_keys.py", "analysis/lane_319_five_keys.json"], exp="EXP-319-FIVEKEYS"),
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
