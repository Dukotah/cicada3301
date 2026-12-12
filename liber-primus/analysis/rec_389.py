"""Record the window-power test: more windows buy fault tolerance, not power."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-427-WINDOWPOWER", lane="427",
         question="Does reading more windows widen the gap between a real key and the space's noise, i.e. should the sweep "
                  "screen more of each page?",
         method="A three-hundred-rune plant carrying the key OWJBDC with four interrupters and the body's re-draws is "
                "scored at two, four, six, eight and ten windows, each window taking its own phase and each half of the "
                "page scored separately; at every setting the true key's score is read beside the best of eight million "
                "random keys on the same page, so the gap is measured against the noise the setting produces "
                "(analysis/lane_427_windowpower.py).",
         result="No trend, and one clean exception.  The gaps are 1.188 at two windows, 4.722 at four, 3.807 at six, 5.616 "
                "at eight and 4.689 at ten - flat inside the scatter of a single eight-million-key maximum, with one "
                "clear lesson at the bottom: with only two windows a random key can fit half a window and reach within "
                "1.2 units of a real one, which is the partial-fit mechanism K-INST-55 identified, and four windows "
                "already removes it.  So the window count is a fault-tolerance setting (K-INST-54), not a power setting, "
                "and the four-window sweep's negative is not weakened by how much of the page it reads.",
         verdict="negative", artifact="analysis/lane_427_windowpower.json"),
]

CLAIMS = [
    dict(id="K-INST-56", section="3. Instruments", lane="427", epistemic="established",
         text="Window count is a fault-tolerance setting, not a power setting: the gap between a real key and the best of "
              "eight million random keys is flat from four windows up (4.7, 3.8, 5.6, 4.7 at four, six, eight and ten), "
              "and only collapses at two windows where a random key can fit half a window.",
         detail="Three-hundred-rune plant, key OWJBDC, four interrupters, re-draws: true key -14.777, -14.047, -14.411, "
                "-13.297, -14.263 at two, four, six, eight and ten windows against random maxima -15.965, -18.769, "
                "-18.218, -18.913, -18.952.  The two-window gap of 1.188 is the partial-fit effect K-INST-55 described, "
                "and four windows is where it stops.  What this settles for the map: a finer screen is not a stronger "
                "screen - the reason to run eight windows (K-INST-54) is dropped runes, and no amount of extra reading "
                "would help against an additive key that carries no fault.",
         evidence=["analysis/lane_427_windowpower.json", "analysis/lane_427_windowpower.py"], exp="EXP-427-WINDOWPOWER"),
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
