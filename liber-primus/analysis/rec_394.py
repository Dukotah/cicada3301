"""Record the consensus test: four sliding-window statistics agree, and their agreement is not evidence."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-433-CONSENSUS", lane="433",
         question="Does an instrument that fails differently from the pool's own screen - eight windows, constrained "
                  "phase paths, and the lexicon - find a weak candidate the pool's mean-quadgram ranking underrated?",
         method="Every finished block's pool of four thousand keys is scored four ways: the four-window mean that built it, "
                "an eight-window mean, the constrained phase-path score at four and at eight windows, and the decoded text's "
                "lexicon coverage.  Each statistic is standardised against four thousand random keys on the same page, and "
                "a candidate's consensus is its worst of the four z values, so a key has to be good on all of them at once "
                "(analysis/lane_433_consensus.py).",
         result="The four agree - and the agreement is worth nothing.  Every page's best consensus sits at z 6.98 to 7.93 "
                "against a random key's best of 3.05 to 4.52, so the pool is clearly selected; but the text of every one "
                "of those candidates is unreadable, coverage 0.000 to 0.038, where a genuine key reads 0.253.  The "
                "statistics are not independent instruments: they share one quadgram table and one set of windows over the "
                "same runes, so a key that fits part of a page fits it under all four, and the eight-window and path "
                "variants rank a pool key at z 7 to 8 whatever its mean4 z.  What stays independent is readability, and "
                "that says no.",
         verdict="negative", artifact="analysis/lane_433_consensus.json"),
]

CLAIMS = [
    dict(id="K-INST-60", section="3. Instruments", lane="433", epistemic="established",
         text="Sliding-window quadgram statistics are not independent instruments: a key selected on the four-window mean "
              "scores z 7 to 8 on the eight-window and phase-path variants as well, against a random key's 3 to 4.5, while "
              "its text stays unreadable at coverage 0.000 to 0.038 - so agreement among them is not corroboration and the "
              "lexicon is the only independent check.",
         detail="Eleven blocks, pools of four thousand, four statistics standardised against four thousand random keys a "
                "page.  Best consensus a page: 6.98, 7.15, 7.16, 7.29, 7.30, 7.33, 7.33, 7.35, 7.57, 7.70, 7.93; best "
                "consensus a random key reaches: 3.05 to 4.52.  Every winning candidate decodes to coverage 0.000 to 0.038 "
                "against 0.253 for a real key.  The lesson for the map is a discipline one: the screens built in lanes 427, "
                "428 and 430 all read the same runes with the same table, so the only cross-check with real independence - "
                "K-INST-58's lexicon - remains the one that decides.",
         evidence=["analysis/lane_433_consensus.json", "analysis/lane_433_consensus.py"], exp="EXP-433-CONSENSUS"),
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
