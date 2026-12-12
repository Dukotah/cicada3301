"""Record the full-space plant: the deployed chain names a planted six-rune key out of 594 823 321, and what it does not do."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-418-PLANT", lane="418",
         question="Does the whole chain, run over the entire 29^6 space of a block, put a planted six-rune key on top - "
                  "with the page's own faults in the plant?",
         method="A synthetic page is built from the first 240 runes of cleartext block 9: key OWJBDC = (3, 7, 11, 17, "
                "23, 5), interrupters at rune 3, 12, 26 and 40, and the body's own soft re-draw on a plaintext doublet "
                "(the collision is replaced by a uniform draw and the key turns on) - the mechanism K-COR-79 measured. "
                "All 594 823 321 six-rune keys are then screened by the compiled four-window screen with both spans "
                "(analysis/cscreen.py), the best four thousand re-ranked over eight windows, and the best fifty decoded "
                "with qforward over the whole page; the winner's F runes are searched for interrupters "
                "(analysis/lane_417_csweep.py).",
         result="The key is found. The winner is JBDCOW = (11, 17, 23, 5, 3, 7), the planted stream rotated by one "
                "position - an equivalent representation, since the screen lets every window choose its phase - at "
                "qforward -11.727 over 187 ciphertext runes, and the decode reads ...WHICHCAUSE THE LOSS OF DIUINITY "
                "CONSUMPTIA..., which is the plant's own English. Rate on the same machine: forty million keys in 31.9 "
                "seconds, 1.25 million keys a second on fourteen threads, eight minutes for a page's whole space. What "
                "the chain does not do is finish the job: the interrupter search returned an empty skip set and the "
                "text stops at coverage 0.222 where a clean decode of this page gives about 0.7, so the sweep proves it "
                "can find a key in the full space while the repair stage still has to be made to fire on a plant whose "
                "interrupters are known.",
         verdict="pass", artifact="analysis/lane_417_page999_shard99.json"),
]

CLAIMS = [
    dict(id="K-INST-48", section="3. Instruments", lane="418", epistemic="established",
         text="The deployed chain recovers a planted six-rune key from the whole 29^6 space of a block in eight "
              "minutes, naming the key up to a rotation, and then fails to reconstruct the page: the interrupter search "
              "returns no skips and the text stops at coverage 0.222 where a clean decode gives 0.7.",
         detail="Plant: cleartext block 9, 187 ciphertext runes, key OWJBDC, interrupters at 3, 12, 26, 40, and the "
                "body's soft re-draw on a doublet. Full sweep of 594 823 321 keys: winner JBDCOW, the same stream "
                "rotated, at qforward -11.727, decoding to the plant's English (...THE LOSS OF DIUINITY CONSUMPTIA...). "
                "Measured rate 1.25 M keys/s on fourteen threads (40 M keys in 31.9 s), so a page is eight minutes and "
                "the corpus is one overnight run. Two things the audit settles for the map: the screen is strong enough "
                "that a six-rune key with interrupters inside its opening cannot hide from a full sweep, and the weak "
                "link is now the repair stage, not the search - the same stage the sweep's real pages will depend on, "
                "so it is the next instrument to fix.",
         evidence=["analysis/lane_417_page999_shard99.json", "analysis/lane_417_csweep.py"],
         exp="EXP-418-PLANT"),
]


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS:
        if has(c["id"]):
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
