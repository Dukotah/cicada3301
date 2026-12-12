"""Record the window-length test: the setting the sweep already uses is the best of the four tried, on every page."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-440-WINDOWLEN", lane="440",
         question="The short blocks have a higher noise floor because they fill only three of four windows (K-INST-63); "
                  "does reading the same page in more, shorter windows tighten their bar?",
         method="Four settings - twenty-five runes by four windows, sixteen by five, twelve by six, eight by eight - applied to "
                "the same pages: the short blocks that stood out (67, 71, 72 at 92, 76 and 85 runes, 38 at 131), a medium one "
                "(55), a long one (16), and the plant, whose key is known, so each setting has a signal as well as a floor.  "
                "The climb finds each page's maximum under each setting and the gap is the signal minus that maximum "
                "(analysis/lane_440_windowlen.py).",
         result="The setting in use wins on every page.  Signal and floor by setting: twenty-five by four gives a planted key "
                "of -13.139 and floors -16.532 to -19.315, gaps 3.393, 3.484, 3.706 on the short blocks and 5.340 and 6.176 "
                "on the long ones; sixteen by five drops the signal to -14.669 and the gaps to 1.839-2.788; twelve by six "
                "gives -14.607 and gaps 1.627-2.623; eight by eight gives -13.879 and gaps 0.485-1.387.  Shorter windows cost "
                "the signal faster than they cost the noise, because a window of eight runes carries five quadgrams where one "
                "of twenty-five carries twenty-two.  So the short blocks keep a margin of about three and a half units against "
                "a planted key's six, and no re-parameterisation buys them more.",
         verdict="negative", artifact="analysis/lane_440_windowlen.json"),
]

CLAIMS = [
    dict(id="K-INST-64", section="3. Instruments", lane="440", epistemic="established",
         text="Reading a page in shorter windows does not tighten the bar: against the twenty-five-by-four setting in use, "
              "twelve-by-six loses 1.5 units of signal to gain half a unit of floor and eight-by-eight loses the margin "
              "altogether (gaps 0.485 to 1.387 against 3.393 to 6.176).",
         detail="Four settings on the same pages, the plant providing the signal and the climb the floor: 25x4 signal -13.139, "
                "floors -16.532 to -19.315, gaps 3.393, 3.484, 3.706 for blocks of 92, 76 and 85 runes and 5.340, 6.176 for "
                "240 and 262; 16x5 signal -14.669, gaps 1.839-2.788; 12x6 signal -14.607, gaps 1.627-2.623; 8x8 signal "
                "-13.879, gaps 0.485-1.387.  Cause: a window of eight runes carries five quadgrams where twenty-five carries "
                "twenty-two, so the per-window score is noisier and the best phase across windows is worth less.  The map's "
                "short blocks - 76 to 131 runes - keep a margin of about three and a half units, and that is the best this "
                "line of improvement can do.",
         evidence=["analysis/lane_440_windowlen.json", "analysis/lane_440_windowlen.py"], exp="EXP-440-WINDOWLEN"),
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
