"""Record lanes 508-510: what the solved pages say about drops, the doublet discontinuity, and determinism that buys nothing."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-507-ALIGN-SOLVED", lane="508",
         question="Every instrument here fits the mechanism - a drop prior of 3.4 per cent, an interrupter prior of 1.8. "
                  "On 03.jpg and 14.jpg the key is printed and the plaintext is known, so the alignment is a fact, not a "
                  "hypothesis.  How many dropped key runes does the truth actually need, and what predicts them?",
         method="The same three-way Viterbi used everywhere in this map, run on the two solved pages with their printed "
                "keys, returning the phase and the step kind of every position; the dropped key runes read out of the walk, "
                "the ciphertext's own repeats at those positions checked, and the same quantities computed on five shuffles "
                "of each block under the same key as the control.",
         result="The truth needs almost no drops.  03.jpg: 394 runes, 382 single turns, 8 bare F's, one double step - while "
                "five shuffles of the same block under the same key need 62, 58, 53, 50 and 47.  14.jpg: 319 runes, 314 "
                "turns, 2 bare F's, zero doubles against 47, 34, 34, 45 and 38 for its shuffles.  The bare F count equals "
                "the plaintext F count exactly on both pages (8 = 8 and 2 = 2).  Neither key has adjacent equal runes, and "
                "the ciphertext does not repeat at the one double step.",
         verdict="pass", artifact="analysis/lane_508_skip_rule.json"),

    dict(id="EXP-508-DOUBLETS", lane="509",
         question="K-STAT-23 established that the unsolved blocks hold 86 doubled runes where 445 are expected, and K-INST-88 "
                  "read that as about 3.4 per cent of runes being dropped.  Do the pages whose plaintext we can read show the "
                  "same deficiency, or is the corpus structurally different from them?",
         method="Adjacent equal runes counted in the ciphertext of every block of the master corpus, split into the two "
                "solved pages, the twelve cleartext blocks, and the fifty-six unsolved blocks, each compared with 1/29 of "
                "its pair count, which is what a uniform stream gives.",
         result="The suppression is the corpus's alone.  The solved pages hold 11 doubles in 355 pairs - 3.10 per cent "
                "against a uniform 3.45, z = -0.36, entirely normal; the cleartext blocks 62 in 2521, 2.46 per cent, z = "
                "-2.72; the unsolved blocks 88 in 12 985, 0.678 per cent, z = -17.3.  A twelve-thousand-rune difference in "
                "behaviour, on the same alphabet and the same book.",
         verdict="pass", artifact="analysis/lane_509_doublets.json"),

    dict(id="EXP-509-DETERMINISTIC", lane="510",
         question="On a short block the dynamic program's freedom is what lets a shuffle score above a real block "
                  "(K-INST-128).  If the drop machinery is model slack rather than mechanism (EXP-507), a decode that is a "
                  "plain function of the key - no alignment freedom at all - should let the corpus separate from its own "
                  "shuffles.",
         method="Two deterministic decoders applied to all unsolved blocks under their best twelve-rune keys: dropfree "
                "(one key advance a rune, bare F written as F and not turning the key) and gated (the same, except that an "
                "output rune equal to its predecessor forces one skipped key rune - the repair a no-repeat encipherer would "
                "make).  Five shuffles of each block, decoded the same way, as the null.",
         result="Nothing separates.  Dropfree gives -0.2437 to +0.0599 over the block's own shuffle, median -0.0483; gated "
                "-0.3373 to +0.0869, median -0.0345.  The gated rule fires on 3.05 per cent of real runes and 3.08 per cent "
                "of shuffled ones, so its firing rate is not a signature either - and at the best known keys the corpus "
                "still sits below its own shuffles, with or without the freedom.",
         verdict="negative", artifact="analysis/lane_510_gated.json"),
]

CLAIMS = [
    dict(id="K-INST-129", section="3. Instruments and their limits", lane="508", epistemic="established",
         text="The drop machinery is model slack, not mechanism: read with their printed keys, 03.jpg needs one dropped key "
              "rune in 394 positions and 14.jpg none in 319, where five shuffles of each block under the same key need 47 to "
              "62 and 34 to 47.  The bare F rule is exact on both pages - every plaintext F written as a bare ciphertext F, "
              "8 of 8 and 2 of 2 - so the interrupters are mechanism and the drops are not.",
         detail="This changes what every negative in this map is a statement about.  The instrument carries a 3.4 per cent "
                "drop prior because a wrong key needs one; on the pages where the key is known the prior is never used.  A "
                "negative obtained with it is therefore a negative about a superset of the truth, which is sound in the "
                "direction that matters - the true key is inside the search space - but it also means the freedom is "
                "buying the search nothing on real pages while costing it discrimination on short blocks, which is why the "
                "next lane removed the freedom and asked again.",
         evidence=["analysis/lane_508_skip_rule.json", "analysis/lane_508_skip_rule.py"],
         exp="EXP-507-ALIGN-SOLVED"),

    dict(id="K-INST-130", section="3. Instruments and their limits", lane="509", epistemic="established",
         text="The missing doublets belong to the unsolved blocks alone: adjacent equal runes are normal on the two solved "
              "pages (11 of 355 pairs, 3.10 per cent, z -0.36 against uniform) and in the twelve cleartext blocks (62 of "
              "2521, 2.46 per cent, z -2.72), and rare in the fifty-six unsolved blocks (88 of 12 985, 0.678 per cent, z "
              "-17.3).  Whatever suppresses repeats is part of what was done to the unsolved pages, not of the book or of "
              "the encipherment the solved pages share.",
         detail="Two readings survive, and they are testable.  If the suppressed runes were deleted from the ciphertext, the "
                "plaintext they carried is destroyed and no decoder can recover it - which would make the corpus "
                "information-destroyed rather than merely hard.  If instead the key stream itself is filtered so that no two "
                "consecutive key runes are equal, then a ciphertext repeat means a plaintext repeat, which at 0.68 per cent "
                "is exactly the rate English doubles would give - and both solved keys are consistent with it, neither "
                "having adjacent equal runes.  The map has been assuming the first, implicitly, in every deletion model it "
                "has built.",
         evidence=["analysis/lane_509_doublets.json", "analysis/lane_509_doublets.py"],
         exp="EXP-508-DOUBLETS"),

    dict(id="K-INST-131", section="3. Instruments and their limits", lane="510", epistemic="established",
         text="Removing the dynamic program's freedom does not make the corpus separate from its own shuffles: a dropfree "
              "decode of every unsolved block under its best twelve-rune key sits -0.2437 to +0.0599 over the block's own "
              "shuffle (median -0.0483) and a gated decode -0.3373 to +0.0869 (median -0.0345), and the gate fires on 3.05 "
              "per cent of real runes against 3.08 per cent of shuffled ones.",
         detail="Recorded because it is the obvious next idea after K-INST-129, and because it fails for a reason worth "
                "keeping: the repair gate is triggered by the *decoded* output repeating, and a random key makes that happen "
                "at 1/29 whatever the ciphertext is, so the gate cannot act as a signature.  What would separate, if the "
                "second reading of K-INST-130 is right, is a decoder that exploits the key stream having no adjacent equal "
                "runes - a constraint on the key, not on the output.",
         evidence=["analysis/lane_510_gated.json", "analysis/lane_510_gated.py"],
         exp="EXP-509-DETERMINISTIC"),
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
