"""q3: the running-keytext class -- is there a plaintext-independent doublet floor of 1.38 %, and if
not, what excludes the class for free?

The external audit offers this as a free exclusion: the observed 0.664 % doublet rate is said to lie
*below* a plaintext-independent floor of 1.38 % for a running-keytext construction, so the class
"key = text" would be excluded without a single decode.  That is worth more than most sweeps if true,
so it is measured rather than quoted.

Two parts:

  PART A (the audit's claim).  Build the construction honestly -- plaintext and key are two
  independent natural-text rune streams from the project's own index map, the filter is the same coin
  with s = s* -- and measure the printed doublet rate over replicas for three pairings.  A floor has
  to appear as a minimum over plaintexts.  If the measured rate sits at ~0.65 % instead of 1.38 %,
  the number does not belong in any header.

  PART B (the exclusion that does hold).  Uniformity is a Fourier statement: p_hat_C(k) =
  p_hat_P(k) p_hat_T(k), so a flat ciphertext forces the plaintext to be flat at every frequency
  where the key text is not.  That is register-free and construction-level, which is what the audit
  was reaching for.

Both parts carry their control: the plant is a natural-text plaintext, and it must produce the
non-uniformity the null looks for.

Usage: py -3 lane_keytext_floor.py [--reps N]
"""
import cmath
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402  (path setup + english_stream)
import lib_numchannel as nc            # noqa: E402
import skipdecode as sk                # noqa: E402

MOD = 29
S_STAR = 0.812884


def corpus_stream():
    """The pinned analysis stream: unsolved pages in book order, 12,956 runes."""
    return list(nc.unsolved())


def english(n, rng):
    """Natural-language rune stream through the project's own letter->index map."""
    txt = open(os.path.join(lc.LP, "data", "keys", "self_reliance.txt"),
               encoding="utf-8", errors="ignore").read()
    eng = sk.eng_to_idx(txt)
    off = rng.randrange(max(1, len(eng) - 1000))
    out = eng[off:]
    while len(out) < n:
        out += eng
    return out[:n]


def encode(P, T, s, rng):
    """Additive combiner with the filter: a repeat defers to the next key symbol with prob s."""
    j, prev, out = 0, None, []
    for p in P:
        while True:
            c = (p + T[j % len(T)]) % MOD
            if prev is None or c != prev or rng.random() >= s:
                break
            j += 1
        out.append(c)
        prev = c
        j += 1
    return out


def doublet_rate(c):
    return sum(1 for i in range(1, len(c)) if c[i] == c[i - 1]) / (len(c) - 1)


def ioc(c):
    n = len(c)
    cnt = [0] * MOD
    for x in c:
        cnt[x] += 1
    return sum(v * (v - 1) for v in cnt) / (n * (n - 1))


def hat(c, ks=range(1, MOD)):
    n = len(c)
    cnt = [0] * MOD
    for x in c:
        cnt[x] += 1
    p = [v / n for v in cnt]
    return [abs(sum(p[x] * cmath.exp(-2j * math.pi * k * x / MOD) for x in range(MOD))) for k in ks]


def ms(xs):
    m = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) if len(xs) > 1 else 0.0
    return m, sd


