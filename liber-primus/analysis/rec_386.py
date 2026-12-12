"""Record the two live instruments of the new sweep: the cross-page pool intersection, and the screen's own calibration."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-421-JOINT", lane="421",
         question="If the book reused a six-rune key on two of its pages, can that be seen without sweeping for it - and "
                  "how many shared keys does chance produce?",
         method="Each page's sweep leaves a pool of four thousand keys that make that page read best, so two pages can be "
                "compared after the fact: the pools are intersected at several depths and the count is set against the "
                "null, where two independent pools of T keys out of 594 823 321 share T^2/N on average - 0.027 a pair at "
                "T = 4 000, 0.0002 at T = 100.  This is the one test the per-page screen cannot make, and it costs only "
                "the reading of state files already on disk (analysis/lane_421_joint.py).",
         result="Nothing shared, and the null is small enough to care.  On the seven body pages finished so far - "
                "twenty-eight pairs - the null expects 0.753 shared keys at depth 4 000, 0.047 at 1 000 and 0.012 at "
                "500; the observed counts are zero at every depth.  That is one page short of informative as a negative: "
                "when all fifty-six blocks are in there are 1 540 pairs, the null rises to forty-one coincidences at "
                "depth 4 000 while staying at 0.007 at depth 50, so the test will then either be clean at a bar chance "
                "cannot reach or it will hand over a candidate pair to examine.",
         verdict="pass", artifact="analysis/lane_421_joint.py"),
    dict(id="EXP-422-CALIBRATION", lane="422",
         question="How far below an English page does the sweep's own statistic sit for a real body page - is the "
                  "per-page negative calibrated or just a number?",
         method="The same statistic is read off two populations: the plant of EXP-418, which is a body page's cleartext "
                "enciphered under a six-rune key with four interrupters and re-draws, and the body pages the sweep has "
                "finished, where the score reported is the maximum over all 594 823 321 keys - so the null is the "
                "extreme value of that space, not a typical draw (analysis/lane_422_page_table.py).",
         result="A gap wide enough to read a page by.  The plant's best is -12.164 and its qforward -11.727; the six body "
                "pages finished so far top out between -18.767 and -19.874, median -19.315, and their qforward sits "
                "between -13.676 and -13.765.  So an English page under a six-rune key clears a body page's best by 6.6 "
                "units on the screen and by about 1.9 on qforward, and a page carrying such a key cannot hide inside the "
                "noise band the space produces.  What the sweep reports per page is therefore a calibrated negative, and "
                "the table is re-runnable as the remaining blocks finish.",
         verdict="pass", artifact="analysis/lane_422_page_table.json"),
]

CLAIMS = [
    dict(id="K-INST-51", section="3. Instruments", lane="421", epistemic="established",
         text="Two pages' key pools can be intersected as a test of key reuse, with the null T^2/N a pair: with the "
              "bodies finished so far twenty-eight pairs share nothing at any depth where chance expects 0.75, and at "
              "fifty-six blocks the depth-50 bar stands at 0.007 coincidences.",
         detail="A per-page screen cannot couple pages, but the pools it leaves can: two independent pools of T keys out "
                "of 594 823 321 share T^2/N on average, 0.027 a pair at T = 4 000 and 5e-6 at T = 50.  Seven body pages, "
                "twenty-eight pairs: observed zero at depths 4 000, 1 000, 500, 100 and 50 against expected 0.753, "
                "0.047, 0.012, 0.0005 and 0.0002.  Too few pairs yet to be a negative, and the instrument's value is "
                "scheduled: at fifty-six blocks the depth-4 000 null is forty-one coincidences to sift and the depth-50 "
                "bar is unreachable by chance, so any hit there is a candidate for a reused key "
                "(analysis/lane_421_joint.py, re-runnable).",
         evidence=["analysis/lane_421_joint.py", "analysis/lane_421_joint.json"], exp="EXP-421-JOINT"),
    dict(id="K-INST-52", section="3. Instruments", lane="422", epistemic="established",
         text="The sweep's statistic is calibrated against a planted English page: the best of 594 823 321 keys reaches "
              "-12.164 there and only -18.767 to -19.874 on the six body pages measured, a 6.6-unit margin, with "
              "qforward separating them by 1.9.",
         detail="Both numbers are maxima over the same space, so the comparison is between extremes, not between typical "
                "draws: the plant (cleartext of block 9 under a six-rune key with interrupters and re-draws) tops out at "
                "-12.164 coarse and -11.727 qforward; the body pages 16 to 21 top out at -18.767, -19.315, -19.392, "
                "-19.304, -19.874 and -19.466, with qforward -13.676 to -13.765.  Consequence for the map: a page "
                "carrying a six-rune key could not hide inside the band a full-space sweep produces, so each page's "
                "verdict is a calibrated negative rather than an absence of evidence "
                "(analysis/lane_422_page_table.py, re-runnable as the corpus finishes).",
         evidence=["analysis/lane_422_page_table.json"], exp="EXP-422-CALIBRATION"),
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
