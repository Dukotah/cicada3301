"""Record lane 459: the short pages are ordinary ciphertext at their own length, on two statistics."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-454-SHORT-PAGE-STRUCTURE", lane="459",
         question="Two small effects were noticed while chasing page 65 and neither was ever put on the map: page 67's "
                  "ciphertext scores above its own shuffles, and page 65 stands out under the linear-filter search "
                  "until a length-matched null is used.  Are the short pages - the ones K-OPEN-07 calls silent - "
                  "structurally odd at their own length?",
         method="Each of pages 16, 65, 67, 71 and 72 was measured on two statistics against two hundred real windows "
                "of its own length cut at random offsets from the other unsolved blocks: the raw quadgram score of "
                "the ciphertext, and the number of its 3-grams that occur more than once.  A hint page, a code table "
                "or a page that is partly plaintext should stand out on at least one of them.",
         result="Nothing stands out.  Page 67 sits at the 88th percentile of the quadgram null (-25.11 against "
                "-25.40 +- 0.27) and the 89th of the repeat null (1 repeated trigram against 0.1 +- 0.3); page 65 at "
                "the 78th and 0th; page 16 at the 22nd and 82nd; pages 71 and 72 between the 56th and 68th.  The "
                "0.4-unit edge that started this was one shuffle's worth of luck.  A side finding recorded because it "
                "will bite someone: page 66 has no runes at all in this transcription (len 0), so the 256-entry code "
                "table of K-OPEN-07 lives only in the markdown data and cannot be reached by any rune-stream "
                "instrument.",
         verdict="negative", artifact="analysis/lane_459_structure_null.json"),
]

CLAIMS = [
    dict(id="K-INST-76", section="3. Instruments and their limits", lane="459", epistemic="established",
         text="The short pages are ordinary ciphertext at their own length: against two hundred real windows of the "
              "same length, pages 16, 65, 67, 71 and 72 sit between the 22nd and 89th percentile of the quadgram "
              "scale and between the 0th and 89th of a repeat-trigram count.  No hint page, code table or half-"
              "plaintext signature is visible in the rune stream of any of them.",
         detail="This retires the two loose ends left by EXP-452 and closes the question of whether the short pages "
                "are worth attacking differently: measured against material of their own length they are ordinary.  "
                "It does not touch pages 66 and 67's code tables as tables - page 66 carries no runes at all in this "
                "transcription, so its 256 two-digit codes live only in the markdown and are invisible to every "
                "rune-stream instrument in the map.  That is a data gap, not a cipher result, and it is now stated "
                "where the next lane will meet it.",
         evidence=["analysis/lane_459_structure_null.json"], exp="EXP-454-SHORT-PAGE-STRUCTURE"),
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
