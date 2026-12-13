"""Record lane 537: the redraw reading is inside the advance decoder, and what is left of the 0.62 re-screen row."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-537-REDRAW", lane="537",
         question="The settled map describes the suppression as a redraw while every search here is built on the advance "
                  "reading. Does the advance decoder recover a redraw corpus, or is this a real hole in the search?",
         method="Encipher English text at 240 and 400 runes by redraw_encode - key aligned, the colliding rune redrawn "
                "from the other 28 at probability 0.8, 0.5 and 0.0 - on six streams, then decode with decode_stream2, the "
                "advance instrument this tree uses, against the text actually written. Controls: the same streams under "
                "the advance encoder, which the instrument must recover exactly and with the planted repair count; and "
                "the same decode with the stream shifted one rune, as the misalignment band.",
         result="36 of 36 redraw plants recover at 1.0000 with the chosen repair count at 0 (max 0), score band "
                "-11.5505 to -11.0371 against a shifted-stream band of -12.0930 to -11.3647. The advance control "
                "recovers 3 of 3 at 1.0000 and finds exactly the planted repairs (13, 8, 3). The redraw decode is the "
                "zero-repair path, which the advance decoder takes whenever it is right.",
         verdict="pass", artifact="analysis/lane_537_redraw_subsume.json"),
]

CLAIMS = [
    dict(id="K-INST-184", section="3. Instruments and their limits", lane="537", epistemic="established",
         text="The redraw reading of the suppression is not a hole in the search: its decode is the zero-repair path, and "
              "the advance decoder this tree uses takes that path whenever it is right. Thirty-six redraw plants - key "
              "aligned, the colliding rune redrawn at probabilities 0.8, 0.5 and 0.0, two lengths, six streams - all "
              "recover at 1.0000 with the chosen repair count at zero and score between -11.5505 and -11.0371, against "
              "-12.0930 to -11.3647 for the same decode with the stream shifted one rune. The advance control recovers "
              "3 of 3 and finds exactly its planted repairs.",
         detail="This closes the plan's oldest I1 row, which had been carried as 'the retention number cannot tell "
                "advance from redraw, and the two decoders differ on the ~2.8 % of positions that are erasures under one "
                "and recoverable under the other, so a positive would not survive the wrong decoder'. The reasoning was "
                "right about the mechanism and wrong about the search: because redraw keeps the key aligned, the advance "
                "decoder's path space contains the redraw decode as its all-zero path, so a positive would survive. What "
                "the fork still costs is authorship, not detection - under redraw about a fifth of the author's repeats "
                "are replaced runes, so a redraw page decodes to clean plaintext that differs from the manuscript in "
                "2-3 % of positions, which is why the hit criterion must stay a near-plant band rather than an exact "
                "match. The residual honestly left open is the reverse direction: a page enciphered by advance can only "
                "be read by a decoder that is allowed to advance, which is what K-INST-138 and K-INST-147 provide.",
         evidence=["analysis/lane_537_redraw_subsume.py", "analysis/lane_537_redraw_subsume.json"], exp="EXP-537-REDRAW"),
    dict(id="K-INST-185", section="3. Instruments and their limits", lane="507", epistemic="established",
         text="Of the 0.62 re-screen the plan carried as 'verified not done', one half is already recorded and the other "
              "half cannot be done from the artifact. The done half: K-INST-154 screens all 56 unsolved blocks both as "
              "ciphertext and decoded with the stored keys of lengths twelve, fourteen and fifteen, and reads 0.0068 "
              "worst-case window passes against 4.4 to 12.4 per cent for genuine plaintext. The impossible half: "
              "lane_507_wordscreen.json stores one hundred forty-two rows of length, page and shared-run and no key "
              "material and no decoded text, so those candidates cannot be put through the stronger recognizer without "
              "regenerating them from lane 489.",
         detail="The defect is a class, not a file: an artifact that records a verdict without the object it judged "
                "cannot be re-screened when the instrument improves, and this map has just improved its instrument once "
                "(K-INST-152, 0.408 to 0.621). Storing the key and the decode costs kilobytes; regenerating a six-rune "
                "sweep to answer a question the sweep already answered costs the sweep. Recorded rather than repaired in "
                "place because the honest repair is to change what future lanes write, not to backfill one artifact with "
                "keys reconstructed from a different run.",
         evidence=["analysis/lane_507_wordscreen.json", "analysis/lane_523_pagescreen.json",
                   "analysis/lane_523_pagescreen.py"], exp="EXP-537-REDRAW"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                              "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                              "--lane", str(e["lane"])], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    subprocess.run(LED + ["check"], check=True)


if __name__ == "__main__":
    main()
