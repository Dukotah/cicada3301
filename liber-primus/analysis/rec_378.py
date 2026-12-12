"""Record the exclusion of two- and three-word thematic keys, and the campaign's change of instrument."""
import json
import os
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

RESULT_408 = ("Running at 46 000 to 115 000 keys a second per process and resuming correctly from a state file. The six-rune "
              "sweep on the rig's rigid screen was stopped once K-INST-39 and K-INST-40 showed its screen cannot see a page "
              "whose first interrupter falls in the opening, and the seven pages it had finished were audited as noise "
              "(K-INST-44). Eight queue shards now walk the fifty-two unsolved blocks round-robin, each running this lane "
              "page after page so no core idles between pages; the estimated cost is two and a half hours a page and some "
              "twenty hours for the corpus, which is the price of a screen that sees the pages it is sweeping.")


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-410-WORDPAIRS", lane="410",
         question="Is the key two or three of the book's own thematic words joined, which no earlier family covered?",
         method="The forty-one thematic words the repo collected give every ordered pair and triple whose joined length is 8 "
                "to 40 runes - 70 362 unique keys in 33 length classes - scored in both signs on all fifty-six unsolved blocks "
                "with pscreen's two-window screen on the book-register mixture. The matched null permutes each key's runes, "
                "keeping lengths and count, and the whole sweep is run twice so the comparison is like for like "
                "(analysis/lane_410_wordpairs.py).",
         result="Excluded, and the null comes out ahead. Real family: best block score -40.15 (page 32, key "
                "PILGRIMAGEJOURNEYLIBERPRIMUS), median -42.46. Permuted null: best -38.07, median -41.09. Both sweeps hold "
                "70 362 keys of the same lengths over the same fifty-six blocks, so phrase structure buys nothing here - the "
                "real keys score slightly worse than the same runes shuffled. With K-COR-47 (single words) and K-EX-32 (every "
                "substring of the cleartext) this closes the book's own vocabulary in all three forms: one word, adjacent "
                "phrase, and non-adjacent combination.",
         verdict="negative", artifact="analysis/lane_410_wordpairs.py"),
]

CLAIMS = [
    dict(id="K-EX-34", section="4. What the cipher is not", lane="410", epistemic="established",
         text="A key made by joining two or three of the book's own thematic words is excluded: 70 362 such keys score at "
              "best -40.15 over the fifty-six unsolved blocks where the same runes permuted reach -38.07.",
         detail="Forty-one thematic words, every ordered pair and triple of joined length 8 to 40 runes, both signs, "
                "pscreen's two-window screen on the book-register mixture, all fifty-six unsolved blocks. Real: max -40.15 "
                "(PILGRIMAGEJOURNEYLIBERPRIMUS on page 32), median -42.46. Matched null - each key's runes permuted, same "
                "lengths and count, same blocks: max -38.07, median -41.09. The null is the better of the two, so the phrase "
                "structure contributes nothing and the family is out. The two keys the book does state are one word "
                "(DIVINITY) and a phrase of the page's own title (FIRFUMFERENFE), and neither form works on the unsolved "
                "pages.",
         evidence=["analysis/lane_410_wordpairs.json", "analysis/lane_410_wordpairs_null.json"], exp="EXP-410-WORDPAIRS"),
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
    rows = [json.loads(ln) for ln in open(LEDGER, encoding="utf-8")]
    for r in rows:
        if r.get("id") == "EXP-408-PSCREENS":
            r["result"] = RESULT_408
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
