"""Lane 256 - does the 256-byte payload act as a cyclic key?

K-OPEN-15 keeps one route open: the 256 bytes of the code table are the block's
own key material, a periodic key with a consuming filter.  A periodic key of
period L leaves a fingerprint that survives the plaintext: the ciphertext
coincidence rate at lag L equals the plaintext's, which for any natural language
is well above the 1/29 of a uniform stream.  So the test does not need the key, the
alignment or a decoder -- it needs the coincidence profile at the lags the payload
implies.

Computed exactly, for every lag, by autocorrelating the 29 symbol indicators with
an FFT (no sampling), and compared against a global shuffle of the same stream.
"""
import json
import os

import numpy as np

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
IDX = {r: i for i, r in enumerate(RUNES[:29])}


def stream():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = raw.split("%")
    out = []
    for seg in segs[:56]:            # 56 is the cleartext parable; keep it out
        out.append("".join(c for c in seg if c in IDX))
    s = "".join(out)
    return np.array([IDX[c] for c in s], dtype=np.int8)


def coincidence(a):
    """IoC numerator for every lag, exact, by FFT on the one-hot indicators."""
    n = len(a)
    size = 1
    while size < 2 * n:
        size *= 2
    total = np.zeros(n, dtype=np.float64)
    for r in range(29):
        x = (a == r).astype(np.float64)
        f = np.fft.rfft(x, size)
        c = np.fft.irfft(f * np.conj(f), size)[:n]
        total += c
    return total           # total[L] = #pairs (i, i+L) with equal symbols


def ioc(total, n):
    lags = np.arange(1, n)
    return 29.0 * total[1:] / (n - lags)


def main():
    a = stream()
    n = len(a)
    total = coincidence(a)
    obs = ioc(total, n)

    rng = np.random.default_rng(1337)
    trials = 40
    null = np.zeros(n - 1)
    for _ in range(trials):
        b = a.copy()
        rng.shuffle(b)
        t = coincidence(b)
        null += ioc(t, n)
    null /= trials
    sd = np.zeros(n - 1)
    for _ in range(trials):
        b = a.copy()
        rng.shuffle(b)
        sd += (ioc(coincidence(b), n) - null) ** 2
    sd = np.sqrt(sd / (trials - 1))

    print(f"stream {n} runes, lags 1..{n-1}, null from {trials} shuffles")
    print(f"mean null IoC*29 over all lags: {null.mean():.5f}, sd {sd.mean():.5f}")
    z = (obs - null) / sd

    print("\nspecific lags the payload implies:")
    for L in (29, 58, 116, 232, 256, 257, 512, 1024, 2048, 4096):
        if L < n:
            print(f"  lag {L:5d}: IoC*29 {obs[L-1]:.5f}, null {null[L-1]:.5f}, z {z[L-1]:+.2f}")

    order = np.argsort(-z)
    print("\nthe ten largest z over all lags:")
    for k in order[:10]:
        print(f"  lag {k+1:5d}: IoC*29 {obs[k]:.5f}, null {null[k]:.5f}, z {z[k]:+.2f}")
    print("\nhow many lags exceed z = 3, 4, 5:",
          int((z > 3).sum()), int((z > 4).sum()), int((z > 5).sum()),
          f"of {len(z)} lags")
    json.dump({"n": int(n), "z_top": [[int(k + 1), float(z[k])] for k in order[:20]],
               "payload_lags": {str(L): float(z[L - 1]) for L in
                                (29, 58, 116, 232, 256, 257, 512, 1024, 2048, 4096)
                                if L < n}},
              open(os.path.join(LP, "analysis", "lane_256_period.json"), "w",
                   encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
