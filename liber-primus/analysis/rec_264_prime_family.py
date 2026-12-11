"""Record lanes 264-266: the prime-stream family is not the LP2 cipher."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    r = subprocess.run(LED + ["search", tok], capture_output=True, text=True)
    return tok in r.stdout


EXP_CTRL, EXP_A, EXP_B, CLAIM = "EXP-265-PLANTED-PRIME", "EXP-264-PRIMESTREAM-LP2", "EXP-266-PRIME-FAMILY", "K-COR-35"

EXPS = [
    dict(id=EXP_CTRL, lane="265",
         question="Does the sweep in lanes 264/266 actually recover a page enciphered with the AN END generator?",
         method="Encipher 1200 runes of English (KJV) with c = p + (q_i-1) mod 29 starting at prime #3000, then run the "
                "identical sweep over every start among the first 155805 primes, and also with the wrong sign "
                "(analysis/lane_265_planted_control.py).",
         result="The planted start is recovered first: score -2.741 at start 3000, z = 16.7, against a null of -5.207 +- 0.150 and a "
                "runner-up at z = 3.11. The wrong-sign sweep peaks at -4.945 and does not find it. English decodes score about -2.7, "
                "uniform rune noise about -5.2, so the sweep has the sensitivity the negative result needs.",
         verdict="pass",
         artifact="analysis/lane_265_planted_control.py"),
    dict(id=EXP_A, lane="264",
         question="Do the unsolved LP2 pages use the AN END keystream c = p + (q_i-1) mod 29 from any start?",
         method="For each of the six LP2 source files decode with the stream started at every index among the first 155805 primes, "
                "in the variants c-K, c+K, c-q, c+q (K = (q-1) mod 29, q = prime), score with English rune bigrams from KJV and "
                "compare each page's best to the distribution over starts (analysis/lane_264_lp2_prime_scan.py).",
         result="No page reaches an English score. Best full scores per file: p15-22 -4.925 (z 2.99), p23-26 -4.828 (z 4.22), "
                "p27-32 -4.880 (z 3.05), p33-39 -4.928 (z 3.73), p40-53 -5.003 (z 3.13), p54-55 -4.509 (z 4.54), against a null of "
                "about -5.20 +- 0.15. The planted control reaches -2.741, so the z values of up to 4.5 are selection noise over "
                "about 600k starts per page and no page is English.",
         verdict="negative",
         artifact="analysis/lane_264_lp2_prime_scan.py"),
    dict(id=EXP_B, lane="266",
         question="Does any prime sub-sequence drive LP2, beyond the consecutive primes?",
         method="Same validated sweep over seven prime families (consecutive, 1 mod 4, 3 mod 4, twin lower members, super-primes, "
                "safe primes, emirps) with key (p-d) mod 29 for d = 0..3 and both signs, i.e. 56 streams per page "
                "(analysis/lane_266_prime_family_scan.py). A page counts as a hit only above -3.5, the level English reaches.",
         result="No hit. Best per file: -4.948, -4.825, -4.889, -4.914, -4.998, -4.463, all near the -5.2 noise level and far from "
                "-2.74. The whole prime-stream family is therefore excluded for LP2 within the first 1.2M primes.",
         verdict="negative",
         artifact="analysis/lane_266_prime_family_scan.py"),
]


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                     "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                     "--artifact", e["artifact"]]
        subprocess.run(cmd, check=True)

    if not has(CLAIM):
        subprocess.run(LED + [
            "claim", "--id", CLAIM, "--section", "cipher mechanism", "--lane", "266",
            "--epistemic", "bounded",
            "--text",
            "LP2 is not enciphered with a prime stream of the AN END kind: no page decodes to English under (p - d) mod 29 for "
            "d = 0..3 over consecutive primes, 1 mod 4 primes, 3 mod 4 primes, twin primes, super-primes, safe primes or emirps, "
            "from any start among the first 1.2M primes, in either sign.",
            "--detail",
            "The sweep was validated first: a planted page enciphered with the AN END generator is recovered at z = 16.7 while "
            "English scores -2.74 and uniform rune noise -5.2, and every LP2 page stays at or below -4.46. Bounded, not absolute: "
            "it covers start positions and key offsets only, so it does not exclude a prime stream whose start is derived per page "
            "(for example from the page's own numbers or from the 256-byte payload), a stream over the Gematria *values* rather than "
            "the indices, or a prime stream that is one of two layers. Reopen with any of those, or with a longer prime list.",
            "--evidence", "analysis/lane_265_planted_control.py",
            "--evidence", "analysis/lane_264_lp2_prime_scan.py",
            "--evidence", "analysis/lane_266_prime_family_scan.py",
            "--experiment", EXP_A, "--experiment", EXP_B, "--experiment", EXP_CTRL,
        ], check=True)
        print("claim added")

    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
