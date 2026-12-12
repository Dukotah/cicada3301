"""Lane 325: the difference spectrum - a periodogram that uses all twenty-nine classes, not just equality.

The existing lag-coincidence spectrum (analysis/lag_spectrum.py) asks only whether c_i == c_{i+d} happens
more often than 1/29.  That test throws away twenty-eight of the twenty-nine outcomes.  For a periodic
key of period L the whole difference c_i - c_{i+d} is key-free at d = kL:

    c_i - c_{i+d} = p_i - p_{i+d}   (mod 29)

and the plaintext's difference distribution at that distance is far from uniform, because the plaintext
is English.  So the full chi-square over the twenty-nine difference classes is a strictly more powerful
periodogram than the equality rate alone: same pairs, same null, twenty-eight more degrees of freedom of
signal.

It also survives the repair, in a measurable way.  A repair between i and i+d shifts the alignment, so a
fraction of the pairs are lost to noise: with the corpus's own rate (363 repairs over about 13 800
adjacencies) the aligned share is 0.974^d, which at d = 20 is still 0.59 and at d = 60 is 0.21.  The
control below measures how much of a real periodic key survives that dilution at each lag, so a flat
result here is a statement about the periodogram's power, not just about the corpus.

Controls, all three required before the corpus is read:
  * repaired Vigenere with period 8 and period 13 over the book's own cleartext: the true lags must
    stand above the permutation null of the same statistic;
  * the same ciphertext with its runes shuffled: no lag may stand out;
  * the book's cleartext run through the repair with a uniform keystream: no lag may stand out.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

IDX = m277.IDX
N = 29
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
MAXD = 300
Q = 0.763        # repair probability per repeat opportunity, from K-STAT-21 / K-COR-68


def cipher_pages():
    pages = m277.parse_master()
    out = []
    for n, txt in enumerate(pages, start=1):
        if n in CLEARTEXT or len(txt) < 40:
            continue
        out.append(np.array([IDX[c] for c in txt], dtype=np.int32))
    return out


def cleartext_runes():
    pages = m277.parse_master()
    seq = []
    for n in sorted(CLEARTEXT):
        if n - 1 < len(pages):
            seq += [IDX[c] for c in pages[n - 1]]
    return np.array(seq, dtype=np.int32)


def diff_spectrum(pages, maxd=MAXD):
    """chi-square of the difference distribution at every lag, plus the pair count"""
    chi = np.zeros(maxd + 1)
    cnts = np.zeros(maxd + 1, dtype=int)
    for d in range(2, maxd + 1):
        total = np.zeros(N)
        n = 0
        for c in pages:
            if len(c) <= d:
                continue
            dif = (c[:-d] - c[d:]) % N
            total += np.bincount(dif, minlength=N)
            n += len(dif)
        if n < 200:
            continue
        exp = n / N
        chi[d] = float(((total - exp) ** 2 / exp).sum())
        cnts[d] = n
    return chi, cnts


def encode_repair(plain, key, q, rng):
    out, pos = [], 0
    for p in plain:
        v = (p + key[pos % len(key)]) % N
        pos += 1
        if out and v == out[-1] and rng.rand() < q:
            v = (out[-1] + 1 + int(rng.randint(N - 1))) % N
            pos += 1
        out.append(int(v))
    return np.array(out, dtype=np.int32)


def null_max(pages, reps=400, seed=3301):
    """max chi-square over the spectrum under a permutation null: shuffles inside each page"""
    rng = np.random.RandomState(seed)
    maxima = []
    for _ in range(reps):
        sh = []
        for c in pages:
            t = list(c)
            rng.shuffle(t)
            sh.append(np.array(t, dtype=np.int32))
        chi, _ = diff_spectrum(sh)
        maxima.append(float(chi[2:].max()))
    return maxima


def main():
    pages = cipher_pages()
    plain = cleartext_runes()
    out = {"maxd": MAXD, "q": Q, "controls": {}}

    # control 1: repaired Vigenere with a short period over the book's own cleartext
    rng = np.random.RandomState(3301)
    for period in (8, 13):
        key = list(rng.randint(N, size=period))
        cq = encode_repair(plain, key, Q, rng)
        chi, _ = diff_spectrum([cq])
        top = [d for d in np.argsort(-chi[2:])[:5] + 2]
        out["controls"]["period_%d" % period] = {
            "key": [int(v) for v in key], "length": int(len(cq)),
            "chi_at_true_lags": {str(d): round(float(chi[d]), 1)
                                 for d in range(period, min(4 * period, MAXD) + 1, period)},
            "top_lags": [int(d) for d in top],
            "chi_top": round(float(chi[top[0]]), 1)}
        print("control period", period, out["controls"]["period_%d" % period], flush=True)

    # control 1b: the same period-13 key at corpus length, so the corpus's own sensitivity is measured, not
    # extrapolated: the chi-square a genuine periodic key would reach on 13 800 adjacencies
    long_plain = np.tile(plain, 8)[:int(sum(len(c) for c in pages))]
    key13 = list(np.random.RandomState(3301).randint(N, size=13))
    cq_long = encode_repair(long_plain, key13, Q, rng)
    chi_l, _ = diff_spectrum([cq_long])
    out["controls"]["corpus_length_period_13"] = {
        "key": [int(v) for v in key13], "length": int(len(cq_long)),
        "chi_at_true_lags": {str(d): round(float(chi_l[d]), 1) for d in (13, 26, 39, 52)},
        "top_lags": [int(d) for d in np.argsort(-chi_l[2:])[:4] + 2],
        "chi_top": round(float(chi_l[2:].max()), 1)}
    print("control corpus length", out["controls"]["corpus_length_period_13"], flush=True)

    # control 2 and 3: nulls
    nm = null_max(pages)
    out["controls"]["permutation_max"] = {"median": round(float(np.median(nm)), 1),
                                          "q95": round(float(np.quantile(nm, 0.95)), 1),
                                          "max": round(float(max(nm)), 1)}
    out["controls"]["permutation_maxima"] = [round(float(v), 1) for v in nm]
    print("permutation null max", out["controls"]["permutation_max"], flush=True)

    rng = np.random.RandomState(11)
    homog = encode_repair(plain[:4000], list(rng.randint(N, size=4000)), Q, rng)
    chi_h, _ = diff_spectrum([homog])
    out["controls"]["uniform_key"] = {"max": round(float(chi_h[2:].max()), 1),
                                      "lag": int(np.argmax(chi_h[2:]) + 2)}
    print("uniform key control", out["controls"]["uniform_key"], flush=True)

    # corpus
    chi, cnts = diff_spectrum(pages)
    order = np.argsort(-chi[2:])[:12] + 2
    out["corpus"] = {"top": [{"d": int(d), "chi": round(float(chi[d]), 1), "pairs": int(cnts[d])}
                             for d in order],
                     "max_over_pages_pairs": int(cnts[2:].max())}
    print("corpus top", json.dumps(out["corpus"]["top"][:6]), flush=True)
    cmax = max(t["chi"] for t in out["corpus"]["top"])
    out["corpus"]["family_wise_p"] = round(float(np.mean(np.array(nm) >= cmax)), 3)
    print("family-wise p of the corpus maximum:", out["corpus"]["family_wise_p"], flush=True)
    out["full"] = [round(float(v), 1) for v in chi]

    with open(os.path.join(m264.LP, "analysis", "lane_325_difference_spectrum.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
