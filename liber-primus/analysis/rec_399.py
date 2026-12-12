"""Record the completed corpus climb: fifty-six blocks, the length dependence of its floor, and the pages that stand out."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-439-CORPUSCLIMB2", lane="438",
         question="With the climb run over every unsolved block, does any page stand out - and where do its highest values "
                  "come from?",
         method="The thousand-restart climb of lane 437 on all fifty-six unsolved blocks, each beside its own rune-shuffled "
                "control, the sweep's exhaustive maximum quoted where it exists (analysis/lane_438_climb_corpus.json).  The "
                "highest pages were then decoded with the rotation and interrupter search and read by the lexicon "
                "(analysis/lane_439_deep55.py).",
         result="Fifty-six blocks, all negative, and the outliers explain themselves.  Climb values run from -20.003 to "
                "-16.532 against a mean of -19.325, and every value above -18.8 belongs to a short block: page 67 at 92 "
                "runes, 71 at 76, 72 at 85, 38 at 131 - pages on which the screen has only three twenty-five-rune windows "
                "to average, so its noise maximum rises.  Where the sweep has also run, fourteen blocks, the climb returns "
                "the exhaustive maximum exactly on thirteen and 0.134 short on page 22, never long.  And the highest pages "
                "decode to nothing: page 55's key EWODOB repairs to -13.659 with coverage 0.013, against 0.253 for a real "
                "reading - the same overfitting debris the rest of the corpus shows.",
         verdict="pass", artifact="analysis/lane_438_climb_corpus.json"),
]

CLAIMS = [
    dict(id="K-EX-41", section="4. What the cipher is not", lane="438", epistemic="established",
         text="No unsolved block carries a six-rune repeating key: over all fifty-six blocks the climb tops out at -16.532 "
              "to -20.003 with no page exceeding its own rune-shuffled control by more than a unit, and the highest pages "
              "decode to coverage 0.013 against 0.253 for a real reading.",
         detail="Supersedes the bounded K-EX-40 now that the walk is complete.  Instrument: the thousand-restart climb that "
                "reproduces the exhaustive sweep exactly on thirteen of fourteen blocks it can be checked against (0.134 "
                "short on the fourteenth, never long), so it under-reports and cannot manufacture a hit.  Results: mean "
                "-19.325, range -20.003 to -16.532; excesses over rune-shuffled controls -1.299 to +1.011.  The high end is "
                "a length effect, not a signal - page 67 is 92 runes, 71 is 76, 72 is 85, 38 is 131, and a short page gives "
                "the screen fewer windows to average.  The two pages that looked worth a second pass, 55 (-18.479, excess "
                "+1.011) and 46 (-18.568, +0.854), decode with the rotation and interrupter search to coverage 0.013 and "
                "nothing readable.  Evidence: analysis/lane_438_climb_corpus.json, analysis/lane_439_deep55.json.",
         evidence=["analysis/lane_438_climb_corpus.json", "analysis/lane_439_deep55.json"], exp="EXP-439-CORPUSCLIMB2"),
    dict(id="K-INST-63", section="3. Instruments", lane="438", epistemic="established",
         text="The screen's noise maximum depends on how much page it can read: blocks of 76 to 131 runes reach -16.5 to "
              "-18.7 where blocks of 240 and up reach -18.5 to -20.0, because a short block gives only three "
              "twenty-five-rune windows to average.  A bar for a page therefore has to be set at its own length.",
         detail="Fifty-six blocks, one climb each, sorted by length: 76, 85, 92 and 131 runes give -16.623, -16.845, -16.532 "
                "and -18.720; 196 to 273 runes give -18.479 to -19.931 with a mean of -19.325 and a scatter of half a unit.  "
                "The cause is arithmetic: with four windows of twenty-five runes a 92-rune block fills three of them, so the "
                "score is a mean over two of them instead of four and its maximum over any search rises accordingly.  "
                "Practice for the map: per-page bars, and no comparison between blocks of very different length.",
         evidence=["analysis/lane_438_climb_corpus.json"], exp="EXP-439-CORPUSCLIMB2"),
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
