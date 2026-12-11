"""Record lane 280: the book's own short objects as keys."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
EXP = "EXP-280-BOOKKEYS"
CLAIM = "K-COR-44"


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


def main():
    if not has(EXP):
        subprocess.run(LED + [
            "experiment", "--id", EXP, "--lane", "280",
            "--question",
            "Is the pad for the unsolved pages one of the book's own short objects: the AN END hash, or either 5x5 grid?",
            "--method",
            "Apply each object cyclically as a period-L key at all L rotations and both signs, decode the six unsolved files and "
            "score with the validated English rune-bigram table: the 128 hash hex digits as values 0-15, the same digits as 64 byte "
            "values mod 29, the 25 cells of the 3301 grid mod 29, its 11 distinct residues, and the 25 cells of the 1033 grid "
            "(analysis/lane_280_book_keys.py). Control: English enciphered with the hash key at rotation 37.",
            "--result",
            "The control returns rotation 37 at -2.7406, identical to the planted text's own score. No page comes near: best scores "
            "-5.043 (p15-22), -4.993 (p23-26), -4.988 (p27-32), -5.032 (p33-39), -5.076 (p40-53), -4.619 (p54-55). The book's own "
            "short objects are not the pad, at any rotation and in either sign.",
            "--verdict", "negative",
            "--artifact", "analysis/lane_280_book_keys.py",
        ], check=True)
    else:
        print("experiment present")

    if not has(CLAIM):
        subprocess.run(LED + [
            "claim", "--id", CLAIM, "--section", "cipher mechanism", "--lane", "280",
            "--epistemic", "bounded",
            "--text",
            "The unsolved pages are not enciphered with a repeating key taken from the book's own short objects: not the AN END "
            "hash (128 hex digits, as values 0-15 or as 64 byte values mod 29), not the 25 cells of the 3301 grid, not its 11 "
            "distinct residues, not the 25 cells of the 1033 grid - at any rotation, either sign.",
            "--detail",
            "This is the in-book half of the pad question, run with the sweep validated in EXP-265-PLANTED-PRIME and "
            "EXP-268-PAYLOADROT, where a planted short key is recovered exactly. Every page stays at or below -4.62 while English is "
            "-2.74. Bounded, not absolute: a key of one of these objects that is consumed with skips, stretched to one value per "
            "word, or combined with a second layer is not excluded, and neither is the same object read in a different "
            "representation (base 60, the digit sums, or the grid's 13 values as positions rather than residues).",
            "--evidence", "analysis/lane_280_book_keys.py",
            "--experiment", EXP,
        ], check=True)
    else:
        print("claim present")

    subprocess.run(LED + ["attach", "--id", "K-OPEN-07", "--evidence", "analysis/lane_280_book_keys.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
