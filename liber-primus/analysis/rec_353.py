"""Record that the interrupter hint does not extend to the body, so it is not a crib.

K-COR-74 carried one positional hint from 03.jpg.  Carrying it to the body is the only way it could ever help, and it
does not survive: F sits inside the spread every other rune class shows.
"""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-366-FPOSITIONS", lane="366",
         question="Do F runes mark word starts in the unsolved body, as the solved pages' interrupters hint, and would "
                  "that be a usable crib?",
         method="Take the body's own text with its separators intact (9 relikd files, 12 956 runes, the same count the "
                "external campaign reports), and for every one of the 29 rune classes measure the share of its "
                "occurrences that immediately follow a word separator, against the baseline share of all runes that do "
                "(analysis/lane_366_f_positions.py). Twenty-nine classes rather than F alone, because a single elevated "
                "class means nothing unless it stands out from the spread the others show. Same statistic on the three "
                "solved pages for contrast.",
         result="F is not special. Body baseline 0.2234; F occurs 458 times, follows a separator 117 times, rate 0.255, "
                "enrichment 1.143. Across the 29 classes enrichment has mean 1.000 and sd 0.078, with the maximum at "
                "1.152 (E) and the minimum at 0.887 (S), so F is the fourth highest and inside 1.9 sd of the mean - "
                "exactly what one elevated class in twenty-nine looks like by accident. On the solved pages F's rate is "
                "0.312 on 03.jpg (16 F runes) and 0.400 on 14.jpg (5), both above their baselines, but that is the "
                "population the beam had already selected from, and at five and sixteen events it is not a measurement. "
                "So the hint stays local to the chosen interrupters of one page and carries no information into the "
                "body: there is no word-start crib in the F positions.",
         verdict="negative", artifact="analysis/lane_366_f_positions.py"),
]

CLAIMS = [
    dict(id="K-COR-75", section="1. Corpus and transcription", lane="366", epistemic="bounded",
         text="The F rune does not mark word starts in the unsolved body - enrichment 1.143 against a spread over the "
              "29 classes of mean 1.000 and sd 0.078 - so the solved pages' interrupter hint does not become a crib.",
         detail="12 956 body runes, baseline 0.2234 of all runes follow a separator, F 0.255 (117 of 458). The class "
                "maximum is 1.152 (E) and the minimum 0.887 (S), so F sits inside the accidental spread. This closes the "
                "one lead K-COR-74 opened in the only place it could have mattered: a decoder of the body learns nothing "
                "from where the F runes are relative to word boundaries, which removes a proposed crib from the search "
                "space rather than adding one.",
         evidence=["analysis/lane_366_f_positions.py"], exp="EXP-366-FPOSITIONS"),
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
