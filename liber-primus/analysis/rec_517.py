"""Record the backtrace packing defect in the stream decoder: exact only while repairs stay under 256."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-519B-PACKING", lane="519b",
         question="The joint-cursor read failed its gate at body length. Is the decoder wrong there, or is the search "
                  "itself ambiguous?",
         method="Read the backtrace of decode_stream2: each state stores its predecessor packed into one int32. Found "
                "(decision << 16) | (repairs << 8) | code, unpacked as (p >> 8) & 0xFF - eight bits for the repair count. "
                "Widened to 24 bits ((d << 27) | (r << 3) | code, unpacked (p >> 27) & 1 and (p >> 3) & 0xFFFFFF), then "
                "re-ran the fixtures and compared the artifact byte for byte.",
         result="the decoder was exact only while the repair count stayed below 256, i.e. below about 2 833 runes at the "
                "0.09-default window. Above that the backtrace silently returned a corrupted predecessor chain. After the "
                "widening the four 240-rune fixtures reproduce byte-identically (lane_519d_diag.json sha 0f5d4805 before and "
                "after), so no existing per-block negative is affected - the largest block is 277 runes, and every lane "
                "that used this decoder read per block.",
         verdict="pass", artifact="analysis/lane_519b_stream.py"),
]

CLAIMS = [
    dict(id="K-INST-200", section="3. Instruments and their limits", lane="519b", epistemic="established",
         text="The exact stream decoder was exact only for inputs shorter than about 2 833 runes: its backtrace packed the "
              "repair count into eight bits, so any decode whose window exceeded 255 repairs returned a corrupted path "
              "without an error. The packing is widened to 24 bits, and the four 240-rune fixtures reproduce byte-for-byte, "
              "so every per-block negative in this map stands unchanged - the largest block is 277 runes - and the only case "
              "in the wild was this session's joint-body read, which failed its gate for this reason.",
         detail="Third defect found in this decoder and the first that was silent by construction: the two earlier ones "
                "(K-INST-147: quadgram read in the wrong direction; K-INST-148: a repaired position taking the unadvanced "
                "stream rune) changed the score and were visible in the recovery, while this one changes only the "
                "predecessor chain, so a short input looks perfect and a long one looks like a search failure. That is the "
                "worst shape a bug can have here, because the natural conclusion from a long decode that returns gibberish "
                "is 'the objective is ambiguous at this length' - which is exactly what K-INST-198 concluded before the "
                "packing was read. The claim that survives from that record is narrower than it was written: continuity is "
                "still unread at body length, but the reason is now this bug, not an information-theoretic limit.",
         evidence=["analysis/lane_519b_stream.py", "analysis/lane_519b_stream_pre_r24_fix.py",
                   "analysis/lane_519d_diag.json"], exp="EXP-519B-PACKING"),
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
