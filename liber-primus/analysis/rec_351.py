"""Record what the two solved Vigenere pages say about the skip structure, and the real-page decoder control.

K-OPEN-09 (the solved pages' skip structure) and the ladder's control are both addressed by having a real page with a
real key, so they are recorded together.
"""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-364-SKIPRULE", lane="364",
         question="Are the solved pages' interrupters hiding would-be repeats, marking word boundaries, or writing "
                  "plaintext F runes?",
         method="The rig's beam was run on image 03.jpg under DIVINITY and on 14.jpg under FIRFUMFERENFE, giving for "
                "each page the F runes it chose as interrupters and the F runes it rejected as ordinary ciphertext. For "
                "every such position: the characters either side, whether a word separator is adjacent, whether a line "
                "break is adjacent, whether the plaintext or the ciphertext would have carried an adjacent repeat across "
                "the slot, and the plaintext runes either side (analysis/lane_364_interrupters.py). The rejected F runes "
                "are the control: same page, same key, opposite decision.",
         result="Neither repeat-hiding nor plaintext-F survives. On 03.jpg the beam chooses 7 interrupters, and none of "
                "them sits across a plaintext doublet or a ciphertext doublet; on 14.jpg it chooses 2 and the same holds. "
                "What does separate the two sets is position: 4 of 03.jpg's 7 chosen interrupters immediately follow a "
                "word separator, against 1 of the 9 rejected F runes (one-sided Fisher p = 0.038), and one chosen "
                "interrupter sits immediately before a line break. On 14.jpg the single chosen interrupter that touches "
                "a boundary precedes a separator rather than following it. So the hint is that interrupters tend to open a "
                "word, and it rests on seven events on one page - a lead worth carrying, not a rule.",
         verdict="pass", artifact="analysis/lane_364_interrupters.py"),
    dict(id="EXP-365-REALDEC", lane="365",
         question="Handed a real solved page's own keystream, does the ladder's decoder give the page back, as the "
                  "synthetic control of EXP-345 assumes it does?",
         method="For image 03.jpg (key DIVINITY, eight runes) and 14.jpg (key FIRFUMFERENFE, thirteen), build the "
                "keystream with ciphers.repeat_key, run the identical two-draw decoder the five- and six-rune ladders "
                "use (lane_318_four_keys.dp_key, key length free, repair rate 0.775, beam 6), and measure the overlap of "
                "its path with the rig's own plaintext for the page. Control: the same page and decoder under a random "
                "key of the same length (analysis/lane_365_decoder_on_real.py).",
         result="It gives the page back. 03.jpg: 0.856 of the plaintext with the true key against 0.198 with a wrong "
                "eight-rune key, scores -3.0851 against -4.1235. 14.jpg: 0.959 against 0.254, scores -2.8557 against "
                "-4.0752. The failure mode is local and visible: the decode is exact to the page's first interrupter and "
                "drifts afterwards, because dp_key models repairs (a repeat suppressing a draw) and not interrupters (a "
                "rune carrying nothing), so the real-page control confirms the ladder's screen while marking where its "
                "mechanism is incomplete.",
         verdict="pass", artifact="analysis/lane_365_decoder_on_real.py"),
]

CLAIMS = [
    dict(id="K-COR-74", section="1. Corpus and transcription", lane="364", epistemic="bounded",
         text="The solved pages' interrupters are not explained by repeat-hiding or by writing plaintext F runes, and "
              "what is left is a weak positional hint: they tend to open a word.",
         detail="On 03.jpg the rig's beam chooses 7 of 16 F runes as interrupters, none of them across a plaintext "
                "doublet or a ciphertext doublet, and 4 of the 7 immediately follow a word separator against 1 of the 9 "
                "rejected F runes (one-sided Fisher p = 0.038); one also precedes a line break. On 14.jpg, 2 of 5 are "
                "chosen and one of those precedes a separator. The repeat-hiding hypothesis mattered because it would "
                "have made the corpus's anti-repeat property (K-COR-16, K-COR-68) a property of the skip rule rather "
                "than of the cipher - it is excluded. Seven events on one page leave K-OPEN-09 open with a sharper "
                "question: an interrupter that opens a word is a word-initial marker, and the pages' separators already "
                "mark those, so a decoder needs to know when the marker is redundant.",
         evidence=["analysis/lane_364_interrupters.py"], exp="EXP-364-SKIPRULE"),
    dict(id="K-INST-24", section="instruments, bars and calibration", lane="365", epistemic="established",
         text="The ladder's decoder recovers real solved pages at their true keys - 0.856 and 0.959 of the plaintext "
              "against 0.198 and 0.254 for a wrong key of the same length - so its negatives do not rest on the "
              "synthetic control alone, and its blind spot is local rather than global.",
         detail="03.jpg under DIVINITY: 0.856 overlap and score -3.0851, control -4.1235; 14.jpg under FIRFUMFERENFE: "
                "0.959 and -2.8557, control -4.0752. The decode is exact up to the page's first interrupter and drifts "
                "after it, because dp_key models a repeat that suppresses a draw and not a rune that carries nothing, so "
                "the gap is the interrupters exactly. That is the honest reading of the five- and six-rune negatives: on "
                "a page whose construction is periodic-key-plus-interrupters, the decoder finds the right key but loses "
                "part of the text, so a candidate would be seen and a perfect decode would not be.",
         evidence=["analysis/lane_365_decoder_on_real.py"], exp="EXP-365-REALDEC"),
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
