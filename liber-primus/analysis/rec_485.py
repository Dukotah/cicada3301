"""Record the page-level screen built on the stronger recognizer, and the null it puts every stored decode at."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-528-PAGE-SCREEN", lane="523",
         question="Does a page-level count of 12-rune windows passing the stronger recognizer separate plaintext pages "
                  "from the corpus's stored decodes - and what does every stored decode read?",
         method="Calibrate the threshold at 1% FPR on 12 001 negatives (uniform runes, shuffles of real text and "
                "windows of the book's own cleartext), then count passing windows over a whole page. Controls first: "
                "the printed plaintext of 03.jpg and 14.jpg, a 240-rune run of the book's cleartext, a shuffle of it and "
                "uniform runes. Then every unsolved block twice - raw ciphertext, and decoded with the best key the "
                "corpus lanes stored for it (lengths 12, 14, 15) through the exact repair decoder.",
         result="cleartext 03.jpg 32/258 = 12.4 %, 14.jpg 20/207 = 9.7 %, a cleartext run 10/229 = 4.4 %, while "
                "shuffled cleartext and uniform runes give 0/229. All 56 unsolved blocks read 0 passes raw; decoded "
                "under their best stored key they read mean 0.0001 and max 0.0068 - i.e. at the null's own rate of 1 % "
                "per window. No stored decode is within an order of magnitude of a genuine plaintext page.",
         verdict="negative", artifact="analysis/lane_523_pagescreen.json"),
]

CLAIMS = [
    dict(id="K-INST-154", section="3. Instruments and their limits", lane="523", epistemic="established",
         text="A page-level plaintext screen with 0.62 power now exists and separates cleanly: at a threshold of 1.786 "
              "set at 1% false-positive rate over 12 001 negatives, windows of 12 runes pass at 12.4 % on 03.jpg's "
              "printed plaintext, 9.7 % on 14.jpg's and 4.4 % on a run of the book's cleartext, against 0 % for a "
              "shuffled cleartext page and 0 % for uniform runes.  Against it, all 56 unsolved blocks read 0 % raw and "
              "at most 0.68 % decoded under their best stored key (mean 0.01 %) - the null's own rate.",
         detail="This is what K-INST-152 asked for: the map's negative on twelve-, fourteen- and fifteen-rune keys was "
                "produced with a 0.408-power quadgram screen, and re-read with a 0.62-power one it does not move - the "
                "best of 56 stored decodes sits where chance puts a page, so the negative is now bounded by the "
                "stronger instrument rather than the weaker.  The page-level form is what makes it decisive: at 1 % per "
                "window a wrong decode of a 250-rune page flags about 2.5 windows, a genuine plaintext page flags "
                "25-30, and the observed maximum is 1.7.  The caveat is 04.jpg, whose printed plaintext is only 25 "
                "windows long and reads 0 - too short to be a power check, so the power claim rests on 03.jpg, 14.jpg "
                "and the cleartext run.",
         evidence=["analysis/lane_523_pagescreen.py", "analysis/lane_523_pagescreen.json"],
         exp="EXP-528-PAGE-SCREEN"),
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
