"""Record the restart tests at word and line level, and the artefact behind the line-start excess."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-381-RESTART", lane="381",
         question="Does the keystream restart at a word or a line boundary? EXP-217 asked this of pages only.",
         method="A restart at a unit boundary is visible without a key: the rune at position j of every unit becomes "
                "p_j + k_j, so the pool of all positions j across thousands of units carries the plaintext's monogram "
                "shifted by a constant, which is strongly non-uniform, while a continuous keystream leaves every pool "
                "flat. So pool the body's runes by position within the word and within the line and test each pool "
                "against the body's own frequency, with a known-cleartext page as the control that must come out "
                "non-flat (analysis/lane_381_restart_columns.py, lane_382_line_start.py, lane_383_line_classes.py).",
         result="No restart at either unit. Word positions 0-5 give chi 17.5, 15.2, 14.5, 9.7, 32.4, 24.3 on 28 df - "
                "flat, and identical to a shuffled control at position 0 (17.2 against 17.5). The clear page's "
                "word-initial pool comes out at 44.8 on 14 runes, so the instrument does see a plaintext monogram when "
                "there is one. Line-initial pools do stand out at 79.0 (n = 585, relocated-break null 27.5 +- 6.9, max "
                "51.1), but the effect is far too small for a restart - a shifted English monogram at that sample size "
                "gives chi about 500, not 79 - and it is concentrated where a line break falls inside a word (chi 64.1 on "
                "452 breaks) rather than after a separator (39.2 on 126) or a page marker (22.3 on 6). So the line-start "
                "excess is a layout/transcription artefact, not a cipher boundary.",
         verdict="negative", artifact="analysis/lane_381_restart_columns.py"),
]

CLAIMS = [
    dict(id="K-COR-80", section="3. Structural conclusions about the mechanism", lane="381", epistemic="established",
         text="The keystream does not restart at word or line boundaries: every word-position pool is flat, and the "
              "line-initial excess that does exist is a layout artefact an order of magnitude too small to be a restart.",
         detail="Word columns give chi 17.5, 15.2, 14.5, 9.7, 32.4, 24.3 on 28 df (the shuffled control at column 0 is "
                "17.2, the clear page's column 0 is 44.8 on 14 runes). Line columns give 79.0 at column 0, but a restart "
                "would put the plaintext's monogram there, i.e. chi about 500 at n = 585, and the excess sits in the "
                "mid-word breaks (64.1 on 452) rather than at separators or page markers. Together with EXP-217's page "
                "result, the keystream is continuous across every textual boundary the transcription marks, which is what "
                "the periodic-key screens assume when they tile a key across a block and try only two phase shifts per "
                "window.",
         evidence=["analysis/lane_381_restart_columns.py", "analysis/lane_383_line_classes.py"], exp="EXP-381-RESTART"),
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
