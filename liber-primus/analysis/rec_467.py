"""Record the arithmetic that decides the fork K-INST-130 left open, and what it implies for the decoder."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


CLAIMS = [
    dict(id="K-INST-132", section="3. Instruments and their limits", lane="509", epistemic="established",
         text="The corpus's missing doublets are a repaired repeat, not a deleted rune: 88 surviving doubles in 12 985 "
              "pairs is 0.678 per cent against the 3.448 a uniform stream gives, a retention of 0.197, which is the 0.193 "
              "the map measured independently from the doublet statistic (K-STAT-23).  The rival reading - a key stream "
              "filtered so that no two consecutive key runes are equal - would leave the ciphertext repeating whenever the "
              "plaintext difference matches the key difference, about 3.36 per cent of positions, twenty-six times what is "
              "observed, and could only be rescued by a plaintext whose rune differences are pathologically concentrated.",
         detail="So the encoder suppressed about four repeats in five by advancing its key an extra step rather than by "
                "dropping the rune, which means the plaintext survives the suppression and a decoder only has to find the "
                "repairs.  That decoder is deterministic and lane 510 built it: at each position compute c_i - key[j]; if it "
                "equals the previous output, the encipherer must have used key[j+1].  It fires on 3.05 per cent of real "
                "runes under the best known keys, so nothing separates yet - but the arithmetic here says what to change "
                "next: the prior, not the decoder's form.  A drop should cost almost nothing where a repeat was pending and "
                "be impossible elsewhere, and the map has been charging it as a flat 3.4 per cent wherever it lands.",
         evidence=["analysis/lane_509_doublets.json", "analysis/lane_510_gated.json"]),
]


def main():
    have = ids()
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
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
