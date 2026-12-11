"""Lane 264: does the AN END keystream (prime - 1) mod 29 also drive LP2?

K-COR-34 established that the AN END page is c = p + (q_i - 1) mod 29 with q the
consecutive primes from 2.  The stream carries no key: it is fully determined by
the primes, so the only freedom is where in the prime list a page starts.  This
lane sweeps every start up to the 155k-th prime and scores each decode of every
unsolved LP2 page with English rune bigrams, reporting the best score against the
distribution over all starts.

The sweep function is the same one lane 265 validates on a planted page, so a
clean result here is only accepted when that control passes.

Variants: c - K, c + K, c - q, c + q with K = (q-1) mod 29.
"""
import json
import os
import sys

import numpy as np

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STD = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
IDX = {r: i for i, r in enumerate(STD)}
L2I = {"F": 0, "U": 1, "TH": 2, "O": 3, "R": 4, "C": 5, "K": 5, "G": 6, "W": 7, "H": 8,
       "N": 9, "I": 10, "J": 11, "EO": 12, "P": 13, "X": 14, "S": 15, "T": 16, "B": 17,
       "E": 18, "M": 19, "L": 20, "NG": 21, "OE": 22, "D": 23, "A": 24, "AE": 25, "Y": 26,
       "IA": 27, "EA": 28, "V": 1, "Q": 5, "Z": 14}

MAXP = 2_100_000
LP2 = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
       "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]


def primes(n):
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\0\0"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i:: i] = bytearray(len(sieve[i * i:: i]))
    return [i for i in range(n + 1) if sieve[i]]


def to_idx(text):
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(L2I, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(L2I[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def runes(path):
    return [IDX[c] for c in open(path, encoding="utf-8").read() if c in IDX]


def bigram_table():
    txt = open(os.path.join(LP, "data/kjv.txt"), encoding="utf-8", errors="ignore").read(2_000_000)
    s = to_idx(txt)
    a = np.array(s[:-1]); b = np.array(s[1:])
    tab = np.zeros((29, 29))
    np.add.at(tab, (a, b), 1.0)
    tab += 1.0
    tab /= tab.sum(axis=1, keepdims=True)
    return np.log(tab).ravel().astype(np.float32)


def score_head(c, key, sign, TAB, head):
    """c: ciphertext runes, key: the whole stream; returns score per start offset.

    Position i of a decode started at offset o uses key[o + i] (sliding window).
    """
    n = len(c)
    m = len(key) - n
    ch = c[:head]
    arr = np.empty(m, dtype=np.float32)
    rows = np.arange(head)[None, :]
    for o in range(0, m, 2048):
        blk = np.arange(o, min(o + 2048, m))[:, None]
        d = (ch[None, :] + sign * key[blk + rows]) % 29
        arr[o:o + len(blk)] = TAB[(d[:, :-1] * 29 + d[:, 1:])].mean(axis=1)
    return arr


def sweep(c, key, sign, TAB, head=320, keep=200):
    arr = score_head(c, key, sign, TAB, min(head, len(c)))
    n = len(c)
    mu, sd = float(arr.mean()), float(arr.std(ddof=1))
    top = np.argsort(arr)[-keep:][::-1]
    out = []
    for o in top:
        d = (c + sign * key[o:o + n]) % 29
        out.append((float(TAB[(d[:-1] * 29 + d[1:])].mean()), int(o),
                    (float(arr[o]) - mu) / (sd or 1.0)))
    out.sort(reverse=True)
    return out, mu, sd


def main():
    PR = primes(MAXP)
    K = np.array([(p - 1) % 29 for p in PR], dtype=np.int32)
    Q = np.array([p % 29 for p in PR], dtype=np.int32)
    TAB = bigram_table()
    out = {"primes": len(PR), "sweep": "sliding window, key[o+i] at position i", "pages": {}}

    for f in LP2:
        c = np.array(runes(os.path.join(LP, "data/sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        rec = {"runes": int(len(c)), "best": []}
        for vname, Kk, sign in (("c-K", K, -1), ("c+K", K, 1), ("c-q", Q, -1), ("c+q", Q, 1)):
            res, mu, sd = sweep(c, Kk, sign, TAB)
            for s, o, z in res[:3]:
                rec["best"].append({"variant": vname, "prime_index": o, "prime": int(PR[o]),
                                    "start_z": round(z, 2), "full_score": round(s, 4),
                                    "null_mean": round(mu, 4), "null_sd": round(sd, 4),
                                    "text": "".join(STD[x] for x in (c + sign * Kk[o:o + len(c)]) % 29)[:60]})
        rec["best"].sort(key=lambda r: -r["full_score"])
        out["pages"][f] = rec

    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(LP, "analysis/lane_264_lp2_prime_scan.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(main())
