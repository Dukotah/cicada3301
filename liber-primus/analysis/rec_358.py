"""Record what the speed work taught: the gather is not the cost, and two screen bugs that only a ranking check catches."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-377-SCREENSPEED", lane="377",
         question="Where does the screen's four microseconds per key actually go, and what can be taken off it?",
         method="Three reformulations of the same screen on identical inputs: the reference (int32 modulo, mean over "
                "quadgrams), one that sums log-probabilities instead of averaging them so no division runs per row, one "
                "that decodes through a 29x29 lookup table in eight bits, and one that keeps intermediates small by "
                "combining rune indices with successive multiplications by 29 so only the final step needs int32 "
                "(analysis/lane_377_screen_speed.py). Each variant is checked for identical ranking against the reference "
                "on a 50 000-key sample before its speed is believed, and the whole screen is then re-measured with one "
                "window instead of three.",
         result="The gather is not the bottleneck. Against the reference, the eight-bit and the small-intermediate "
                "variants are no faster (0.77x measured for the latter), the no-division variant is 1.6x faster but the "
                "int16 path it used at first overflowed at the 29^3 multiplication and scored differently from the "
                "reference - correlation 0.048 and only 1 % of the top thousand shared - which the ranking check caught "
                "and the speed number did not. Cutting the screen from three windows to one, a threefold reduction in "
                "gather work, moves end-to-end throughput only from about 250 000 to 270 000 keys/s, so the cost is in "
                "key generation, tiling and the per-batch partition, not in the screen.",
         verdict="pass", artifact="analysis/lane_377_screen_speed.py"),
]

CLAIMS = [
    dict(id="K-INST-29", section="instruments, bars and calibration", lane="377", epistemic="established",
         text="A screen change must be verified by identical ranking against the reference on a sample, because speed "
              "measurements hide correctness bugs: an int16 reformulation looked 1.6x faster and scored at correlation "
              "0.048 with the reference, having overflowed at the 29^3 term.",
         detail="Eight-bit decode, small-intermediate arithmetic and sum-instead-of-mean variants were compared: none "
                "beat the reference by more than 1.6x, and the one that did was wrong until the 29^3 multiplication was "
                "moved into int32 (28 * 24389 exceeds int16's range). The failure is silent - no exception, plausible "
                "scores - so the cheap guard is to compare the top-1000 overlap with the reference: it was 1 %, and it "
                "should be 100 %. Related measurement: cutting the screen from three windows to one changes throughput "
                "by 10 %, so the campaign's cost is key generation and tiling, not the language model.",
         evidence=["analysis/lane_377_screen_speed.py"], exp="EXP-377-SCREENSPEED"),
    dict(id="K-INST-30", section="instruments, bars and calibration", lane="340", epistemic="established",
         text="A first-stage pool wider than one batch silently becomes the whole key space: with a pool of two million "
              "and a batch of 252 000, stage one kept every key it saw, and the campaign would have accumulated 5.9e8 "
              "indices before failing.",
         detail="Found within minutes of the change, on the running shards' own log line (pool grew 252 000 per batch "
                "with no trimming), and stopped before memory ran out. The repair is a running pool: carry the best "
                "sixty-fourth of each batch - thirty-seven times more generous than the global ratio the pool is meant to "
                "hold - and trim whenever the total doubles. Recorded because the failure is arithmetic and invisible: "
                "every page would have produced a correct-looking answer, and only the last pages would have died.",
         evidence=["analysis/lane_340_six_keys.py"], exp="EXP-377-SCREENSPEED"),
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
        if c.get("supersedes"):
            cmd += ["--supersedes", c["supersedes"]]
        subprocess.run(cmd, check=True)
    subprocess.run(["python3", "analysis/repin.py", "K-INST-26", "analysis/lane_340_six_keys.py"], check=False)
    subprocess.run(["python3", "analysis/repin.py", "K-INST-17", "analysis/lane_340_six_keys.py"], check=False)
    subprocess.run(["python3", "analysis/repin.py", "K-INST-20", "analysis/lane_340_six_keys.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
