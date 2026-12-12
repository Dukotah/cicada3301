"""Record the cheap gate probe for lane 340: the six-rune screen is powered, and by how much."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-341-SIXGATE", lane="341",
         question="Does the screen lane 340 is sweeping with actually keep a six-rune key at the rank the sweep keeps, "
                  "or is the corpus half heading for a negative without power?",
         method="Answered in a minute instead of half an hour: a page of the corpus's own length was generated from a "
                "known six-rune key, the true key's screen score was computed, and six million random keys were scored "
                "with the same code to see how many beat it, which projects a rank in the full space "
                "(analysis/probe_340_power.py).",
         result="Powered with margin. The true key scores -8.4554 where six million random keys average -14.6959 with "
                "sd 0.8120 and a maximum of -9.6440, so nothing beat it and the margin over the best of six million is "
                "1.1887, about 1.5 standard deviations of the random distribution. The rule-of-three bound puts the true "
                "key's rank below 297 of 594 823 381, against the KEEP of 300 the sweep uses - adequate, and tight "
                "enough to say why: the enumeration's negative will be a negative about keys the screen can see.",
         verdict="pass", artifact="analysis/probe_340_power.py"),
]

AMEND = (" Gate measured before the sweep's silence counts (EXP-341-SIXGATE): a known six-rune key scores -8.4554 where "
         "six million random keys average -14.6959 with a maximum of -9.6440, so its rank is below 297 of 594 823 381 "
         "against KEEP 300 - powered, and tight enough that a stronger screen would be the first thing to change if the "
         "result comes back empty and one wants more.")


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    with open(LEDGER, encoding="utf-8") as fh:
        lines = fh.readlines()
    out, hit = [], 0
    for line in lines:
        rec = json.loads(line) if line.strip() else None
        if rec and rec.get("id") == "K-INST-17":
            rec["detail"] = rec.get("detail", "").split(" Gate measured before")[0] + AMEND
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            hit += 1
        out.append(line)
    with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
        fh.writelines(out)
    os.replace(LEDGER + ".tmp", LEDGER)
    print("amended", hit)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
