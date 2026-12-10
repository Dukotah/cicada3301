"""q4: the part of the Voynichese method lane 27 did not do -- context, conditioned on position.

Kinnison (Cryptologia, September 2026) reports two things about Voynichese that a verbose substitution
cipher from a Latin source reproduces and natural or artificial languages do not: a *positional* collapse
of entropy inside the word, and a small dBPC -- the marginal gain from context of a higher order.  Lane 27
tested only the monogram half of that, and it did so with a plant that can fire (real KJV words): LP2's
within-word positional chi-square landed inside the shuffle null.  The order-1 half was never measured,
and it is the half that separates "no positional structure" from "positional structure that is
contextual rather than marginal".

The measurement here avoids plug-in entropy bias by construction: a held-out cross-entropy.  Words are
split into train and test; the conditional law is estimated on train and evaluated on test, so nothing is
rewarded for having many parameters.

  CE0 = -log p(x_i | position class)             estimated on train, scored on test
  CE1 = -log p(x_i | x_{i-1}, position class)
  dBPC = CE0 - CE1                               bits per rune; positive means context helps

Read only if the plant separates: real English words, cut to the corpus's own length profile, must show a
markedly larger dBPC than the shuffle null, and the shuffle null must sit near zero.

Usage: py -3 lane_bpc_positional.py [reps]
"""
import collections
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lane_positional_entropy import load_words, index          # noqa: E402
from lane_pos_entropy3 import kjv_words                        # noqa: E402

M = 29
ALPHA = 0.5


def cls(i, L):
    if L == 1:
        return "only"
    if i == 0:
        return "first"
    if i == L - 1:
        return "last"
    return "inner"


def pairs(words, half):
    """(prev, cur, class) triples from the chosen half of the word list."""
    out = []
    for k, w in enumerate(words):
        if (k % 2 == 0) != (half == "train"):
            continue
        L = len(w)
        for i in range(1, L):
            out.append((w[i - 1], w[i], cls(i, L)))
    return out


def fit(train):
    cnt0 = collections.defaultdict(lambda: [0] * M)                 # class -> counts
    cnt1 = collections.defaultdict(lambda: [[0] * M for _ in range(M)])
    for a, b, c in train:
        cnt0[c][b] += 1
        cnt1[c][a][b] += 1
    return cnt0, cnt1


def cross_entropy(model, test):
    cnt0, cnt1 = model
    tot0 = tot1 = 0.0
    n = 0
    for a, b, c in test:
        row = cnt0[c]
        s = sum(row) + ALPHA * M
        tot0 -= math.log2((row[b] + ALPHA) / s)
        row = cnt1[c][a]
        s = sum(row) + ALPHA * M
        tot1 -= math.log2((row[b] + ALPHA) / s)
        n += 1
    return tot0 / n, tot1 / n


def measure(words):
    tr, te = pairs(words, "train"), pairs(words, "test")
    if not te:
        return None
    ce0, ce1 = cross_entropy(fit(tr), te)
    return ce0, ce1, ce0 - ce1


def measure_class(words, want):
    """dBPC restricted to one position class -- the Voynich claim is about the medial position."""
    tr = [t for t in pairs(words, "train") if t[2] == want]
    te = [t for t in pairs(words, "test") if t[2] == want]
    if len(tr) < 50 or len(te) < 50:
        return None
    cnt0 = collections.defaultdict(lambda: [0] * M)
    cnt1 = collections.defaultdict(lambda: [[0] * M for _ in range(M)])
    for a, b, c in tr:
        cnt0[c][b] += 1
        cnt1[c][a][b] += 1
    ce0, ce1 = cross_entropy((cnt0, cnt1), te)
    return ce0, ce1, ce0 - ce1, len(te)


def main():
    reps = 200
    if len(sys.argv) > 1:
        reps = int(sys.argv[1])
    path = os.path.join(HERE, "..", "data", "krisyotam_runes.txt")
    words = load_words(path)
    idx, _ = index(words)
    lens = [len(w) for w in idx]
    kj = os.path.join(HERE, "..", "data", "kjv.txt")

    base = measure(idx)
    print(f"corpus: {len(idx)} printed words, {sum(lens)/len(lens):.1f} runes/word, "
          f"{sum(1 for w in idx for _ in range(max(0, len(w)-1)))} bigram positions")
    print(f"  LP2     CE0 {base[0]:.4f}  CE1 {base[1]:.4f}  dBPC {base[2]:+.4f} bits/rune")

    rng = random.Random(3301)
    nulls = []
    for _ in range(reps):
        sh = []
        for w in idx:
            v = list(w)
            rng.shuffle(v)
            sh.append(v)
        nulls.append(measure(sh)[2])
    mu = sum(nulls) / len(nulls)
    sd = math.sqrt(sum((x - mu) ** 2 for x in nulls) / (len(nulls) - 1))
    print(f"  shuffle dBPC {mu:+.4f} +- {sd:.4f} (min {min(nulls):+.4f}, max {max(nulls):+.4f})")

    eng = None
    if os.path.exists(kj):
        eng = measure(kjv_words(kj, lens))
        print(f"  ENGLISH CE0 {eng[0]:.4f}  CE1 {eng[1]:.4f}  dBPC {eng[2]:+.4f} "
              f"= {(eng[2]-mu)/sd:+.1f} sigma from the shuffle null")
    print(f"  LP2 relative to the null: {(base[2]-mu)/sd:+.2f} sigma")

    # per-class breakdown: the Voynich signature is a *medial* collapse, so the claim is per class
    if eng is not None:
        print("\n  per position class (dBPC in bits/rune, test pairs in brackets):")
        for c in ("first", "inner", "last"):
            m_lp = measure_class(idx, c)
            m_en = measure_class(kjv_words(kj, lens), c)
            ns = []
            for _ in range(max(20, reps // 3)):
                sh = []
                for w in idx:
                    v = list(w)
                    rng.shuffle(v)
                    sh.append(v)
                r = measure_class(sh, c)
                if r:
                    ns.append(r[2])
            if m_lp and m_en and ns:
                mu_c = sum(ns) / len(ns)
                sd_c = math.sqrt(sum((x - mu_c) ** 2 for x in ns) / (len(ns) - 1))
                print(f"    {c:6s} LP2 {m_lp[2]:+.4f} ({m_lp[3]})   null {mu_c:+.4f} +- {sd_c:.4f}"
                      f"   -> {(m_lp[2]-mu_c)/sd_c:+.2f} sigma    ENGLISH {m_en[2]:+.4f}"
                      f" ({(m_en[2]-mu_c)/sd_c:+.1f} sigma)")

    if eng is not None:
        # power: what dBPC shift this sample could detect at the size it has
        print(f"\n  detectable shift at 3 sd of the null: {3*sd:.4f} bits/rune "
              f"(the plant's own effect is {eng[2]-mu:+.4f})")
        print(f"  verdict: instrument {'FIRES' if eng[2] > mu + 3*sd else 'DOES NOT FIRE'} on English; "
              f"LP2 is {'OUTSIDE' if abs(base[2]-mu) > 3*sd else 'INSIDE'} the null")
    return 0


if __name__ == "__main__":
    sys.exit(main())
