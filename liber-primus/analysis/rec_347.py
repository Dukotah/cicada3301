"""Record lane 347: post-hoc register metrics cannot repair the blind spot, and one register cannot be searched at all."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-347-REGISTER", lane="347",
         question="Can the blind spot measured in EXP-346-NONPROSE be repaired by scoring a candidate on a register "
                  "metric - entropy or alphabet size - instead of on the English bigram model?",
         method="Five 240-rune plaintexts (prose, digits of pi, primes as a number list, the hex digits of a SHA-512, "
                "totients) were enciphered with a known four-rune key under the repair model and the true key was ranked "
                "against 299 random keys by three objectives computed on the decoded text: mean rune-bigram "
                "log-probability, minus the per-symbol entropy, and minus the number of distinct runes "
                "(analysis/lane_347_register.py).",
         result="Post-hoc metrics do not repair it, and the reason is visible in the numbers. Prose comes back at rank 1 "
                "under all three. The number lists do not: pi ranks 36 (english), 123 (low-entropy), 80 (alphabet); primes "
                "148 / 240 / 145; hex 152 / 73 / 109; totients 184 / 83 / 34 - against only 299 candidates. The cause is "
                "not the metric but where it is applied: the decoder optimises the English bigram score, so with a wrong "
                "key it manufactures degenerate text, and the true number-list decode is then *less* extreme than the "
                "fake ones - for primes the truth has entropy 3.237 against an impostor's 3.103, and 29 distinct runes "
                "against an impostor's 25.",
         verdict="negative", artifact="analysis/lane_347_register.py"),
]

CLAIM = dict(
    id="K-INST-22", section="instruments, bars and calibration", lane="347", epistemic="established",
    text="The blind spot on number lists cannot be repaired by measuring the decode: entropy and alphabet size, applied "
         "after a decoder that optimises English, rank a true number-list key 34 to 240 of 299 where the English score "
         "ranks it 36 to 184. A register-aware instrument has to put the register model inside the decoding, not after "
         "it.",
    detail="EXP-347-REGISTER. The mechanism is measurable rather than argued: a wrong key decoded by the English-"
           "optimising dynamic program produces manufactured, degenerate text, so the true decode of a number list is "
           "less extreme than the fakes - entropy 3.237 against 3.103 for primes, 29 distinct runes against 25. One "
           "register is worse than all of this: a plaintext whose content is a uniform list mod 29 (the primes mod 29 "
           "plant uses all twenty-nine runes) is information-theoretically indistinguishable from noise, so no statistic "
           "can ever find it and the only route is to hypothesise the exact stream, which is what K-COR-56 and K-EX-13 "
           "did for the totient and prime streams.",
    evidence=["analysis/lane_347_register.py", "analysis/lane_347_register.json"],
    exp="EXP-347-REGISTER")

AMEND_INST21 = (" Sharpened by EXP-347-REGISTER: the blindness is not uniform across registers. A plaintext that is a "
                "uniform list mod 29 (the primes, the totients, both using the whole alphabet) cannot be found by any "
                "statistic at all - only by hypothesising the exact stream, which K-COR-56 and K-EX-13 did. A plaintext "
                "with a restricted alphabet (hex digits, decimal digits) is in principle detectable, but not by scoring "
                "entropy or alphabet size after an English-optimising decode (K-INST-22).")

AMEND_OPEN21 = (" Narrowed by EXP-347-REGISTER and K-INST-22: appending register metrics to the existing decoder does "
                "not work (the true number-list key ranks 34-240 of 299), because the decoder itself manufactures "
                "low-entropy text for wrong keys. What would be needed is a decoder whose objective *is* the register "
                "model - the alphabet-collapse prior inside the dynamic program - and for uniform-mod-29 lists not even "
                "that would help. So this open item now carries a warning rather than an invitation.")


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    if not has(CLAIM["id"]):
        cmd = LED + ["claim", "--id", CLAIM["id"], "--section", CLAIM["section"], "--lane", str(CLAIM["lane"]),
                     "--epistemic", CLAIM["epistemic"], "--text", CLAIM["text"], "--detail", CLAIM["detail"],
                     "--experiment", CLAIM["exp"]]
        for ev in CLAIM["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    else:
        print("present", CLAIM["id"])
    with open(LEDGER, encoding="utf-8") as fh:
        lines = fh.readlines()
    out, hit = [], 0
    for line in lines:
        rec = json.loads(line) if line.strip() else None
        if rec and rec.get("id") == "K-INST-21":
            rec["detail"] = rec.get("detail", "").split(" Sharpened by EXP-347-REGISTER")[0] + AMEND_INST21
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            hit += 1
        elif rec and rec.get("id") == "K-OPEN-21":
            rec["detail"] = AMEND_OPEN21
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            hit += 1
        out.append(line)
    with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
        fh.writelines(out)
    os.replace(LEDGER + ".tmp", LEDGER)
    print("amended", hit)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
