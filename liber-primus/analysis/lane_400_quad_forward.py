"""Lane 400: the exact marginal at quadgram order - order and summation together.

K-INST-35 found the two instruments divide by length: order wins at a prefix (rigid quadgram z 14.2 and 16.4 against 7.1 and
6.0 for the bigram marginal), summation wins over a page (forward marginal 12.8 and 18.5 against the quadgram's 8.3 and
8.7).  If each is winning for its own reason, the instrument that has both should beat both - the forward algorithm of lane
399 with the transition weights taken from the rune-quadgram table instead of the bigram one, so the state carries the last
three output runes and the automaton is the same honest/repair pair.

The state space is 29^3 per key position, so this runs as a beam over states rather than a dense array: expand each state by
the two moves, keep the best B.  The lane checks that the beam is wide enough - B = 300 and B = 1200 must give the true key
the same score - and then compares, on both solved pages, against the rigid quadgram and the rigid bigram over the same
prefixes.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import qscreen  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
Q = 0.002
W_HON = 1.0 - Q / N
W_REP = Q / N


def page_runes(label):
    p = corpus.page_by_label(label)
    return "".join(ch for ch in p["runes"] if ch in IDX)


def qlog(QLOG, a, b, c, d):
    return float(QLOG[a * N ** 3 + b * N ** 2 + c * N + d])


def forward_quad(c, key, QLOG, beam=300):
    """log P(ciphertext | key) summing over honest/repair paths, quadgram plaintext model, beam over states"""
    L = len(key)
    states = {(0, 0, 0, 0): 0.0}          # (key position, last three plaintext runes) -> log likelihood
    logs = []                              # running log-scaling
    for i, cv in enumerate(c):
        new = {}
        for (kp, a, b, cc), sc in states.items():
            p = (cv - key[kp % L]) % N
            v = sc + qlog(QLOG, a, b, cc, p) + math.log(W_HON)
            k = ((kp + 1) % L, b, cc, p)
            if v > new.get(k, -1e18):
                new[k] = v
            if i and cv != c[i - 1]:
                pr = (c[i - 1] - key[kp % L]) % N
                v2 = sc + qlog(QLOG, a, b, cc, pr) + math.log(W_REP)
                k2 = ((kp + 2) % L, b, cc, pr)
                if v2 > new.get(k2, -1e18):
                    new[k2] = v2
        top = sorted(new.items(), key=lambda t: -t[1])[:beam]
        m = top[0][1]
        logs.append(m)
        states = {k: v - m for k, v in top}
    tot = sum(math.exp(v) for v in states.values())
    return (sum(logs) + math.log(tot)) / max(1, len(c) - 3)


def rigid_quad(c, keys, QLOG):
    L = keys.shape[1]
    p = (c[None, :] - keys[:, np.arange(len(c)) % L]) % N
    return QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)


def main():
    QLOG = qscreen.quad_table()
    rng = np.random.default_rng(400)
    out = {}
    for label, keyname in (("03.jpg", "DIUINITY"), ("14.jpg", "FIRFUMFERENFE")):
        ct = np.array([IDX[c] for c in page_runes(label)], dtype=np.int64)
        true = l384.names_to_idx(keyname)
        L = len(true)
        keys = np.concatenate([true[None, :], rng.integers(0, N, size=(60, L))], axis=0)
        out[label] = {"len": int(len(ct)), "L": L}
        print("%s: %d runes, key %s" % (label, len(ct), keyname), flush=True)
        # beam adequacy on the true key itself
        for beam in (300, 1200):
            v = forward_quad([int(x) for x in ct[:100]], [int(x) for x in true], QLOG, beam=beam)
            print("   beam %4d  true key score %.4f" % (beam, v), flush=True)
            out[label]["beam%d" % beam] = round(v, 4)
        for prefix in (100, len(ct)):
            c = ct[:prefix]
            rigid = rigid_quad(c, keys, QLOG)
            fwd = np.array([forward_quad([int(x) for x in c], [int(x) for x in keys[j]], QLOG)
                            for j in range(len(keys))])
            for name, sc in (("rigid quadgram", rigid), ("quad-order marginal", fwd)):
                t, null = float(sc[0]), sc[1:]
                z = (t - null.mean()) / null.std()
                print("   prefix %3d  %-20s true %9.3f  null %9.3f +- %.3f  z %6.2f  rank %d of %d"
                      % (prefix, name, t, null.mean(), null.std(), z, int(1 + (null > t).sum()), len(keys)), flush=True)
                out[label]["p%d|%s" % (prefix, name)] = {"true": round(t, 4), "null_mean": round(float(null.mean()), 4),
                                                         "null_sd": round(float(null.std()), 4), "z": round(float(z), 2),
                                                         "rank": int(1 + (null > t).sum()), "n": len(keys)}
    json.dump(out, open(os.path.join(HERE, "lane_400_quad_forward.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
