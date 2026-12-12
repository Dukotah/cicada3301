"""Record lane 324: the anti-repeat apparatus does not know where words end."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-324-ANATOMY", lane="324",
         question="Is the lag-1 repeat deficit produced by a mechanism that sees only the rune stream, or by one that "
                  "knows where words end - a spelling rule of the kind runic writing uses for its geminates?",
         method="The corpus was re-parsed keeping word boundaries, and the lag-1 adjacencies were split into those inside "
                "a word and those at a junction between two words. For each class the number of equal adjacent runes was "
                "compared with the monogram-conditional expectation sum f_j (f_j - 1) / n of the same class, and the "
                "deficit was broken down per rune (analysis/lane_324_repeat_anatomy.py).",
         result="The two classes lose repeats at the same rate. Inside words 107 equal pairs of 13 084 where the page's own "
                "monograms give 451.13, ratio 0.2372, z -16.49; across the 731 word junctions 6 of 25.17, ratio 0.2384, "
                "z -3.89. The ratio is the same to the third decimal on a sample four times smaller. The loss is also spread "
                "over all runes in proportion to their frequency - every frequent rune sits between -4.0 and -3.5 sigma, no "
                "rune carries the deficit alone - so the probability of a redraw does not depend on which rune repeated.",
         verdict="pass", artifact="analysis/lane_324_repeat_anatomy.py"),
]

CLAIMS = [
    dict(id="K-COR-68", section="cipher mechanism", lane="324", epistemic="established",
         text="The anti-repeat apparatus is blind to word boundaries: it suppresses a repeated rune at the same rate "
              "inside a word (0.2372 of expectation) and across a junction between two words (0.2384), and it suppresses "
              "every rune in proportion to its own frequency. It is therefore a redraw on the symbol stream, not a "
              "spelling rule, which retires the last orthographic reading of the deficit.",
         detail="EXP-324-ANATOMY. Runic writing does not write doubled letters, so a corpus derived from runic spelling "
                "would lose repeats inside words only. The corpus does not behave that way: 107 equal pairs of 13 084 "
                "inside words against 451.13 expected (z -16.49) and 6 of 731 junctions against 25.17 (z -3.89), the same "
                "ratio to three decimals. The per-rune breakdown is flat as well - all frequent runes sit between -4.0 and "
                "-3.5 sigma of their own expectation, none of them singled out - so the redraw is uniform in the rune, "
                "which is exactly the assumption the repair model of K-COR-53 and K-COR-54 encodes. Implied repairs over "
                "the corpus: 344 inside words plus 19 at junctions, 363 total, i.e. 363 key positions consumed by a second "
                "draw rather than by plaintext.",
         evidence=["analysis/lane_324_repeat_anatomy.py", "analysis/lane_324_repeat_anatomy.json"],
         exp="EXP-324-ANATOMY"),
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
