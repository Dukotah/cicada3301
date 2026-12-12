"""Record lane 472: which screen still sees a six-rune key once runes are dropped."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-467-SCREEN-LADDER", lane="472",
         question="EXP-466 put the sweep's wall at about eleven per cent of runes dropped.  K-INST-54 had "
                  "already shown that eight windows instead of four cut the plant's penalty at ten per cent, "
                  "but a penalty is not a margin, and a quieter screen pays on both sides.  Does any of the "
                  "map's three screens keep a planted key above its own matched noise past the sweep's wall?",
         method="The lane 471 ladder re-run over three screens - the sweep's four-window mean, the eight-window "
                "mean, and the eight-window phase path with slack three - at drop rates zero, five, ten, "
                "fifteen, twenty and thirty per cent, two replicas each; each screen's coordinate ascent "
                "(512 restarts, six sweeps) is applied to the fixture and to a shuffle of the same fixture, "
                "and the statistic is the plant's excess over that matched maximum, with the fraction of key "
                "runes recovered alongside it.",
         result="Only the path screen survives the regime.  The four-window mean gives +5.93 and +6.24 clean, "
                "+1.65 and +2.02 at five per cent, +0.58 and +0.63 at ten, and nothing from fifteen "
                "(-0.44 to +0.49), recovering the key to five per cent.  The eight-window mean gives +7.25 to "
                "+7.72 clean and +2.95 at five, then about +1.0 to fifteen per cent where it still recovers "
                "the key, and 0.17 of six runes at twenty.  The eight-window path gives +6.22 and +6.66 clean, "
                "+3.80 and +4.21 at five, +1.73 and +1.74 at ten, +0.80 and +1.38 at fifteen and +0.49 and "
                "+0.88 at twenty - and recovers the true six-rune key at fifteen and at twenty per cent "
                "(1.00), losing it only at thirty, where the noise maximum is level with the plant.",
         verdict="pass", artifact="analysis/lane_472_screen_ladder.json"),
]

CLAIMS = [
    dict(id="K-INST-86", section="3. Instruments and their limits", lane="472", epistemic="established",
         text="Of the map's three screens, the eight-window phase path is the only one that still finds a "
              "planted six-rune key in the deletion regime: it recovers the true key at fifteen and at twenty "
              "per cent of runes dropped, where the sweep's four-window mean recovers one or two runes of six "
              "from ten per cent up and the eight-window mean stops at fifteen.  Its excess over the matched "
              "shuffle maximum runs +6.22..+6.66 clean, +3.80..+4.21 at five per cent, +1.73..+1.74 at ten, "
              "+0.80..+1.38 at fifteen and +0.49..+0.88 at twenty, against +5.93..+6.24, +1.65..+2.02, "
              "+0.58..+0.63 and nothing for the sweep's screen over the same rates.",
         detail="This is the instrument that would let the corpus negatives be re-issued in a form the deletion "
                "fault cannot hide from, and it is why they are not final: they were read with the four-window "
                "mean, which is blind past about eleven per cent.  The path screen's noise maximum is roughly "
                "two and a half units below the mean's (-22.4 to -22.9 against -19.3 to -19.6) and its plant at "
                "fifteen to twenty per cent sits at -21.3 to -22.2, so both sides move; what carries the result "
                "is the key being recovered, not the size of the excess, which is under one and a half units "
                "there.  K-INST-60's warning stands - these screens are not independent instruments, a key "
                "selected on the mean scores well on the path too - but this asks a different question, which "
                "screen keeps the published margin once runes go missing, and the answer is not the sweep's.",
         evidence=["analysis/lane_472_screen_ladder.json", "analysis/lane_472_screen_ladder.py"],
         exp="EXP-467-SCREEN-LADDER"),
]


def main():
    have = ids()
    for e in EXPS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
