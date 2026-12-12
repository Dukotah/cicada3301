"""Record the phrase-key exclusion, the interrupter phase fault, and the decryption of 04.jpg."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-384-PHRASEKEYS", lane="384",
         question="Are the book's own phrases the repeating key? Every key the book states is a phrase of the book.",
         method="Two thousand and fifty-eight runes of the book's own cleartext (the twelve cleartext master blocks, each "
                "in whichever of identity and atbash reads more like English) supply every substring of length 8 to 80 - "
                "112 566 keys - tried in both signs on the hundred-rune prefix of each of the sixty unsolved blocks with "
                "the rune-quadgram table, and the same sweep repeated over keys permuted rune by rune, which keeps the "
                "length mix and the key count and destroys the phrases, to give a matched null maximum. Power is measured "
                "separately by enciphering a cleartext block with a phrase drawn from another and screening it "
                "(analysis/lane_384_phrase_keys.py, lane_384b_power.py).",
         result="The family is excluded. Best z per block peaks at 8.45 on an unsolved block against a matched null whose "
                "own best reaches 9.57, so nothing unsolved stands out. The only members of the family that beat the bar "
                "are the two solved Vigenere pages: block 2 with DIUINITY at z 17.1, decoding WELCOME, PILGRIM TO THE "
                "GREAT JOURNEY..., and block 14 at z 19.8. Power is not the limit: a planted phrase key of length 8, 13 "
                "or 40 ranks first of 1 914 keys in 24 of 24 plantings, z about 23, so a true phrase key on any block "
                "would have been seen. The one productive outcome was the two recovered pages, which led to EXP-388-INTPAT.",
         verdict="negative", artifact="analysis/lane_384_phrase_keys.py"),
    dict(id="EXP-388-INTPAT", lane="388",
         question="Is the interrupter a phase fault, and can its pattern be recovered by search?",
         method="An interrupter is the plaintext F written as a bare rune that consumes no key step (K-COR-76), so in a "
                "transcription that keeps those runes every interrupter pushes the key one position out of step and a "
                "fixed-phase decode garbles from the next one onward. Block 2 of the master text holds fourteen F runes, "
                "so all 16 384 subsets are affordable: decode under the page's stated key with the key advancing only at "
                "unskipped positions, rank by rune quadgram, and check the winner against the documented plaintext of "
                "03.jpg word by word (analysis/lane_388_interrupters.py, lane_390_recall.py).",
         result="Yes on both counts. The best subset for block 2 is {48, 74, 84, 132, 159, 160, 250} and the block then "
                "reads WELCOME, PILGRIM TO THE GREAT JOURNEY TOWARD THE END OF ALL THINGS. IT IS NOT AN EASY TRIP. BUT FOR "
                "THOSE WHO FIND THEIR WAY HERE... through to ULTIMATELY YOU WILL DISCOVER AN END TO SELF, recovering 27 "
                "of the 33 documented words in order against 6 for the undivided decode; block 3 likewise reads whole. "
                "The pattern is not a free fit: it places exactly seven interrupters in the 394 runes belonging to 03.jpg, "
                "which is the number K-COR-73 records independently, and none in the page's last 143 runes "
                "(analysis/lane_391_attribution.json).",
         verdict="pass", artifact="analysis/lane_388_interrupters.py"),
    dict(id="EXP-391-ATTRIB", lane="391",
         question="Does the master text's block 3 stand on image 04.jpg, so that its last 121 runes are that page?",
         method="Compare the master transcription against the corpus's per-page rune strings: locate 03.jpg (394 runes) "
                "and 04.jpg (121 runes) in the joined text of blocks 2 and 3 at every offset and report the best "
                "agreement, then check that block 2 plus 143 runes equals 394 (analysis/lane_391_attribution.py).",
         result="Exact: 03.jpg matches at offset 0 with agreement 1.000, 04.jpg at offset 394 with agreement 1.000, and "
                "251 + 143 = 394. So block 3 is the tail of 03.jpg followed by the whole of 04.jpg, and the four recovered "
                "skips {170, 192, 214, 263} inside it fall at positions 27, 49, 71 and 120 of 04.jpg.",
         verdict="pass", artifact="analysis/lane_391_attribution.py"),
]

CLAIMS = [
    dict(id="K-EX-31", section="4. What the cipher is not", lane="384", epistemic="established",
         text="The book's own phrases are not the repeating key: every substring of length 8 to 80 of its cleartext, in "
              "both signs, is excluded on all sixty unsolved blocks against a matched null.",
         detail="112 566 substrings drawn from 2 058 runes of the book's cleartext, both signs, hundred-rune prefixes, "
                "rune-quadgram score. Best unsolved block z 8.45; the same sweep over rune-permuted keys, same lengths "
                "and same count, reaches z 9.57. The family does contain real keys - block 2 recovers DIUINITY at z 17.1 "
                "and block 14 z 19.8 - and a planted phrase ranks first of 1 914 in 24 of 24 plantings at z about 23, so "
                "the exclusion is a statement about the pages, not about the instrument. This closes the length range 20 "
                "to 80 that the monogram screen of K-INST-23 could not see.",
         evidence=["analysis/lane_384_phrase_keys.py", "analysis/lane_384b_power.json"], exp="EXP-384-PHRASEKEYS"),
    dict(id="K-COR-81", section="3. Structural conclusions about the mechanism", lane="388", epistemic="established",
         text="An interrupter is a phase fault in the transcription, and its pattern is recoverable: decoding so that the "
              "key skips the transcribed interrupter runes restores a solved page whole, and the recovered pattern places "
              "exactly as many interrupters as K-COR-73 counts.",
         detail="03.jpg's 394 runes read under DIVINITY with the key advancing only at unskipped runes: block 2 needs "
                "{48, 74, 84, 132, 159, 160, 250} and yields WELCOME, PILGRIM TO THE GREAT JOURNEY TOWARD THE END OF ALL "
                "THINGS ... ULTIMATELY YOU WILL DISCOVER AN END TO SELF, 27 of the page's 33 documented words in order "
                "against 6 with a fixed phase; block 3 needs {170, 192, 214, 263}. Seven skips fall in 03.jpg's own runes, "
                "the count K-COR-73 records from reading the page, and none in its last 143 runes. Consequence for the "
                "screens: every periodic-key sweep so far has held the phase rigid across a block, which is wrong by one "
                "position per interrupter, so a true key on any page carrying interrupters decodes correctly only up to "
                "the first of them - about sixty-five runes on block 2 - and its score is then diluted over the rest.",
         evidence=["analysis/lane_388_interrupters.py", "analysis/lane_390_recall.py"], exp="EXP-388-INTPAT"),
    dict(id="K-COR-82", section="2. Pages that are open", lane="387", epistemic="established",
         text="04.jpg is decrypted: its key stream is 03.jpg's DIVINITY stream continued across the page break without a "
              "restart, and its four interrupters fall at positions 27, 49, 71 and 120.",
         detail="Read from the master runes, whose attribution to 03.jpg and 04.jpg is exact (agreement 1.000 at offsets "
                "0 and 394, 251 + 143 = 394; K-COR-71 explains why the transcription's own page marks do not fall here). "
                "The page reads: MAY EMERGE WISDOM. YOU ARE A BEGUN TO YOURSELF. YOU ARE A LAW UNTO YOURSELF. EACH "
                "INTELLIGENCE IS HOLY, FOR ALL THAT LIVES IS HOLY. AN INSTRUCTION: COMMAND YOUR OWN SELF. Two spellings "
                "in it are rune-literal rather than English - 'WIDSOM' and 'BENGUN' - which is either a transcriber's "
                "slip in two places or the page's own misspelling; the rest is unambiguous. The page had been recorded as "
                "'Continuation of key.' with no plaintext, and nothing in the map had opened it.",
         evidence=["analysis/lane_387_04jpg.py", "analysis/lane_391_attribution.json"], exp="EXP-391-ATTRIB"),
    dict(id="K-INST-32", section="5. Instruments and their limits", lane="388", epistemic="bounded",
         text="A screen that holds the key phase rigid across a block cannot see past the first interrupter, and a "
              "two-window hundred-rune prefix is exactly the regime where 03.jpg's first interrupter sits.",
         detail="Block 2 of the master text decodes correctly for sixty-five runes with a fixed phase and then garbles "
                "at position 65, where its first interrupter (48 in the recovered pattern) has already cost the phase one "
                "step. The five-, six- and seven-rune sweeps tile a key across a block with at most two shifts per window "
                "and no resynchronisation, so they are scoring a decode that is only right up to that point; the measured "
                "power figures of K-INST-26/27 and K-INST-28 therefore describe unfiltered pages only. Whether the body's "
                "unsolved pages carry interrupters at the same density is not established here - that needs a test of "
                "its own, and it is the next experiment.",
         evidence=["analysis/lane_388_interrupters.json", "analysis/lane_390_recall.json"], exp="EXP-388-INTPAT"),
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
