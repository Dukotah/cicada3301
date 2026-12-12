"""Record lanes 328-334: the Vigenere crib does not reproduce its own pages, and the map said it did."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-328-CRIB-REPRO", lane="328",
         question="Does the stated Vigenere convention actually reproduce the book's own Vigenere pages rune "
                  "for rune, as K-COR-46 asserts?",
         method="Every alignment the sources admit was tested rather than the one that was tried first: each "
                "consecutive page pair and each single page of the master, each translation block alone and both "
                "joined, all thirteen key phases, both signs of the printed shift list, offsets 0-24 into the page "
                "(204 750 trials, lane 328); then digraphs on and off, the literal F written or omitted, and the F "
                "consuming a key step or not (lane 329); then the per-page reading the corpus actually describes - "
                "block 1 on one page and block 2 on the next, each with its own phase (lane 330); and finally the "
                "rune block the corpus prints itself for 14.jpg against the plaintext it prints beside it (lane 333), "
                "plus a free-gap alignment of the two (lane 334).",
         result="Nothing reproduces either page, and the corpus's own printed pair fails like the rest. Against 3.4 "
                "per cent for chance, the best alignment of the master reading reaches 101 of 310 positions (32.6 per "
                "cent, sign -1, phase 6, offset 6) with one block of 91 consecutive matches and single matches "
                "elsewhere; the corpus's own rune block for 14.jpg reaches 79 of 220 (35.9 per cent) at the same "
                "configuration; the per-page reading reaches nothing above 50 per cent on the first page for any phase "
                "pair; and a free-gap alignment climbs to 118 of 220 only by inserting 53 gaps, which is an instrument "
                "that explains nothing. The convention is therefore approximately right - ten times chance - and its "
                "exact reproduction is not established anywhere in this repository, including the artifact that "
                "K-COR-46 cites.",
         verdict="negative", artifact="analysis/lane_328_crib_align.py"),
]

CLAIMS = [
    dict(id="K-AUD-08", section="audit flags", lane="328", epistemic="established",
         text="K-COR-46 says the convention \"reproduces the page rune for rune (EXP-285-VIGENERE-CHECK)\", and the "
              "artifact of that experiment says exact = false with 284 of 310 positions differing and both shift "
              "directions failing. The best reconstruction this map can build reaches 35.9 per cent on the corpus's "
              "own printed pair, so the exact-reproduction clause is unsupported and the claim has been demoted to "
              "bounded.",
         detail="EXP-328-CRIB-REPRO. Five independent sweeps (lanes 328, 329, 330, 333, 334) cover every alignment the "
                "sources admit - page pairs, single pages, block per page, all phases, both signs, digraphs on and off, "
                "the F written or omitted or consuming a key step, offsets 0-24, and the corpus's own rune block for "
                "14.jpg - and none reproduces a page. Chance is 3.4 per cent; the best is 35.9 per cent on the corpus's "
                "own block (79 of 220, sign -1, phase 6, offset 6) and 32.6 per cent on the master (101 of 310) with a "
                "single 91-rune block. What survives, and is worth keeping: the sign (-1) and the key FIRFUMFERENFE with "
                "the corpus's printed shift list put the alignment ten times above chance, and the plaintext the corpus "
                "prints for these pages is consistent with them. What does not survive: 'rune for rune'. Since K-COR-46 "
                "is the map's second confirmation of the F-escape convention (K-COR-38 is the first, from the AN END "
                "page), the F-escape still rests on one page rather than two.",
         evidence=["analysis/lane_328_crib_align.py", "analysis/lane_329_crib_variants.py",
                   "analysis/lane_330_crib_per_page.py", "analysis/lane_333_crib_corpus_runes.py",
                   "analysis/lane_334_crib_alignment.py", "analysis/lane_285_vigenere_check.json"],
         exp="EXP-328-CRIB-REPRO"),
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
    if has("K-COR-46 [bounded]"):
        print("K-COR-46 already demoted")
    else:
        subprocess.run(LED + ["promote", "--id", "K-COR-46", "--to", "bounded", "--reason",
                              "EXP-328-CRIB-REPRO: the exact-reproduction clause does not hold. Five sweeps over every "
                              "alignment the sources admit reach at most 35.9 per cent on the corpus's own printed pair "
                              "for 14.jpg and 32.6 per cent on the master, against 3.4 per cent for chance; the artifact "
                              "K-COR-46 cites reports exact = false with 284 of 310 positions differing. The direction, "
                              "the key and the shift list survive; 'rune for rune' does not, so the F-escape has one "
                              "page of support (K-COR-38) and not two.",
                              "--evidence", "analysis/lane_328_crib_align.py",
                              "--evidence", "analysis/lane_333_crib_corpus_runes.py"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
