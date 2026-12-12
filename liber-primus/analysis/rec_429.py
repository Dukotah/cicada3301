"""Record lanes 470 and 471: the lead instrument audited end to end, and where its sight ends."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-465-FIXTURE-AUDIT", lane="470",
         question="The whole sweep chain - climb, then repair - has only ever been judged stage by stage: the screen on "
                  "plants scored with a key search, the repair on plants of its own.  Run end to end on a fixture built "
                  "the way the corpus is described (a real cleartext page, a known six-rune key, a few interrupters, a "
                  "few dropped runes), does it come back with the key?",
         method="Two hundred forty runes of the cleartext pages enciphered with a random six-rune key at nine fixture "
                "settings, interrupters and drop rate varying; lane 437's climb (1024 restarts, six sweeps) chooses the "
                "highest-scoring key stream, repair.best_repair searches rotation and interrupter set over it, and the "
                "fraction of key runes recovered is read at the rotation the repair reports and maximised over all "
                "rotations; the repaired reading's quadgram is compared with the true key's decode of the same "
                "ciphertext.",
         result="The reading survives deletions, the key identity does not.  With interrupters only the climb returns "
                "the true key (1.00 at one rotation) and the repair returns the exact interrupter count (0/0, 5/5, "
                "10/10) with a quadgram better than the true key's (-11.27 against -12.78 at five, -11.46 against "
                "-13.29 at ten).  With runes dropped the climb still finds the key to ten per cent (1.00) but the "
                "repair's single global rotation cannot place it (0.00 at the rotation it reports) because a dropped "
                "rune shifts the key phase mid-page; its reading is piecewise and still outscores the true key's decode "
                "(-12.86 against -13.63 at five per cent, -12.86 against -13.70 at ten).  From fifteen per cent the key "
                "itself is no longer recovered (0.17 to 0.33).",
         verdict="pass", artifact="analysis/lane_470_fixture_audit_snapshot.json"),
    dict(id="EXP-466-DROP-MARGIN", lane="471",
         question="The sweep's negatives are a score comparison, and EXP-465 showed the score a plant reaches falls "
                  "steeply with the drop rate.  How far does a planted key stand above the noise maximum of the same "
                  "ciphertext, as a function of how many runes were dropped?",
         method="Ten drop rates from zero to thirty per cent, three replicas each: cleartext page, random six-rune key, "
                "lane 409 encipher; the true key's own screen score is the ceiling, the climb gives the plant, and the "
                "climb on the shuffled ciphertext of the same length gives the matched noise maximum.  The statistic is "
                "the plant's excess over its own matched noise.",
         result="The excess halves with every few per cent of deletions and is gone by twelve.  It runs +5.42 to +6.48 "
                "clean, +4.34 to +6.58 at two per cent, +1.89 to +3.99 at five, +0.80 to +2.92 at eight, +1.32 to +2.01 "
                "at ten, and from twelve per cent up the plant is level with its own noise (-0.44 to +0.87) with the key "
                "recovered on only one or two of six runes.  Above fifteen per cent the noise maximum itself is set by "
                "keys that beat the true key's own screen score (-18.37 to -19.61 against -19.82 to -22.36), so the "
                "maximum stops measuring the key at all.",
         verdict="pass", artifact="analysis/lane_471_drop_margin_snapshot.json"),
]

CLAIMS = [
    dict(id="K-INST-84", section="3. Instruments and their limits", lane="470", epistemic="established",
         text="The sweep's chain - climb then repair - audited end to end on fixtures of a real cleartext page with a "
              "random six-rune key recovers the key and the reading while the page only carries interrupters, and "
              "loses the key identity while keeping the reading once runes are dropped: interrupters only give a hit "
              "of 1.00 at one rotation with the exact interrupter count back (0/0, 5/5, 10/10) and a quadgram better "
              "than the true key's decode (-11.27 against -12.78 at five); five per cent dropped still gives the key "
              "(1.00) but a repair hit of 0.00 at the rotation it reports, because a dropped rune shifts the key "
              "phase mid-page, and a piecewise reading that still outscores the true key (-12.86 against -13.63).",
         detail="This does not weaken the corpus negatives: those are a score comparison, and the repair is a "
                "reporting stage.  What it does bound is two shortcuts - 'hit under the reported rotation' is not a "
                "key-identity test on a page with deletions, and a repaired quadgram is not comparable with a true "
                "key's, since the repair can discard runes and so outscores the true key on four of the five "
                "interrupter fixtures.  From fifteen per cent dropped the key is not recovered even at the climb "
                "(0.17 to 0.33), which is the same wall EXP-466 meets from the score side.",
         evidence=["analysis/lane_470_fixture_audit_snapshot.json", "analysis/lane_470_fixture_audit.py"],
         exp="EXP-465-FIXTURE-AUDIT"),
    dict(id="K-INST-85", section="3. Instruments and their limits", lane="471", epistemic="established",
         text="Measured against the noise maximum of the same ciphertext, a planted six-rune key's excess falls from "
              "+5.42 to +6.48 on a clean page to +1.89..+3.99 at five per cent of runes dropped, +0.80..+2.92 at "
              "eight, +1.32..+2.01 at ten, and is gone from twelve per cent up (-0.44 to +0.87, key recovered on one "
              "or two of six runes); above fifteen per cent the noise maximum is set by keys that outscore the true "
              "key itself (-18.37 to -19.61 against -19.82 to -22.36).  So the six-rune sweep is blind, not merely "
              "weakened, on a page that drops more than about eleven per cent of its runes.",
         detail="This sharpens K-INST-53, which put the wall 'past ten per cent' from the score side alone, and it is "
                "the same wall EXP-465 hits from the key side.  The comparison has to be made against a matched "
                "shuffle maximum, never against another page's score: the absolute plant score at twelve per cent and "
                "above (-18.37 to -19.68) sits inside the band the twenty-eight closed blocks' own maxima occupy "
                "(-19.93 to -18.72), so a raw cross-page comparison would read the plant as a corpus-level result.  "
                "What keeps the negatives standing is the corpus's own deletion estimate being low; what would "
                "overturn them is evidence that the body drops more than a rune in nine, and the eight-window screen "
                "of K-INST-54 is the instrument to re-run them with if that ever lands.",
         evidence=["analysis/lane_471_drop_margin_snapshot.json", "analysis/lane_471_drop_margin.py"],
         exp="EXP-466-DROP-MARGIN"),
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
    subprocess.run(LED + ["promote", "--id", "K-OPEN-20", "--to", "open",
                          "--reason", "The campaign has closed pages 16 to 43 - twenty-eight blocks, each a full "
                                      "594 823 321-key sweep, maxima from -19.93 to -18.72 - and page 44 is in "
                                      "flight; twenty-eight of the fifty-six blocks are done."], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
