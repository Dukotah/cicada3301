"""Lane 297: the shape of the repeat deficit - only lag 1, or a window?

K-STAT-20: the unsolved block contains 86 adjacent equal runes where any independent
stream gives 446, a suppression by 5.2, and it is homogeneous across the block
(Poisson(1.56) per page) while the book's own decrypted pages show no such thing
(K-COR-36).  A filter that repairs a would-be repeated rune is a natural reading, and it
would matter enormously: a ciphertext that is not a pure function of plaintext plus key
cannot be decrypted exactly by any algebraic attack, which is consistent with every
attack so far failing.

But "repair the adjacent repeat" and "repair any repeat inside a window" are different
machines, and they predict different lag profiles.  This lane measures the ratio of
observed to expected repeats for every lag from 1 to 25, within pages, against a null
that shuffles each page's own runes, so page boundaries and page frequencies are both
preserved.  It reports the same profile for the Vigenere koan pages as a control that
must come out flat.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

LAGS = list(range(1, 26))
READABLE = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
KOAN = {13, 14}
NNULL = 400


def page_seqs(pages, IDX):
    out = []
    for txt in pages:
        s = [IDX[ch] for ch in txt]
        if len(s) >= 12:
            out.append(np.array(s, dtype=np.int32))
    return out


def profile(seqs, lag, rng=None):
    obs = 0
    if rng is None:
        for s in seqs:
            obs += int(np.sum(s[:-lag] == s[lag:]))
        return obs
    for s in seqs:
        t = rng.permutation(s)
        obs += int(np.sum(t[:-lag] == t[lag:]))
    return obs


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    block, koan = [], []
    for n, txt in enumerate(pages, start=1):
        if len(txt) < 12:
            continue
        s = [IDX[ch] for ch in txt]
        if n in READABLE:
            continue
        (koan if n in KOAN else block).append(np.array(s, dtype=np.int32))
    rng = np.random.RandomState(3301)
    out = {"lags": LAGS, "nulls": NNULL,
           "block_pages": len(block), "block_runes": int(sum(len(s) for s in block)),
           "koan_runes": int(sum(len(s) for s in koan)), "profile": {}, "koan_profile": {}}
    for lag in LAGS:
        obs = profile(block, lag)
        nulls = [profile(block, lag, rng) for _ in range(NNULL)]
        mu, sd = float(np.mean(nulls)), float(np.std(nulls))
        out["profile"][lag] = {"observed": obs, "null_mean": round(mu, 2),
                               "null_sd": round(sd, 2),
                               "ratio": round(obs / mu, 3) if mu else None,
                               "z": round((obs - mu) / sd, 2) if sd else None}
        kobs = profile(koan, lag)
        knull = [profile(koan, lag, rng) for _ in range(NNULL)]
        kmu, ksd = float(np.mean(knull)), float(np.std(knull))
        out["koan_profile"][lag] = {"observed": kobs, "null_mean": round(kmu, 2),
                                    "ratio": round(kobs / kmu, 3) if kmu else None,
                                    "z": round((kobs - kmu) / ksd, 2) if ksd else None}
    r = {int(k): v for k, v in out["profile"].items()}
    out["lag1_only"] = bool(r[1]["ratio"] < 0.5 and all(r[l]["ratio"] > 0.8 for l in LAGS[1:]))
    out["deficits"] = [l for l in LAGS if r[l]["z"] is not None and r[l]["z"] < -2]
    print(json.dumps({k: out[k] for k in ("block_pages", "block_runes", "koan_runes",
                                          "lag1_only", "deficits")}, indent=1))
    print("lag   obs   null    ratio   z")
    for l in LAGS:
        v = out["profile"][str(l)] if str(l) in out["profile"] else out["profile"][l]
        print("%3d %6d %7.1f %7s %7s" % (l, v["observed"], v["null_mean"], v["ratio"], v["z"]))
    print("koan control, lag 1:", out["koan_profile"][str(1)] if str(1) in out["koan_profile"]
          else out["koan_profile"][1])
    with open(os.path.join(m264.LP, "analysis", "lane_297_lagprofile.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
