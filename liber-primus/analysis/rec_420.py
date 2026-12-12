"""Record lane 462: the transposition detector, and the empty answer it gives on the pools."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-457-TRANSPOSITION-DETECTOR", lane="462",
         question="K-INST-77 rules out a decode that is a short list, but not one that keeps the whole alphabet: a "
                  "decode that is a transposition of English, with English's frequencies in the wrong order - which is "
                  "exactly what a two-layer construction (transpose, then encipher additively) would leave behind.  "
                  "Is there such a decode among the keys the sweep has tried?",
         method="Every decode was scored by the oldest instrument in the subject: its rune frequencies against the "
                "book's own English, as a chi-square and as an index of coincidence.  A wrong key gives a uniform "
                "decode, whose chi-square sits near the number of degrees of freedom; a transposition of English reads "
                "like English on both statistics.  Power: a cleartext passage transposed by a random permutation and "
                "enciphered with a six-rune key, scored at the true key and against the best of two thousand random "
                "keys.  Application: all 4 000 swept keys of each finished block at all six rotations, with the same "
                "number of random keys as its own null.",
         result="The instrument separates and the pools are empty.  A transposed-English plant at 240 runes reads "
                "chi-square 25.8 with an index of coincidence of 1.438 - identical to the raw cleartext, as it must be "
                "- against 37.1 and 1.196 for the best of two thousand random keys.  In the pools the best decode of "
                "any block reaches an index of coincidence of 1.077 to 1.215 and a chi-square of 32.7 to 80.0, while "
                "the random-key nulls on the same blocks reach 1.070 to 1.229.  The strongest block is page 31 at "
                "1.215, and its own null reaches 1.229, so it is inside the noise; nothing comes near the plant's "
                "1.438.",
         verdict="negative", artifact="analysis/lane_462_freq_match.json"),
]

CLAIMS = [
    dict(id="K-INST-78", section="3. Instruments and their limits", lane="462", epistemic="established",
         text="No decode of a swept key has English frequencies: over 22 blocks and 4 000 keys each at every rotation "
              "the best index of coincidence any decode reaches is 1.077 to 1.215 against random-key nulls of 1.070 "
              "to 1.229, where a transposed-English decode of the same length reads 1.438 with a chi-square of 25.8 "
              "against 37.1 for the best of two thousand random keys.",
         detail="This is the instrument the two-layer hypothesis never had, and with K-INST-77 it closes both shapes a "
                "decode could take while keeping the full alphabet: a list (excluded by distinct-rune count) and a "
                "transposition of English (excluded by frequency match).  What it does not cover is the layer itself: "
                "a transposition followed by an additive cipher is only detectable here through the *frequency* of a "
                "decode, and if the transposition were applied outside the additive layer - encipher, then transpose "
                "- the ciphertext histogram would equal the additive layer's, which is uniform, and no key search "
                "could read it.  That case is why the map still needs a transposition search rather than a "
                "transposition test.",
         evidence=["analysis/lane_462_freq_match.json"], exp="EXP-457-TRANSPOSITION-DETECTOR"),
]


def main():
    have = ids()
    for e in EXPS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
