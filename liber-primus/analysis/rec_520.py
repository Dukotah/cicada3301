"""File the doublet-null correction: the deficit this branch explains with a mechanism appears on pages no mechanism touched.

The measurement is in lane_544_solved_doublets.py and lane_545_doublet_fingerprint.py, and it is small enough to state
in one line: the two pages whose cipher is exactly reconstructable - additive, periodic, no repair, no redraw, no skip -
carry 4 doubled runes in 343 pairs, retention 0.338 against the 1/29 null that the whole mechanism branch is measured
against, while the body carries 0.202.  Fisher's exact one-sided comparison of those two rates is 0.311.
"""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-545-DOUBLET-FINGERPRINT", lane="545",
         question="The mechanism branch explains the body's repeat deficit (86 doubles in 12 901 pairs, retention 0.1965 "
                  "against 1/29) with a filter that suppresses outputs. Pages 03 and 14 are additive, periodic and "
                  "reconstruct exactly rune for rune, so no filter can have operated on them. Do they show the deficit?",
         method="Their plaintexts are recovered by the documented periodic key with the F interrupter passed through; the "
                "ciphertext is then re-enciphered from that plaintext and key and the reconstruction checked against the "
                "corpus rune for rune (209/209 and 134/134). The doublet census is taken on the corpus pages themselves, "
                "with the interrupter excluded from the pair count, and compared to the body by exact hypergeometric "
                "test. Separately, every candidate keystream shape - uniform, three periodic keywords, a +-1 walk, a "
                "run-hold stream, KJV prose, and the four generator families - is scored analytically by the identity "
                "rate = sum_v q(v) r(-v) over the plaintext's and keystream's adjacent-difference distributions.",
         result="Page 03: 3 doubles in 209 pairs, retention 0.416, reconstruction 209/209 and its own plaintext carries "
                "10 doubled runes in 209 pairs. Page 14: 1 double in 134 pairs, retention 0.216, reconstruction 134/134, "
                "plaintext 5/134. Pooled control 4/343 = 1.166 %, retention 0.338, against the body's 82/11744 = 0.698 %, "
                "retention 0.202 - exact one-sided p = 0.311, so the two are not distinguishable. Against the 1/29 null "
                "the body is excluded at five sigma and so are the two unfiltered pages. Every iid keystream shape - "
                "uniform, all four generator families - predicts 3.44-3.49 % and is therefore an outlier by the same "
                "factor, while the two real periodic-key pages land at 0.75 % and 1.44 %.",
         verdict="pass", artifact="analysis/lane_545_doublet_fingerprint.json"),
]

CLAIMS = [
    dict(id="K-INST-202", section="5. External keys and the string-seed class", lane="545", epistemic="established",
         text="The repeat deficit is not a fingerprint of a filter. The only two pages whose cipher is exactly "
              "reconstructable - 03 under periodic DIVINITY and 14 under periodic FIRFUMFERENFE, both reproducing rune "
              "for rune with no repair, redraw or skip - carry 4 doubles in 343 pairs, retention 0.338 against 1/29, "
              "while the body carries 0.202, and the two rates are indistinguishable (exact one-sided p = 0.311). Page "
              "14 alone sits at retention 0.216, which is the body's 0.1965 to two significant figures on a page no "
              "mechanism could have touched.",
         detail="Why the number is smaller than the map believed: a doublet in an additive ciphertext happens exactly "
                "when the plaintext's adjacent difference equals minus the keystream's, so the rate is the product of two "
                "difference distributions and equals 1/29 only when the plaintext's is uniform. This book's is not - it "
                "is transliterated prose with TH/NG/EO collapsed and no spaces in the stream - and a periodic key's is "
                "not either, so the product lands a factor of two to five below 1/29 with nothing filtering anything. "
                "The map has measured every deficit against 1/29 for three days, which is the same defect K-INST-142 and "
                "K-INST-178 each caught once at other statistics: the null was chosen for convenience and the corpus was "
                "then compared to it. What survives is weaker than the mechanism premise but is still a real constraint - "
                "an iid keystream predicts 3.44-3.49 % against the body's 0.698 %, so a stream whose adjacent differences "
                "are uniform is inconsistent with the ciphertext unless a filter is invoked. Bounded by n = 4 control "
                "events: the control rate's exact interval is 0.32-2.98 %, which contains the body, so this says the "
                "deficit is not diagnostic, not that no filter exists.",
         evidence=["analysis/lane_544_solved_doublets.json", "analysis/lane_545_doublet_fingerprint.json",
                   "analysis/lane_544_solved_doublets.py", "analysis/lane_545_doublet_fingerprint.py"],
         exp="EXP-545-DOUBLET-FINGERPRINT"),
    dict(id="K-INST-203", section="5. External keys and the string-seed class", lane="545", epistemic="bounded",
         text="Without a filter, the ciphertext's own doublet count excludes every iid keystream family before any "
              "decode: uniform, mt19937, glibc, py27 and java all predict 3.44-3.49 % doubles against the body's "
              "0.698 %, about five sigma apart. A keystream can reach 0.698 % only if its adjacent differences are "
              "concentrated on values the text's differences avoid - which is what the two real periodic-key pages "
              "demonstrate at 0.75 % and 1.44 %.",
         detail="This is a prior on shape, not a key search, and it is cheap: compute the candidate stream's adjacent "
                "difference distribution and check the product against 0.698 %. It ranks periodic, run-hold, counter and "
                "locally-smooth streams above every iid generator, which is the opposite of the order the last three "
                "days of grid work assumed. It is bounded because a repeat filter, if one exists, would let an iid "
                "stream pass - so the row's status is 'excluded given no filter', and the way to close it is to settle "
                "the mechanism question directly rather than to run more seeds.",
         evidence=["analysis/lane_545_doublet_fingerprint.json"],
         exp="EXP-545-DOUBLET-FINGERPRINT", supersedes=None),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                              "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                              "--lane", str(e["lane"])], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        if c.get("supersedes"):
            cmd += ["--supersedes", c["supersedes"]]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    subprocess.run(LED + ["check"], check=True)


if __name__ == "__main__":
    main()
