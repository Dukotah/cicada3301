"""Record lane 497: the pipeline validated on plants made from real LP2 plaintext."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-493-PIPELINE-PLANT", lane="497",
         question="Every plant behind the corpus negatives is a fixture built from the cleartext pages.  Does the search "
                  "that produced them - the F-aware objective, eight restarts, three sweeps - still recover a key when "
                  "the page it reads is enciphered real LP2 plaintext, with the book's own interrupter rate and the "
                  "mechanism's drop rate?",
         method="The rig's reading of 03.jpg and 14.jpg enciphered by this lane with a fresh six-rune key and the "
                "mechanism as the map states it - a bare F written where the plaintext rune is F with no key step at one "
                "and eight tenths per cent, and drops at three and four tenths per cent - then handed to the same "
                "coordinate ascent lane 494 ran on the corpus; three cases, one of them without drops.",
         result="The key comes back whole in every case: hit 1.00 at likelihoods -4128.61 and -3252.12 with both "
                "channels, and -4182.47 with interrupters alone.  The recovered step profile matches what was planted - "
                "fourteen and nine double steps for the two drop cases and none where nothing was dropped - so the "
                "instrument is reading the mechanism as written, on a page whose rune frequencies and word structure are "
                "the book's rather than a fixture's.",
         verdict="pass", artifact="analysis/lane_497_pipeline_plant.json"),
]

CLAIMS = [
    dict(id="K-INST-111", section="3. Instruments and their limits", lane="497", epistemic="established",
         text="The search behind the corpus negatives is powered on real LP2 plaintext, not only on fixtures: enciphering "
              "the rig's reading of 03.jpg and 14.jpg with a fresh six-rune key under the mechanism's own settings "
              "(bare-F interrupters at one and eight tenths per cent, drops at three and four tenths) returns the key "
              "whole in every case - hit 1.00, likelihoods -4128.61 and -3252.12 with both channels and -4182.47 with "
              "interrupters alone - and the recovered step profile matches what was planted.",
         detail="This closes the objection that K-INST-107's negative rests on a synthetic page: the fixture it was "
                "validated on is modern prose from the cleartext pages, while these plants are ciphertext built from the "
                "book's own plaintext, so the rune frequencies, word lengths and token structure are the corpus's.  It "
                "also shows the decoder counting what it should - fourteen and nine double steps for pages that lost "
                "twelve and ten runes, and none where nothing was lost - which is the same tell K-INST-98 and K-INST-107 "
                "used to call the corpus readings fits.",
         evidence=["analysis/lane_497_pipeline_plant.json", "analysis/lane_497_pipeline_plant.py"],
         exp="EXP-493-PIPELINE-PLANT"),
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
