"""Record lane 504: the self-key families, which need no key search and so lose no power."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-502-SELFKEY", lane="504",
         question="K-EX-02 excluded substitution, Vigenere of all periods, autokey and chain addition, and K-EX-19 then "
                  "withdrew the force of such exclusions under the skip mechanism: a statistic on pointwise alignment is "
                  "blind there, so K-OPEN-18 asks for a re-scan with a decoder.  Can the families that need no key search "
                  "be settled outright?",
         method="Chain addition c_i = p_i + c_{i-k} decodes exactly, one subtraction a position, for lags one to eight; "
                "plaintext autokey c_i = p_i + p_{i-k} decodes exactly once its first k runes are fixed, so all 29 and all "
                "841 seeds were tried for lags one and two.  Both signs, and both readings of the bare F - written as F and "
                "skipped by the chain, or threaded through it.  Each decode scored by the map's own quadgram mixture per "
                "window, against three shuffles of the same block read the same way: 40 hypotheses on each of 56 blocks.",
         result="Nothing, with a margin that leaves no room.  The largest excess of any hypothesis over its block's own "
                "shuffle is +0.1848 (page 72, plaintext lag two, negative sign), and 2240 tests were made - while a genuine "
                "cleartext of the same length beats its own shuffle by +0.4267 under the same scorer, and a planted periodic "
                "key by about +1.5.  Decoders were checked against cleartexts built for each family: the ciphertext lags "
                "return the cleartext rune for rune, and the plaintext lags recover its score to the fourth decimal.",
         verdict="negative", artifact="analysis/lane_504_selfkey.json"),
]

CLAIMS = [
    dict(id="K-INST-123", section="3. Instruments and their limits", lane="504", epistemic="established",
         text="No unsolved block is a chain addition c_i = p_i + c_{i-k} for lags one to eight, or a plaintext autokey "
              "c_i = p_i + p_{i-k} for lags one and two, in either sign and under both readings of the bare F: over 56 "
              "blocks and 40 hypotheses each (2240 tests) the largest excess over the block's own shuffle is +0.1848, "
              "where a genuine cleartext of the same length exceeds its shuffle by +0.4267 under the same scorer.",
         detail="This is the one class of test in the map with no power loss at all: these families have no key to search, "
                "so a decoder reads them outright and nothing rests on restarts, screens or variational bounds.  It closes "
                "the part of K-OPEN-18 that can be closed this way, and it is why the exclusion of K-EX-02 now stands on "
                "evidence rather than on a statistic K-EX-19 showed to be blind.  The families still open in that direction "
                "are the ones with a priming key too long to enumerate - which is the periodic key again, by another name.",
         evidence=["analysis/lane_504_selfkey.json", "analysis/lane_504_selfkey.py",
                   "analysis/lane_504_selftest.py"],
         exp="EXP-502-SELFKEY"),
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
