"""Record lane 457: mixed feedback is empty except for one short page, which opens a question of its own."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-452-MIXED-FEEDBACK", lane="457",
         question="Does any block chain from both its own ciphertext and its own plaintext - the one recurrence family "
                  "that neither the ciphertext-only filters (K-INST-73) nor the plaintext autokey (K-COR-51) cover?",
         method="Two families were enumerated and decoded sequentially, since p_i needs p_{i-1}: "
                "c_i = p_i + a c_{i-1} + d p_{i-1} + b over (a, d, b), and "
                "c_i = p_i + a c_{i-1} + a2 c_{i-2} + d p_{i-1} over (a, a2, d) - 48 778 candidates per block, "
                "scored with the rune quadgram table.  Power: a passage chained with a=1, d=1.  Control: five "
                "length-matched shuffles for each of the short pages and six 200-240-rune shuffles.  The raw "
                "ciphertext of the same pages was scored against its own shuffles as well, to see whether plaintext "
                "is showing through.",
         result="Empty except for one page.  The plant comes back with the true filter (1, 0, 1, 0) on top at "
                "z = -19.42 and coverage 0.125 against a true reading of 0.123.  The corpus's median block is -24.39 "
                "and four of the five short pages sit within 0.01-0.4 of their own five-shuffle nulls.  The "
                "exception is page 65, whose 66 runes give -22.68 against nulls at -23.20, -23.26, -23.24, -23.02 and "
                "-23.13 (mean -23.17, sd 0.09): a 0.49-unit edge, one tenth of the plant's 4.6, with lexicon "
                "coverage 0.0.  The page's raw ciphertext is at its shuffle level (-25.16 against -25.26), so the "
                "edge is not readable plaintext showing through, and page 67 shows a smaller version of the same "
                "thing in the raw scale (-25.11 against -25.51).  The first run of this lane omitted the plaintext "
                "term at position one, and the plant, not the corpus, exposed it.",
         verdict="negative", artifact="analysis/lane_457_mixed_feedback.json"),
]

CLAIMS = [
    dict(id="K-INST-74", section="3. Instruments and their limits", lane="457", epistemic="established",
         text="No unsolved block is a mixed recurrence of its own ciphertext and plaintext of order two or less: over "
              "48 778 filters per block the corpus's median decode is at -24.39 where its shuffles sit and only page "
              "65 stands above its own nulls, by 0.49 units - a tenth of the 4.6-unit margin a planted chain gives - "
              "with no words in the decode.",
         detail="With K-INST-73 (ciphertext feedback, orders one to three) and K-COR-51 (plaintext feedback at lag "
                "one to thirty) this closes the linear-feedback corner of the construction space: no linear "
                "recurrence over the two preceding ciphertext runes, the two preceding plaintext runes, or a mix of "
                "the two, with any constant, reproduces a block.  What is left open by name is page 65 (K-OPEN-22) "
                "and any filter of order three or more.",
         evidence=["analysis/lane_457_mixed_feedback.json"], exp="EXP-452-MIXED-FEEDBACK"),
    dict(id="K-OPEN-22", section="5. Open", lane="457", epistemic="open",
         text="What makes 66 runes of page 65 stand 0.49 units above every one of its five shuffles under the "
              "mixed-recurrence search, when the same page's raw ciphertext sits exactly at its shuffle level and no "
              "filter produces a word?",
         detail="The edge is five standard deviations of the null's own spread, so it is not noise in the usual "
                "sense; it is also a tenth of the margin a planted chain gives, so it is not a decode.  Candidates: a "
                "short repeated sequence inside a hint page, an artefact of the maximisation over 48 778 filters "
                "being sharper on 66 runes than on 240, or the shadow of the page's own two-digit code structure "
                "(K-OPEN-07).  Page 67 shows a smaller version of the same effect on the raw scale.  A decisive test "
                "would score these pages with an instrument that does not maximise over filters at all.",
         evidence=["analysis/lane_457_mixed_feedback.json"], exp="EXP-452-MIXED-FEEDBACK"),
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
