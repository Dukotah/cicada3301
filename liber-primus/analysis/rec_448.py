"""Record the campaign's completion: every block swept at six runes."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-491-SWEEP-COMPLETE", lane="417",
         question="The campaign has been the map's lead since it started: a full 594 823 321-key sweep of every "
                  "unsolved block at key length six.  What does the finished run say as a whole?",
         method="One complete sweep per block over all 29^6 six-rune keys with the four-window compiled screen, pages "
                "16 to 72, each block keeping its best four thousand keys and a complete marker when the space is "
                "exhausted; the maxima are read straight from the per-block state files.",
         result="All fifty-six blocks are closed.  The maxima run -20.003 to -16.532 with a median of -19.482; the four "
                "highest are the short pages 67 (-16.532 on 92 runes), 71 (-16.623 on 76) and 72 (-16.845 on 85), and "
                "restricted to the forty-six blocks of two hundred runes and up the range is -20.003 to -18.479.",
         verdict="negative", artifact="analysis/lane_417_page67_shard0.json"),
]

CLAIMS = [
    dict(id="K-INST-109", section="3. Instruments and their limits", lane="417", epistemic="established",
         text="The six-rune campaign is complete: all fifty-six unsolved blocks have been swept over all 594 823 321 "
              "keys, maxima from -20.003 to -16.532 with a median of -19.482, and -20.003 to -18.479 across the "
              "forty-six blocks of two hundred runes and up.  The three highest are the short pages 67, 71 and 72 at 92, "
              "76 and 85 runes, which is the length effect K-INST-76 measured, not a result.",
         detail="Written down because a campaign that ends is a fact the map has to carry: the exhaustive instrument has "
                "no work left, and every later reading of these blocks is either a different instrument or a different "
                "key family.  What a planted key looks like under the same screen is recorded next door - -13.4 clean, "
                "-16.0 to -17.8 at five per cent of runes dropped (EXP-466) - so the corpus maximum clears it by six "
                "units on the long blocks and by under a unit on the shortest, which is exactly why the short pages are "
                "read against nulls of their own length rather than against the campaign's band.",
         evidence=["analysis/lane_417_page67_shard0.json", "analysis/lane_471_drop_margin_snapshot.json"],
         exp="EXP-491-SWEEP-COMPLETE"),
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
    subprocess.run(LED + ["promote", "--id", "K-OPEN-20", "--to", "established",
                          "--reason", "The campaign finished: all fifty-six blocks are closed over the full "
                                      "594 823 321-key space, maxima -20.003 to -16.532, and the result is recorded "
                                      "as K-INST-109.",
                          "--evidence", "analysis/lane_417_page67_shard0.json"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
