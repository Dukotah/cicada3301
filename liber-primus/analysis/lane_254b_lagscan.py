"""Lane 254b - is the within-word lag-5 echo a law or the best of a scan?

Lane 254 reproduced an external lab's within-word lag-5 equality excess on our own
transcription (82 observed against a shuffle null of 56.0 +- 7.2, z = +3.61) and
did not reproduce their lag-6 affine relation (z = +0.57).  A single lag at
z = +3.6 is only a law if it is not simply the maximum of a family, so all lags
2..12 are measured, with the max-statistic null taken from the same shuffles.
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
    lags = range(2, 13)
    obs = {k: lag_eq(ws, k) for k in lags}
    npairs = {k: sum(max(0, len(w) - k) for w in ws) for k in lags}
    rnd = random.Random(1337)
    trials = 400
    nulls = {k: [] for k in lags}
    maxes = []
    for _ in range(trials):
        sh = []
        for w in ws:
            l = list(w)
            rnd.shuffle(l)
            sh.append("".join(l))
        row = {k: lag_eq(sh, k) for k in lags}
        for k in lags:
            nulls[k].append(row[k])
        best = max((row[k] - sum(nulls[k]) / len(nulls[k])) for k in lags)
        maxes.append(best)
    print(f"{'lag':>4} {'pairs':>6} {'obs':>5} {'null mean':>10} {'null sd':>8} {'z':>7}")
    zs = {}
    for k in lags:
        m = sum(nulls[k]) / trials
        sd = (sum((v - m) ** 2 for v in nulls[k]) / (trials - 1)) ** 0.5
        z = (obs[k] - m) / sd
        zs[k] = z
        print(f"{k:4d} {npairs[k]:6d} {obs[k]:5d} {m:10.1f} {sd:8.2f} {z:+7.2f}")
    mm = sum(maxes) / len(maxes)
    msd = (sum((v - mm) ** 2 for v in maxes) / (len(maxes) - 1)) ** 0.5
    print(f"\nmax z over lags 2..12 under the null: {mm:.2f} +- {msd:.2f}")
    print(f"observed largest z: {max(zs.values()):+.2f} at lag "
          f"{max(zs, key=zs.get)}; lag 5 z {zs[5]:+.2f}")


if __name__ == "__main__":
    main()
