"""Record the page-anomaly chain: the unit correction, the calibrated monogram screen, and image 03.jpg's solution.

Lanes 349-363 started from one flagged page and ended somewhere else: the flag was an artefact of what a "page" is in
this corpus, the statistic that produced it turns out to be a usable short-period screen, and while identifying the
page it turned out that a solved page had never been recorded in the map at all.
"""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-349-PAGESWEEP", lane="349",
         question="Does any unit of the book carry a construction the rest does not, measured page by page on the "
                  "doublet statistic and on the monogram?",
         method="Lane 349 measured the adjacent-doublet ratio and the monogram chi-square of every master block "
                "(analysis/lane_349_page_anomaly.py); lane 350 carried the largest monogram to an exact p-value under a "
                "null built from the block's own frequencies and a uniform null, with a Bonferroni bar over the sixty "
                "blocks (analysis/lane_350_page2.py); lane 351 asked where inside the block the excess sits - halves, "
                "per-residue-class flatness for periods 2-20, and the positions of the six excess runes "
                "(analysis/lane_351_page2_position.py); lane 352 measured repeated-substring mass, which separates a "
                "repeated slogan from a distributional skew (analysis/lane_352_page2_repeats.py).",
         result="The doublet statistic flags nothing: largest |z| is -3.1 on block 21 and the across-block ratio has "
                "sd 0.221 against 0.371 expected from independent coins, so the pages are if anything underdispersed. "
                "The monogram does flag one block: 84.6 on 28 df for block 2 (Bonferroni p = 1.4e-5, chi 83.1 under a "
                "block-frequency null), with the excess spread over six runes (M 20 against 8.9 expected, P, AE, W, C, "
                "F) rather than carried by one. The excess has no position structure - both halves are high (71.8 and "
                "47.5), no period from 2 to 20 flattens it - and the block carries almost no repeated material "
                "(repeat_4 = 0.008 against 0.004 for the enciphered mean, no repeated 4-gram reaching three hits), so it "
                "is a distributional skew and not a repeated slogan.",
         verdict="pass", artifact="analysis/lane_350_page2.py"),
    dict(id="EXP-353-UNITS", lane="353",
         question="Do the master transcription's page delimiters fall on the book's own page boundaries?",
         method="Concatenate the master's pages into one rune string, concatenate the corpus's per-image sections in "
                "file order the same way, locate each section inside the master by prefix, and classify every master "
                "boundary as falling on a section edge or inside a section; then measure, for each block, the largest "
                "share of its runes that lies inside one image page (analysis/lane_353_page_alignment.py, "
                "analysis/lane_355_image_unit_sweep.py).",
         result="They do not coincide. Master 15 933 runes against 15 241 in the per-image sections; of the 73 "
                "boundaries 52 fall strictly inside an image page and only 18 land on an edge (3 unmatched). "
                "Conversely 62 of the 73 blocks lie wholly inside a single image page and 10 straddle two - block 3 is "
                "54 per cent image 03.jpg and the rest 04.jpg - because one image is usually transcribed as several "
                "consecutive blocks: image 06.jpg alone carries blocks 5-8. So a master block is a sub-page chunk, and "
                "the flagged block 2 is the first 251 runes of image 03.jpg, not a page.",
         verdict="pass", artifact="analysis/lane_353_page_alignment.py"),
    dict(id="EXP-355-SKEWSCREEN", lane="355",
         question="What does the monogram-skew statistic actually detect, once it is calibrated on pages whose cipher "
                  "is known, and does it flag any unsolved block?",
         method="Chi-square of each block's monogram against the frequency of the unsolved body itself (blocks 16-72, "
                "13 041 runes), with the solved blocks as calibration and the excluded ones named: simple-alphabet "
                "pages (01, 05, 06, 09-12, 15, 73), Vigenere pages (03.jpg at blocks 2-3, 14.jpg at blocks 13-14). "
                "Sensitivity measured by enciphering 569 runes of known English (06.jpg's plaintext) under random keys "
                "of period 2-60, 40 trials each, and counting how often the result clears the body's own maximum "
                "(analysis/lane_355_image_unit_sweep.py, lane_356_monogram_calibration.py, "
                "lane_363_period_sensitivity.py).",
         result="The statistic is a periodic-key screen. The unsolved body sits at mean 24.5, sd 6.6, range 12.8-38.4 "
                "(28 df, so slightly underdispersed); simple-alphabet pages run 105-255; the solved Vigenere pages run "
                "89.5 (03.jpg, period 8) and 55.0 / 44.0 (14.jpg, period 12). Every unsolved block is below 38.4, i.e. "
                "below the weakest solved Vigenere block at z = 3.0, and the sensitivity curve says a period of 12 or "
                "less would have produced such a reading with probability 1.0, period 15 with 0.95, period 20 with "
                "0.78, period 30 with 0.60. So no unsolved page carries a periodic key shorter than about twenty runes, "
                "and periods of thirty or more are invisible to this screen rather than excluded by it.",
         verdict="pass", artifact="analysis/lane_356_monogram_calibration.py"),
    dict(id="EXP-357-03DIVINITY", lane="357",
         question="Is image 03.jpg solved, as this repo's own SOLVED-PAGES.json claims, and is the claim in the map?",
         method="Two independent checks. First the repo's validator, which reproduces every solved page from the "
                "canonical runes (tests/validate.py). Second an arithmetic check that does not use the repo's decoder: "
                "take the page's ciphertext, the key DIVINITY as rune values (D 23, I 10, U 1, I 10, N 9, I 10, T 16, "
                "Y 26), decode as p = c - k with the key advancing once per emitted rune, and walk the implied shift "
                "sequence against the recorded plaintext, treating a ciphertext F as an interrupter exactly when the "
                "pairing would otherwise break the cycle (analysis/lane_357_divinity.py, lane_358_03_alignment.py, "
                "lane_360_03_diagnose.py, lane_361_03_shifts.py).",
         result="Solved, and the map had never recorded it (no ledger entry mentions DIVINITY, WELCOME or 03.jpg). The "
                "validator passes it at 4/4 words, 'WELCOMEWELCOMEPILGRIMTOTHEGREATJOURNEYTOWARDTHEENDOALLTHNGS...', "
                "via Vigenere DIVINITY with seven interrupters. Independently, the implied shift sequence equals the "
                "DIVINITY cycle exactly for ciphertext positions 0-114 - 40/40, 38/38 and 34/39 by stretch of forty - "
                "with three F runes skipped as interrupters inside that stretch, and the naive reading without skips "
                "gives 48 runes of flawless English ('WELCOMEWELCOMEPILGRIMTOTHEGREATJOURNEYTOWARDTHEENDO') before it "
                "breaks. The record then diverges from the ciphertext, which is a property of the record and not of the "
                "key: its plaintext contains no F at all, so every English F was dropped, and the transliteration's "
                "digraphs make the Latin string ambiguous to re-parse into runes.",
         verdict="pass", artifact="analysis/lane_361_03_shifts.py"),
]

