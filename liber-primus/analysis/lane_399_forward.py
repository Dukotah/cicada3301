"""Lane 399: sum over the repair paths instead of taking the best one - does the exact marginal find keys better?

The ladder's fine stage ranks survivors with dp_key, which is Viterbi over an automaton with two moves: honest, where the
ciphertext rune decodes under the key and the key advances one; and repair, where the rune is a suppressed repeat and the key
advances two (K-COR-79, K-COR-20).  K-OPEN-19 asks what search is adequate for a key behind that channel, and the answer so
far has been 'not local', because Viterbi commits to one path and the score is then a maximum over an exponentially large set.

The exact object is the sum over paths.  This lane runs the forward algorithm on the same automaton - same two moves, same
transition table, same prior on the repair - and compares three scores on both solved pages with their real keys: the rigid
bigram the decoder uses, the rigid rune quadgram the screens use, and the forward marginal.  The question is whether
marginalising beats maximising for telling the true key from a random one, which is what a fine stage has to do.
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
Q = 0.002          # repair prior, as lane_318 uses


def page_runes(label):
    p = corpus.page_by_label(label)
    return "".join(ch for ch in p["runes"] if ch in IDX)


def forward_score(c, keys, Elog, w_hon, w_rep):
    """log P(ciphertext | key), summing over honest/repair paths; returns per-key mean log likelihood"""
    K, L = keys.shape
    alpha = np.zeros((K, L, N))
    alpha[:, 0, 0] = 1.0
    logscale = 0.0
    for i, cv in enumerate(c):
        new = np.zeros((K, L, N))
        pidx = (cv - keys) % N                                    # (K, L)
        for kp in range(L):
            d = alpha[:, kp, :]
            if not d.any():
                continue
            prod = d @ Elog                                       # (K, N)
            rows = np.arange(K)
            # honest: this rune decodes under key[kp], key advances one
            new[rows, (kp + 1) % L, pidx[:, kp]] += prod[rows, pidx[:, kp]] * w_hon
            # repair: the previous ciphertext rune re-read as this plaintext rune, key advances two
            if i > 0 and c[i] != c[i - 1]:
                pr = (c[i - 1] - keys[:, kp]) % N
                new[rows, (kp + 2) % L, pr] += prod[rows, pr] * w_rep
        s = new.sum()
        if s <= 0:
            return -1e18
        alpha = new / s
        logscale += math.log(s)
    return (logscale + math.log(alpha.sum())) / max(1, len(c) - 1)


def rigid_bigram(c, keys, LOGm):
    L = keys.shape[1]
    p = (c[None, :] - keys[:, np.arange(len(c)) % L]) % N
    return LOGm[p[:, :-1], p[:, 1:]].mean(axis=1)


def rigid_quad(c, keys, QLOG):
    L = keys.shape[1]
    p = (c[None, :] - keys[:, np.arange(len(c)) % L]) % N
    return QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)


def main():
    QLOG = qscreen.quad_table()
    LOGm = l384.m264.bigram_table().reshape(N, N).astype(np.float64)
    Elog = np.exp(LOGm)
    Elog /= Elog.sum(axis=1, keepdims=True)
    w_hon, w_rep = 1.0 - Q / N, Q / N
    rng = np.random.default_rng(606)
    out = {}
    for label, keyname in (("03.jpg", "DIUINITY"), ("14.jpg", "FIRFUMFERENFE")):
        ct = np.array([IDX[c] for c in page_runes(label)], dtype=np.int64)
        true = l384.names_to_idx(keyname)
        L = len(true)
        keys = np.concatenate([true[None, :], rng.integers(0, N, size=(400, L))], axis=0)
        out[label] = {"len": int(len(ct)), "L": L}
        print("%s: %d runes, key %s" % (label, len(ct), keyname), flush=True)
        for prefix in (100, len(ct)):
            c = ct[:prefix]
            cells = {}
            cells["rigid bigram"] = rigid_bigram(c, keys, LOGm)
            cells["rigid quadgram"] = rigid_quad(c, keys, QLOG)
            cells["forward marginal"] = np.array([forward_score(c, keys[j:j + 1], Elog, w_hon, w_rep)
                                                  for j in range(len(keys))])
            for name, sc in cells.items():
                t, null = float(sc[0]), sc[1:]
                z = (t - null.mean()) / null.std()
                print("   prefix %3d  %-17s true %8.3f  null %8.3f +- %.3f  z %6.2f  rank %d of %d"
                      % (prefix, name, t, null.mean(), null.std(), z, int(1 + (null > t).sum()), len(keys)), flush=True)
                out[label]["p%d|%s" % (prefix, name)] = {"true": round(t, 4), "null_mean": round(float(null.mean()), 4),
                                                        "null_sd": round(float(null.std()), 4), "z": round(float(z), 2),
                                                        "rank": int(1 + (null > t).sum())}
    json.dump(out, open(os.path.join(HERE, "lane_399_forward.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
