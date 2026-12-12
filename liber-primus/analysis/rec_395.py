"""Record the monotone-path test and the campaign's interim verdict table."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-434-MONOTONE", lane="434",
         question="The body's phase walk should be monotone - a re-draw consumes an extra key symbol, and the body has no "
                  "bare F to consume a backward step - so does a monotone path screen beat the free choice per window?",
         method="The path aggregation of lane 430 was widened to any jump range (dlo, dhi) and two plants were scored at "
                "four and eight windows: one with the body's re-draws only, one with re-draws and four interrupters, each "
                "against the best of one and a half million random keys.  Three aggregations compared: the free choice per "
                "window, a symmetric path allowing two steps either way, and a monotone path allowing only zero to two "
                "steps forward (analysis/lane_434_monotone.py).",
         result="No variant wins, and the test is at the edge of its own resolution.  On the re-draw-only plant the free "
                "choice gives gaps of 6.283 and 6.557 at four and eight windows, the symmetric path 6.643 and 5.129, the "
                "monotone path 0.133 and 1.138 - the monotone path collapses because a window that happens to hold three "
                "re-draws needs a jump of three, and the run after it is then misread.  On the mixed plant the order "
                "reverses again (4.632, 1.817, 4.767 at four windows).  With a random maximum that swings half a unit "
                "between cells of the same sample, differences of one unit are not resolvable here, so the honest reading "
                "is that none of the three dominates and the free choice keeps its place by robustness rather than by "
                "power.",
         verdict="inconclusive", artifact="analysis/lane_434_monotone.json"),
    dict(id="EXP-435-CAMPAIGN", lane="417",
         question="What does the running full-space sweep of the unsolved blocks say so far, page by page?",
         method="Every finished block's state file is read into one table: the page's best of all 594 823 321 six-rune keys, "
                "the winner's key and qforward score, the repaired reading and its lexicon coverage "
                "(analysis/lane_422_page_table.py), beside the extremal z of the same maximum (analysis/lane_426_extremal.py) "
                "and the exhaustive five-rune maximum once that sweep reaches the page (analysis/lane_432_len5.py).",
         result="Eleven blocks finished, every one negative.  Best six-rune score -18.767 to -19.931, extremal z 9.89 to "
                "11.55 against 23.76 for a page that really carries a key; qforward -13.68 to -13.77; repaired coverage "
                "0.000 to 0.025 against 0.253 for the plant; lexicon re-reading of the pools 0.039 to 0.065.  The "
                "five-rune sweep, which is exhaustive for its length, gives -20.035 and -20.208 on the two pages it has "
                "reached, 0.73 and 0.89 below the six-rune maxima on the same pages - the expected loss from a smaller "
                "space.  So no block of the first eleven carries a six-rune key, and the table grows as the sweep does.",
         verdict="negative", artifact="analysis/lane_422_page_table.json"),
]

CLAIMS = [
    dict(id="K-INST-61", section="3. Instruments", lane="434", epistemic="established",
         text="A monotone phase path - the shape the body's mechanism implies, since a re-draw moves the key forward and no "
              "bare F moves it back - does not beat the free choice per window: it collapses to a gap of 0.133 where the "
              "free choice holds 6.283, because a window holding three re-draws needs a jump of three.",
         detail="Re-draw-only plant, three aggregations, four and eight windows, one and a half million random keys a cell: "
                "free choice 6.283 and 6.557, symmetric path 6.643 and 5.129, monotone path 0.133 and 1.138.  With re-draws "
                "plus interrupters the order changes again (4.632, 1.817, 4.767).  The measurement is at its own "
                "resolution - a random maximum swings half a unit between cells - so the conclusion is only that nothing "
                "dominates, which is enough: the free choice stays the sweep's screen, and the physical shape of the fault "
                "does not, by itself, buy a better one.",
         evidence=["analysis/lane_434_monotone.json", "analysis/lane_434_monotone.py"], exp="EXP-434-MONOTONE"),
]

CAMPAIGN = dict(id="K-EX-38", section="4. What the cipher is not", lane="417", epistemic="bounded",
                text="None of the eleven unsolved blocks swept so far carries a six-rune repeating key: each page's best of "
                     "594 823 321 keys sits at extremal z 9.89 to 11.55, twelve units below the 23.76 a page with a real key "
                     "reaches, and decodes to coverage 0.000 to 0.025 against 0.253.",
                detail="Running record, updated as the sweep advances: pages 16 to 26 with -18.767 to -19.931, z 9.89 to "
                       "11.55 against the empirical noise band and the plant's 23.76, qforward -13.68 to -13.77, repaired "
                       "coverage 0.000 to 0.025, pool lexicon coverage 0.039 to 0.065.  The exhaustive five-rune sweep "
                       "agrees on the pages it has reached (-20.035, -20.208).  Evidence: analysis/lane_422_page_table.py "
                       "and the per-page state files lane_417_page*_shard0.json; the claim is bounded rather than "
                       "established while the corpus is incomplete.",
                evidence=["analysis/lane_422_page_table.py"], exp="EXP-435-CAMPAIGN")


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS + [CAMPAIGN]:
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
