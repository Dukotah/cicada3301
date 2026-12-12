"""Lane 461: read the sweep's key pools with a register-aware eye, not a lexical one.

K-OPEN-21 has two halves.  Its ciphertext half is closed: K-INST-66 shows no block can be the image of a
ten-symbol plaintext under a periodic additive key, because the alphabet-collapse signature is absent.
Its decode half was never tested - and the place to test it is the four thousand keys each finished block
already swept, which the map has only ever read with the lexicon (K-INST-58).

The statistic needs no plaintext model at all, which is why it is worth running before any further
search: a decode drawn from ciphertext with a wrong key uses nearly every rune the block has room for -
about 29 distinct out of 29 - while a decode that is a number list, a code list or a table uses ten or
twelve.  So the count of distinct runes in a pool decode is a one-number register test, and its null is
not a shuffle but the coupon-collector arithmetic of 240 draws from 29 symbols.

Usage: python3 analysis/lane_461_pool_register.py [max_pages]
"""
import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_384_phrase_keys as l384  # noqa: E402
import lane_451_em_shared_key as l451  # noqa: E402

N = 29
IDX = l384.IDX
L = 6
PATH = os.path.join(HERE, "lane_461_pool_register.json")


def pools():
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard0.json"))):
        page = int(re.search(r"page(\d+)_", path).group(1))
        try:
            st = json.load(open(path))
        except Exception:
            continue
        pool = st.get("pool") or []
        if len(pool) < 100:
            continue
        out[page] = pool
    return out


def decode_stats(ct, keys):
    """Distinct rune count and top-rune share for every key at every rotation."""
    n = len(ct)
    pos = np.arange(n)
    best = (n + 1, None, None, None)
    for rot in range(L):
        k = keys[:, (pos + rot) % L]
        p = (ct[None, :] - k) % N
        d = np.empty(len(keys), dtype=np.int64)
        share = np.empty(len(keys))
        for i in range(len(keys)):
            cnt = np.bincount(p[i], minlength=N)
            d[i] = int((cnt > 0).sum())
            share[i] = cnt.max() / n
        j = int(np.argmin(d))
        if d[j] < best[0]:
            best = (int(d[j]), rot, int(j), round(float(share[j]), 3))
    return best


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 10 ** 6
    out = json.load(open(PATH)) if os.path.exists(PATH) else dict(L=L, blocks={})
    done = 0
    for page, pool in pools().items():
        if done >= limit:
            break
        tag = str(page)
        if tag in out["blocks"]:
            continue
        ct = l451.block(page)
        idx = np.asarray([p[0] for p in pool[:4000]], dtype=np.int64)
        keys = np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int64)
        d, rot, j, share = decode_stats(ct, keys)
        out["blocks"][tag] = dict(len=int(len(ct)), keys=int(len(keys)), min_distinct=d, rot=rot,
                                  top_share=share, key=l384.translit(keys[j]))
        # coupon-collector null: 240 draws from 29 symbols
        rng = np.random.default_rng(4610 + page)
        nulls = [int((np.bincount(rng.integers(0, N, size=len(ct)), minlength=N) > 0).sum()) for _ in range(200)]
        out["blocks"][tag]["null_min"] = int(np.min(nulls))
        out["blocks"][tag]["null_mean"] = round(float(np.mean(nulls)), 2)
        print("page %-3s len=%3d pool=%d | fewest distinct runes in a decode %d (null min %d, mean %.1f) share %.2f"
              % (page, len(ct), len(keys), d, int(np.min(nulls)), float(np.mean(nulls)), share), flush=True)
        done += 1
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
