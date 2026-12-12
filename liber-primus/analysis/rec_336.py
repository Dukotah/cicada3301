"""Record the resumed glibc V-DELETE sweep: plant control, measured rate, and the bar it will be judged by.

K-EX-16 has been waiting with the sentence "it is running for glibc with a checkpoint" - true, but with a rate
quoted from a CPU measurement (4-7 k seeds/s, 200 hours) and without the gate that makes a null trustworthy.
Both are fixed here: the plant is run first, and the resumed sweep's own rate and bar are recorded.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-336-VDELETE-PLANT", lane="336",
         question="Does the deletion-class instrument recover a corpus-length plant whose key is glibc's own "
                  "stream at a known seed, before its silence on the corpus is allowed to count?",
         method="A plant of the corpus's own length was enciphered with glibc random()%29 at seed 200001 with 220 "
                "rune deletions, then the same GPU kernel that sweeps the family was pointed at the 4 096 seeds "
                "around the truth (analysis/lane_gpu_twooffset.py plant glibc 1200).",
         result="Recovered at the first attempt: 980 of 1 200 runes printed, 220 dropped, the true seed comes back at "
                "rank 1 of 4 096 with score -2.7965 while the family null sits at -3.582. The instrument therefore "
                "sees the deletion class it is being used to exclude.",
         verdict="pass", artifact="analysis/lane_gpu_twooffset.py"),
    dict(id="EXP-336-VDELETE-RATE", lane="336",
         question="What does the resumed full-range glibc sweep actually cost, and what bar will its result be judged "
                  "by?",
         method="The checkpointed sweep analysis/gl_vdelete.json was resumed from seed 45 424 640 over the full "
                "range 0..2^32 on the GPU (cuda, chunk 131 072, n = 1 200, smax = 4), and its progress was read "
                "twice a minute apart to measure the rate rather than quote one.",
         result="It runs at 17 476 seeds a second, not the 4 000-7 000 the CPU figure gave, so the remaining space "
                "costs about 67 hours rather than 200 and it is running now with a checkpoint every chunk. The bar it "
                "will be judged by is calibrated on its own cells: all-cell null -3.5827 +- 0.0167, bar -3.4312 at "
                "z_N 9.07 for 2^32 cells (lane 144's tail correction, not a Gaussian five). At the resume point the "
                "best of 45 million seeds is -3.4717, which is below that bar.",
         verdict="inconclusive", artifact="analysis/gl_vdelete.json"),
]

AMEND = (" Rate corrected and the gate closed: EXP-336-VDELETE-PLANT recovers a corpus-length plant at rank 1 of "
         "4 096 (score -2.7965 against a -3.582 null), and EXP-336-VDELETE-RATE measures the resumed GPU sweep at "
         "17 476 seeds/s with a bar of -3.4312 calibrated on its own cells, so the remaining range costs about 67 "
         "hours, not 200. At 45 million seeds the best score is -3.4717, below the bar. The claim stays bounded "
         "until the range is finished.")


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    with open(LEDGER, encoding="utf-8") as fh:
        lines = fh.readlines()
    out, hit = [], 0
    for line in lines:
        rec = json.loads(line) if line.strip() else None
        if rec and rec.get("id") == "K-EX-16":
            rec["detail"] = rec.get("detail", "").split(" Rate corrected and the gate closed")[0] + AMEND
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            hit += 1
        out.append(line)
    with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
        fh.writelines(out)
    os.replace(LEDGER + ".tmp", LEDGER)
    print("amended", hit)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
