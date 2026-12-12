"""Record the completed five-rune sweep and the eight-window corpus climb."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-442-LEN5-CORPUS", lane="432",
         question="Does any unsolved block carry a five-rune repeating key, exhaustively?",
         method="All 29^5 = 20 548 319 five-rune keys scored on every unsolved block by the sweep's four-window screen - a "
                "space small enough to exhaust in twenty seconds a block - and the result read beside the exhaustive "
                "six-rune maximum of the same page wherever that has finished (analysis/lane_432_len5.py).",
         result="Fifty-six blocks, all negative.  Five-rune maxima run from -20.993 to -16.616, the high end again on the "
                "short blocks, and where both lengths have been swept - seventeen blocks - the five-rune maximum sits 0.834 "
                "below the six-rune one on average, which is what a space twenty-nine times smaller should cost.  Length "
                "five is therefore closed exhaustively across the corpus, and the previous closing of it (K-INST-23) had "
                "been rigid-phase only.",
         verdict="negative", artifact="analysis/lane_432_len5.json"),
    dict(id="EXP-441-W8CLIMB", lane="441",
         question="Do eight windows - the screen bought to survive dropped runes - change any block's verdict, and does any "
                  "page show the signature of a deletion-faulted key?",
         method="The climb of lane 437, re-aimed at the eight-window screen, run over every unsolved block beside a control "
                "made by shuffling that block's runes, and compared with the same block's four-window result.  A block whose "
                "key needed the finer screen would show a larger excess over its control at eight windows than at four "
                "(analysis/lane_441_climb_w8.py).",
         result="No page changes, and none shows the signature.  Eight-window excesses over control run -0.502 to +0.662 "
                "across fifty-six blocks, and the gain over the four-window excess is -1.218 to +1.342 with a median of "
                "+0.078 - scatter about zero, page for page.  A deletion-faulted key would need the finer screen and would "
                "therefore gain several units by it; nothing does.  So the eight-window campaign queued behind the six-rune "
                "sweep is now a confirmation rather than a test, and the deletion hypothesis is answered corpus-wide in "
                "half an hour rather than in nineteen.",
         verdict="negative", artifact="analysis/lane_441_climb_w8.json"),
]

CLAIMS = [
    dict(id="K-EX-42", section="4. What the cipher is not", lane="432", epistemic="established",
         text="No unsolved block carries a five-rune repeating key: the exhaustive 29^5 sweep over all fifty-six blocks tops "
              "out at -20.993 to -16.616, and on the seventeen blocks where both lengths have been run the five-rune maximum "
              "sits 0.834 below the six-rune one.",
         detail="Twenty million keys a block, four-window phase-free screen, every block of the corpus.  Range -20.993 to "
                "-16.616 with the high end on short blocks (the length effect of K-INST-63).  Paired comparison on seventeen "
                "blocks: mean difference -0.834, the arithmetic of a space twenty-nine times smaller.  This closes length "
                "five with fault tolerance, where K-INST-23 had closed it rigidly.",
         evidence=["analysis/lane_432_len5.json", "analysis/lane_432_len5.py"], exp="EXP-442-LEN5-CORPUS"),
    dict(id="K-INST-65", section="3. Instruments", lane="441", epistemic="established",
         text="The eight-window screen changes no block's verdict: excesses over shuffled controls are -0.502 to +0.662 and "
              "the gain over the four-window excess is -1.218 to +1.342 with median +0.078, so no block shows the signature "
              "a deletion-faulted key would produce.",
         detail="Fifty-six blocks climbed at eight windows beside their own rune-shuffled controls, compared page by page "
                "with the four-window climb of K-EX-41.  A key whose page drops runes needs the finer screen and would gain "
                "several units of excess by it; the observed gains are scatter about zero.  Consequence for the map: the "
                "deletion hypothesis (K-OPEN-10) is answered corpus-wide without the twenty-minute-a-block sweep, which "
                "remains queued as a confirmation, and the cheap instrument has now replaced the expensive one at both "
                "window counts on the same evidence.",
         evidence=["analysis/lane_441_climb_w8.json", "analysis/lane_441_climb_w8.py"], exp="EXP-441-W8CLIMB"),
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
