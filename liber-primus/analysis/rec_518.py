"""Record that the joint-cursor read works once the packing bug is fixed, and supersede the claim it falsified."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-543-GATE-FIXED", lane="543",
         question="Once the decoder's backtrace packs the repair count in 24 bits instead of 8, does the joint-cursor read "
                  "recover a body-length plant?",
         method="Same plant as before: the map's cleartext tiled to 12 899 runes, enciphered with the mt19937 stream at "
                "repair probability 0.85, decoded by decode_stream2 in one pass with the repair window capped at 5 % of the "
                "body (645, more than four standard deviations above the 371 repairs actually planted).",
         result="recovery 1.0000 with 371 repairs found of 371 planted, per-window -11.0627, 126 s. The instrument is exact "
                "at body length; what failed before was the packing, not the formulation.",
         verdict="pass", artifact="analysis/lane_543_joint_cursor.json"),
]

CLAIMS = [
    dict(id="K-INST-201", section="3. Instruments and their limits", lane="543", epistemic="established",
         text="With the backtrace packing widened, the joint-cursor read of the whole body is exact: a 12 899-rune plant "
              "carrying 371 repairs decodes to recovery 1.0000 with all 371 found, per-window -11.0627, in 126 s. So the "
              "formulation that forbids a restart inside the search is readable after all, and K-INST-198's conclusion that "
              "this decoder has no power at body length was an artefact of the eight-bit packing defect of K-INST-200.",
         detail="Recorded on purpose as a supersession rather than an edit, because the failure mode is instructive: a "
                "decoder that returns gibberish on a long input looks exactly like an ambiguous objective, and the honest "
                "reading at the time was 'no power'. What separated them was reading the backtrace width, not more compute. "
                "The consequence for the queue is that continuity's last open form moves from 'blocked on the decoder' back "
                "to 'readable, needs a pass per family-seed' - and it also puts a number on that pass: 126 s per cell at "
                "12 899 runes, single-threaded, which makes a full six-family, six-seed sweep about two hours.",
         evidence=["analysis/lane_543_joint_cursor.py", "analysis/lane_543_joint_cursor.json",
                   "analysis/lane_519b_stream.py"], exp="EXP-543-GATE-FIXED", supersedes="K-INST-198"),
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
                     "--experiment", c["exp"], "--supersedes", c["supersedes"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    subprocess.run(LED + ["check"], check=True)


if __name__ == "__main__":
    main()
