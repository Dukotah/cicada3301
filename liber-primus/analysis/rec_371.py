"""Record that the book's own register improves the plaintext model, with the caveat about a degenerate null."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-402-REGISTER", lane="402",
         question="Does a plaintext model built from the book's own prose rank keys better than the KJV one?",
         method="Assemble 3 485 runes of the book's own plaintext - the cleartext blocks plus the documented plaintext of six "
                "solved pages - build a 29^4 quadgram distribution with alpha = 0.5 smoothing, and mix it into the KJV table at "
                "weights 0, 0.25, 0.5 and 1. Then score both solved pages' true keys against 60 random keys of the same length "
                "with qforward under each mixture (analysis/lane_402_register.py).",
         result="The register matters to the ranking and the mixture is where it is safe to use it. KJV alone gives z 36.2 "
                "(03.jpg) and 47.2 (14.jpg); a quarter of the book's own distribution gives 45.7 and 66.1; half gives 52.7 and "
                "58.1; the book alone gives 108.0 and 123.0 but its null spread collapses from 0.086 to 0.004, because with "
                "3 485 runes the unseen quadgrams all sit on the smoothing floor and every wrong key scores the same. So the "
                "book-only figure is not comparable power - it is a statistic that rewards landing on any seen quadgram - and "
                "the honest gain is the 25 to 40 per cent a quarter-to-half mixture buys while the null keeps its spread.",
         verdict="pass", artifact="analysis/lane_402_register.py"),
]

CLAIMS = [
    dict(id="K-INST-38", section="5. Instruments and their limits", lane="402", epistemic="bounded",
         text="Mixing the book's own plaintext distribution into the plaintext model raises a true key's separation by 25 to "
              "40 per cent at weights a quarter to a half, while a pure book model gives an enormous z only because its null "
              "collapses onto the smoothing floor.",
         detail="3 485 runes of the book's own prose (cleartext blocks plus six solved pages' documented plaintext), 29^4 "
                "quadgrams with alpha = 0.5, mixed into the KJV table. qforward on both solved pages against 60 random keys: "
                "lambda 0 gives z 36.2 and 47.2 with null sd 0.086; 0.25 gives 45.7 and 66.1 (sd 0.056); 0.5 gives 52.7 and "
                "58.1 (sd 0.040); 1.0 gives 108.0 and 123.0 with sd 0.004 - degenerately flat, since unseen quadgrams all sit "
                "at the smoothing floor and any decode that touches the book's own phrases scores alike. The true key ranks "
                "first in every cell. Practical reading: rebuild the screens' model as a quarter-to-half mixture of the book's "
                "own prose, and do not use a pure book model as a ranker. This addresses the concern K-OPEN-21 raised for this "
                "instrument; the same question for the bigram screens is untested.",
         evidence=["analysis/lane_402_register.json"], exp="EXP-402-REGISTER"),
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
