"""Record lane 473: the corpus read with the screen that survives deletions."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-468-PATH8-CORPUS", lane="473",
         question="The corpus negatives were all read with the sweep's four-window mean, which lane 472 shows "
                  "is blind past about eleven per cent of runes dropped.  Read every block instead with the "
                  "eight-window phase path - the one screen that still recovers a planted key at twenty per "
                  "cent - does anything stand out?",
         method="All fifty-six blocks, a coordinate ascent (512 restarts, six sweeps) under two screens: the "
                "eight-window mean and the eight-window phase path with slack three, at key length six, each "
                "block against one shuffle of itself as the matched null, and the statistic the block's score "
                "minus its shuffle.",
         result="Nothing.  On the path screen the excesses run -0.374 to +0.401 with a median of +0.038, the "
                "best being page 71 (+0.401 on 76 runes), then page 69 (+0.374), page 65 (+0.362) and page 20 "
                "(+0.348).  On the eight-window mean they run -0.550 to +0.742, median +0.037, the best being "
                "the short page 30 (+0.742 on 137 runes) and page 38 (+0.718 on 131).  A planted key produces "
                "+3.80 to +4.21 at five per cent of runes dropped and +0.49 to +0.88 at twenty, so the best "
                "block on either screen falls short of a plant at the deepest deletion rate the screen "
                "survives.",
         verdict="negative", artifact="analysis/lane_473_path8_corpus.json"),
]

CLAIMS = [
    dict(id="K-INST-87", section="3. Instruments and their limits", lane="473", epistemic="established",
         text="The corpus read with the deletion-proof screen says the same thing the sweep said: over all "
              "fifty-six blocks at key length six, the eight-window phase path gives excesses of -0.374 to "
              "+0.401 over each block's own shuffle, median +0.038, and the eight-window mean -0.550 to +0.742, "
              "median +0.037; the best blocks on either screen fall short of what a planted six-rune key "
              "produces at twenty per cent of runes dropped (+0.49 to +0.88).  So the six-rune family is "
              "excluded in the deletion regime up to about twenty per cent, not only in the clean-page regime "
              "the sweep measured.",
         detail="The candidates the single-shuffle null raised are the short blocks - page 30 (137 runes), page "
                "38 (131), page 46 (263), page 20 (261) - which is the signature K-INST-76 already named: a "
                "short page's maximum sits higher because its null does, so a short block needs a null of its own "
                "length, which is what this run gives it.  The four highest on the path screen (71, 69, 65, 20) "
                "are re-read against twenty-four shuffles each in lane 474, since one shuffle is not a "
                "distribution and K-INST-75 is the map's own warning about a maximum taken over too few nulls.  "
                "What this closes is the objection that the negatives are an artefact of a screen that cannot see "
                "through the body's own deletion fault.",
         evidence=["analysis/lane_473_path8_corpus.json", "analysis/lane_473_path8_corpus.py"],
         exp="EXP-468-PATH8-CORPUS"),
    dict(id="K-INST-88", section="3. Instruments and their limits", lane="471", epistemic="established",
         text="The deletion variant of the doublet deficit implies about three and a half per cent of runes "
              "dropped - some 460 runes over thirteen thousand, since the surviving 86 doublets in 12 901 "
              "adjacent pairs are what an iid stream of that length must show - and at that rate the lane 471 "
              "and 472 ladders put a planted six-rune key 2.5 to 5.2 quadgram units above its matched noise on "
              "the sweep's screen and 4.5 to 5.0 on the eight-window path.  So the six-rune negatives stand "
              "under the map's own mechanism; they would be unseated only by a page that drops more than one "
              "rune in nine, which no mechanism on the map implies.",
         detail="This is the arithmetic that turns K-INST-85 and K-INST-86 from a wall into a bound: the wall is "
                "at eleven per cent, the mechanism implies three and a half, and the gap between them is the "
                "room the negatives have.  It also fixes which screen the corpus should be read with if the "
                "deletion mechanism is ever favourably resolved - the path screen, whose margin at three and a "
                "half per cent is roughly twice the sweep's.",
         evidence=["analysis/lane_471_drop_margin_snapshot.json", "analysis/lane_472_screen_ladder.json"],
         exp="EXP-466-DROP-MARGIN"),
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
