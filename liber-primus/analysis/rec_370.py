"""Record the planted validation of qforward for the six- and eight-rune families."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-401-QFSIX", lane="401",
         question="Can qforward decide a six-rune key, which is the family the current sweep is spending hours on?",
         method="Take plaintext the rig already knows - the cleartext blocks 9, 10 and 11 - encipher it three ways with a "
                "random six- and eight-rune key: honestly; with 2 per cent of repeats suppressed to a uniform draw, which "
                "is the body's repair channel; and with four interrupters added as bare F runes at random positions. For "
                "each ciphertext, rank the true key against 200 random keys of the same length with qforward over a "
                "hundred-rune prefix and over the whole page (analysis/lane_401_qforward_six.py).",
         result="Yes, with room to spare. Eighteen plantings - two key lengths, three blocks, three channels - and the true "
                "key ranks first of 201 in all eighteen. Whole-page z: minimum 22.6, median 34.1, maximum 44.0. The "
                "hardest case is the right one - six runes with repairs and four interrupters - at 22.6, and the prefix "
                "values run 16.6 to 33.9, so even a hundred-rune prefix decides it. The first attempt at this lane read "
                "z about zero on every cell; the cause was a sign error in the lane's own encipher, which wrote p - k where "
                "the decoder subtracts, so the plantings were ciphertexts of nothing. Recorded because it is the second "
                "sign error of this kind in the session.",
         verdict="pass", artifact="analysis/lane_401_qforward_six.py"),
]

CLAIMS = [
    dict(id="K-INST-37", section="5. Instruments and their limits", lane="401", epistemic="established",
         text="qforward recovers a planted six- or eight-rune key at rank 1 of 201 in eighteen of eighteen plantings, with "
              "a whole-page margin of at least z 22.6 even when the plaintext is book English, two per cent of repeats are "
              "suppressed and four interrupters are inserted.",
         detail="Cleartext blocks 9, 10 and 11 enciphered with random 6- and 8-rune keys, honestly, with repaired repeats, "
                "and with four interrupters: rank 1 of 201 in all eighteen cells, whole-page z minimum 22.6, median 34.1, "
                "maximum 44.0; prefix-100 z 16.6 to 33.9. The confirmation stage for any ladder is therefore not the "
                "bottleneck - a true key of these lengths would be decided by an order of magnitude - so what limits the "
                "sweeps is the prefix screen and the pool it keeps, not the ranking of survivors. The instrument is "
                "analysis/qforward.py: forward_marginal(ciphertext, key, quadgram table, beam) with beam 300 verified "
                "sufficient against 1200.",
         evidence=["analysis/lane_401_qforward_six.json", "analysis/qforward.py"], exp="EXP-401-QFSIX"),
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
