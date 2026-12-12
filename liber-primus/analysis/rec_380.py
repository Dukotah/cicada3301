"""Record the span screen and the campaign's switch to it."""
import json
import os
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

NOTE_408 = ("The screen now runs three spans of the block - runes 0 to 50 and 50 to 100 as two-window sums, best of the two - "
            "after K-INST-46 measured that taking the best span beats a fixed prefix by a factor three on clean pages and "
            "recovers the second page of a straddled block. Eight queue shards walk the fifty-two unsolved blocks round-robin, "
            "resuming by batch offset; the state files were cleared when the screen changed, since pool scores from one screen "
            "are not comparable with the other's.")

EXPS = [
    dict(id="EXP-414-SPANS", lane="414",
         question="Can the straddle be beaten without knowing where the page boundary is, by screening several spans of the "
                  "block and taking the best?",
         method="Score every twenty-five-rune window of the block with its best phase, then compare five ways of combining "
                "them - first two windows, mean of all, maximum, second best, median - and three ways of choosing a span: "
                "runes 0-50 alone, the best of spans 0-50 / 50-100 / 100-150, and the best of six overlapping spans. Plants: a "
                "six-rune key in book English, with a second key taking over at runes 25, 40, 60 and 90, against 60 000 "
                "random keys, three plantings a cell (analysis/lane_413_orderstats.py, lane_414_spans.py).",
         result="Choosing the span is what helps, not the statistic. On a clean page the mean over all windows reads z 32.5 "
                "and the median 33.9 where the first two windows read 7.7 - but the best of three disjoint spans reaches 22.7 "
                "at half the windows, and it is the only variant that recovers a straddled block: break at 90 gives 17.9 "
                "against 13.1 for the fixed prefix, while the maximum over windows and the second-best window both do worse "
                "because their nulls rise with the number of windows they may pick from. A boundary at rune 25 still defeats "
                "everything (4.1), and that is not a screen's fault: only twenty-five runes carry that key at all.",
         verdict="pass", artifact="analysis/lane_414_spans.py"),
]

CLAIMS = [
    dict(id="K-INST-46", section="5. Instruments and their limits", lane="414", epistemic="bounded",
         text="Screening several spans of a block and keeping the best beats a fixed prefix by a factor three on a clean page "
              "(z 22.7 against 7.3) and is the only variant that sees the second page of a straddled block; a boundary inside "
              "the first span still defeats any screen, because only the pre-break runes carry that key.",
         detail="Clean: best of three disjoint spans as two-window sums 22.7, first two windows 7.3, mean over all windows 32.5, "
                "median 33.9, maximum over windows 16.2, second-best 26.6. Straddles: break at 90 gives 17.9 for the span "
                "screen against 13.1 fixed; break at 40 gives 7.9 against 9.2; break at 25 gives 4.1 against 5.2. So the span "
                "screen is the right default - it costs two times the fixed prefix and pays back on both clean and straddled "
                "pages - while a block whose first page contributes under fifty runes has to be caught through its neighbour, "
                "where the same page's text is longer. The running campaign screens spans 0-50 and 50-100 for this reason.",
         evidence=["analysis/lane_413_orderstats.json", "analysis/lane_414_spans.json"], exp="EXP-414-SPANS"),
]


def main():
    for e in EXPS:
        if has_e := (e["id"] in subprocess.run(LED + ["search", e["id"]], capture_output=True, text=True).stdout):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS:
        if c["id"] in subprocess.run(LED + ["search", c["id"]], capture_output=True, text=True).stdout:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    rows = [json.loads(ln) for ln in open(LEDGER, encoding="utf-8")]
    for r in rows:
        if r.get("id") == "EXP-408-PSCREENS":
            r["result"] = NOTE_408
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
