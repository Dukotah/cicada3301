"""Record the extremal scale: a page's best-of-space on a z axis, and why the Gaussian reference is wrong."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-426-EXTREMAL", lane="426",
         question="How far above the noise does a page's best-of-space actually sit, and how far is a real key from it?",
         method="For each block the sweep finished, the four-window score is standardised against its own distribution: "
                "the mean and standard deviation over a hundred thousand random keys of that page, then the pool's "
                "maximum turned into a z.  The same is done for the plant, where the maximum is a genuine key, and the "
                "result is compared with what an extreme-value argument predicts for a maximum over 594 823 321 "
                "independent draws (analysis/lane_426_extremal.py).",
         result="The body's maximum sits at z 10.45 to 11.55, median 11.09, over the seven blocks finished; the plant's "
                "genuine key sits at 23.76.  Both are far from the 5.92 an extreme-value argument predicts for "
                "independent draws, and that prediction is refuted rather than mildly off: a z of eleven is a tail "
                "probability no space of six hundred million independent draws can reach, so the maximum of this space is "
                "not an independent-draw maximum at all.  It is set by correlated windows that happen to look English - "
                "keys that fix two or three runes of a window buy most of that window's score - which is also why the "
                "empirical band is the only usable reference and why a real key stands twelve units clear of it.",
         verdict="pass", artifact="analysis/lane_426_extremal.py"),
]

CLAIMS = [
    dict(id="K-INST-55", section="3. Instruments", lane="426", epistemic="established",
         text="The maximum of the four-window score over 594 823 321 keys sits at 10.45 to 11.55 sd above the score mean "
              "on a body page and at 23.76 on a page that really carries a six-rune key; the Gaussian extreme-value "
              "reference of 5.92 is refuted, so the space's maximum is set by correlated near-English windows, not by "
              "independent draws.",
         detail="Mean and sd over a hundred thousand random keys a page (mean -24.37, sd 0.43 to 0.51), then the pool's "
                "maximum in those units.  Seven body blocks: 11.05, 11.15, 11.13, 10.45, 11.55, 11.09, 10.72.  The "
                "plant, whose maximum is its planted key: 23.76 at the same score that gave -12.164 raw.  A z of eleven "
                "is unreachable for six hundred million independent draws (tail 1e-27), so the maximum is a "
                "structure-driven one - keys that fix part of a window buy most of its score - and the empirical band is "
                "the reference the campaign is judged against.  What it gives the map: a per-page monitor in which any "
                "block climbing clear of 11.6 is a lead, and in which every block finished so far is 12 units below a "
                "real key.",
         evidence=["analysis/lane_426_extremal.json", "analysis/lane_426_extremal.py"], exp="EXP-426-EXTREMAL"),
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
