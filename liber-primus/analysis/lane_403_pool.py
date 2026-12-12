"""Lane 403: what pool width does a true six-rune key need under the prefix screen, and does the mixture model buy it?

The sweep in flight keeps 300 keys of 594 823 381 out of its prefix screen and ranks the survivors afterwards.  Whether the
true key survives that cut is decided entirely by its z under the prefix screen: the expected number of random keys that beat
it is M * P(score > true), so a key at z = 5 keeps about 170 placeholders of 5.9e8 and survives, while one at z = 4 keeps
18 000 and is thrown away.  Nothing in the map states that z for the family being swept, and the sweeps' power figures were
measured on eight- and thirteen-rune keys on real pages.

So plant six-rune keys in real book English at three channels - honest, repaired repeats, and four interrupters - and measure
the true key's z under the prefix screen as the sweep runs it, with the KJV table and with the half-mixture of the book's own
register that K-INST-38 recommends, against 200 000 random keys.  Convert to an implied pool rank and compare it with the
keep the campaign actually uses.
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
import lane_401_qforward_six as m401  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
M_SPACE = 29 ** 6          # the family the campaign is sweeping


def book_mix(lam=0.5):
    """quadgram table mixed with the book's own register, as lane 402 builds it"""
    import lane_402_register as m402
    pages = l384.m277.parse_master()
    kjv = np.exp(qscreen.quad_table())
    kjv /= kjv.sum()
    book = m402.quad_probs(m402.book_text(pages))
    return np.log((1 - lam) * kjv + lam * book)


def rigid_prefix(ct, K, QLOG, prefix=100):
    c = ct[:prefix]
    L = K.shape[1]
    p = (c[None, :] - K[:, np.arange(len(c)) % L]) % N
    return QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)


def gauss_tail_rank(z, space=M_SPACE):
    """expected number of random keys of the whole space that beat a key at z"""
    return space * 0.5 * math.erfc(z / math.sqrt(2))


def main():
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(403)
    tables = {"kjv": np.log(np.exp(qscreen.quad_table()) / np.exp(qscreen.quad_table()).sum()),
              "mix0.5": book_mix(0.5)}
    out = {}
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    print("plaintext: %d runes of cleartext block 9" % len(pl), flush=True)
    NUL = 200_000
    for trial in range(3):
        true = rng.integers(0, N, size=6)
        for tag, kw in (("honest", {"repair": 0.0}),
                        ("repaired", {"repair": 0.02}),
                        ("interrupted", {"repair": 0.02,
                                         "interrupter_positions": tuple(rng.choice(len(pl), size=4, replace=False).tolist())})):
            ct = m401.encipher(pl, list(true), rng=rng, **kw)
            keys = np.concatenate([true[None, :], rng.integers(0, N, size=(NUL, 6))], axis=0).astype(int)
            for name, QLOG in tables.items():
                sc = rigid_prefix(ct, keys, QLOG)
                t, null = float(sc[0]), sc[1:]
                z = (t - null.mean()) / null.std()
                rank_hat = gauss_tail_rank(z)
                print("trial %d %-12s %-7s  z %5.2f  true %.3f  null %.3f +- %.3f  implied keep %8.0f of %d"
                      % (trial, tag, name, z, t, null.mean(), null.std(), rank_hat, M_SPACE), flush=True)
                out["%d/%s/%s" % (trial, tag, name)] = {"z": round(float(z), 2), "true": round(t, 4),
                                                        "null_mean": round(float(null.mean()), 4),
                                                        "null_sd": round(float(null.std()), 4),
                                                        "implied_keep": float("%.0f" % rank_hat),
                                                        "null_max_z": round(float((null.max() - null.mean()) / null.std()), 2)}
    zs = [v["z"] for v in out.values()]
    print("z: min %.2f median %.2f max %.2f" % (min(zs), float(np.median(zs)), max(zs)), flush=True)
    json.dump({"cells": out, "space": M_SPACE, "null_size": NUL},
              open(os.path.join(HERE, "lane_403_pool.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