def main():
    reps = 100
    if "--reps" in sys.argv:
        reps = int(sys.argv[sys.argv.index("--reps") + 1])

    C = corpus_stream()
    n = len(C)
    rng = random.Random(3301)
    print(f"corpus {n} runes, {sum(1 for i in range(1, n) if C[i] == C[i-1])} doublets, "
          f"IoC {MOD * ioc(C):.4f}/29, max |p_hat| {max(hat(C)):.4f}")

    # null sd of the corpus's own IoC: uniform streams of the same length
    uni = [29 * ioc([rng.randrange(MOD) for _ in range(n)]) for _ in range(60)]
    m_uni, sd_uni = ms(uni)
    print(f"null (uniform streams, {n} runes, 60 reps): 29*IoC {m_uni:.4f} +- {sd_uni:.4f}")

    # ---- PART A ---------------------------------------------------------------------------------
    print(f"\nPART A  doublet rate of a running-keytext construction, s = {S_STAR}, {reps} replicas")
    obs = doublet_rate(C)
    rows = []
    for name, kind_p, kind_t in (("english P, english T", "eng", "eng"),
                                 ("uniform P, english T", "uni", "eng"),
                                 ("english P, uniform T", "eng", "uni")):
        rates, iocs = [], []
        for _ in range(reps):
            P = english(n + 400, rng) if kind_p == "eng" else [rng.randrange(MOD) for _ in range(n + 400)]
            T = english(3 * (n + 400), rng) if kind_t == "eng" else [rng.randrange(MOD) for _ in range(3 * (n + 400))]
            out = encode(P, T, S_STAR, rng)
            rates.append(doublet_rate(out))
            iocs.append(29 * ioc(out))
        m, sd = ms(rates)
        mi, sdi = ms(iocs)
        rows.append((name, m, sd, min(rates), max(rates), mi, sdi))
        print(f"  {name:24s} doublets {100*m:.3f}% +- {100*sd:.3f}  range [{100*min(rates):.3f}, "
              f"{100*max(rates):.3f}]   29*IoC(C) {mi:.4f} +- {sdi:.4f}")
    print(f"  {'OBSERVED LP2':24s} doublets {100*obs:.3f}%"
          f"                    29*IoC(C) {29*ioc(C):.4f}")
    lo = min(r[3] for r in rows)
    print(f"  minimum over replicas and pairings: {100*lo:.3f}%  ->  audit's 1.38% floor "
          f"{'REPRODUCES' if lo >= 0.0138 else 'DOES NOT REPRODUCE'}")

    # ---- PART B ---------------------------------------------------------------------------------
    print("\nPART B  uniformity as a Fourier product: p_hat_C(k) = p_hat_P(k) p_hat_T(k)")
    T = english(200 * n, rng)
    P = english(n, rng)
    Cplant = [(p + t) % MOD for p, t in zip(P, T)]

    hatC = hat(C)
    hatP = hat(Cplant)
    sdC = math.sqrt(1.0 / (2.0 * n))
    print(f"  corpus : max |p_hat_C| = {max(hatC):.4f} (k={1+hatC.index(max(hatC))}), "
          f"component sd under uniformity {sdC:.4f}")
    print(f"  plant  : max |p_hat_C| = {max(hatP):.4f} (k={1+hatP.index(max(hatP))}), "
          f"29*IoC {29*ioc(Cplant):.4f}")
    # second control: the same plant at the audit's own filter, to show the filter does not mask it
    filt = encode(P, T, S_STAR, rng)
    print(f"  plant with the filter: 29*IoC {29*ioc(filt):.4f}  (the filter removes repeats, not"
          f" marginal structure)")

    hatT = hat(T)
    eng = hat(english(200 * n, rng))
    bound = [3 * sdC / h for h in hatT]
    viol = [k + 1 for k in range(MOD - 1) if bound[k] < eng[k]]
    worst = max(range(MOD - 1), key=lambda k: eng[k] / bound[k])
    print(f"  allowed plaintext coefficient (3 sd) vs a natural-language plaintext: "
          f"{len(viol)} of 28 frequencies excluded")
    print(f"  worst frequency k={worst+1}: |p_hat_T| {hatT[worst]:.3f}, allowed {bound[worst]:.4f}, "
          f"natural plaintext {eng[worst]:.4f} = {eng[worst]/bound[worst]:.1f}x over")
    z = (29 * ioc(Cplant) - 29 * ioc(C)) / sd_uni
    print(f"  IoC verdict: natural plaintext + natural keytext gives 29*IoC at the plant's level, "
          f"i.e. {z:+.1f} sigma from the corpus")


if __name__ == "__main__":
    main()
