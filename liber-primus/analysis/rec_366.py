"""Record the exclusion of phrase keys drawn from the external corpora."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-397-CORPORAKEYS", lane="397",
         question="Is the key a phrase out of somebody else's book - the rune poem, the Mabinogion, Emerson, the KJV?",
         method="Every substring of length 8 to 24 runes of a slab of each corpus the repo collected for the purpose (Old "
                "English rune poem, Mabinogion, Self-Reliance, thematic word list, expanded word list, the KJV, Kris "
                "Yotam's runes), deduplicated, both signs, on the eighty-rune prefix of all sixty unsolved blocks, "
                "rune-quadgram score. The same sweep with each slab's runes permuted keeps the lengths, the key count and "
                "the length mix and destroys the phrases, and gives the matched null (analysis/lane_397_corpora_keys.py).",
         result="Excluded. Real: 101 133 keys, best unsolved block z 9.26 (page 24) and 8.54 (page 57); the four blocks "
                "above them are again the known pages - 14, 3, 13, 2 - recovered through DIUINITY and FIRFUMFERENFE, which "
                "are in the pool because Kris Yotam's file carries the book's own runes. Permuted null: max z 10.30 on an "
                "unsolved block, so the real family does not clear its own null. Median z is 7.04 real against 7.17 null, "
                "i.e. the two sweeps are indistinguishable away from the known pages.",
         verdict="negative", artifact="analysis/lane_397_corpora_keys.py"),
]

CLAIMS = [
    dict(id="K-EX-33", section="4. What the cipher is not", lane="397", epistemic="established",
         text="The key is not a phrase from the external corpora the puzzle's own literary allusions point at: rune poem, "
              "Mabinogion, Self-Reliance, thematic and expanded word lists, the King James Bible, at lengths 8 to 24, in "
              "either sign.",
         detail="101 133 deduplicated substrings, both signs, eighty-rune prefixes, sixty blocks: best unsolved z 9.26 "
                "against a permuted-key null of 10.30, medians 7.04 against 7.17. The known pages fall out at z 18.2, 15.6, "
                "15.2 and 15.1 with DIUINITY and FIRFUMFERENFE - present in the pool only because Kris Yotam's transcription "
                "is one of the corpora - so the instrument is calibrated on the same sweep that excludes the family. With "
                "K-COR-47 (the book's forty-six words) and K-EX-32 (every substring of its cleartext, 8 to 80), both "
                "literary sources of a key are now closed.",
         evidence=["analysis/lane_397_corpora_keys.json", "analysis/lane_397_corpora_keys_shuffled.json"],
         exp="EXP-397-CORPORAKEYS"),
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
