"""Record that the quadgram-order forward marginal beats both of its parents, and supersedes K-INST-35's division of labour."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-400-QUADFWD", lane="400",
         question="Does the instrument that has both strengths - quadgram order and marginalisation - beat each of them?",
         method="Lane 399's forward algorithm with the transition weights taken from the rune-quadgram table instead of the "
                "bigram one, so each state carries the key position and the last three plaintext runes and the automaton "
                "keeps the same honest/repair moves and the same repair prior. The state space is 29^3 per key position, so "
                "it runs as a beam over states; the beam is checked by running the true key at B = 300 and B = 1200 and "
                "requiring the same score. Compared on both solved pages against the rigid quadgram over the same prefixes "
                "(analysis/lane_400_quad_forward.py).",
         result="Yes, and by a wide margin over a page. The beam is adequate: B = 300 and B = 1200 return the same score "
                "(14.jpg, -12.6911 both). Prefix 100: rigid quadgram z 16.9 and 15.0, quad-order marginal 17.3 and 17.6 - "
                "at least as good and no worse for the extra cost. Whole page: rigid 9.0 and 9.3 against 35.2 and 46.8 for "
                "the marginal, with the true key rank 1 of 61 in every cell. So order and summation are not alternatives: "
                "together they leave the rigid screen an order of magnitude behind over a page.",
         verdict="pass", artifact="analysis/lane_400_quad_forward.py"),
]

CLAIMS = [
    dict(id="K-INST-36", section="5. Instruments and their limits", lane="400", epistemic="established",
         text="The forward marginal at quadgram order is the strongest ranker found so far: over a whole page it separates "
              "a true key by z 35.2 and 46.8 where the rigid quadgram manages 9.0 and 9.3, and at a hundred-rune prefix it "
              "matches the rigid screen at no less.",
         detail="Same automaton and prior as K-INST-35 (honest move advances one key step, repair advances two, Q = 0.002) "
                "with the plaintext model raised to rune quadgrams and a beam over the 29^3 state space; B = 300 and B = "
                "1200 give the same score, so the beam is not truncating. 03.jpg: z 17.3 at prefix 100 and 35.2 over 394 "
                "runes; 14.jpg: 17.6 and 46.8 over 319. Rigid quadgram on the same prefixes: 16.9 and 15.0, then 9.0 and "
                "9.3. Cost is about 0.15 s per key per page in Python, so it is a fine-stage instrument, not a screen: rank "
                "the survivors of a prefix sweep with it over the whole page and the answer is decided by a margin an order "
                "of magnitude wider than the one the sweeps have been using. This supersedes K-INST-35's division of labour "
                "rather than contradicting it - that measurement is what suggested the combination.",
         evidence=["analysis/lane_400_quad_forward.json"], exp="EXP-400-QUADFWD", supersedes="K-INST-35"),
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
