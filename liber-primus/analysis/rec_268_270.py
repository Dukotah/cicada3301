"""Record lanes 268-270: payload rotations, keyless/constant streams, the filter."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-268-PAYLOADROT", lane="268",
         question="Is the 256-byte payload the repeating key of LP2, at some rotation?",
         method="Apply analysis/pp49_51/canon_256.bin mod 29 as a period-256 key at every one of its 256 rotations, both signs, "
                "to each of the six unsolved LP2 files, scoring with the validated English rune-bigram table; then repeat the whole "
                "sweep on English enciphered with the same key at rotation 137 (analysis/lane_268_payload_key_scan.py). "
                "This replaces the lag-256 autocorrelation test of K-EX-28, which cannot detect a periodic key.",
         result="The control recovers rotation 137 exactly (score -2.743, sign -1). No LP2 page comes close: best scores "
                "-5.014 (p15-22), -4.954 (p23-26), -5.017 (p27-32), -5.017 (p33-39), -5.079 (p40-53), -4.731 (p54-55), all at the "
                "noise level. The payload is not the block's repeating key.",
         verdict="negative", artifact="analysis/lane_268_payload_key_scan.py"),
    dict(id="EXP-269-KEYLESS-CONST", lane="269",
         question="Does LP2 fall to a keyless transform of its own ciphertext, or to a constant-digit stream?",
         method="Seven parameter-free transforms scored directly (first differences, second differences, running sum, lag-1 sum, "
                "c +- index, c - index^2), then twelve streams from pi, e, sqrt2, phi and the digits of the primes and of the prime "
                "gaps in single-digit and digit-pair encodings, swept over every start with both signs "
                "(analysis/lane_269_keyless_constants.py).",
         result="No keyless transform and no constant stream gives English. Best per file -4.82 to -5.02 for the constant streams "
                "(largest z 5.13 on the 308-rune p54-55, i.e. small-sample noise), and the best keyless transform per file is "
                "-5.04 to -5.15. Against the -2.74 of the planted English control, nothing is a decode.",
         verdict="negative", artifact="analysis/lane_269_keyless_constants.py"),
    dict(id="EXP-270-ANEND-FILTER", lane="270",
         question="Does the AN END encipherment avoid adjacent repeated runes, i.e. is there a redraw (F-skip) filter?",
         method="Use the one page with exact plaintext, ciphertext and key (K-COR-34) and look for adjacent equal runes in each "
                "layer, and for a skipped prime at those positions (analysis/lane_270_anend_filter.py).",
         result="The plaintext has two adjacent doublets (E at positions 14 and 23, from DEEP and THERE EXISTS) and the key stream "
                "steps normally there (13 -> 17 and 24 -> 1, ordinary steps of the prime-residue sequence, no redraw). The "
                "ciphertext has adjacent doublets of its own (W W at 16, D D at 25). So neither a plaintext-repeat filter nor a "
                "ciphertext-repeat filter operates on this page. The stream over stanza 1 is strictly consecutive, 45 of 45.",
         verdict="negative", artifact="analysis/lane_270_anend_filter.py"),
]

CLAIMS = [
    dict(id="K-COR-36", section="cipher mechanism", lane="270", epistemic="established",
         text="The AN END encipherment has no repeat-avoiding filter: repeated runes are written as they come, in both layers.",
         detail="The page is the only place where plaintext, ciphertext and key are all known exactly. Its plaintext carries "
                "adjacent doublets at positions 14 and 23 (E in DEEP and in THERE EXISTS) and the key stream passes through them "
                "with the ordinary consecutive-prime steps 13 -> 17 and 24 -> 1, i.e. no prime was redrawn. The ciphertext carries "
                "adjacent doublets of its own (W W at 16, D D at 25), so a filter on the written runes is excluded as well. The "
                "'F-skip' reading of LP2 therefore cannot be the source of the book's low doublet rate; that deficit must come "
                "from the source and from transcription, which is what K-COR-31 to K-COR-33 already measured.",
         evidence=["analysis/lane_270_anend_filter.py"], exp="EXP-270-ANEND-FILTER"),
    dict(id="K-COR-37", section="cipher mechanism", lane="269", epistemic="bounded",
         text="LP2 is not a keyless-stream cipher: no page decodes under a parameter-free transform of its own ciphertext, nor "
              "under the digit streams of pi, e, sqrt2, phi, the primes or the prime gaps, from any start.",
         detail="Seven parameter-free transforms (differences, running sum, index offsets) and twelve digit streams of about "
                "24000 positions each were swept with the detector validated in EXP-265-PLANTED-PRIME, where the planted page "
                "scores -2.74 and noise -5.2. Everything stays at or below -4.73. Bounded: the streams are taken from the start "
                "of each expansion with every start offset, so a page that starts at a translation of the digits (a fixed skip "
                "plus per-page shift), or a two-layer construction, is not excluded.",
         evidence=["analysis/lane_269_keyless_constants.py"], exp="EXP-269-KEYLESS-CONST"),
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
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", c["lane"],
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["attach", "--id", "K-OPEN-15", "--evidence", "analysis/lane_268_payload_key_scan.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
