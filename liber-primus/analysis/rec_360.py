"""Record the positive half of the repeat mechanism, and the shard-count measurement."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-379-DIFFHIST", lane="379",
         question="What does a suppressed adjacent repeat become, given that it is not an insertion, not a fixed "
                  "increment and not a word-level rule (K-COR-20)?",
         method="Histogram the body's first differences (c_i - c_{i-1}) mod 29 within blocks - across block boundaries "
                "they would be meaningless - and compare with the same statistic generated under the map's own repair "
                "model from known English and a uniform keystream at the measured filter, plus a deterministic-increment "
                "simulation for contrast (analysis/lane_379_diff_histogram.py).",
         result="The replacement is an essentially uniform draw. 13 815 pairs; the zero cell sits at 0.0082 against the "
                "flat 0.0345, exactly the deficit, and over the 28 non-zero cells chi-square is 42.4 on 27 df with the "
                "largest single deviation 3.53 sd at d = 17 - inside what twenty-nine cells produce by chance, and not "
                "resolvable further at this corpus size. The uniform re-draw simulation gives chi 5.3 on the same cells, "
                "and the deterministic-increment simulation gives chi 290.7 with a 15.5 sd spike, so a deterministic "
                "repair of that kind is excluded by a factor of seven in chi. Per-cell agreement with the re-draw model "
                "is 1.11 sd on average and 2.63 sd at worst.",
         verdict="pass", artifact="analysis/lane_379_diff_histogram.py"),
    dict(id="EXP-380-SHARDS", lane="340",
         question="Is the screen bound by cores or by memory bandwidth? If cores, more shards buy wall-clock.",
         method="Run the same six-rune search on fourteen shards instead of seven and compare the total throughput and "
                "the per-process rate on the same pages (analysis/lane_340_six_keys.py, logs lane_340_shard*.log).",
         result="Memory bandwidth, not cores. Seven shards run at 277-300 thousand keys per second each, about 1.9 "
                "million in total; fourteen shards run at 100-170 thousand each, about 1.8 million in total, so doubling "
                "the process count buys nothing and halves each process's rate. The screen allocates a 52 MB key tile "
                "per batch, which is what the ceiling is. The campaign therefore stays at seven shards, one per core "
                "with the GPU queue alongside.",
         verdict="negative", artifact="analysis/lane_379_diff_histogram.py"),
]

CLAIMS = [
    dict(id="K-COR-79", section="2. Statistics of the ciphertext", lane="379", epistemic="bounded",
         text="A suppressed adjacent repeat is replaced by an essentially uniform draw: over the 28 non-zero first "
              "differences the body's histogram is flat to chi 42.4 on 27 df, matching a uniform re-draw simulation "
              "(chi 5.3) and excluding a deterministic repair of the increment kind (chi 290.7).",
         detail="13 815 within-block pairs; zero cell 0.0082 against the flat 0.0345. Largest single deviation 3.53 sd "
                "at d = 17, which twenty-nine cells produce by chance at this corpus size, so the residual structure is "
                "not claimed. This completes K-COR-20, which said only what the repair is not: with the ciphertext's own "
                "differences it is now also positively characterised, and the uniformity is what the map's two-draw "
                "decoder assumes when it lets a collision consume an extra keystream symbol.",
         evidence=["analysis/lane_379_diff_histogram.py"], exp="EXP-379-DIFFHIST"),
    dict(id="K-INST-31", section="instruments, bars and calibration", lane="340", epistemic="established",
         text="The periodic-key screens are bounded by memory bandwidth, not by cores: seven shards give 1.9 million "
              "keys per second in total and fourteen give 1.8, at half the per-process rate.",
         detail="Each batch materialises a 52 MB key tile (252 000 keys x 103 columns, int16), and that traffic is the "
                "ceiling; adding processes divides it rather than multiplying it. Recorded so a later run does not spend "
                "a restart to find this out again, and because it is the third instance of the same lesson - the campaign "
                "is limited by how the screen moves data, not by how much arithmetic it does (K-INST-29, K-INST-30).",
         evidence=["analysis/lane_340_six_keys.py"], exp="EXP-380-SHARDS"),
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
