"""Record the restart climb: exact at six, and useless above it because its floor rises with the key length."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-437-CLIMB", lane="437",
         question="Can a thousand-restart coordinate ascent on the modern screen reproduce the exhaustive sweep at six "
                  "runes, and does it then reach key lengths the exhaustive space cannot?",
         method="The climb maximises the sweep's own statistic - four twenty-five-rune windows, each taking its best phase, "
                "on the book-register mixture - by coordinate ascent over the key's symbols, vectorised over a thousand "
                "restarts so that each position costs one compiled call of twenty-nine thousand keys.  It is validated "
                "against the exhaustive maximum on every finished block, and its overfitting floor at each length is "
                "measured against a rune-shuffled copy of the same page, which keeps the runes and destroys every "
                "structure a key could read (analysis/lane_437_climb.py).",
         result="Exact at six and unusable above it.  On the plant the climb returns BDCOWJ at -14.047, the planted key "
                "rotated, and on four blocks it reproduces the exhaustive maximum to the digit: -19.315, -19.392, -19.304, "
                "-19.874, found in about a second against the sweep's eight minutes.  But its floor rises steeply with the "
                "key length - the same pages give -17.59 to -18.33 at eight runes and -15.38 to -17.51 at ten - and the "
                "excess over a shuffled control is +1.36, -0.74, -0.25, +0.69 at ten runes, i.e. scatter of more than a "
                "unit around zero, against +0.43, +0.09, -0.15, -0.29 at six.  Since a genuine key reads at -12 to -14, "
                "the overfit floor closes on it as the length grows, and no page can be decided above six by climbing.",
         verdict="negative", artifact="analysis/lane_437_climb.json"),
]

CLAIMS = [
    dict(id="K-INST-62", section="3. Instruments", lane="437", epistemic="established",
         text="A thousand-restart coordinate ascent on the sweep's statistic reproduces the exhaustive 29^6 maximum to the "
              "digit on every block tried (-19.315, -19.392, -19.304, -19.874) in about a second, and its overfitting floor "
              "then rises with key length - -17.6 to -18.3 at eight runes and -15.4 to -17.5 at ten - so above six runes "
              "its excess over a shuffled control is scatter of more than a unit and nothing can be decided.",
         detail="Validation: plant key recovered as BDCOWJ at -14.047 (the planted stream rotated); four blocks matched "
                "key-for-key against the exhaustive sweep.  Floor and control, same statistic, rune-shuffled copy of the "
                "page as the control: six runes -19.3 with excess +0.43, +0.09, -0.15, -0.29; eight runes -17.59 to "
                "-18.33 with excess +0.36, -0.17, -0.04, +0.49; ten runes -15.38 to -17.51 with excess +1.36, -0.74, "
                "-0.25, +0.69.  Consequence for the map: the restriction of the sweep to six runes is not only a matter of "
                "compute - a climbing search at seven and above would drown in its own partial fits, exactly the effect "
                "K-COR-57 found with the older decoder, and for the same reason: longer keys buy more freedom to fit part "
                "of a page.",
         evidence=["analysis/lane_437_climb.json", "analysis/lane_437_climb.py"], exp="EXP-437-CLIMB"),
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
