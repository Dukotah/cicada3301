"""Record lane 322: the book's own text as a running pad, every offset, four variants, nothing."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-322-SELFPAD", lane="322",
         question="Is the pad for an unsolved page a slice of the book's own rune stream - the running-key reading "
                  "where the key is the text itself, taken from some offset?",
         method="Every offset into the book's rune stream was used as the start of a page-length key, in four "
                "readings: the master stream forwards and reversed (15 933 runes, mostly ciphertext, uniform and so "
                "worth testing) and the readable pages only forwards and reversed (2 058 runes of English, already "
                "excluded analytically by K-EX-12's monogram bound but run for completeness). Each page was screened "
                "by the piecewise window score of lane 316 (best of four phase shifts per twenty-five-rune window), "
                "the best sixty offsets decoded with the two-draw repair program and judged by adjacency "
                "(analysis/lane_322_self_pad.py).",
         result="Nothing, on all four readings and all fifty-eight pages. The control is exact: a page enciphered "
                "from the master slice at offset 4200 comes back from offset 4199 at rank 2 of 15 900 with 1.000 "
                "overlap and score -3.0081, so the screen and the decoder both work. On the corpus the best scores are "
                "-3.1215 (master forwards, page 2), -3.934 (master reversed), -3.9123 (readable forwards), -3.934 "
                "(readable reversed), and not one page carries a single adjacent pair of dictionary words - where a "
                "genuine decode of this book scores about -2.7 to -3.05 and carries pairs (K-COR-55).",
         verdict="negative", artifact="analysis/lane_322_self_pad.py"),
]

CLAIMS = [
    dict(id="K-COR-70", section="cipher mechanism", lane="322", epistemic="bounded",
         text="The book's own rune stream is not the pad: every offset of the master (forwards and reversed) and of "
              "the readable pages was tried as a page-length running key under the repair model, and no page yields a "
              "single adjacent pair of dictionary words, with the control recovering its own slice at 1.000 overlap.",
         detail="EXP-322-SELFPAD. Four readings, 15 933-rune master and 2 058-rune readable pad, every offset, the "
                "lane-316 window screen and the two-draw decoder, all fifty-eight unsolved pages. Best scores -3.1215 / "
                "-3.934 / -3.9123 / -3.934 against a genuine decode's -2.7 to -3.05, and zero pair hits everywhere. "
                "The readable-pad half was already excluded analytically (K-EX-12: an English pad cannot give a flat "
                "monogram, and the block's monograms are flat), so the informative half is the master reading, whose "
                "stream is mostly ciphertext and therefore uniform. Bounded, not closed: the pad could still be the "
                "book's text with a transformation between (word-reversed, per-page restart), and the search covers "
                "offsets in the transcribed stream only.",
         evidence=["analysis/lane_322_self_pad.py", "analysis/lane_322_self_pad.json"],
         exp="EXP-322-SELFPAD"),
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
