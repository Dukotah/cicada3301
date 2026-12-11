"""Record lane 275: the F-escape fingerprint is absent from the unsolved corpus."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
EXP = "EXP-275-ESCAPE-FINGERPRINT"
CLAIM = "K-COR-40"


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


def main():
    if not has(EXP):
        subprocess.run(LED + [
            "experiment", "--id", EXP, "--lane", "275",
            "--question",
            "Does any unsolved page carry the F-escape rule, judged from the ciphertext alone with no key?",
            "--method",
            "Under the escape rule a plaintext F is written literally, so the ciphertext gains an extra F on top of the 1/29 that every "
            "rune gets by chance: P(c=F) = P(p=F) + P(p!=F)/29, about 5.9 % for English, against about 3.4 % for every other rune. "
            "Count the rune histogram of each unsolved file and of the corpus, and test the F count against 1/29 and against the "
            "escape model with an exact binomial tail (analysis/lane_275_escape_fingerprint.py).",
            "--result",
            "The unsolved corpus holds 9354 runes with 332 F (3.55 %) while the other runes average 3.44 %: no elevation. The escape "
            "model predicts 548 F, so the observed count is far below it (p ~ 1 against the model, p = 0.30 against the flat 1/29). "
            "The control behaves as the model says: the AN END page, which does carry the rule, has 5 F in 85 runes, i.e. 5.88 % "
            "against the predicted 5.9 %. So no unsolved page uses an F-escape construction, whatever its stream.",
            "--verdict", "negative",
            "--artifact", "analysis/lane_275_escape_fingerprint.py",
        ], check=True)
    else:
        print("experiment present")

    if not has(CLAIM):
        subprocess.run(LED + [
            "claim", "--id", CLAIM, "--section", "cipher mechanism", "--lane", "275",
            "--epistemic", "established",
            "--text",
            "No unsolved LP2 page uses an F-escape construction: the ciphertext rune frequencies are flat, with F at 3.55 % of 9354 "
            "runes against 3.44 % for the other runes, where any escape construction would put F at about 5.9 %.",
            "--detail",
            "This is the one test of the AN END family that needs no key and no start position, because the escape writes the plaintext "
            "rune through unchanged and therefore shows up in the unigram distribution alone. The positive control is the AN END page "
            "itself, 5 F in 85 runes = 5.88 %, exactly the predicted 5.9 %. The unsolved corpus shows 332 F where 548 are predicted. "
            "Consequence: the escape branch is not in play on those pages, so the negatives of EXP-264-PRIMESTREAM-LP2 and "
            "EXP-274-ESCAPE-SWEEP do not need to be re-run for escape variants of other streams, and any future port of the totient "
            "cipher to LP2 must drop the F rule and explain why the author's own convention does not apply.",
            "--evidence", "analysis/lane_275_escape_fingerprint.py",
            "--experiment", EXP,
        ], check=True)
    else:
        print("claim present")

    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
