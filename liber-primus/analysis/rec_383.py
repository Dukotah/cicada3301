"""Record the compiled screen: the sweep is now minutes a page, and the two implementations agree key for key."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-417-CSCREEN", lane="417",
         question="Can the coarse screen run fast enough to sweep a page's whole key space in minutes, without changing "
                  "which keys it ranks highest?",
         method="The statistic of pscreen.coarse - per window the best standardised quadgram score over every phase of "
                "the key, then the best mean over the spans - is rewritten as a C loop over flat arrays "
                "(analysis/coarse_kernel.c), parallelised with OpenMP and called through ctypes (analysis/cscreen.py). "
                "The numpy version spends its time in 528 interpreted table gathers a key; the compiled one is a single "
                "tight loop a thread. Agreement is checked key for key on twenty thousand consecutive six-rune keys of "
                "page 16 against the numpy screen, on the same mixture table and the same four windows with both spans "
                "(analysis/bench_coarse3.py).",
         result="Identical ranking, two orders of magnitude cheaper. Correlation 1.000000000 over twenty thousand keys, "
                "largest difference 1.5e-5 on scores near -20, top twenty keys the same set in the same order. Speed: "
                "21 127 keys/s in numpy against 179 930 in the kernel on one thread, 8.5 times, and 1 205 876 keys/s with "
                "twelve threads - the 594 823 321 keys of one page in about eight minutes against eight hours, and the "
                "fifty-two unsolved blocks in some seven hours of wall clock against fifty-five. The sweep is now a "
                "thing that can be re-run, and the whole pipeline is re-launched on it as lane 417.",
         verdict="pass", artifact="analysis/bench_coarse3.py"),
]

CLAIMS = [
    dict(id="K-INST-47", section="3. Instruments", lane="417", epistemic="established",
         text="The coarse screen now runs at 1.2 million keys a second on twelve threads with the ranking of the numpy "
              "version unchanged key for key, so a full 29^6 sweep of one block costs eight minutes instead of eight "
              "hours.",
         detail="Same statistic, different language: analysis/coarse_kernel.c is pscreen.coarse as a flat OpenMP loop, "
                "bound through ctypes by analysis/cscreen.py. Checked on twenty thousand keys of page 16: correlation "
                "1.000000000, largest score difference 1.5e-5 at scores near -20, top twenty keys identical in order. "
                "21 127 keys/s numpy, 179 930 one thread, 1 205 876 at twelve threads. Consequence for the map: the "
                "exhaustive sweeps that were overnight jobs (lane 408, an hour and a half a page and fifty-five hours a "
                "corpus) are minutes now, so a hypothesis about a six-rune key can be settled the same turn it is "
                "raised; lane 417 is the sweep re-launched on it.",
         evidence=["analysis/bench_coarse3.py", "analysis/coarse_kernel.c", "analysis/cscreen.py"],
         exp="EXP-417-CSCREEN"),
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
