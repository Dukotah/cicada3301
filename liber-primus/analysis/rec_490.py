"""Record the decode gate: it exists, it is in AGENTS.md, and its self-test separates truth from chance."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-532-DECODE-GATE", lane="527",
         question="Can the page screen and the plant-power check be turned into one gate, and does that gate pass a "
                  "known-true decode while failing wrong keys on the same page?",
         method="analysis/gate_decode.py: decode with the masked repair Viterbi, count twelve-rune windows passing the "
                "0.62-power recognizer at threshold 1.786 (1% per-window FPR), and require a length-matched plant to "
                "come back through the same pipeline at recovery 0.99 or better.  Self-test: 03.jpg with its own key "
                "DIVINITY, then forty random twelve-rune keys on the same page.",
         result="03.jpg with its true key reads 42 of 383 windows = 11.0% and passes, with plant power true.  Forty "
                "random keys read 0.0% each - worst case 0.000 - so 0 of 40 pass.  The gate separates a known-true "
                "decode from chance on the same page by a factor of eleven in rate and forty in count.",
         verdict="pass", artifact="analysis/gate_decode.py"),
]

CLAIMS = [
    dict(id="K-INST-159", section="3. Instruments and their limits", lane="527", epistemic="established",
         text="A decode gate now exists and is referenced from AGENTS.md: a claimed decode must pass a page-level screen "
              "(twelve-rune windows passing the 0.62-power recognizer at a 1% per-window false-positive rate, threshold "
              "1.786) and its page must carry a plant that the same pipeline recovers at 0.99 or better, or the page is "
              "not read at all.  Its self-test separates: 03.jpg's own key reads 42 of 383 windows = 11.0% and passes, "
              "forty random keys on the same page read 0.0% each and none passes.",
         detail="The two halves are the two ways this campaign has produced false confidence.  The screen half is the "
                "calibrated one: genuine plaintext pages read 4.4-12.4% here (K-INST-154) and a wrong key on a page known "
                "to be English reads 0% (K-INST-155), so 3% is a floor rather than a target.  The power half is the one "
                "that has to be enforced mechanically, because a negative from an instrument without power is the "
                "failure that closed and then re-opened the glibc family (keyskip, power 0.000).  Written as a script "
                "rather than as advice because advice in this repository has already been outrun by the machine layer "
                "once (the stopped eight-window sweep, K-INST-126).",
         evidence=["analysis/gate_decode.py", "AGENTS.md"],
         exp="EXP-532-DECODE-GATE"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
