"""Record the report stage that scores a sweep's winner, and what it says of the rigid sweep's finished pages."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-411-REPORT", lane="411",
         question="Can a sweep's winner be turned into a comparable verdict, and what are the rigid sweep's winners worth?",
         method="analysis/lane_411_report.py reads either sweep's state file, decodes the winner over the whole block, "
                "measures dictionary coverage, computes the qforward whole-page margin against 60 random keys of the same "
                "length, and searches the block's F runes for interrupters. Read-only, so it can be run on sweeps still in "
                "flight.",
         result="The stage works and it puts the rigid sweep's candidates where the map needs them. Fourteen blocks reported "
                "(the seven finished by the old sweep, plus its first-page records): every one has coverage 0.000 with zero "
                "dictionary words, and qforward z between 3.3 and 5.6 - the noise band, since a planted six-rune key measures "
                "at least 22.6 (K-INST-37). Searching each winner's F runes for interrupters does not lift any of them above "
                "zero coverage either. So the seven pages the rigid sweep has completed so far contain no candidate, and the "
                "threshold for taking a later one seriously is now stated.",
         verdict="pass", artifact="analysis/lane_411_report.py"),
]

CLAIMS = [
    dict(id="K-INST-44", section="5. Instruments and their limits", lane="411", epistemic="established",
         text="A sweep's output becomes citable through three numbers - dictionary coverage of the whole-block decode, the "
              "qforward margin against random keys of the same length, and the best text after an interrupter search - and by "
              "that standard the rigid sweep's first seven pages hold nothing: coverage 0.000 and qforward z 3.3 to 5.6 where "
              "a real key measures 22.6 or more.",
         detail="Fourteen block records reported, every one at coverage 0.000 with no dictionary words, qforward z 3.32 to "
                "5.56, and no improvement from the interrupter search (the skips found are on pages whose decode reads "
                "nothing either way). The threshold is not arbitrary: K-INST-37 plants real six-rune keys and measures "
                "whole-page z at 22.6 to 44, and K-INST-42's end-to-end chain lands at 22 or above. The stage is "
                "analysis/lane_411_report.py and writes analysis/lane_411_report.json, so a campaign's output can be audited "
                "in one pass and a candidate has to clear a stated bar rather than look like English to a reader.",
         evidence=["analysis/lane_411_report.json"], exp="EXP-411-REPORT"),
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
