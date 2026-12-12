"""Record the resynchronising re-test of the phrase family, and the blind recovery of both pages' interrupter counts."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-392-RESYNC", lane="392",
         question="Does the phrase family survive a decoder that may place an interrupter at any transcribed F rune?",
         method="The rigid screen of EXP-384-PHRASEKEYS had to be re-run, because a phrase key on a page carrying "
                "interrupters is scored on a decode that goes wrong at the page's first one (K-COR-81). Stage one: the "
                "same 112 566 substrings, both signs, keep the best 300 per block across all lengths. Stage two: decode "
                "each survivor with a beam of six that may, at any F rune, either consume a key step or stand as a "
                "plaintext F, choosing by cumulative quadgram. The whole procedure is then repeated over rune-permuted "
                "keys, same lengths and same count, as the matched null (analysis/lane_392_resync.py).",
         result="The family stays excluded. Real: block 2 -10.62, block 14 -12.47, block 3 -12.96, block 13 -13.22, then "
                "block 65 at -13.76. Null: -13.76, -13.77, -13.78, -13.85. The four blocks above the null's maximum are "
                "exactly the four known pages - the first 251 runes of 03.jpg, the koan page, 04.jpg's run, and the start "
                "of the koan page - and every unsolved block sits at or below the null. So resynchronisation does not "
                "handicap the family's real keys and does not rescue it on the body.",
         verdict="negative", artifact="analysis/lane_392_resync.py"),
    dict(id="EXP-393-DENSITY", lane="393",
         question="Does the interrupter recovery work on the other periodic-key page, from that page's own transcription, "
                  "and at what density do interrupters occur?",
         method="Run the subset search of EXP-388-INTPAT on the corpus's own rune strings rather than the master text: "
                "every subset of the page's F runes crossed with every rotation of the page's stated key, ranked by rune "
                "quadgram, then scored against the page's published plaintext by word recall "
                "(analysis/lane_393_density.py).",
         result="Yes, and the counts are the documented ones. 14.jpg (319 runes, five F runes, FIRFUMFERENFE) recovers "
                "{49, 58} - two interrupters, which is what K-COR-76 records from reading - and reads A KOAN: DURING A "
                "LESSON THE MASTER EXPLAINED THE I ... I DON'T HAVE A VOICE IN MY HEAD THOUGHT THE STUDENT, recall 0.75 "
                "against 0.64 for the best rigid rotation. 03.jpg recovers {48, 74, 84, 132, 159, 160, 250} - seven, as "
                "K-COR-73 records - with recall 0.82 against 0.18 rigid. Densities: 7/394 = 1.8 % and 2/319 = 0.6 %, so a "
                "page of the body would carry a handful, and a rigid screen is right only up to the first.",
         verdict="pass", artifact="analysis/lane_393_density.py"),
]

CLAIMS = [
    dict(id="K-EX-32", section="4. What the cipher is not", lane="392", epistemic="established",
         text="The book's own phrases are excluded as repeating keys under a resynchronising decoder as well as a rigid "
              "one: with interrupters free at every transcribed F rune, no unsolved block beats the permuted-key null, "
              "and the four blocks that do are the four known pages.",
         detail="Stage one keeps the best 300 keys per block of the 112 566-substring family, both signs; stage two "
                "decodes each with a six-wide beam that may spend or not spend a key step at any F rune, by cumulative "
                "quadgram. Real scores by block: 2 -10.62, 14 -12.47, 3 -12.96, 13 -13.22, 65 -13.76, and the rest lower; "
                "the rune-permuted null of the same size reaches -13.76. Blocks 2, 3, 13 and 14 are 03.jpg's first 251 "
                "runes, 03.jpg's tail with 04.jpg, the koan page's opening and the koan page. This supersedes K-EX-31's "
                "scope, which was measured rigid: the exclusion is not an artefact of the phase fault.",
         evidence=["analysis/lane_392_resync.py"], exp="EXP-392-RESYNC", supersedes="K-EX-31"),
    dict(id="K-COR-83", section="3. Structural conclusions about the mechanism", lane="393", epistemic="established",
         text="Interrupters are recoverable blind from a page's own runes on both periodic-key pages, and the recovered "
              "counts are the ones reading gives: seven on 03.jpg (1.8 % of runes) and two on 14.jpg (0.6 %).",
         detail="Subset search over each page's F runes crossed with every rotation of its stated key, ranked by rune "
                "quadgram: 03.jpg returns {48, 74, 84, 132, 159, 160, 250} and 14.jpg {49, 58}, against the counts K-COR-73 "
                "and K-COR-76 record independently; word recall against the published plaintext is 0.82 against 0.18 "
                "rigid on 03.jpg and 0.75 against 0.64 on 14.jpg, and 14.jpg comes back whole, A KOAN: DURING A LESSON THE "
                "MASTER EXPLAINED THE I. Two pages at two densities is thin for a body-wide rate, so what is established "
                "here is the recovery and the two counts, not a density for the unsolved pages.",
         evidence=["analysis/lane_393_density.json"], exp="EXP-393-DENSITY"),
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
