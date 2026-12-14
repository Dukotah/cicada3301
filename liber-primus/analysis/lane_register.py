"""Lane 37 — the register: every score in this project is English, and that is a condition.

The audit's A14 is blunt: with the correct key, upstream's instrument ranks vowel-dropped
English *below a false key*, and its power at its own bar is English 1.00, Old English 0.58,
Latin 0.33, Welsh 0.00. Every null in this repo is therefore conditional on "the plaintext is
English", and no lane has tested the other registers.

This lane does, with the difference-chain DP of lane 35 (whose objective is a language model of
differences rather than of symbols) rebuilt per register:

  * English   - Self-Reliance, 41 875 runes
  * Welsh     - Mabinogion, 428 133 runes         (the hardest case for upstream: power 0.00)
  * Old English - the rune poem, 2 327 runes      (small: order-1 chain only, stated)
  * Latin     - Caesar, Gallic Wars 1-4, 144 167 characters from thelatinlibrary.com

Three measurements, and the middle one is the one that makes the last one mean anything:

  1. cross-register matrix - can a model of language X read register Y?  This reproduces the
     audit's claim with my own scorer instead of quoting it.
  2. plant-and-recover per register - a keyskip ciphertext *in that register*, decoded with the
     correct key and that register's model.  Without this, a null under the Welsh model would
     just mean the Welsh model is broken.
  3. the corpus, swept under each register's model.

Usage: py -3 lane_register.py cross | rank | plants | lp2
"""
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lane_diffchain as DC           # noqa: E402
import lane_diffdp as DDP             # noqa: E402
import lane_twolayer as L33            # noqa: E402
import lane_twolayer_sweep as SW      # noqa: E402
import skipdecode as sk                # noqa: E402

N = 29
SCRATCH = r"C:\Users\Admin\.vibe\scratch\be5a1e5c-82de-4162-b54e-4323cdf2c74a"

TEXTS = {
    "english": os.path.join(lc.LP, "data", "keys", "self_reliance.txt"),
    "welsh": os.path.join(lc.LP, "data", "keys", "mabinogion.txt"),
    "oldenglish": os.path.join(lc.LP, "data", "keys", "runepoem_oe.txt"),
    "latin": os.path.join(SCRATCH, "corpus", "latin_caesar.txt"),
}
ORDER = {"english": 2, "welsh": 2, "oldenglish": 1, "latin": 2}


def lang_stream(reg, n, off=0):
    txt = open(TEXTS[reg], encoding="utf-8", errors="ignore").read()
    idx = sk.eng_to_idx(txt)
    if len(idx) < n + off:
        raise SystemExit(f"{reg}: only {len(idx)} runes, need {n + off}")
    return idx[off:off + n]


def logp0(train):
    """Order-0 difference model as a log-probability per delta, for the DP objective."""
    alpha = 0.5
    hist = [0] * N
    for i in range(1, len(train)):
        hist[(train[i] - train[i - 1]) % N] += 1
    tot = sum(hist)
    return [math.log((c + alpha) / (tot + alpha * N)) for c in hist]


def models():
    out = {}
    for reg in TEXTS:
        train = lang_stream(reg, min(40000, 1500) if reg == "oldenglish" else 40000, 0)
        out[reg] = {"train": train, "logp": logp0(train),
                    "order": ORDER[reg],
                    "score": DC.fit_chain(train, ORDER[reg])}
        if reg == "oldenglish":
            out[reg]["train"] = train          # 2 327 runes total, train == test set
    return out


def cross_matrix(M):
    """For each model and each register: can the model tell that register from uniform?"""
    print(f"{'model \\ text':>12} " + " ".join(f"{r:>11}" for r in TEXTS))
    for mreg, m in M.items():
        row = []
        for treg in TEXTS:
            n = 1600
            off = 0 if treg != "oldenglish" else 0
            T = lang_stream(treg, n, off + 300 if treg != "oldenglish" else 0)
            # NOTE: an earlier version wrote [random.Random(seed).randrange(N) for _ in ...],
            # which constructs a fresh RNG per draw and therefore yields a CONSTANT stream.
            # A constant stream has all differences equal to zero, which some models give high
            # probability, so the "uniform" baseline was scoring above real text and the whole
            # matrix was nonsense (Latin read 0.00 under every model).  One RNG, drawn n times.
            rng_u = random.Random(f"{treg}|u")
            U = [rng_u.randrange(N) for _ in range(n)]
            w = [m["score"](T[i:i + 40]) for i in range(0, 1200, 40)]
            wu = [m["score"](U[i:i + 40]) for i in range(0, 1200, 40)]
            frac = sum(1 for x in w if x > max(wu)) / len(w)
            row.append(f"{frac:11.2f}")
        print(f"{mreg:>12} " + " ".join(row))
    print("cell = fraction of 40-rune windows of that text scoring above the maximum of the\n"
          "       same count of uniform windows, under that model.  1.00 = the model reads it.")


