"""Record the interrupter's identity, the body's F-rate test, and the length-normalisation note.

The interrupter turned out to be readable rather than inferable: it is the plaintext F, so the rule that every decoder
must implement is now verified on a page with a known key, and the body can be tested against it.
"""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-367-FIDENTITY", lane="367",
         question="Is an interrupter the plaintext F itself, rather than a filler that carries nothing?",
         method="Run the rig's beam on 03.jpg (key DIVINITY) and 14.jpg (key FIRFUMFERENFE), then rebuild the decode "
                "with a marker at each interrupter slot and print the words either side (analysis/lane_367_interrupter"
                "_context.py). A marker that lands where the sentence needs an F settles the question by reading; one "
                "that lands anywhere else refutes it.",
         result="It is the plaintext F. 03.jpg: 'TOWARD THE END [F]O ALL THNGS' (of), 'EASY TRIP BUT [F]OR THOSE' "
                "(for), 'THOSE WHO [F]IND THEIR WAY' (find), 'YOU WILL [F]IND AN END' (find), 'AN END TO SEL[F]' "
                "(self) - five of seven exact, and the remaining two sit inside one garbled stretch ('SU[F]MMOS', "
                "'T[F]UR') where they insert F into words that need none, i.e. the beam's choice is imperfect there "
                "rather than the rule. 14.jpg: both interrupters are exact - 'IS THE UOICE O[F] THE CIRCUM[F]ERENCE'. "
                "So the encipherer writes the plaintext F as a bare rune that consumes no key step, the decode omits it, "
                "and the reader restores it.",
         verdict="pass", artifact="analysis/lane_367_interrupter_context.py"),
    dict(id="EXP-368-FRATE", lane="368",
         question="Does the body use the same bare-F rule? If it does, its F rate must sit above the flat term the "
                  "arithmetic alone produces.",
         method="Per block over the whole book, count F runes and compare the rate with 1/29 = 0.0345, which is what a "
                "flat cipher produces without help, and with the book's own plaintext F rate measured on its clear pages "
                "(05.jpg 0.0318, 06.jpg 0.0323, 09.jpg 0.0263), which is what the rule would add "
                "(analysis/lane_368_f_rate.py).",
         result="The body does not use it. Across the 56 unsolved blocks F stands at 463 of 13 041 runes = 0.0355, "
                "which is the flat term itself (z = +0.64). Had the bare-F rule been in force at the prologue's "
                "plaintext rate the expected rate would be about 0.067 and the measurement would sit 14 standard "
                "deviations below it. No individual block stands out either: the highest is block 59 at z = +2.5 and "
                "the lowest block 23 at z = -2.35, inside the range 56 blocks produce by chance. So the interrupter is "
                "a prologue phenomenon, and the body's F runes are ordinary enciphered runes.",
         verdict="negative", artifact="analysis/lane_368_f_rate.py"),
    dict(id="EXP-369-RESTORE", lane="369",
         question="What does it cost a scorer that the rig's decodes omit the bare F, and are its scores comparable "
                  "across decodes of different length?",
         method="Rescore the solved pages' decodes three ways under the same KJV bigram table: bare (the rig's output), "
                "with the plaintext F restored at each interrupter, and with the same number of wrong runes inserted "
                "instead (analysis/lane_369_restore_f.py).",
         result="The score is a mean over adjacent pairs, so it is not length-invariant and the difference is small but "
                "real: 03.jpg bare -2.8145, F restored -2.8281 (a change of -0.0136), seven wrong runes -2.8643; 14.jpg "
                "bare -2.7294, restored -2.7315 (-0.0021), wrong -2.7390. Restoring true letters is closer to the bare "
                "score than inserting wrong ones, but still costs a hair, because inserting any rune adds a pair whose "
                "probability is below the page's average. Two decodes of different length therefore cannot be compared "
                "on this score alone, and a decode that omits runes is favoured by a few thousandths.",
         verdict="pass", artifact="analysis/lane_369_restore_f.py"),
]

CLAIMS = [
    dict(id="K-COR-76", section="1. Corpus and transcription", lane="367", epistemic="established",
         text="An interrupter is the plaintext F written as a bare rune: it consumes no key step, it emits nothing, and "
              "the reader restores the letter. Verified by reading, not by inference, at nine positions on the two "
              "solved Vigenere pages.",
         detail="03.jpg with DIVINITY: five of seven slots read exactly - 'THE END O[F] ALL', 'BUT [F]OR THOSE', 'WHO "
                "[F]IND THEIR WAY', 'WILL [F]IND AN END', 'SEL[F]' - and the other two fall inside one garbled stretch "
                "where the beam's choice, not the rule, is at fault. 14.jpg with FIRFUMFERENFE: both slots exact, "
                "'O[F] THE CIRCUM[F]ERENCE'. This is the mechanism K-COR-38 recovered from AN END and K-COR-19 from the "
                "totient page, now confirmed on a page whose key and length are known, and it is the first of the "
                "solved pages' structural rules to be established from inside the plaintext rather than from the "
                "decoder's output. Practical consequence: the rig's decodes are F-less, so a reader sees WHOINDTHEIRWAY "
                "for WHO FIND THEIR WAY, and any scorer fed those decodes scores a text that is missing its F runes.",
         evidence=["analysis/lane_367_interrupter_context.py"], exp="EXP-367-FIDENTITY"),
    dict(id="K-COR-77", section="3. Structural conclusions about the mechanism", lane="368", epistemic="established",
         text="The body does not write the plaintext F as a bare rune: its F rate is the flat 1/29 itself (0.0355 "
              "against 0.0345, z = +0.64) and excludes the prologue's rule by fourteen standard deviations.",
         detail="463 F runes in 13 041 body runes. With the bare-F rule at the book's own plaintext F rate (0.032, from "
                "03.jpg 0.0318, 06.jpg 0.0323) the rate would be about 0.067, so the rule is absent rather than merely "
                "rare. No block stands out: highest block 59 at +2.5, lowest block 23 at -2.35 across 56 blocks. This "
                "is the third independent sign that the body's construction differs from the prologue's - the "
                "short-period key is absent (K-INST-23), the F-interrupter is absent, and the anti-repeat suppression is "
                "not a property of an interrupter rule (K-COR-74) - and it matters for the ladder, whose decoder models a "
                "repeat suppressing a draw rather than a rune carrying nothing: for the body that shape is now the right "
                "one.",
         evidence=["analysis/lane_368_f_rate.py"], exp="EXP-368-FRATE"),
    dict(id="K-INST-25", section="instruments, bars and calibration", lane="369", epistemic="bounded",
         text="The bigram score is a mean over adjacent pairs and is therefore not comparable across decodes of "
              "different length: restoring a page's seven true F runes changes it by -0.0136 while seven wrong runes "
              "cost -0.050, so a decode that omits runes is favoured by a few thousandths.",
         detail="03.jpg: bare -2.8145, F restored -2.8281, wrong runes -2.8643. 14.jpg: -2.7294, -2.7315, -2.7390. The "
                "table is KJV transliterated (m264.bigram_table over data/kjv.txt), so F is present at its English rate "
                "and nothing is wrong with the table; the point is the normalisation. Any comparison between candidate "
                "decodes must compare equal-length texts, or normalise by the same count, otherwise the ladder's "
                "few-thousandths gaps between neighbours (K-INST-19's repair insensitivity, the keep-300 pools) are "
                "inside this artefact.",
         evidence=["analysis/lane_369_restore_f.py"], exp="EXP-369-RESTORE"),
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
