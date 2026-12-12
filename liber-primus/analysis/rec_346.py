"""Record the instrument's blind spot on non-prose registers, which bounds every negative in this map."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-346-NONPROSE", lane="346",
         question="Does the rune-bigram scorer recover a known key when the plaintext is not prose - a number list, a "
                  "digit stream, a coordinate table - and if not, which registers is it blind to?",
         method="Plant and recover: five 240-rune plaintexts of different registers were enciphered with two known "
                "keystreams and each true key was ranked against 2 000 impostor keys by the book's own scorer "
                "(analysis/lane_173_nonprose_power.py; the run is deterministic and its table is saved).",
         result="It has power on prose and on one digit stream only, and none at all on the rest. English: true key -4.557, "
                "best impostor -6.889, gap +2.333, rank 1. Digits of pi as rune-numerals: -5.907 against -6.913, gap "
                "+1.006, rank 1. Primes as a number list: -7.719 against -6.930, gap -0.789, rank 1 831 of 2 001. Hex "
                "digits of a SHA-512: -8.366 against -6.959, gap -1.407, rank 2 001 of 2 001 - last. Totient values: "
                "-7.687 against -6.938, gap -0.750, rank 1 745. So the scorer is not merely weak on number lists, it "
                "ranks the true key below two thousand wrong ones.",
         verdict="negative", artifact="analysis/lane_173_power.txt"),
]

CLAIMS = [
    dict(id="K-INST-21", section="instruments, bars and calibration", lane="346", epistemic="established",
         text="The scorer is blind to number-list plaintexts, and every negative in this map is conditional on that: it "
              "recovers a known key at rank 1 when the plaintext is prose (gap +2.33) or a digit stream (gap +1.01), but "
              "ranks the true key 1 144 to 2 001 of 2 001 when the plaintext is a list of primes, of totients or of hex "
              "digits.",
         detail="EXP-346-NONPROSE, deterministic and saved. The consequence is not decorative: the block's own plaintext "
                "register is unknown (K-UNK-03) and the book's solved pages include a table of words and numbers and a "
                "256-entry code table, so a page whose content is a number list would be invisible to every search here - "
                "including the enumerations now running, which score candidates with the same model. What does not change: "
                "the mechanism results (K-STAT-21's lag-1 rule, K-COR-69's period search) are statistics of the ciphertext "
                "and do not depend on the scorer at all, and the one certificate that does not use the score - adjacency "
                "of dictionary words (K-COR-55) - is itself prose-only, so it shares the blind spot rather than covering "
                "it.",
         evidence=["analysis/lane_173_nonprose_power.py", "analysis/lane_173_power.txt"],
         exp="EXP-346-NONPROSE"),
    dict(id="K-OPEN-21", section="what is still alive", lane="346", epistemic="open",
         text="No run in this map has ever been scored by a register-aware objective: a decode whose alphabet collapses to "
              "ten or twelve runes is the signature of a number list, it costs nothing to test for, and nothing has looked "
              "for it. If the unsolved pages are numbers, every search here is blind by construction.",
         detail="EXP-346-NONPROSE measures the blindness (rank 1 144-2 001 of 2 001 on primes, totients, hex) and K-UNK-03 "
                "records that the register is unknown. The cheap instrument that would cover it: score a candidate on the "
                "best of several register models instead of the English bigram model alone - English prose, rune-numeral "
                "digits, and a restricted-alphabet model whose score rewards a decode that uses few runes - and keep the "
                "same adjacency certificate for the prose branch. Not yet built, and not covered by any lane in flight.",
         evidence=["analysis/lane_173_nonprose_power.py"],
         exp="EXP-346-NONPROSE"),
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
