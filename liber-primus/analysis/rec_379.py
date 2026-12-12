"""Record the cost of a page boundary inside the screened window."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-412-STRADDLE", lane="412",
         question="What does a real page boundary inside the screened window cost, and does a max-over-windows screen "
                  "recover it?",
         method="K-COR-71 established that the master transcription's page marks are not the book's pages, so a block of "
                "about 250 runes contains one or two real page boundaries and one may fall inside the fifty runes pscreen "
                "scores. Plant a six-rune key in book English and continue the ciphertext under a second key at runes 25, 40 "
                "and 90, which is what a straddling block looks like, then compare pscreen's two-window sum against a variant "
                "that takes the best single window over the whole block, against 60 000 random keys "
                "(analysis/lane_412_straddle.py).",
         result="A boundary inside the screened fifty runes halves the margin and nothing in the screen fixes it. Clean: "
                "pscreen z 7.5, max-window 16.1. Break at 25: 4.8 and 4.4. Break at 40: 8.5 and 4.2. Break at 90: 12.1 and "
                "19.0. So a boundary past the screened region costs nothing, a boundary inside it drops pscreen to z 4.8 to "
                "8.5 - an implied pool of thousands, against a keep of 4 000 - and the max-over-windows variant is no better "
                "there because its null rises with the number of windows it may pick from. With a boundary every ~180 runes "
                "and fifty runes screened, roughly a quarter of the unsolved blocks are exposed.",
         verdict="pass", artifact="analysis/lane_412_straddle.py"),
]

CLAIMS = [
    dict(id="K-INST-45", section="5. Instruments and their limits", lane="412", epistemic="bounded",
         text="A page boundary inside the fifty runes a screen scores halves its margin - z 4.8 to 8.5 where the same key "
              "cleanly gives 7.5 to 16 - and because the master's blocks are not the book's pages, roughly a quarter of the "
              "unsolved blocks are exposed this way.",
         detail="Planted six-rune keys with a second key taking over at runes 25, 40 and 90: pscreen z 4.8, 8.5 and 12.1 "
                "against 7.5 for the clean page; the max-over-windows variant reads 16.1 clean but 4.4 and 4.2 when the "
                "boundary splits its windows, since its null rises with the number of windows it may choose from. Nothing in "
                "the screen recovers a boundary it cannot see, so the fix is to sweep page-aligned units rather than the "
                "master's blocks - which needs the alignment K-COR-71 describes, not a better score. The running campaign "
                "therefore covers every block whose opening lies inside one page, and may miss the others; its results are "
                "sound where it succeeds and silent where it fails, which is the same asymmetry K-INST-40 describes for "
                "interrupters.",
         evidence=["analysis/lane_412_straddle.json"], exp="EXP-412-STRADDLE"),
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
