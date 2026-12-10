"""Lane 66 (audit check) -- does the REWRITE mechanism rescue the running-keytext class?

An external reading of this project says the keytext closure has to be reworded from "by mechanism" to
"by exhaustion", because round12/D1_redteam showed that a soft anti-repeat *rewrite* of the output keeps the
key synced 1:1, so the existing beam decoder does recover a rewrite-enciphered running key (-4.45..-4.70
against a ~200-text null envelope of -5.75..-5.88).  If that is right, the closure rests on ~200 texts of
coverage, and R26-B (3 of 9 pages) leaves a hole.

There is a cheaper and stronger question, and it does not involve a decoder at all: what marginal
distribution does a running-keytext construction *produce*?  Under either transition mechanism the cipher
symbol is `C_i = (P_i + K_i) mod 29` at every position that is not rewritten, and a rewrite touches ~0.7 %
of positions.  So the convolution of two natural-language distributions is what the construction emits, and
its IoC does not depend on whether repeats are skipped or rewritten.

Measured here with the project's own `encipher_rewrite` and `encipher_keyskip` from round12/D1_redteam, on
their plaintext and their four keytexts, then at full corpus length for a tight estimate.

Read the skip arm first: it is the same construction with the other mechanism, and both must give the same
marginal.  If they do, the class is excluded by a statistic that neither mechanism can move.

Usage: py -3 lane66_keytext_marginal.py
"""
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (os.path.join(ROOT, "src"), ROOT, os.path.join(ROOT, "analysis"),
          os.path.join(ROOT, "analysis", "campaign18_skip"),
          os.path.join(ROOT, "analysis", "round12", "D1_redteam")):
    if p not in sys.path:
        sys.path.insert(0, p)

import rewrite_gate as RG                                    # noqa: E402
from skipdecode import eng_to_idx                            # noqa: E402

N = 29
OBS = 0.9999          # 29 * IoC of the corpus (lane 63, nil sd 0.0004)


def ioc29(seq):
    n = len(seq)
    if n < 2:
        return 0.0
    c = [0] * N
    for x in seq:
        c[x] += 1
    return N * sum(v * (v - 1) for v in c) / (n * (n - 1))


def dbl(seq):
    return sum(1 for i in range(1, len(seq)) if seq[i] == seq[i - 1]) / (len(seq) - 1)


def load_keytext(name):
    return eng_to_idx(open(os.path.join(ROOT, "data", "keys", name),
                           encoding="utf-8", errors="ignore").read())


def main():
    plain = ("BELIEVE NOTHING FROM THIS BOOK EXCEPT WHAT YOU KNOW TO BE TRUE TEST THE "
             "KNOWLEDGE FIND YOUR TRUTH EXPERIENCE YOUR DEATH DO NOT EDIT OR CHANGE THIS BOOK "
             "OR THE MESSAGE WITHIN EITHER THE WORDS OR THEIR NUMBERS FOR ALL IS SACRED THE "
             "INSTAR EMERGES AND THE PILGRIM WALKS THE PATH OF THE CIRCUMFERENCE UNTO THE END")
    P = eng_to_idx(plain)
    keytexts = [k for k in ("mabinogion.txt", "runepoem_translit.txt", "self_reliance.txt",
                            "solved_plaintext.txt", "thematic.txt", "words_expanded.txt")
                if os.path.exists(os.path.join(ROOT, "data", "keys", k))]
    offsets = (137, 4096)

    print(f"their plaintext {len(P)} runes; corpus 29*IoC = {OBS:.4f}\n")
    print(f"  {'keytext':22s} {'off':>5s} {'mech':8s} {'doublets':>9s} {'29*IoC':>8s}")
    vals = {"skip": [], "rewrite": []}
    for kt in keytexts:
        K = load_keytext(kt)
        for o in offsets:
            if len(K) < o + len(P) + 40:
                continue
            C, sk, _ = RG.encipher_keyskip(P, K[o:], sign=-1, supp=0.83, seed=o + 7)
            vals["skip"].append(ioc29(C))
            print(f"  {kt:22s} {o:5d} {'skip':8s} {100*dbl(C):8.2f}% {ioc29(C):8.4f}")
            C, nrw = RG.encipher_rewrite(P, K[o:], sign=-1, supp=0.83, seed=o + 7)
            vals["rewrite"].append(ioc29(C))
            print(f"  {kt:22s} {o:5d} {'rewrite':8s} {100*dbl(C):8.2f}% {ioc29(C):8.4f}"
                  f"   ({nrw} rewrites)")

    # full length, so the estimate is tight enough to compare with the corpus's own
    print("\n  at corpus length (12,956), concatenating the four keytexts and a long English plaintext:")
    rng = random.Random(3301)
    Kbig = []
    for kt in keytexts:
        Kbig.extend(load_keytext(kt))
    while len(Kbig) < 40000:
        Kbig.extend(Kbig)
    src = eng_to_idx(open(os.path.join(ROOT, "data", "keys", "self_reliance.txt"),
                          encoding="utf-8", errors="ignore").read())
    Pbig = (src * (12956 // max(1, len(src)) + 1))[:12956]
    for mech, enc in (("skip", RG.encipher_keyskip), ("rewrite", RG.encipher_rewrite)):
        out = []
        for r in range(8):
            off = rng.randrange(0, 4000)
            res = enc(Pbig, Kbig[off:], sign=-1, supp=0.83, seed=off + 3)
            C = res[0]
            out.append(ioc29(C))
        m, sd = statistics.fmean(out), statistics.pstdev(out)
        print(f"    {mech:8s} 29*IoC = {m:.4f} +- {sd:.4f} over 8 draws, "
              f"doublets {100*dbl(C):.2f}%")
        print(f"             corpus is {OBS:.4f}: separation "
              f"{(m - OBS) / max(sd, 1e-9):+.1f} sample sd, {(m - OBS) / 0.0004:+.0f} sigma "
              f"against the corpus's own null")

    print("\n  the same construction with a UNIFORM key stream, for contrast:")
    Kuni = [rng.randrange(N) for _ in range(30000)]
    C = [(p + k) % N for p, k in zip(Pbig, Kuni)]
    print(f"    uniform key  29*IoC = {ioc29(C):.4f}  (this is the OTP class, which is what the corpus")
    print(f"                 matches: 0.9999)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
