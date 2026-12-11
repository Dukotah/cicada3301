"""Record lanes 293-296: three certificates tried, one usable; and the autokey refuted."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-293-CERT-LEXICON", lane="293",
         question="Can a decode be certified by how much of it falls inside words of the book's own English?",
         method="Lexicon of the 602 words that occur at least twice in the corpus's English translations, best "
                "segmentation by dynamic program, coverage = fraction of letters inside lexicon words, words of two "
                "letters and longer; applied to the book's cleartext page, the two recovered koan pages, page 71 and to "
                "shuffled and uniform controls (analysis/lane_293_certificate.py).",
         result="Not as built: two-letter words let noise inflate. The cleartext page reaches 0.72 and the recovered koan "
                "0.754, but a shuffled copy of the koan reaches 0.476 and page 71 - which reads nothing - 0.548, above the "
                "shuffled control and near the true decode. The certificate has to exclude short words.",
         verdict="negative", artifact="analysis/lane_293_certificate.py"),
    dict(id="EXP-294-CERT-NGRAM", lane="294",
         question="Can a decode be certified by a character n-gram model of the book's English?",
         method="Four-gram model over letters and space, trained on the corpus's translations (50 363 n-grams), scoring "
                "candidate decodes rendered to letters; the same controls as EXP-293 (analysis/lane_294_certificate_ngram.py).",
         result="No: the margin collapses. The cleartext page scores -2.907 and the recovered koan page -3.141, but page 71 "
                "scores -3.435 against -3.379 for a shuffled koan and -3.330 for uniform letters, and the separation "
                "between the best true decode and the worst false positive is -0.05. Fifty thousand letters of English is "
                "not enough to build a certificate from.",
         verdict="negative", artifact="analysis/lane_294_certificate_ngram.py"),
    dict(id="EXP-295-CERT-WORDS", lane="295",
         question="Does restricting the lexicon coverage to words of four letters or more separate a true decode from noise?",
         method="Same lexicon and segmentation as EXP-293, but only words of four letters and more count, and every page's "
                "best candidate from lane 291 is rescored with it (analysis/lane_295_word_certificate.py).",
         result="On the deep candidates it separates: the recovered koan pages score 0.258 and 0.121 with the words CIRCU, "
                "SAID, WHAT, THAT, MASTER, INSIDE, YOUR, HEAD, THOUGHT, and page 71 scores exactly 0.0 with no long word at "
                "all. It is not a strong test on the shallow candidates: page 13's cheap candidate scores 0.099 while "
                "noise pages 26 and 62 score 0.065 and 0.055 on one accidental word each (THINGS, GREAT). So the "
                "certificate must be applied to a deep search, and it needs a count, not just a fraction.",
         verdict="pass", artifact="analysis/lane_295_word_certificate.py"),
    dict(id="EXP-296-AUTOKEY", lane="296",
         question="Is the unsolved text autokeyed from its own plaintext, at a fixed lag, rather than keyed by a word?",
         method="Decode every unsolved page as p = c - p(lag runes back) mod 29, for all lags 1..30, both signs, and with "
                "the previous page's cleartext as the seed where the page follows a readable one; decoded and scored, then "
                "certified with long-word coverage (analysis/lane_296_autokey.py). Control: the koan page's own plaintext, "
                "autokeyed by the same code at lags 7, 13 and 23, must come back intact.",
         result="The control is exact - all three lags recover the koan rune for rune at -2.6544 - and nothing in the "
                "corpus follows it: the best page of sixty is page 14 at -4.575, which is a page whose cipher is known and "
                "is not autokey, and no page clears -3.5. The unsolved pages are not autokeyed with a lag up to 30.",
         verdict="negative", artifact="analysis/lane_296_autokey.py"),
]

CLAIMS = [
    dict(id="K-COR-51", section="cipher mechanism", lane="296", epistemic="bounded",
         text="The unsolved pages are not autokeyed from their own plaintext at any fixed lag from 1 to 30, with a zero seed "
              "or a seed from the preceding readable page, under either sign of the shift.",
         detail="EXP-296-AUTOKEY, with a control that recovers the koan page rune for rune from its own autokeyed ciphertext "
                "at lags 7, 13 and 23 (-2.6544), so the decoder and the test are known good. The best of the sixty unsolved "
                "pages reaches -4.575, which is page 14 - a page whose cipher is known not to be autokey - and no page comes "
                "near -3.5. Bounded: lags above 30, a keystream seeded from text outside the corpus, and autokey inside a "
                "single section rather than per page are not excluded.",
         evidence=["analysis/lane_296_autokey.py", "analysis/lane_296_autokey.json"],
         exp="EXP-296-AUTOKEY"),
    dict(id="K-COR-52", section="method", lane="295", epistemic="established",
         text="Among three certificates tried, only long-word coverage - the fraction of a decode's letters that fall inside "
              "words of four letters or more taken from the corpus's own English - separates a true decode from noise, and only "
              "when it is applied to a deep search.",
         detail="The rune-bigram score does not certify (K-COR-50). Lexicon coverage with two-letter words does not either: a "
                "shuffled koan reaches 0.476 and page 71 reaches 0.548 (EXP-293-CERT-LEXICON). A four-gram letter model does "
                "not either: 50 363 characters of English give a margin of -0.05 (EXP-294-CERT-NGRAM). Words of four letters "
                "and more do: the deep koan candidates score 0.258 and 0.121 and read MASTER, INSIDE, YOUR, HEAD, THOUGHT, "
                "while page 71 scores 0.0 (EXP-295-CERT-WORDS). The rule this leaves for the rest of the project: a decode is "
                "believed when it carries several long words, never when a score crosses a line, and the certificate is only "
                "meaningful on a candidate that a deep search has already sharpened.",
         evidence=["analysis/lane_295_word_certificate.py", "analysis/lane_295_word_certificate.json",
                   "analysis/lane_294_certificate_ngram.json"], exp="EXP-295-CERT-WORDS"),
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
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
