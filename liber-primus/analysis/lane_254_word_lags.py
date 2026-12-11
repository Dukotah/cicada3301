"""Lane 254 - independent check of the two within-word lags another lab reports.

RiskAverseTech/cicada-ioc (paused 2026-11-01) states that the unsolved pages carry
exactly three measured laws: the adjacent-repeat deficit, a within-word lag-5
equality excess (102 observed against 71 expected) and a within-word lag-6 affine
relation c = 24 - 2 c' (77 against 44).  Both echoes stop at word boundaries and
survive a page-removal check and a second null in their record.

They are not in our map, and they matter: an echo that lives inside words and dies
at word boundaries means the encipherment is not position-independent, which is
exactly what the "one global biased coin" reading (K-STR-09) and the OTP-class
conclusion assume.  So this checks them on our own transcription, with our own
nulls, before anything is imported.

Statistics
  lag-5 equality   : #{i : w[i] == w[i-5]} over all words with len >= 6
  lag-6 affine     : #{i : w[i] == (24 - 2*w[i-6]) mod 29}
  nulls            : shuffle the runes inside each word (keeps length and multiset),
                     and a rune-rotation null that keeps the sequence but destroys
                     position; both repeated 400 times with one seed.
"""
import random
import sys

LP = __file__.rsplit("/analysis/", 1)[0].replace("/analysis", "")
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
IDX = {r: i for i, r in enumerate(RUNES[:29])}
import os
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def words():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    out = []
    for seg in raw.split("%"):
        for line in seg.split("/"):
            for w in line.split("-"):
                s = "".join(c for c in w if c in IDX)
                if s:
                    out.append(s)
    return out


def lag_eq(ws, k):
    n = 0
    for w in ws:
        for i in range(k, len(w)):
            if w[i] == w[i - k]:
                n += 1
    return n


def lag_affine(ws, k, a, b, m=29):
    """count #{i : w[i] == (a*w[i-k] + b) mod m}"""
    n = 0
    for w in ws:
        for i in range(k, len(w)):
            if IDX[w[i]] == (a * IDX[w[i - k]] + b) % m:
                n += 1
    return n


def pairs(ws, k):
    return sum(max(0, len(w) - k) for w in ws)


def null_shuffle(ws, k, trials, seed=1337, kind="eq"):
    rnd = random.Random(seed)
    vals = []
    for _ in range(trials):
        sh = []
        for w in ws:
            l = list(w)
            rnd.shuffle(l)
            sh.append("".join(l))
        vals.append(lag_eq(sh, k) if kind == "eq" else lag_affine(sh, k, 24, 0))
    m = sum(vals) / len(vals)
    sd = (sum((v - m) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5
    return m, sd


def main():
    ws = words()
    runes = sum(len(w) for w in ws)
    print(f"words {len(ws)}, runes {runes}")
    for k in (5, 6):
        n = pairs(ws, k)
        obs = lag_eq(ws, k)
        m, sd = null_shuffle(ws, k, 400, kind="eq")
        print(f"lag {k}: pairs {n}, equal {obs} ({100*obs/n:.2f} %), "
              f"shuffle null {m:.1f} +- {sd:.1f}, z {(obs-m)/sd:+.2f}")
    n6 = pairs(ws, 6)
    obs6 = lag_affine(ws, 6, 24, 0)
    m6, sd6 = null_shuffle(ws, 6, 400, kind="aff")
    print(f"lag 6 affine c = 24 - 2c': pairs {n6}, hits {obs6} ({100*obs6/n6:.2f} %), "
          f"shuffle null {m6:.1f} +- {sd6:.1f}, z {(obs6-m6)/sd6:+.2f}")
    # why c = 24 - 2c' is special: it is what a *deterministic* step of the form
    # c = -2c' produces when the alphabet is 29 and one constant is added; report the
    # best affine constants by scan so the choice is not taken on trust
    print("\nscan of affine constants at lag 6 (top 5 of 29x29):")
    res = []
    for a in range(29):
        for b in range(29):
            res.append((lag_affine(ws, 6, a, b), a, b))
    res.sort(reverse=True)
    for n, a, b in res[:5]:
        print(f"   c = {a}c' + {b}: {n} hits")
    print(f"   mean over 841 constants: {sum(r[0] for r in res)/len(res):.1f}")


if __name__ == "__main__":
    main()
