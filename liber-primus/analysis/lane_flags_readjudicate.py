#!/usr/bin/env python3
"""Lane 90 -- re-adjudicating the old sweep's flags with the corrected scorer and the new bar.

The 2**32 py27_rr run was stopped after 117 964 800 seeds with 114 flags at z > 6.0
under the *old* null (-4.6564 +- 0.0774, bar 9.26 at 2**32). Three things have
changed since: the scorer (both refusal variants are now representable), the null
(-4.1488 +- 0.0820 for the corrected scorer), and the bar (7.75 at 2**32).

So the honest question is not "are those flags interesting under the old
instrument" -- that was already answered no -- but **does any of them look
different under the new one**. A seed that was a 6-sigma fluctuation can be a
9-sigma candidate under a scorer that represents more paths, and the reverse.

The adjudication rule does not change: a candidate is a HIT only if its z grows
with length (the true-key property), and now it must also clear 7.75. The flags
are scored at n = 240, 600 and 1200 against a null measured at each length in the
same process.

Usage: py -3 lane_flags_readjudicate.py [--top 20]
"""
from __future__ import annotations

import json
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_keyspace_batch as KB          # noqa: E402
import lane_gpu_py27 as PY27              # noqa: E402
from lane_score_v2 import score_batch_v2  # noqa: E402

N = KB.N
S = 20
SEQ = ((), (1,), (2,))
BAR_2_32 = 7.75


NP, NM = 624, 397
UPPER, LOWER = np.uint32(0x80000000), np.uint32(0x7FFFFFFF)
MATRIX_A = np.uint32(0x9908B0DF)


def _twist_state(mt):
    st = mt.copy()
    for i in range(NP):
        y = (st[:, i] & UPPER) | (st[:, (i + 1) % NP] & LOWER)
        v = st[:, (i + NM) % NP] ^ (y >> np.uint32(1))
        st[:, i] = v ^ np.where((y & np.uint32(1)) != 0, MATRIX_A, np.uint32(0))
    return st


def _temper(st):
    y = st.copy()
    y ^= y >> np.uint32(11)
    y ^= (y << np.uint32(7)) & np.uint32(2636928640)
    y ^= (y << np.uint32(15)) & np.uint32(4022730752)
    y ^= y >> np.uint32(18)
    return y


def streams_chain(seeds, n):
    """CPython 2.7 `int(random()*29)` for arbitrary n: chained twists, two words per rune."""
    seeds = np.asarray(seeds, dtype=np.uint32)
    st = PY27.init_by_array(seeds)
    blocks = []
    got = 0
    while got < 2 * n:
        st = _twist_state(st)
        blocks.append(_temper(st))
        got += NP
    out = np.concatenate(blocks, axis=1)[:, :2 * n]
    a = (out[:, 0:2 * n:2] >> np.uint32(5)).astype(np.float64)
    b = (out[:, 1:2 * n:2] >> np.uint32(6)).astype(np.float64)
    r = (a * 67108864.0 + b) / 9007199254740992.0
    return (r * N).astype(np.int64)


def null_at(n, L2, nseeds=64, seed=99):
    rng = random.Random(seed)
    seq = [r for pg in KB.lc.pages_unsolved() for r in pg][:n]
    Kb = np.array([[rng.randrange(N) for _ in range(n + S + 2)] for _ in range(nseeds)],
                  dtype=np.int64)
    sc = score_batch_v2(seq, Kb, L2, S=S, seqs=SEQ)
    return statistics.fmean(sc), statistics.pstdev(sc), seq


def score_seeds(seq, seeds, L2):
    Kb = streams_chain(seeds, len(seq) + S + 2).astype(np.int64)
    return score_batch_v2(seq, Kb, L2, S=S, seqs=SEQ)


def gate():
    """Chained generator vs CPython 2.7's own `int(random()*29)`."""
    import random as _r
    ok = True
    for seed in (0, 1, 42, 12345, 2 ** 31, 2 ** 32 - 1):
        ref = []
        g = _r.Random(seed)
        for _ in range(1300):
            ref.append(int(g.random() * 29))
        mine = streams_chain([seed], 1300)[0].tolist()
        d = sum(1 for a, b in zip(ref, mine) if a != b)
        ok &= d == 0
        print("  seed %-10d first 1300 runes: %d mismatches" % (seed, d))
    print("  gate: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    top = 20
    if "--top" in sys.argv:
        top = int(sys.argv[sys.argv.index("--top") + 1])
    L2 = KB.model()

    cands = {}
    for fn, label in (("gpu_block_py27.json", "old-run"),
                      ("gpu_v2_py27.json", "new-run")):
        p = os.path.join(HERE, fn)
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        for f in d.get("flags", []):
            cands.setdefault(int(f["seed"]), set()).add(label)
        if d.get("best_seed") is not None:
            cands.setdefault(int(d["best_seed"]), set()).add(label + ":best")
    seeds = sorted(cands)
    print("candidates: %d seeds from the old and current runs" % len(seeds))
    print("corrected scorer, sequences (), (1), (2); null re-measured at every length")
    print("bar at 2**32 = %.2f; HIT requires z to GROW with length\n" % BAR_2_32)

    rows = {}
    for n in (240, 600, 1200):
        mu, sd, seq = null_at(n, L2)
        sc = score_seeds(seq, seeds, L2)
        z = (sc - mu) / sd
        print("  n = %4d: null %+.4f +- %.4f over %d keys; best candidate z %+.2f (seed %d)"
              % (n, mu, sd, 64, float(np.max(z)), seeds[int(np.argmax(z))]))
        for s, zz in zip(seeds, z):
            rows.setdefault(int(s), {})[n] = float(zz)

    print("\n  seed          z(240)   z(600)  z(1200)   growth 240->1200  labels")
    order = sorted(rows, key=lambda s: -rows[s].get(240, -99))[:top]
    for s in order:
        r = rows[s]
        g = r.get(1200, 0.0) - r.get(240, 0.0)
        print("  %-12d %+7.2f  %+7.2f  %+7.2f   %+8.2f        %s"
              % (s, r.get(240, 0), r.get(600, 0), r.get(1200, 0), g, ",".join(sorted(cands[s]))))
    growth = [(rows[s].get(1200, 0.0) - rows[s].get(240, 0.0), s) for s in rows]
    growth.sort(reverse=True)
    print("\n  largest growth: %s" % ", ".join("%d (%+.2f)" % (s, g) for g, s in growth[:5]))
    hits = [s for s in rows if rows[s].get(240, 0) > BAR_2_32
            and rows[s].get(1200, 0) - rows[s].get(240, 0) > 1.0]
    print("  candidates clearing the 7.75 bar AND growing > 1.0: %s"
          % (hits if hits else "none"))
    if not hits:
        print("  => all %d flags are null samples under the corrected instrument too." % len(rows))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "gate":
        sys.exit(gate())
    sys.exit(main())
