"""Record lane 314: the merge reading decoded, and why it cannot be certified from the text alone."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-314-MERGE-MODEL", lane="314",
         question="Does the other reading of the repeat deficit - a merged doubled glyph, which costs the stream a step and "
                  "loses the plaintext there - decrypt any page with the book's own streams?",
         method="A dynamic program whose state is (stream index minus position, previous plaintext) with an honest branch and "
                "a merge branch that consumes a stream step, writes nothing and is charged its own probability "
                "log(0.775/29); the AN END totient stream and the prime stream, both signs, on every unsolved page, certified "
                "by adjacency. Controls: the AN END page under a rigid decode, and a round trip in which the AN END plaintext "
                "is enciphered, merged at q = 0.775 and read back (analysis/lane_314_merge_model.py).",
         result="The corpus gives nothing new: of four stream-and-sign combinations the only page with adjacent dictionary "
                "words is page 72, the already-solved AN END page, at -3.2598. The controls are more interesting than the "
                "scan. The round trip merges two runes of 85 and returns ANENDWITHINTHEDEEPLTHEREISTSAPAGETHATHASHESTOITISTHEDUTY... "
                "which is recognisably the page and yet drifts by a rune at the merge, and scoring it against the kept runes "
                "gives 0.229 rather than the 0.9 the re-draw model achieved - because a merge leaves no trace to find it by. A "
                "first version of the decoder, without the branch price, behaved worse: it shortened the AN END page from 85 "
                "runes to 52 by declaring runes merged wherever the bigram was poor.",
         verdict="negative", artifact="analysis/lane_314_merge_model.py"),
]

CLAIMS = [
    dict(id="K-COR-61", section="cipher mechanism", lane=314, epistemic="bounded",
         text="The merged-glyph reading of the repeat deficit, decoded with its own price and the book's own streams, "
              "decrypts nothing beyond the already-solved AN END page, and it cannot be certified from the transcription "
              "alone: a merge leaves no trace, so the decoder drifts by a rune wherever one occurs.",
         detail="EXP-314-MERGE-MODEL. Round trip: the AN END plaintext enciphered with the totient stream and merged at "
                "q = 0.775 (two merges in 85 runes) comes back recognisable but shifted at the merge, and scores 0.229 against "
                "the kept runes where the re-draw model scores 0.976 on its own round trip. On the corpus only page 72 carries "
                "adjacent dictionary words. The consequence is a decision for K-OPEN-14 that the text cannot make: if the "
                "deficit is a transcription merge then the block is shorter than the true ciphertext and every decoder is "
                "misaligned at the merges, and no amount of reading the transcription will show where - only the page images "
                "will, which is what K-OPEN-14 said in the first place.",
         evidence=["analysis/lane_314_merge_model.py", "analysis/lane_314_merge_model.json"],
         exp="EXP-314-MERGE-MODEL"),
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
                          "analysis/lane_314_merge_model.py", "--evidence",
                          "analysis/lane_314_merge_model.json"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
