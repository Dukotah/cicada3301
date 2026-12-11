"""Record lane 313: the clock families re-scanned through the two-draw decoder."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-313-CLOCK-TWO-DRAWS", lane="313",
         question="Do the clock-family keystreams of the eight authenticated timestamps decrypt a page once the decoder "
                  "allows the repair to cost a stream step - the case K-OPEN-18 says was never run?",
         method="Three families (MT19937 output mod 29, SHA-256 in counter mode, drand48) at the eight author timestamps of "
                "lane 131, keystreams of 900 runes, every unsolved page decoded by lane 302's two-draw dynamic program and "
                "judged by the adjacency certificate (analysis/lane_313_clock_two_draws.py). Control: the recovered koan page "
                "enciphered with one of those MT streams and repaired at q = 0.775, read back through the same pipeline.",
         result="The control holds - 223 runes recovered at 0.982 overlap, -2.8529 - so the pipeline works, and the corpus "
                "gives nothing: of 24 family-and-seed combinations the best is drand48 at the message.txt timestamp on page "
                "65 at -2.7163, and no combination produces a single adjacent pair of dictionary words. A first version of "
                "the control used random plaintext and scored 0.042; that control was wrong, not the decoder, because random "
                "plaintext has no language signal to recover.",
         verdict="negative", artifact="analysis/lane_313_clock_two_draws.py"),
]

CLAIMS = [
    dict(id="K-COR-60", section="cipher mechanism", lane="313", epistemic="bounded",
         text="The eight authenticated author timestamps, as MT19937, SHA-256 or drand48 keystreams, decrypt no page even "
              "with the repair modelled as a second draw; the whole clock space is still open.",
         detail="Twenty-four family-and-seed combinations, all 58 unsolved pages, the two-draw decoder validated at 0.982 "
                "overlap on its own control: no page yields an adjacent pair of dictionary words, and the best score is "
                "-2.7163 (EXP-313-CLOCK-TWO-DRAWS). Bounded, and deliberately so: the map's sweeps cover millions of seconds "
                "of the build window and those were scanned with a straight scan, which K-OPEN-18 shows cannot survive the "
                "repair. What is established here is narrower - the seeds with the strongest prior are out under the correct "
                "model - and what it adds to K-OPEN-18 is a working pipeline for the rest of the space, which now costs one "
                "dynamic program per seed per page.",
         evidence=["analysis/lane_313_clock_two_draws.py", "analysis/lane_313_clock_two_draws.json"],
         exp="EXP-313-CLOCK-TWO-DRAWS"),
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
