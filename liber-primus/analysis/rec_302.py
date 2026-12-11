"""Record lane 302: the two-draw repair scan, and that it reopens K-EX-18's excluded class."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-302-TWO-DRAWS", lane="302",
         question="Does a re-draw that consumes an extra step of a fixed keystream - the case the map says was never "
                  "scanned - decrypt any page?",
         method="A dynamic program whose state is (stream index minus position, previous plaintext), seeded over all 29 "
                "start offsets at once, with two transitions per rune: honest p = c(i) - k(s), and a repaired p = c(i-1) - "
                "k(s) that also advances the stream by two. Run with the AN END totient stream and the prime stream, both "
                "signs, on all 58 unsolved pages, certified by adjacency of dictionary words "
                "(analysis/lane_302_two_draws.py).",
         result="The model is exact and it finds nothing new. Control: the AN END page's own plaintext, re-enciphered with "
                "the totient stream and repaired at the block's rate (7 repairs), comes back at 0.976 overlap and -2.7939 "
                "against -2.8026 clean, while the same code on a shuffled plaintext stays at 0.035 overlap and -3.0179. On "
                "the corpus the best of the four stream/sign combinations is page 72 - the AN END page itself - at -2.8026, "
                "then page 71 at -2.8615, page 14 at -2.8852 and page 65 at -2.9727, and the only candidate with adjacent "
                "dictionary words is the already-solved page 72.",
         verdict="negative", artifact="analysis/lane_302_two_draws.py"),
]

CLAIMS = [
    dict(id="K-COR-56", section="cipher mechanism", lane="302", epistemic="bounded",
         text="With the repair modelled as a second draw that consumes an extra step of the stream, neither the AN END "
              "totient stream nor the prime stream decrypts any unsolved page; the decoder is exact, so this is a real "
              "negative.",
         detail="The control is a full round trip: the AN END plaintext re-enciphered by the totient stream and repaired at "
                "q = 0.775 is recovered at 0.976 overlap (-2.7939 against -2.8026 for the clean page), where the same code on "
                "a shuffled plaintext gives 0.035 (EXP-302-TWO-DRAWS). On the corpus only the already-solved page 72 carries "
                "adjacent dictionary words. Bounded: this covers two streams of the book's own generator family with lags of "
                "one draw per repair; other generator families (the PRNG and hash lanes, K-GEN, K-EX-21) have not been "
                "re-scanned under this model.",
         evidence=["analysis/lane_302_two_draws.py", "analysis/lane_302_two_draws.json"],
         exp="EXP-302-TWO-DRAWS"),
    dict(id="K-OPEN-18", section="cipher mechanism", lane="302", epistemic="open",
         text="Under the re-draw mechanism, K-EX-18's exclusion of every plaintext-independent keystream by the doublet rate "
              "no longer holds, and those families have to be re-scanned with a decoder that lets a repair eat a draw.",
         detail="K-EX-18's argument is that c = p + k with k independent of p gives P(c(i) = c(i+1)) = 1/29 exactly, whatever "
                "the key law, while the block reads 1/130. That argument is sound only while the written rune is a pure "
                "function of plaintext and stream. With a re-draw the doublet rate is a property of the filter, and the "
                "encoder's second draw advances the stream by two, which is exactly the desynchronisation that made straight "
                "scans useless (K-COR-53 measures it: 0.616 of the text falls to 0.059). The map's own escape route (a) says "
                "this; what is new is that the decoder now exists and is validated (EXP-302-TWO-DRAWS, control at 0.976 "
                "overlap). Reopen with: the PRNG and hash families of K-GEN and K-EX-21, re-run through lane 302's dynamic "
                "program instead of a straight scan; the totient stream at lags other than one draw per repair; and the "
                "question of what the first draw of a page sees.",
         evidence=["analysis/lane_302_two_draws.py", "analysis/lane_302_two_draws.json"],
         exp="EXP-302-TWO-DRAWS"),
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
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", c["lane"],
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
