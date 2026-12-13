"""Record lane 513: the gate fixture.  Neither lane 510's trigger nor a deterministic inversion recovers a repair plant."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-512-GATE-FIXTURE", lane="513",
         question="Lane 510's gate fires when the naive decode c_i - key[j] equals the previous output, and K-INST-131 read "
                  "its failure as a fact about the mechanism.  Does that gate actually invert a faithful repair encoder when "
                  "it is handed the true key - and can any deterministic decoder?",
         method="A repair encoder written out explicitly (write p_i + k[j]; if that rune equals the previous ciphertext "
                "rune, advance the key an extra step and write p_i + k[j+1], at 0.8 and at 1.0), plants at lengths six, "
                "eight and thirteen from the map's cleartext, then three decoders under the true key: no gate, lane 510's "
                "gate, and the deterministic inversion implied by the algebra (repair is possible only where "
                "c_i = prev_c - k[j] + k[j+1]).",
         result="All three fail, and the reason is structural.  Recovery is 0.07 to 0.30 for lane 510's gate, 0.07 to 0.17 "
                "without a gate, and 0.03 to 0.15 for the deterministic inversion - never near the 100 per cent bar.  The "
                "inversion cannot do better because its trigger is necessary but not sufficient: a repair is *possible* "
                "wherever c_i equals prev_c - k[j] + k[j+1], which happens at 1/29 of positions by chance, so it fires 12 to "
                "14 times on plants that contain 3 to 7 repairs.",
         verdict="negative", artifact="analysis/lane_513_gate_fixture.py"),
]

CLAIMS = [
    dict(id="K-INST-136", section="3. Instruments and their limits", lane="513", epistemic="established",
         text="A repair cannot be inverted deterministically from the ciphertext and the key, so no gate of the kind lanes "
              "510 and 511 used is a decoder of the mechanism: on a faithful repair plant with the true key supplied, "
              "lane 510's gate recovers 0.07 to 0.30 of the cleartext, no gate 0.07 to 0.17, and the algebraically implied "
              "inversion 0.03 to 0.15, against a bar of 100 per cent.  The inversion fails because its trigger "
              "(c_i = prev_c - k[j] + k[j+1]) is necessary but occurs at 1/29 of positions by chance, firing 12 to 14 times "
              "on plants holding 3 to 7 repairs.",
         detail="This is a correction to my own work and it changes what two earlier claims mean.  K-INST-131 read lane "
                "510's failure as 'removing the DP's freedom does not separate the corpus'; the fixture shows the decoder was "
                "mis-specified, so that negative is about the decoder, not the corpus, and the same holds for lane 511's "
                "power result (K-INST-133): its 0.08 to 0.38 hits are what a broken inverse gives, not what the mechanism "
                "gives.  The productive conclusion is the one K-OPEN-19 already named and lane 510 rolled back: the phase is "
                "a hidden state whose transitions are repairs, so the decoder must be a forward-backward over (phase, "
                "repair) with the equality constraint as a likelihood term - not a deterministic walk.",
         evidence=["analysis/lane_513_gate_fixture.py", "analysis/lane_510_gated.py"],
         exp="EXP-512-GATE-FIXTURE"),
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
    for cid in ("K-INST-131", "K-INST-133"):
        subprocess.run(LED + ["promote", "--id", cid, "--to", "bounded",
                              "--reason", "decoder mis-specified per K-INST-136: the fixture shows the deterministic gate "
                                          "cannot invert a repair, so this result is about the decoder, not the corpus",
                              "--evidence", "analysis/lane_513_gate_fixture.py"], check=True)
        print("bounded", cid)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
