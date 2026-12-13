"""Record lane 495: the bare-F rule pinned against its rival."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-490-F-RULE", lane="495",
         question="The F-aware walk can express two rival rules at the same cost - write the F bare and stand still, "
                  "or write the F bare and turn the key - and they differ on every rune after the first bare F.  Which "
                  "does the book use?",
         method="Both rules through the same exact Viterbi on both solved pages with their true keys, same prior, same "
                "double-step and ordinary-step options; overlap with the rig's plaintext and the likelihood compared, "
                "with the count of bare F's written as the tell.",
         result="Standing still wins on both pages, by a wide margin.  On 03.jpg the standing walk reads 0.9951 with "
                "eight bare F's and one double step, against 0.9438 for the turning walk, which writes no bare F at all "
                "and compensates with thirty-three double steps; likelihood -4344.98 against -4523.88.  On 14.jpg "
                "0.9970 against 0.9734, -3366.02 against -3417.61, with two bare F's against none and eleven doubles.",
         verdict="pass", artifact="analysis/lane_495_frule.json"),
]

CLAIMS = [
    dict(id="K-INST-108", section="3. Instruments and their limits", lane="495", epistemic="established",
         text="The bare-F rule is pinned against its rival: on both solved pages a ciphertext F read as a written F with "
              "no key step reads 0.9951 and 0.9970 of the plaintext at likelihood -4344.98 and -3366.02, while reading "
              "it as a written F that does turn the key gives 0.9438 and 0.9734 at -4523.88 and -3417.61, writing no "
              "bare F at all and compensating with thirty-three and eleven double steps.  So an interrupter consumes no "
              "key step, and the double-step channel is not a substitute for it.",
         detail="K-COR-76 said this from reading nine positions by hand; this says it from two likelihoods and two "
                "overlaps, and it excludes the only rival formulation a decoder of this kind can hold.  It also removes a "
                "standing ambiguity in the instrument: a walk that turns at the F can imitate the right rule by "
                "accumulating doubles, which is exactly what happened in K-INST-95 before the F option existed, so any "
                "step profile read off this decoder now depends on the rule being the right one - and it is.",
         evidence=["analysis/lane_495_frule.json", "analysis/lane_495_frule.py"],
         exp="EXP-490-F-RULE"),
]


def main():
    have = ids()
    for e in EXPS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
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
    subprocess.run(LED + ["attach", "--id", "K-COR-76", "--evidence",
                          "analysis/lane_495_frule.json"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
