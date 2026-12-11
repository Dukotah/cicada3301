"""Record lanes 282-284: the per-page census, page repeats, and the two grids."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-282-PAGECENSUS", lane="282",
         question="Which of the 73 pages are readable by a simple map of the rune alphabet, under exact page numbers?",
         method="For every master page take the best of identity, all 29 Caesar shifts, atbash, and atbash plus all 29 shifts "
                "(an affine map of the 29-rune alphabet onto itself, which is what the book's early pages use), scored with the "
                "English rune-bigram table (analysis/lane_282_page_census.py). The reference level is the parable page measured in "
                "this lane at -2.707 with no cipher at all.",
         result="Twelve pages read: page 1 under plain atbash (A WARNING BELIEVE...), pages 4, 9, 10, 11, 12, 15 and 73 as "
                "cleartext (page 4 opens SOME WISDOM THE PRIMES ARE SACRED THE TOTIENT FUNCTION..., page 15 AN INSTRUCTION... WEST "
                "ANAL L THINGS, page 73 THE PARABLE...), and pages 5, 6, 7, 8 under atbash plus shift 3 (the parable of the master). "
                "The other 60 pages score no better than -4.29. Inside the first fifteen pages exactly two resist: page 13 (226 "
                "runes, best -4.69) and page 14 (93 runes, best -4.41).",
         verdict="pass", artifact="analysis/lane_282_page_census.py"),
    dict(id="EXP-283-REPEATS", lane="283",
         question="Do any pages carry repeated segments beyond what their own rune frequencies allow?",
         method="For every page find the longest repeated substring (>= 6 runes), its gap and its text, and compare with the "
                "longest repeat of 400 shuffles of the same page (fewer for long pages), same rune frequencies "
                "(analysis/lane_283_repeats.py).",
         result="The cleartext pages repeat naturally and longest - page 5 has a 29-rune repeat (its grid repeats AETHEREAL and "
                "VOID), page 7 27, page 10 22, page 11 20, page 9 16. The two pages that resist every affine map also carry long "
                "internal repeats: page 13 has 9 runes at gap 104, and page 14 has 10 runes at gap 65, both far beyond the largest "
                "repeat any shuffle of the same page produces (0 for every simulated page). Page 14's repeat begins at rune 2, so "
                "it covers the page opening.",
         verdict="pass", artifact="analysis/lane_283_repeats.py"),
    dict(id="EXP-284-GRIDMIRROR", lane="284",
         question="Do the two 5x5 grids read as text, alone or through the digit reversal that ties 1033 to 3301?",
         method="Verify both grids' arithmetic, then read each grid in three traversals with values as printed and with every "
                "value's digits reversed, taken mod 29 and as quotient/remainder mod 29, scored with the English rune-bigram table "
                "(analysis/lane_284_grids_mirror.py).",
         result="Both grids are exact: page 5's ten lines sum to 1033 and page 16's to 3301. The mirror is real (3301 reversed is "
                "1033 and both are prime) but it does not carry the grids into each other: no cell value of one appears in the other "
                "after digit reversal. No reading is English: page 5's best is -4.42 and page 16's best with reversal is -4.26, "
                "against -2.707 for the book's own cleartext page 73.",
         verdict="negative", artifact="analysis/lane_284_grids_mirror.py"),
]

CLAIMS = [
    dict(id="K-COR-45", section="corpus", lane="284", epistemic="established",
         text="The book carries two 5x5 grids, and their constants are digit reversals of each other: page 05.jpg's table of words "
              "and numbers has every line at 1033, and page 16's table of numbers has every line at 3301, with 3301 reversed = 1033 "
              "and both constants prime.",
         detail="This corrects what the corpus note and lane 276 assumed: the second grid is not another silent-page square, it is "
                "the table on the page that states the principles - SOME WISDOM, THE PRIMES ARE SACRED, THE TOTIENT FUNCTION IS "
                "SACRED, ALL THINGS SHOULD BE ENCRYPTED, KNOW THIS. Its cells are words (SHADOWS 341, AETHEREAL 366, BUFFERS 199, "
                "VOID 130, CARNAL 320, OBSCURA 226, FORM 91, MOBIUS 245, ANALOG 18, MOURNFUL 320, CABAL 341) mixed with numbers, and "
                "the corpus says this value matrix is the same one that appears in the OOB data. Both grids are 180-degree symmetric. "
                "The pairing matters for the mechanism question: the page that says the totient function is sacred is the one whose "
                "table is built on 1033, and the page that is actually written in the totient cipher (K-COR-34, K-COR-38) is page "
                "72, so the author's principles are used literally in both places. What the grids do not do is read as text, and "
                "their cells do not cross under digit reversal (EXP-284-GRIDMIRROR).",
         evidence=["analysis/lane_284_grids_mirror.py"], exp="EXP-284-GRIDMIRROR"),
    dict(id="K-OPEN-16", section="cipher mechanism", lane="283", epistemic="open",
         text="Pages 13 and 14 are the only pages of the first fifteen that resist every affine map of the rune alphabet, and both "
              "carry long internal repeats (9 runes at gap 104, 10 runes at gap 65).",
         detail="They are the natural next test of the author's mechanism because they sit inside the section whose neighbours are "
                "all readable - atbash for page 1, atbash plus shift 3 for 5-8, cleartext for 4 and 9-12 and 15 - so their cipher is "
                "a more specific choice by the author, not the absence of one. The repeat at page 14 starts at rune 2 and covers the "
                "page opening, which is what a periodic key produces when the plaintext resumes; a single repeat cannot fix a period, "
                "but a second page of the same kind could. Reopen with a period search over 13 and 14 jointly, with the totient "
                "stream at page-derived starts, or with a crib from their neighbours.",
         evidence=["analysis/lane_282_page_census.py", "analysis/lane_283_repeats.py"], exp="EXP-283-REPEATS"),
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
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", c["lane"],
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["promote", "--id", "K-COR-42", "--to", "established",
                          "--reason",
                          "The base-60 correction stands and is now joined by the identity of the second grid: it is page 05.jpg's "
                          "word table, not a silent-page square (K-COR-45, EXP-284-GRIDMIRROR). The note in this claim that the "
                          "corpus carries 'a second 5x5 grid whose lines all sum to 1033' should be read through K-COR-45.",
                          "--evidence", "analysis/lane_284_grids_mirror.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
