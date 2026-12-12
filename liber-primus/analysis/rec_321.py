"""Record lane 321: the page's own first line as its key."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-321-FIRST-LINE-KEY", lane="321",
         question="Is the short first line that opens every unsolved page the key for that page?",
         method="Four variants of the page's own first line - rune indices, Gematria values mod 29, and each read backwards "
                "- used as a repeating key, the whole page decoded by the repair-aware two-draw decoder and judged by "
                "adjacency; controls are English plaintext enciphered with real first lines of 24, 23 and 17 runes "
                "(analysis/lane_321_first_line_key.py).",
         result="No. Across all sixty unsolved pages and all four variants no candidate carries an adjacent pair of dictionary "
                "words, and the best score is -3.7546 against about -2.7 to -3.05 for a real decode. The controls hold: with "
                "real English and a real first line as the key the decoder returns 0.924 to 0.978 of the text "
                "(ACOANBURNGALESSONTHEPASTEREXP...). A first version of the lane used an unsolved page as the control's "
                "plaintext and scored -5.3, which measured nothing - that page is not English - and the control was rebuilt.",
         verdict="negative", artifact="analysis/lane_321_first_line_key.py"),
]

CLAIMS = [
    dict(id="K-COR-66", section="cipher mechanism", lane="321", epistemic="bounded",
         text="The short first line of an unsolved page is not that page's key: neither its rune indices nor its Gematria "
              "values mod 29, forwards or backwards, decrypt the page.",
         detail="EXP-321-FIRST-LINE-KEY. The idea was worth testing because the master transcription delimits lines "
                "explicitly and every unsolved page opens with a short one (17 to 24 runes, then a gap), and because this "
                "author's keys are drawn from his own text - the Vigenere pages are keyed FIRFUMFERENFE, AN END by the "
                "consecutive primes. Nothing on the map had used the page's own furniture as key material. With controls at "
                "0.924 to 0.978 recovery, all sixty pages come back with no adjacent dictionary words. Bounded: the "
                "first-line idea is dead in these four shapes, not every way a page could supply its own key (a first word, a "
                "gematria sum, a first line combined with the page number).",
         evidence=["analysis/lane_321_first_line_key.py", "analysis/lane_321_first_line_key.json"],
         exp="EXP-321-FIRST-LINE-KEY"),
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
