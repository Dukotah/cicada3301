"""Record that the adjacent-repeat suppression is the body's cipher and not the book's transcription.

K-OPEN-17 has been open on whether the doublet deficit sits in the cipher (a re-draw) or in the transcription (a merged
doubled glyph).  The solved pages are the experiment the question always needed: they pass through the same
transcription, and they show English's own rate.
"""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-370-DOUBLETS", lane="370",
         question="Is the adjacent-repeat suppression a property of the body's cipher or of the book's writing system "
                  "and its transcription?",
         method="Count adjacent equal runes in the 56 unsolved master blocks and in each of the six solved pages, and "
                "compare both with the count a flat stream gives (one in twenty-nine pairs). The solved pages are the "
                "decisive sample because they went through the same transcription and their plaintext is known: a "
                "merged-glyph artefact in transcription would suppress their doublets too, and a cipher-side rule would "
                "not (analysis/lane_370_bookwide_doublets.py).",
         result="Body: 88 doublets in 13 040 pairs, ratio 0.196 of flat. Solved pages: 5, 14, 7, 14, 9 and 2 doublets in "
                "184, 394, 157, 742, 319 and 85 runes - ratios 0.79, 1.03, 1.30, 0.55, 0.82 and 0.69, pooled 51 of 1881 "
                "pairs = 0.786, which is English's own doublet rate and not a suppression. Reading the atbash pages "
                "through their key leaves the counts unchanged, as it must. So the deficit is four times larger in the "
                "body than anywhere else in the book, and the transcription explanation is refuted: the rule is in the "
                "body's cipher.",
         verdict="pass", artifact="analysis/lane_370_bookwide_doublets.py"),
]

CLAIMS = [
    dict(id="K-COR-78", section="2. Statistics of the ciphertext", lane="370", epistemic="established",
         text="The adjacent-repeat suppression belongs to the body's cipher and not to the book: the solved pages carry "
              "doublets at 0.786 of the flat expectation and the body at 0.196, a fourfold difference measured through "
              "the same transcription.",
         detail="Body 88 of 13 040 pairs; solved pages pooled 51 of 1881 (0.786), with the six pages at 0.79, 1.03, "
                "1.30, 0.55, 0.82 and 0.69. Since the solved pages are transcribed by the same process and their "
                "plaintext is known to be English - whose own rate is this - the merged-doubled-glyph explanation is "
                "excluded: a transcription artefact would have to be body-specific, and there is no reason it would be. "
                "K-OPEN-17's alternative is therefore settled in favour of the cipher, and the fourth independent "
                "difference between body and prologue is recorded (after K-INST-23's absent short period, K-COR-77's "
                "absent bare F, and K-COR-74's non-repeat role).",
         evidence=["analysis/lane_370_bookwide_doublets.py"], exp="EXP-370-DOUBLETS", supersedes="K-OPEN-17"),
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
        if c.get("supersedes"):
            cmd += ["--supersedes", c["supersedes"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
