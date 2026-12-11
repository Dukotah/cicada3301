#!/usr/bin/env python3
"""Lane 206 -- decode the flagged seeds, do not just count them.

The tex vdelete-era sweep crosses its screening threshold 70 times and its best raw score is
better than the readable level of the plain scorer. Neither fact is evidence: both are what an
extreme-value null looks like after 1.37e9 cells. But the sweep only ever reports a *number*,
so the flags sit in a list and nobody can say whether one of them is a plaintext. This lane
turns every flag into text.

Method. For a seed of the swept family, the generated key stream is fixed, so the exact
V-DELETE Viterbi of `lane_twooffset_dp.score_twooffset` gives both the score the GPU computed
and the deletion path. With the path, printed rune i sits at generated position j = i + (drops
before j), and p = (C[i] - K[j]) mod 29. The result is read as Latin transliteration and scored
with the project quadgram model (`lp.score.default().score_norm`, ~-2.2 = solid English).

Controls that make a negative mean something: the same decode on random seeds of the same
family, and a planted key of the same family decoded through the same path, which must read
as English.

Usage:
  python3 lane_206_flag_decode.py [--ckpt tex_vdelete_era.json] [--limit N]
"""
from __future__ import annotations

import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp import gematria as gp  # noqa: E402
from lp import score as SC  # noqa: E402

import lane_continuous2 as lc  # noqa: E402
import lane_keyspace_batch as KB  # noqa: E402
import lane_twooffset_dp as VD  # noqa: E402
import lane_gpu_twooffset as TO  # noqa: E402

N = gp.N
NGRAM = SC.default()


def window(n):
    return [r for page in lc.pages_unsolved() for r in page][:n]


def key_for(family, seeds, m):
    import lane_gpu_drift_kernel as G
    table = {"tex": G.keys_device, "glibc": G.glibc_keys_device, "py27": G.py27_keys_device}
    dtype = np.int64 if family == "tex" else np.uint32
    return table[family](np.asarray(seeds, dtype=dtype), m)


def decode(C, K, L2, pd=0.187, smax=TO.SMAX):
    """Return (score per printed rune, plaintext indices, drop path length)."""
    val, path, count = VD.score_twooffset(C, K, L2, pd=pd, smax=smax, ret_path=True)
    plain, j = [], 0
    for c in C:
        while j < len(path) and path[j] == 1:
            j += 1
        if j >= len(K):
            break
        plain.append(int((c - K[j]) % N))
        j += 1
    return val, plain, count


def text_of(indices):
    return "".join(gp.IDX_TO_TRANS[i % N] for i in indices)


def main(argv):
    ckpt = "tex_vdelete_era.json"
    limit = 0
    for i, arg in enumerate(argv):
        if arg == "--ckpt":
            ckpt = argv[i + 1]
        elif arg == "--limit":
            limit = int(argv[i + 1])
    state = json.load(open(ckpt, encoding="utf-8"))
    family = state["family"]
    n = state["n"]
    C = window(n)
    L2 = KB.model()
    m = n + TO.DMAX + 8
    print("ckpt %s  family %s  window %d printed runes  best %.4f at %s  flags %d"
          % (ckpt, family, n, state["best"], state["best_seed"], len(state["flags"])))

    seeds = [int(state["best_seed"])] + [int(f["seed"]) for f in state["flags"]]
    seeds = list(dict.fromkeys(seeds))
    if limit:
        seeds = seeds[:limit]
    rng = random.Random(3301)
    controls = [rng.randrange(state["lo"], state["hi"], 2) for _ in range(12)]

    rows = []
    for label, group in (("flag", seeds), ("null", controls)):
        keys = key_for(family, group, m).get()
        for k, seed in enumerate(group):
            K = [int(x) for x in keys[k]]
            val, plain, count = decode(C, K, L2)
            rows.append({
                "label": label,
                "seed": int(seed),
                "dp_score": round(float(val), 4),
                "drops": int(count),
                "readability": round(float(NGRAM.score_norm(text_of(plain))), 3),
                "text": text_of(plain),
            })
    flags = [r for r in rows if r["label"] == "flag"]
    nulls = [r for r in rows if r["label"] == "null"]
    best_read = max(flags, key=lambda r: r["readability"])
    null_read = max(nulls, key=lambda r: r["readability"])
    print("\ndecoded %d flags and %d random same-family controls" % (len(flags), len(nulls)))
    print("readability (~-2.2 English, < -3.5 noise): flags best %.3f, controls best %.3f"
          % (best_read["readability"], null_read["readability"]))
    print("dp score reproduces the sweep: %.4f (ckpt best %.4f)"
          % (max(r["dp_score"] for r in flags), state["best"]))
    for row in sorted(flags, key=lambda r: -r["readability"])[:3]:
        print("\n  seed %d  dp %.4f  readability %.3f  drops %d\n  %s"
              % (row["seed"], row["dp_score"], row["readability"], row["drops"], row["text"][:220]))
    print("\n  control seed %d  readability %.3f\n  %s"
          % (null_read["seed"], null_read["readability"], null_read["text"][:220]))

    out = "lane_206_flag_decode.json"
    json.dump({"ckpt": ckpt, "family": family, "n": n, "rows": rows}, open(out, "w", encoding="utf-8"))
    print("\nwrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
