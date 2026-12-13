"""Record the Beaufort gap: the corpus has only ever been read under the additive sign, and why the fix is one negation."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-538-BEAUFORT-PLANT", lane="532",
         question="Does negating the ciphertext turn the additive search into a Beaufort search that actually recovers a "
                  "Beaufort plant?",
         method="Encipher the book's cleartext as c = k - p with the repair rule (the key steps on when the rune about to "
                "be written would repeat), negate the result, then run the same hard-EM search the corpus rows use on the "
                "negated ciphertext and compare the found key with the negated true key.",
         result="at length six with 512 restarts the plant comes back whole: hit 1.000, score -2695.73 in 169 s.  The "
                "length-twelve plant was still running when this was written, so the corpus pass at that length was "
                "started against the six-rune validation and will be discarded if twelve disagrees.",
         verdict="pass", artifact="analysis/lane_532_beaufort.json"),
]

CLAIMS = [
    dict(id="K-INST-167", section="3. Instruments and their limits", lane="532", epistemic="established",
         text="Every corpus read in this map has been additive: lane 503's decoder computes p = c - k and nothing else, so "
              "Beaufort (c = k - p), variant Beaufort and the atbash-sign variants have never been tested against the "
              "corpus under the repair mechanism.  The gap is closed for the price of a negation, because p = k - c is the "
              "same additive search on the negated ciphertext with the negated key - and that search recovers a Beaufort "
              "plant whole at length six (hit 1.000, 512 restarts, 169 s).",
         detail="Found by asking what the existing runs vary: they vary length, restarts, alphabet and null, and not sign. "
                "That is the third interior gap of this kind after the skipped lengths 10, 11 and 13 (K-INST-165) and the "
                "library's mechanism (K-INST-164) - the same failure mode as the unclosed class, and cheap to name and "
                "close.  Recorded with its caveat: the length-twelve plant had not finished when the corpus pass at that "
                "length was launched, so the run's validity rests on the six-rune check until twelve confirms, and the "
                "run is on its own checkpoint precisely so it can be thrown away.",
         evidence=["analysis/lane_532_beaufort.py", "analysis/lane_532_beaufort.json", "analysis/lane_503_corpus.py"],
         exp="EXP-538-BEAUFORT-PLANT"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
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
    for cid in ("K-INST-128", "K-INST-165"):
        subprocess.run(["python3", "analysis/repin.py", cid, "analysis/lane_503_corpus.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
