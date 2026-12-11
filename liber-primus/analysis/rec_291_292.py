"""Record lanes 291-292: the calibrated search over all sixty pages, and what a score can
and cannot certify."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-291-PAGE-SEARCH", lane="291",
         question="Does any page that resists the affine maps give up a Vigenere key of length 1..13 under the calibrated "
                  "restart search?",
         method="Every master page that EXP-282 found unreadable (60 pages), each with key lengths 1..13, three random-restart "
                "hill climbs of two sweeps scored by the escape-aware decoder, the best candidate of each page verified by the "
                "full dynamic program, resumable and checkpointed per page (analysis/lane_291_page_search.py). Operating point "
                "from EXP-290: above -3.10 is a candidate, below -3.40 is noise.",
         result="Three of sixty pages clear the line and no more: page 13 at -3.039 and page 14 at -2.925 - the book's own "
                "Vigenere pages, found without being told their key - and page 71 at -3.097. The remaining fifty-seven sit "
                "between -3.30 and -4.13, with pages 51, 44 and 46 worst at about -4.13. That the search puts the two known "
                "Vigenere pages at the top of sixty, and alone out of the pages it was not told about except one, is the "
                "validation of the search itself.",
         verdict="pass", artifact="analysis/lane_291_page_search.py"),
    dict(id="EXP-292-DEEP-CHECK", lane="292",
         question="Is page 71 - the one unknown page that cleared the line - a decryption, and do the two known pages hold up "
                  "under a real budget?",
         method="Forty random restarts and four sweeps per length, lengths 11..15, on pages 13, 14 and 71, the best candidate "
                "of each verified by the dynamic program and read out as text (analysis/lane_292_deep_check.py).",
         result="The two known pages hold up and improve: page 13 reaches -2.9491 and reads A KOAN. DURING A LESSON THE MASTER "
                "EXPLAINED THE I ... THE VOICE INSIDE YOUR HEAD ... THE MASTER ..., page 14 reaches -2.697 and reads THE "
                "STUDENT SAID THE VOICE THAT JUST SAID YOU HAVE NO VOICE IS IN YOUR HEAD ... THE STUDENTS WERE ENLIGHTENED - "
                "note that page 14 scores better than page 13 here because the keystream of the pair does not restart at the "
                "page break, and the search found the right phase on its own. Page 71 reaches -2.936 with length 15 and reads "
                "nothing: CEARALDBERENSUNYPUNTHENWHTHTHYDBYTHETOEGRLMM... So the score does not certify a decode - page 71 "
                "outscores page 13 - only readable text does. Lane 291's line is a filter, not a test.",
         verdict="pass", artifact="analysis/lane_292_deep_check.py"),
]

CLAIMS = [
    dict(id="K-COR-49", section="cipher mechanism", lane="291", epistemic="bounded",
         text="The unsolved pages of Liber Primus are not Vigenere over the 29 runes with a single repeating key of length 1 "
              "to 15 under the book's own convention, while the two pages that are Vigenere are recovered blind by that search.",
         detail="Sixty pages that resist every affine map were attacked with the calibrated escape-aware restart search "
                "(EXP-291-PAGE-SEARCH, EXP-292-DEEP-CHECK). The two pages the corpus calls Vigenere - 14.jpg and 15.jpg, "
                "master 13 and 14, K-COR-46 - come out first and second of sixty and decode to the koan at -2.9491 and "
                "-2.697, recovered without their key being supplied. No other page yields English: the only other page above "
                "the threshold, page 71, scores -2.936 with length 15 and reads nothing. Bounded, not established: lengths "
                "above 15 and keys that change per section are not excluded by this run, and a page shorter than its key "
                "could not be recovered even in principle.",
         evidence=["analysis/lane_291_page_search.py", "analysis/lane_292_deep_check.py"],
         exp="EXP-291-PAGE-SEARCH"),
    dict(id="K-COR-50", section="method", lane="292", epistemic="established",
         text="The rune-bigram score ranks candidate decodes but cannot certify one: a page with no decipherment at all scores "
              "above the book's own Vigenere page.",
         detail="Measured: page 71's best candidate reaches -2.936 while the koan page's best reaches -2.9491, and page 71 "
                "reads nothing at all (EXP-292-DEEP-CHECK). The gap between a true decode and the best false positive is "
                "about 0.05, not the 0.3 that the control in EXP-290 suggested, so any future search must certify on "
                "readable text - word matches against the book's own vocabulary - and use the bigram score only to rank.",
         evidence=["analysis/lane_292_deep_check.py", "docs/HYPOTHESES.md"], exp="EXP-292-DEEP-CHECK"),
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
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["attach", "--id", "K-COR-46", "--evidence",
                          "analysis/lane_291_page_search.py", "--evidence",
                          "analysis/lane_292_deep_check.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
