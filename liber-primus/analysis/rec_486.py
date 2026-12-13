"""Record the pipeline control: wrong-key decode of a solved page, then the page screen - zero false positives."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    cid = "K-INST-155"
    if cid in have:
        print("present", cid)
        return 0
    cmd = LED + ["claim", "--id", cid, "--section", "3. Instruments and their limits", "--lane", "523",
                 "--epistemic", "established",
                 "--text",
                 "The decode-then-screen pipeline does not flag noise at page level: decoding 03.jpg's own English with "
                 "forty random twelve-rune keys through the exact repair decoder and screening the result flags 0 of "
                 "258 windows in every trial (mean 0.0000, max 0.0000), against the 1% per-window the threshold allows. "
                 "Genuine plaintext pages flag 4.4-12.4% of their windows under the same screen, so the two are "
                 "separated by a factor of ten at the page level and not merely on synthetic windows.",
                 "--detail",
                 "Measured because the two halves of the pipeline are separately calibrated and the product is what the "
                 "corpus numbers actually rest on: the threshold is set on synthetic negatives, the repair decoder is "
                 "exact on its own fixtures, and nothing until now had put the two together on real English.  It is "
                 "also the control that makes K-INST-154's negative readable - a stored decode flagging 0-1.7 windows "
                 "of 250 is what a wrong key produces on a page that is known to be English, so the corpus's max of "
                 "0.68% is not a weak screen failing to see, it is the screen behaving exactly as it does on noise.",
                 "--evidence", "analysis/lane_523_pagescreen.py",
                 "--evidence", "analysis/lane_523_pagescreen.json"]
    subprocess.run(cmd, check=True)
    print("recorded", cid)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
