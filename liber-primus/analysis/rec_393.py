"""Record the dictionary-key test at every length, with the fault-tolerant screen and a control on the solved pages."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-431-WORDKEYS", lane="431",
         question="Is a dictionary word of five to thirteen runes the repeating key of any block - with the screen that "
                  "tolerates the body's faults, which the earlier exclusions did not?",
         method="Seven thousand three hundred and ten distinct runic keys of five to thirteen runes, built from the "
                "corpora the puzzle's allusions point at (Mabinogion, Self-Reliance, the rune poem, the solved plaintext, "
                "the thematic and expanded word lists) and from the book's own cleartext words, transliterated by the "
                "book's own orthography (DIVINITY becomes DIUINITY, CIRCUMFERENCE thirteen runes).  Every key is scored on "
                "every finished block by the same four-window fault-tolerant screen the sweep uses, and the bar is the "
                "strictest available: a word has to beat the best of all 594 823 321 six-rune keys the page's sweep already "
                "found (analysis/lane_431_words.py).",
         result="No word comes close, and the control shows the screen would have seen one.  On ten blocks the best "
                "dictionary key reaches -21.296 to -22.138 while the page's own sweep maximum is -18.767 to -19.931, so "
                "every word is 1.42 to 2.75 units below keys the sweep has already rejected.  Against that, the two keys "
                "the book states score far above every body page on their own pages: DIUINITY on 03.jpg reaches -13.773 "
                "and FIRFUMFERENFE on 14.jpg -10.699, while the same two keys on block 16 sit at -24.735 and -23.787.  So "
                "the screen separates a real word key from a body page by six to eight units, and no word of any length "
                "five to thirteen does anything of the kind.",
         verdict="negative", artifact="analysis/lane_431_words.json"),
]

CLAIMS = [
    dict(id="K-EX-37", section="4. What the cipher is not", lane="431", epistemic="established",
         text="No dictionary word of five to thirteen runes is the repeating key of any block: over 7 310 runes-keys on ten "
              "blocks the best word sits 1.4 to 2.7 units below the maximum a full 29^6 sweep reaches on the same page, "
              "while the book's own two keys score six to eight units above every body page on their own pages.",
         detail="Population: 7 310 distinct runic keys of lengths five to thirteen from the corpora the puzzle alludes to "
                "and from the book's cleartext, transliterated in the book's orthography.  Screen: the sweep's four-window, "
                "phase-free, book-register mixture, so a faulted page is not disqualified by its interrupters or its "
                "re-draws - the reason lengths below eight and the fault tolerance itself were open after K-EX-33 (rigid, "
                "eight to twenty-four) and K-INST-23 (rigid, up to twenty).  Bar: the page's own best-of-space, so a word "
                "must beat keys already rejected.  Result: best word -21.296 to -22.138 against maxima -18.767 to -19.931, "
                "margin -1.42 to -2.75.  Control: DIUINITY on 03.jpg -13.773, FIRFUMFERENFE on 14.jpg -10.699, both keys "
                "on block 16 -24.735 and -23.787.  Together with K-EX-31 to K-EX-36 this closes every literary source of a "
                "repeating key the map can name.",
         evidence=["analysis/lane_431_words.json", "analysis/lane_431_words.py"], exp="EXP-431-WORDKEYS"),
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
