"""Record lanes 272-273: the complete AN END generator (with F-escape) and LP2."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-273-ESCAPE-CTRL", lane="273",
         question="Does the F-escape decoder used against LP2 actually recover a page built with that rule?",
         method="Encipher 1500 runes of English with c = p + (q_s-1) mod 29 and the rule that a plaintext F is written literally and "
                "consumes no prime (61 such runes), decode it with the DP of lane 272, then decode the real AN END page from its "
                "ciphertext alone with the same code (analysis/lane_273_escape_control.py).",
         result="Planted: English scores -2.7435 and the decoder returns -2.7425, i.e. the page is recovered. Real AN END page: the "
                "decoder returns -2.7712 for all 85 runes without being told the plaintext or where the escape is. Both are English "
                "level, against -5.2 for uniform noise.",
         verdict="pass", artifact="analysis/lane_273_escape_control.py"),
    dict(id="EXP-272-ESCAPE-LP2", lane="272",
         question="Do the unsolved LP2 pages use the complete AN END generator, that is with the F-escape rule?",
         method="Decode each of the six LP2 files with the escape-aware DP (state = stream offset and previous rune; an escape is "
                "the zero-cost branch taken when the ciphertext rune is F), stream started at prime 0 as the AN END page itself does, "
                "and score with the English bigram table (analysis/lane_272_escape_lp2.py). The decoder is validated in "
                "EXP-273-ESCAPE-CTRL, where it recovers both a planted page and the real AN END page.",
         result="No page is English. Decoded scores: p15-22 -4.75, p23-26 -4.75, p27-32 -4.79, p33-39 -4.86, p40-53 -4.76, "
                "p54-55 -4.97, against -2.74 for the validated English level. The pages are not enciphered with the complete "
                "AN END generator from the start of the prime stream.",
         verdict="negative", artifact="analysis/lane_272_escape_lp2.py"),
]

CLAIM = dict(id="K-COR-38", section="cipher mechanism", lane="272", epistemic="established",
             text="The AN END page is fully explained by c = p + (q_s - 1) mod 29 over consecutive primes with one extra rule: a "
                  "plaintext F is written literally and consumes no prime. With that rule the page enciphers 85 of 85 runes.",
             detail="Stanza 1 (45 runes) takes keys 0..44 with no escapes, because its text contains no F. Stanza 2 (40 runes) takes "
                    "keys 45..83 and contains exactly one F, the F of OF at position 11: the page writes F there unshifted and the "
                    "stream does not advance, which reproduces its ciphertext exactly, 40 of 40. The whole page therefore consumes 84 "
                    "primes for 85 runes, and the single deviating rune left open in K-COR-34 is closed. The rule is the community's "
                    "'F-skip' and matches the published totient-cipher description of this page; the evidence here is independent, "
                    "derived from the ciphertext and the known English alone. Consequence for the search: any port of this generator "
                    "to another page must include the escape branch, and plain-stream sweeps of LP2 (K-COR-35, K-COR-37) were blind "
                    "to it, which is why EXP-272-ESCAPE-LP2 re-tests the family with the complete rule.",
             evidence=["analysis/lane_272_escape_lp2.py", "analysis/lane_273_escape_control.py"],
             exps=["EXP-272-ESCAPE-LP2", "EXP-273-ESCAPE-CTRL"])


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    if not has(CLAIM["id"]):
        cmd = LED + ["claim", "--id", CLAIM["id"], "--section", CLAIM["section"], "--lane", CLAIM["lane"],
                     "--epistemic", CLAIM["epistemic"], "--text", CLAIM["text"], "--detail", CLAIM["detail"]]
        for ev in CLAIM["evidence"]:
            cmd += ["--evidence", ev]
        for e in CLAIM["exps"]:
            cmd += ["--experiment", e]
        subprocess.run(cmd, check=True)
    else:
        print("claim present")
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
