"""Lane 401: is qforward strong enough to confirm a six-rune key - the family the current sweep is spending hours on?

K-INST-36 measured the instrument on the solved pages' eight- and thirteen-rune keys.  The campaign in flight is sweeping six
rune keys, and a confirmation stage is only worth switching if it can tell a true six-rune key from a wrong one.  So take
plaintext this rig already knows (the cleartext blocks), encipher it three ways - honestly with no repair, honestly with the
body's repair rate, and with interrupters added as K-COR-81 found them - and ask, for each, whether qforward ranks the true
six-rune key first against two hundred random keys of the same length, and how wide its margin is.

Prefix and whole page are both reported, since a sweep's survivors are ranked on the whole page but found on a prefix.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import qforward  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX


def encipher(pl, key, repair=0.0, interrupter_positions=(), rng=None):
    """the model the screens assume, generated: honest encode, repaired repeats, interrupters as bare F"""
    L = len(key)
    out = []
    prev = None
    for i, p in enumerate(pl):
        if i in interrupter_positions:
            out.append(0)                     # bare plaintext F, no key step
            continue
        kp = (len([x for x in range(i) if x not in interrupter_positions])) % L
        if repair and prev is not None and p == prev and rng.random() < repair * 29:
            out.append(int(rng.integers(0, N)))   # suppressed repeat, uniform draw
            continue
        out.append(int((p + key[kp]) % N))
        prev = p
    return np.array(out, dtype=np.int64)


def main():
    QLOG = qscreen.quad_table()
    pages = l384.m277.parse_master()
    # a cleartext block gives real English runes to encipher
    pl_pages = [(9, pages[8]), (10, pages[9]), (11, pages[10])]
    rng = np.random.default_rng(717)
    out = {}
    for L in (6, 8):
        for block, text in pl_pages:
            pl = [IDX[c] for c in text if c in IDX][:220]
            if len(pl) < 120:
                continue
            true = rng.integers(0, N, size=L)
            for tag, kw in (("honest", {"repair": 0.0}),
                            ("repaired", {"repair": 0.02}),
                            ("interrupted", {"repair": 0.02, "interrupter_positions": tuple(
                                rng.choice(len(pl), size=4, replace=False).tolist())})):
                ct = encipher(pl, list(true), rng=rng, **kw)
                keys = np.concatenate([true[None, :], rng.integers(0, N, size=(200, L))], axis=0)
                for prefix in (100, len(ct)):
                    c = ct[:prefix]
                    sc = np.array([qforward.forward_marginal([int(x) for x in c], [int(x) for x in keys[j]], QLOG)
                                   for j in range(len(keys))])
                    t, null = float(sc[0]), sc[1:]
                    z = (t - null.mean()) / null.std()
                    rank = int(1 + (null > t).sum())
                    print("L %d block %2d %-12s prefix %3d  z %6.2f  rank %d of %d  true %.3f null %.3f +- %.3f"
                          % (L, block, tag, prefix, z, rank, len(keys), t, null.mean(), null.std()), flush=True)
                    out["L%d/%d/%s/%d" % (L, block, tag, prefix)] = {"z": round(float(z), 2), "rank": rank,
                                                                     "true": round(t, 4), "n": len(keys)}
    json.dump(out, open(os.path.join(HERE, "lane_401_qforward_six.json"), "w"), indent=1)
    vals = [v["z"] for k, v in out.items() if "/100" not in k]
    print("whole-page z: min %.1f  median %.1f  max %.1f  (rank 1 in %d of %d)"
          % (min(vals), float(np.median(vals)), max(vals),
             sum(1 for k, v in out.items() if "/100" not in k and v["rank"] == 1),
             len([k for k in out if "/100" not in k])), flush=True)


if __name__ == "__main__":
    main()