CLAIMS = [
    dict(id="K-COR-71", section="1. Corpus and transcription", lane="353", epistemic="established",
         text="The master transcription's page delimiters are not the book's pages: 52 of 73 boundaries fall inside an "
              "image page, 10 blocks straddle two images, and one image is usually cut into several blocks, so every "
              "per-page statement must name its unit.",
         detail="Master 15 933 runes against 15 241 runes of the per-image sections; 62 of 73 blocks lie wholly inside "
                "one image and 18 boundaries land on an image edge. Image 06.jpg alone carries blocks 5-8, and block 3 "
                "is 54 per cent 03.jpg and the rest 04.jpg. The consequence is concrete: the flagged monogram outlier "
                "of lane 350 is not a page at all but the first 251 runes of image 03.jpg, and a lane that wants a page "
                "must use corpus.page_by_label rather than a master index. Text-height statistics are unaffected - a "
                "block is still contiguous runes - but anything that compares pages, or that assumes a page is one "
                "cipher unit, was measuring a chunk.",
         evidence=["analysis/lane_353_page_alignment.py", "analysis/lane_355_image_unit_sweep.py"],
         exp="EXP-353-UNITS"),
    dict(id="K-COR-72", section="1. Corpus and transcription", lane="356", epistemic="established",
         text="The single monogram outlier in sixty blocks is explained: it is the first 251 runes of image 03.jpg, a "
              "solved Vigenere page, and a short periodic key preserves part of the plaintext's monogram skew.",
         detail="Block 2 reads 84.6 on 28 df where the unsolved body runs 12.8-38.4 and simple-alphabet pages run "
                "105-255. 03.jpg is enciphered with the eight-rune key DIVINITY, so its ciphertext is a mixture of eight "
                "shifted English monograms rather than a flattened one; the page's own first block is therefore skewed "
                "by construction and the second (block 3, 56.5) less so because it holds the page's tail plus 04.jpg. "
                "Recording this closes the anomaly rather than leaving it open: there is no page-level construction "
                "difference anywhere in the book on this statistic.",
         evidence=["analysis/lane_356_monogram_calibration.py", "analysis/lane_350_page2.py"],
         exp="EXP-355-SKEWSCREEN"),
    dict(id="K-COR-73", section="1. Corpus and transcription", lane="357", epistemic="established",
         text="Image 03.jpg is a solved page - WELCOME, Vigenere under the eight-rune key DIVINITY with seven "
              "interrupters, 394 runes - and the map had never recorded it, so the reconstruction lanes were working "
              "from a single Vigenere known plaintext (14.jpg) when a page four times longer was available.",
         detail="tests/validate.py reproduces it at 4/4 words, and the shift sequence independently equals the "
                "DIVINITY cycle for ciphertext positions 0-114 with F runes skipped as interrupters, so the claim does "
                "not rest on the repo's derived file. The page is worth having: 394 runes of keyed plaintext with a "
                "known key, known interrupter positions and a known length is exactly the calibration object the "
                "six-rune and seven-rune enumerations of K-OPEN-20/22 lack, and it is four times longer than 14.jpg's "
                "93 runes. Note also the convention it shares with K-COR-38: an interrupter emits nothing and consumes "
                "no key step, while a ciphertext F that pairs with the cycle is an ordinary enciphered letter - the "
                "rune's identity alone does not mark it.",
         evidence=["analysis/lane_361_03_shifts.py", "analysis/lane_357_divinity.py"],
         exp="EXP-357-03DIVINITY"),
    dict(id="K-INST-23", section="instruments, bars and calibration", lane="363", epistemic="established",
         text="Monogram skew against the enciphered body's own frequency is a calibrated short-period screen - 105-255 "
              "for a simple alphabet, 44-90 for a period of eight to twelve, 12.8-38.4 for the unsolved body - and it "
              "finds no unsolved block carrying a period below about twenty runes.",
         detail="Calibration and bar: unsolved body (blocks 16-72, 13 041 runes) mean 24.5, sd 6.6, max 38.4; 03.jpg "
                "(period 8) 89.5; 14.jpg (period 12) 55.0 and 44.0; simple-alphabet pages 105-255. Sensitivity from "
                "569 runes of known English under 40 random keys per period: probability of clearing 38.4 is 1.0 at "
                "periods 2-6 and 12, 0.95 at 8, 10 and 15, 0.78 at 20, 0.60 at 30, 0.68 at 40, 0.40 at 60. The negative "
                "therefore covers periods up to about 20 with high power and says nothing about 30 or more; it is a "
                "different instrument from the IoC screen that pnotisdev's table is built on (K-EXT-08) because it "
                "does not need within-position flatness at all, only the mixture.",
         evidence=["analysis/lane_356_monogram_calibration.py", "analysis/lane_363_period_sensitivity.py"],
         exp="EXP-355-SKEWSCREEN"),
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
