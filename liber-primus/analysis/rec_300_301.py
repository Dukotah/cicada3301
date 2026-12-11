"""Record lanes 300-301: the repair-aware key search over the block, and the certificate that
judges it.  Also files the consequence for K-EX-18 and K-OPEN-14."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-300-REPAIR-SEARCH", lane="300",
         question="Does any page give up a repeating Vigenere key once the decoder is allowed to repair?",
         method="The repair-aware decoder of lane 299 (honest branch p = c(i) - k, repaired branch p = c(i-1) - k) with "
                "random-restart coordinate ascent at lengths 11 and 13, every candidate verified by the repair-aware dynamic "
                "program, every page certified by long-word coverage; all 58 unsolved pages, resumable "
                "(analysis/lane_300_repair_search.py).",
         result="No page produces a decode. Two things are visible in the run: the repair branch raises every page's score "
                "into -2.37 to -2.98, so scores are meaningless here; and it also scatters long words into noise - page 35 "
                "gives WITH WHAT THAT EACH UNTO, page 18 THEM SOME THEM HASH. The two pages that are Vigenere appear where they "
                "should (page 14 at -2.3699, page 13 at -2.7001), and nothing else reads. Judged by the phrase certificate "
                "of lane 301, no page of the block has a single adjacent pair of long words while the koan page has five.",
         verdict="negative", artifact="analysis/lane_300_repair_search.py"),
    dict(id="EXP-301-PHRASE-CERT", lane="301",
         question="Can a decode be certified by words standing next to each other, rather than by counting long words?",
         method="Best segmentation of the candidate, then measure the longest run of characters inside lexicon words that is "
                "broken by at most one character, and the number of adjacent word pairs; calibrated on the book's cleartext "
                "page, the two deep koan candidates, page 71, and then applied to all of lane 300's candidates "
                "(analysis/lane_301_phrase_certificate.py).",
         result="Yes, and it separates where scoring cannot. The cleartext page reaches a 17-rune phrase with 2 adjacent "
                "pairs, the deep koan page 13 fourteen runes with 5 pairs and 13 words, page 14 eight runes with 1 pair, and "
                "page 71 zero. Every one of lane 300's fifty-eight candidates reaches at most a 6-rune phrase and zero "
                "adjacent pairs - including page 35, whose five long words stand alone. So the certificate for the rest of "
                "this project is adjacency, not coverage.",
         verdict="pass", artifact="analysis/lane_301_phrase_certificate.py"),
]

CLAIMS = [
    dict(id="K-COR-55", section="method", lane="301", epistemic="established",
         text="A decode is certified by adjacent dictionary words, not by the count or density of long words: the koan page "
              "produces five adjacent pairs and a fourteen-rune phrase, while every noise candidate in the block produces zero "
              "pairs and at most six runes.",
         detail="Calibrated on the book's cleartext page (17-rune phrase, 2 pairs), the deep koan candidates (page 13: 14 "
                "runes, 5 pairs, 13 words; page 14: 8 runes, 1 pair), page 71 (nothing at all) and all 58 candidates of lane "
                "300 (EXP-301-PHRASE-CERT). This supersedes counting long words on its own (K-COR-52's rule), which lane "
                "300 broke: its repair branch lets noise fit scattered long words - page 35 gives WITH WHAT THAT EACH UNTO "
                "and page 18 THEM SOME THEM HASH - so a count of long words alone certified nothing.",
         evidence=["analysis/lane_301_phrase_certificate.py", "analysis/lane_301_phrase_certificate.json"],
         exp="EXP-301-PHRASE-CERT"),
    dict(id="K-OPEN-17", section="cipher mechanism", lane="299", epistemic="open",
         text="Does the adjacent-repeat suppression sit in the cipher as a re-draw, or in the transcription as a merged doubled "
              "glyph? The repair model is now implemented and it works, which makes the cipher reading testable in a way it was "
              "not before.",
         detail="K-OPEN-14 asked this and named the page masters as the only decider. Two new facts change the balance without "
                "settling it. First, the deficit is at lag 1 and nowhere else (K-STAT-21), so the mechanism is a local rule on "
                "the previous rune, which is what a re-draw is. Second, the re-draw reading is now a working decoder: on a "
                "simulated page carrying the block's own repair rate it recovers all 13 key slots and 0.808 of the plaintext "
                "where the naive decoder recovers 0.059 (K-COR-54). What is still missing is a decryption, not a model. Reopen "
                "with the page masters at positions where a doubled glyph is or is not drawn, or with a stream scan that lets a "
                "repair consume an extra step of the stream - the case this lane's decoder does not yet handle, because at a "
                "re-draw the encoder draws twice.",
         evidence=["analysis/lane_297_lagprofile.json", "analysis/lane_299_repair_decoder.json",
                   "analysis/lane_300_repair_search.json"], exp="EXP-300-REPAIR-SEARCH"),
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
    subprocess.run(LED + ["attach", "--id", "K-OPEN-14", "--evidence",
                          "analysis/lane_297_lagprofile.py", "--evidence",
                          "analysis/lane_298_repair_simulation.json", "--evidence",
                          "analysis/lane_299_repair_decoder.py"], check=False)
    subprocess.run(LED + ["attach", "--id", "K-EX-18", "--evidence",
                          "analysis/lane_299_repair_decoder.py", "--evidence",
                          "analysis/lane_301_phrase_certificate.json"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
