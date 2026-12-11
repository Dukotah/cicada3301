"""Lane 254c - the right null for the within-word lag echoes.

Lane 254 reproduced an external lab's within-word lag-5 excess (82 against a
within-word shuffle null of 56.0 +- 7.2) and lane 254b showed the effect is not at
lag 5 at all: z falls monotonically from lag 2 (+5.40) to lag 5 (+3.61) and dies at
lag 6 (-0.38), so lag 5 is the tail of a decay, not a law.

The reason is the null, not the text: shuffling the runes of a word samples from
that word's own multiset *without replacement*, which produces fewer equal pairs
than independent draws.  The observed rate at lag 2 is 241/6990 = 3.45 %, which is
exactly 1/29.  So this measures both nulls properly:

  iid            : the rate a uniformly random rune stream gives, 1/29
  global shuffle : the whole corpus reshuffled and re-split by the same word lengths
                   (keeps the multiset, the length distribution and the absence of
                   replacement, destroys only the order)
"""
import os
import random

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
IDX = {r: i for i, r in enumerate(RUNES[:29])}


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
    return sum(1 for w in ws for i in range(k, len(w)) if w[i] == w[i - k])


def main():
    ws = words()
    lens = [len(w) for w in ws]
    stream = "".join(ws)
    lags = list(range(2, 13))
    obs = {k: lag_eq(ws, k) for k in lags}
    npairs = {k: sum(max(0, len(w) - k) for w in ws) for k in lags}
    rnd = random.Random(1337)
    trials = 400
    nulls = {k: [] for k in lags}
    for _ in range(trials):
        chars = list(stream)
        rnd.shuffle(chars)
        sh, pos = [], 0
        for L in lens:
            sh.append("".join(chars[pos:pos + L]))
            pos += L
        for k in lags:
            nulls[k].append(lag_eq(sh, k))
    print(f"{'lag':>4} {'pairs':>6} {'obs':>5} {'obs %':>6} {'iid %':>6} "
          f"{'global null':>14} {'z':>7}")
    for k in lags:
        m = sum(nulls[k]) / trials
        sd = (sum((v - m) ** 2 for v in nulls[k]) / (trials - 1)) ** 0.5
        print(f"{k:4d} {npairs[k]:6d} {obs[k]:5d} {100*obs[k]/npairs[k]:6.2f} "
              f"{100/29:6.2f} {m:8.1f}+-{sd:4.1f} {(obs[k]-m)/sd:+7.2f}")


if __name__ == "__main__":
    main()
