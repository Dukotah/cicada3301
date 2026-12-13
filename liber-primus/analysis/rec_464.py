"""Record lane 507: the near-miss screen, which asks whether any candidate carries a piece of the book."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-505-NEARMISS", lane="507",
         question="Every candidate in this map is judged by a language score, which buries a nearly-right decode under the "
                  "rest of a wrong page.  If any stored candidate had found part of a passage - wrong key, wrong offset, "
                  "wrong interrupter rule - it would carry a run of the book's own runes.  Does any?",
         method="The hundred forty-two candidates the map stores at lengths nine, twelve and sixteen, each used to decode "
                "its block under the F-aware model, then asked for its longest run of runes that appears anywhere in the "
                "book's own decoded text, from eight runes upward.  Control: the same question on three shuffles of each "
                "block decoded with the same key.",
         result="No candidate carries a piece of the book: the longest run over all hundred forty-two is zero runes, at "
                "every length, and the shuffles also give zero.  With twenty-nine runes an eight-rune coincidence has "
                "probability about 29^-8, so the screen has essentially no false positives - and it finds nothing to "
                "corroborate either.",
         verdict="negative", artifact="analysis/lane_507_wordscreen.json"),
]

CLAIMS = [
    dict(id="K-INST-127", section="3. Instruments and their limits", lane="507", epistemic="established",
         text="None of the map's hundred forty-two stored candidates, at lengths nine, twelve and sixteen, carries a "
              "single eight-rune run that appears anywhere in the book's own decoded text - the longest run is zero, and "
              "three shuffles of each block decode to zero as well.  No candidate is a near miss of a passage.",
         detail="The screen exists because the map's instruments all score wholes: a decode that has found one phrase and "
                "lost the rest scores worse than a decode that has found nothing, so a partial success would be invisible "
                "in every table the map keeps.  This closes that gap for the candidates on hand, at the cost of a minute of "
                "compute, and the same screen is the right first check for any future candidate before it is believed or "
                "discarded.",
         evidence=["analysis/lane_507_wordscreen.json", "analysis/lane_507_wordscreen.py"],
         exp="EXP-505-NEARMISS"),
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
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
