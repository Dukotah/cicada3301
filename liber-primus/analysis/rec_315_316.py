"""Record lanes 315-316: the build window re-scanned, with the screen's power measured first."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-315-WINDOW", lane="315",
         question="Can the tight part of the build window be re-scanned with the two-draw decoder, and does a rigid prefix "
                  "screen have the power to make that scan meaningful?",
         method="For the eight authenticated author timestamps, every second within five thousand either way, as MT19937 and "
                "drand48, screened on the first sixty runes of the block's first page by a rigid decode and then put through "
                "the two-draw dynamic program at the single start offset the book's own pages use "
                "(analysis/lane_315_window.py).",
         result="The scan itself is clean but its screen is not: the control seed that made the control ciphertext ranks 3 643rd "
                "of 10 001 under this screen, so a top-100 cut would have discarded the right answer and the negative would "
                "have been hollow. Recorded because the failure is instructive - a screen has to be shown keeping its own "
                "answer before the sweep behind it means anything - and superseded by lane 316's screen.",
         verdict="inconclusive", artifact="analysis/lane_315_window.py"),
    dict(id="EXP-316-WINDOW-PIECEWISE", lane="316",
         question="Does a repair-tolerant screen give the window sweep real power, and does that sweep find anything?",
         method="Screen: cut the page into twenty-five-rune windows, score each under the best of four constant stream shifts, "
                "sum - a window that begins after a repair realigns itself at the next boundary. Power check on the ciphertext "
                "the control seed actually made, then 8 timestamps x 10 001 seconds x 2 families, top 300 per tag through the "
                "two-draw dynamic program, hits judged by adjacency (analysis/lane_316_window_screen.py).",
         result="The screen has power: on its own ciphertext it ranks the true seed 161st of 10 001 with a gap of -1.71 to the "
                "top, inside the 300 kept, and the dynamic program then recovers that page at 0.901 overlap. The sweep finds "
                "nothing: 160 016 seeds screened, 4 800 candidates decoded, best -3.8879 with zero adjacent dictionary words "
                "against about -2.70 for a real decode. A first version of this control screened page 2 with the control "
                "window instead of the control's own text and reported rank 4 957; a seed can only be found on the text it "
                "made, and that mistake is why the number had to be recomputed.",
         verdict="negative", artifact="analysis/lane_316_window_screen.py"),
]

CLAIMS = [
    dict(id="K-COR-62", section="cipher mechanism", lane="316", epistemic="bounded",
         text="The tight part of the build window - every second within five thousand of the eight authenticated author "
              "timestamps, as MT19937 and as drand48 - decrypts no page even with the repair modelled as a second draw, and "
              "this time the screen is shown to have the power to say so.",
         detail="160 016 seeds screened by a repair-tolerant window screen, the best 300 per timestamp decoded by the two-draw "
                "dynamic program, 4 800 decodes in all: the best score is -3.8879 and no candidate carries an adjacent pair of "
                "dictionary words, where a genuine decode scores about -2.70 and the koan page produces five such pairs. The "
                "power is measured, not assumed: the same screen puts the seed that made the control ciphertext 161st of "
                "10 001 (gap -1.71 to the top, inside the retained 300), and the dynamic program then recovers that page at "
                "0.901 overlap (EXP-316-WINDOW-PIECEWISE). Bounded: ten thousand seconds per timestamp, two families, one page "
                "as the screen - the rest of the clock space and the SHA-256 family remain, and K-OPEN-18 keeps them open.",
         evidence=["analysis/lane_316_window_screen.py", "analysis/lane_316_window_screen.json",
                   "analysis/lane_315_window.json"], exp="EXP-316-WINDOW-PIECEWISE"),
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
