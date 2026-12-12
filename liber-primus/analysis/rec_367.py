"""Record that the recovered interrupters do not stand at word starts, which closes the deterministic-resync hope."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-398-INTPOS", lane="398",
         question="Do the interrupters stand at word starts, and could that give a drift correction without a key?",
         method="Lane 388 recovered all seven of 03.jpg's interrupter positions and four of 04.jpg's by search; 14.jpg's "
                "two are known from reading, and the page is located in the master text at offset 2 389 with agreement "
                "1.000. Parse the master's own delimiters to mark every word start, then compare the thirteen recovered "
                "positions with them, per page and pooled, against four thousand random draws of the same count from the "
                "same page (analysis/lane_398_interrupter_words.py).",
         result="No. Word starts are 27.7 %, 25.6 % and 30.4 % of the three pages' runes; the interrupters land on one 3 "
                "of 7, 1 of 4 and 0 of 2 times, pooled 4 of 13 against 3.6 expected, with per-page p 0.30, 0.69 and 1.00. "
                "The 'tends to open a word' hint of K-COR-74 was four positions out of seven and does not survive the full "
                "set. So the drift each interrupter causes cannot be computed from the transcription's word delimiting, and "
                "searching the pattern (K-COR-81) remains the only way to resynchronise a block.",
         verdict="negative", artifact="analysis/lane_398_interrupter_words.py"),
]

CLAIMS = [
    dict(id="K-COR-85", section="3. Structural conclusions about the mechanism", lane="398", epistemic="established",
         text="The interrupters do not stand at word starts: on the three pages whose positions are known, 4 of 13 land on "
              "one where 3.6 are expected, so the drift they cause is not computable from the transcription's own word "
              "structure.",
         detail="Word starts are 27.7 % of 03.jpg's runes, 25.6 % of 04.jpg's and 30.4 % of 14.jpg's; the recovered "
                "interrupters land on one 3 of 7 (p 0.30), 1 of 4 (0.69) and 0 of 2 (1.00), pooled 4 of 13. This closes the "
                "hint K-COR-74 left open from four positions and it closes the practical hope that followed from it - that a "
                "page's word delimiting would let a screen resynchronise without a key. The pattern has to be searched "
                "(K-COR-81), and nothing cheaper is available.",
         evidence=["analysis/lane_398_interrupter_words.json"], exp="EXP-398-INTPOS", supersedes=None),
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
