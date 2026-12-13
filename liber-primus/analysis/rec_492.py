"""Record the gate's second calibration point: a keyword key on another solved page, and where plants read."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    cid = "K-INST-160"
    if cid in have:
        print("present", cid)
        return 0
    cmd = LED + ["claim", "--id", cid, "--section", "3. Instruments and their limits", "--lane", "528",
                 "--epistemic", "established",
                 "--text",
                 "The decode gate's floor is calibrated on two solved pages, not one: 14.jpg with its keyword key "
                 "FIRFUMFERENFE reads 23 of 308 windows = 7.5 % and passes, against 03.jpg's 11.0 % with DIVINITY and "
                 "0.0 % for forty random keys on 03.jpg.  A length-matched plant built by the repair encoder reads lower "
                 "than either real page - 13 of 308 = 4.2 % at that length, 4.4 % for a run of the book's cleartext - so "
                 "the 3 % floor the gate uses is a floor and not a target, and a decode passing it has cleared something.",
                 "--detail",
                 "Recorded because a gate with one calibration point is a guess: the two real pages differ by 3.5 points "
                 "between themselves, and if a future decode lands at 4 % the question is whether it belongs with the "
                 "plants or with the pages.  The honest reading is that 4-5 % is the plant/cleartext band and 7-12 % is "
                 "the real-page band, so a candidate at 4 % is suggestive and one at 8 % is not - which is why the gate "
                 "reports the rate rather than a bare pass, and why AGENTS.md quotes both numbers.",
                 "--evidence", "analysis/gate_decode.py"]
    subprocess.run(cmd, check=True)
    print("recorded", cid)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
