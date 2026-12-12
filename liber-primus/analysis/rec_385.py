"""Record the repair fix: the sweep reports a key stream, so the repair has to search the page's rotation."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-419-ROTREPAIR", lane="419",
         question="Why did the repair stage return no interrupters on the full-space plant, and does searching the "
                  "rotation fix the reading?",
         method="The screen is phase-free - every window picks its own phase of the key - so the key it reports is the "
                "key stream, not the phase the page starts on, and lane 417 handed that key to lane 388's interrupter "
                "search at rotation zero.  On the plant of EXP-418 (key OWJBDC, interrupters 3, 12, 26, 40) both the "
                "planted key and the sweep's winner are decoded at all six rotations and at every subset of the page's "
                "nine F runes, scored by the mixture quadgram and compared rune for rune with the cleartext "
                "(analysis/lane_420_identify.py, analysis/repair.py).",
         result="Rotation was the whole fault.  At rotation zero the winner decodes to coverage 0.222 with no skips; with "
                "the rotation free, the same winner key at rotation three and the planted key at rotation five both give "
                "the identical reading - quad -11.1070, skips 12, 26, 40, 0.941 of the page's runes right - and every "
                "misaligned candidate sits 2.4 quadgram units lower, at -13.5 to -13.9.  The repair now searches "
                "rotation and the sweep's stage four calls it, so a page found by lane 417 comes out readable instead of "
                "raw.",
         verdict="pass", artifact="analysis/repair.py"),
    dict(id="EXP-420-IDENTIFY", lane="420",
         question="Once the rotation is free, can the repair say which F runes of a page were the interrupters?",
         method="Every rotation and every one of the 512 subsets of the plant's nine F runes is decoded and scored, and "
                "each candidate is compared rune for rune with the cleartext the plant was built from - so the answer is "
                "read off against the truth rather than inferred from the score "
                "(analysis/lane_420_identify.py).",
         result="Only up to the alignment's equivalence class.  The truth, rotation zero with skips 3, 12, 26 and 40, is "
                "second on the objective at -11.1163, nine thousandths behind a candidate that differs only by which "
                "single rune carries the injected F; four candidates lie within 0.1 of the leader and all four agree with "
                "the cleartext on at least 0.9 of its runes.  On rune agreement the truth is first at 0.957.  So the "
                "objective identifies the alignment, and inside one alignment the choice of skip set costs a rune or two "
                "and never the reading - which is a property of a plant whose interrupters stand in for plaintext runes, "
                "and not of the book, where an interrupter is the plaintext F itself and only the true set decodes "
                "without inventing a letter.",
         verdict="pass", artifact="analysis/lane_420_identify.json"),
]

CLAIMS = [
    dict(id="K-INST-49", section="3. Instruments", lane="419", epistemic="established",
         text="A phase-free screen reports the key stream and not the page's phase, so the repair stage has to search "
              "the rotation: on the full-space plant rotation zero returned no interrupters and coverage 0.222, while "
              "the same winner key at rotation three reads 0.941 of the page.",
         detail="The screen lets every window choose its own phase (K-INST-33, K-INST-41), which is what makes it "
                "survive an interrupter, and that is exactly why the key it reports is only defined up to a rotation. "
                "Lane 417 passed that key to lane 388's interrupter search at rotation zero, so the decode was one key "
                "step out from the first rune and no choice of skips could repair it: the plant's page came back as "
                "garbage with an empty skip set.  Searching the rotation (analysis/repair.py) gives the plant's English "
                "at quad -11.1070 against -13.5 to -13.9 for a misaligned candidate, and stage four of lane 417 now calls "
                "it.  Instrument note for the map: any future use of a phase-free screen must pass the freedom on to "
                "whatever reads its output.",
         evidence=["analysis/repair.py", "analysis/lane_420_identify.json"], exp="EXP-419-ROTREPAIR"),
    dict(id="K-INST-50", section="3. Instruments", lane="420", epistemic="established",
         text="Inside one alignment the interrupter set is not identifiable: on the plant four (rotation, skip) pairs lie "
              "within 0.1 quadgram units and all read the page, the true set second by 0.009 but first on rune agreement "
              "at 0.957.",
         detail="Brute force over six rotations and the 512 subsets of the plant's nine F runes, compared against the "
                "cleartext it was built from.  An interrupter that replaces a plaintext rune costs one letter and one key "
                "step, so skipping it or not, compensated by a rotation, leaves every later position aligned: the pair "
                "is degenerate and the objective can only rank the alignment.  What that means for the book: on a real "
                "page an interrupter is the plaintext F written bare (K-COR-76), so a wrong skip set invents a letter and "
                "is visible, and the objective separates it; on a page whose interrupters displace a plaintext rune the "
                "repair should be read for its text and not for its skip set.",
         evidence=["analysis/lane_420_identify.json"], exp="EXP-420-IDENTIFY"),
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
