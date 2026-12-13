"""File the repair-parameter audit: it is worth almost nothing on the corpus, and everything on a plant built with it.

K-INST-202 removed the *evidence* for a repeat filter but left the map's negatives standing on a decoder that assumes one.
This lane prices the assumption so the record does not have to be re-litigated: 0.000-0.132 nats on eight corpus blocks,
median 0.025, against null gaps of two nats and up.
"""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-546-REPAIR-VALUE", lane="546",
         question="Every read in this map uses a decoder allowed to place about 3 % of the positions as repairs. Allowing "
                  "a move can only raise a maximised score, so every corpus figure is an upper bound over a larger model "
                  "than the plain cipher. How many nats is that freedom worth, and does it move any verdict?",
         method="decode_stream2 run twice on the same stream and the same block, once with max_repairs = 0 and once at "
                "its default, on eight corpus blocks (16, 22, 27, 45, 48, 65->67, 72; 85-277 runes). Plus two plants at "
                "240 runes: one enciphered with reps = 0 so its true path holds no repair, one with reps = 0.85, each "
                "decoded in both modes.",
         result="Corpus: gain 0.0000, 0.0000, 0.0000, 0.0252, 0.0411, 0.0501, 0.1317 nats over the blocks that placed no "
                "repairs at all and the ones that placed up to five - median 0.0252, maximum 0.1317, against null gaps "
                "of two nats and up. So no corpus verdict in this map moves if the parameter is switched off; the "
                "negative results are not artefacts of decoder slack. Plants: with reps = 0 both modes recover 1.0000 "
                "identically, and with reps = 0.85 the constrained decode falls to 0.3500 while the free decode finds "
                "9 of 9 repairs at 1.0000 - the parameter is doing real work, not buying score from noise.",
         verdict="pass", artifact="analysis/lane_546_repair_value.json"),
]

CLAIMS = [
    dict(id="K-INST-204", section="5. External keys and the string-seed class", lane="546", epistemic="established",
         text="The repair allowance is not what makes this map's negatives. On eight corpus blocks the same stream scores "
              "0.0000-0.1317 nats higher with repairs enabled than with max_repairs = 0, median 0.0252, while every null "
              "in the record is a gap of two nats or more - so switching the parameter off leaves every negative where "
              "it stands. On plants the parameter is load-bearing in the other direction: a 240-rune plant enciphered "
              "with reps = 0.85 decodes at 0.3500 when repairs are forbidden and 1.0000 with 9 of 9 placed, and a plant "
              "with reps = 0 decodes at 1.0000 either way.",
         detail="Filed beside K-INST-202 on purpose, because the two answers have to be read together: 202 says the "
                "doublet deficit is not evidence that a filter exists, and this says the decoder's filter costs the "
                "negatives almost nothing even if it does not. The pairing is what keeps 202 from being read as "
                "'the last three days are void' - the searches were not inflated by the assumption, they were shaped by "
                "it. What 202 does invalidate is narrower and still useful: no unread family should be ranked by how well "
                "it would explain the deficit, because an unfiltered known-plaintext page explains it equally well.",
         evidence=["analysis/lane_546_repair_value.json", "analysis/lane_546_repair_value.py"],
         exp="EXP-546-REPAIR-VALUE"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                              "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                              "--lane", str(e["lane"])], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    subprocess.run(LED + ["check"], check=True)


if __name__ == "__main__":
    main()