def plants(M):
    """Plant-and-recover per register: the control that licenses the corpus null."""
    print(f"{'register':>12} {'recovery':>9} {'chain':>8} {'null chain':>13} {'z':>7}")
    for reg, m in M.items():
        n = 2000 if reg != "oldenglish" else 1600
        P = lang_stream(reg, n, 200)
        K = [(i * 7 + 3) % N for i in range(8 * n)]
        C, _ = L33.strict_encode(P, K)
        st, _, _ = DDP.decode_dp(C, K, m["logp"])
        rec = DDP.recovery_by_window(st, P) if st else 0.0
        sc = m["score"](st) if st else -99
        nulls = []
        rng_w = random.Random(f"null|{reg}")
        for t in range(4):
            W = [rng_w.randrange(N) for _ in range(8 * n)]
            stw, _, _ = DDP.decode_dp(C, W, m["logp"])
            nulls.append(m["score"](stw) if stw else -99)
        mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
        z = (sc - mu) / sd if sd > 0 else float("nan")
        print(f"{reg:>12} {rec:9.3f} {sc:8.4f} {mu:8.4f}+-{sd:.3f} {z:+7.2f}")


def rank(M):
    """The audit's actual claim: with the correct key, is it ranked above false keys?

    This is stronger than the cross matrix, which only says a model prefers real text to noise.
    Per plant register, decode with the correct key and four wrong ones, then score every
    decoded stream with every model.  A cell is z of the correct key's score over the wrong
    keys' spread - so a negative cell is "the correct key ranks last", which is exactly the
    failure upstream measured for vowel-dropped English and Welsh.
    """
    regs = list(TEXTS)
    plants = {}
    for preg in regs:
        n = 1200
        P = lang_stream(preg, n, 400)
        K = [(i * 5 + 2) % N for i in range(8 * n)]
        C, _ = L33.strict_encode(P, K)
        streams = {}
        st, _, _ = DDP.decode_dp(C, K, M[preg]["logp"])
        streams["correct"] = st
        rng = random.Random(f"wrong|{preg}")
        for t in range(4):
            W = [rng.randrange(N) for _ in range(8 * n)]
            stw, _, _ = DDP.decode_dp(C, W, M[preg]["logp"])
            streams[f"w{t}"] = stw
        plants[preg] = streams

    print(f"{'model vs plant':>13} " + " ".join(f"{r:>11}" for r in regs))
    for mreg, m in M.items():
        cells = []
        for preg in regs:
            st = plants[preg]
            good = m["score"](st["correct"]) if st["correct"] else -99
            bad = [m["score"](st[k]) if st[k] else -99 for k in st if k != "correct"]
            mu, sd = statistics.fmean(bad), statistics.pstdev(bad)
            cells.append(f"{(good - mu) / sd if sd else float('nan'):+11.2f}")
        print(f"{mreg:>13} " + " ".join(cells))
    print("cell = z of the correct key's score over four wrong keys, under that model.")


def corpus(M):
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    print(f"corpus {n} runes, each register's own model and null")
    for reg, m in M.items():
        nulls = []
        rng_w = random.Random(f"null|lp2|{reg}")
        for t in range(5):
            W = [rng_w.randrange(N) for _ in range(8 * n)]
            st = DDP.decode_chunked(seq, W, m["logp"])
            nulls.append(m["score"](st) if st else -99)
        mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
        best = (-99, None, -99)
        for name, K in SW.ladders(8 * n):
            st = DDP.decode_chunked(seq, K, m["logp"])
            if not st:
                continue
            sc = m["score"](st)
            z = (sc - mu) / sd if sd > 0 else float("nan")
            if z > best[2]:
                best = (z, name, sc)
        print(f"{reg:>12}  null {mu:8.4f}+-{sd:.4f}  best ladder {best[1]:>14} "
              f"score {best[2]:8.4f}  z {best[0]:+7.2f}")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "cross"
    M = models()
    print(f"models: " + ", ".join(f"{r} {len(m['train'])} runes, order {m['order']}"
                                 for r, m in M.items()) + "\n")
    if mode == "cross":
        return cross_matrix(M) or 0
    if mode == "plants":
        return plants(M) or 0
    if mode == "rank":
        return rank(M) or 0
    return corpus(M) or 0


if __name__ == "__main__":
    sys.exit(main())
