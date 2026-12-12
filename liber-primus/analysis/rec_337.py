"""Record the gates for the other two families and the queue that will run them, as agreed."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-337-VDELETE-GATES", lane="337",
         question="Does the deletion-class instrument recover a planted key of the py27 and tex families, so that a "
                  "null on either of those families would mean something?",
         method="The same plant as for glibc - a corpus-length plaintext enciphered with the family's own stream at "
                "seed 200001, 18.7 per cent of the runes dropped - scored over the 4 096 seeds around the truth by the "
                "same GPU kernel that sweeps the family (analysis/lane_gpu_twooffset.py plant <family> 1200).",
         result="Both recovered at rank 1 of 4 096: py27 at -2.8176 and tex at -2.8031, against a family null near "
                "-3.582 and the glibc plant's -2.7965. The instrument therefore sees the deletion class in all three "
                "families it can sweep, which is the gate that has to pass before any of their silence counts.",
         verdict="pass", artifact="analysis/sweep_queue.py"),
]

CLAIMS = [
    dict(id="K-INST-16", section="instruments, bars and calibration", lane="337", epistemic="established",
         text="The deletion-class sweep runs as a queue with a gate per family and a stop rule: glibc over the whole "
              "2^32 from seed 0, then tex over the build window from second 1 394 298 496, each resumed from its own "
              "checkpoint after a plant that must come back at rank 1, and the queue halts the moment any family ends "
              "above its own bar. py27 is deliberately not queued.",
         detail="EXP-336-VDELETE-PLANT and EXP-337-VDELETE-GATES: plants recovered at rank 1 of 4 096 for glibc "
                "(-2.7965), py27 (-2.8176) and tex (-2.8031). analysis/sweep_queue.py enforces the order, the plant "
                "gate, the per-chunk checkpoint and the stop-on-candidate rule, and `--status` reports fraction done, "
                "best score, bar and the comparison for every family. The queue is strictly sequential, one GPU lane "
                "at a time, because K-INST-15 measured that three concurrent lanes wedge the WSL service; the "
                "supervisor idles on pgrep rather than starting tex beside glibc. Why py27 is out: it is a second full "
                "2^32 sweep of the same hypothesis class at about 67 hours of GPU, where tex is half of its window and "
                "hours of work, so the marginal information per GPU-hour is far worse and the class's closure does not "
                "depend on it. This is an instrument record, not evidence about the book.",
         evidence=["analysis/sweep_queue.py", "analysis/gl_vdelete.json", "analysis/tex_vdelete_era.json"],
         exp="EXP-337-VDELETE-GATES"),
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
