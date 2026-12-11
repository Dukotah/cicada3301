"""Record lane 271: the dot constellations are not a text-index channel."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
EXP = "EXP-271-DOTS"


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


def main():
    if not has(EXP):
        subprocess.run(LED + [
            "experiment", "--id", EXP, "--lane", "271",
            "--question",
            "Do the isolated dots on the AN END page index runes of the text, i.e. is there a second channel next to the cipher?",
            "--method",
            "Page 73 is the one page with fully known plaintext (K-COR-34), so its dots are the place to learn the rule. Segment the "
            "page image into text lines and glyph columns, find isolated round blobs by connected components, and compare each dot's "
            "x to the nearest glyph centre in every line. Then compare the observed distances with the null distribution obtained by "
            "drawing random x positions in the same text block (2000 draws, seed 3301), and test a 29-cell grid whose cells would "
            "hold a rune index (analysis/lane_271_dots.py).",
            "--result",
            "Exactly five dots, all 69 x 70 px at fill 0.74, at normalized positions x = 0.364, 0.384, 0.460, 0.587, 0.668 and "
            "y = 0.680, 0.699, 0.746, 0.752, 0.763. Nearest-glyph distances are 1.3, 3.4, 6.6, 8.6, 9.8 px, mean 5.9, while random x "
            "positions in the same block give mean 6.0 px (quartiles 1.9 / 4.9 / 8.9), p = 0.57. The 29-cell position fractions are "
            "0.34, 0.59, 0.69, 0.79, 0.87, i.e. no grid either. The dots carry no column information on the known page.",
            "--verdict", "negative",
            "--artifact", "analysis/lane_271_dots.py",
        ], check=True)
    else:
        print("experiment present")

    subprocess.run(LED + ["promote", "--id", "K-EXT-15", "--to", "bounded",
                          "--reason",
                          "The dots are measured on the one page whose plaintext is fully known (AN END, K-COR-34): five dots of "
                          "69x70 px whose x positions are indistinguishable from random with respect to the rune columns "
                          "(mean nearest-glyph distance 5.9 px against a null mean of 6.0 px, p = 0.57) and which do not sit on a "
                          "29-cell grid. So they are not an index channel over the runes of their own page. Bounded, not refuted: "
                          "pages 24, 40, 50 and 56 are still unmeasured by this method, and a reading that uses the whole "
                          "constellation shape rather than its columns is not tested.",
                          "--evidence", "analysis/lane_271_dots.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
