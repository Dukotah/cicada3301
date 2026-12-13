"""Record the audit of what the GPU sweep was actually measuring, and the decision that followed."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


CLAIMS = [
    dict(id="K-INST-134", section="3. Instruments and their limits", lane="502", epistemic="established",
         text="The GPU sweep that was running covered V-DELETE - a rune deleted from the ciphertext, the information "
              "destroyed - not the keyskip repair that K-INST-129 and K-INST-132 leave standing: its own header says every "
              "other sweep in the project scores with a keyskip instrument and lane 112 built the exact V-DELETE dynamic "
              "program so that one construction out of four would not go unmeasured.  It was stopped at 666 836 992 of "
              "4 294 967 296 seeds (15.5 per cent), below bar throughout (best -3.4623 against -3.4164), with its "
              "checkpoint intact.",
         detail="The audit is the point, not the stopping.  Two of the map's four constructions are now measured: keyskip "
                "everywhere, V-DELETE to fifteen per cent.  The arithmetic of K-INST-132 prefers the repair reading by a "
                "wide margin, so sixty more GPU hours on the deletion reading is spend on the construction the evidence "
                "has moved away from - the same judgement that stopped the eight-window pass (K-INST-126).  Resume with "
                "python3 analysis/sweep_queue.py --families glibc, which gates on a plant first.  What the freed GPU should "
                "carry instead is the consequence nobody has run: the same generator families with the repeat filter that "
                "K-INST-132 says the corpus carries, in both filter variants (redraw, and advance-one-step), scored by the "
                "keyskip instrument - the seed spaces are already wired for tex, glibc, py27 and php.",
         evidence=["analysis/lane_gpu_twooffset.py", "analysis/gl_vdelete.json"]),
]


def main():
    have = ids()
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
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
