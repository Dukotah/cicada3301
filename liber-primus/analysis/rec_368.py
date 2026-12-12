"""Record that summing over repair paths beats a rigid quadgram over a whole page, and loses to it at a prefix."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-399-FORWARD", lane="399",
         question="Does marginalising over the repair channel find a key better than taking its best path, and better "
                  "than the rigid quadgram?",
         method="The fine stage ranks survivors with dp_key, which is Viterbi over an automaton with an honest move (the "
                "rune decodes under the key, key advances one) and a repair move (the rune is a suppressed repeat, key "
                "advances two). The exact object is the sum over paths, so run the forward algorithm on the same automaton - "
                "same two moves, same table, same repair prior Q = 0.002 - vectorised over keys, and compare three scores on "
                "both solved pages against 400 random keys of the same length: rigid bigram, rigid rune quadgram, and the "
                "forward marginal (analysis/lane_399_forward.py).",
         result="The two instruments divide the work by length. At a hundred-rune prefix the quadgram is much the "
                "strongest: z 14.2 and 16.4, against 7.1 and 6.0 for the forward marginal and 4.2 and 4.7 for the rigid "
                "bigram. Over the whole page it reverses: the forward marginal gives z 12.8 and 18.5 where the rigid "
                "quadgram has decayed to 8.3 and 8.7 and the rigid bigram to 2.9 and 3.0, and the true key ranks second "
                "under that bigram. So the marginal gains with length - it accumulates evidence and pays for the repairs - "
                "while the rigid scores decay with the drift and the repairs. At fixed model order marginalising is worth "
                "about a factor 1.6 to 2 in z (4.2 to 7.1, 4.7 to 6.0), and it is model order that buys the rest at prefix "
                "scale.",
         verdict="pass", artifact="analysis/lane_399_forward.py"),
]

CLAIMS = [
    dict(id="K-INST-35", section="5. Instruments and their limits", lane="399", epistemic="established",
         text="Over a whole page, the exact marginal likelihood of the repair-channel automaton at bigram order separates a "
              "true key better than a rigid quadgram does - z 12.8 and 18.5 against 8.3 and 8.7 - while at a hundred-rune "
              "prefix the rigid quadgram remains the stronger instrument.",
         detail="Both solved pages, true key against 400 random keys of the same length. Prefix 100: rigid quadgram z 14.2 "
                "(03.jpg) and 16.4 (14.jpg), forward marginal 7.1 and 6.0, rigid bigram 4.2 and 4.7. Whole page: forward "
                "marginal 12.8 and 18.5, rigid quadgram 8.3 and 8.7, rigid bigram 2.9 and 3.0 with the true key only second. "
                "The mechanism is that the marginal sums over repair paths and so gains as evidence accumulates, whereas a "
                "rigid score loses the tail of a page to the interrupters' drift (K-COR-81) and to the repairs themselves. "
                "Practical consequence for the sweeps: keep the quadgram screen for stage one on a prefix, and rank the "
                "survivors over the whole page with the forward marginal. What is not yet done is the same marginal at "
                "quadgram order, which needs a beam over the forty-two-thousand-state table; that is the obvious next gain, "
                "since order bought more than summation at prefix scale.",
         evidence=["analysis/lane_399_forward.json"], exp="EXP-399-FORWARD"),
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
