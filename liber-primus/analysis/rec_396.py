"""Record the joins test: the phrase families excluded rigidly, re-tried on the fault-tolerant screen."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-436-JOINS", lane="435",
         question="Two- and three-word joins of the puzzle's vocabulary were excluded with a fixed-phase scorer; do they "
                  "stand any better on the screen that tolerates the body's phase drift?",
         method="A quarter of a million runic keys of eight to twenty runes: every pair and triple of the book's forty-one "
                "thematic words (the family K-EX-34 tried), every pair of the four hundred most frequent corpus words, and "
                "every single word of lane 431's list joined to a thematic one.  Each page's finished blocks are scored by "
                "the four-window fault-tolerant screen, and the bar is the page's own best of all 594 823 321 six-rune keys "
                "(analysis/lane_435_joins.py).",
         result="Nothing rises.  The best join on each of twelve blocks reaches -20.381 to -21.215 while the page's own sweep "
                "maximum is -18.767 to -19.931, so every phrase sits 0.666 to 1.946 units below keys the sweep has already "
                "rejected.  The closest call, NEITHERWELCOME on page 22 at -20.425 against -19.759, is still below the "
                "noise the space produces on that page.  So the drift tolerance that reopened this family closes it: the "
                "exclusions of K-EX-33 (eight to twenty-four runes, rigid) and K-EX-34 (thematic joins, rigid) hold under "
                "the screen the body actually requires.",
         verdict="negative", artifact="analysis/lane_435_joins.json"),
]

CLAIMS = [
    dict(id="K-EX-39", section="4. What the cipher is not", lane="435", epistemic="established",
         text="No two- or three-word join of the puzzle's vocabulary is the repeating key of any block, even with the body's "
              "phase drift allowed: over 224 251 keys of eight to twenty runes on twelve blocks the best join sits 0.67 to "
              "1.95 units below the maximum a full 29^6 sweep reaches on the same page.",
         detail="Population: all pairs and triples of the book's forty-one thematic words, all pairs of the four hundred "
                "most frequent corpus words, and every single word joined to a thematic one - 224 251 distinct runic keys "
                "of lengths eight to twenty.  Screen: the four-window, phase-free, book-register mixture, the same one the "
                "sweep uses; bar: the page's own best of 594 823 321 six-rune keys, so a phrase has to beat keys already "
                "rejected.  Result on twelve blocks: best join -20.381 to -21.215 against maxima -18.767 to -19.931, margin "
                "-0.666 to -1.946.  This closes, under fault tolerance, the two families that K-EX-33 and K-EX-34 had "
                "closed only rigidly; what remains outside the sweep is a key drawn from source material the map cannot "
                "name (K-OPEN-01, K-OPEN-03) and lengths seven and above swept exhaustively.",
         evidence=["analysis/lane_435_joins.json", "analysis/lane_435_joins.py"], exp="EXP-436-JOINS"),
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
