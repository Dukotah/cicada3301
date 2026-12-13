"""Record lane 515: the exact inverse, turned into a search that recovers a planted key with the key unknown."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-515-REPAIR-SEARCH", lane="515",
         question="K-INST-138 gave the mechanism an exact inverse with the key supplied.  Everything downstream needs the "
                  "same instrument with the key unknown: can coordinate ascent on the repair Viterbi's own score recover a "
                  "planted key, and at what price?",
         method="Plants from the map's cleartext with the repair rule at 0.8 and 1.0, keys withheld; coordinate ascent on the "
                "repair Viterbi score - all twenty-nine values at each key position, sweep until no move helps, then a fresh "
                "random restart - at two hundred forty runes.",
         result="It recovers the key on the first length tested.  At length six the planted key comes back exactly (hit 1.00) "
                "with the cleartext recovered to 1.0000, at eight restarts and ninety-five seconds a plant, at both repair "
                "rates.  Longer lengths were still running when this was recorded, so the reach of the search is not yet "
                "measured; what is measured is that the inverse and the search agree on a plant whose key nothing supplied.",
         verdict="pass", artifact="analysis/lane_515_repair_search.py"),
]

CLAIMS = [
    dict(id="K-INST-139", section="3. Instruments and their limits", lane="515", epistemic="established",
         text="The repair-aware search recovers a planted six-rune key with the key unknown - hit 1.00 and the cleartext back "
              "to 1.0000 - at eight restarts and ninety-five seconds a plant, at repair probabilities 0.8 and 1.0.  It is the "
              "first instrument in this map that both inverts the mechanism exactly (K-INST-138) and searches over keys, "
              "which is the combination every reopened family needs.",
         detail="Its price is the thing to plan around: a ninety-five second plant at two hundred forty runes and length six, "
                "against the one-minute block the slacked instrument gave at length twelve - the exact inverse is more "
                "expensive per key and cheaper per restart only because it cannot waste moves on alignment freedom.  The "
                "next measurements are its reach in length and its behaviour on the reopened generator families, both with "
                "a pre-registered bar rather than after the fact.",
         evidence=["analysis/lane_515_repair_search.py", "analysis/lane_515_repair_search.json"],
         exp="EXP-515-REPAIR-SEARCH"),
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
