"""Record lane 342: the repair decoder does not care what the repair rate is, within the range the sources allow."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-342-QROBUST", lane="342",
         question="Do the repair-model negatives depend on the repair rate being 0.775, which is only the rate the "
                  "transcription shows rather than the one the printed pages show?",
         method="The two rates were crossed on ground truth: ciphertexts generated from the book's own cleartext with a "
                "known four-rune key at q_true in 0.50, 0.65, 0.775 and 0.85, and each searched by the full enumeration "
                "of 707 281 keys decoded at q_model in the same four values - sixteen cells, each reporting the rank of "
                "the true key, the best candidate's score and the overlap with the known plaintext "
                "(analysis/lane_342_qrobust.py).",
         result="Solid across the whole grid: the true key is at rank 1 in all sixteen cells and the recovered plaintext "
                "is 0.988 of the original when q_true is 0.50, 0.960 when it is 0.65 and 0.956 when it is 0.775 or 0.85. "
                "Within each row the result is flat in q_model - the best score moves by at most 0.008 and the overlap "
                "not at all - so decoding with the wrong rate costs almost nothing. Reading down a column instead shows "
                "the limit: what the decoder recovers depends on the rate the ciphertext was actually made with, not on "
                "the rate assumed.",
         verdict="pass", artifact="analysis/lane_342_qrobust.py"),
]

CLAIMS = [
    dict(id="K-INST-18", section="instruments, bars and calibration", lane="342", epistemic="established",
         text="The repair decoder's certificate does not depend on the repair rate it is given: over q_true and q_model "
              "each in 0.50, 0.65, 0.775 and 0.85, a known four-rune key comes back at rank 1 of 707 281 in all sixteen "
              "cells, with the overlap set by the generating rate (0.988 / 0.960 / 0.956) and not by the assumed one.",
         detail="EXP-342-QROBUST. This matters because the rate is only known to about +-0.1: the transcription shows a "
                "retention of 0.225 (K-STAT-21) while the printed pages show about 0.96 per cent against 3.45 per cent for "
                "a random stream, i.e. a retention near 0.28 (K-COR-31, K-COR-33), and the difference is reading loss, not "
                "cipher. So the decoder is being used at Q = 0.775 when the book's own rate is nearer 0.72, and this lane "
                "measures what that costs: nothing. Every strongly negative result recorded under the repair model - "
                "K-COR-56, K-COR-60, K-COR-62, K-COR-64, K-COR-65, K-COR-66, K-COR-67, K-COR-70, lanes 318-322 and 340 - "
                "therefore survives the uncertainty in the rate rather than resting on a point value of it.",
         evidence=["analysis/lane_342_qrobust.py", "analysis/lane_342_qrobust.json"],
         exp="EXP-342-QROBUST"),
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
