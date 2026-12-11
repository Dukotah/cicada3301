"""Record lanes 285-290: the book's Vigenere convention, verified and then weaponised."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-285-VIGENERE-CHECK", lane="285",
         question="Does the book's own worked Vigenere page obey c = p + shift with the shift read off the key runes, "
                  "and does a plaintext F really consume no key step?",
         method="Take the ciphertext of pages 14.jpg and 15.jpg from the master (master pages 13 and 14 under the K-COR-41 "
                "offset), take the plaintext the corpus publishes for them, take the stated 13-value key FIRFUMFERENFE, and "
                "test byte for byte whether c = p - v(key rune) mod 29 with the key index advancing only on runes that are not "
                "a literal F (analysis/lane_285_vigenere_check.py).",
         result="Yes, exactly: the corpus's printed shifts are -v(key rune) mod 29, i.e. 29, 19, 25, 29, 28, 10, 29, 11, 25, "
                "11, 20, 29, 11 for F=0, I=10, R=4, F=0, U=1, M=19, F=0, E=18, R=4, E=18, N=9, F=0, E=18, and the escape rule "
                "with the key index frozen on the escaped rune reproduces the page rune for rune. Independently decrypting the "
                "same ciphertext with the same key gives -2.739 against -2.707 for the book's cleartext parable.",
         verdict="pass", artifact="analysis/lane_285_vigenere_check.py"),
    dict(id="EXP-286-VIGENERE-DECODE", lane="286",
         question="Does the escape-aware decode of pages 14.jpg and 15.jpg yield readable English, and what does a rigid key "
                  "give instead?",
         method="Decode master pages 13 and 14 with the 13-slot key alone (rigid), then with the dynamic program that may take "
                "an escape step only where the ciphertext is a literal F, scoring both with the English rune-bigram table "
                "(analysis/lane_286_vigenere_decode.py).",
         result="Escape-aware decoding gives -2.739 and the full koan - A KOAN. DURING A LESSON THE MASTER EXPLAINED THE I ... "
                "THE VOICE THAT JUST SAID YOU HAVE NO VOICE IN YOUR HEAD IS THE I, AND THE STUDENTS WERE ENLIGHTENED. The rigid "
                "decode breaks at the page's first F and scores -4.67. One escape therefore shifts the key phase for every "
                "following rune, which is why a rigid-key attack on these pages could not have been phase-correct.",
         verdict="pass", artifact="analysis/lane_286_vigenere_decode.py"),
    dict(id="EXP-287-KEYWORD-SWEEP", lane="287",
         question="Is the key of the unsolved pages one of the book's own words?",
         method="Forty-six keywords drawn from the corpus (FIRFUMFERENFE, THEPRIMESARESACRED, the grid words, CICADA, INSTAR, "
                "THREEZEROONE and others), each tried under both signs of the shift, on all six LP2 source files, with the "
                "escape-aware decoder (analysis/lane_287_keyword_sweep.py).",
         result="No hit: the best of 552 combinations is -4.66, against -2.74 for a genuine decode and -3.10 for the calibrated "
                "candidate threshold from EXP-290. The book's vocabulary is not the keyword.",
         verdict="negative", artifact="analysis/lane_287_keyword_sweep.py"),
    dict(id="EXP-288-KEY-RECOVERY", lane="288",
         question="Can the standard independent-column attack recover a key from these pages?",
         method="Reference English unigram distribution taken from the book's own cleartext pages (master 4, 9, 10, 11, 12, 15, "
                "73), key estimated column by column for lengths 1..20, decoded and scored, then refined four times by reading "
                "the shift actually used at each position off the decoded path (analysis/lane_288_key_recovery.py). The same "
                "procedure was run blind on the known koan page as a control.",
         result="No, and the control is what settles it: on the koan page, whose key is known, the column estimate returns "
                "length 19 at -3.93 instead of the true length 13 at -2.75, because the escapes scramble the columns. The "
                "refinement does not recover either. Any earlier negative on LP2 produced by a rigid-key attack is therefore "
                "unproven, this project's included.",
         verdict="negative", artifact="analysis/lane_288_key_recovery.py"),
    dict(id="EXP-289-KEY-SEARCH-CLIMB", lane="289",
         question="Does a key search scored by an escape-aware decoder beat the column attack?",
         method="Coordinate ascent over the key slots, each candidate scored by walking the page and choosing at every position "
                "between the normal step and the escape step by bigram score, with the final key verified by the full dynamic "
                "program; two seeds (flat and column) and lengths 1..20, on the koan page and on a shuffled copy of it "
                "(analysis/lane_289_key_search.py).",
         result="Partly. Coordinate ascent from either seed stalls at -3.43 with a key that is not the true one, while the "
                "shuffled page reaches -3.66, so the two are not cleanly separated and this search cannot be used as a test. "
                "It did show that the decoder itself is sound: the true key scores -2.75 on the page and the recovered "
                "near-key decodes visibly.",
         verdict="negative", artifact="analysis/lane_289_key_search.py"),
    dict(id="EXP-290-SEARCH-DEPTH", lane="290",
         question="Does the search recover a known key at all, if it is given enough restarts?",
         method="Forty random-restart hill climbs with three sweeps each, plus simulated annealing over four thousand single-rune "
                "moves, both scored by the escape-aware decoder, on the koan page; compare against the true key and against the "
                "same search on a shuffled copy (analysis/lane_290_search_depth.py).",
         result="Yes. The restarts recover 12 of the 13 slots exactly - only slot 5 is wrong, 17 instead of 1 - and decode the "
                "whole koan, scoring -2.9523 against -2.7528 for the true key, while the shuffled page stays at -3.66. Twelve "
                "sweeps of coordinate ascent had found nothing; random restarts found it. This fixes the operating point for "
                "every later key search: a page above -3.10 is a decryption candidate, below -3.40 is noise.",
         verdict="pass", artifact="analysis/lane_290_search_depth.py"),
]

CLAIMS = [
    dict(id="K-COR-46", section="cipher mechanism", lane="285", epistemic="established",
         text="The book's own Vigenere pages are 14.jpg and 15.jpg, encrypted as c = p - v(key rune) mod 29 with the 13-rune "
              "key FIRFUMFERENFE, and with the rule that a plaintext F is written as a literal F and consumes no key step.",
         detail="Verified arithmetically against the ciphertext, not taken from the corpus: the corpus's printed shift list "
                "29, 19, 25, 29, 28, 10, 29, 11, 25, 11, 20, 29, 11 is exactly -v(key rune) mod 29, and the escape rule "
                "reproduces the page rune for rune (EXP-285-VIGENERE-CHECK). Independently decrypted, the pages read -2.739 and "
                "carry the koan about the voice in your head and the enlightened students (EXP-286-VIGENERE-DECODE). This is the "
                "second page on which the F-escape is confirmed without being assumed - the AN END page gave it first, K-COR-38 "
                "- and it resolves K-OPEN-16: the two pages of the first fifteen that resisted every affine map (page 13 at "
                "-4.69 and page 14 at -4.41, EXP-282) are precisely these two Vigenere pages. It also explains their long internal "
                "repeats (EXP-283): a periodic key repeats, and 14.jpg's repeat covering the page opening begins at rune 2, "
                "which is where a periodic keystream restarts.",
         evidence=["analysis/lane_285_vigenere_check.py", "analysis/lane_286_vigenere_decode.py",
                   "analysis/lane_287_keyword_sweep.json"], exp="EXP-285-VIGENERE-CHECK"),
    dict(id="K-COR-47", section="cipher mechanism", lane="287", epistemic="bounded",
         text="The key of the unsolved pages is not one of the forty-six words this puzzle uses in its own text.",
         detail="FIRFUMFERENFE, THEPRIMESARESACRED, the grid words, CICADA, INSTAR, THREEZEROONE and the rest, under both signs "
                "of the shift, on every LP2 source file, with escape-aware decoding: best -4.66 against -2.74 for a genuine "
                "decode (EXP-287-KEYWORD-SWEEP). Bounded rather than established because the search covers words this project "
                "chose; a keyword it did not think of is not excluded, and the bound is on the vocabulary, not on the cipher.",
         evidence=["analysis/lane_287_keyword_sweep.py"], exp="EXP-287-KEYWORD-SWEEP"),
    dict(id="K-COR-48", section="method", lane="290", epistemic="established",
         text="A key search on these pages is only valid if the decoder can skip, and it must be validated on a page with a known "
              "key: the column attack fails there, coordinate ascent fails there, random restarts succeed.",
         detail="Measured, on the koan page whose key and plaintext are known: the independent-column attack returns length 19 "
                "at -3.93 instead of length 13 at -2.75 (EXP-288-KEY-RECOVERY); coordinate ascent from a flat and from a "
                "column seed stalls at -3.43 while a shuffled copy of the same page reaches -3.66, so it separates nothing "
                "(EXP-289-KEY-SEARCH-CLIMB); forty random restarts recover 12 of 13 slots and read the koan at -2.9523 "
                "(EXP-290-SEARCH-DEPTH). Operating point for any later attack: above -3.10 is a candidate, below -3.40 is "
                "noise, and the gap to a true solution is about 0.2 because one wrong slot spoils every L-th rune. The "
                "consequence for the record is that every rigid-key negative in this map - K-COR-35, K-COR-37, K-COR-39, "
                "and any prime-stream or arithmetic-stream rejection - was obtained with a decoder that could not have "
                "decoded the book's own Vigenere page, so those rejections bound rigid-key ciphers only.",
         evidence=["analysis/lane_288_key_recovery.py", "analysis/lane_289_key_search.py",
                   "analysis/lane_290_search_depth.py"], exp="EXP-290-SEARCH-DEPTH"),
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
    subprocess.run(LED + ["promote", "--id", "K-OPEN-16", "--to", "superseded",
                          "--reason",
                          "Answered by K-COR-46: the two pages of the first fifteen that resisted every affine map are "
                          "14.jpg and 15.jpg, the book's own Vigenere pages, and their long internal repeats are the periodic "
                          "keystream restarting, not an unexplained anomaly.",
                          "--evidence", "analysis/lane_286_vigenere_decode.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
